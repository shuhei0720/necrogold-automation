// The public cleanup of published runs, what excludes it, and its recovery at the start. The helpers of
// ngg2_cycle_spool116_tests.swift and of the two ngg2_retention131 helper files precede it.
let r131Case = CommandLine.arguments.dropFirst().first ?? "published_cleanup"
NG2Fake.reset(.empty)
t131Owner = NG2Runtime.appOwner
// Runs of the kind played before today's stay readable as receipts only.
let r131Profile = r131Case == "earlier_kind" ? "normal-1-1-cycle-v1" : "normal-1-1-irregular-v1"
let r131Old = try t131Create(root116, id: t131ID(1), profile: r131Profile)
// The second one was not sent, so a cleaning keeps it.  Beside an unsent run no
// campaign begins: where one is played, both of the fixture were sent.
let r131Plays = ["capture_return", "current_published", "current_unpublished", "terminal_trace", "cancel_io",
    "seen_preserved", "poisoned_preserved"].contains(r131Case)
let r131Keep = try t131Create(root116, id: t131ID(2), published: r131Plays, profile: r131Profile)
let r131Before = try t131Originals(root116)
NG2RuntimeCycleTestHooks.spoolRoot = root116
let g132Startup = try g132SeedStartup()
let r131Runtime = NG2Runtime.shared
try g132RemoveStartupMarker(g132Startup)
let r131Operation = t131ID(990131)
/// One request of the app's loop: a mode of the only query method, or another method without one.
func r131Ask(_ id: String, _ mode: String?, _ extra: [String: JSONValue] = [:], method: String = "necro_native_irregular")
        -> ([String: JSONValue]?, JSONRPCError?) {
    var params: [String: JSONValue] = ["run_id": .string(id), "_necro_owner": .string(NG2Runtime.appOwner)]
    if let mode { params["mode"] = .string(mode) }
    for (key, value) in extra { params[key] = value }
    return r131Runtime.handle(method: method, params: params)
}
func r131Start(_ id: String) -> JSONRPCError? {
    NG2RuntimeCycleTestHooks.notificationAuthorization = "authorized"
    _ = r131Ask(t131ID(990130), "prepare")
    return r131Ask(id, nil, method: "necro_native_start").1
}
func r131Cancel(_ id: String) -> JSONRPCError? { r131Ask(id, nil, method: "necro_native_cancel").1 }
func r131Drained(_ id: String) -> Bool { r131Runtime.testReport(id)["workers_drained"] == .bool(true) }
func r131Call(_ action: String) -> ([String: JSONValue]?, JSONRPCError?) {
    r131Ask(r131Operation, "storage_retention", ["action": .string(action)])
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
        && payload["operation_id"] == .string(r131Operation) && payload["keep_run_id"] == .null, "public_closed13_shape")
    return payload
}
if g132Startup == nil {
    r131Wait("initial_metadata_scan_drained") {
        let answer = r131Ask(t131ID(990130), "prepare")
        return answer.0?["payload"]?.objectValue?["recovery_scan"] == .string("ready")
    }
}
if r131Case == "published_cleanup" {
    for changes in [["action": JSONValue.string("start")], ["action": .string("cleanup"), "keep_run_id": .null],
                    ["action": .string("cleanup"), "_necro_owner": .string("another")]] as [[String: JSONValue]] {
        t131Check(r131Ask(r131Operation, "storage_retention", changes).1?.code == -32602, "unknown_request_refused")
    }
    RemoteSession.shared.paused = true
    t131Check(r131Call("cleanup").1?.code == -32602, "paused_owner_refused")
    RemoteSession.shared.paused = false
    t131Check(try t131Originals(root116) == r131Before, "refused_requests_remove_nothing")
    let r131First = r131Call("cleanup")
    let r131State = r131First.0?["payload"]?.objectValue?["state"]?.stringValue ?? "none"
    print("EVIDENCE RETENTION131 published_cleanup old_published=true other_published=false rpc_error=\(r131First.1?.code ?? 0) state=\(r131State)")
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
    exit(0)
}
// TEST132 runs the real startup reconciler with an accepted TEST131 journal.
// Only an empty, exclusively created ApplicationSupport marker triggers init;
// the existing HOST spoolRoot still supplies every production journal byte.
final class G132Startup {
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
    let lock = NSLock()
    var marker: URL?
    var readerAdmissions = 0, contentReads = 0
    var boundaryFailed = false
    var recoveryChecks = 0
}
func g132SeedStartup() throws -> G132Startup? {
    guard ["startup_failed", "startup_pending", "startup_exclusive", "startup_validation", "startup_transient"].contains(r131Case) else { return nil }
    let state = G132Startup()
    NG2RuntimeCycleTestHooks.notificationAuthorization = "denied"
    guard r131Case != "startup_exclusive" else { return state }
    var accepted = false
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if point == "retention_after_intent_sync" { accepted = true; return false }; return true
    }
    do {
        _ = try NG2CycleSpool.testRetentionCleanup(rootURL: root116, operationID: t131ID(990132), owner: t131Owner,
            deadline: NG2Runtime.now() + 300_000_000_000)
    } catch {}
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    t131Check(accepted && FileManager.default.fileExists(atPath: root116.appendingPathComponent("NGG2Retention/journal.json").path),
        "startup_actual_accepted_retention_journal")
    t131Check(try t131Originals(root116) == r131Before, "startup_seed_preserves_all_originals")
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if point == "retention_after_tombstones_sync" {
            state.lock.lock()
            state.recoveryChecks += 1
            let first = state.recoveryChecks == 1
            state.lock.unlock()
            if first {
                state.entered.signal()
                _ = state.release.wait(timeout: .now() + 20)
            }
            state.lock.lock(); state.boundaryFailed = true; state.lock.unlock()
            return !first && r131Case == "startup_transient"
        }
        return true
    }
    guard let support = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first else {
        throw NSError(domain: "startup132-support-unavailable", code: 1)
    }
    try FileManager.default.createDirectory(at: support, withIntermediateDirectories: true)
    let marker = support.appendingPathComponent("NGG2Retention")
    // Existing user/runner storage is never removed or adopted as a fixture.
    guard mkdir(marker.path, mode_t(0o700)) == 0 else {
        throw NSError(domain: "startup132-exclusive-empty-marker", code: Int(errno))
    }
    state.marker = marker
    return state
}
func g132RemoveStartupMarker(_ state: G132Startup?) throws {
    guard let marker = state?.marker else { return }
    guard rmdir(marker.path) == 0 else { throw NSError(domain: "startup132-marker-remove", code: Int(errno)) }
    state?.marker = nil
}
func g132Prepare(_ changes: [String: JSONValue] = [:],
                 method: String = "necro_native_irregular") -> ([String: JSONValue]?, JSONRPCError?) {
    var params: [String: JSONValue] = ["run_id": .string(t131ID(990130)), "mode": .string("prepare"),
        "_necro_owner": .string(NG2Runtime.appOwner)]
    for (key, value) in changes { params[key] = value }
    return r131Runtime.handle(method: method, params: params)
}
func g132Payload(_ answer: ([String: JSONValue]?, JSONRPCError?), state: String) {
    let value = answer.0 ?? [:], payload = value["payload"]?.objectValue ?? [:]
    let reason = payload["reason"]?.stringValue ?? ""
    t131Check(!reason.isEmpty && reason.utf8.count <= 64
        && reason.utf8.allSatisfy({ (97...122).contains($0) || (48...57).contains($0) || $0 == 95 }),
        "startup_reason_bounded_source_code")
    t131Check(answer.1 == nil && Set(value.keys) == ["schema", "run_id", "profile", "mode", "payload"]
        && value["schema"] == .string("ngg2-irregular-cycle-v1")
        && value["run_id"] == .string(t131ID(990130)) && value["mode"] == .string("prepare")
        && value["profile"] == .string("normal-1-1-irregular-v1")
        && Set(payload.keys) == ["ready", "notification_authorization", "recovery_scan", "unpublished_run_ids", "reason"]
        && payload["ready"] == .bool(false) && payload["notification_authorization"] == .string("denied")
        && payload["recovery_scan"] == .string(state) && payload["unpublished_run_ids"] == .array([])
        && payload["reason"] == .string(state == "failed" ? "recovery_scan_failed_io_injected_retention_after_tombstones_sync"
            : "recovery_scan_pending"),
        "startup_" + state + "_closed_prepare_shape")
}
func g132OrdinaryEntriesRemainBlocked() {
    t131Check(r131Ask(t131ID(990130), "campaign_status", ["keepalive": .bool(false)]).1?.code == -32094,
        "startup_other_questions_keep_the_storage_guard")
    t131Check(r131Start(t131ID(990133))?.code == -32095, "startup_read_only_cannot_admit_game_start")
    if r131Case == "startup_exclusive" {
        t131Check(r131Payload(r131Call("cleanup"))["state"] == .string("queued"),
            "startup_read_only_keeps_same_active_cleanup")
    } else { g131Denied(r131Call("cleanup"), "startup_read_only_cannot_admit_new_cleanup") }
    t131Check(!r131Runtime.registerLegacyStorageWork(DispatchWorkItem {}), "startup_read_only_cannot_admit_legacy_work")
}
func g132RunStartup(_ state: G132Startup) throws {
    if r131Case == "startup_exclusive" {
        NG2RuntimeStorageTestHooks.beforeStorageWork = {
            state.entered.signal(); _ = state.release.wait(timeout: .now() + 20)
        }
        t131Check(r131Payload(r131Call("cleanup"))["state"] == .string("queued"), "startup_active_cleanup_queued")
    }
    t131Check(g131Wait(state.entered), "startup_actual_reconciler_or_exclusive_worker_entered")
    if r131Case == "startup_transient" {
        state.release.signal()
        r131Wait("transient_startup_recovers_from_the_same_accepted_journal") {
            g132Prepare().0?["payload"]?.objectValue?["recovery_scan"] == .string("ready")
        }
        state.lock.lock(); let attempts = state.recoveryChecks; state.lock.unlock()
        t131Check(attempts == 2, "startup_single_retry")
        t131Check(!FileManager.default.fileExists(atPath: root116.appendingPathComponent("NGG2Retention/journal.json").path),
            "startup_retry_closed_accepted_operation")
        t131Check(try t131Originals(root116) == r131Before.filter { $0.key.hasPrefix("NGG2Cycles/" + r131Keep.id + "/") },
            "startup_retry_preserves_kept_bytes")
        t131Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0, "startup_retry_issues_no_game_input")
        print("PASS TEST131 retention Runtime " + r131Case)
        return
    }
    if r131Case == "startup_failed" {
        state.release.signal()
        // The hook fails the actual durable-reconcile boundary. Poll only the
        // public RPC until its asynchronous catch has published failed.
        let end = Date().addingTimeInterval(2)
        var answer: ([String: JSONValue]?, JSONRPCError?) = (nil, nil)
        repeat {
            answer = g132Prepare()
            if answer.0?["payload"]?.objectValue?["recovery_scan"] == .string("failed") { break }
            RunLoop.current.run(until: Date().addingTimeInterval(0.005))
        } while Date() < end
        state.lock.lock(); let failed = state.boundaryFailed; state.lock.unlock()
        let scan = answer.0?["payload"]?.objectValue?["recovery_scan"]?.stringValue ?? "none"
        print("EVIDENCE STARTUP132 startup_failed accepted_journal=true reconcile_failed=\(failed) rpc_error=\(answer.1?.code ?? 0) state=\(scan)")
        t131Check(failed, "startup_actual_reconciliation_failure_reached")
        t131Check(answer.1 == nil && scan == "failed", "startup_failed_prepare_returns_cached_failed")
    }
    NG2RuntimeStorageTestHooks.afterStorageReaderAdmission = {
        state.lock.lock(); state.readerAdmissions += 1; state.lock.unlock()
    }
    NG2CycleSpoolTestHooks.beforeContentRead = { _ in
        state.lock.lock(); state.contentReads += 1; state.lock.unlock(); return false
    }
    let expectedScan = r131Case == "startup_failed" ? "failed" : (r131Case == "startup_exclusive" ? "ready" : "pending")
    let asked = Date(), answer = g132Prepare()
    t131Check(Date().timeIntervalSince(asked) < 1, "startup_prepare_prompt")
    g132Payload(answer, state: expectedScan)
    if r131Case == "startup_validation" {
        let invalidParameters: [[String: JSONValue]] = [["extra": .bool(false)], ["request_authorization": .bool(true)], ["_necro_owner": .string("unknown-owner")],
            ["_necro_owner": .string("")], ["run_id": .string("BAD")]]
        for changes in invalidParameters {
            t131Check(g132Prepare(changes).1?.code == -32602, "startup_invalid_prepare_rejected")
        }
        RemoteSession.shared.paused = true
        t131Check(g132Prepare().1?.code == -32602, "startup_paused_owner_rejected")
        RemoteSession.shared.paused = false
        for method in ["necro_native_start", "necro_native_cancel", "unknown"] {
            let invalid = g132Prepare(method: method)
            t131Check(invalid.0 == nil && invalid.1 != nil, "startup_wrong_method_rejected_" + method)
        }
        t131Check(g132Prepare(["mode": .string("manifest")]).1?.code == -32094,
            "startup_nonprepare_does_not_take_read_only_path")
    }
    g132OrdinaryEntriesRemainBlocked()
    NG2RuntimeStorageTestHooks.afterStorageReaderAdmission = nil
    NG2CycleSpoolTestHooks.beforeContentRead = nil
    t131Check(state.readerAdmissions == 0 && state.contentReads == 0, "startup_probe_no_storage_reader_or_content_read")
    t131Check(try t131Originals(root116) == r131Before, "startup_probe_preserves_all_originals")
    t131Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0 && NG2Fake.paths().isEmpty,
        "startup_probe_no_capture_activation_touch_or_gesture")
    // Pending/active workers stay held until every read-only assertion passes.
    // Reconcile cuts fail rather than manufacture future successful cleanup.
    state.release.signal()
    print("PASS TEST131 retention Runtime " + r131Case)
}
if let state = g132Startup {
    try g132RunStartup(state)
    exit(0)
}

