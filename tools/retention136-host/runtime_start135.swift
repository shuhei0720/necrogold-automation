import Foundation
import Darwin

func expect(_ value: Bool, _ name: String) {
    if !value { print("FAIL runtime136_" + name); exit(1) }
}
let fs = FileManager.default
let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let journalURL = root.appendingPathComponent("NGG2Retention/journal.json")
let journal = try JSONSerialization.jsonObject(with: Data(contentsOf: journalURL)) as! [String: Any]
let keep = journal["keep_run_id"] as! String
let originalOperation = journal["operation_id"] as! String
let run = "00000000000000000000000000000136"
let base: [String: JSONValue] = ["run_id": .string(run), "_necro_owner": .string("fixture-owner")]
NG2Fake.reset(.empty)
NG2RuntimeCycleTestHooks.spoolRoot = root
// Runtime checks its OS application-support folder before scheduling the asynchronous scan.
// This owned empty marker is the existing TEST132 startup gate. The real data volume
// is routed through the usual host-only application-support substitution.
let support = fs.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
try fs.createDirectory(at: support, withIntermediateDirectories: true)
let marker = support.appendingPathComponent("NGG2Retention")
expect(mkdir(marker.path, mode_t(0o700)) == 0, "exclusive_test_marker")
let scenario = CommandLine.arguments[2]
let mode = CommandLine.arguments[3]
let row = (journal["directories"] as! [[String: Any]])[0]
let quarantine = root.appendingPathComponent("NGG2Retention/quarantine")
    .appendingPathComponent(originalOperation).appendingPathComponent(row["source_id"] as! String)
let entries = try fs.contentsOfDirectory(at: quarantine, includingPropertiesForKeys: nil)
let raw = entries.first { $0.pathExtension == "rgba" }!
let receipt = entries.first { $0.lastPathComponent.hasSuffix("-published.json") }!
var fired = false
func mutate(_ item: URL) {
    let fd = open(item.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
    expect(fd >= 0, "mutation_open")
    defer { close(fd) }
    var byte: UInt8 = 0
    expect(pread(fd, &byte, 1, 0) == 1, "mutation_read")
    byte ^= 255
    expect(pwrite(fd, &byte, 1, 0) == 1 && fsync(fd) == 0, "mutation_synced")
    fired = true
    print("EVIDENCE RUNTIME136 real_mutation=" + scenario)
}
NG2CycleSpoolTestHooks.beforeContentRead = { name in
    if !fired && scenario == "race-receipt" && name == receipt.lastPathComponent { mutate(receipt) }
    return true
}
NG2CycleSpoolTestHooks.beforeBoundary = { name in
    if !fired && scenario == "late-raw" && name == "retention_after_unlink" { mutate(raw) }
    return true
}
let runtime = NG2Runtime.shared
expect(rmdir(marker.path) == 0, "remove_empty_test_marker")

func prepare() -> [String: JSONValue] {
    var params = base
    params["mode"] = .string("prepare")
    params["request_authorization"] = .bool(false)
    let answer = runtime.handle(method: "necro_native_irregular", params: params)
    expect(answer.1 == nil && answer.0?["mode"] == .string("prepare"), "closed_prepare")
    return answer.0?["payload"]?.objectValue ?? [:]
}
let deadline = Date().addingTimeInterval(60)
var payload = prepare()
while payload["recovery_scan"] == .string("pending") && Date() < deadline {
    RunLoop.current.run(until: Date().addingTimeInterval(0.01))
    payload = prepare()
}
let scan = payload["recovery_scan"]?.stringValue ?? "missing"
let reason = payload["reason"]?.stringValue ?? "missing"
print("EVIDENCE RUNTIME136 prepare_scan=\(scan) reason=\(reason)")
expect(fired, "mutation_fired")
if mode == "red" {
    expect(scan == "failed" && reason == "recovery_scan_failed_invalid_retention_remount_file_changed", "exact_baseline_failure")
    expect(fs.fileExists(atPath: journalURL.path), "baseline_kept_journal")
    expect(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0, "baseline_no_input")
    print("FAIL RUNTIME136 automatic_recovery_and_game_admission")
    exit(1)
}
expect(scan == "ready" && reason == "none" && payload["ready"] == .bool(true)
    && payload["unpublished_run_ids"] == .array([]), "automatic_reconcile_and_cached_prepare_ready")
expect(!fs.fileExists(atPath: journalURL.path), "cleanup_journal_retired")
expect(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0, "prepare_emitted_no_input")
let status = runtime.handle(method: "necro_native_irregular", params: [
    "run_id": .string(originalOperation), "_necro_owner": .string("fixture-owner"), "mode": .string("storage_retention"),
    "action": .string("status"), "keep_run_id": .string(keep)])
let summary = status.0?["payload"]?.objectValue ?? [:]
expect(status.1 == nil && summary["state"] == .string("completed") && summary["phase"] == .string("done")
    && summary["reason"] == .string("none") && summary["restart_required"] == .bool(false), "public_retention_receipt_ready")
var start = base
start["profile"] = .string("normal-1-1-irregular-v1")
start["continuous_campaign"] = .bool(true)
start["initial_restart"] = .bool(true)
let result = runtime.handle(method: "necro_native_start", params: start)
print("EVIDENCE RUNTIME136 initial_restart_admission code=\(result.1?.code ?? 0) response=\(result.0?["state"]?.stringValue ?? "none")")
expect(result.1 == nil && result.0?["continuous_campaign"] == .bool(true)
    && result.0?["initial_restart"] == .bool(true) && result.0?["state"] == .string("accepted"),
    "public_continuous_initial_restart_admitted")
let sessionURL = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(run).appendingPathComponent("session.json")
let persistDeadline = Date().addingTimeInterval(3)
while !fs.fileExists(atPath: sessionURL.path) && Date() < persistDeadline {
    // Native session creation runs on the persistence queue; keep simulated UI idle on main.
    Thread.sleep(forTimeInterval: 0.005)
}
let session = try JSONSerialization.jsonObject(with: Data(contentsOf: sessionURL)) as! [String: Any]
let provenance = session["provenance"] as? [String: Any]
expect(session["run_id"] as? String == run && provenance?["initial_restart"] as? Bool == true,
       "durable_new_session_identifies_initial_restart")
let cancel = runtime.handle(method: "necro_native_cancel", params: base)
expect(cancel.1 == nil, "cancel_host_run")
print("PASS RUNTIME136 public_startup_prepare_and_start")
