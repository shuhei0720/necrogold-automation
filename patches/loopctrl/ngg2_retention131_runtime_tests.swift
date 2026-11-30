// Public Runtime semantic Red/Green. TEST116 helpers and TEST131 helpers precede it.
let r131Case = CommandLine.arguments.dropFirst().first ?? "published_cleanup"
NG2Fake.reset(.empty)
let r131Old = try t131Create(root116, id: t131ID(1))
let r131Keep = try t131Create(root116, id: t131ID(2))
let r131Before = try t131Originals(root116)
NG2RuntimeCycleTestHooks.spoolRoot = root116
let r131Runtime = NG2Runtime.shared
let r131Operation = t131ID(990131)
func r131Call(_ action: String) -> ([String: JSONValue]?, JSONRPCError?) {
    r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(r131Operation),
        "mode": .string("storage_retention"), "action": .string(action), "keep_run_id": .string(r131Keep.id),
        "_necro_owner": .string("fixture-owner")])
}
func r131Wait(_ label: String, _ body: () -> Bool) {
    let end = Date().addingTimeInterval(45)
    while !body() && Date() < end { RunLoop.current.run(until: Date().addingTimeInterval(0.005)) }
    t131Check(body(), label)
}
let r131Keys: Set<String> = ["schema", "operation_id", "keep_run_id", "state", "phase", "reason", "retired_runs",
    "retired_directories", "retired_bytes", "preserved_runs", "preserved_unpublished", "preserved_unknown", "restart_required"]
func r131Payload(_ answer: ([String: JSONValue]?, JSONRPCError?)) -> [String: JSONValue] {
    let envelope = answer.0 ?? [:], payload = envelope["payload"]?.objectValue ?? [:]
    t131Check(answer.1 == nil && Set(envelope.keys) == ["schema", "run_id", "profile", "mode", "payload"]
        && envelope["schema"] == .string("ngg2-irregular-cycle-v1") && envelope["run_id"] == .string(r131Operation)
        && envelope["profile"] == .string("normal-1-1-irregular-v1") && envelope["mode"] == .string("storage_retention")
        && Set(payload.keys) == r131Keys && payload["schema"] == .string("ngg2-storage-retention-v1")
        && payload["operation_id"] == .string(r131Operation) && payload["keep_run_id"] == .string(r131Keep.id), "public_closed13_shape")
    return payload
}
r131Wait("initial_metadata_scan_drained") {
    let answer = r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(t131ID(990130)),
        "mode": .string("prepare"), "request_authorization": .bool(false), "_necro_owner": .string("fixture-owner")])
    return answer.0?["payload"]?.objectValue?["recovery_scan"] == .string("ready")
}
let r131First = r131Call("cleanup")
let r131State = r131First.0?["payload"]?.objectValue?["state"]?.stringValue ?? "none"
print("EVIDENCE RETENTION131 published_cleanup old_published=true keep_published=true rpc_error=\(r131First.1?.code ?? 0) state=\(r131State)")
t131Check(r131First.1 == nil && r131State == "queued", "public_cleanup_admits_published_old_scope")
_ = r131Payload(r131First)
var r131Final: [String: JSONValue] = [:]
r131Wait("public_cleanup_real_worker_completed") {
    r131Final = r131Payload(r131Call("status")); return r131Final["state"] == .string("completed")
}
t131Check(r131Final["phase"] == .string("done") && r131Final["reason"] == .string("none")
    && r131Final["retired_runs"] == .int(1) && r131Final["retired_directories"] == .int(1), "old_published_only_retired")
let r131After = try t131Originals(root116)
t131Check(!FileManager.default.fileExists(atPath: root116.appendingPathComponent("NGG2Cycles/" + r131Old.id).path)
    && !r131After.isEmpty && r131After.allSatisfy { r131Before[$0.key] == $0.value }
    && r131After.keys.allSatisfy { $0.hasPrefix("NGG2Cycles/" + r131Keep.id + "/") }, "keep_all_original_bytes_preserved")
t131Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0
    && NG2Fake.paths().isEmpty, "no_capture_activation_touch_or_gesture")
print("PASS TEST131 retention Runtime " + r131Case)