// Existing TEST131 cases run after the immutable metadata-scan prefix.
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
// TEST142: an actual cycle run's terminal record carries the controller's
// replay trace within the terminal room, decodable to its recorded length,
// hash and header, starting with the run's own create call. Returns nil, or
// the first condition that does not hold, so a failure names its cause.
func g131ReplayTraceFailure(_ id: String) -> String? {
    let directory = root116.appendingPathComponent("NGG2Cycles/" + id)
    guard let names = try? FileManager.default.contentsOfDirectory(atPath: directory.path) else { return "no_run_directory" }
    guard let name = names.first(where: { $0.hasPrefix("record-") && $0.hasSuffix("-terminal.json") }) else {
        return "no_terminal_record"
    }
    guard let bytes = try? Data(contentsOf: directory.appendingPathComponent(name)) else { return "unreadable_terminal_record" }
    guard bytes.count <= 512 * 1024 else { return "terminal_record_over_512k_\(bytes.count)" }
    guard let record = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
          let payload = record["payload"] as? [String: Any],
          let controller = payload["controller"] as? [String: Any] else { return "no_controller_payload" }
    // The run of this case has the whole terminal room: the phone's state is in the record.
    guard let environment = controller["environment"] as? [String: Any],
          environment["schema"] as? String == "ngg2-environment-v1",
          let system = environment["os"] as? String, !system.isEmpty,
          let machine = environment["machine"] as? String, !machine.isEmpty,
          (environment["processors"] as? Int ?? 0) >= 1, (environment["physical_memory"] as? Int ?? 0) > 0,
          (environment["uptime_ns"] as? Int ?? 0) > 0 else { return "no_environment" }
    guard let trace = controller["trace"] as? [String: Any] else { return "no_trace_key" }
    guard trace["schema"] as? String == "ngg2-replay-trace-v1" else { return "trace_schema" }
    if let omitted = trace["omitted"] as? String {
        return "trace_omitted_" + omitted + "_limit_\((trace["limit_bytes"] as? Int) ?? -1)"
    }
    guard trace["encoding"] as? String == "deflate-raw", let level = trace["level"] as? Int, (0...2).contains(level),
          let size = trace["raw_bytes"] as? Int, size >= 128 + 80 else { return "trace_fields" }
    guard let text = trace["data_base64"] as? String, let packed = Data(base64Encoded: text),
          trace["compressed_bytes"] as? Int == packed.count else { return "trace_data" }
    guard let inflated = try? (packed as NSData).decompressed(using: .zlib) else { return "trace_inflate" }
    let raw = Data(referencing: inflated)
    guard raw.count == size, t131SHA(raw) == trace["raw_sha256"] as? String else { return "trace_length_or_hash_\(raw.count)" }
    func word(_ offset: Int) -> Int {
        var value = 0
        for index in 0..<4 { value |= Int(raw[raw.startIndex + offset + index]) << (8 * index) }
        return value
    }
    guard raw.prefix(8) == Data("NG2TRACE".utf8), word(8) == 2, word(16) == level else {
        return "trace_header_version_\(word(8))_level_\(level)_held_\(word(16))"
    }
    // Version 2: the decisions written cannot exceed those made, in records of the stated size.
    guard word(124) == 48 + word(44), word(120) <= word(116), word(120) <= 32 else {
        return "trace_decisions_made_\(word(116))_written_\(word(120))_record_\(word(124))_scene_\(word(44))"
    }
    guard word(52) >= 1, word(68) == 0, word(72) >= 1 else {
        return "trace_calls_total_\(word(52))_first_\(word(68))_held_\(word(72))"
    }
    guard word(128 + 4) & 0xffff == 2 else { return "trace_first_kind_\(word(128 + 4) & 0xffff)" }
    return nil
}
// TEST146: the terminal record names every trace part of the run, each part
// is a record before it with the named SHA, and the parts join from the
// controller's creation call (number 0, first call 0) to the last, marked
// final, with no gap.
func g131TracePartsFailure(_ id: String) -> String? {
    let directory = root116.appendingPathComponent("NGG2Cycles/" + id)
    guard let names = try? FileManager.default.contentsOfDirectory(atPath: directory.path),
          let terminalName = names.first(where: { $0.hasPrefix("record-") && $0.hasSuffix("-terminal.json") }),
          let terminalBytes = try? Data(contentsOf: directory.appendingPathComponent(terminalName)),
          let terminal = (try? JSONSerialization.jsonObject(with: terminalBytes)) as? [String: Any],
          let controller = (terminal["payload"] as? [String: Any])?["controller"] as? [String: Any] else { return "no_terminal_controller" }
    guard let summary = controller["trace_parts"] as? [String: Any],
          summary["schema"] as? String == "ngg2-trace-parts-v1" else { return "no_trace_parts" }
    guard summary["complete"] as? Bool == true, summary["broken"] as? Bool == false, summary["failed"] as? Bool == false,
          summary["limit_stop"] as? Bool == false, summary["failure"] == nil,
          let count = summary["parts"] as? Int, count >= 1, summary["next_number"] as? Int == count,
          summary["taken"] as? Int == count, let rows = summary["records"] as? [[String: Any]], !rows.isEmpty else {
        return "trace_parts_summary_" + String(describing: summary.filter { $0.key != "records" })
    }
    guard let terminalSequence = Int(terminalName.dropFirst(7).prefix(4)) else { return "terminal_name" }
    var expectedNumber = 0, nextCall = 0, final = false
    for row in rows {
        guard let sequence = row["sequence"] as? Int, sequence < terminalSequence, let digest = row["sha256"] as? String,
              let bytes = try? Data(contentsOf: directory.appendingPathComponent(String(format: "record-%04d-trace_part.json", sequence))),
              t131SHA(bytes) == digest,
              let record = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
              let payload = record["payload"] as? [String: Any], payload["schema"] as? String == "ngg2-trace-part-v1",
              payload["encoding"] as? String == "deflate-raw", payload["first_number"] as? Int == expectedNumber,
              let parts = payload["parts"] as? [[String: Any]], parts.count == payload["count"] as? Int,
              row["first_number"] as? Int == expectedNumber, row["count"] as? Int == parts.count else {
            return "trace_part_record_\(row["sequence"] ?? "?")"
        }
        for part in parts {
            guard !final, part["number"] as? Int == expectedNumber, let text = part["data_base64"] as? String,
                  let packed = Data(base64Encoded: text), part["compressed_bytes"] as? Int == packed.count,
                  let inflated = try? (packed as NSData).decompressed(using: .zlib) else { return "trace_part_\(expectedNumber)_data" }
            let raw = Data(referencing: inflated)
            func word(_ offset: Int) -> Int {
                var value = 0
                for index in 0..<4 { value |= Int(raw[raw.startIndex + offset + index]) << (8 * index) }
                return value
            }
            guard raw.count == part["raw_bytes"] as? Int, t131SHA(raw) == part["raw_sha256"] as? String, raw.count >= 96,
                  raw.prefix(8) == Data("NG2PART".utf8) + Data([0]), word(16) == expectedNumber,
                  word(24) == nextCall, word(28) >= 1 || word(20) == 1, word(88) == raw.count - 96,
                  (word(20) == 1) == (part["final"] as? Bool == true) else { return "trace_part_\(expectedNumber)_header" }
            final = word(20) == 1; nextCall += word(28); expectedNumber += 1
        }
    }
    guard final, expectedNumber == count, summary["streamed_calls"] as? Int ?? -1 >= nextCall else {
        return "trace_parts_end_final_\(final)_parts_\(expectedNumber)_calls_\(nextCall)"
    }
    return nil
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
/// Unsent runs of this process, which a cleaning leaves.
var g131Others: [String] = []
if r131Case == "retain_transient" || r131Case == "retain_persistent" {
    let persistent = r131Case == "retain_persistent"
    var attempts = 0
    let faultLock = NSLock()
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        guard point == "retention_before_unlink" else { return true }
        faultLock.lock(); defer { faultLock.unlock() }
        if !persistent && attempts >= 2 { return true }
        attempts += 1
        return false
    }
    t131Check(r131Payload(r131Call("cleanup"))["state"] == .string("queued"), "live_accepted_before_uncertain_io")
    if persistent {
        r131Wait("unresolved_status_is_returned") { r131Payload(r131Call("status"))["restart_required"] == .bool(true) }
        let observed = g132Prepare().0?["payload"]?.objectValue
        t131Check(observed?["recovery_scan"] == .string("failed")
            && observed?["reason"] == .string("recovery_scan_failed_io_injected_retention_before_unlink"),
            "unresolved_preserves_its_specific_public_reason")
        t131Check(FileManager.default.fileExists(atPath: root116.appendingPathComponent("NGG2Retention/journal.json").path)
            && (try? g131Witness(r131Keep.id)) == g131KeepWitness, "unresolved_preserves_accepted_journal_and_kept_source")
        g131RetiresOld = false
    } else {
        r131Wait("completed_after_one_bounded_retry") { r131Payload(r131Call("status"))["state"] == .string("completed") }
        t131Check(r131Payload(r131Call("status"))["restart_required"] == .bool(false)
            && g132Prepare().0?["payload"]?.objectValue?["recovery_scan"] == .string("ready"), "recovered_retention_ready")
    }
    faultLock.lock(); let count = attempts; faultLock.unlock()
    t131Check(count == (persistent ? 3 : 2), "live_preserves_original_cleanup_and_single_reconcile_retry")
} else if r131Case == "stream_busy" {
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
    NG2RuntimeStorageTestHooks.afterStorageReaderAdmission = {
        entered.signal(); _ = release.wait(timeout: .now() + 20)
    }
    DispatchQueue.global().async {
        _ = r131Ask(t131ID(990130), "campaign_status", ["keepalive": .bool(false)])
        returned.signal()
    }
    t131Check(g131Wait(entered), "ordinary_storage_reader_admitted")
    g131Denied(r131Call("cleanup"), "ordinary_reader_actual_return_blocks_cleanup")
    t131Check(try t131Originals(root116) == r131Before, "reader_keeps_every_original")
    NG2RuntimeStorageTestHooks.afterStorageReaderAdmission = nil; release.signal()
    t131Check(g131Wait(returned), "ordinary_storage_reader_actual_return")
    g131Success()
} else if r131Case == "exclusive_return" {
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
    NG2RuntimeStorageTestHooks.afterPersistenceEnqueueBeforeReturn = {
        entered.signal(); _ = release.wait(timeout: .now() + 20)
    }
    t131Check(r131Payload(r131Call("cleanup"))["state"] == .string("queued"), "exclusive_cleanup_admitted")
    t131Check(g131Wait(entered), "cleanup_result_enqueued_before_actual_return")
    t131Check(r131Runtime.hasLease && !r131Runtime.beginStreamCapture(), "cleanup_actual_tail_holds_exclusive")
    let other = DispatchWorkItem {}
    t131Check(!r131Runtime.registerLegacyStorageWork(other), "cleanup_actual_tail_excludes_legacy_enqueue")
    t131Check(r131Runtime.storageMaintenanceBlocksLegacy, "cleanup_actual_tail_skips_the_keep_awake_beat")
    t131Check(r131Start(t131ID(990199))?.code == -32095, "game_start_excluded_until_cleanup_actual_return")
    t131Check(try t131Originals(root116).filter { $0.key.hasPrefix("NGG2Cycles/" + r131Keep.id + "/") } == r131Before.filter {
        $0.key.hasPrefix("NGG2Cycles/" + r131Keep.id + "/") }, "cleanup_tail_keeps_the_unsent_original")
    NG2RuntimeStorageTestHooks.afterPersistenceEnqueueBeforeReturn = nil; release.signal()
    r131Wait("cleanup_actual_return_releases_final_result") {
        r131Payload(r131Call("status"))["state"] == .string("completed") && !r131Runtime.hasLease
    }
    t131Check(r131Runtime.beginStreamCapture(), "cleanup_actual_return_releases_stream_gate")
    t131Check(!r131Runtime.storageMaintenanceBlocksLegacy, "finished_cleanup_restores_the_keep_awake_beat")
    r131Runtime.endStreamCapture()
} else if r131Case == "capture_return" {
    let heldLock = NSLock(), release = DispatchSemaphore(value: 0)
    var held = false
    NG2RuntimeStorageTestHooks.afterCaptureThreadEnqueueBeforeReturn = { _ in
        heldLock.lock(); held = true; heldLock.unlock(); _ = release.wait(timeout: .now() + 20)
    }
    let id = t131ID(990201)
    t131Check(r131Start(id) == nil, "campaign_started")
    r131Wait("the_game_is_asked_for_a_picture") { NG2Fake.countRequests() > 0 }
    _ = r131Cancel(id)
    r131Wait("capture_thread_at_actual_tail") { heldLock.lock(); defer { heldLock.unlock() }; return held }
    t131Check(r131Runtime.testReport(id)["workers_drained"] == .bool(false) && r131Runtime.hasLease,
        "capture_done_flag_is_not_actual_return")
    t131Check(!r131Runtime.storageMaintenanceBlocksLegacy, "a_run_does_not_skip_the_keep_awake_beat")
    g131Denied(r131Call("cleanup"), "capture_actual_tail_blocks_cleanup")
    t131Check(try t131Originals(root116).filter { r131Before[$0.key] != nil } == r131Before, "capture_tail_keeps_every_original")
    NG2RuntimeStorageTestHooks.afterCaptureThreadEnqueueBeforeReturn = nil; release.signal()
    r131Wait("capture_thread_actual_return") { r131Drained(id) }
    g131Others = [id]
    g131Success()
    t131Check(r131Runtime.testReport(id)["workers_drained"] == .bool(true), "cleanup_keeps_the_unsent_run_of_this_process")
    t131Check(NG2Fake.countTouches() == 0 && NG2Fake.paths().isEmpty, "the_cancelled_campaign_sent_no_input")
    NG2Fake.reset(.empty)
} else if r131Case == "exporter_return" {
    func query(_ mode: String, _ extra: [String: JSONValue] = [:]) -> ([String: JSONValue]?, JSONRPCError?) { r131Ask(r131Old.id, mode, extra) }
    var manifest: [String: JSONValue] = [:]
    r131Wait("actual_recovered_export_manifest") {
        let answer = query("manifest"); manifest = answer.0?["payload"]?.objectValue ?? [:]
        return answer.1 == nil && manifest["manifest_json"]?.stringValue != nil
    }
    let publication: [String: JSONValue] = ["export_id": manifest["export_id"]!, "manifest_sha256": manifest["manifest_sha256"]!,
        "archive_sha256": .string(r131Old.archiveSHA)]
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
    NG2CycleExportStorageTestHooks.afterWorkBeforeReturn = { entered.signal(); _ = release.wait(timeout: .now() + 20) }
    _ = query("published", publication)
    t131Check(g131Wait(entered), "publication_writer_at_actual_tail")
    let accepted = query("published", publication)
    t131Check(accepted.1 == nil && accepted.0?["payload"]?.objectValue?["accepted"] == .bool(true), "publication_retry_detaches_recovered_run")
    t131Check(r131Payload(r131Call("cleanup"))["state"] == .string("queued"), "cleanup_waits_exporter_fifo")
    t131Check(r131Payload(r131Call("status"))["state"] == .string("queued") && r131Runtime.hasLease,
        "weak_exporter_registry_keeps_actual_tail_excluded")
    t131Check(try t131Originals(root116) == r131Before, "exporter_actual_tail_keeps_every_original")
    NG2CycleExportStorageTestHooks.afterWorkBeforeReturn = nil; release.signal()
    r131Wait("exporter_actual_return_allows_cleanup") { r131Payload(r131Call("status"))["state"] == .string("completed") }
} else if r131Case == "current_published" || r131Case == "current_unpublished" {
    // The run this process played last: sent, its directory goes and its receipt still answers; not sent, it stays.
    let id = t131ID(990202)
    t131Check(r131Start(id) == nil, "public_current_cycle_start")
    _ = r131Cancel(id)
    func query(_ mode: String, _ extra: [String: JSONValue] = [:]) -> ([String: JSONValue]?, JSONRPCError?) { r131Ask(id, mode, extra) }
    r131Wait("current_cycle_actual_workers_drained") { r131Drained(id) }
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
    g131Success()
    g131RetiresOld = false
    if r131Case == "current_published" {
        t131Check(query("manifest").1?.code == -32098, "retired_current_resident_fd_and_export_cache_detached")
        let acknowledged = query("published", publication)
        t131Check(acknowledged.1 == nil && acknowledged.0?["payload"]?.objectValue?["accepted"] == .bool(true),
            "retired_current_publication_retry_ack_preserved")
        t131Check(!FileManager.default.fileExists(atPath: root116.appendingPathComponent("NGG2Cycles/" + id).path),
            "old_current_published_directory_retired")
        t131Check(try t131Originals(root116).isEmpty, "every_sent_run_retired")
    } else {
        let after = try t131Originals(root116)
        let prefix = "NGG2Cycles/" + id + "/"
        let original = before.filter { $0.key.hasPrefix(prefix) }
        t131Check(!original.isEmpty && original.allSatisfy { after[$0.key] == $0.value }, "unpublished_current_all_original_bytes_preserved")
        t131Check(try g131Witness(id) == currentWitness, "unpublished_current_modes_and_inodes_preserved")
        // Its directory and the folder its export was built in, which bears its identity.
        t131Check(after.keys.allSatisfy { $0.hasPrefix(prefix) || $0.hasPrefix("NGG2RecoveryExports/" + id + "-") },
            "only_the_unsent_run_is_preserved")
        t131Check(query("manifest").0?["payload"]?.objectValue?["export_id"] == manifest["export_id"],
            "unpublished_current_export_still_answers")
    }
} else if r131Case == "terminal_trace" {
    // current_* cancel at once, before the run's store is ready: no core is
    // started and no last record written. Here the run really starts; no
    // picture comes, the Runtime stops the run itself, and its last record
    // must carry the replay trace.
    g131RetiresOld = false
    let id = t131ID(990204)
    t131Check(r131Start(id) == nil, "trace_cycle_start")
    let directory = root116.appendingPathComponent("NGG2Cycles/" + id)
    var names: [String] = [], drained = false
    let end = Date().addingTimeInterval(45)
    repeat {
        names = ((try? FileManager.default.contentsOfDirectory(atPath: directory.path)) ?? []).filter { $0.hasPrefix("record-") }.sorted()
        drained = r131Drained(id)
        if drained && names.contains(where: { $0.hasSuffix("-terminal.json") }) { break }
        RunLoop.current.run(until: Date().addingTimeInterval(0.005))
    } while Date() < end
    let failure = g131ReplayTraceFailure(id)
    NG2Fake.lock.lock(); let requests = NG2Fake.requests; NG2Fake.lock.unlock()
    print("EVIDENCE TRACE142 terminal_trace records=" + names.joined(separator: ",") + " drained=\(drained) requests=\(requests) "
        + "touches=\(NG2Fake.countTouches()) result=" + (failure ?? "ok"))
    t131Check(drained, "trace_cycle_stops_itself_and_drains")
    t131Check(failure == nil, "terminal_record_carries_controller_replay_trace_" + (failure ?? "ok"))
    let partsFailure = g131TracePartsFailure(id)
    print("EVIDENCE TRACE146 terminal_trace_parts result=" + (partsFailure ?? "ok"))
    t131Check(partsFailure == nil, "terminal_record_names_every_trace_part_from_creation_" + (partsFailure ?? "ok"))
    t131Check(NG2Fake.countTouches() == 0 && NG2Fake.paths().isEmpty, "trace_cycle_issued_no_input")
    // The closing check covers the cleanup gates; this case runs no cleanup,
    // and only its own run captured.
    NG2Fake.reset(.empty)
} else if r131Case == "multi_publication" {
    let firstPublication = try t131AddRecoveryPublication(root116, runID: r131Old.id, ordinal: 1)
    let secondPublication = try t131AddRecoveryPublication(root116, runID: r131Old.id, ordinal: 2)
    let source = try NG2CycleSpool.testRecover(rootURL: root116, runID: r131Old.id, owner: t131Owner)
    let sourceReceipt = try source.records().last!
    func receiptSHA(_ publication: RetentionFixture131) throws -> String {
        try source.testRecoveryExports(owner: "read-only-receipt").compactMap { try $0.records().last }.first {
            $0.kind == "published" && $0.payload["export_id"] as? String == publication.exportID
                && $0.payload["manifest_sha256"] as? String == publication.manifestSHA
                && $0.payload["archive_sha256"] as? String == publication.archiveSHA
        }!.sha256
    }
    let expected = [(r131Old, sourceReceipt.sha256), (firstPublication, try receiptSHA(firstPublication)), (secondPublication, try receiptSHA(secondPublication))]
    t131Check(Set(expected.map { $0.0.exportID }).count == 3, "three_distinct_immutable_publications_exist")
    g131Success()
    // In this process and in the next one, which reads the marker of the removed run.
    for (publication, receiptSHA) in expected + expected {
        if publication.exportID == expected[0].0.exportID { r131Runtime.testRestartApp() }
        let answer = r131Ask(r131Old.id, "published", ["export_id": .string(publication.exportID),
            "manifest_sha256": .string(publication.manifestSHA), "archive_sha256": .string(publication.archiveSHA)])
        let value = answer.0?["payload"]?.objectValue ?? [:]
        t131Check(answer.1 == nil && value["accepted"] == .bool(true) && value["export_id"] == .string(publication.exportID)
            && value["manifest_sha256"] == .string(publication.manifestSHA) && value["archive_sha256"] == .string(publication.archiveSHA)
            && value["receipt_sha256"] == .string(receiptSHA), "every_original_and_recovery_publication_retry_ack_survives")
    }
    let wrong = r131Ask(r131Old.id, "published", ["export_id": .string(firstPublication.exportID),
        "manifest_sha256": .string(r131Old.manifestSHA), "archive_sha256": .string(r131Old.archiveSHA)])
    t131Check(wrong.1?.code == -32098, "mixed_publication_tuple_does_not_acknowledge")
    t131Check(r131Start(r131Old.id)?.code == -32098, "the_identity_of_a_removed_run_is_not_used_again")
} else if r131Case == "earlier_kind" {
    let receipt = try NG2CycleSpool.testRecover(rootURL: root116, runID: r131Old.id, owner: t131Owner).records().last!.sha256
    func acknowledged(_ archive: String) -> ([String: JSONValue]?, JSONRPCError?) {
        r131Ask(r131Old.id, "published", ["export_id": .string(r131Old.exportID),
            "manifest_sha256": .string(r131Old.manifestSHA), "archive_sha256": .string(archive)])
    }
    // Asked for, a run that was not received is refused and keeps its files.
    var refusal: JSONRPCError?
    r131Wait("an_unreceived_run_of_an_earlier_kind_is_refused") {
        refusal = r131Ask(r131Keep.id, "manifest", ["images": .array([])]).1
        return refusal?.code == -32096
    }
    t131Check(try t131Originals(root116) == r131Before, "the_refusal_changes_nothing")
    g131Success()
    for _ in 0..<2 {
        t131Check(acknowledged(r131Old.archiveSHA).0?["payload"]?.objectValue?["receipt_sha256"] == .string(receipt),
            "the_receipt_of_an_earlier_kind_is_answered_after_the_cleaning")
        t131Check(acknowledged(String(repeating: "c", count: 64)).1?.code == -32098, "another_archive_is_not_acknowledged")
        r131Runtime.testRestartApp()
    }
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
    t131Check(try t131Originals(root116) == r131Before, "unknown_resolver_keeps_every_original")
} else if r131Case == "main_return" {
    // A closure of the UI that began before the cleaning is waited for on the main thread.
    let gate = NSLock(), asked = DispatchSemaphore(value: 0), others = DispatchSemaphore(value: 0)
    var mainActive = false, mainFinished = false, overlapped = false
    NG2RuntimeStorageTestHooks.beforeStorageWork = { gate.lock(); overlapped = overlapped || mainActive; gate.unlock() }
    DispatchQueue.main.async {
        t131Check(r131Runtime.leaseError("tap") == nil, "main_work_admitted_before_the_cleaning")
        gate.lock(); mainActive = true; gate.unlock()
        DispatchQueue.global().async { _ = r131Call("cleanup"); asked.signal() }
        t131Check(asked.wait(timeout: .now() + 15) == .success, "cleaning_admitted_while_the_old_closure_runs")
        r131Runtime.testAfterQueuedWork { others.signal() }
        t131Check(others.wait(timeout: .now() + 15) == .success, "every_other_queue_passed_while_main_is_held")
        gate.lock(); mainActive = false; mainFinished = true; gate.unlock()
    }
    r131Wait("main_closure_returned") { gate.lock(); defer { gate.unlock() }; return mainFinished }
    r131Wait("cleanup_only_after_the_main_closure") { r131Payload(r131Call("status"))["state"] == .string("completed") }
    gate.lock(); let early = overlapped; gate.unlock()
    t131Check(!early, "main_actual_return_precedes_the_cleaning")
    NG2RuntimeStorageTestHooks.beforeStorageWork = nil
} else if r131Case == "cancel_io" {
    // Ending a campaign asks the storage nothing; beginning one does, and refuses what it cannot read.
    g131RetiresOld = false
    let id = t131ID(990205)
    t131Check(r131Start(id) == nil, "campaign_admitted_before_the_disk_fault")
    let marker = root116.appendingPathComponent("NGG2Retired/" + String(id.prefix(2)))
    try FileManager.default.createDirectory(at: marker, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
    let file = marker.appendingPathComponent(id + ".json")
    try Data("not a marker".utf8).write(to: file)
    try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: file.path)
    t131Check((try? NG2CycleSpool.testRetiredIdentity(rootURL: root116, id: id)) == nil, "the_lookup_really_fails")
    t131Check(r131Cancel(id) == nil, "cancel_does_not_wait_for_the_failed_lookup")
    r131Wait("cancelled_campaign_drains_in_spite_of_the_fault") { r131Drained(id) }
    t131Check(r131Start(id)?.code == -32094, "a_start_of_an_unreadable_identity_is_refused")
    NG2Fake.reset(.empty)
} else if r131Case == "owner_loss" || r131Case == "deadline_before_worker" {
    // Lost after the admission and before the first durable step: a definite answer and nothing removed.
    g131RetiresOld = false
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), returned = DispatchSemaphore(value: 0)
    let clockLock = NSLock(); var now = DispatchTime.now().uptimeNanoseconds
    if r131Case == "deadline_before_worker" {
        NG2RuntimeTestHooks.clock = { clockLock.lock(); defer { clockLock.unlock() }; return now }
        NG2CycleSpoolTestHooks.storageClock = NG2RuntimeTestHooks.clock
    }
    NG2RuntimeStorageTestHooks.afterExclusiveAdmission = { entered.signal(); _ = release.wait(timeout: .now() + 15) }
    DispatchQueue.global().async { _ = r131Call("cleanup"); returned.signal() }
    t131Check(g131Wait(entered), "cleaning_admitted_before_the_loss")
    if r131Case == "owner_loss" { RemoteSession.shared.paused = true }
    else { clockLock.lock(); now += 300_000_000_000; clockLock.unlock() }
    NG2RuntimeStorageTestHooks.afterExclusiveAdmission = nil; release.signal()
    t131Check(g131Wait(returned), "cleaning_request_returned")
    r131Wait("lost_cleaning_actual_return") { !r131Runtime.hasLease }
    RemoteSession.shared.paused = false
    let lost = r131Payload(r131Call("status"))
    t131Check(lost["state"] == .string("closed") && lost["reason"] == .string("not_accepted") && lost["restart_required"] == .bool(false),
        "loss_before_the_first_durable_step_is_definite \(lost)")
    t131Check(try t131Originals(root116) == r131Before, "loss_before_the_first_durable_step_removes_nothing")
} else if r131Case == "seen_preserved" || r131Case == "poisoned_preserved" {
    // A cleaning gives back neither the runs a process may begin nor an input whose result is unknown.
    let id = t131ID(990206)
    if r131Case == "seen_preserved" { NG2RuntimeTestHooks.processRunLimit = 1 }
    else { NG2Fake.reset(.pause); NG2Fake.lock.lock(); NG2Fake.failTouch = true; NG2Fake.lock.unlock() }
    t131Check(r131Start(id) == nil, "the_last_run_of_this_process_starts")
    if r131Case == "seen_preserved" { _ = r131Cancel(id) }
    r131Wait("the_last_run_drains") { r131Drained(id) }
    if r131Case == "poisoned_preserved" {
        t131Check(NG2Fake.countTouches() == 1 && r131Runtime.testReport(id)["input_state"] == .int(4) && r131Runtime.hasLease,
            "a_tap_with_an_unknown_result_is_established")
    }
    let input = [NG2Fake.requests, NG2Fake.countActivations(), NG2Fake.countTouches(), NG2Fake.paths().count]
    g131Others = [id]
    g131Success()
    t131Check(r131Payload(r131Call("status"))["restart_required"] == .bool(true), "cleaning_never_resets_the_process_bounds")
    t131Check(r131Start(t131ID(990207)) != nil
        && input == [NG2Fake.requests, NG2Fake.countActivations(), NG2Fake.countTouches(), NG2Fake.paths().count],
        "no_new_run_and_no_input_after_the_bound")
    if r131Case == "poisoned_preserved" { t131Check(r131Runtime.hasLease, "the_frozen_ui_survives_the_cleaning") }
    NG2Fake.reset(.empty)
} else { t131Check(false, "unknown_gate_case") }
let g131After = try t131Originals(root116)
if g131RetiresOld {
    let unsent = (r131Plays ? [] : [r131Keep.id]) + g131Others
    t131Check(g131After.keys.allSatisfy { key in unsent.contains { key.hasPrefix("NGG2Cycles/" + $0 + "/") } }
        && unsent.allSatisfy { id in g131After.keys.contains { $0.hasPrefix("NGG2Cycles/" + id + "/") } }, "only_unsent_runs_stay")
    t131Check(r131Plays || (!g131KeepWitness.isEmpty && (try? g131Witness(r131Keep.id)) == g131KeepWitness),
        "kept_directory_all_bytes_modes_and_inodes_preserved")
}
t131Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0 && NG2Fake.paths().isEmpty,
    "gated_cleanup_issues_no_capture_activation_touch_or_gesture")
print("PASS TEST131 retention Runtime " + r131Case)
