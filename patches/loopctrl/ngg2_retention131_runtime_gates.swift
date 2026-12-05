// Runs after the immutable public TEST131 fixture's metadata-scan prefix.
func g131Wait(_ semaphore: DispatchSemaphore) -> Bool {
    let end = Date().addingTimeInterval(15)
    repeat {
        if semaphore.wait(timeout: .now()) == .success { return true }
        RunLoop.current.run(until: Date().addingTimeInterval(0.005))
    } while Date() < end
    return false
}
func g131Denied(_ answer: ([String: JSONValue]?, JSONRPCError?), _ label: String) {
    if let error = answer.1 { t131Check(error.code == -32094, label + "_busy_rpc") }
    else {
        let value = r131Payload(answer)
        t131Check(value["state"] == .string("blocked") && value["reason"] == .string("busy"), label + "_busy_status")
    }
}
func g131Success() {
    let first = r131Payload(r131Call("cleanup"))
    t131Check(first["state"] == .string("queued"), "gate_release_admits_cleanup")
    r131Wait("gate_release_cleanup_completed") {
        r131Payload(r131Call("status"))["state"] == .string("completed")
    }
}
func g131Witness(_ id: String) throws -> [String: String] {
    let directory = root116.appendingPathComponent("NGG2Cycles/" + id)
    guard FileManager.default.fileExists(atPath: directory.path) else { return [:] }
    let children = FileManager.default.enumerator(at: directory, includingPropertiesForKeys: nil)?.allObjects as? [URL] ?? []
    var result: [String: String] = [:]
    for path in [directory] + children {
        var value = stat(); t131Check(lstat(path.path, &value) == 0, "kept_stat_witness")
        let identity = "\(value.st_dev):\(value.st_ino):\(value.st_uid):\(value.st_mode):\(value.st_nlink):\(value.st_size)"
        let digest = value.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG) ? t131SHA(try Data(contentsOf: path)) : "directory"
        result[String(path.path.dropFirst(root116.path.count + 1))] = identity + ":" + digest
    }
    return result
}
let g131KeepWitness = try g131Witness(r131Keep.id)
var g131RetiresOld = true
if r131Case == "stream_busy" {
    t131Check(r131Runtime.beginStreamCapture(), "stream_admitted_before_cleanup")
    g131Denied(r131Call("cleanup"), "active_stream_blocks_cleanup")
    t131Check(try t131Originals(root116) == r131Before, "busy_stream_keeps_every_original")
    r131Runtime.endStreamCapture(); g131Success()
} else if r131Case == "legacy_return" {
    let entered = DispatchSemaphore(value: 0), releaseBody = DispatchSemaphore(value: 0)
    let tail = DispatchSemaphore(value: 0), releaseTail = DispatchSemaphore(value: 0), complete = DispatchSemaphore(value: 0)
    let item = DispatchWorkItem {
        entered.signal(); _ = releaseBody.wait(timeout: .now() + 20)
        tail.signal(); _ = releaseTail.wait(timeout: .now() + 20)
    }
    t131Check(r131Runtime.registerLegacyStorageWork(item), "legacy_registered_before_enqueue")
    DispatchQueue.global().async(execute: item)
    t131Check(g131Wait(entered), "legacy_actual_worker_entered")
    g131Denied(r131Call("cleanup"), "legacy_body_blocks_cleanup")
    releaseBody.signal(); t131Check(g131Wait(tail), "legacy_body_done_tail_still_entered")
    t131Check(item.wait(timeout: .now()) == .timedOut, "legacy_tail_not_actual_return")
    g131Denied(r131Call("cleanup"), "legacy_actual_tail_blocks_cleanup")
    t131Check(try t131Originals(root116) == r131Before, "legacy_tail_keeps_every_original")
    item.notify(queue: .global()) { complete.signal() }
    releaseTail.signal(); t131Check(g131Wait(complete), "legacy_actual_dispatch_completion")
    g131Success()
} else if r131Case == "reader_return" {
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), returned = DispatchSemaphore(value: 0)
    NG2RuntimeHandoverTestHooks.afterStorageReaderAdmission = {
        entered.signal(); _ = release.wait(timeout: .now() + 20)
    }
    DispatchQueue.global().async {
        _ = r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(t131ID(990130)),
            "mode": .string("prepare"), "request_authorization": .bool(false), "_necro_owner": .string("fixture-owner")])
        returned.signal()
    }
    t131Check(g131Wait(entered), "ordinary_storage_reader_admitted")
    g131Denied(r131Call("cleanup"), "ordinary_reader_actual_return_blocks_cleanup")
    t131Check(try t131Originals(root116) == r131Before, "reader_keeps_every_original")
    NG2RuntimeHandoverTestHooks.afterStorageReaderAdmission = nil; release.signal()
    t131Check(g131Wait(returned), "ordinary_storage_reader_actual_return")
    g131Success()
} else if r131Case == "exclusive_return" {
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
    NG2RuntimeHandoverTestHooks.afterPersistenceEnqueueBeforeReturn = {
        entered.signal(); _ = release.wait(timeout: .now() + 20)
    }
    t131Check(r131Payload(r131Call("cleanup"))["state"] == .string("queued"), "exclusive_cleanup_admitted")
    t131Check(g131Wait(entered), "cleanup_result_enqueued_before_actual_return")
    t131Check(r131Runtime.hasLease && !r131Runtime.beginStreamCapture(), "cleanup_actual_tail_holds_exclusive")
    let other = DispatchWorkItem {}
    t131Check(!r131Runtime.registerLegacyStorageWork(other), "cleanup_actual_tail_excludes_legacy_enqueue")
    let start = r131Runtime.handle(method: "necro_native_start", params: ["run_id": .string(t131ID(990199)),
        "profile": .string("normal-1-1-irregular-v1"), "continuous_campaign": .bool(true), "_necro_owner": .string("fixture-owner")])
    t131Check(start.1?.code == -32095, "game_start_excluded_until_cleanup_actual_return")
    let old = r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(r131Operation),
        "mode": .string("storage_handover"), "action": .string("status"), "_necro_owner": .string("fixture-owner")])
    t131Check(old.1 == nil && old.0?["mode"] == .string("storage_handover")
        && old.0?["payload"]?.objectValue?["state"] == .string("unavailable"), "old_mode_cannot_project_retention_work")
    let mismatch = r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(r131Operation),
        "mode": .string("storage_retention"), "action": .string("cleanup"), "keep_run_id": .null,
        "_necro_owner": .string("fixture-owner")])
    t131Check(mismatch.1 == nil && mismatch.0?["payload"]?.objectValue?["state"] == .string("blocked")
        && mismatch.0?["payload"]?.objectValue?["reason"] == .string("conflict"), "same_operation_keep_is_immutable")
    NG2RuntimeHandoverTestHooks.afterPersistenceEnqueueBeforeReturn = nil; release.signal()
    r131Wait("cleanup_actual_return_releases_final_result") {
        r131Payload(r131Call("status"))["state"] == .string("completed") && !r131Runtime.hasLease
    }
    t131Check(r131Runtime.beginStreamCapture(), "cleanup_actual_return_releases_stream_gate")
    r131Runtime.endStreamCapture()
} else if r131Case == "capture_return" {
    let heldLock = NSLock(), release = DispatchSemaphore(value: 0)
    var held = false
    NG2RuntimeHandoverTestHooks.afterCaptureThreadEnqueueBeforeReturn = { _ in
        heldLock.lock(); held = true; heldLock.unlock(); _ = release.wait(timeout: .now() + 20)
    }
    let id = t131ID(990201), base: [String: JSONValue] = ["run_id": .string(id), "_necro_owner": .string("fixture-owner")]
    var start = base; start["profile"] = .string("normal-1-1-v1")
    t131Check(r131Runtime.handle(method: "necro_native_start", params: start).1 == nil, "noncycle_public_start")
    _ = r131Runtime.handle(method: "necro_native_cancel", params: base)
    r131Wait("noncycle_capture_thread_at_actual_tail") { heldLock.lock(); defer { heldLock.unlock() }; return held }
    let status = r131Runtime.handle(method: "necro_native_status", params: base)
    t131Check(status.0?["report"]?.objectValue?["workers_drained"] == .bool(false) && r131Runtime.hasLease,
        "capture_done_flag_is_not_actual_return")
    g131Denied(r131Call("cleanup"), "capture_actual_tail_blocks_cleanup")
    t131Check(try t131Originals(root116) == r131Before, "capture_tail_keeps_every_original")
    NG2RuntimeHandoverTestHooks.afterCaptureThreadEnqueueBeforeReturn = nil; release.signal()
    r131Wait("noncycle_capture_thread_actual_return") {
        r131Runtime.handle(method: "necro_native_status", params: base).0?["report"]?.objectValue?["workers_drained"] == .bool(true)
    }
    g131Success()
    t131Check(r131Runtime.handle(method: "necro_native_status", params: base).0?["run_id"] == .string(id),
        "cleanup_keeps_unrelated_noncycle_resident_metadata")
} else if r131Case == "exporter_return" {
    func query(_ mode: String, _ extra: [String: JSONValue] = [:]) -> ([String: JSONValue]?, JSONRPCError?) {
        var params: [String: JSONValue] = ["run_id": .string(r131Old.id), "mode": .string(mode), "_necro_owner": .string("fixture-owner")]
        for (key, value) in extra { params[key] = value }
        return r131Runtime.handle(method: "necro_native_irregular", params: params)
    }
    var manifest: [String: JSONValue] = [:]
    r131Wait("actual_recovered_export_manifest") {
        let answer = query("manifest"); manifest = answer.0?["payload"]?.objectValue ?? [:]
        return answer.1 == nil && manifest["manifest_json"]?.stringValue != nil
    }
    let publication: [String: JSONValue] = ["export_id": manifest["export_id"]!, "manifest_sha256": manifest["manifest_sha256"]!,
        "archive_sha256": .string(r131Old.archiveSHA)]
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
    NG2CycleExportHandoverTestHooks.afterWorkBeforeReturn = { entered.signal(); _ = release.wait(timeout: .now() + 20) }
    _ = query("published", publication)
    t131Check(g131Wait(entered), "publication_writer_at_actual_tail")
    let accepted = query("published", publication)
    t131Check(accepted.1 == nil && accepted.0?["payload"]?.objectValue?["accepted"] == .bool(true), "publication_retry_detaches_recovered_run")
    t131Check(r131Payload(r131Call("cleanup"))["state"] == .string("queued"), "cleanup_waits_exporter_fifo")
    t131Check(r131Payload(r131Call("status"))["state"] == .string("queued") && r131Runtime.hasLease,
        "weak_exporter_registry_keeps_actual_tail_excluded")
    t131Check(try t131Originals(root116) == r131Before, "exporter_actual_tail_keeps_every_original")
    NG2CycleExportHandoverTestHooks.afterWorkBeforeReturn = nil; release.signal()
    r131Wait("exporter_actual_return_allows_cleanup") { r131Payload(r131Call("status"))["state"] == .string("completed") }
} else if r131Case == "current_published" || r131Case == "current_unpublished" {
    let id = t131ID(990202), base: [String: JSONValue] = ["run_id": .string(id), "_necro_owner": .string("fixture-owner")]
    var start = base; start["profile"] = .string("normal-1-1-irregular-v1")
    t131Check(r131Runtime.handle(method: "necro_native_start", params: start).1 == nil, "public_current_cycle_start")
    _ = r131Runtime.handle(method: "necro_native_cancel", params: base)
    func query(_ mode: String, _ extra: [String: JSONValue] = [:]) -> ([String: JSONValue]?, JSONRPCError?) {
        var params = base; params["mode"] = .string(mode)
        for (key, value) in extra { params[key] = value }
        return r131Runtime.handle(method: "necro_native_irregular", params: params)
    }
    r131Wait("current_cycle_actual_workers_drained") { query("status").0?["payload"]?.objectValue?["workers_drained"] == .bool(true) }
    var manifest: [String: JSONValue] = [:]
    r131Wait("current_cycle_actual_export_manifest") {
        let answer = query("manifest"); manifest = answer.0?["payload"]?.objectValue ?? [:]
        return answer.1 == nil && manifest["manifest_json"]?.stringValue != nil
    }
    let publication: [String: JSONValue] = ["export_id": manifest["export_id"]!, "manifest_sha256": manifest["manifest_sha256"]!,
        "archive_sha256": .string(String(repeating: "c", count: 64))]
    if r131Case == "current_published" {
        r131Wait("current_cycle_publication_ack") { query("published", publication).0?["payload"]?.objectValue?["accepted"] == .bool(true) }
    }
    let before = try t131Originals(root116)
    let currentWitness = try g131Witness(id)
    var unrelated = r131Payload(r131Call("cleanup"))
    t131Check(unrelated["state"] == .string("queued"), "unrelated_keep_request_queued_before_storage_inspection")
    r131Wait("unrelated_keep_cannot_create_cleanup_intent") {
        unrelated = r131Payload(r131Call("status")); return unrelated["state"] == .string("blocked")
    }
    t131Check(unrelated["state"] == .string("blocked") && unrelated["reason"] == .string("conflict")
        && unrelated["restart_required"] == .bool(false), "unrelated_keep_cannot_retire_native_current")
    t131Check(try t131Originals(root116) == before, "unrelated_keep_keeps_all_current_and_old_bytes")
    t131Check(r131Payload(r131Call("resolve"))["state"] == .string("queued"), "unrelated_keep_unknown_operation_resolver_admitted")
    r131Wait("unrelated_keep_unknown_operation_durably_closed") {
        let value = r131Payload(r131Call("status"))
        return value["state"] == .string("closed") && value["reason"] == .string("not_accepted")
    }
    var late = r131Payload(r131Call("cleanup"))
    r131Wait("unrelated_keep_late_cleanup_returns_immutable_closed_ack") {
        if late["state"] != .string("closed") { late = r131Payload(r131Call("status")) }
        return late["state"] == .string("closed") && late["reason"] == .string("not_accepted")
    }
    t131Check(try t131Originals(root116) == before, "unrelated_keep_resolution_and_late_cleanup_preserve_all_bytes")
    t131Check(try g131Witness(id) == currentWitness, "unrelated_keep_resolution_preserves_current_modes_and_inodes")
    let operation = t131ID(990203)
    func freshRetention(_ action: String) -> [String: JSONValue] {
        let answer = r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(operation),
            "mode": .string("storage_retention"), "action": .string(action), "keep_run_id": .null,
            "_necro_owner": .string("fixture-owner")])
        let value = answer.0?["payload"]?.objectValue ?? [:]
        t131Check(answer.1 == nil && Set(value.keys) == r131Keys && value["operation_id"] == .string(operation)
            && value["keep_run_id"] == .null, "new_invocation_null_keep_bound_to_new_operation")
        return value
    }
    t131Check(freshRetention("cleanup")["state"] == .string("queued"), "new_invocation_null_keep_admitted")
    r131Wait("new_invocation_null_keep_completed") { freshRetention("status")["state"] == .string("completed") }
    g131RetiresOld = false
    if r131Case == "current_published" {
        t131Check(query("status").1?.code == -32098, "retired_current_resident_fd_and_export_cache_detached")
        let acknowledged = query("published", publication)
        t131Check(acknowledged.1 == nil && acknowledged.0?["payload"]?.objectValue?["accepted"] == .bool(true),
            "retired_current_publication_retry_ack_preserved")
        t131Check(!FileManager.default.fileExists(atPath: root116.appendingPathComponent("NGG2Cycles/" + id).path),
            "old_current_published_directory_retired")
        t131Check(try t131Originals(root116).isEmpty, "fresh_invocation_retires_all_old_published_internal_logs")
    } else {
        let after = try t131Originals(root116)
        let prefix = "NGG2Cycles/" + id + "/"
        let original = before.filter { $0.key.hasPrefix(prefix) }
        t131Check(!original.isEmpty && original.allSatisfy { after[$0.key] == $0.value }, "unpublished_current_all_original_bytes_preserved")
        t131Check(try g131Witness(id) == currentWitness, "unpublished_current_modes_and_inodes_preserved")
        t131Check(after.keys.allSatisfy { $0.hasPrefix(prefix) }, "fresh_invocation_only_preserves_unpublished_current")
        t131Check(query("status").0?["payload"]?.objectValue?["workers_drained"] == .bool(true),
            "unpublished_current_resident_status_preserved")
    }
} else if r131Case == "multi_publication" {
    let firstPublication = try t131AddRecoveryPublication(root116, runID: r131Old.id, ordinal: 1)
    let secondPublication = try t131AddRecoveryPublication(root116, runID: r131Old.id, ordinal: 2)
    let source = try NG2CycleSpool.testRecover(rootURL: root116, runID: r131Old.id, owner: "fixture-owner")
    let sourceReceipt = try source.records().last!
    let firstReceipt = try source.recoveryReceipt(exportID: firstPublication.exportID, manifestSHA256: firstPublication.manifestSHA,
        archiveSHA256: firstPublication.archiveSHA)!
    let secondReceipt = try source.recoveryReceipt(exportID: secondPublication.exportID, manifestSHA256: secondPublication.manifestSHA,
        archiveSHA256: secondPublication.archiveSHA)!
    let expected = [(r131Old, sourceReceipt.sha256), (firstPublication, firstReceipt.sha256), (secondPublication, secondReceipt.sha256)]
    t131Check(Set(expected.map { $0.0.exportID }).count == 3, "three_distinct_immutable_publications_exist")
    g131Success()
    for (publication, receiptSHA) in expected {
        let answer = r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(r131Old.id),
            "mode": .string("published"), "export_id": .string(publication.exportID), "manifest_sha256": .string(publication.manifestSHA),
            "archive_sha256": .string(publication.archiveSHA), "_necro_owner": .string("fixture-owner")])
        let value = answer.0?["payload"]?.objectValue ?? [:]
        t131Check(answer.1 == nil && value["accepted"] == .bool(true) && value["export_id"] == .string(publication.exportID)
            && value["manifest_sha256"] == .string(publication.manifestSHA) && value["archive_sha256"] == .string(publication.archiveSHA)
            && value["receipt_sha256"] == .string(receiptSHA), "every_original_and_recovery_publication_retry_ack_survives")
    }
    let wrong = r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(r131Old.id),
        "mode": .string("published"), "export_id": .string(firstPublication.exportID), "manifest_sha256": .string(r131Old.manifestSHA),
        "archive_sha256": .string(r131Old.archiveSHA), "_necro_owner": .string("fixture-owner")])
    t131Check(wrong.1?.code == -32098, "mixed_publication_tuple_does_not_acknowledge")
} else if r131Case == "resolver_close" {
    g131RetiresOld = false
    let resolving = r131Payload(r131Call("resolve"))
    t131Check(resolving["state"] == .string("queued"), "unaccepted_resolve_queued_without_cleanup")
    r131Wait("unaccepted_operation_durably_closed") { r131Payload(r131Call("status"))["state"] == .string("closed") }
    let closed = r131Payload(r131Call("status"))
    t131Check(closed["reason"] == .string("not_accepted") && closed["phase"] == .string("none"), "closed_does_not_claim_deletion")
    var late = r131Payload(r131Call("cleanup"))
    r131Wait("late_cleanup_cannot_reopen_closed_operation") {
        if late["state"] == .string("queued") || late["state"] == .string("running") { late = r131Payload(r131Call("status")) }
        return late["state"] == .string("closed") && late["reason"] == .string("not_accepted")
    }
    func wrongKeep(_ action: String) -> [String: JSONValue] {
        let answer = r131Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(r131Operation),
            "mode": .string("storage_retention"), "action": .string(action), "keep_run_id": .null,
            "_necro_owner": .string("fixture-owner")])
        t131Check(answer.1 == nil && answer.0?["payload"]?.objectValue?["keep_run_id"] == .null, "conflict_stays_bound_to_requested_keep")
        return answer.0?["payload"]?.objectValue ?? [:]
    }
    let conflict = wrongKeep("status")
    t131Check(conflict["state"] == .string("blocked") && conflict["reason"] == .string("conflict"), "stored_keep_conflict_is_explicit")
    _ = wrongKeep("resolve")
    r131Wait("conflicting_resolver_returns_without_global_freeze") { !r131Runtime.hasLease }
    let afterConflict = wrongKeep("status")
    t131Check(afterConflict["state"] == .string("blocked") && afterConflict["reason"] == .string("conflict")
        && afterConflict["restart_required"] == .bool(false), "conflict_does_not_poison_storage_or_input")
    t131Check(r131Payload(r131Call("status"))["state"] == .string("closed"), "wrong_keep_cannot_change_original_closed_receipt")
    t131Check(try t131Originals(root116) == r131Before, "unknown_resolver_keeps_every_original")
} else { t131Check(false, "unknown_gate_case") }
let g131After = try t131Originals(root116)
let g131Diagnostic: [String: Any] = [
    "root": root116.path, "canonical_root": root116.resolvingSymlinksInPath().path,
    "old_exists": FileManager.default.fileExists(atPath: root116.appendingPathComponent("NGG2Cycles/" + r131Old.id).path),
    "keep_exists": FileManager.default.fileExists(atPath: root116.appendingPathComponent("NGG2Cycles/" + r131Keep.id).path),
    "before_count": r131Before.count, "after_count": g131After.count,
    "after_nonempty": !g131After.isEmpty,
    "remaining_hashes_equal": g131After.allSatisfy { r131Before[$0.key] == $0.value },
    "all_remaining_have_keep_prefix": g131After.keys.allSatisfy { $0.hasPrefix("NGG2Cycles/" + r131Keep.id + "/") },
    "before_keys": r131Before.keys.sorted().prefix(64).map { $0 },
    "after_keys": g131After.keys.sorted().prefix(64).map { $0 },
    "changed_keys": g131After.keys.filter { r131Before[$0] != g131After[$0] }.sorted().prefix(64).map { $0 }
]
print("DIAG RETENTION131 keep " + String(data: try t131Canonical(g131Diagnostic), encoding: .utf8)!)
if g131RetiresOld {
    t131Check(!g131After.isEmpty && g131After.filter { $0.key.hasPrefix("NGG2Cycles/" + r131Keep.id + "/") }.allSatisfy { r131Before[$0.key] == $0.value }
        && g131After.keys.allSatisfy { $0.hasPrefix("NGG2Cycles/" + r131Keep.id + "/") },
        "gates_preserve_kept_original_bytes")
    t131Check(try g131Witness(r131Keep.id) == g131KeepWitness && !g131KeepWitness.isEmpty, "kept_directory_all_bytes_modes_and_inodes_preserved")
}
t131Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0 && NG2Fake.paths().isEmpty,
    "gated_cleanup_issues_no_capture_activation_touch_or_gesture")
print("PASS TEST131 retention Runtime gates " + r131Case)
