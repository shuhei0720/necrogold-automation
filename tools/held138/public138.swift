import Darwin
let scenario = CommandLine.arguments[1], root = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
let mode = CommandLine.arguments[3]
let fs = FileManager.default
try fs.createDirectory(at: root, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
let seed = scenario.hasPrefix("seed-")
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
if seed {
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
    _ = try s131Campaign(child: true, publishedChild: true)
    _ = try t131Create(root, id: keep)
    let cut = scenario == "seed-active" ? "retention_after_intent_sync" : "retention_after_directory_rename"
    var stopped = false
    NG2CycleSpoolTestHooks.beforeBoundary = { at in
        if at == cut { stopped = true; return false }
        return true
    }
    do {
        _ = try NG2CycleSpool.testRetentionCleanup(rootURL: root, operationID: operation, owner: owner, keepRunID: keep, deadline: NG2Runtime.now() + 300_000_000_000)
    } catch {}
    t131Check(stopped && fs.fileExists(atPath: journal.path), "accepted_crash_cut")
    t131Check(rmdir(marker.path) == 0,"marker_clean")
    print("SEEDED TEST138 " + cut)
    exit(0)
}
func originals(_ id: String) throws -> [String:String] {
    let source = root.appendingPathComponent("NGG2Cycles/" + id)
    return try Dictionary(uniqueKeysWithValues: fs.contentsOfDirectory(at: source, includingPropertiesForKeys: nil).map { ($0.lastPathComponent,t131SHA(try Data(contentsOf: $0))) })
}
let keepBytes = try originals(keep)
NG2Fake.reset(.empty)
NG2RuntimeCycleTestHooks.spoolRoot = root
var injected = false
if scenario == "inject" {
    let cfg = try JSONSerialization.jsonObject(with: Data(contentsOf: root.appendingPathComponent("fixture.json"))) as! [String:String]
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if !injected && point == cfg["point"]! {
            let file = root.appendingPathComponent(cfg["target"]!)
            let fd = open(file.path, O_WRONLY | O_APPEND | O_NOFOLLOW | O_CLOEXEC)
            t131Check(fd >= 0, "open_saved_fixture_file")
            var byte: UInt8 = 0xc1
            t131Check(write(fd, &byte, 1) == 1 && fsync(fd) == 0, "persist_length_drift")
            close(fd)
            injected = true
        }
        return true
    }
}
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
waitFor("cold_scan_finished") { ["ready","failed"].contains(prepare()["recovery_scan"]?.stringValue ?? "") }
let answer = prepare()
let scan = answer["recovery_scan"]?.stringValue ?? "absent"
let reason = answer["reason"]?.stringValue ?? "absent"
print("EVIDENCE TEST138 \(scenario) scan=\(scan) reason=\(reason)")
t131Check(try originals(keep) == keepBytes, "keep_hashes_preserved")
t131Check(NG2Fake.countTouches() == 0 && NG2Fake.requests == 0, "prepare_never_sent_input")
if scenario == "inject" { t131Check(injected, "wrote_length_at_requested_cut") }
print("REVIEW138 " + scenario + " " + scan + " " + reason)
if scan == "ready" {
    let completion = retention("status")
    t131Check(completion["state"] == .string("completed"), "eligible_completion")
    print("REVIEW138 reclaimed=\(completion["retired_bytes"]?.intValue ?? -1)")
} else {
    t131Check(scan == "failed" && fs.fileExists(atPath: journal.path), "unresolved_journal")
    let state = request("necro_native_start", ["run_id": .string(run), "profile":.string("normal-1-1-irregular-v1"), "initial_restart":.bool(true), "continuous_campaign":.bool(true)])
    t131Check(state.0?["state"] != .string("accepted") && NG2Fake.countTouches()==0 && NG2Fake.requests==0, "no_game_input_on_failed_validation")
}
