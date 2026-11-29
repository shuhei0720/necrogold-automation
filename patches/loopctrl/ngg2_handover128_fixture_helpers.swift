// Procedural full-byte evidence, using only existing Spool APIs. No game input.
import Foundation
import CryptoKit
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif

func h128Require(_ value: Bool, _ label: String) {
    if !value { print("FAIL " + label); exit(1) }
}
func h128ID(_ value: Int) -> String { String(format: "%032x", value) }
func h128SHA(_ data: Data) -> String {
    SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
}
func h128Directory(_ url: URL) throws {
    try FileManager.default.createDirectory(at: url, withIntermediateDirectories: true,
        attributes: [.posixPermissions: NSNumber(value: 0o700)])
}
struct HandoverOriginal128: Equatable {
    let bytes: Int
    let sha: String
    let mode: Int
}
// Foundation may present the same Mac directory as /var or /private/var,
// including after resolvingSymlinksInPath. Derive the lexical descendant
// components up to the actual root inode instead of subtracting path lengths.
func h128RelativePath(_ path: URL, root: URL) -> String {
    var boundary = stat()
    h128Require(lstat(root.path, &boundary) == 0 && boundary.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR),
        "handover128_relative_root_is_existing_directory")
    var cursor = path, components: [String] = []
    for depth in 0..<32 {
        var current = stat()
        h128Require(lstat(cursor.path, &current) == 0, "handover128_relative_entry_exists")
        if current.st_dev == boundary.st_dev && current.st_ino == boundary.st_ino {
            return components.reversed().joined(separator: "/")
        }
        if depth > 0 {
            h128Require(current.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR), "handover128_relative_ancestor_is_directory")
        }
        let name = cursor.lastPathComponent, parent = cursor.deletingLastPathComponent()
        h128Require(!name.isEmpty && name != "." && name != ".." && name != "/" && parent.path != cursor.path,
            "handover128_relative_entry_is_beneath_root")
        components.append(name); cursor = parent
    }
    h128Require(false, "handover128_relative_depth_is_bounded")
    return ""
}
func h128Originals(_ root: URL) throws -> [String: HandoverOriginal128] {
    var result: [String: HandoverOriginal128] = [:]
    for kind in ["NGG2Cycles", "NGG2RecoveryExports"] {
        let directory = root.appendingPathComponent(kind)
        guard FileManager.default.fileExists(atPath: directory.path) else { continue }
        let entries = FileManager.default.enumerator(at: directory, includingPropertiesForKeys: [.isRegularFileKey])!
        for case let path as URL in entries {
            try autoreleasepool {
                let attributes = try FileManager.default.attributesOfItem(atPath: path.path)
                guard attributes[.type] as? FileAttributeType == .typeRegular else { return }
                let relative = h128RelativePath(path, root: root)
                let bytes = try Data(contentsOf: path)
                result[relative] = HandoverOriginal128(bytes: bytes.count,
                    sha: h128SHA(bytes), mode: (attributes[.posixPermissions] as? NSNumber)?.intValue ?? -1)
            }
        }
    }
    return result
}
struct HandoverFixture128 {
    let root: URL
    let owner: String
    let physicalIDs: [String]
    let missingSuccessorIDs: [String]
}
private func h128Controller(_ qualified: Bool) -> [String: Any] {
    ["abi_version": 1, "enabled": true, "successor_floor": false, "qualified": qualified,
     "root_deadline_ns": UInt64(2_881_000_000_000), "qualified_ns": qualified ? UInt64(1_000_000_005) : 0,
     "parent_deadline_ns": qualified ? UInt64(1_000_000_006) : 0,
     "old_job_id": qualified ? 1 : 0, "restart_command_id": qualified ? 2 : 0,
     "new_floor_capture_id": qualified ? 3 : 0, "source_capture_id": qualified ? 4 : 0,
     "source_start_ns": qualified ? UInt64(1_000_000_003) : 0, "source_prefix": qualified ? 2 : 0]
}
private func h128Raw() -> Data {
    var data = Data(count: NG2CycleSpool.rasterBytes)
    data.withUnsafeMutableBytes { pointer in
        let bytes = pointer.bindMemory(to: UInt8.self)
        for index in stride(from: 3, to: bytes.count, by: 4) { bytes[index] = 255 }
    }
    return data
}
private func h128Manifest(_ store: NG2CycleSpool, exportID: String) throws -> NG2CycleSpool.ManifestRef {
    let bytes = try JSONSerialization.data(withJSONObject: ["export_id": exportID], options: [.sortedKeys])
    return try store.commitExportManifest(exportID: exportID, bytes: bytes)
}

