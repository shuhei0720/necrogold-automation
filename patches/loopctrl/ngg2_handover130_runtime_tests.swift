// Focused public read protocol fixture. Original TEST116/128 helpers precede it.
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
