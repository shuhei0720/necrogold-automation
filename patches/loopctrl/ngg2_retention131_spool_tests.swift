// Direct bounded Spool disposition and recovery tests, without any UI authority.
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif
let s131Case = CommandLine.arguments.dropFirst().first ?? "published_keep"
let s131External = CommandLine.arguments.count > 2 ? URL(fileURLWithPath: CommandLine.arguments[2]) : nil
let s131Root = s131External ?? root116
try FileManager.default.createDirectory(at: s131Root, withIntermediateDirectories: true, attributes: [.posixPermissions: NSNumber(value: 0o700)])
let s131Operation = t131ID(990132), s131Owner = "fixture-owner"
func s131Deadline() -> UInt64 { DispatchTime.now().uptimeNanoseconds + 300_000_000_000 }
func s131Cleanup(_ keep: String? = nil, operation: String = s131Operation) throws -> [String: Any] {
    try NG2CycleSpool.testRetentionCleanup(rootURL: s131Root, operationID: operation, owner: s131Owner, keepRunID: keep,
        deadline: s131Deadline())
}
func s131Status(_ keep: String? = nil, operation: String = s131Operation) throws -> [String: Any] {
    try NG2CycleSpool.testRetentionStatus(rootURL: s131Root, operationID: operation, owner: s131Owner, keepRunID: keep)
}
func s131Throws(_ label: String, _ body: () throws -> Void) {
    do { try body(); t131Check(false, label) } catch {}
}
func s131Exists(_ id: String) -> Bool { FileManager.default.fileExists(atPath: s131Root.appendingPathComponent("NGG2Cycles/" + id).path) }
func s131Done(_ status: [String: Any], runs: Int, dirs: Int? = nil) {
    t131Check(status["schema"] as? String == "ngg2-storage-retention-v1" && status["state"] as? String == "completed"
        && status["phase"] as? String == "done" && status["reason"] as? String == "none"
        && status["retired_runs"] as? Int == runs && (dirs == nil || status["retired_directories"] as? Int == dirs), "completed_exact_disposition_counts")
}
func s131Campaign(child: Bool, publishedChild: Bool = false, brokenChild: Bool = false) throws -> (String, String) {
    // Use the actual continuation/seal reservation methods and clock contract.
    let rootID = t131ID(100), childID = t131ID(101), rootClock = t131ID(7100)
    let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s131Root, rootID: rootID, owner: s131Owner)
    let token = try quota.reserveNext(runID: rootID, index: 0, predecessorID: nil)
    let source = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: rootID, owner: s131Owner,
        provenance: provenance116(token, clock: rootClock), quota: quota, reservation: token)
    let next = try quota.reserveNext(runID: childID, index: 1, predecessorID: rootID)
    _ = try source.commitRecord(kind: "continuation_reservation", cycle: 0, payload: next.payload)
    var metadata: [String: Any] = ["generation": 1, "stable_prefix": true, "capture_start_ns": start116+1,
        "capture_end_ns": start116+2, "completed_prefix_start": 2, "completed_prefix_end": 2, "inflight_start": false, "inflight_end": false]
    _ = try source.commitFrame(captureID: 3, rgba: raw116, metadata: metadata)
    metadata["capture_start_ns"] = start116+3; metadata["capture_end_ns"] = start116+4
    _ = try source.commitFrame(captureID: 4, rgba: raw116, metadata: metadata)
    let controller = controller116(qualified: true)
    let terminal = try source.commitRecord(kind: "terminal", cycle: 0,
        payload: ["controller": ["terminal": 1, "input_state": 0, "current_command_id": 0, "continuous_campaign": controller]])
    _ = try source.sealContinuation(rootID: rootID, index: 0, predecessorID: nil, clockID: rootClock,
        terminal: terminal, continuation: controller, successor: next)
    if child {
        let clock = t131ID(7101)
        let childStore = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: childID, owner: s131Owner,
            provenance: provenance116(next, clock: clock), quota: quota, reservation: next)
        if publishedChild {
            var continuation = controller116(); continuation["successor_floor"] = true
            let terminal = try terminal116(childStore, continuation: continuation)
            _ = try childStore.sealContinuation(rootID: rootID, index: 1, predecessorID: rootID, clockID: clock,
                terminal: terminal, continuation: continuation, successor: nil)
            let frame = try childStore.frames()[0]
            _ = try childStore.commitPNG(captureID: frame.captureID, bytes: NG2CycleSpool.storedPNG(rgba: raw116), metadata: ["raw_sha256": frame.rawSHA256])
            _ = try t131Publish(childStore, exportID: t131ID(8101))
        }
        if brokenChild {
            try Data("broken canonical session".utf8).write(to: s131Root.appendingPathComponent("NGG2Cycles/" + childID + "/session.json"))
        }
    }
    // A child is created while its predecessor remains sealed (state 3).
    // Collection/publication follows gameplay and must not publish the parent
    // before quota.begin has admitted its saved successor reservation.
    for frame in try source.frames() {
        _ = try source.commitPNG(captureID: frame.captureID, bytes: NG2CycleSpool.storedPNG(rgba: raw116), metadata: ["raw_sha256": frame.rawSHA256])
    }
    _ = try t131Publish(source, exportID: t131ID(8100))
    return (rootID, childID)
}
// A cold-start disposition may inspect metadata and file attributes, but must
// never attach a recovered campaign quota or open raster content. Denying the
// reads makes a hidden full snapshot observable on the actual filesystem.
func s132StartupProbe() -> (pending: [String]?, rawReads: Int, pngReads: Int) {
    var rawReads = 0, pngReads = 0
    NG2CycleSpoolTestHooks.beforeContentRead = { name in
        if name.hasSuffix(".rgba") { rawReads += 1; return false }
        if name.hasSuffix(".png") { pngReads += 1; return false }
        return true
    }
    defer { NG2CycleSpoolTestHooks.beforeContentRead = nil }
    #if NG2_STARTUP_DISPOSITION132_GREEN
    let pending = try? NG2CycleSpool.testStartupUnpublishedRunIDs(rootURL: s131Root)
    #else
    let pending = try? NG2CycleSpool.testUnpublishedRunIDs(rootURL: s131Root)
    #endif
    return (pending, rawReads, pngReads)
}
func s132RewriteJSON(_ path: URL, _ change: (inout [String: Any]) -> Void) throws {
    var value = try JSONSerialization.jsonObject(with: Data(contentsOf: path)) as! [String: Any]
    change(&value)
    try t131Canonical(value).write(to: path)
}
func s132CyclePath(_ id: String, _ name: String) -> URL {
    s131Root.appendingPathComponent("NGG2Cycles/" + id + "/" + name)
}
if s131Case == "published_keep" {
    let old = try t131Create(s131Root, id: t131ID(1))
    let keep = try t131Create(s131Root, id: t131ID(2))
    let diagnostic = try t131Create(s131Root, id: t131ID(3), diagnostic: true)
    let pending = try t131Create(s131Root, id: t131ID(4), published: false)
    let before = try t131Originals(s131Root)
    let result = try s131Cleanup(keep.id)
    s131Done(result, runs: 2, dirs: 2)
    let after = try t131Originals(s131Root)
    t131Check(!s131Exists(old.id) && !s131Exists(diagnostic.id) && s131Exists(keep.id) && s131Exists(pending.id)
        && after.allSatisfy { before[$0.key] == $0.value } && result["preserved_unpublished"] as? Int == 1, "keep_and_unpublished_bytes_untouched_diagnostic_published_eligible")
    let tombstone = try NG2CycleSpool.testRetiredIdentity(rootURL: s131Root, id: old.id)!
    t131Check(tombstone["schema"] as? String == "ngg2-retired-identity-v2" && tombstone["bundle_index_sha256"] == nil
        && tombstone["disposition"] as? String == "published-log-retention", "disposition_never_claims_full_original_custody")
    s131Throws("retired_direct_create_refused") { _ = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: old.id, owner: s131Owner) }
    s131Done(try s131Cleanup(keep.id), runs: 2)
} else if s131Case == "full_namespace" {
    for index in 1...128 {
        try autoreleasepool {
            let store = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(index), owner: s131Owner,
                provenance: ["native_profile": "normal-1-1-irregular-v1", "clock_id": t131ID(7000 + index)])
            _ = try store.commitRecord(kind: "terminal", cycle: 0,
                payload: ["controller": ["terminal": 1, "input_state": 0, "current_command_id": 0]])
            _ = try t131Publish(store, exportID: t131ID(8000 + index), diagnostic: true)
        }
    }
    s131Throws("exact128_namespace_refuses_new_reservation_before_cleanup") {
        let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s131Root, rootID: t131ID(500), owner: s131Owner)
        _ = try quota.reserveNext(runID: t131ID(500), index: 0, predecessorID: nil)
    }
    s131Done(try s131Cleanup(), runs: 128, dirs: 128)
    let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s131Root, rootID: t131ID(500), owner: s131Owner)
    _ = try quota.reserveNext(runID: t131ID(500), index: 0, predecessorID: nil)
    s131Throws("retired128_uuid_stays_consumed_after_capacity_reclaimed") {
        let oldQuota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s131Root, rootID: t131ID(1), owner: s131Owner)
        _ = try oldQuota.reserveNext(runID: t131ID(1), index: 0, predecessorID: nil)
    }
} else if s131Case == "unknown_preserved" {
    _ = try t131Create(s131Root, id: t131ID(1))
    _ = try t131Create(s131Root, id: t131ID(2))
    _ = try t131Create(s131Root, id: t131ID(3))
    try Data("unknown".utf8).write(to: s131Root.appendingPathComponent("NGG2Cycles/" + t131ID(2) + "/unexpected.txt"))
    try Data("corrupt".utf8).write(to: s131Root.appendingPathComponent("NGG2Cycles/" + t131ID(3) + "/session.json"))
    let before = try t131Originals(s131Root)
    let result = try s131Cleanup()
    s131Done(result, runs: 1)
    let after = try t131Originals(s131Root)
    t131Check(s131Exists(t131ID(2)) && s131Exists(t131ID(3)) && after.allSatisfy { before[$0.key] == $0.value }
        && result["preserved_unknown"] as? Int == 2, "unknown_files_and_broken_metadata_never_retired")
} else if s131Case == "campaign_keep" || s131Case == "campaign_unpublished" || s131Case == "campaign_broken" {
    let published = s131Case == "campaign_keep"
    let (root, child) = try s131Campaign(child: true, publishedChild: published, brokenChild: s131Case == "campaign_broken")
    let before = try t131Originals(s131Root)
    let result = try s131Cleanup(published ? child : nil)
    s131Done(result, runs: 0, dirs: 0)
    t131Check(try t131Originals(s131Root) == before && s131Exists(root) && s131Exists(child), "whole_campaign_keep_or_uncollected_child_preserves_parent_links")
} else if s131Case == "consumed_uncreated" {
    let (root, missing) = try s131Campaign(child: false)
    s131Done(try s131Cleanup(missing, operation: t131ID(990133)), runs: 0)
    t131Check(s131Exists(root), "reserved_uncreated_keep_protects_parent_campaign")
    s131Done(try s131Cleanup(), runs: 1)
    t131Check(!s131Exists(root) && !s131Exists(missing), "uncreated_uuid_not_created_by_cleanup")
    t131Check(try NG2CycleSpool.testRetiredIdentity(rootURL: s131Root, id: missing) != nil, "consumed_uncreated_uuid_disposition_persists")
    s131Throws("consumed_uuid_direct_reserve_refused") {
        let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s131Root, rootID: missing, owner: s131Owner)
        _ = try quota.reserveNext(runID: missing, index: 0, predecessorID: nil)
    }
} else if s131Case == "close_unknown" {
    _ = try t131Create(s131Root, id: t131ID(1))
    let before = try t131Originals(s131Root)
    let closed = try NG2CycleSpool.testRetentionResolve(rootURL: s131Root, operationID: s131Operation, owner: s131Owner,
        keepRunID: nil, deadline: s131Deadline())
    t131Check(closed["state"] as? String == "closed" && closed["reason"] as? String == "not_accepted", "unknown_authoritatively_closed")
    t131Check(try s131Cleanup()["state"] as? String == "closed", "late_cleanup_same_operation_permanently_refused")
    t131Check(try t131Originals(s131Root) == before, "closed_operation_keeps_all_original_bytes")
    s131Throws("different_keep_cannot_rebind_closed_operation") { _ = try s131Cleanup(t131ID(1)) }
} else if s131Case == "recovery_publication" || s131Case == "multiple_publications" {
    let multi = s131Case == "multiple_publications"
    let original = try t131Create(s131Root, id: t131ID(1), published: multi)
    let recovered = try t131AddRecoveryPublication(s131Root, runID: original.id)
    var rawReads = 0
    NG2CycleSpoolTestHooks.beforeContentRead = { name in
        if name.hasSuffix(".rgba") || name.hasSuffix(".png") { rawReads += 1; return false }; return true
    }
    let result = try s131Cleanup()
    NG2CycleSpoolTestHooks.beforeContentRead = nil
    s131Done(result, runs: 1, dirs: 3)
    let stone = try NG2CycleSpool.testRetiredIdentity(rootURL: s131Root, id: original.id)!
    let history = stone["publication_history"] as! [[String: Any]]
    t131Check(history.count == (multi ? 2 : 1) && rawReads == 0, "all_publication_receipts_retained_without_raw_or_png_content_read")
    t131Check(history.contains { ($0["payload"] as? [String: Any])?["export_id"] as? String == recovered.exportID }, "recovery_tuple_survives_retirement")
    if multi { t131Check(history.contains { ($0["payload"] as? [String: Any])?["export_id"] as? String == original.exportID }, "original_tuple_survives_recovery_retirement") }
} else if s131Case == "recovery_unpublished" {
    let original = try t131Create(s131Root, id: t131ID(1))
    let source = try NG2CycleSpool.testRecover(rootURL: s131Root, runID: original.id, owner: s131Owner)
    _ = try source.createRecoveryExport(owner: s131Owner, forceFresh: true)
    let before = try t131Originals(s131Root)
    s131Done(try s131Cleanup(), runs: 0, dirs: 0)
    t131Check(try t131Originals(s131Root) == before, "uncollected_recovery_sibling_preserves_original_and_all_siblings")
} else if s131Case == "changed_metadata" || s131Case == "changed_namespace" {
    let namespace = s131Case == "changed_namespace"
    let target: String
    if namespace { target = try s131Campaign(child: false).0 }
    else { target = try t131Create(s131Root, id: t131ID(1)).id }
    var injected = false
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if point == "retention_after_plan_sync" && !injected {
            injected = true
            do {
                if namespace {
                    _ = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(101), owner: s131Owner)
                } else {
                    try Data("changed after classification".utf8).write(to: s131Root.appendingPathComponent("NGG2Cycles/" + target + "/session.json"))
                }
            } catch { t131Check(false, "fixture_mutation_at_acceptance_boundary_succeeded") }
        }
        return true
    }
    let result = try s131Cleanup()
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    t131Check(injected && result["state"] as? String == "blocked" && result["reason"] as? String == "changed"
        && s131Exists(target), "changed_metadata_or_new_campaign_member_refused_before_intent")
    t131Check(try NG2CycleSpool.testRetiredIdentity(rootURL: s131Root, id: target) == nil, "changed_scope_has_no_retired_tombstone")
} else if s131Case == "unresolved_keep" {
    _ = try t131Create(s131Root, id: t131ID(1))
    let before = try t131Originals(s131Root)
    let result = try s131Cleanup(t131ID(999))
    let after = try t131Originals(s131Root)
    t131Check(result["state"] as? String == "blocked" && result["reason"] as? String == "conflict"
        && after == before, "unresolved_keep_refuses_before_any_intent_or_original_mutation")
} else if s131Case == "canonical_session_changed" {
    let original = try t131Create(s131Root, id: t131ID(1))
    let sessionPath = s131Root.appendingPathComponent("NGG2Cycles/" + original.id + "/session.json")
    let originalSession = try Data(contentsOf: sessionPath)
    var session = try JSONSerialization.jsonObject(with: originalSession) as! [String: Any]
    var provenance = session["provenance"] as! [String: Any]
    provenance["clock_id"] = t131ID(7999)
    session["provenance"] = provenance
    let changedSession = try t131Canonical(session)
    try changedSession.write(to: sessionPath)
    let before = try t131Originals(s131Root)
    let result = try s131Cleanup()
    print("EVIDENCE RETENTION131 canonical_session_changed acknowledged_session_sha_differs=\(t131SHA(originalSession) != t131SHA(changedSession)) source_still_canonical=\((try t131Canonical(session)) == changedSession) state=\(result["state"] as? String ?? "none") retired_runs=\(result["retired_runs"] as? Int ?? -1)")
    t131Check(s131Exists(original.id) && result["retired_runs"] as? Int == 0, "canonical_changed_session_is_unknown_and_preserved")
    t131Check(try t131Originals(s131Root) == before, "canonical_unknown_session_all_original_bytes_preserved")
} else if s131Case == "metadata_only" {
    _ = try t131Create(s131Root, id: t131ID(1))
    var rawReads = 0
    NG2CycleSpoolTestHooks.beforeContentRead = { name in
        if name.hasSuffix(".rgba") || name.hasSuffix(".png") { rawReads += 1; return false }; return true
    }
    s131Done(try s131Cleanup(), runs: 1)
    NG2CycleSpoolTestHooks.beforeContentRead = nil
    t131Check(rawReads == 0, "old_raw_and_png_never_opened_for_content_verification")
} else if s131Case == "startup_published_continuous" {
    let (root, _) = try s131Campaign(child: false)
    let recoveryRoot = s131Root.appendingPathComponent("NGG2RecoveryExports")
    try FileManager.default.createDirectory(at: recoveryRoot, withIntermediateDirectories: false,
        attributes: [.posixPermissions: NSNumber(value: 0o700)])
    let header = try JSONSerialization.jsonObject(with: Data(contentsOf: s132CyclePath(root, "session.json"))) as! [String: Any]
    let names = try FileManager.default.contentsOfDirectory(atPath: s132CyclePath(root, "").path)
    let continuous = (header["provenance"] as? [String: Any])?["continuous_campaign"] != nil
    let ownPublication = names.contains { $0.hasSuffix("-published.json") } && names.contains { $0.hasPrefix("export-") }
    let recoveryRootEmpty = try FileManager.default.contentsOfDirectory(atPath: recoveryRoot.path).isEmpty
    t131Check(continuous && ownPublication && recoveryRootEmpty,
        "startup_red_precondition_real_published_continuous_empty_recovery_root")
    let empty = s132StartupProbe()
    print("EVIDENCE RETENTION132 startup_published_continuous continuous=\(continuous) own_publication=\(ownPublication) recovery_root_empty=true raster_read_attempted=\(empty.rawReads + empty.pngReads > 0) scan_failed=\(empty.pending == nil)")
    t131Check(empty.pending == [] && empty.rawReads == 0 && empty.pngReads == 0,
        "startup_published_continuous_metadata_only")
    // A real unrelated recovery ledger must not force hashing this campaign.
    let unrelated = try t131Create(s131Root, id: t131ID(2), published: false)
    let source = try NG2CycleSpool.testRecover(rootURL: s131Root, runID: unrelated.id, owner: s131Owner)
    _ = try source.createRecoveryExport(owner: s131Owner, forceFresh: true)
    let before = try t131Originals(s131Root), unrelatedProbe = s132StartupProbe()
    t131Check(unrelatedProbe.pending == [unrelated.id] && unrelatedProbe.rawReads == 0 && unrelatedProbe.pngReads == 0,
        "startup_unrelated_recovery_root_never_rehashes_published_campaign")
    t131Check(try t131Originals(s131Root) == before, "startup_disposition_never_changes_originals")
} else if s131Case == "startup_recovery_publication" {
    let original = try t131Create(s131Root, id: t131ID(1), published: false)
    _ = try t131AddRecoveryPublication(s131Root, runID: original.id)
    let before = try t131Originals(s131Root), probe = s132StartupProbe()
    t131Check(probe.pending == [] && probe.rawReads == 0 && probe.pngReads == 0,
        "startup_matching_manifest_and_receipt_only_siblings_use_metadata_binding")
    t131Check(try t131Originals(s131Root) == before, "startup_recovery_publication_keeps_all_original_bytes")
} else if s131Case == "startup_invalid_metadata" {
    let badACK = try t131Create(s131Root, id: t131ID(1))
    let ackName = try FileManager.default.contentsOfDirectory(atPath: s132CyclePath(badACK.id, "").path).first { $0.hasSuffix("-published.json") }!
    try s132RewriteJSON(s132CyclePath(badACK.id, ackName)) { value in
        var payload = value["payload"] as! [String: Any]
        payload["manifest_sha256"] = String(repeating: "f", count: 64)
        value["payload"] = payload
    }
    let changedSession = try t131Create(s131Root, id: t131ID(2))
    try s132RewriteJSON(s132CyclePath(changedSession.id, "session.json")) { value in
        var provenance = value["provenance"] as! [String: Any]
        provenance["clock_id"] = t131ID(7999); value["provenance"] = provenance
    }
    let missingTarget = try t131Create(s131Root, id: t131ID(3), published: false)
    let recovery = try t131AddRecoveryPublication(s131Root, runID: missingTarget.id)
    try FileManager.default.removeItem(at: s131Root.appendingPathComponent("NGG2RecoveryExports/" + missingTarget.id + "-" + recovery.exportID + "/export-" + recovery.exportID + ".json"))
    let before = try t131Originals(s131Root), probe = s132StartupProbe()
    t131Check(probe.pending == [badACK.id, changedSession.id, missingTarget.id] && probe.rawReads == 0 && probe.pngReads == 0,
        "startup_bad_ack_changed_session_missing_manifest_remain_pending")
    t131Check(try t131Originals(s131Root) == before, "startup_invalid_publication_never_grants_delete_authority")
} else if s131Case == "startup_unpublished_unknown" {
    let unpublished = try t131Create(s131Root, id: t131ID(1), published: false)
    let unknown = try t131Create(s131Root, id: t131ID(2))
    try Data("unknown local artifact".utf8).write(to: s132CyclePath(unknown.id, "unexpected.txt"))
    let broken = try t131Create(s131Root, id: t131ID(3))
    try Data("invalid local session".utf8).write(to: s132CyclePath(broken.id, "session.json"))
    let before = try t131Originals(s131Root), probe = s132StartupProbe()
    t131Check(probe.pending == [unpublished.id, unknown.id, broken.id] && probe.rawReads == 0 && probe.pngReads == 0,
        "startup_genuinely_unpublished_unknown_and_invalid_local_sources_remain_pending")
    t131Check(try t131Originals(s131Root) == before, "startup_pending_unknown_originals_untouched")
} else if s131Case == "startup_namespace_failure" {
    _ = try t131Create(s131Root, id: t131ID(1))
    let invalid = s131Root.appendingPathComponent("NGG2RecoveryExports/invalid-namespace")
    try FileManager.default.createDirectory(at: invalid, withIntermediateDirectories: true,
        attributes: [.posixPermissions: NSNumber(value: 0o700)])
    let before = try t131Originals(s131Root), probe = s132StartupProbe()
    t131Check(probe.pending == nil && probe.rawReads == 0 && probe.pngReads == 0,
        "startup_global_recovery_namespace_error_fails_instead_of_ready_empty")
    t131Check(try t131Originals(s131Root) == before, "startup_global_namespace_failure_preserves_originals")
} else if s131Case == "startup_explicit_recovery" {
    let original = try t131Create(s131Root, id: t131ID(1), published: false)
    var rawReads = 0, pngReads = 0
    NG2CycleSpoolTestHooks.beforeContentRead = { name in
        if name.hasSuffix(".rgba") { rawReads += 1 }
        if name.hasSuffix(".png") { pngReads += 1 }
        return true
    }
    let healthy = try NG2CycleSpool.testRecover(rootURL: s131Root, runID: original.id, owner: s131Owner)
    let frame = try healthy.frames()[0], healthySnapshot = healthy.snapshotSHA256
    let export = try healthy.createRecoveryExport(owner: s131Owner, forceFresh: true)
    NG2CycleSpoolTestHooks.beforeContentRead = nil
    t131Check(rawReads > 0 && pngReads > 0 && !healthy.diagnosticInterrupted && healthySnapshot != nil,
        "explicit_recover_and_export_still_verify_full_raster_content")
    let rawPath = s132CyclePath(original.id, String(format: "frame-%016llx.rgba", frame.captureID))
    var corrupt = try Data(contentsOf: rawPath); corrupt[0] ^= 1; try corrupt.write(to: rawPath)
    rawReads = 0; pngReads = 0
    NG2CycleSpoolTestHooks.beforeContentRead = { name in
        if name.hasSuffix(".rgba") { rawReads += 1 }
        if name.hasSuffix(".png") { pngReads += 1 }
        return true
    }
    let damaged = try NG2CycleSpool.testRecover(rootURL: s131Root, runID: original.id, owner: s131Owner)
    let damagedFrames = try damaged.frames()
    t131Check(rawReads > 0 && damaged.diagnosticInterrupted && damagedFrames.isEmpty
        && damaged.snapshotSHA256 != healthySnapshot, "explicit_recovery_rejects_same_size_bad_raw_as_valid_frame")
    do {
        _ = try healthy.readRGBA(frame)
        t131Check(false, "explicit_read_rgba_rejects_bad_raw_hash")
    } catch NG2CycleSpool.Failure.invalid(let reason) {
        t131Check(reason == "raster-sha", "explicit_read_rgba_rejects_exact_bad_raw_hash")
    } catch { t131Check(false, "explicit_read_rgba_rejects_exact_bad_raw_hash") }
    let stale = try damaged.recoveryExports(owner: s131Owner)
    t131Check(!stale.contains { $0.recoveryExportID == export.recoveryExportID },
        "explicit_export_never_reuses_pre_corruption_source_snapshot")
    NG2CycleSpoolTestHooks.beforeContentRead = nil
} else if s131Case == "legacy_disarmed" {
    _ = try t131Create(s131Root, id: t131ID(1))
    let legacy = t131ID(990128)
    let ready = try NG2CycleSpool.testHandoverPreview(rootURL: s131Root, operationID: legacy, owner: s131Owner, deadline: s131Deadline())
    t131Check(ready["state"] as? String == "ready", "legacy_nonintent_catalog_ready")
    let proof: [String: Any] = ["schema": "ngg2-full-handover-proof-v1", "inventory_sha256": ready["inventory_sha256"]!,
        "bundle_index_sha256": String(repeating: "b", count: 64), "bundle_bytes": 1, "volume_count": 1,
        "source_count": ready["source_count"]!, "file_count": ready["file_count"]!, "byte_count": ready["byte_count"]!, "verification": "sha256-crc-fsync-v1"]
    s131Done(try s131Cleanup(t131ID(1)), runs: 0)
    let before = try t131Originals(s131Root)
    let late = try NG2CycleSpool.testHandoverRetire(rootURL: s131Root, operationID: legacy, owner: s131Owner, proof: proof, deadline: s131Deadline())
    t131Check(late["state"] as? String == "blocked" && late["reason"] as? String == "conflict", "late_unaccepted_full_handover_disarmed")
    t131Check(try t131Originals(s131Root) == before, "late_legacy_retire_cannot_expand_delete_scope")
} else if s131Case == "stage_seed" {
    _ = try t131Create(s131Root, id: t131ID(1)); _ = try t131Create(s131Root, id: t131ID(2))
    let cut = CommandLine.arguments[3]
    var cancelled = false
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if cut == "retention_after_closed_sync" && point == "retention_after_plan_sync" { cancelled = true }
        if point == cut {
            print("EVIDENCE RETENTION131 unaccepted_process_exit_cut=" + cut)
            print("PASS TEST131 retention Spool stage_seed")
            exit(0)
        }
        return true
    }
    _ = try NG2CycleSpool.testRetentionCleanup(rootURL: s131Root, operationID: s131Operation, owner: s131Owner,
        keepRunID: t131ID(2), deadline: s131Deadline(), cancelled: { cancelled })
    t131Check(false, "requested_unaccepted_exit_cut_reached")
} else if s131Case == "stage_resume" {
    let before = try t131Originals(s131Root)
    let closed = try NG2CycleSpool.testRetentionResolve(rootURL: s131Root, operationID: s131Operation, owner: s131Owner,
        keepRunID: t131ID(2), deadline: s131Deadline())
    let after = try t131Originals(s131Root)
    t131Check(closed["state"] as? String == "closed" && after == before, "fresh_close_keeps_originals_and_cleans_only_known_unaccepted_stage")
    t131Check(!FileManager.default.fileExists(atPath: s131Root.appendingPathComponent("NGG2Retention/" + s131Operation).path)
        && !FileManager.default.fileExists(atPath: s131Root.appendingPathComponent("NGG2Retention/active.json").path), "unaccepted_stage_and_pointer_removed_durably")
    s131Done(try s131Cleanup(t131ID(2), operation: t131ID(990133)), runs: 1)
} else if s131Case == "crash_seed" {
    _ = try t131Create(s131Root, id: t131ID(1)); _ = try t131Create(s131Root, id: t131ID(2))
    let cut = CommandLine.arguments[3]
    var injected = false
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if point == cut && !injected { injected = true; return false }; return true
    }
    do { _ = try s131Cleanup(t131ID(2)) } catch {}
    t131Check(injected, "actual_requested_crash_boundary_reached")
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    s131Throws("accepted_incomplete_transaction_blocks_new_source") { _ = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(55), owner: s131Owner) }
    print("EVIDENCE RETENTION131 accepted_crash_cut=" + cut)
} else if s131Case == "crash_resume" {
    let before = try t131Originals(s131Root).filter { $0.key.contains(t131ID(2)) }
    try NG2CycleSpool.testReconcileRetention(rootURL: s131Root)
    s131Done(try s131Status(t131ID(2)), runs: 1, dirs: 1)
    let after = try t131Originals(s131Root)
    t131Check(!s131Exists(t131ID(1)) && s131Exists(t131ID(2)) && after == before, "fresh_process_reconcile_completes_only_accepted_scope")
    t131Check(try NG2CycleSpool.testRetiredIdentity(rootURL: s131Root, id: t131ID(1)) != nil, "fresh_process_disposition_tombstone_preserved")
} else { t131Check(false, "known_spool_case") }
print("PASS TEST131 retention Spool " + s131Case)