// All old APIs. The deliberately small manifest exercises existing strict
// Spool receipt/manifest binding, not a replay of a complete game manifest.
func h128Fixture(root: URL, owner: String = "fixture-owner", count: Int = 1,
                 missingSuccessor: Bool = false, unmatchedLedger: Bool = false,
                 partialRecovery: Bool = false, unselectedReservation: Bool = false,
                 unsealedReservation: Bool = false) throws -> HandoverFixture128 {
    h128Require((1...128).contains(count), "handover128_fixture_physical_bound")
    try h128Directory(root)
    NG2CycleSpoolTestHooks.availableBytes = UInt64(4) * 1024 * 1024 * 1024
    var physical: [String] = [], missing: [String] = []
    let raw = h128Raw()
    for index in 1...count {
        try autoreleasepool {
            let id = h128ID(index), clock = h128ID(1000 + index)
            let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: root, rootID: id, owner: owner)
            let token = try quota.reserveNext(runID: id, index: 0, predecessorID: nil)
            let provenance: [String: Any] = ["native_profile": "normal-1-1-irregular-v1", "clock_id": clock,
                "continuous_campaign": ["schema": "ngg2-continuous-child-v1", "root_id": id,
                    "index": 0, "predecessor_id": NSNull(), "root_started_ns": UInt64(1_000_000_000),
                    "root_deadline_ns": UInt64(2_881_000_000_000)]]
            let store = try NG2CycleSpool.testCreate(rootURL: root, runID: id, owner: owner,
                provenance: provenance, quota: quota, reservation: token)
            let qualified = missingSuccessor && index == 1
            var successor: NG2CycleSpool.Reservation?
            if qualified {
                let nextID = h128ID(9000)
                successor = try quota.reserveNext(runID: nextID, index: 1, predecessorID: id)
                _ = try store.commitRecord(kind: "continuation_reservation", cycle: 0, payload: successor!.payload)
                missing.append(nextID)
            }
            var metadata: [String: Any] = ["generation": 1, "stable_prefix": true,
                "capture_start_ns": UInt64(1_000_000_001), "capture_end_ns": UInt64(1_000_000_002),
                "completed_prefix_start": 2, "completed_prefix_end": 2,
                "inflight_start": false, "inflight_end": false]
            _ = try store.commitFrame(captureID: 3, rgba: raw, metadata: metadata)
            if qualified {
                metadata["capture_start_ns"] = UInt64(1_000_000_003)
                metadata["capture_end_ns"] = UInt64(1_000_000_004)
                _ = try store.commitFrame(captureID: 4, rgba: raw, metadata: metadata)
            }
            let controller = h128Controller(qualified)
            let terminal = try store.commitRecord(kind: "terminal", cycle: 0,
                payload: ["controller": ["terminal": 1, "input_state": 0, "current_command_id": 0,
                    "continuous_campaign": controller]])
            if unsealedReservation && index == 1 {
                // Valid durable reservation followed by process loss before
                // any seal. Current recovery publication, with input=false,
                // binds this exact original snapshot without repairing it.
                let source = try NG2CycleSpool.testRecover(rootURL: root, runID: id, owner: owner)
                let ledger = try source.createRecoveryExport(owner: owner, forceFresh: true)
                let exportID = ledger.recoveryExportID!, manifest = try h128Manifest(ledger, exportID: exportID)
                _ = try source.commitRecoveredPublication(owner: owner, exportID: exportID,
                    manifestSHA256: manifest.sha256, archiveSHA256: String(repeating: "c", count: 64))
                physical.append(id)
                return
            }
            _ = try store.sealContinuation(rootID: id, index: 0, predecessorID: nil, clockID: clock,
                terminal: terminal, continuation: controller, successor: unselectedReservation ? nil : successor)
            if unmatchedLedger && index == 1 {
                // This ledger binds a real earlier source snapshot. Subsequent
                // PNG/manifest/publication files make it unmatched, not unsafe.
                let olderSource = try NG2CycleSpool.testRecover(rootURL: root, runID: id, owner: owner)
                _ = try olderSource.createRecoveryExport(owner: owner, forceFresh: true)
            }
            let first = try store.frames()[0]
            _ = try store.commitPNG(captureID: first.captureID, bytes: NG2CycleSpool.storedPNG(rgba: raw),
                metadata: ["raw_sha256": first.rawSHA256])
            let exportID = h128ID(2000 + index), manifest = try h128Manifest(store, exportID: exportID)
            _ = try store.commitPublication(exportID: exportID, manifestSHA256: manifest.sha256,
                archiveSHA256: String(repeating: "a", count: 64))
            physical.append(id)
        }
    }
    if partialRecovery {
        h128Require(count < 128, "handover128_partial_source_fits_physical_limit")
        let id = h128ID(count + 1)
        try autoreleasepool {
            _ = try NG2CycleSpool.testCreate(rootURL: root, runID: id, owner: owner)
            let directory = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
            let partial = directory.appendingPathComponent(".part-" + UUID().uuidString.lowercased())
            try Data("uncommitted original bytes".utf8).write(to: partial)
            try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: partial.path)
            let empty = directory.appendingPathComponent(".publication-pending")
            try Data().write(to: empty)
            try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: empty.path)
            let source = try NG2CycleSpool.testRecover(rootURL: root, runID: id, owner: owner)
            h128Require(source.diagnosticInterrupted, "handover128_partial_source_is_diagnostic")
            let ledger = try source.createRecoveryExport(owner: owner, forceFresh: true)
            let exportID = ledger.recoveryExportID!, manifest = try h128Manifest(ledger, exportID: exportID)
            _ = try source.commitRecoveredPublication(owner: owner, exportID: exportID,
                manifestSHA256: manifest.sha256, archiveSHA256: String(repeating: "b", count: 64))
            let siblings = try source.recoveryExports(owner: owner)
            h128Require(try siblings.contains { try $0.records().last?.kind == "published" && $0.exportManifest() == nil },
                "handover128_real_receipt_only_sibling_present")
        }
        physical.append(id)
    }
    h128Require(try NG2CycleSpool.testUnpublishedRunIDs(rootURL: root).isEmpty,
        "handover128_fixture_all_physical_sources_have_durable_publication")
    return HandoverFixture128(root: root, owner: owner, physicalIDs: physical, missingSuccessorIDs: missing)
}
