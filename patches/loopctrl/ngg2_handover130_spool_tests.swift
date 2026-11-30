// Actual full-file read/compression/lease boundaries, with procedural originals.
import CoreFoundation

func s130Check(_ value: Bool, _ label: String) {
    if !value { print("FAIL spool_handover130_" + label); exit(1) }
}
func s130Number(_ value: Any?) -> Int {
    guard let number = value as? NSNumber, CFGetTypeID(number) != CFBooleanGetTypeID() else {
        s130Check(false, "required_integer"); return -1
    }
    return number.intValue
}
func s130Throws(_ body: () throws -> Void, _ label: String) {
    do { try body(); s130Check(false, label) } catch {}
}
var s130Clock: UInt64 = 1_000_000_000
NG2CycleSpoolTestHooks.handoverClock = { s130Clock }
let s130Operation = h128ID(1_300_001), s130Owner = "fixture-owner"
let s130Case = CommandLine.arguments.dropFirst().first ?? "compressed"
s130Check(CommandLine.arguments.count == 3, "arguments")
let s130Root = URL(fileURLWithPath: CommandLine.arguments[2])
struct HandoverContext130 {
    let root: URL, current: [String: Any], rows: [[String: Any]], before: [String: HandoverOriginal128]
    var hash: String { current["inventory_sha256"] as! String }
}
func s130Setup(_ root: URL, extra: Data? = nil) throws -> HandoverContext130 {
    _ = try h128Fixture(root: root)
    if let extra {
        let id = h128ID(2)
        _ = try NG2CycleSpool.testCreate(rootURL: root, runID: id, owner: s130Owner)
        let path = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
            .appendingPathComponent(".part-" + UUID().uuidString.lowercased())
        try extra.write(to: path)
        try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: path.path)
        let source = try NG2CycleSpool.testRecover(rootURL: root, runID: id, owner: s130Owner)
        let ledger = try source.createRecoveryExport(owner: s130Owner, forceFresh: true)
        let exportID = ledger.recoveryExportID!, manifest = try h128Manifest(ledger, exportID: exportID)
        _ = try source.commitRecoveredPublication(owner: s130Owner, exportID: exportID,
            manifestSHA256: manifest.sha256, archiveSHA256: String(repeating: "b", count: 64))
    }
    let before = try h128Originals(root)
    let current = try NG2CycleSpool.testHandoverPreview(rootURL: root, operationID: s130Operation, owner: s130Owner,
        deadline: s130Clock + 300_000_000_000)
    s130Check(current["state"] as? String == "ready", "published_preview_ready")
    let hash = current["inventory_sha256"] as! String, total = s130Number(current["inventory_bytes"])
    var bytes = Data(), offset = 0
    while offset < total {
        let page = try NG2CycleSpool.testHandoverInventory(rootURL: root, operationID: s130Operation,
            owner: s130Owner, inventorySHA: hash, offset: offset)
        let raw = Data(base64Encoded: page["data_base64"] as! String)!
        s130Check(page["offset"] as? Int == offset && page["next_offset"] as? Int == offset + raw.count,
            "old_inventory_exact_progress")
        bytes.append(raw); offset += raw.count
    }
    s130Check(bytes.count == total && h128SHA(bytes) == hash, "catalog_bytes_sha")
    let rows = try bytes.split(separator: 10).map { try JSONSerialization.jsonObject(with: Data($0)) as! [String: Any] }
    return HandoverContext130(root: root, current: current, rows: rows, before: before)
}
func s130Raw(_ context: HandoverContext130) -> [String: Any] {
    context.rows.first { $0["kind"] as? String == "file" && $0["artifact_kind"] as? String == "raw" }!
}
func s130Path(_ context: HandoverContext130, _ row: [String: Any]) -> URL {
    let source = context.rows.first { $0["kind"] as? String == "directory" && $0["source_id"] as? String == row["source_id"] as? String }!
    return context.root.appendingPathComponent(source["root"] as! String).appendingPathComponent(source["directory"] as! String)
        .appendingPathComponent(row["name"] as! String)
}
func s130Read(_ context: HandoverContext130, _ row: [String: Any], offset: Int = 0, owner: String = s130Owner,
              hash: String? = nil) throws -> [String: Any] {
    try NG2CycleSpool.testHandoverCompressedChunk(rootURL: context.root, operationID: s130Operation, owner: owner,
        inventorySHA: hash ?? context.hash, sourceID: row["source_id"] as! String, artifactID: row["artifact_id"] as! String, offset: offset)
}
var s130Records: [[String: Any]] = []
@discardableResult func s130Verify(_ context: HandoverContext130, _ row: [String: Any], offset: Int = 0) throws -> [String: Any] {
    let result = try s130Read(context, row, offset: offset)
    let keys: Set<String> = ["schema", "operation_id", "inventory_sha256", "source_id", "artifact_id", "offset", "total_bytes",
        "sha256", "data_base64", "next_offset", "eof", "encoding", "plain_bytes", "lease_remaining_ns"]
    let raw = try Data(contentsOf: s130Path(context, row)), plain = s130Number(result["plain_bytes"])
    let encoded = Data(base64Encoded: result["data_base64"] as! String)!
    s130Check(Set(result.keys) == keys && result["schema"] as? String == "ngg2-storage-compressed-chunk-v1"
        && result["operation_id"] as? String == s130Operation && result["inventory_sha256"] as? String == context.hash
        && result["source_id"] as? String == row["source_id"] as? String && result["artifact_id"] as? String == row["artifact_id"] as? String
        && result["offset"] as? Int == offset && result["total_bytes"] as? Int == raw.count
        && result["sha256"] as? String == h128SHA(raw), "new_payload_identity_and_original_full_sha")
    let encoding = result["encoding"] as! String
    s130Check(plain >= 0 && plain <= 1024*1024 && encoded.count <= 256*1024
        && result["next_offset"] as? Int == offset + plain && result["eof"] as? Bool == (offset + plain == raw.count)
        && (offset + plain == raw.count || (plain > 0 && plain % 65536 == 0)), "bounded_plain_encoded_progress")
    if encoding == "identity" {
        s130Check(plain == min(256*1024, raw.count-offset) && encoded == raw.subdata(in: offset..<(offset+plain)),
            "identity_exact_bounded_original")
    } else {
        s130Check(encoding == "deflate-raw" && plain == min(1024*1024, raw.count-offset)
            && !encoded.isEmpty && encoded.count < plain, "deflate_exact_single_candidate")
    }
    let lease = s130Number(result["lease_remaining_ns"])
    s130Check(lease >= 0 && lease <= 300_000_000_000, "lease_remaining_within_original_300seconds")
    s130Records.append(["encoding": encoding, "data_base64": encoded.base64EncodedString(), "plain_bytes": plain,
        "expected_sha256": h128SHA(raw.subdata(in: offset..<(offset+plain))), "lease_remaining_ns": lease])
    s130Check(try h128Originals(context.root) == context.before, "all_original_bytes_modes_unchanged")
    return result
}
func s130Noise() -> Data {
    var value: UInt64 = 0x1a2b3c4d5e6f7788
    var data = Data(count: 1200*1024)
    data.withUnsafeMutableBytes { raw in
        let bytes = raw.bindMemory(to: UInt8.self)
        for index in bytes.indices {
            value ^= value << 13; value ^= value >> 7; value ^= value << 17
            bytes[index] = UInt8(truncatingIfNeeded: value >> 32)
        }
    }
    return data
}
if s130Case == "mutations" {
    try h128Directory(s130Root)
    for mutation in ["changed", "mode", "ctime", "replace", "symlink", "hardlink", "directory"] {
        let root = s130Root.appendingPathComponent(mutation), context = try s130Setup(root), row = s130Raw(context)
        let path = s130Path(context, row), original = try Data(contentsOf: path)
        _ = try s130Read(context, row)
        if mutation == "changed" {
            let handle = try FileHandle(forWritingTo: path)
            try handle.seek(toOffset: UInt64(original.count-1)); try handle.write(contentsOf: Data([original.last! ^ 1])); try handle.close()
        } else if mutation == "mode" || mutation == "ctime" {
            try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o400)], ofItemAtPath: path.path)
            if mutation == "ctime" {
                try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: path.path)
            }
        } else if mutation == "directory" {
            let directory = path.deletingLastPathComponent(), saved = root.appendingPathComponent("saved-original-directory")
            try FileManager.default.moveItem(at: directory, to: saved)
            try FileManager.default.copyItem(at: saved, to: directory)
        } else {
            let saved = root.appendingPathComponent("saved-original")
            try FileManager.default.moveItem(at: path, to: saved)
            if mutation == "replace" {
                try original.write(to: path)
                try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: path.path)
            } else if mutation == "symlink" {
                try FileManager.default.createSymbolicLink(at: path, withDestinationURL: saved)
            } else { try FileManager.default.linkItem(at: saved, to: path) }
        }
        s130Throws({ _ = try s130Read(context, row) }, "changed_original_rejected_" + mutation)
    }
} else {
    let extra = s130Case == "identity" ? s130Noise() : s130Case == "zero" ? Data() : nil
    let context = try s130Setup(s130Root, extra: extra)
    let row = extra == nil ? s130Raw(context) : context.rows.first { $0["kind"] as? String == "file"
        && $0["artifact_kind"] as? String == "uncommitted" && ($0["name"] as? String)?.hasPrefix(".part-") == true }!
    if s130Case == "compressed" {
        let first = try s130Verify(context, row)
        s130Check(first["encoding"] as? String == "deflate-raw" && s130Number(first["plain_bytes"]) > 65536,
            "compresses_more_than_old_single_range")
        let next = s130Number(first["next_offset"])
        _ = try s130Verify(context, row, offset: next)
        let old = try NG2CycleSpool.testHandoverChunk(rootURL: context.root, operationID: s130Operation, owner: s130Owner,
            inventorySHA: context.hash, sourceID: row["source_id"] as! String, artifactID: row["artifact_id"] as! String, offset: 0)
        s130Check(Set(old.keys).count == 11 && old["schema"] as? String == "ngg2-storage-artifact-chunk-v1"
            && Data(base64Encoded: old["data_base64"] as! String)!.count == 65536 && old["lease_remaining_ns"] == nil,
            "legacy_chunk_schema_and_64k_unchanged")
    } else if s130Case == "identity" {
        var offset = 0
        repeat {
            let result = try s130Verify(context, row, offset: offset)
            s130Check(result["encoding"] as? String == "identity", "incompressible_uses_bounded_identity")
            offset = s130Number(result["next_offset"])
        } while offset < s130Number(row["bytes"])
    } else if s130Case == "zero" {
        let result = try s130Verify(context, row)
        s130Check(result["encoding"] as? String == "identity" && s130Number(result["plain_bytes"]) == 0
            && result["eof"] as? Bool == true, "zero_artifact_has_exact_empty_eof")
    } else if s130Case == "lease" {
        let first = try s130Verify(context, row)
        s130Check(s130Number(first["lease_remaining_ns"]) == 300_000_000_000, "forward_range_renews_idle_300")
        s130Clock += 200_000_000_000
        let replay = try s130Verify(context, row)
        s130Check(s130Number(replay["lease_remaining_ns"]) == 100_000_000_000, "replay_returns_remaining_without_renewal")
        let next = try s130Verify(context, row, offset: s130Number(first["next_offset"]))
        s130Check(s130Number(next["lease_remaining_ns"]) == 300_000_000_000, "strict_forward_range_renews_again")
        s130Clock += 301_000_000_000
        s130Throws({ _ = try s130Read(context, row) }, "native_expired_read_still_rejected")
    } else if s130Case == "invalid" {
        for offset in [-1, 1, 3*1024*1024] {
            s130Throws({ _ = try s130Read(context, row, offset: offset) }, "invalid_offset_rejected")
        }
        s130Throws({ _ = try s130Read(context, row, owner: "other-owner") }, "wrong_owner_rejected")
        s130Throws({ _ = try s130Read(context, row, hash: String(repeating: "0", count: 64)) }, "wrong_inventory_rejected")
        s130Check(try h128Originals(context.root) == context.before, "invalid_reads_preserve_originals")
    } else { s130Check(false, "unknown_case") }
}
try JSONSerialization.data(withJSONObject: s130Records, options: [.sortedKeys]).write(to: s130Root.appendingPathComponent("compressed-fixture.json"))
print("PASS TEST130 Spool " + s130Case)
