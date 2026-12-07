import Darwin
let scenario = CommandLine.arguments[1], root = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
let mode = CommandLine.arguments[3]
let fs = FileManager.default
try fs.createDirectory(at: root, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
let live = scenario.hasPrefix("live-"), cold = !live
let support = fs.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
try fs.createDirectory(at: support, withIntermediateDirectories: true)
let marker = support.appendingPathComponent("NGG2Retention")
t131Check(mkdir(marker.path, mode_t(0o700)) == 0, "fresh_private_runner_marker")
defer { try? fs.removeItem(at: marker) }
let keep = t131ID(2), operation = t131ID(990137), run = t131ID(700137), old = t131ID(1)
let owner = "fixture-owner", journal = root.appendingPathComponent("NGG2Retention/journal.json")
var raw116 = Data(count: NG2CycleSpool.rasterBytes)
raw116.withUnsafeMutableBytes { raw in
    let bytes = raw.bindMemory(to: UInt8.self)
    for i in stride(from: 3, to: bytes.count, by: 4) { bytes[i] = 255 }
}
if live {
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
    let (rootID, childID) = try s131Campaign(child: true, publishedChild: true)
    t131Check(rootID != childID, "separate_parent_and_successor")
    _ = try t131Create(root, id: keep)
} else { t131Check(fs.fileExists(atPath: journal.path), "cold_accepted_operation") }
func originals(_ id: String) throws -> [String:String] {
    let source = root.appendingPathComponent("NGG2Cycles/" + id)
    return try Dictionary(uniqueKeysWithValues: fs.contentsOfDirectory(at: source, includingPropertiesForKeys: nil).map { ($0.lastPathComponent,t131SHA(try Data(contentsOf: $0))) })
}
let keepBytes = try originals(keep)
let permanent = scenario.contains("persistent")
let limit = permanent ? 128 : (live ? 2 : (scenario == "cold-clean" ? 0 : 1))
var counter = 0
let mutex = NSLock()
NG2CycleSpoolTestHooks.beforeBoundary = { point in
    guard point == "retention_before_unlink" else { return true }
    mutex.lock(); defer { mutex.unlock() }
    if counter >= limit { return true }
    counter += 1
    return false
}
func count() -> Int { mutex.lock(); defer { mutex.unlock() }; return counter }
NG2Fake.reset(.empty)
NG2RuntimeCycleTestHooks.spoolRoot = root
let runtime = NG2Runtime.shared
func request(_ method: String, _ args: [String:JSONValue]) -> ([String:JSONValue]?, JSONRPCError?) {
    var values = args
    values["_necro_owner"] = .string(owner)
    return runtime.handle(method: method, params: values)
}
func prepare() -> [String:JSONValue] {
    request("necro_native_irregular", ["run_id":.string(run), "mode":.string("prepare"),"request_authorization":.bool(false)]).0?["payload"]?.objectValue ?? [:]
}
func retention(_ action: String) -> [String:JSONValue] {
    request("necro_native_irregular", ["run_id":.string(operation), "mode":.string("storage_retention"),"action":.string(action),"keep_run_id":.string(keep)]).0?["payload"]?.objectValue ?? [:]
}
func waitFor(_ label: String, _ block: () -> Bool) {
    let end = Date().addingTimeInterval(30)
    while !block() && Date()<end { RunLoop.current.run(until: Date().addingTimeInterval(0.01)) }
    t131Check(block(),label)
}
if live {
    waitFor("old_and_kept_published") { prepare()["ready"] == .bool(true) }
    t131Check(retention("cleanup")["state"] == .string("queued"),"public_operation_accepted")
    waitFor("maintenance_finalizer_returned") {
        let res = retention("status")
        return res["restart_required"] == .bool(true) || res["state"] == .string("completed")
    }
} else {
    waitFor("cold_scan_finished") { ["ready","failed"].contains(prepare()["recovery_scan"]?.stringValue ?? "") }
}
let answer = prepare(), scan = answer["recovery_scan"]?.stringValue ?? "absent"
let reason = answer["reason"]?.stringValue ?? "absent"
print("EVIDENCE TEST137 scenario=\(scenario) scan=\(scan) reason=\(reason) count=\(count())")
t131Check(try originals(keep) == keepBytes, "keep_hashes_preserved")
t131Check(NG2Fake.countTouches()==0 && NG2Fake.requests==0, "prepare_never_sent_input")
if scan == "failed" {
    t131Check(fs.fileExists(atPath: journal.path), "fault_preserved_accepted_journal")
    let refused = request("necro_native_start", ["run_id": .string(run), "profile":.string("normal-1-1-irregular-v1"),"initial_restart":.bool(true),"continuous_campaign":.bool(true)])
    t131Check(refused.0?["state"] != .string("accepted"), "unresolved_no_game")
    if scenario == "cold-format" {
        t131Check(reason == (mode == "red" ? "recovery_scan_failed" : "recovery_scan_failed_reconcile_cocoa_3840"),
            "stable_unreadable_metadata_has_specific_reason")
        t131Check(try Data(contentsOf: journal) == Data("{".utf8) && count() == 0,
            "unreadable_accepted_metadata_untouched")
    } else if mode == "red" {
        t131Check(live ? reason == "recovery_scan_failed" : reason.hasPrefix("recovery_scan_failed_io_"), "old_reason_qualified")
        t131Check(live ? count() == 2 : count() == 1,"old_order")
    } else {
        t131Check(permanent && reason != "recovery_scan_failed" && reason.hasPrefix("recovery_scan_failed_") && reason.utf8.count <= 64, "retained_error_has_specific_wire_reason")
        let prior = count()
        for _ in 0..<8 { t131Check(prepare()["recovery_scan"] == .string("failed"),"cached_read_unchanged") }
        t131Check(count() == prior && prior <= 4,"bounded_retry")
    }
} else {
    t131Check(!permanent && (mode == "green" || scenario == "cold-clean"),"state_expected")
    t131Check(answer["ready"] == .bool(true) && answer["unpublished_run_ids"] == .array([]),"published_scan_ready")
    let status = retention("status")
    t131Check(status["phase"] == .string("done") && status["state"] == .string("completed") && status["retired_runs"] == .int(2),"same_operation_receipt")
    t131Check(!fs.fileExists(atPath: journal.path),"finished_accepted_journal")
    let result = request("necro_native_start", ["run_id":.string(run),"profile":.string("normal-1-1-irregular-v1"),"initial_restart":.bool(true),"continuous_campaign":.bool(true)])
    t131Check(result.1 == nil && result.0?["state"] == .string("accepted") && result.0?["initial_restart"] == .bool(true),"public_normal_start_admitted")
    let session = root.appendingPathComponent("NGG2Cycles/" + run + "/session.json")
    waitFor("new_session_durable") { fs.fileExists(atPath: session.path) }
    let document = try JSONSerialization.jsonObject(with: Data(contentsOf: session)) as? [String: Any]
    t131Check(document?["run_id"] as? String == run && (document?["provenance"] as? [String:Any])?["initial_restart"] as? Bool == true, "initial_restart_in_new_session")
    _ = request("necro_native_cancel", ["run_id":.string(run)])
}
print("PASS TEST137 " + mode + " " + scenario)
