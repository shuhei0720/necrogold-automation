// The public compressed read and what excludes it. The helpers of ngg2_cycle_spool116_tests.swift and
// ngg2_handover128_fixture_helpers.swift precede it.
func r130Check(_ value: Bool, _ label: String) {
    if !value { print("FAIL runtime_handover130_" + label); exit(1) }
}
func r130Wait(_ body: () -> Bool) {
    let end = Date().addingTimeInterval(40)
    while !body() && Date() < end { RunLoop.current.run(until: Date().addingTimeInterval(0.005)) }
    r130Check(body(), "ready_worker_returned")
}
let r130Case = CommandLine.arguments.dropFirst().first ?? "compressed_read"
r130Check(CommandLine.arguments.count == 3, "arguments")
let r130Root = URL(fileURLWithPath: CommandLine.arguments[2])
NG2Fake.reset(.empty)
_ = try h128Fixture(root: r130Root)
NG2RuntimeCycleTestHooks.spoolRoot = r130Root
let r130Runtime = NG2Runtime.shared, r130Operation = h128ID(1_300_000)
func r130Call(_ action: String, extras: [String: JSONValue] = [:], owner: String = "fixture-owner") -> ([String: JSONValue]?, JSONRPCError?) {
    var params: [String: JSONValue] = ["run_id": .string(r130Operation), "mode": .string("storage_handover"),
        "action": .string(action), "_necro_owner": .string(owner)]
    for (key, value) in extras { params[key] = value }
    return r130Runtime.handle(method: "necro_native_irregular", params: params)
}
func r130Payload(_ answer: ([String: JSONValue]?, JSONRPCError?)) -> [String: JSONValue] {
    r130Check(answer.1 == nil, "ordinary_query_admitted")
    let envelope = answer.0 ?? [:]
    r130Check(Set(envelope.keys) == ["schema", "run_id", "profile", "mode", "payload"]
        && envelope["schema"] == .string("ngg2-irregular-cycle-v1")
        && envelope["run_id"] == .string(r130Operation)
        && envelope["profile"] == .string("normal-1-1-irregular-v1")
        && envelope["mode"] == .string("storage_handover"), "envelope_exact_identity")
    return envelope["payload"]?.objectValue ?? [:]
}
let r130First = r130Payload(r130Call("preview"))
r130Check(r130First["state"] == .string("queued"), "preview_queued")
var r130Ready = r130First
r130Wait {
    r130Ready = r130Payload(r130Call("status"))
    return r130Ready["state"] == .string("ready")
}
let r130Inventory = r130Ready["inventory_sha256"]!.stringValue!
let r130Total = r130Ready["inventory_bytes"]!.intValue!
var r130Catalog = Data(), r130Offset = 0
while r130Offset < r130Total {
    let page = r130Payload(r130Call("inventory", extras: ["inventory_sha256": .string(r130Inventory), "offset": .int(r130Offset)]))
    let bytes = Data(base64Encoded: page["data_base64"]?.stringValue ?? "") ?? Data()
    r130Check(!bytes.isEmpty && bytes.count <= 65536 && page["offset"] == .int(r130Offset)
        && page["next_offset"] == .int(r130Offset + bytes.count), "inventory_binding")
    r130Catalog.append(bytes); r130Offset += bytes.count
}
r130Check(h128SHA(r130Catalog) == r130Inventory, "inventory_complete_sha")
let r130Rows = try r130Catalog.split(separator: 10).map { try JSONSerialization.jsonObject(with: Data($0)) as! [String: Any] }
let r130Row = r130Rows.first { $0["kind"] as? String == "file" && $0["artifact_kind"] as? String == "raw" }!
let r130Source = r130Rows.first { $0["kind"] as? String == "directory" && $0["source_id"] as? String == r130Row["source_id"] as? String }!
let r130Original = r130Root.appendingPathComponent(r130Source["root"] as! String)
    .appendingPathComponent(r130Source["directory"] as! String).appendingPathComponent(r130Row["name"] as! String)
let r130Raw = try Data(contentsOf: r130Original)
r130Check(h128SHA(r130Raw) == r130Row["sha256"] as? String && r130Raw.count > 1024*1024,
    "published_original_raw_sha_and_size")
let r130Before = try h128Originals(r130Root)
var r130Extras: [String: JSONValue] = ["inventory_sha256": .string(r130Inventory),
    "source_id": .string(r130Row["source_id"] as! String), "artifact_id": .string(r130Row["artifact_id"] as! String), "offset": .int(0)]
