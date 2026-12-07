import Foundation
import Darwin

func expect(_ value: Bool, _ name: String) {
    if !value { print("FAIL runtime135_" + name); exit(1) }
}
let fs = FileManager.default
let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let journalURL = root.appendingPathComponent("NGG2Retention/journal.json")
let journal = try JSONSerialization.jsonObject(with: Data(contentsOf: journalURL)) as! [String: Any]
let keep = journal["keep_run_id"] as! String
let originalOperation = journal["operation_id"] as! String
let run = "00000000000000000000000000000135"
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
print("EVIDENCE RUNTIME135 prepare_scan=\(scan) reason=\(reason)")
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
print("EVIDENCE RUNTIME135 initial_restart_admission code=\(result.1?.code ?? 0) response=\(result.0?["state"]?.stringValue ?? "none")")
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
print("PASS RUNTIME135 public_startup_prepare_and_start")
