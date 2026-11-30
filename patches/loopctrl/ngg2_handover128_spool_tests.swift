// Green-only actual Spool/FS cases. Runtime input authority is a separate suite.
import CoreFoundation

let s128Args = Array(CommandLine.arguments.dropFirst())
h128Require(s128Args.count >= 4, "handover128_checker_arguments")
let s128Case = s128Args[0], s128Root = URL(fileURLWithPath: s128Args[1]).resolvingSymlinksInPath()
let s128Python = s128Args[2], s128Checker = s128Args[3]
let s128Owner = "fixture-owner", s128Operation = h128ID(990000)
var s128Clock: UInt64?
func s128Now() -> UInt64 { s128Clock ?? DispatchTime.now().uptimeNanoseconds }
func s128Deadline() -> UInt64 { s128Now() + 300_000_000_000 }
func s128Int(_ value: Any?) -> Int? {
    guard let number = value as? NSNumber, CFGetTypeID(number) != CFBooleanGetTypeID() else { return nil }
    return number.intValue
}
func s128String(_ object: [String: Any], _ key: String) -> String {
    h128Require(object[key] is String, "handover128_required_string_" + key)
    return object[key] as! String
}
func s128Number(_ object: [String: Any], _ key: String) -> Int {
    h128Require(s128Int(object[key]) != nil, "handover128_required_integer_" + key)
    return s128Int(object[key])!
}
func s128Status(_ value: [String: Any], operationID: String = s128Operation) {
    let keys: Set<String> = ["schema", "operation_id", "state", "phase", "reason", "inventory_sha256", "inventory_bytes",
        "cycles_count", "recovery_count", "source_count", "file_count", "byte_count", "pending_count",
        "bundle_index_sha256", "bundle_bytes", "volume_count", "expires_at_ns"]
    h128Require(Set(value.keys) == keys && value["schema"] as? String == "ngg2-storage-handover-v1"
        && value["operation_id"] as? String == operationID, "handover128_spool_status_exact_seventeen_fields")
    for key in ["inventory_bytes", "cycles_count", "recovery_count", "source_count", "file_count", "byte_count",
                "pending_count", "bundle_bytes", "volume_count", "expires_at_ns"] {
        h128Require(value[key] is NSNull || (s128Int(value[key]) ?? -1) >= 0, "handover128_status_number_or_null_" + key)
    }
}
func s128Witness(_ root: URL, kinds: [String] = ["NGG2Cycles", "NGG2RecoveryExports"]) throws -> [String: String] {
    var result: [String: String] = [:]
    for kind in kinds {
        let directory = root.appendingPathComponent(kind)
        guard FileManager.default.fileExists(atPath: directory.path) else { continue }
        let entries = FileManager.default.enumerator(at: directory, includingPropertiesForKeys: nil)!
        var paths = [directory]
        for case let path as URL in entries { paths.append(path) }
        for path in paths {
            var attributes = stat()
            h128Require(lstat(path.path, &attributes) == 0, "handover128_original_inode_witness_read")
            #if canImport(Darwin)
            let change = String(attributes.st_ctimespec.tv_sec) + ":" + String(attributes.st_ctimespec.tv_nsec)
            #else
            let change = String(attributes.st_ctim.tv_sec) + ":" + String(attributes.st_ctim.tv_nsec)
            #endif
            result[h128RelativePath(path, root: root)] = [String(attributes.st_dev), String(attributes.st_ino),
                String(attributes.st_mode), change].joined(separator: ":")
        }
    }
    return result
}
func s128ScratchBytes(_ root: URL) throws -> Int {
    var count = 0
    let entries = FileManager.default.enumerator(at: root, includingPropertiesForKeys: [.isRegularFileKey])!
    for case let path as URL in entries {
        let relative = h128RelativePath(path, root: root)
        if relative.hasPrefix("NGG2Cycles/") || relative.hasPrefix("NGG2RecoveryExports/") || relative.hasPrefix("host/") || relative == "test-identities.json" { continue }
        let attributes = try FileManager.default.attributesOfItem(atPath: path.path)
        if attributes[.type] as? FileAttributeType == .typeRegular { count += (attributes[.size] as? NSNumber)?.intValue ?? 0 }
    }
    return count
}
func s128Preview(_ root: URL = s128Root, owner: String = s128Owner) throws -> [String: Any] {
    let result = try NG2CycleSpool.testHandoverPreview(rootURL: root, operationID: s128Operation, owner: owner,
        deadline: s128Deadline(), cancelled: { false }, progress: { s128Status($0) })
    s128Status(result); return result
}
func s128Current(_ root: URL = s128Root, owner: String = s128Owner) throws -> [String: Any] {
    let result = try NG2CycleSpool.testHandoverStatus(rootURL: root, operationID: s128Operation, owner: owner)
    s128Status(result); return result
}
func s128Denied(_ body: () throws -> [String: Any], _ label: String) {
    do {
        let result = try body()
        h128Require(!["ready", "completed"].contains(result["state"] as? String ?? ""), label)
    } catch { /* A typed/transport-mapped rejection also grants no custody. */ }
}
func s128Throws(_ body: () throws -> Void, _ label: String) {
    do { try body(); h128Require(false, label) } catch {}
}
func s128Write(_ path: URL, data: Data, mode: Int = 0o600) throws {
    try h128Directory(path.deletingLastPathComponent())
    h128Require(!FileManager.default.fileExists(atPath: path.path), "handover128_test_copy_never_overwrites")
    h128Require(FileManager.default.createFile(atPath: path.path, contents: nil,
        attributes: [.posixPermissions: NSNumber(value: mode)]), "handover128_test_copy_created")
    let handle = try FileHandle(forWritingTo: path)
    try handle.write(contentsOf: data); try handle.synchronize(); try handle.close()
}
func s128ProofProcess(_ action: String, _ root: URL = s128Root) throws {
    let process = Process()
    process.executableURL = URL(fileURLWithPath: s128Python)
    let selected = s128Case == "production_pair"
        ? (action == "--make-proof" ? "--make-production-proof" : "--verify-production-proof") : action
    process.arguments = [s128Checker, selected, root.appendingPathComponent("host/catalog.ndjson").path,
        root.appendingPathComponent("host").path, root.appendingPathComponent("host/proof.json").path]
    let capture = Pipe(); process.standardOutput = capture; process.standardError = capture
    try process.run(); process.waitUntilExit()
    let text = String(data: capture.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    h128Require(process.terminationStatus == 0, "handover128_reference_zip_crc_sha_mode_fsync_" + action)
    if !text.isEmpty { print(text) }
}
func s128Proof(_ root: URL = s128Root) throws -> [String: Any] {
    try JSONSerialization.jsonObject(with: Data(contentsOf: root.appendingPathComponent("host/proof.json"))) as! [String: Any]
}
struct S128File {
    let source: String, artifact: String, relative: String, digest: String
    let bytes: Int, mode: Int
}
// The observer is compiled only into a separate, explicitly instrumented HOST
// executable. No observer declaration or call is added to production Spool.
#if NG2_HANDOVER129_READ_PROBE
enum Handover129ReadProbe {
    static var active = false
    static var originalBytes: [String: Int] = [:]
    static func observe(_ descriptor: Int32, _ count: Int) {
        guard active, count > 0 else { return }
        #if canImport(Darwin)
        var buffer = [CChar](repeating: 0, count: Int(MAXPATHLEN))
        let found = buffer.withUnsafeMutableBufferPointer { fcntl(descriptor, F_GETPATH, $0.baseAddress!) }
        h128Require(found == 0, "handover129_probe_resolves_actual_read_fd")
        let path = URL(fileURLWithPath: String(cString: buffer))
        let relative = h128RelativePath(path, root: s128Root)
        if relative.hasPrefix("NGG2Cycles/") || relative.hasPrefix("NGG2RecoveryExports/") {
            originalBytes[relative, default: 0] += count
        }
        #else
        h128Require(false, "handover129_read_probe_requires_actual_macos")
        #endif
    }
}
#endif
func s129CatalogFiles(_ ready: [String: Any]) throws -> [S128File] {
    let identity = s128String(ready, "inventory_sha256")
    var raw = Data(), offset = 0
    while offset < s128Number(ready, "inventory_bytes") {
        let page = try NG2CycleSpool.testHandoverInventory(rootURL: s128Root, operationID: s128Operation,
            owner: s128Owner, inventorySHA: identity, offset: offset)
        let bytes = Data(base64Encoded: s128String(page, "data_base64"))!
        h128Require(bytes.count > 0 && bytes.count <= 65536 && s128Int(page["offset"]) == offset,
            "handover129_fixture_reads_actual_catalog_ranges")
        raw.append(bytes); offset = s128Number(page, "next_offset")
    }
    h128Require(offset == s128Number(ready, "inventory_bytes") && raw.last == 10 && h128SHA(raw) == identity,
        "handover129_fixture_catalog_is_exact_native_inventory")
    var files: [S128File] = [], prefix = ""
    for line in raw.split(separator: 10) {
        let row = try JSONSerialization.jsonObject(with: Data(line)) as! [String: Any]
        if row["kind"] as? String == "directory" {
            prefix = s128String(row, "root")+"/"+s128String(row, "directory")+"/"
        } else if row["kind"] as? String == "file" {
            files.append(S128File(source: s128String(row, "source_id"), artifact: s128String(row, "artifact_id"),
                relative: prefix+s128String(row, "name"), digest: s128String(row, "sha256"),
                bytes: s128Number(row, "bytes"), mode: s128Number(row, "mode")))
        }
    }
    h128Require(files.count == s128Number(ready, "file_count") && files.reduce(0, { $0+$1.bytes }) == s128Number(ready, "byte_count"),
        "handover129_fixture_catalog_keeps_every_original")
    return files
}
func s129Read(_ item: S128File, identity: String, offset: Int) throws -> [String: Any] {
    try NG2CycleSpool.testHandoverChunk(rootURL: s128Root, operationID: s128Operation, owner: s128Owner,
        inventorySHA: identity, sourceID: item.source, artifactID: item.artifact, offset: offset)
}
func s129CorrectChunk(_ chunk: [String: Any], item: S128File, identity: String, offset: Int, original: Data) {
    let bytes = Data(base64Encoded: s128String(chunk, "data_base64"))!
    h128Require(Set(chunk.keys) == ["schema", "operation_id", "inventory_sha256", "source_id", "artifact_id", "offset",
        "total_bytes", "sha256", "data_base64", "next_offset", "eof"]
        && chunk["schema"] as? String == "ngg2-storage-artifact-chunk-v1" && chunk["operation_id"] as? String == s128Operation
        && chunk["inventory_sha256"] as? String == identity && chunk["source_id"] as? String == item.source
        && chunk["artifact_id"] as? String == item.artifact && chunk["sha256"] as? String == item.digest
        && s128Int(chunk["offset"]) == offset && s128Int(chunk["total_bytes"]) == item.bytes
        && bytes == Data(original[offset..<min(item.bytes, offset+65536)])
        && s128Int(chunk["next_offset"]) == offset+bytes.count && chunk["eof"] as? Bool == (offset+bytes.count == item.bytes),
        "handover129_actual_chunk_exact_bytes_identity_and_range")
}
func s128Download(_ ready: [String: Any], root: URL = s128Root,
                  expected: [String: HandoverOriginal128]) throws -> [String: Any] {
    h128Require(ready["state"] as? String == "ready" && ready["phase"] as? String == "transfer"
        && ready["reason"] as? String == "none" && s128Int(ready["pending_count"]) == 0,
        "handover128_readonly_catalog_is_ready")
    let identity = s128String(ready, "inventory_sha256"), total = s128Number(ready, "inventory_bytes")
    h128Require(total > 0 && total <= 129 * 1024 * 1024, "handover128_catalog_size_bound")
    var raw = Data(), offset = 0
    while offset < total {
        let page = try NG2CycleSpool.testHandoverInventory(rootURL: root, operationID: s128Operation,
            owner: s128Owner, inventorySHA: identity, offset: offset)
        h128Require(Set(page.keys) == ["schema", "operation_id", "inventory_sha256", "offset", "total_bytes", "data_base64", "next_offset", "eof"],
            "handover128_inventory_page_closed_shape")
        h128Require(page["schema"] as? String == "ngg2-storage-inventory-page-v1" && page["operation_id"] as? String == s128Operation
            && page["inventory_sha256"] as? String == identity && s128Int(page["offset"]) == offset
            && s128Int(page["total_bytes"]) == total, "handover128_inventory_page_identity_and_range")
        let bytes = Data(base64Encoded: s128String(page, "data_base64"))!
        h128Require(bytes.count == min(65536, total-offset) && s128Int(page["next_offset"]) == offset+bytes.count
            && page["eof"] as? Bool == (offset+bytes.count == total), "handover128_inventory_exact_raw_byte_page")
        raw.append(bytes); offset += bytes.count
    }
    h128Require(h128SHA(raw) == identity && raw.last == 10 && !raw.starts(with: [0xef, 0xbb, 0xbf]),
        "handover128_exact_catalog_bytes_sha_and_final_lf")
    // This small procedural fixture may inspect its catalog in RAM; production
    // native and host streaming resource bounds are tested independently.
    let lines = raw.split(separator: 10, omittingEmptySubsequences: false)
    h128Require(lines.last?.isEmpty == true, "handover128_ndjson_final_empty_segment")
    var files: [S128File] = [], sourceIDs = Set<String>(), paths = Set<String>()
    var currentSource = "", currentRoot = "", currentDirectory = ""
    var count = 0, byteCount = 0
    for line in lines.dropLast() {
        h128Require(line.count+1 <= 4096 && !line.isEmpty, "handover128_ndjson_line_bound")
        let row = try JSONSerialization.jsonObject(with: Data(line)) as! [String: Any]
        switch row["kind"] as? String {
        case "header":
            h128Require(count == 0 && currentSource.isEmpty && Set(row.keys) == ["kind", "schema", "operation_id", "cycles_count", "recovery_count", "source_count", "file_count", "byte_count", "roots"],
                "handover128_catalog_header_closed_shape")
            h128Require(row["schema"] as? String == "ngg2-originals-catalog-v1" && row["operation_id"] as? String == s128Operation,
                "handover128_catalog_header_identity")
            let roots = row["roots"] as! [[String: Any]]
            h128Require(roots.count == 2 && roots[0]["root"] as? String == "NGG2Cycles" && roots[1]["root"] as? String == "NGG2RecoveryExports",
                "handover128_catalog_preserves_both_roots")
        case "directory":
            h128Require(Set(row.keys) == ["kind", "source_id", "root", "directory", "mode", "snapshot_sha256", "file_count", "byte_count"],
                "handover128_catalog_directory_closed_shape")
            currentSource = s128String(row, "source_id"); currentRoot = s128String(row, "root"); currentDirectory = s128String(row, "directory")
            h128Require(sourceIDs.insert(currentSource).inserted && h128SHA(Data((currentRoot+"/"+currentDirectory).utf8)) == currentSource,
                "handover128_catalog_source_id_is_unique_fixed_path_digest")
        case "file":
            h128Require(Set(row.keys) == ["kind", "source_id", "artifact_id", "name", "artifact_kind", "mode", "bytes", "sha256"],
                "handover128_catalog_file_closed_shape")
            let name = s128String(row, "name"), artifact = s128String(row, "artifact_id")
            h128Require(row["source_id"] as? String == currentSource && !currentSource.isEmpty
                && !name.contains("/") && !name.contains("\\") && name != "." && name != ".."
                && h128SHA(Data(name.utf8)) == artifact, "handover128_catalog_artifact_bound_to_source_and_basename")
            let relative = currentRoot+"/"+currentDirectory+"/"+name
            h128Require(paths.insert(relative).inserted, "handover128_catalog_no_duplicate_file")
            let item = S128File(source: currentSource, artifact: artifact, relative: relative, digest: s128String(row, "sha256"),
                bytes: s128Number(row, "bytes"), mode: s128Number(row, "mode"))
            let actual = HandoverOriginal128(bytes: item.bytes, sha: item.digest, mode: item.mode)
            if expected[relative] != actual {
                var detail: [String: Any] = ["relative": relative,
                    "actual": ["bytes": item.bytes, "sha256": item.digest, "mode": item.mode],
                    "expected": NSNull(), "original_key_sample": Array(expected.keys.sorted().prefix(3))]
                if let original = expected[relative] {
                    detail["expected"] = ["bytes": original.bytes, "sha256": original.sha, "mode": original.mode]
                }
                print("EVIDENCE HANDOVER128 catalog_discrepancy=" + String(data: try JSONSerialization.data(withJSONObject: detail,
                    options: [.sortedKeys, .withoutEscapingSlashes]), encoding: .utf8)!)
            }
            h128Require(expected[relative] == actual,
                "handover128_catalog_includes_actual_original_bytes_and_modes")
            files.append(item); count += 1; byteCount += item.bytes
        default:
            h128Require(false, "handover128_catalog_known_row_kind")
        }
    }
    h128Require(paths == Set(expected.keys) && count == s128Number(ready, "file_count")
        && byteCount == s128Number(ready, "byte_count") && sourceIDs.count == s128Number(ready, "source_count"),
        "handover128_catalog_all_originals_including_failed_and_unmatched_ledgers")
    try s128Write(root.appendingPathComponent("host/catalog.ndjson"), data: raw)
    for item in files {
        let destination = root.appendingPathComponent("host/files/"+item.relative)
        try h128Directory(destination.deletingLastPathComponent())
        h128Require(FileManager.default.createFile(atPath: destination.path, contents: nil,
            attributes: [.posixPermissions: NSNumber(value: item.mode)]), "handover128_original_copy_created")
        let handle = try FileHandle(forWritingTo: destination)
        var position = 0, digest = SHA256()
        while position < item.bytes {
            let chunk = try NG2CycleSpool.testHandoverChunk(rootURL: root, operationID: s128Operation, owner: s128Owner,
                inventorySHA: identity, sourceID: item.source, artifactID: item.artifact, offset: position)
            h128Require(Set(chunk.keys) == ["schema", "operation_id", "inventory_sha256", "source_id", "artifact_id", "offset", "total_bytes", "sha256", "data_base64", "next_offset", "eof"],
                "handover128_artifact_chunk_closed_shape")
            let bytes = Data(base64Encoded: s128String(chunk, "data_base64"))!
            h128Require(chunk["schema"] as? String == "ngg2-storage-artifact-chunk-v1" && chunk["operation_id"] as? String == s128Operation
                && chunk["inventory_sha256"] as? String == identity && chunk["source_id"] as? String == item.source
                && chunk["artifact_id"] as? String == item.artifact && chunk["sha256"] as? String == item.digest
                && s128Int(chunk["offset"]) == position && s128Int(chunk["total_bytes"]) == item.bytes
                && bytes.count == min(65536, item.bytes-position) && s128Int(chunk["next_offset"]) == position+bytes.count
                && chunk["eof"] as? Bool == (position+bytes.count == item.bytes), "handover128_artifact_exact_range_and_identity")
            try handle.write(contentsOf: bytes); digest.update(data: bytes); position += bytes.count
        }
        try handle.synchronize(); try handle.close()
        h128Require(digest.finalize().map { String(format: "%02x", $0) }.joined() == item.digest,
            "handover128_full_original_file_sha_after_chunk_transfer")
    }
    h128Require(try h128Originals(root) == expected, "handover128_transfer_is_readonly")
    if s128Case == "production_pair" {
        var status = ready; status["restart_required"] = false
        try s128Write(root.appendingPathComponent("host/native-ready.json"),
            data: JSONSerialization.data(withJSONObject: status, options: [.sortedKeys, .withoutEscapingSlashes]))
    }
    try s128ProofProcess("--make-proof", root)
    return try s128Proof(root)
}
func s128Retire(_ proof: [String: Any], root: URL = s128Root, owner: String = s128Owner) throws -> [String: Any] {
    let result = try NG2CycleSpool.testHandoverRetire(rootURL: root, operationID: s128Operation, owner: owner,
        proof: proof, deadline: s128Deadline(), cancelled: { false }, progress: { s128Status($0) })
    s128Status(result); return result
}
func s128Resolve(_ proof: [String: Any], owner: String = s128Owner) throws -> [String: Any] {
    let result = try NG2CycleSpool.testHandoverResolve(rootURL: s128Root, operationID: s128Operation, owner: owner,
        proof: proof, deadline: s128Deadline(), cancelled: { false }, progress: { s128Status($0) })
    s128Status(result); return result
}
func s128Closed(_ value: [String: Any], proof: [String: Any]) {
    h128Require(value["state"] as? String == "failed" && value["phase"] as? String == "none"
        && value["reason"] as? String == "not_accepted" && value["expires_at_ns"] is NSNull,
        "handover128_resolver_durable_terminal_closed_shape")
    for key in ["inventory_sha256", "source_count", "file_count", "byte_count"] {
        h128Require(NSDictionary(dictionary: ["v": value[key]!]).isEqual(to: ["v": proof[key]!]),
            "handover128_resolver_preserves_original_binding_" + key)
    }
    h128Require(["bundle_index_sha256", "bundle_bytes", "volume_count"].allSatisfy { value[$0] is NSNull },
        "handover128_resolver_does_not_claim_custody_accepted")
}
func s128SaveIDs(_ fixture: HandoverFixture128) throws {
    let data = try JSONSerialization.data(withJSONObject: ["physical": fixture.physicalIDs, "missing": fixture.missingSuccessorIDs], options: [.sortedKeys])
    try s128Write(s128Root.appendingPathComponent("test-identities.json"), data: data)
}
func s128Graves() throws {
    let ids = try JSONSerialization.jsonObject(with: Data(contentsOf: s128Root.appendingPathComponent("test-identities.json"))) as! [String: [String]]
    for id in ids.values.flatMap({ $0 }) {
        h128Require(try NG2CycleSpool.testRetiredIdentity(rootURL: s128Root, id: id) != nil,
            "handover128_fresh_process_retired_or_consumed_missing_identity_preserved")
        s128Throws({ _ = try NG2CycleSpool.testCreate(rootURL: s128Root, runID: id, owner: s128Owner) },
            "handover128_retired_direct_create_refused")
        s128Throws({
            let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s128Root, rootID: id, owner: s128Owner)
            _ = try quota.reserveNext(runID: id, index: 0, predecessorID: nil)
        }, "handover128_retired_direct_reservation_refused")
    }
    let fresh = h128ID(880000)
    let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s128Root, rootID: fresh, owner: s128Owner)
    _ = try quota.reserveNext(runID: fresh, index: 0, predecessorID: nil)
    h128Require(try h128Originals(s128Root).isEmpty, "handover128_fresh_reservation_does_not_recreate_retired_source")
}