if r130Case == "compressed_read" {
    let r130Answer = r130Call("compressed_chunk", extras: r130Extras)
    print("EVIDENCE RUNTIME130 published_original_ready=true old_raw_sha_valid=true rpc_error=" + String(r130Answer.1?.code ?? 0))
    r130Check(r130Answer.1 == nil, "compressed_read_admitted")
    let r130Chunk = r130Payload(r130Answer)
    let r130Keys: Set<String> = ["schema", "operation_id", "inventory_sha256", "source_id", "artifact_id", "offset", "total_bytes",
        "sha256", "data_base64", "next_offset", "eof", "encoding", "plain_bytes", "lease_remaining_ns"]
    r130Check(Set(r130Chunk.keys) == r130Keys && r130Chunk["schema"] == .string("ngg2-storage-compressed-chunk-v1")
        && r130Chunk["operation_id"] == .string(r130Operation) && r130Chunk["inventory_sha256"] == .string(r130Inventory)
        && r130Chunk["source_id"] == r130Extras["source_id"] && r130Chunk["artifact_id"] == r130Extras["artifact_id"]
        && r130Chunk["offset"] == .int(0) && r130Chunk["total_bytes"] == .int(r130Raw.count)
        && r130Chunk["sha256"] == .string(h128SHA(r130Raw)), "compressed_payload_exact_identity")
    let r130Plain = r130Chunk["plain_bytes"]?.intValue ?? -1
    let r130Encoded = Data(base64Encoded: r130Chunk["data_base64"]?.stringValue ?? "") ?? Data()
    r130Check(r130Plain == min(1024*1024, r130Raw.count) && r130Chunk["next_offset"] == .int(r130Plain)
        && r130Chunk["encoding"] == .string("deflate-raw") && !r130Encoded.isEmpty && r130Encoded.count <= 256*1024
        && r130Encoded.count < r130Plain && r130Chunk["eof"] == .bool(r130Plain == r130Raw.count), "compressed_payload_bounded_progress")
    let r130Lease = r130Chunk["lease_remaining_ns"]?.intValue ?? -1
    r130Check(r130Lease > 0 && r130Lease <= 300_000_000_000, "lease_bounded_after_advance")
    let r130BadRequests: [[String: JSONValue]] = [["path": .string("caller/path")], ["offset": .int(1)],
        ["source_id": .string(String(repeating: "0", count: 63))]]
    for bad in r130BadRequests {
        var extras = r130Extras
        for (key, value) in bad { extras[key] = value }
        r130Check(r130Call("compressed_chunk", extras: extras).1?.code == -32602, "closed_request_rejected")
    }
    r130Check(r130Call("compressed_chunk", extras: r130Extras, owner: "other-owner").1 != nil, "other_owner_rejected")
    r130Check(try h128Originals(r130Root) == r130Before, "all_original_bytes_mode_unchanged")
    r130Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0 && NG2Fake.paths().isEmpty,
        "zero_capture_activation_touch_or_gesture")
    // Only procedural fixture bytes go to the private checker output, never Git.
    let r130Record: [String: Any] = ["encoding": "deflate-raw", "data_base64": r130Encoded.base64EncodedString(),
        "plain_bytes": r130Plain, "expected_sha256": h128SHA(r130Raw.prefix(r130Plain)), "lease_remaining_ns": r130Lease]
    try JSONSerialization.data(withJSONObject: r130Record, options: [.sortedKeys]).write(to: r130Root.appendingPathComponent("compressed-fixture.json"))
    print("PASS TEST130 handover Runtime " + r130Case)
    exit(0)
}
func g130Wait(_ semaphore: DispatchSemaphore) -> Bool {
    let end = Date().addingTimeInterval(10)
    repeat {
        if semaphore.wait(timeout: .now()) == .success { return true }
        RunLoop.current.run(until: Date().addingTimeInterval(0.005))
    } while Date() < end
    return false
}
func g130Denied(_ answer: ([String: JSONValue]?, JSONRPCError?), _ label: String) {
    if let error = answer.1 { r130Check(error.code == -32094, label + "_busy_rpc") }
    else {
        let value = r130Payload(answer)
        r130Check(value["state"] == .string("blocked") && value["reason"] == .string("busy"), label + "_busy_status")
    }
}
func g130Success() {
    let value = r130Payload(r130Call("compressed_chunk", extras: r130Extras))
    r130Check(value["schema"] == .string("ngg2-storage-compressed-chunk-v1")
        && value["operation_id"] == .string(r130Operation) && value["inventory_sha256"] == .string(r130Inventory)
        && value["plain_bytes"] == .int(1024*1024), "gates_released_read_resumes")
}
if r130Case == "stream_busy" {
    r130Check(r130Runtime.beginStreamCapture(), "gate_stream_admitted_before_read")
    g130Denied(r130Call("compressed_chunk", extras: r130Extras), "active_stream_blocks_compressed_read")
    r130Runtime.endStreamCapture()
    g130Success()
} else if r130Case == "legacy_return" {
    let entered = DispatchSemaphore(value: 0), releaseBody = DispatchSemaphore(value: 0)
    let tail = DispatchSemaphore(value: 0), releaseTail = DispatchSemaphore(value: 0), complete = DispatchSemaphore(value: 0)
    let item = DispatchWorkItem {
        entered.signal(); _ = releaseBody.wait(timeout: .now() + 15)
        tail.signal(); _ = releaseTail.wait(timeout: .now() + 15)
    }
    r130Check(r130Runtime.registerLegacyStorageWork(item), "legacy_worker_registered_before_enqueue")
    DispatchQueue.global().async(execute: item)
    r130Check(g130Wait(entered), "legacy_actual_worker_entered")
    g130Denied(r130Call("compressed_chunk", extras: r130Extras), "legacy_body_blocks_compressed_read")
    releaseBody.signal(); r130Check(g130Wait(tail), "legacy_body_done_but_tail_entered")
    r130Check(item.wait(timeout: .now()) == .timedOut, "legacy_tail_not_actual_return")
    g130Denied(r130Call("compressed_chunk", extras: r130Extras), "legacy_actual_tail_blocks_compressed_read")
    item.notify(queue: .global()) { complete.signal() }
    releaseTail.signal(); r130Check(g130Wait(complete), "legacy_actual_dispatch_completion")
    g130Success()
} else if r130Case == "read_exclusive" {
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), returned = DispatchSemaphore(value: 0)
    let answerLock = NSLock()
    var answer: ([String: JSONValue]?, JSONRPCError?)?
    NG2RuntimeHandoverTestHooks.afterExclusiveAdmission = { entered.signal(); _ = release.wait(timeout: .now() + 15) }
    DispatchQueue.global().async {
        let result = r130Call("compressed_chunk", extras: r130Extras)
        answerLock.lock(); answer = result; answerLock.unlock(); returned.signal()
    }
    r130Check(g130Wait(entered), "compressed_read_actual_exclusive_entered")
    r130Check(r130Runtime.hasLease && !r130Runtime.beginStreamCapture(), "compressed_read_owns_short_exclusive")
    g130Denied(r130Call("compressed_chunk", extras: r130Extras), "second_compressed_read_cannot_overlap")
    let start = r130Runtime.handle(method: "necro_native_start", params: ["run_id": .string(h128ID(1_300_099)),
        "profile": .string("normal-1-1-irregular-v1"), "continuous_campaign": .bool(true), "_necro_owner": .string("fixture-owner")])
    r130Check(start.1?.code == -32095, "game_start_cannot_overlap_compressed_read")
    NG2RuntimeHandoverTestHooks.afterExclusiveAdmission = nil; release.signal()
    r130Check(g130Wait(returned), "compressed_read_actual_returned")
    answerLock.lock(); let result = answer; answerLock.unlock()
    r130Check(result != nil && result!.1 == nil
        && r130Payload(result!)["schema"] == .string("ngg2-storage-compressed-chunk-v1"), "held_read_returns_valid_new_payload")
    r130Check(!r130Runtime.hasLease && r130Runtime.beginStreamCapture(), "compressed_read_defer_releases_exclusive")
    r130Runtime.endStreamCapture(); g130Success()
} else { r130Check(false, "unknown_gate_case") }
r130Check(try h128Originals(r130Root) == r130Before, "gated_reads_keep_all_original_bytes_modes")
r130Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0 && NG2Fake.paths().isEmpty,
    "gated_reads_issue_no_capture_activation_touch_or_gesture")
print("PASS TEST130 handover Runtime " + r130Case)
