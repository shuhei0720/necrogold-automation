// Public Runtime.handle only, using procedural files and the real filesystem.
// The unchanged TEST116 helpers precede this file in the temporary executable.
// No game, input, cancellation, capture or notification API is invoked here.
#if canImport(Darwin)
import Darwin
#endif

func checkHandover128(_ condition: Bool, _ label: String) {
    if !condition { print("FAIL " + label); exit(1) }
}

struct HandoverSnapshot128: Equatable {
    var rows: [String: String] = [:]
    var files = 0
    var bytes = 0
}

func snapshotHandover128() throws -> HandoverSnapshot128 {
    var result = HandoverSnapshot128()
    for fixedRoot in ["NGG2Cycles", "NGG2RecoveryExports"] {
        let base = root116.appendingPathComponent(fixedRoot)
        if !FileManager.default.fileExists(atPath: base.path) { continue }
        let paths = [base] + (FileManager.default.enumerator(at: base,
            includingPropertiesForKeys: [.isDirectoryKey])?.allObjects as? [URL] ?? [])
        for path in paths {
            let name = String(path.path.dropFirst(root116.path.count + 1))
            var attributes = stat()
            checkHandover128(lstat(path.path, &attributes) == 0, "handover128_original_entry_is_statable")
            let identity = [String(attributes.st_dev), String(attributes.st_ino),
                String(attributes.st_uid), String(attributes.st_mode)].joined(separator: ":")
            if attributes.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR) {
                result.rows[name] = "directory:" + identity
            } else {
                checkHandover128(attributes.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG),
                    "handover128_original_entries_are_directories_or_regular_files")
                let bytes = try Data(contentsOf: path)
                result.rows[name] = "file:" + identity + ":" + String(bytes.count) + ":" + hash116(bytes)
                result.files += 1; result.bytes += bytes.count
            }
        }
    }
    return result
}

func handoverPayload128(_ answer: ([String: JSONValue]?, JSONRPCError?), operation: String) -> [String: JSONValue]? {
    guard answer.1 == nil, let value = answer.0,
          Set(value.keys) == ["schema", "run_id", "profile", "mode", "payload"],
          value["schema"] == .string("ngg2-irregular-cycle-v1"),
          value["run_id"] == .string(operation),
          value["profile"] == .string("normal-1-1-irregular-v1"),
          value["mode"] == .string("storage_handover"),
          let payload = value["payload"]?.objectValue,
          Set(payload.keys) == ["schema", "operation_id", "state", "phase", "reason",
              "inventory_sha256", "inventory_bytes", "cycles_count", "recovery_count", "source_count",
              "file_count", "byte_count", "pending_count", "bundle_index_sha256", "bundle_index_bytes",
              "volume_count", "restart_required", "expires_at_ns"],
          payload["schema"] == .string("ngg2-storage-handover-v1"),
          payload["operation_id"] == .string(operation) else { return nil }
    return payload
}

let selectedHandover128 = CommandLine.arguments.dropFirst().first ?? "preview128"
checkHandover128(selectedHandover128 == "preview128", "handover128_known_public_fixture")
NG2Fake.reset(.empty)
let beganHandover128 = DispatchTime.now().uptimeNanoseconds
for _ in 0..<128 { try autoreleasepool { try export116() } }
let originalHandover128 = try snapshotHandover128()
checkHandover128(try NG2CycleSpool.testUnpublishedRunIDs(rootURL: root116).isEmpty,
    "handover128_all128_sources_have_strict_verified_publication")
checkHandover128(try FileManager.default.contentsOfDirectory(atPath:
    root116.appendingPathComponent("NGG2Cycles").path).count == 128,
    "handover128_reproduces_actual_physical128_boundary")
var volumeHandover128 = statfs()
checkHandover128(statfs(root116.path, &volumeHandover128) == 0
    && UInt64(volumeHandover128.f_bavail) * UInt64(volumeHandover128.f_bsize) >= 156 * 1024 * 1024,
    "handover128_actual_volume_has_at_least_one156MiB_slot")
let unusedHandover128 = id116()
let quotaHandover128 = try NG2CycleSpool.testCreateCampaignQuota(rootURL: root116,
    rootID: unusedHandover128, owner: owner116)