if s128Case == "resolver_B" {
    try s128ProofProcess("--verify-proof")
    let proof = try s128Proof()
    let saved = try JSONSerialization.jsonObject(with: Data(contentsOf: s128Root.appendingPathComponent("test-resolver.json"))) as! [String: String]
    var repaired = false
    NG2CycleSpoolTestHooks.beforeBoundary = { name in
        if name == "handover_existing_receipt_file_sync" { repaired = true }; return true
    }
    let metadataBeforeStatus = try s128Witness(s128Root, kinds: ["NGG2Handover", "NGG2RetiredOps"])
    s128Closed(try s128Current(), proof: proof)
    let metadataAfterStatus = try s128Witness(s128Root, kinds: ["NGG2Handover", "NGG2RetiredOps"])
    h128Require(!repaired && metadataAfterStatus == metadataBeforeStatus,
        "handover128_closed_plain_status_is_readonly_for_all_native_metadata")
    s128Closed(try s128Preview(), proof: proof)
    if s128Args.last == "handover_after_receipt_rename_before_parent_sync" {
        h128Require(repaired, "handover128_exclusive_preview_repairs_actual_fsync_before_closed_metadata_cleanup")
    }
    s128Closed(try s128Retire(proof), proof: proof)
    s128Closed(try s128Resolve(proof), proof: proof)
    var other = proof; other["bundle_index_sha256"] = String(repeating: "f", count: 64)
    s128Throws({ _ = try s128Resolve(other) }, "handover128_closed_resolver_different_proof_cannot_overwrite")
    h128Require(try s128Witness(s128Root) == saved, "handover128_closed_fresh_process_keeps_every_original")
    let next = try NG2CycleSpool.testHandoverPreview(rootURL: s128Root, operationID: h128ID(990100),
        owner: s128Owner, deadline: s128Deadline(), cancelled: { false }, progress: nil)
    h128Require(next["state"] as? String == "ready", "handover128_closed_native_metadata_cleanup_allows_next_explicit_operation")
    s128Closed(try s128Current(), proof: proof)
} else if s128Case == "orphan_B" {
    let saved = try JSONSerialization.jsonObject(with: Data(contentsOf: s128Root.appendingPathComponent("test-expiry.json"))) as! [String: Any]
    s128Clock = 1_000_000_000
    NG2CycleSpoolTestHooks.handoverClock = { s128Clock! }
    var ready = try NG2CycleSpool.testHandoverPreview(rootURL: s128Root, operationID: h128ID(990001),
        owner: s128Owner, deadline: s128Deadline(), cancelled: { false }, progress: nil)
    h128Require(ready["state"] as? String == "ready", "handover128_queued_before_active_crash_next_explicit_operation_progresses")
    let scratch = s128Root.appendingPathComponent("NGG2Handover/scratch")
    let selected = "handover_after_queued_state_sync_before_active"
    for iteration in 2...4 {
        s128Clock! += 301_000_000_000
        var hit = false
        NG2CycleSpoolTestHooks.beforeBoundary = { name in
            if name == selected { hit = true; return false }; return true
        }
        _ = try NG2CycleSpool.testHandoverPreview(rootURL: s128Root, operationID: h128ID(990000+iteration),
            owner: s128Owner, deadline: s128Deadline(), cancelled: { false }, progress: nil)
        h128Require(hit, "handover128_repeated_queued_only_failure_cut_reached")
        h128Require(try FileManager.default.contentsOfDirectory(atPath: scratch.path).count == 1,
            "handover128_repeated_queued_only_orphans_do_not_accumulate")
    }
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    ready = try NG2CycleSpool.testHandoverPreview(rootURL: s128Root, operationID: h128ID(990010),
        owner: s128Owner, deadline: s128Deadline(), cancelled: { false }, progress: nil)
    let remaining = try FileManager.default.contentsOfDirectory(atPath: scratch.path).count
    h128Require(ready["state"] as? String == "ready" && remaining == 1,
        "handover128_orphan_sweep_leaves_one_active_catalog_after_repeated_failures")
    h128Require(try s128Witness(s128Root) == saved["witness"] as? [String: String],
        "handover128_orphan_sweep_preserves_all_original_bytes_modes_inodes_and_ctimes")
} else if s128Case == "cleanup_B" {
    let saved = try JSONSerialization.jsonObject(with: Data(contentsOf: s128Root.appendingPathComponent("test-expiry.json"))) as! [String: Any]
    let old = try s128Current()
    h128Require(old["reason"] as? String == "expired" && old["inventory_sha256"] as? String == saved["inventory_sha256"] as? String,
        "handover128_cleanup_cut_retains_durable_expired_operation_binding")
    let replacement = try NG2CycleSpool.testHandoverPreview(rootURL: s128Root, operationID: h128ID(990001),
        owner: s128Owner, deadline: s128Deadline(), cancelled: { false }, progress: nil)
    h128Require(replacement["state"] as? String == "ready", "handover128_cleanup_cut_stale_active_pointer_is_repaired")
    h128Require(try s128Witness(s128Root) == saved["witness"] as? [String: String],
        "handover128_cleanup_cut_repair_preserves_all_original_attributes")
} else if s128Case == "expired_process_B" {
    let saved = try JSONSerialization.jsonObject(with: Data(contentsOf: s128Root.appendingPathComponent("test-expiry.json"))) as! [String: Any]
    let expected = saved["inventory_sha256"] as! String, witness = saved["witness"] as! [String: String]
    let expired = try s128Current()
    h128Require(expired["state"] as? String == "blocked" && expired["reason"] as? String == "expired",
        "handover128_new_process_does_not_reuse_old_monotonic_deadline")
    let refreshed = try s128Preview()
    h128Require(refreshed["state"] as? String == "ready" && refreshed["inventory_sha256"] as? String == expected,
        "handover128_new_process_revalidates_only_same_original_snapshot")
    let currentWitness = try s128Witness(s128Root)
    if currentWitness != witness {
        let changed = Set(witness.keys).union(currentWitness.keys).filter { witness[$0] != currentWitness[$0] }.sorted()
        let samples: [[String: Any]] = changed.prefix(3).map { key in
            ["relative": key, "expected": witness[key] as Any? ?? NSNull(), "actual": currentWitness[key] as Any? ?? NSNull()]
        }
        let detail: [String: Any] = ["expected_count": witness.count, "actual_count": currentWitness.count,
            "expected_key_sample": Array(witness.keys.sorted().prefix(3)), "actual_key_sample": Array(currentWitness.keys.sorted().prefix(3)),
            "root_path": s128Root.path, "root_has_trailing_slash": s128Root.path.hasSuffix("/"), "differences": samples]
        print("EVIDENCE HANDOVER128 witness_discrepancy=" + String(data: try JSONSerialization.data(withJSONObject: detail,
            options: [.sortedKeys, .withoutEscapingSlashes]), encoding: .utf8)!)
    }
    h128Require(currentWitness == witness, "handover128_process_clock_refresh_never_changes_originals")
} else if s128Case == "grave_C" {
    try s128ProofProcess("--verify-proof")
    let ids = try JSONSerialization.jsonObject(with: Data(contentsOf: s128Root.appendingPathComponent("test-identities.json"))) as! [String: [String]]
    let id = ids["physical"]!.first!
    let marker = s128Root.appendingPathComponent("NGG2Retired/"+String(id.prefix(2))+"/"+id+".json")
    h128Require(FileManager.default.fileExists(atPath: marker.path), "handover128_retired_marker_is_directly_addressable")
    try Data("corrupt synthetic tombstone".utf8).write(to: marker)
    s128Throws({ _ = try NG2CycleSpool.testRetiredIdentity(rootURL: s128Root, id: id) },
        "handover128_fresh_process_corrupt_tombstone_fails_closed")
    s128Throws({ _ = try NG2CycleSpool.testCreate(rootURL: s128Root, runID: id, owner: s128Owner) },
        "handover128_corrupt_tombstone_cannot_reopen_create")
    s128Throws({
        let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s128Root, rootID: id, owner: s128Owner)
        _ = try quota.reserveNext(runID: id, index: 0, predecessorID: nil)
    }, "handover128_corrupt_tombstone_cannot_reopen_reservation")
    h128Require(try h128Originals(s128Root).isEmpty, "handover128_corrupt_marker_does_not_recreate_originals")
} else if ["grave_B", "fault_B", "durability_B", "unselected_B", "unsealed_B"].contains(s128Case) {
    try s128ProofProcess("--verify-proof")
    var repairedDurability = Set<String>()
    if s128Case == "durability_B" {
        NG2CycleSpoolTestHooks.beforeBoundary = { name in repairedDurability.insert(name); return true }
    }
    if s128Case == "durability_B" || (s128Case == "fault_B" && s128Args.last != "handover_after_completion_sync") {
        s128Throws({ _ = try NG2CycleSpool.testCreate(rootURL: s128Root, runID: h128ID(777777), owner: s128Owner) },
            "handover128_pending_journal_blocks_all_new_direct_create")
        s128Throws({
            let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s128Root, rootID: h128ID(777777), owner: s128Owner)
            _ = try quota.reserveNext(runID: h128ID(777777), index: 0, predecessorID: nil)
        }, "handover128_pending_journal_blocks_all_new_direct_reservation")
    }
    if s128Case == "fault_B" {
        h128Require(try s128Resolve(s128Proof())["state"] as? String == "retiring",
            "handover128_resolver_never_cancels_durable_accepted_journal")
    }
    try NG2CycleSpool.testReconcileHandover(rootURL: s128Root)
    if s128Case == "durability_B" {
        let expected = s128Args.last == "handover_after_retired_mkdir_before_parent_sync"
            ? "handover_existing_retired_directory_sync"
            : (s128Args.last == "handover_after_retired_rename_before_parent_sync"
                ? "handover_existing_retired_file_sync" : "handover_existing_receipt_file_sync")
        h128Require(repairedDurability.contains(expected), "handover128_actual_fsync_repairs_visible_but_unsynced_retry_metadata")
    }
    let status = try s128Current()
    h128Require(status["state"] as? String == "completed", "handover128_fresh_process_reconciles_and_finds_durable_completion")
    try s128Graves()
    h128Require(try h128Originals(s128Root).isEmpty, "handover128_completed_pair_has_no_native_unique_copy")
    let retry = try s128Retire(s128Proof())
    h128Require(retry["state"] as? String == "completed" && retry["bundle_index_sha256"] as? String == status["bundle_index_sha256"] as? String,
        "handover128_retire_retry_same_proof_is_idempotent")
} else {
    let complex = ["full_pair", "production_pair", "grave_A", "fault_A", "durability_A", "unselected_A", "unsealed_A", "unreadable_token"].contains(s128Case)
    let fixture = try h128Fixture(root: s128Root, count: s128Case == "full128" ? 128 : 1,
        missingSuccessor: complex || s128Case == "read129_scope", unmatchedLedger: complex, partialRecovery: complex,
        unselectedReservation: s128Case == "unselected_A", unsealedReservation: s128Case == "unsealed_A")
    let original = try h128Originals(s128Root)
    let witness = try s128Witness(s128Root)
    if s128Case == "full128" {
        s128Throws({
            let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s128Root, rootID: h128ID(887777), owner: s128Owner)
            _ = try quota.reserveNext(runID: h128ID(887777), index: 0, predecessorID: nil)
        }, "handover128_original_physical128_bound_still_refuses_before_handover")
    }
    if s128Case == "unreadable_token" {
        let directory = s128Root.appendingPathComponent("NGG2Cycles").appendingPathComponent(fixture.physicalIDs[0])
        let token = try FileManager.default.contentsOfDirectory(atPath: directory.path).first { $0.hasSuffix("-continuation_reservation.json") }!
        try Data("damaged prior consumed reservation".utf8).write(to: directory.appendingPathComponent(token))
        let source = try NG2CycleSpool.testRecover(rootURL: s128Root, runID: fixture.physicalIDs[0], owner: s128Owner)
        let ledger = try source.createRecoveryExport(owner: s128Owner, forceFresh: true)
        let export = ledger.recoveryExportID!
        let manifest = try ledger.commitExportManifest(exportID: export,
            bytes: JSONSerialization.data(withJSONObject: ["export_id": export], options: [.sortedKeys]))
        _ = try source.commitRecoveredPublication(owner: s128Owner, exportID: export,
            manifestSHA256: manifest.sha256, archiveSHA256: String(repeating: "d", count: 64))
        h128Require(try NG2CycleSpool.testUnpublishedRunIDs(rootURL: s128Root).isEmpty,
            "handover128_damaged_chain_has_legitimate_current_recovery_publication")
        let preserved = try h128Originals(s128Root), status = try s128Preview()
        h128Require(status["state"] as? String == "failed" && status["reason"] as? String == "integrity",
            "handover128_unreadable_consumed_reservation_is_not_silently_forgotten")
        h128Require(try h128Originals(s128Root) == preserved, "handover128_unverifiable_consumed_uuid_preserves_every_original")
    } else if s128Case == "historical_owner" {
        let newOwner = "new-authenticated-token-owner"
        h128Require(newOwner != fixture.owner, "handover128_auth_owner_differs_from_historical_owner")
        let ready = try s128Preview(owner: newOwner)
        h128Require(ready["state"] as? String == "ready" && s128Int(ready["pending_count"]) == 0,
            "handover128_strict_publication_does_not_require_current_token_owner_equal_historical_owner")
        h128Require(try s128Witness(s128Root) == witness, "handover128_rotated_owner_positive_is_readonly")
    } else if s128Case == "claim_A" || s128Case == "orphan_A" {
        try s128Write(s128Root.appendingPathComponent("test-expiry.json"), data: JSONSerialization.data(withJSONObject: [
            "inventory_sha256": NSNull(), "witness": witness], options: [.sortedKeys]))
        let selected = s128Args[4]
        NG2CycleSpoolTestHooks.beforeBoundary = { name in
            if name == selected {
                FileHandle.standardOutput.write(Data(("CRASH TEST128 " + name + "\n").utf8)); _exit(87)
            }
            return true
        }
        _ = try s128Preview()
        h128Require(false, "handover128_active_claim_cut_reached")
    } else if s128Case == "cleanup_A" {
        s128Clock = 1_000_000_000
        NG2CycleSpoolTestHooks.handoverClock = { s128Clock! }
        let ready = try s128Preview()
        try s128Write(s128Root.appendingPathComponent("test-expiry.json"), data: JSONSerialization.data(withJSONObject: [
            "inventory_sha256": s128String(ready, "inventory_sha256"), "witness": witness], options: [.sortedKeys]))
        s128Clock! += 301_000_000_000
        let selected = s128Args[4]
        NG2CycleSpoolTestHooks.beforeBoundary = { name in
            if name == selected {
                FileHandle.standardOutput.write(Data(("CRASH TEST128 " + name + "\n").utf8)); _exit(87)
            }
            return true
        }
        _ = try NG2CycleSpool.testHandoverPreview(rootURL: s128Root, operationID: h128ID(990001), owner: s128Owner,
            deadline: s128Deadline(), cancelled: { false }, progress: nil)
        h128Require(false, "handover128_expired_cleanup_fault_cut_reached")
    } else if s128Case == "expired_process_A" {
        let ready = try s128Preview()
        h128Require(ready["state"] as? String == "ready", "handover128_old_process_has_ready_unapproved_snapshot")
        try s128Write(s128Root.appendingPathComponent("test-expiry.json"), data: JSONSerialization.data(withJSONObject: [
            "inventory_sha256": s128String(ready, "inventory_sha256"), "witness": witness], options: [.sortedKeys]))
    } else if s128Case == "unpublished" {
        _ = try NG2CycleSpool.testCreate(rootURL: s128Root, runID: h128ID(60000), owner: s128Owner)
        let preserved = try h128Originals(s128Root), status = try s128Preview()
        h128Require(status["state"] as? String == "blocked" && status["reason"] as? String == "unpublished",
            "handover128_unpublished_source_blocks_whole_pair")
        h128Require(try h128Originals(s128Root) == preserved, "handover128_unpublished_keeps_every_original")
    } else if ["unsafe", "unsafe_hardlink", "unsafe_entry"].contains(s128Case) {
        let source = s128Root.appendingPathComponent(original.keys.sorted()[0])
        let name = s128Case == "unsafe_entry" ? "unrecognized-entry.bin" : ".part-"+UUID().uuidString.lowercased()
        let link = source.deletingLastPathComponent().appendingPathComponent(name)
        if s128Case == "unsafe" { try FileManager.default.createSymbolicLink(at: link, withDestinationURL: source) }
        else if s128Case == "unsafe_hardlink" { try FileManager.default.linkItem(at: source, to: link) }
        else { try Data("unknown unique bytes".utf8).write(to: link) }
        s128Denied({ try s128Preview() }, "handover128_symlink_never_becomes_custody")
        if s128Case == "unsafe" {
            h128Require(try FileManager.default.destinationOfSymbolicLink(atPath: link.path) == source.path,
                "handover128_unsafe_entry_is_retained_not_followed_or_deleted")
        } else {
            h128Require(FileManager.default.fileExists(atPath: link.path), "handover128_unsafe_unique_entry_is_not_deleted")
        }
    } else if s128Case == "quota" {
        NG2CycleSpoolTestHooks.availableBytes = 0
        s128Denied({ try s128Preview() }, "handover128_catalog_low_space_refuses_without_retirement")
        h128Require(try h128Originals(s128Root) == original, "handover128_catalog_low_space_preserves_originals")
    } else if s128Case.hasPrefix("read129_") {
        let ready = try s128Preview()
        h128Require(ready["state"] as? String == "ready", "handover129_read_fixture_has_published_inventory")
        let files = try s129CatalogFiles(ready), identity = s128String(ready, "inventory_sha256")
        let target = files.first { $0.relative.hasSuffix(".rgba") }!
        let targetURL = s128Root.appendingPathComponent(target.relative)
        let targetBytes = try Data(contentsOf: targetURL)
        h128Require(targetBytes.count > 2*65536 && h128SHA(targetBytes) == target.digest,
            "handover129_target_has_bytes_outside_requested_chunk")
        if s128Case == "read129_scope" {
            #if NG2_HANDOVER129_READ_PROBE
            let selected = [target, files.first { $0.relative.hasSuffix(".png") && $0.bytes > 2*65536 }!,
                files.first { $0.relative.hasSuffix(".json") && $0.bytes > 0 && $0.bytes < 65536 }!]
            h128Require(files.contains { $0.source == target.source && $0.relative != target.relative && $0.relative.hasSuffix(".rgba") },
                "handover129_scope_has_distinct_sibling_raw_and_large_png_and_metadata")
            var observations: [[String: Any]] = []
            for item in selected {
                let source = try Data(contentsOf: s128Root.appendingPathComponent(item.relative))
                let offsets = item.bytes > 2*65536 ? [0, 65536, ((item.bytes-1)/65536)*65536] : [0]
                for offset in offsets {
                    Handover129ReadProbe.originalBytes = [:]; Handover129ReadProbe.active = true
                    let chunk = try s129Read(item, identity: identity, offset: offset)
                    Handover129ReadProbe.active = false
                    let reads = Handover129ReadProbe.originalBytes
                    s129CorrectChunk(chunk, item: item, identity: identity, offset: offset, original: source)
                    h128Require(try s128Witness(s128Root) == witness && h128Originals(s128Root) == original,
                        "handover129_correct_chunk_preserves_every_original_before_read_volume_assertion")
                    let selectedBytes = reads[item.relative] ?? 0
                    let siblings = reads.filter { $0.key != item.relative }.reduce(0) { $0+$1.value }
                    observations.append(["file": item.relative, "offset": offset, "selected_bytes": selectedBytes,
                        "expected_full_file_bytes": item.bytes, "all_sibling_bytes": siblings, "reads": reads])
                    print("EVIDENCE HANDOVER129 positive_correct_chunk_and_all_originals_unchanged")
                    print("EVIDENCE HANDOVER129 read_bytes="+String(data: try JSONSerialization.data(withJSONObject: observations.last!,
                        options: [.sortedKeys, .withoutEscapingSlashes]), encoding: .utf8)!)
                    h128Require(siblings == 0, "handover129_chunk_does_not_reread_any_sibling_original")
                    h128Require(selectedBytes == item.bytes, "handover129_each_chunk_still_reads_full_selected_file")
                }
            }
            h128Require(observations.count == 7, "handover129_raw_png_and_tiny_metadata_use_fresh_store_on_every_chunk")
            #else
            h128Require(false, "handover129_scope_requires_explicit_read_probe_executable")
            #endif
        } else {
            s129CorrectChunk(try s129Read(target, identity: identity, offset: 0), item: target,
                identity: identity, offset: 0, original: targetBytes)
            h128Require(try s128Witness(s128Root) == witness && h128Originals(s128Root) == original,
                "handover129_mutation_fixture_first_reads_exact_original_without_writes")
            let retained = s128Root.appendingPathComponent("retained-original")
            if s128Case == "read129_changed" {
                let handle = try FileHandle(forWritingTo: targetURL)
                try handle.seek(toOffset: UInt64(targetBytes.count-1))
                try handle.write(contentsOf: Data([targetBytes.last! ^ 1])); try handle.synchronize(); try handle.close()
            } else if s128Case == "read129_mode" {
                h128Require(chmod(targetURL.path, 0o400) == 0, "handover129_mode_change_applied")
            } else if s128Case == "read129_ctime" {
                let handle = try FileHandle(forWritingTo: targetURL)
                try handle.write(contentsOf: Data([targetBytes[0]])); try handle.synchronize(); try handle.close()
                h128Require(try Data(contentsOf: targetURL) == targetBytes, "handover129_ctime_change_preserves_full_bytes")
                h128Require(try s128Witness(s128Root) != witness, "handover129_same_inode_same_size_ctime_actually_changed")
            } else if ["read129_replace", "read129_symlink", "read129_hardlink"].contains(s128Case) {
                try FileManager.default.moveItem(at: targetURL, to: retained)
                if s128Case == "read129_replace" { try s128Write(targetURL, data: targetBytes) }
                else if s128Case == "read129_symlink" {
                    try FileManager.default.createSymbolicLink(at: targetURL, withDestinationURL: retained)
                } else { try FileManager.default.linkItem(at: retained, to: targetURL) }
            } else if ["read129_directory", "read129_directory_symlink"].contains(s128Case) {
                let directory = targetURL.deletingLastPathComponent()
                try FileManager.default.moveItem(at: directory, to: retained)
                if s128Case == "read129_directory" { try FileManager.default.copyItem(at: retained, to: directory) }
                else { try FileManager.default.createSymbolicLink(at: directory, withDestinationURL: retained) }
            } else { h128Require(false, "handover129_known_read_mutation_case") }
            let changedWitness = try s128Witness(s128Root), changedOriginals = try h128Originals(s128Root)
            s128Throws({ _ = try s129Read(target, identity: identity, offset: 65536) },
                "handover129_changed_target_or_source_is_rejected_"+s128Case)
            h128Require(try s128Witness(s128Root) == changedWitness && h128Originals(s128Root) == changedOriginals,
                "handover129_rejected_read_does_not_modify_or_retire_any_original")
            h128Require(try s128Current()["state"] as? String == "ready",
                "handover129_read_rejection_does_not_grant_custody_or_retirement")
        }
    } else if s128Case == "expired" || s128Case == "expired_cleanup" {
        s128Clock = 1_000_000_000
        NG2CycleSpoolTestHooks.handoverClock = { s128Clock! }
        let first = try s128Preview(), firstExpiry = s128Number(first, "expires_at_ns")
        s128Clock! += 1_000_000_000
        let observed = try s128Current()
        h128Require(s128Int(observed["expires_at_ns"]) == firstExpiry, "handover128_status_never_renews_idle_deadline")
        let identity = s128String(first, "inventory_sha256")
        _ = try NG2CycleSpool.testHandoverInventory(rootURL: s128Root, operationID: s128Operation,
            owner: s128Owner, inventorySHA: identity, offset: 0)
        let advancedExpiry = s128Number(try s128Current(), "expires_at_ns")
        s128Clock! += 1_000_000_000
        _ = try NG2CycleSpool.testHandoverInventory(rootURL: s128Root, operationID: s128Operation,
            owner: s128Owner, inventorySHA: identity, offset: 0)
        h128Require(s128Int(try s128Current()["expires_at_ns"]) == advancedExpiry, "handover128_repeated_range_never_renews_idle_deadline")
        s128Clock! += 301_000_000_000
        h128Require(try s128Current()["reason"] as? String == "expired", "handover128_idle_deadline_expires_without_sleep")
        if s128Case == "expired_cleanup" {
            let other = h128ID(990001)
            let next = try NG2CycleSpool.testHandoverPreview(rootURL: s128Root, operationID: other, owner: s128Owner,
                deadline: s128Deadline(), cancelled: { false }, progress: nil)
            s128Status(next, operationID: other)
            h128Require(next["state"] as? String == "ready", "handover128_expired_unapproved_scratch_can_be_reclaimed_for_one_new_catalog")
            let old = try s128Current()
            h128Require(old["state"] as? String == "blocked" && old["reason"] as? String == "expired"
                && old["inventory_sha256"] as? String == identity,
                "handover128_expired_operation_keeps_compact_original_binding")
            let busy = try s128Preview()
            h128Require(busy["state"] as? String == "blocked" && busy["reason"] as? String == "busy",
                "handover128_old_operation_cannot_evict_other_unexpired_catalog")
            h128Require(try s128ScratchBytes(s128Root) <= 129*1024*1024, "handover128_expired_cleanup_keeps_one_catalog_budget")
        } else {
            let refreshed = try s128Preview()
            h128Require(refreshed["state"] as? String == "ready" && refreshed["inventory_sha256"] as? String == identity
                && s128Number(refreshed, "expires_at_ns") > advancedExpiry, "handover128_same_owner_operation_revalidates_only_same_snapshot")
        }
        h128Require(try h128Originals(s128Root) == original, "handover128_expiry_refresh_is_readonly")
    } else if s128Case == "progress_resume" {
        s128Clock = 1_000_000_000
        NG2CycleSpoolTestHooks.handoverClock = { s128Clock! }
        let first = try s128Preview(), identity = s128String(first, "inventory_sha256")
        var offset = 0, catalog = Data()
        while offset < s128Number(first, "inventory_bytes") {
            let page = try NG2CycleSpool.testHandoverInventory(rootURL: s128Root, operationID: s128Operation,
                owner: s128Owner, inventorySHA: identity, offset: offset)
            catalog.append(Data(base64Encoded: s128String(page, "data_base64"))!)
            offset = s128Number(page, "next_offset")
        }
        let rows = try catalog.split(separator: 10).map { try JSONSerialization.jsonObject(with: Data($0)) as! [String: Any] }
        let files = rows.filter { $0["kind"] as? String == "file" && (s128Int($0["bytes"]) ?? 0) > 0 }
        h128Require(files.count > 1, "handover128_progress_fixture_has_skippable_prefix")
        let last = files.last!, earlier = files.first!
        func read(_ row: [String: Any]) throws {
            _ = try NG2CycleSpool.testHandoverChunk(rootURL: s128Root, operationID: s128Operation,
                owner: s128Owner, inventorySHA: identity, sourceID: s128String(row, "source_id"),
                artifactID: s128String(row, "artifact_id"), offset: 0)
        }
        s128Clock! += 200_000_000_000
        try read(last)
        let advanced = s128Number(try s128Current(), "expires_at_ns")
        h128Require(advanced == s128Clock! + 300_000_000_000,
            "handover128_resume_later_catalog_file_renews_readonly_idle_ttl")
        s128Clock! += 1_000_000_000
        try read(last); try read(earlier)
        h128Require(s128Number(try s128Current(), "expires_at_ns") == advanced,
            "handover128_resume_repeat_or_older_file_does_not_renew_ttl")
        s128Clock! += 200_000_000_000
        let refreshed = try s128Preview()
        h128Require(refreshed["state"] as? String == "ready" && refreshed["inventory_sha256"] as? String == identity,
            "handover128_active_same_sha_preview_fully_revalidates_and_refreshes")
        let refreshedExpiry = s128Number(refreshed, "expires_at_ns")
        s128Clock! += 1_000_000_000
        try read(last); try read(earlier)
        h128Require(s128Number(try s128Current(), "expires_at_ns") == refreshedExpiry,
            "handover128_same_sha_refresh_preserves_file_progress_highwater")
        h128Require(try s128Witness(s128Root) == witness && h128Originals(s128Root) == original,
            "handover128_resume_progress_and_refresh_preserve_all_originals")
    } else {
        let ready = try s128Preview()
        if ready["state"] as? String != "ready" {
            print("EVIDENCE HANDOVER128 preview_status=" + String(data: try JSONSerialization.data(withJSONObject: ready, options: [.sortedKeys]), encoding: .utf8)!)
        }
        h128Require(ready["state"] as? String == "ready", "handover128_preview_ready_for_published_pair")
        h128Require(try s128Witness(s128Root) == witness, "handover128_preview_preserves_original_inodes_modes_and_ctimes")
        h128Require(try s128ScratchBytes(s128Root) <= 129*1024*1024, "handover128_single_catalog_current_scratch_is_bounded")
        if s128Case == "one_active" {
            let other = h128ID(990001)
            let refused = try NG2CycleSpool.testHandoverPreview(rootURL: s128Root, operationID: other, owner: s128Owner,
                deadline: s128Deadline(), cancelled: { false }, progress: nil)
            s128Status(refused, operationID: other)
            h128Require(refused["state"] as? String == "blocked" && refused["reason"] as? String == "busy",
                "handover128_unexpired_catalog_cannot_be_evicted_by_new_operation")
            h128Require(try s128Current()["inventory_sha256"] as? String == ready["inventory_sha256"] as? String,
                "handover128_original_operation_binding_unchanged")
            h128Require(try s128Witness(s128Root) == witness, "handover128_one_active_rejection_is_readonly")
        } else if s128Case == "invalid_read" {
            let identity = s128String(ready, "inventory_sha256")
            s128Throws({ _ = try NG2CycleSpool.testHandoverInventory(rootURL: s128Root, operationID: s128Operation,
                owner: s128Owner, inventorySHA: identity, offset: 1) }, "handover128_unaligned_inventory_range_refused")
            s128Throws({ _ = try NG2CycleSpool.testHandoverInventory(rootURL: s128Root, operationID: s128Operation,
                owner: s128Owner, inventorySHA: String(repeating: "f", count: 64), offset: 0) },
                "handover128_foreign_inventory_sha_refused")
            s128Throws({ _ = try NG2CycleSpool.testHandoverChunk(rootURL: s128Root, operationID: s128Operation,
                owner: s128Owner, inventorySHA: identity, sourceID: String(repeating: "f", count: 64),
                artifactID: String(repeating: "e", count: 64), offset: 0) }, "handover128_unknown_source_artifact_refused")
            h128Require(try s128Witness(s128Root) == witness, "handover128_invalid_reads_do_not_mutate_originals")
        } else if s128Case == "wrong_owner" {
            let proof = try s128Download(ready, expected: original)
            let before = try s128Current()
            let concealed = try s128Current(owner: "another-authenticated-owner")
            h128Require(concealed["state"] as? String == "unavailable" && concealed["reason"] as? String == "not_found"
                && concealed["inventory_sha256"] is NSNull && concealed["source_count"] is NSNull,
                "handover128_foreign_owner_does_not_learn_operation_or_extend_deadline")
            s128Denied({ try s128Retire(proof, owner: "another-authenticated-owner") },
                "handover128_foreign_owner_cannot_retire_verified_bundle")
            h128Require(s128Int(try s128Current()["expires_at_ns"]) == s128Int(before["expires_at_ns"]),
                "handover128_foreign_owner_never_changes_catalog_deadline")
            h128Require(try h128Originals(s128Root) == original, "handover128_foreign_owner_cannot_modify_originals")
        } else {
            let proof = try s128Download(ready, expected: original)
            if ["resolver_A", "resolver_cut_A", "resolver_unsynced_A"].contains(s128Case) {
                try s128Write(s128Root.appendingPathComponent("test-resolver.json"),
                    data: JSONSerialization.data(withJSONObject: witness, options: [.sortedKeys]))
                s128Throws({ _ = try s128Resolve(proof, owner: "different-authenticated-owner") },
                    "handover128_foreign_owner_cannot_close_an_unaccepted_operation")
                h128Require(try s128Current()["state"] as? String == "ready", "handover128_plain_status_does_not_close_operation")
                if s128Case == "resolver_cut_A" {
                    let selected = s128Args[4]
                    NG2CycleSpoolTestHooks.beforeBoundary = { name in
                        if name == selected {
                            FileHandle.standardOutput.write(Data(("CRASH TEST128 " + name + "\n").utf8)); _exit(87)
                        }
                        return true
                    }
                } else if s128Case == "resolver_unsynced_A" {
                    let selected = s128Args[4]
                    var hit = false, refused = false
                    NG2CycleSpoolTestHooks.beforeBoundary = { name in
                        if name == selected { hit = true; return false }; return true
                    }
                    do { _ = try s128Resolve(proof) } catch { refused = true }
                    h128Require(hit && refused, "handover128_unsynced_closed_receipt_does_not_report_success")
                    h128Require(try s128Witness(s128Root) == witness, "handover128_unsynced_closed_receipt_never_deletes_raw")
                    print("PASS TEST128 Spool " + s128Case); exit(0)
                }
                s128Closed(try s128Resolve(proof), proof: proof)
                h128Require(s128Case != "resolver_cut_A", "handover128_closed_receipt_crash_boundary_reached")
                s128Closed(try s128Preview(), proof: proof)
                s128Closed(try s128Retire(proof), proof: proof)
                h128Require(try h128Originals(s128Root) == original, "handover128_closing_unaccepted_operation_never_deletes_originals")
            } else if ["changed", "mode_changed", "ctime_changed"].contains(s128Case) {
                if s128Case == "changed" {
                    let source = try NG2CycleSpool.testRecover(rootURL: s128Root, runID: fixture.physicalIDs[0], owner: s128Owner)
                    _ = try source.createRecoveryExport(owner: s128Owner, forceFresh: true)
                } else {
                    let path = s128Root.appendingPathComponent(original.keys.sorted()[0])
                    if s128Case == "mode_changed" {
                        try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o400)], ofItemAtPath: path.path)
                    } else {
                        try FileManager.default.setAttributes([.modificationDate: Date(timeIntervalSince1970: 12345)], ofItemAtPath: path.path)
                    }
                }
                let preserved = try h128Originals(s128Root)
                s128Denied({ try s128Retire(proof) }, "handover128_fresh_commit_rejects_changed_original_set_or_attributes")
                h128Require(try h128Originals(s128Root) == preserved, "handover128_stale_custody_never_deletes_new_or_changed_originals")
            } else if s128Case == "wrong_proof" {
                var changed = proof; changed["file_count"] = s128Number(proof, "file_count")+1
                s128Denied({ try s128Retire(changed) }, "handover128_wrong_proof_counts_do_not_authorize")
                changed = proof; changed["inventory_sha256"] = String(repeating: "f", count: 64)
                s128Denied({ try s128Retire(changed) }, "handover128_wrong_proof_snapshot_does_not_authorize")
                changed = proof; changed["extra"] = true
                s128Denied({ try s128Retire(changed) }, "handover128_extra_proof_key_does_not_authorize")
                h128Require(try h128Originals(s128Root) == original, "handover128_invalid_proof_keeps_whole_pair")
            } else {
                try s128SaveIDs(fixture)
                if s128Case == "fault_A" {
                    let selected = s128Args[4]
                    NG2CycleSpoolTestHooks.beforeBoundary = { name in
                        if name == selected {
                            FileHandle.standardOutput.write(Data(("CRASH TEST128 " + name + "\n").utf8))
                            _exit(87)
                        }
                        return true
                    }
                }
                // The durable bundle is reverified before refresh. Refresh is
                // read-only and must not silently bind a changed original set.
                try s128ProofProcess("--verify-proof")
                let refreshed = try s128Preview()
                h128Require(refreshed["inventory_sha256"] as? String == ready["inventory_sha256"] as? String,
                    "handover128_precommit_refresh_keeps_exact_original_inventory")
                if s128Case == "durability_A" {
                    let selected = s128Args[4]
                    var hit = false, refused = false
                    NG2CycleSpoolTestHooks.beforeBoundary = { name in
                        if name == selected { hit = true; return false }; return true
                    }
                    do { _ = try s128Retire(proof) } catch { refused = true }
                    h128Require(hit && refused, "handover128_visible_but_unsynced_metadata_failure_is_not_success")
                    h128Require(try s128Current()["state"] as? String == "retiring",
                        "handover128_unsynced_metadata_retry_preserves_accepted_journal_priority")
                    print("PASS TEST128 Spool " + s128Case); exit(0)
                }
                let retired = try s128Retire(proof)
                h128Require(s128Case != "fault_A", "handover128_requested_crash_boundary_was_reached")
                h128Require(retired["state"] as? String == "completed" && retired["phase"] as? String == "done"
                    && retired["bundle_index_sha256"] as? String == proof["bundle_index_sha256"] as? String,
                    "handover128_completed_only_after_durable_custody_and_reclamation")
                h128Require(try h128Originals(s128Root).isEmpty, "handover128_reclaims_native_pair_without_losing_host_originals")
                try s128ProofProcess("--verify-proof")
                try s128Graves()
            }
        }
    }
}
print("PASS TEST128 Spool " + s128Case)