var refusedHandover128 = false
do { _ = try quotaHandover128.reserveNext(runID: unusedHandover128, index: 0, predecessorID: nil) }
catch NG2CycleSpool.Failure.limit(let code) { refusedHandover128 = code == "campaign-namespace" }
catch { }
checkHandover128(refusedHandover128, "handover128_original128_limit_remains_enforced")
checkHandover128(try snapshotHandover128() == originalHandover128,
    "handover128_strict_scan_and_refusal_preserve_all_original_bytes_modes_and_inodes")
NG2RuntimeCycleTestHooks.spoolRoot = root116
let runtimeHandover128 = NG2Runtime.shared
let operationHandover128 = id116()
var paramsHandover128: [String: JSONValue] = ["run_id": .string(operationHandover128),
    "mode": .string("storage_handover"), "action": .string("preview"),
    "_necro_owner": .string("fixture-owner")]
let previewHandover128 = runtimeHandover128.handle(method: "necro_native_irregular", params: paramsHandover128)
checkHandover128(try snapshotHandover128() == originalHandover128,
    "handover128_public_preview_preserves_all_original_bytes_modes_and_inodes")
checkHandover128(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.paths().isEmpty,
    "handover128_public_preview_has_no_capture_activation_or_game_input")
print("EVIDENCE HANDOVER128 baseline_count=128 strict_publication=true original_files="
    + String(originalHandover128.files) + " original_bytes=" + String(originalHandover128.bytes)
    + " preview_error=" + String(previewHandover128.1?.code ?? 0))
var payloadHandover128 = handoverPayload128(previewHandover128, operation: operationHandover128)
// The exact old public API returns unsupported mode here. This assertion is
// the meaningful preimplementation Red, not a future API or compiler failure.
checkHandover128(payloadHandover128 != nil, "handover128_preview_has_readonly_ready_catalog")
paramsHandover128["action"] = .string("status")
let waitUntilHandover128 = DispatchTime.now().uptimeNanoseconds + 300_000_000_000
while payloadHandover128?["state"] != .string("ready") && DispatchTime.now().uptimeNanoseconds < waitUntilHandover128 {
    guard payloadHandover128?["state"] == .string("queued") else { break }
    Thread.sleep(forTimeInterval: 0.02)
    payloadHandover128 = handoverPayload128(runtimeHandover128.handle(
        method: "necro_native_irregular", params: paramsHandover128), operation: operationHandover128)
}
let digestHandover128 = payloadHandover128?["inventory_sha256"]?.stringValue ?? ""
checkHandover128(payloadHandover128?["state"] == .string("ready")
    && payloadHandover128?["phase"] == .string("transfer")
    && payloadHandover128?["reason"] == .string("none")
    && payloadHandover128?["cycles_count"] == .int(128)
    && payloadHandover128?["recovery_count"] == .int(0)
    && payloadHandover128?["source_count"] == .int(128)
    && payloadHandover128?["pending_count"] == .int(0)
    && payloadHandover128?["file_count"] == .int(originalHandover128.files)
    && payloadHandover128?["byte_count"] == .int(originalHandover128.bytes)
    && (payloadHandover128?["inventory_bytes"]?.intValue ?? 0) > 0
    && (payloadHandover128?["inventory_bytes"]?.intValue ?? Int.max) <= 129 * 1024 * 1024
    && payloadHandover128?["bundle_index_sha256"] == .null
    && payloadHandover128?["bundle_index_bytes"] == .null
    && payloadHandover128?["volume_count"] == .null
    && payloadHandover128?["restart_required"] == .bool(false)
    && (payloadHandover128?["expires_at_ns"]?.intValue ?? 0) > 0
    && digestHandover128.utf8.count == 64
    && digestHandover128.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
    "handover128_ready_catalog_binds_all128_sources_and_exact_original_file_bytes")
checkHandover128(try snapshotHandover128() == originalHandover128,
    "handover128_completed_preview_preserves_all_original_bytes_modes_and_inodes")
checkHandover128(!runtimeHandover128.hasLease && NG2Fake.requests == 0
    && NG2Fake.countTouches() == 0 && NG2Fake.paths().isEmpty,
    "handover128_ready_preview_releases_exclusion_and_has_zero_game_authority")
print("EVIDENCE HANDOVER128 elapsed_ns=" + String(DispatchTime.now().uptimeNanoseconds - beganHandover128))
print("PASS TEST128 handover preview128")
