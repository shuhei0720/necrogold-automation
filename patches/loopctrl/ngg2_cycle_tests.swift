// The Runtime from one shop to the next: pause, record, restart, the next run.
// The pictures, the clock and (except in chain_real_judgement) the judgement of
// the goods are the fixture's; the C core, the records and the taps are real.
// TEST094 actual Runtime callbacks with procedural pixels, clock and classifier
// results. These tests do not assert game accuracy, device speed or ZIP bytes.
final class CycleFixtureClock {
    private let gate = NSLock()
    private var value = DispatchTime.now().uptimeNanoseconds
    func now() -> UInt64 { gate.lock(); defer { gate.unlock() }; value += 1_000; return value }
    func advance(_ amount: UInt64) { gate.lock(); value += amount; gate.unlock() }
}
/// The state the app's export starts from.
func cyclePayload(_ id: String) -> [String: JSONValue] { runtime.testStatus(id).0 ?? [:] }
func cycleCompanion(_ id: String) -> [String: JSONValue] { cyclePayload(id)["cycle"]?.objectValue ?? [:] }
/// Of a root: its whole campaign has ended.
func cycleDrained(_ id: String) -> Bool { drained(id) && cyclePayload(id)["workers_drained"]?.boolValue == true }
/// The case has read the storage before (cycleCase); its root is the campaign's first run.
func cycleStart(_ id: String) {
    fixtureFailureSnapshot = {
        let campaign = campaignStatus(id, keepalive: false).0?["payload"]?.objectValue ?? [:]
        let active = campaign["active_run_id"]?.stringValue ?? id
        return ["campaign": .object(campaign), "state": .object(cyclePayload(active)), "report": .object(report(active)),
            "restart_yield": .object(runtime.testRestartYield(active) ?? [:]),
            "touches": .int(NG2Fake.countTouches()), "captures": .int(NG2Fake.countRequests()),
            "taps": .int(NG2Fake.taps().count), "paths": .int(NG2Fake.paths().count),
            "activations": .int(NG2Fake.countActivations())]
    }
    let answer = call("necro_native_start", id)
    require(answer.1 == nil && answer.0?["run_id"]?.stringValue == id, "cycle094_start_accepted")
}
func cycleProof(_ outcome: Int32) {
    NG2RuntimeCycleTestHooks.classificationResult = { _, scene, result in
        let start = result.started_ns, end = NG2Runtime.now()
        ng2_fixture_cycle_result(scene, start, end, outcome, &result)
    }
}
func cyclePixels(worldX: Int32 = 0, goods: Bool = true) -> Data {
    var bytes = Data(count: 896 * 414 * 4)
    let count = bytes.count
    bytes.withUnsafeMutableBytes { raw in
        require(ng2_fixture_floor_pixels_rgba(raw.bindMemory(to: UInt8.self).baseAddress, count,
            worldX, 0, 0.5, goods ? 1 : 0) == 1, "cycle094_procedural_pixels")
    }
    return bytes
}
func cycleSearchPixels(worldX: Int32, variant: Int32, goods: Int32 = 0) -> Data {
    var bytes = Data(count: 896 * 414 * 4)
    let count = bytes.count
    bytes.withUnsafeMutableBytes { raw in
        require(ng2_fixture_cycle_search_rgba(raw.bindMemory(to: UInt8.self).baseAddress, count,
            worldX, variant, goods) == 1, "cycle094_procedural_search_pixels")
    }
    return bytes
}
func resetCycleFixture(_ root: URL) -> CycleFixtureClock {
    NG2Fake.reset(.walk)
    let clock = CycleFixtureClock()
    NG2RuntimeTestHooks.clock = { clock.now() }
    NG2RuntimeCycleTestHooks.spoolRoot = root
    NG2RuntimeCycleTestHooks.notificationAuthorization = "authorized"
    NG2RuntimeCycleTestHooks.beforeClassification = nil
    NG2RuntimeCycleTestHooks.classificationResult = nil
    NG2RuntimeCycleTestHooks.beforeClassificationCommit = nil
    NG2RuntimeCycleTestHooks.beforeCheckpointWrite = nil
    NG2RuntimeCycleTestHooks.beforeIntentWrite = nil
    NG2RuntimeCycleTestHooks.beforePersistenceCommit = nil
    NG2RuntimeCycleTestHooks.afterNotification = nil
    NG2RuntimeCycleTestHooks.afterTerminalDrainPass = nil
    NG2RuntimeCycleTestHooks.irregularRGBA = nil
    NG2RuntimeTestHooks.beforeCaptureDecode = nil
    NG2RuntimeCycleTestHooks.afterIrregularAnalysis = nil
    NG2RuntimeCycleTestHooks.beforeIrregularWrite = nil
    NG2RuntimeCycleTestHooks.beforeIrregularPersistenceCommit = nil
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    let full = cyclePixels()
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
        return paused ? original : full
    }
    return clock
}
func publishFixtureClaim(_ id: String, diagnostic: Bool = false, requiredCaptureIDs: Set<Int> = [],
                         checkBounds: Bool = false, expectedInputState: Int? = nil) {
    var payload: [String: JSONValue]?
    pump("cycle094_manifest_ready", timeout: 30) {
        let reply = irregular(id, "manifest")
        if let error = reply.1 { require(error.code == -32094, "cycle094_only_pending_is_retried") }
        payload = reply.0?["payload"]?.objectValue
        return payload != nil
    }
    guard let value = payload, let text = value["manifest_json"]?.stringValue,
          let bytes = text.data(using: .utf8), let exportID = value["export_id"]?.stringValue,
          let manifestSHA = value["manifest_sha256"]?.stringValue,
          let manifest = try? JSONDecoder().decode([String: JSONValue].self, from: bytes) else {
        require(false, "cycle094_exact_manifest_parse"); return
    }
    require(NG2CycleWire.hash(bytes) == manifestSHA && manifest["terminal"]?.boolValue == true &&
        manifest["workers_drained"]?.boolValue == true, "cycle094_frozen_manifest_identity")
    if diagnostic { require(manifest["complete"]?.boolValue == false, "cycle094_storage_fault_never_normal_certificate") }
    if let expectedInputState {
        require(manifest["input_state"]?.intValue == expectedInputState && manifest["ui_frozen"]?.boolValue == true,
            "cycle094_unknown_manifest_preserves_input_state_and_freeze")
    }
    let imageIDs = Set((manifest["images"]?.arrayValue ?? []).compactMap { $0.objectValue?["capture_id"]?.intValue })
    require(requiredCaptureIDs.isSubset(of: imageIDs), "cycle094_first_last_skip_sources_survive_recent_eviction_and_shop")
    if checkBounds, let capture = imageIDs.first {
        let overflow = irregular(id, "batch", ["export_id": .string(exportID), "capture_id": .int(capture),
            "offset": .int(Int.max), "count": .int(4)])
        let wrongType = irregular(id, "batch", ["export_id": .string(exportID), "capture_id": .int(capture),
            "offset": .int(0), "count": .bool(true)])
        let wrongExport = irregular(id, "batch", ["export_id": .string(String(repeating: "f", count: 32)),
            "capture_id": .int(capture), "offset": .int(0), "count": .int(1)])
        require(overflow.0 == nil && overflow.1?.code == -32602 && wrongType.0 == nil && wrongType.1?.code == -32602,
            "cycle094_batch_intmax_and_boolean_count_rejected_before_arithmetic")
        require(wrongExport.0 == nil && wrongExport.1?.code == -32602,
            "cycle094_wrong_export_identity_rejected_before_read_without_poisoning")
    }
    // This is an explicit simulated client receipt. The separate Python
    // publisher tests verify real ZIP bytes; the native server cannot do so.
    let claim = String(repeating: "a", count: 64)
    // pump evaluates its condition once more after it first holds. Keep the
    // first acceptance, and ask for the same receipt again explicitly below.
    var accepted = false
    func send() -> Bool {
        let reply = irregular(id, "published", ["export_id": .string(exportID),
            "manifest_sha256": .string(manifestSHA), "archive_sha256": .string(claim)])
        if let error = reply.1 { require(error.code == -32094, "cycle094_receipt_only_pending_is_retried") }
        return reply.0?["payload"]?.objectValue?["accepted"]?.boolValue == true
    }
    pump("cycle094_publication_ack", timeout: 30) { accepted = accepted || send(); return accepted }
    // The same request again returns the same receipt, for every run: also
    // for a recovered run whose original never got its store, where the
    // acceptance removes the recovered entry while the original is still
    // current (FR-170-RECEIPT-ASKED-AGAIN: that request answered "recovery
    // pending" and read the store again).
    let second = irregular(id, "published", ["export_id": .string(exportID),
        "manifest_sha256": .string(manifestSHA), "archive_sha256": .string(claim)])
    require(second.1 == nil && second.0?["payload"]?.objectValue?["accepted"]?.boolValue == true,
        "cycle094_same_receipt_again")
}
func testCycle094WorkerCancelAndDrain(_ root: URL) {
    _ = resetCycleFixture(root); cycleProof(1)
    let id = identity(), signal = DispatchSemaphore(value: 0), gate = NSLock()
    var entered = false, terminalPassObserved = false, leaseAfterTerminalPass = false
    NG2RuntimeCycleTestHooks.beforeClassification = { _ in gate.lock(); entered = true; gate.unlock(); signal.wait() }
    NG2RuntimeTestHooks.scheduleTicket = { command, callback in NG2Fake.holdTicket(command, callback); return true }
    NG2RuntimeCycleTestHooks.afterTerminalDrainPass = { observedID, captureDone, captureOutstanding, mainOutstanding in
        guard observedID == id, captureDone, !captureOutstanding, !mainOutstanding,
              NG2CaptureBridge.pendingRequests == 0 else { return }
        let held = runtime.hasLease
        gate.lock(); terminalPassObserved = true; leaseAfterTerminalPass = held; gate.unlock()
    }
    cycleStart(id)
    pump("cycle094_worker_entered") { gate.lock(); defer { gate.unlock() }; return entered }
    cancel(id)
    pump("cycle094_cancel_terminal") { cyclePayload(id)["terminal"]?.boolValue == true }
    NG2Fake.lock.lock(); let held = Array(NG2Fake.heldTickets.keys); NG2Fake.lock.unlock()
    for command in held { NG2Fake.releaseTicket(command) }
    pump("cycle094_cancel_main_and_capture_drained") {
        let value = report(id)
        return value["main_ticket_outstanding"]?.boolValue == false && value["capture_outstanding"]?.boolValue == false
    }
    // Main/capture reporting can precede the terminal lease-release decision.
    // Observe the completed real pass while the classification worker remains
    // parked; the lease mutation must be visible before that worker is freed.
    pump("cycle094_cancel_terminal_drain_pass_observed") {
        gate.lock(); defer { gate.unlock() }; return terminalPassObserved
    }
    gate.lock(); let heldAfterPass = leaseAfterTerminalPass; gate.unlock()
    NG2RuntimeCycleTestHooks.afterTerminalDrainPass = nil
    require(heldAfterPass && !cycleDrained(id) && runtime.hasLease && NG2Fake.countTouches() == 0,
        "cycle094_cancel_holds_lease_until_worker_and_main_return")
    signal.signal()
    pump("cycle094_cancel_actual_drain", timeout: 20) { cycleDrained(id) }
    require(cycleCompanion(id)["outcome"]?.stringValue == "unknown" && NG2Fake.countTouches() == 0,
        "cycle094_late_candidate_after_cancel_inert")
    publishFixtureClaim(id)
}
func testCycle094CandidateOneShot(_ root: URL) {
    _ = resetCycleFixture(root); cycleProof(1)
    let id = identity(), gate = NSLock(); var notices = 0
    NG2RuntimeCycleTestHooks.afterNotification = { _ in gate.lock(); notices += 1; gate.unlock() }
    cycleStart(id)
    pump("cycle094_candidate_drained", timeout: 20) { cycleDrained(id) }
    for _ in 0..<8 { _ = campaignStatus(id) }
    gate.lock(); let count = notices; gate.unlock()
    require(cycleCompanion(id)["outcome"]?.stringValue == "candidate" && count == 1 &&
        NG2Fake.countTouches() == 1 && NG2Fake.paths().isEmpty,
        "cycle094_candidate_real_pause_one_notice_no_purchase_or_restart")
    let blocked = call("necro_native_start", identity())
    require(blocked.1?.code == -32095, "cycle094_unpublished_next_session_definitively_not_started")
    publishFixtureClaim(id, checkBounds: true)
}
func testCycle094LateAndStorageHold(_ root: URL, storage: Bool) {
    let clock = resetCycleFixture(root); cycleProof(storage ? 1 : 3)
    let id = identity()
    if storage {
        NG2RuntimeCycleTestHooks.beforeCheckpointWrite = { _ in
            var failed = false
            NG2CycleSpoolTestHooks.beforeBoundary = { boundary in
                if boundary == "file_sync" && !failed { failed = true; return false }; return true
            }
        }
    } else {
        // Past every worker's 100 ms bound.  TEST111 retries a late judgement
        // twice; a picture taken while a retry's worker ran must still be
        // inside the 150 ms picture budget when it is read, or the run ends
        // on the stale picture instead of on the third late judgement.
        NG2RuntimeCycleTestHooks.beforeClassificationCommit = { _ in clock.advance(101_000_000) }
    }
    cycleStart(id)
    pump("cycle094_fault_drained", timeout: 20) { cycleDrained(id) }
    let state = cycleCompanion(id)
    require(NG2Fake.taps().allSatisfy { $0.x == 390 && $0.y == 448 } && NG2Fake.paths().isEmpty,
        "cycle094_failure_never_restart_or_move")
    if storage { require(state["durable_ns"]?.intValue == 0, "cycle094_storage_failure_never_fabricates_durable") }
    else { require(state["assessment_status"]?.stringValue == "deadline", "cycle094_late_negative_never_revives_fast_authority") }
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    publishFixtureClaim(id, diagnostic: storage)
}
/// The restart of a judged shop is asked for in the storage first. A run ended
/// before its writer begins writes no request, so its input is known; ended
/// while the request is written it sends nothing, and read back nobody knows.
func testCycle094IntentCancel(_ root: URL, whileWriting: Bool) {
    let clock = resetCycleFixture(root), id = identity(), gate = NSLock(), release = DispatchSemaphore(value: 0)
    var settled = false, writerEntered = false
    cycleProof(3)
    NG2RuntimeTestHooks.beforeControlTick = {
        let state = cycleCompanion(id)
        gate.lock()
        let advance = !settled && (state["pause_capture_id"]?.intValue ?? 0) > 0 && state["pending"]?.boolValue == false
            && state["assessment_status"]?.stringValue == "ok" && state["outcome"]?.stringValue == "negative"
            && (state["durable_ns"]?.intValue ?? 0) > 0
        if advance { settled = true }
        gate.unlock()
        if advance { clock.advance(220_000_000) }
    }
    let park = { gate.lock(); writerEntered = true; gate.unlock(); release.wait() }
    if whileWriting {
        NG2CycleSpoolTestHooks.beforeBoundary = { _ in
            if ir110Record(root, id, "continuation_reservation") != nil {
                NG2CycleSpoolTestHooks.beforeBoundary = nil; park()
            }
            return true
        }
    } else { NG2RuntimeCycleTestHooks.beforeIntentWrite = { _ in park() } }
    cycleStart(id)
    pump("cycle094_exact_intent_writer_entered", timeout: 20) { gate.lock(); defer { gate.unlock() }; return writerEntered }
    require(NG2Fake.taps().count == 1, "cycle094_uncommitted_intent_restart_zero")
    cancel(id)
    require(!cycleDrained(id), "cycle094_cancel_does_not_fake_writer_drain")
    release.signal()
    pump("cycle094_session_drained", timeout: 30) { cycleDrained(id) }
    require(NG2Fake.taps().allSatisfy { $0.x == 390 && $0.y == 448 } && NG2Fake.paths().isEmpty,
        "cycle094_late_durable_intent_cannot_dispatch_after_cancel")
    let touches = NG2Fake.countTouches()
    let recovered = cycleReadBack(id)
    require((ir110Record(root, id, "restart_intent") != nil) == whileWriting &&
        recovered["state"]?.stringValue == "stopped" && recovered["input_state"]?.intValue == (whileWriting ? 4 : 0) &&
        recovered["ui_frozen"]?.boolValue == whileWriting && NG2Fake.countTouches() == touches,
        "cycle094_only_a_written_request_recovers_unknown_frozen_without_resend")
    publishFixtureClaim(id)
}
/// The app was opened anew: what it reads of an earlier run in its storage.
func cycleReadBack(_ id: String) -> [String: JSONValue] {
    runtime.testRestartApp()
    pump("cycle_the_run_is_read_back", timeout: 30) { _ = irregular(id, "manifest"); return cycleDrained(id) }
    return cyclePayload(id)
}
/// Three levels without a way to a shop, then one with goods in view, all in one run.
func testCycle094SearchRestart(_ root: URL) {
    let clock = resetCycleFixture(root), id = identity(), gate = NSLock()
    // Distinct observed terrain must satisfy the real restart fingerprint;
    // translating nearly uniform floor noise does not prove a new floor.
    let clear: [Data] = [Int32(0), 36, 72].enumerated().map { entry in
        cycleSearchPixels(worldX: entry.element, variant: Int32(entry.offset % 2))
    }
    let empty = cycleSearchPixels(worldX: 108, variant: 1), goods = cycleSearchPixels(worldX: 108, variant: 1, goods: 1)
    var restarts = 0, exposed = false, settled = false
    NG2Fake.cycleTap = { x, y in
        if x == 144 && y == 448 {
            gate.lock(); restarts += 1; gate.unlock()
            NG2Fake.lock.lock(); NG2Fake.walkPaused = false; NG2Fake.lock.unlock()
        }
    }
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
        if paused { return original }
        gate.lock(); let count = restarts, show = exposed; gate.unlock()
        return count < 3 ? clear[count] : show ? goods : empty
    }
    NG2RuntimeTestHooks.beforeControlTick = {
        _ = campaignStatus(id)
        let state = cycleCompanion(id)
        if (state["level_id"]?.intValue ?? 0) >= 4 { gate.lock(); exposed = true; gate.unlock() }
        else { clock.advance(20_000_000) }
        gate.lock()
        let advance = !settled && (state["job_id"]?.intValue ?? 0) > 0
            && state["pending"]?.boolValue == false && state["outcome"]?.stringValue == "candidate"
        if advance { settled = true }
        gate.unlock()
        if advance { clock.advance(220_000_000) }
    }
    cycleProof(1); cycleStart(id)
    pump("cycle094_search_skip_restart_drained", timeout: 40) { cycleDrained(id) }
    let taps = NG2Fake.taps()
    require(taps.filter { $0.x == 144 && $0.y == 448 }.count == 3 && taps.count == 7 && runtime116Children(id).count == 1 &&
        cycleCompanion(id)["level_id"]?.intValue == 4 && cycleCompanion(id)["outcome"]?.stringValue == "candidate",
        "cycle094_search_restart_does_not_require_negative_shop_certificate")
    let pauseSources = (storedController(id)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        .filter { $0["kind"]?.intValue == 2 }.prefix(3).compactMap { $0["source_capture_id"]?.intValue }
    require(pauseSources.count == 3 && pauseSources.first != pauseSources.last,
        "cycle094_distinct_first_last_skip_source_ids")
    publishFixtureClaim(id, requiredCaptureIDs: Set(pauseSources))
}
/// A level with gold walls and a cracked dirt wall is restarted at once; the
/// record names the wall and the picture it was read on, which is kept.
func testCrackRestart(_ root: URL) {
    let clock = resetCycleFixture(root), id = identity(), gate = NSLock(), levels = 11
    let start = cycleSearchPixels(worldX: 0, variant: 1), next = cycleSearchPixels(worldX: 108, variant: 1)
    let cracked = [cyclePixels(worldX: 36, goods: false), cycleSearchPixels(worldX: 108, variant: 1)].map { level -> Data in
        var pixels = level
        let count = pixels.count
        pixels.withUnsafeMutableBytes { raw in
            require(ng2_fixture_cracked_wall(raw.bindMemory(to: UInt8.self).baseAddress, count, 4, -1) == 1, "crack_is_painted")
        }
        return pixels
    }
    var restarts = 0
    NG2Fake.cycleTap = { x, y in
        if x == 144 && y == 448 {
            gate.lock(); restarts += 1; gate.unlock()
            NG2Fake.lock.lock(); NG2Fake.walkPaused = false; NG2Fake.lock.unlock()
        }
    }
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
        if paused { return original }
        gate.lock(); defer { gate.unlock() }
        return restarts == 0 ? start : (restarts <= levels ? cracked[(restarts - 1) % 2] : next)
    }
    NG2RuntimeTestHooks.beforeControlTick = { _ = campaignStatus(id); clock.advance(20_000_000) }
    cycleStart(id)
    pump("crack_run_plays_every_level", timeout: 60) { report(id)["restarts"]?.intValue == levels + 1 || drained(id) }
    require(report(id)["restarts"]?.intValue == levels + 1, "crack_restarts_the_level")
    cancel(id)
    pump("crack_run_drains", timeout: 40) { cycleDrained(id) }
    let terminal = ir110Record(root, id, "terminal")?["controller"]?.objectValue ?? [:]
    let crack = terminal["crack"]?.objectValue ?? [:], records = (crack["records"]?.arrayValue ?? []).compactMap { $0.objectValue }
    require(crack["schema"]?.stringValue == "ngg2-crack-v2" && records.count == levels && records.allSatisfy {
        Set($0.keys) == ["kind", "x", "y", "score", "phase", "capture_id", "prefix", "at_ns"] && $0["kind"]?.stringValue == "dirt" &&
        $0["x"]?.intValue == 4 && $0["y"]?.intValue == -1 }, "crack_record_names_the_wall")
    // Also the last ones, when the pictures of the earlier inputs fill the room.
    let judged = Set(records.compactMap { $0["capture_id"]?.intValue })
    let pauses = (terminal["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.filter { $0["kind"]?.intValue == 2 }
    require(judged.count == levels && pauses.count == levels + 1 && ids(report(id)["pinned_capture_ids"]).isSuperset(of: judged) &&
        ids(report(id)["recorded_capture_ids"]).isSuperset(of: judged), "crack_picture_is_kept")
    publishFixtureClaim(id, requiredCaptureIDs: judged)
}
func testCycle094InitialStorageRecovery(_ root: URL) {
    _ = resetCycleFixture(root)
    let id = identity(), gate = NSLock()
    var failed = false
    NG2CycleSpoolTestHooks.beforeBoundary = { boundary in
        gate.lock(); defer { gate.unlock() }
        if boundary == "file_sync" && !failed { failed = true; return false }; return true
    }
    cycleStart(id)
    pump("cycle094_initial_header_fault_readonly_recovery", timeout: 20) { cycleDrained(id) }
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    require(cyclePayload(id)["terminal"]?.boolValue == true && NG2Fake.countTouches() == 0 &&
        NG2Fake.countActivations() == 0 && cycleCompanion(id)["completed_shops"]?.intValue == 0,
        "cycle094_initial_storage_failure_never_launches_or_invents_assessment")
    require(cyclePayload(id)["input_state"]?.intValue == 4 && cyclePayload(id)["ui_frozen"]?.boolValue == true,
        "cycle094_missing_terminal_recovers_unknown_without_inventing_input_zero")
    publishFixtureClaim(id, diagnostic: true)
}
func testCycle094StartedUnknownCompletion(_ root: URL) {
    _ = resetCycleFixture(root); cycleProof(0)
    let id = identity(), gate = NSLock()
    var notices = 0
    NG2RuntimeCycleTestHooks.afterNotification = { _ in gate.lock(); notices += 1; gate.unlock() }
    NG2Fake.lock.lock(); NG2Fake.failTouch = true; NG2Fake.lock.unlock()
    cycleStart(id)
    pump("cycle094_started_unknown_actual_drain", timeout: 30) { cycleDrained(id) }
    let value = cyclePayload(id)
    require(value["input_state"]?.intValue == 4 && value["ui_frozen"]?.boolValue == true &&
        value["native_inflight"]?.boolValue == false && report(id)["native_inflight"]?.boolValue == true,
        "cycle094_unknown_synth_actual_drain_projection")
    // Only a find is said by the run itself; the loop says why it stopped.
    gate.lock(); let count = notices; gate.unlock()
    require(count == 0 && cycleCompanion(id)["outcome"]?.stringValue == "unknown" &&
        NG2Fake.countTouches() == 1 && NG2Fake.paths().isEmpty,
        "cycle094_unknown_input_is_kept_and_not_sent_again")
    publishFixtureClaim(id, expectedInputState: 4)
    let blocked = call("necro_native_start", identity())
    require(blocked.1 != nil && runtime.hasLease && NG2Fake.countTouches() == 1,
        "cycle094_publication_does_not_clear_unknown_global_poison")
}
// TEST095 control integration uses procedural pixels and an explicit result
// override. The checker separately calls the actual Ring mode2 pixel producer;
// these callbacks prove lifecycle/wire binding, not image or phone accuracy.
// TEST096 exercises a real synchronous main/control queue handoff with a
// 275ms PAUSE call. Clock/pixels/results remain procedural, not game evidence.
func testCycle096SlowPause(_ root: URL, negative: Bool) {
    let clock = resetCycleFixture(root), id = identity(), gate = NSLock()
    let finished = DispatchSemaphore(value: 0)
    var resultReady = false, firstFinish: UInt64 = 0, firstDeadline: UInt64 = 0
    var pauseBegin: UInt64 = 0, pauseEnd: UInt64 = 0, pauseCount = 0
    var restarted = false, settle = false, settleNext = false
    let first = cycleSearchPixels(worldX: 0, variant: 0, goods: 1)
    let next = cycleSearchPixels(worldX: 36, variant: 1, goods: 1)
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
        if paused { return original }
        gate.lock(); let changed = restarted; gate.unlock()
        return changed ? next : first
    }
    NG2RuntimeCycleTestHooks.classificationResult = { _, scene, result in
        gate.lock(); let changed = restarted; gate.unlock()
        clock.advance(20_000_000)
        let end = NG2Runtime.now()
        ng2_fixture_cycle_result(scene, result.started_ns, end, negative && !changed ? 3 : 1, &result)
        let deadline = cycleCompanion(id)["deadline_ns"]?.intValue ?? 0
        gate.lock()
        if !resultReady { firstFinish = result.finished_ns; firstDeadline = UInt64(max(deadline, 0)) }
        resultReady = true
        gate.unlock()
        finished.signal()
    }
    NG2Fake.cycleTap = { x, y in
        if x == 144 && y == 448 {
            gate.lock(); restarted = true; gate.unlock()
            NG2Fake.lock.lock(); NG2Fake.walkPaused = false; NG2Fake.lock.unlock()
        }
        guard x == 390 && y == 448 else { return }
        gate.lock(); let firstPause = pauseCount == 0; pauseCount += 1
        let ready = resultReady; gate.unlock()
        guard firstPause else { return }
        // The worker never waits for PAUSE. The old queue ordering lets this
        // call start first; the fixed ordering adopts before entering it.
        if !ready { require(finished.wait(timeout: .now() + 5) == .success, "cycle096_worker_finished_inside_synchronous_pause") }
        let begin = NG2Runtime.now()
        Thread.sleep(forTimeInterval: 0.275)
        clock.advance(275_000_000)
        let end = NG2Runtime.now()
        gate.lock(); pauseBegin = begin; pauseEnd = end; gate.unlock()
    }
    NG2RuntimeTestHooks.beforeControlTick = {
        let state = cycleCompanion(id)
        gate.lock()
        let advance = negative && !settle && state["pending"]?.boolValue == false &&
            state["outcome"]?.stringValue == "negative" && (state["pause_capture_id"]?.intValue ?? 0) > 0 &&
            (state["durable_ns"]?.intValue ?? 0) > 0
        if advance { settle = true }
        // As in TEST095, time must also pass after RESTART before C may PAUSE
        // the next shop. Advance only after that candidate was adopted.
        let advanceNext = negative && !settleNext && (state["level_id"]?.intValue ?? 0) >= 2 &&
            state["pending"]?.boolValue == false && state["assessment_status"]?.stringValue == "ok" &&
            state["outcome"]?.stringValue == "candidate"
        if advanceNext { settleNext = true }
        gate.unlock()
        if advance || advanceNext { clock.advance(220_000_000) }
    }
    cycleStart(id)
    pump("cycle096_slow_pause_drained", timeout: 30) { cycleDrained(id) }
    let state = cycleCompanion(id), taps = NG2Fake.taps()
    gate.lock()
    let observedFinish = firstFinish, deadline = firstDeadline, begin = pauseBegin, end = pauseEnd
    gate.unlock()
    require(observedFinish > 0 && deadline >= observedFinish && begin >= observedFinish && end >= begin + 275_000_000,
        "cycle096_fixture_has_on_time_result_and_synchronous_275ms_pause")
    require(state["assessment_status"]?.stringValue == "ok" && state["outcome"]?.stringValue == "candidate",
        "cycle096_pause_does_not_expire_completed_worker")
    if negative {
        require(taps.count == 3 && taps.filter { $0.x == 144 && $0.y == 448 }.count == 1 &&
            state["level_id"]?.intValue == 2 && state["completed_shops"]?.intValue == 2,
            "cycle096_slow_pause_negative_keeps_one_durable_restart")
        let records = storedRecords(id)
        require(records.filter { $0.kind == "restart_intent" }.count == 1 &&
            records.filter { $0.kind == "restart_outcome" }.count == 1,
            "cycle096_slow_pause_exact_intent_and_outcome")
    } else {
        require(taps.count == 1 && taps[0].x == 390 && taps[0].y == 448 &&
            (state["assessment_ns"]?.intValue ?? Int.max) <= Int(begin) &&
            (state["assessment_ns"]?.intValue ?? Int.max) <= Int(deadline),
            "cycle096_candidate_adopted_before_pause_and_original_deadline")
    }
    require(NG2Fake.paths().isEmpty, "cycle096_slow_pause_no_purchase_or_movement")
    publishFixtureClaim(id)
}
func testCycle096HungWorkerDeadline(_ root: URL) {
    let clock = resetCycleFixture(root), id = identity(), gate = NSLock()
    let release = DispatchSemaphore(value: 0)
    var entered = false
    cycleProof(1)
    NG2RuntimeCycleTestHooks.beforeClassification = { _ in
        gate.lock(); entered = true; gate.unlock(); release.wait()
    }
    cycleStart(id)
    pump("cycle096_hung_worker_entered") { gate.lock(); defer { gate.unlock() }; return entered }
    let deadline = cycleCompanion(id)["deadline_ns"]?.intValue ?? 0
    let parent = cycleCompanion(id)["continuation_deadline_ns"]?.intValue ?? 0
    let before = NG2Runtime.now()
    require(deadline > 0 && parent > deadline, "cycle096_original_worker_deadline_available")
    clock.advance(UInt64(max(deadline - Int(before), 0)) + 1)
    // TEST111: a worker past its own deadline must still return before any UI
    // input or replacement job; the frozen parent deadline bounds that wait.
    pump("cycle096_hung_worker_frames_past_worker_deadline", timeout: 20) {
        (report(id)["last_capture_start_ns"]?.intValue ?? 0) > deadline
    }
    let waiting = cycleCompanion(id)
    require(waiting["pending"]?.boolValue == true && NG2Fake.taps().isEmpty && NG2Fake.paths().isEmpty &&
        waiting["continuation_deadline_ns"]?.intValue == parent,
        "cycle096_hung_worker_holds_input_until_original_parent_deadline")
    clock.advance(UInt64(max(parent - Int(NG2Runtime.now()), 0)) + 1)
    _ = campaignStatus(id)
    pump("cycle096_hung_worker_frames_past_parent_deadline", timeout: 20) {
        (report(id)["last_capture_start_ns"]?.intValue ?? 0) > parent
    }
    require(cycleCompanion(id)["pending"]?.boolValue == true && NG2Fake.taps().isEmpty && NG2Fake.paths().isEmpty,
        "cycle096_nothing_is_sent_while_a_worker_holds_its_picture")
    // The run's own time ends it; the worker is still waited for.
    clock.advance(180_000_000_000)
    pump("cycle096_hung_worker_run_stopped", timeout: 20) { cyclePayload(id)["terminal"]?.boolValue == true }
    require(!cycleDrained(id) && runtime.hasLease && NG2Fake.taps().isEmpty && NG2Fake.paths().isEmpty,
        "cycle096_hung_worker_does_not_fake_drain")
    // A positive hint that returns while the run is still open is retained as
    // a candidate (TEST111). This case returns it after the run has stopped.
    release.signal()
    pump("cycle096_hung_worker_late_result_drained", timeout: 20) { cycleDrained(id) }
    require(cycleCompanion(id)["outcome"]?.stringValue == "unknown" && NG2Fake.countTouches() == 0,
        "cycle096_late_candidate_cannot_restore_expired_authority")
    publishFixtureClaim(id)
}
// TEST099 source/record/retention callbacks. Clock/pixels/results are procedural.
// One explicit readonly POD override pressures snapshot/pin boundaries; every
// qualification/deadline case otherwise uses the actual current C getters.
let cycle099StopKeys: Set<String> = ["schema", "valid", "stage", "reason", "at_ns", "source_capture_id",
    "observed_capture_id", "anchor_capture_id", "prefix", "deadline_ns", "wait_kind", "passage_bit",
    "passage_pending", "passage_unresolved", "passage_unlocalized_gold", "x", "y", "validation",
    "motion_kind", "motion_dx", "motion_dy", "last_comparison_capture_id"]
/// Why a run ended, as its last record says it.
func cycle099Stop(_ controller: [String: JSONValue]) -> [String: JSONValue] {
    let stop = controller["stop_detail"]?.objectValue ?? [:]
    require(Set(stop.keys) == cycle099StopKeys && stop["schema"]?.stringValue == "ngg2-stop-detail-v1" &&
        controller["handoff"] == nil, "cycle099_terminal_has_frozen_stop")
    return stop
}
func testCycle099TerminalProjection(_ root: URL) {
    _ = resetCycleFixture(root); ng2_fixture_stop_detail(0, nil); cycleProof(1)
    let id = identity(); cycleStart(id)
    pump("cycle099_candidate_drained", timeout: 30) { cycleDrained(id) }
    let stop = cycle099Stop(storedController(id))
    require(stop["reason"]?.intValue == 1 && runtime116Children(id).count == 1,
        "cycle099_a_candidate_ends_for_its_goods_and_has_no_next_run")
    publishFixtureClaim(id)
}
func testCycle099FaultProjection(_ root: URL) {
    let clock = resetCycleFixture(root); ng2_fixture_stop_detail(0, nil); cycleProof(1)
    let id = identity()
    NG2RuntimeCycleTestHooks.beforeClassificationCommit = { _ in clock.advance(151_000_000) }
    cycleStart(id)
    pump("cycle099_deadline_fault_drained", timeout: 30) { cycleDrained(id) }
    let final = storedController(id), stop = cycle099Stop(final)
    let checkpoint = storedRecords(id).last(where: { $0.kind == "checkpoint" })?.payload["controller"]?.objectValue ?? [:]
    require(stop["valid"]?.boolValue == true && (stop["at_ns"]?.intValue ?? 0) > 0 &&
        stop["reason"]?.intValue == Int(NG2_REASON_LATE) && checkpoint["stop_detail"] == final["stop_detail"] &&
        runtime116Children(id).count == 1 && NG2Fake.paths().isEmpty &&
        NG2Fake.taps().allSatisfy { $0.x == 390 && $0.y == 448 },
        "cycle099_first_failure_survives_pause_and_has_no_next_run")
    let ids = Set(["source_capture_id", "observed_capture_id", "anchor_capture_id", "last_comparison_capture_id"]
        .compactMap { stop[$0]?.intValue }.filter { $0 > 0 })
    publishFixtureClaim(id, requiredCaptureIDs: ids)
}
func testCycle099PinAndSnapshot(_ root: URL) {
    _ = resetCycleFixture(root); ng2_fixture_stop_detail(0, nil); cycleProof(1)
    let id = identity(), gate = NSLock(), checkpoint = DispatchSemaphore(value: 0)
    var entered = false, released = false, anchor: UInt64 = 0, observed: UInt64 = 0
    NG2RuntimeCycleTestHooks.beforeCheckpointWrite = { _ in
        gate.lock(); entered = true; gate.unlock(); checkpoint.wait()
    }
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = { capture, _, _, prefix, _ in
        gate.lock()
        if anchor == 0 && entered { anchor = capture }
        if anchor != 0 && observed == 0 && capture >= anchor + 3 { observed = capture }
        let source = anchor, comparison = observed
        let release = entered && !released && comparison != 0 && capture >= comparison + 6
        if release { released = true }
        gate.unlock()
        if source != 0 {
            var value = NG2ControllerStopDetail()
            value.abi_version = 1; value.struct_size = UInt32(MemoryLayout<NG2ControllerStopDetail>.size)
            value.stage = 2; value.wait_kind = 4; value.passage_bit = 5
            value.source_capture_id = source; value.anchor_capture_id = source
            value.prefix = prefix; value.deadline_ns = NG2Runtime.now() + 1_000_000_000
            if comparison != 0 {
                value.valid = 1; value.reason = Int32(NG2_REASON_NO_PATH); value.at_ns = 1_234_567
                value.observed_capture_id = comparison; value.last_comparison_capture_id = comparison
            }
            ng2_fixture_stop_detail(1, &value)
        }
        if release { checkpoint.signal() }
    }
    cycleStart(id)
    pump("cycle099_pin_fixture_checkpoint_entered", timeout: 20) { gate.lock(); defer { gate.unlock() }; return entered }
    pump("cycle099_pin_fixture_retired_recent_frames", timeout: 30) { gate.lock(); defer { gate.unlock() }; return released }
    pump("cycle099_pin_fixture_actual_drain", timeout: 30) { cycleDrained(id) }
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = nil
    let rows = storedRecords(id), stop = cycle099Stop(storedController(id))
    let checkpointRecord = rows.last(where: { $0.kind == "checkpoint" })?.payload ?? [:]
    let before = checkpointRecord["controller"]?.objectValue?["stop_detail"]?.objectValue ?? [:]
    let checkpointCycle = checkpointRecord["cycle"]?.objectValue ?? [:]
    let pauseCapture = checkpointCycle["pause_capture_id"]?.intValue ?? 0
    let checkpointJob = checkpointCycle["job_id"]?.intValue ?? 0
    gate.lock(); let source = anchor, comparison = observed; gate.unlock()
    require(source > 0 && comparison > source && stop["anchor_capture_id"]?.intValue == Int(source) &&
        stop["observed_capture_id"]?.intValue == Int(comparison) && stop["at_ns"]?.intValue == 1_234_567,
        "cycle099_the_last_record_has_the_later_stop")
    require(before["valid"]?.boolValue == false && pauseCapture > 0 && checkpointJob > 0 &&
        checkpointJob == cycleCompanion(id)["job_id"]?.intValue &&
        before["observed_capture_id"]?.intValue == pauseCapture && pauseCapture != Int(comparison),
        "cycle099_writer_owns_old_immutable_snapshot_not_later_getter")
    publishFixtureClaim(id, requiredCaptureIDs: [Int(source), Int(comparison)])
    ng2_fixture_stop_detail(0, nil)
}
// TEST110 production Runtime callbacks with procedural pixels, clocks, game
// reactions and classifier results. No phone accuracy/speed acceptance.
func ir110Locked<T>(_ gate: NSLock, _ body: () -> T) -> T {
    gate.lock(); defer { gate.unlock() }; return body()
}
func ir110State(_ id: String) -> [String: JSONValue] { cyclePayload(id)["irregular"]?.objectValue ?? [:] }
/// `restart`: the screen before the run is a pause, so the run restarts first,
/// and its floor has a command behind it.
func ir110Start(_ id: String, restart: Bool = false) {
    if restart {
        NG2RuntimeContinuousTestHooks.rootPlaysAtOnce = false
        NG2Fake.lock.lock(); NG2Fake.walkPaused = true; NG2Fake.lock.unlock()
    }
    cycleStart(id)
    pump("irregular110_actual_production_core_enabled", timeout: 20) {
        ir110State(id)["enabled"]?.boolValue == true
    }
}
func ir110Reset(_ root: URL) -> CycleFixtureClock {
    let clock = resetCycleFixture(root)
    NG2RuntimeCycleTestHooks.irregularRGBA = nil
    NG2RuntimeCycleTestHooks.afterIrregularAnalysis = nil
    NG2RuntimeCycleTestHooks.beforeIrregularWrite = nil
    NG2RuntimeCycleTestHooks.beforeIrregularPersistenceCommit = nil
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = nil
    NG2RuntimeTestHooks.beforeCaptureDecode = nil
    NG2CycleSpoolTestHooks.writeLimit = nil
    NG2RuntimeTestHooks.beforeCaptureAdmission = { NG2Fake.waitForCapturePermit() }
    return clock
}
func ir110Overlay(_ original: Data, _ mode: Int32, direction: Int32 = 0, hearts: Int32 = 0) -> Data {
    var bytes = original
    let count = bytes.count
    bytes.withUnsafeMutableBytes {
        require(ng2_fixture_irregular110($0.bindMemory(to: UInt8.self).baseAddress, count,
            mode, direction, hearts) == 1, "irregular110_procedural_overlay")
    }
    return bytes
}
func ir110Blank() -> Data {
    var bytes = Data(count: 896 * 414 * 4)
    bytes.withUnsafeMutableBytes { raw in
        let p = raw.bindMemory(to: UInt8.self)
        for i in stride(from: 3, to: p.count, by: 4) { p[i] = 255 }
    }
    return bytes
}
func ir110Records(_ root: URL, _ id: String) -> [[String: JSONValue]] {
    let directory = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
    let urls = (try? FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)) ?? []
    return urls.filter { $0.lastPathComponent.hasPrefix("record-") && $0.pathExtension == "json" }
        .sorted { $0.lastPathComponent < $1.lastPathComponent }.compactMap { url in
            guard let data = try? Data(contentsOf: url) else { return nil }
            return try? JSONDecoder().decode([String: JSONValue].self, from: data)
        }
}
func ir110Record(_ root: URL, _ id: String, _ kind: String) -> [String: JSONValue]? {
    ir110Records(root, id).last { $0["kind"]?.stringValue == kind }?["payload"]?.objectValue
}
func ir110FrameRows(_ payload: [String: JSONValue]) -> [[String: JSONValue]] {
    (payload["frames"]?.arrayValue ?? []).compactMap { $0.objectValue }
}
func ir110CheckFootprint(_ id: String) {
    guard let ids = runtime.testRetainedIDs(id) else {
        require(false, "irregular110_retention_snapshot_available"); return
    }
    let pinned = Set(ids["pinned"] ?? []), recent = Set(ids["recent"] ?? [])
    let all = pinned.union(ids["irregular"] ?? []).union(ids["cycle"] ?? []).union(ids["initial_found"] ?? [])
    require(pinned.count <= 24 && recent.count <= 4 && all.subtracting(recent).count <= 25,
        "irregular110_immutable_pin_union_stays_within_24_plus_one_handoff")
}
@discardableResult
func ir110Publish(_ id: String, required: Set<Int> = [], diagnostic: Bool = false, frozen: Bool = false,
                  originalImageHashes: [Int: String] = [:], verifyImageBytes: Bool = false) -> [String: JSONValue]? {
    var value: [String: JSONValue]?
    pump("irregular110_manifest_ready", timeout: 40) {
        let answer = irregular(id, "manifest")
        if let error = answer.1 { require(error.code == -32094, "irregular110_only_pending_is_polled") }
        value = answer.0?["payload"]?.objectValue
        return value != nil
    }
    guard let value, let text = value["manifest_json"]?.stringValue,
          let bytes = text.data(using: .utf8), let manifestSHA = value["manifest_sha256"]?.stringValue,
          let exportID = value["export_id"]?.stringValue,
          let manifest = try? JSONDecoder().decode([String: JSONValue].self, from: bytes) else {
        require(false, "irregular110_manifest_exact_bytes"); return nil
    }
    let imageRows = (manifest["images"]?.arrayValue ?? []).compactMap { $0.objectValue }
    let images = Set(imageRows.compactMap { $0["capture_id"]?.intValue })
    guard let evidenceRoot = NG2RuntimeCycleTestHooks.spoolRoot else {
        require(false, "irregular110_actual_evidence_root_available"); return nil
    }
    var requiredImages = required.union(originalImageHashes.keys), boundHashes = originalImageHashes
    for record in ir110Records(evidenceRoot, id) where record["kind"]?.stringValue?.hasPrefix("irregular_") == true {
        for frame in ir110FrameRows(record["payload"]?.objectValue ?? [:]) {
            guard let capture = frame["capture_id"]?.intValue, capture > 0,
                  let hash = frame["rgba_sha256"]?.stringValue, hash.count == 64 else {
                require(false, "irregular110_record_frame_has_closed_capture_and_original_hash"); return nil
            }
            require(boundHashes[capture] == nil || boundHashes[capture] == hash,
                "irregular110_repeated_record_role_keeps_original_rgba_binding")
            requiredImages.insert(capture); boundHashes[capture] = hash
        }
    }
    require(NG2CycleWire.hash(bytes) == manifestSHA && manifest["profile"]?.stringValue == NG2CycleWire.profile &&
        manifest["terminal"]?.boolValue == true && manifest["workers_drained"]?.boolValue == true && requiredImages.isSubset(of: images),
        "irregular110_true_profile_hash_and_all_record_referenced_original_images")
    for (capture, hash) in boundHashes {
        let image = imageRows.first { $0["capture_id"]?.intValue == capture }
        require(image?["raw_sha256"]?.stringValue == hash,
            "irregular110_every_record_original_rgba_hash_bound_to_manifest_png_before_publication")
    }
    if diagnostic { require(manifest["complete"]?.boolValue == false, "irregular110_fault_is_diagnostic_export") }
    if frozen { require(manifest["input_state"]?.intValue == 4 && manifest["ui_frozen"]?.boolValue == true,
        "irregular110_unknown_input_remains_frozen_in_export") }
    if verifyImageBytes {
        for image in imageRows {
            guard let capture = image["capture_id"]?.intValue,
                  let count = image["bytes"]?.intValue, count > 0,
                  let hash = image["sha256"]?.stringValue else {
                require(false, "irregular110_diagnostic_png_manifest_identity_available"); return nil
            }
            var png = Data(), offset = 0
            while offset < count {
                var answer: [String: JSONValue]?
                pump("irregular110_diagnostic_original_png_chunk_available", timeout: 30) {
                    let response = irregular(id, "batch", ["export_id": .string(exportID),
                        "capture_id": .int(capture), "offset": .int(offset), "count": .int(1)])
                    if let error = response.1 { require(error.code == -32094, "irregular110_diagnostic_png_only_pending_is_polled") }
                    let page = response.0?["payload"]?.objectValue
                    require(page == nil || page?["export_id"]?.stringValue == exportID && page?["chunks"]?.arrayValue?.count == 1,
                        "irregular110_diagnostic_png_page_has_the_asked_part")
                    answer = page?["chunks"]?.arrayValue?.first?.objectValue
                    return answer != nil
                }
                guard let answer, let text = answer["data_base64"]?.stringValue,
                      let bytes = Data(base64Encoded: text), !bytes.isEmpty,
                      let next = answer["next_offset"]?.intValue else {
                    require(false, "irregular110_diagnostic_png_chunk_has_exact_bytes"); return nil
                }
                require(answer["capture_id"]?.intValue == capture &&
                    answer["offset"]?.intValue == offset && answer["total_bytes"]?.intValue == count &&
                    answer["sha256"]?.stringValue == hash && bytes.count <= NG2CycleWire.chunkBytes &&
                    next == offset + bytes.count && next <= count && answer["eof"]?.boolValue == (next == count),
                    "irregular110_diagnostic_png_chunk_keeps_manifest_identity_length_and_eof")
                png.append(bytes); offset = next
            }
            require(png.count == count && NG2CycleWire.hash(png) == hash &&
                Array(png.prefix(8)) == [137, 80, 78, 71, 13, 10, 26, 10],
                "irregular110_all_diagnostic_original_png_bytes_and_sha_verified_before_publication")
        }
    }
    pump("irregular110_publication_ack", timeout: 30) {
        irregular(id, "published", ["export_id": .string(exportID), "manifest_sha256": .string(manifestSHA),
            "archive_sha256": .string(String(repeating: "b", count: 64))])
            .0?["payload"]?.objectValue?["accepted"]?.boolValue == true
    }
    return value
}
func ir110ReleaseCaptures() {
    NG2Fake.lock.lock(); NG2Fake.captureLimit = nil; NG2Fake.lock.unlock()
}
// A finite fake UI: live -> strong game over -> only Quick Restart -> a
// different first 1-1 floor. The production Runtime decides every action.
func testIrregular110DeathCallbacksPublic(_ root: URL, variant: String = "lifecycle") {
    let clock = ir110Reset(root), id = identity(), gate = NSLock()
    let live = cyclePixels(goods: false)
    let next = variant == "partial_floor" ? cycleSearchPixels(worldX: 36, variant: 0, goods: 2)
        : cyclePixels(worldX: 36, goods: true)
    let nextEmpty = cyclePixels(worldX: 36, goods: false)
    let laterGoods = variant == "later_goods"
    let dead = ir110Overlay(live, 1), menu = ir110Overlay(live, 3), unknown = ir110Blank()
    var phase = 0, baseline = false, newFloor: UInt64 = 0, classifierCalls = 0
    var postPhase = 0, goodsSource: UInt64 = 0, freezeTail = false, tailFrozen = false, lastTail: UInt64 = 0
    var history = [UInt64](), rawHashes = [UInt64: String](), parentDeadline = 0
    var parked = false, parkAccepted = 0, firstMenuAfterPark: UInt64 = 0
    let writerRelease = DispatchSemaphore(value: 0)
    let saturated = variant == "pin24" || variant == "cancel_pin24"
    let checkpointFault = variant == "storage_checkpoint", outcomeFault = variant == "outcome_storage"
    let heldCheckpoint = variant == "cancel_pin24" || variant == "owner_checkpoint" || variant == "late_checkpoint"
    var storageFaultObserved = false, checkpointWrites = 0
    let decodePark = variant == "decode_park"
    let triggerRelease = DispatchSemaphore(value: 0), decodeRelease = DispatchSemaphore(value: 0)
    var deathCaptureIDs = Set<UInt64>(), triggerParked = false, decodeParked = false
    var triggerCapture: UInt64 = 0
    let cancelKind = variant == "cancel_continue" ? "irregular_continue_intent" :
        (variant == "cancel_restart" ? "irregular_restart_intent" : "")
    let unknownMenu = variant == "unknown_menu", unknownSynth = variant == "unknown_continue"
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
        if paused { return original }
        return ir110Locked(gate) {
            switch phase {
            case 0: return live
            case 1: return dead
            case 2:
                // Every restart waits UI_SETTLE_NS after the press before it.
                if !unknownMenu { clock.advance(20_000_000) }
                return unknownMenu ? unknown : menu
            default:
                if laterGoods {
                    if postPhase == 0 { return nextEmpty }
                    if postPhase == 2 { return unknown }
                }
                return next
            }
        }
    }
    NG2RuntimeCycleTestHooks.afterIrregularAnalysis = { capture, bytes, observation in
        ir110Locked(gate) {
            rawHashes[capture] = NG2CycleWire.hash(bytes)
            if observation.kind == 1 { deathCaptureIDs.insert(capture) }
        }
    }
    if decodePark {
        NG2RuntimeTestHooks.beforeCaptureDecode = { capture in
            let shouldPark = ir110Locked(gate) { () -> Bool in
                guard triggerParked && !decodeParked && capture != triggerCapture else { return false }
                decodeParked = true; return true
            }
            if shouldPark { decodeRelease.wait() }
        }
    }
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = { capture, start, _, prefix, stable in
        guard stable && prefix != 0 else { return }
        let shouldPark = ir110Locked(gate) { () -> Bool in
            guard decodePark && !triggerParked && deathCaptureIDs.contains(capture) else { return false }
            triggerParked = true; triggerCapture = capture; return true
        }
        if shouldPark { triggerRelease.wait() }
        let shown = report(id), levelBegun = shown["restarts"]?.intValue == 1
        let restartACK = (shown["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
            .last { $0["kind"]?.intValue == 3 && $0["outcome"]?.intValue == 2 }
        let afterRestartACK = restartACK?["id"]?.intValue == Int(prefix) &&
            (restartACK?["end_ns"]?.intValue ?? Int.max) <= Int(start)
        ir110Locked(gate) {
            // The player dies on a level the run has seen begin.
            if phase == 0 && !baseline && levelBegun { baseline = true; if !saturated { phase = 1 } }
            if phase == 3 && afterRestartACK {
                if newFloor == 0 {
                    newFloor = capture
                    if laterGoods { postPhase = 1 }
                    else {
                        goodsSource = capture
                        NG2Fake.lock.lock(); NG2Fake.captureLimit = NG2Fake.requests; NG2Fake.lock.unlock()
                    }
                } else if laterGoods && postPhase == 1 {
                    goodsSource = capture; postPhase = 2
                } else if laterGoods && postPhase == 2 && freezeTail {
                    lastTail = capture; tailFrozen = true
                    NG2Fake.lock.lock(); NG2Fake.captureLimit = NG2Fake.requests; NG2Fake.lock.unlock()
                }
            }
            if parked && phase == 2 { firstMenuAfterPark = capture }
        }
    }
    NG2RuntimeCycleTestHooks.classificationResult = { _, scene, result in
        ir110Locked(gate) { classifierCalls += 1 }
        ng2_fixture_cycle_result(scene, result.started_ns, NG2Runtime.now(), 1, &result)
    }
    NG2Fake.cycleTap = { x, y in
        if x == 90 && y == 447 {
            ir110Locked(gate) { phase = 2 }
            if unknownSynth { NG2Fake.lock.lock(); NG2Fake.failTouch = true; NG2Fake.lock.unlock() }
        } else if x == 144 && y == 448 {
            // The first restart is the run's own, of the paused level it found.
            ir110Locked(gate) { if phase != 0 { phase = 3 } }
            NG2Fake.lock.lock(); NG2Fake.walkPaused = false; NG2Fake.lock.unlock()
        }
    }
    NG2RuntimeCycleTestHooks.beforeIrregularWrite = { kind, _ in
        if kind == "irregular_checkpoint" { ir110Locked(gate) { checkpointWrites += 1 } }
        let shouldPark = (variant == "third_menu" && kind == "irregular_restart_intent") ||
            (heldCheckpoint && kind == "irregular_checkpoint") ||
            (laterGoods && kind == "irregular_restart_outcome") || kind == cancelKind
        if (checkpointFault && kind == "irregular_checkpoint") || (outcomeFault && kind == "irregular_restart_outcome") {
            NG2CycleSpoolTestHooks.beforeBoundary = { boundary in
                guard boundary == "file_sync" else { return true }
                if outcomeFault {
                    // Let the actual first-floor raw and metadata finish. The
                    // next file sync is the outcome record, not its image.
                    let capture = ir110Locked(gate) { newFloor }
                    let metadata = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
                        .appendingPathComponent(String(format: "frame-%016llx.json", capture))
                    guard capture != 0 && FileManager.default.fileExists(atPath: metadata.path) else { return true }
                }
                return ir110Locked(gate) {
                    if !storageFaultObserved { storageFaultObserved = true; return false }
                    return true
                }
            }
        }
        guard shouldPark else { return }
        ir110Locked(gate) { parked = true; parkAccepted = report(id)["accepted_frames"]?.intValue ?? 0 }
        writerRelease.wait()
    }
    ir110Start(id, restart: true)
    if decodePark {
        pump("irregular110_trigger_control_and_next_actual_decode_parked", timeout: 30) {
            ir110Locked(gate) { triggerParked && decodeParked }
        }
        triggerRelease.signal()
        pump("irregular110_checkpoint_waits_for_real_decode_pipeline_lease", timeout: 30) {
            ir110State(id)["stage"]?.stringValue == "checkpoint"
        }
        require(NG2CaptureBridge.pendingRequests == 0 &&
            !(runtime.testRetainedIDs(id)?["capture_pipeline"] ?? []).isEmpty &&
            ir110Locked(gate) { checkpointWrites } == 0 && NG2Fake.countTouches() == 1 && ir110State(id)["durable_ns"]?.intValue == 0,
            "irregular110_jpeg_reply_drain_does_not_finish_decode_or_allow_persistence_ui")
        decodeRelease.signal()
        pump("irregular110_checkpoint_writer_begins_only_after_actual_decode_analysis_handoff", timeout: 30) {
            ir110Locked(gate) { checkpointWrites } == 1
        }
    }
    if saturated {
        pump("irregular110_real_24_history_pins", timeout: 30) {
            ir110Locked(gate) { baseline } && pinnedCount(id) == 24 &&
                (report(id)["accepted_frames"]?.intValue ?? 0) >= 32
        }
        history = runtime.testRetainedIDs(id)?["pinned"] ?? []
        require(history.count == 24, "irregular110_history_pressure_is_actual_pin24")
        ir110Locked(gate) { phase = 1 }
    }
    if checkpointFault {
        pump("irregular110_storage_failure_before_first_continue", timeout: 40) {
            cyclePayload(id)["workers_drained"]?.boolValue == true
        }
        let observed = ir110Locked(gate) { storageFaultObserved }
        require(observed && ir110State(id)["held_reason"]?.stringValue == "storage" &&
            NG2Fake.countTouches() == 1 && NG2Fake.paths().isEmpty &&
            (ir110State(id)["durable_ns"]?.intValue ?? 0) == 0 &&
            ir110Record(root, id, "irregular_continue_intent") == nil,
            "irregular110_actual_fsync_failure_never_grants_continue_or_durability")
        NG2CycleSpoolTestHooks.beforeBoundary = nil
        ir110Publish(id, diagnostic: true)
        return
    }
    if laterGoods {
        pump("irregular110_outcome_writer_parked_before_normal_goods_admission", timeout: 30) { ir110Locked(gate) { parked } }
        pump("irregular110_later_full_is_data_only_queued_hint", timeout: 30) {
            let wanted = ir110Locked(gate) { goodsSource }
            return wanted != 0 && cycleCompanion(id)["queued_capture_id"]?.intValue == Int(wanted) &&
                cycleCompanion(id)["pending"]?.boolValue == false
        }
        let atGoods = report(id)["accepted_frames"]!.intValue!
        let capturedGoods = ir110Locked(gate) { goodsSource }
        let firstObserved = ir110Locked(gate) { newFloor }
        pump("irregular110_later_goods_survives_25_accepted_unknown_tail", timeout: 40) {
            (report(id)["accepted_frames"]?.intValue ?? 0) >= atGoods + 25
        }
        require(cycleCompanion(id)["queued_capture_id"]?.intValue == Int(capturedGoods) &&
            ir110State(id)["next_floor_capture_id"]?.intValue == Int(firstObserved) &&
            ir110State(id)["outcome_ns"]?.intValue == 0 && ir110Locked(gate) { classifierCalls } == 0,
            "irregular110_original_floor_and_later_goods_are_distinct_uncredited_sources")
        ir110Locked(gate) { freezeTail = true }
        pump("irregular110_unknown_tail_capture_stopped", timeout: 20) { ir110Locked(gate) { tailFrozen } }
        ir110CheckFootprint(id)
        writerRelease.signal()
    }
    if variant == "third_menu" || heldCheckpoint || !cancelKind.isEmpty {
        pump("irregular110_selected_writer_parked", timeout: 30) { ir110Locked(gate) { parked } }
        if variant == "third_menu" {
            let before = ir110Locked(gate) { parkAccepted }
            pump("irregular110_third_menu_committed_during_intent", timeout: 30) {
                (report(id)["accepted_frames"]?.intValue ?? 0) >= before + 3 &&
                    ir110Locked(gate) { firstMenuAfterPark != 0 }
            }
            require(NG2Fake.taps().count == 2 && ir110State(id)["stage"]?.stringValue == "restart_ready",
                "irregular110_intent_writer_has_not_started_restart")
            writerRelease.signal()
        } else {
            let touches = NG2Fake.countTouches()
            require(touches == (variant == "cancel_restart" ? 2 : 1), "irregular110_no_uncommitted_ui_before_cancel")
            if variant == "owner_checkpoint" {
                RemoteSession.shared.paused = true
            } else if variant == "late_checkpoint" {
                parentDeadline = ir110State(id)["parent_deadline_ns"]!.intValue!
                clock.advance(4_100_000_000)
            } else {
                cancel(id)
                require(cyclePayload(id)["workers_drained"]?.boolValue == false,
                    "irregular110_cancel_does_not_fake_writer_drain")
            }
            writerRelease.signal()
            ir110ReleaseCaptures()
            pump("irregular110_cancelled_writer_actual_drain", timeout: 40) { cycleDrained(id) }
            RemoteSession.shared.paused = false
            if variant == "late_checkpoint" {
                require(ir110State(id)["parent_deadline_ns"]?.intValue == parentDeadline &&
                    ir110State(id)["held_reason"]?.stringValue == "deadline",
                    "irregular110_late_archive_cannot_refresh_parent_or_authorize_ui")
            }
            require(NG2Fake.countTouches() == touches && NG2Fake.paths().isEmpty,
                "irregular110_cancelled_durable_callback_cannot_start_ui")
            if variant == "cancel_pin24" {
                ir110CheckFootprint(id)
                for capture in history {
                    let path = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
                        .appendingPathComponent(String(format: "frame-%016llx.rgba", capture))
                    let bytes = try? Data(contentsOf: path)
                    let expected = ir110Locked(gate) { rawHashes[capture] }
                    require(expected != nil && bytes != nil && bytes.map { NG2CycleWire.hash($0) } == expected,
                        "irregular110_cancelled_history_original_raw_hash_preserved")
                }
            }
            if !cancelKind.isEmpty {
                let value = cycleReadBack(id)
                require(value["input_state"]?.intValue == 4 && value["ui_frozen"]?.boolValue == true &&
                    NG2Fake.countTouches() == touches,
                    "irregular110_each_dangling_action_recovers_frozen_without_resend")
                ir110Publish(id, diagnostic: true, frozen: true)
            } else { ir110Publish(id, required: Set(history.map { Int($0) })) }
            return
        }
    }
    if outcomeFault {
        pump("irregular110_actual_restart_outcome_record_fsync_fault_reached", timeout: 40) {
            ir110Locked(gate) { storageFaultObserved }
        }
        ir110ReleaseCaptures()
        pump("irregular110_actual_restart_outcome_fsync_failure_drains", timeout: 40) {
            cyclePayload(id)["workers_drained"]?.boolValue == true
        }
        let first = ir110Locked(gate) { newFloor }, current = report(id), state = ir110State(id)
        let events = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        require(ir110Locked(gate) { storageFaultObserved } && first != 0 &&
            state["held_reason"]?.stringValue == "storage" && state["outcome_ns"]?.intValue == 0 &&
            current["restarts"]?.intValue == 1 && cycleCompanion(id)["level_id"]?.intValue == 1 &&
            cycleCompanion(id)["completed_shops"]?.intValue == 0 && ir110Locked(gate) { classifierCalls } == 0 &&
            events.filter { $0["kind"]?.intValue == 3 && $0["outcome"]?.intValue == 2 }.count == 2 &&
            NG2Fake.countTouches() == 3 && NG2Fake.paths().isEmpty &&
            ir110Record(root, id, "irregular_restart_outcome") == nil,
            "irregular110_real_restart_ack_without_outcome_fsync_grants_no_level_restart_shop_or_goods_worker")
        NG2CycleSpoolTestHooks.beforeBoundary = nil
        ir110ReleaseCaptures()
        let originalDirectory = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
        func originalFiles() -> [String: String] {
            guard let files = try? FileManager.default.contentsOfDirectory(at: originalDirectory,
                includingPropertiesForKeys: nil) else {
                require(false, "irregular110_failed_original_directory_readable"); return [:]
            }
            var hashes = [String: String]()
            for file in files {
                guard let bytes = try? Data(contentsOf: file) else {
                    require(false, "irregular110_failed_original_artifact_readable"); return [:]
                }
                hashes[file.lastPathComponent] = NG2CycleWire.hash(bytes)
            }
            return hashes
        }
        let originalHashes = originalFiles()
        require(!originalHashes.isEmpty && ir110Record(root, id, "terminal") == nil &&
            ir110Record(root, id, "irregular_restart_outcome") == nil,
            "irregular110_failed_writer_does_not_revive_to_append_terminal_or_outcome")
        guard let readOnlySource = try? NG2CycleSpool.testRecover(rootURL: root, runID: id,
            owner: "fixture-failed-source-reader") else {
            require(false, "irregular110_failed_original_readonly_recovery_available"); return
        }
        require(readOnlySource.readOnly && readOnlySource.diagnosticInterrupted,
            "irregular110_failed_original_recovers_readonly_with_interrupted_artifacts")
        var registeredFrames = [Int: String]()
        for name in originalHashes.keys where name.hasPrefix("frame-") && name.hasSuffix(".json") {
            let file = originalDirectory.appendingPathComponent(name)
            guard let bytes = try? Data(contentsOf: file),
                  let row = try? JSONDecoder().decode([String: JSONValue].self, from: bytes),
                  let capture = row["capture_id"]?.intValue,
                  let hash = row["raw_sha256"]?.stringValue,
                  let raw = try? Data(contentsOf: file.deletingPathExtension().appendingPathExtension("rgba")) else {
                require(false, "irregular110_failed_original_registered_frame_available"); return
            }
            require(NG2CycleWire.hash(raw) == hash, "irregular110_failed_original_registered_frame_hash_valid")
            registeredFrames[capture] = hash
        }
        let rawPath = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
            .appendingPathComponent(String(format: "frame-%016llx.rgba", first))
        let raw = try? Data(contentsOf: rawPath)
        require(raw != nil && raw.map { NG2CycleWire.hash($0) } == NG2CycleWire.hash(next),
            "irregular110_outcome_record_failure_preserves_actual_first_goods_original_raw")
        let touches = NG2Fake.countTouches(), recovered = cycleReadBack(id)
        require(recovered["input_state"]?.intValue == 4 && recovered["ui_frozen"]?.boolValue == true &&
            recovered["irregular"]?.objectValue?["outcome_ns"]?.intValue == 0 &&
            recovered["cycle"]?.objectValue?["completed_shops"]?.intValue == 0 && NG2Fake.countTouches() == touches,
            "irregular110_outcome_failure_recovers_same_uuid_frozen_without_retry_or_shop_credit")
        // A recovered run is released once its export is published (TEST116),
        // so check the sibling against the manifest that was published.
        let publication = ir110Publish(id, required: [Int(first)], diagnostic: true, frozen: true,
            originalImageHashes: registeredFrames, verifyImageBytes: true)
        guard let exportID = publication?["export_id"]?.stringValue,
              let text = publication?["manifest_json"]?.stringValue, let bytes = text.data(using: .utf8),
              let manifest = try? JSONDecoder().decode([String: JSONValue].self, from: bytes) else {
            require(false, "irregular110_failed_outcome_diagnostic_publication_manifest_available"); return
        }
        let imageRows = (manifest["images"]?.arrayValue ?? []).compactMap { $0.objectValue }
        require(!registeredFrames.isEmpty && registeredFrames[Int(first)] != nil &&
            manifest["run_id"]?.stringValue == id && manifest["interrupted"]?.boolValue == true &&
            manifest["complete"]?.boolValue == false && manifest["terminal"]?.boolValue == true &&
            manifest["workers_drained"]?.boolValue == true && manifest["input_state"]?.intValue == 4 &&
            manifest["ui_frozen"]?.boolValue == true &&
            registeredFrames.allSatisfy { capture, hash in
                imageRows.first { $0["capture_id"]?.intValue == capture }?["raw_sha256"]?.stringValue == hash
            }, "irregular110_diagnostic_sibling_preserves_all_registered_original_image_hashes")
        let sibling = root.appendingPathComponent("NGG2RecoveryExports").appendingPathComponent(id + "-" + exportID)
        let siblingFiles = (try? FileManager.default.contentsOfDirectory(at: sibling, includingPropertiesForKeys: nil)) ?? []
        let siblingRecords = siblingFiles.filter { $0.lastPathComponent.hasPrefix("record-") && $0.pathExtension == "json" }
            .compactMap { file -> [String: JSONValue]? in
                guard let bytes = try? Data(contentsOf: file) else { return nil }
                return try? JSONDecoder().decode([String: JSONValue].self, from: bytes)
            }
        require(siblingRecords.contains { $0["kind"]?.stringValue == "recovery_source" &&
                $0["payload"]?.objectValue?["input_authority"]?.boolValue == false } &&
            siblingRecords.contains { $0["kind"]?.stringValue == "published" &&
                $0["payload"]?.objectValue?["export_id"]?.stringValue == exportID &&
                $0["payload"]?.objectValue?["manifest_sha256"]?.stringValue == publication?["manifest_sha256"]?.stringValue } &&
            originalFiles() == originalHashes && ir110Record(root, id, "terminal") == nil &&
            ir110Record(root, id, "irregular_restart_outcome") == nil && NG2Fake.countTouches() == touches,
            "irregular110_diagnostic_sibling_receipt_never_mutates_or_revives_failed_original_ledger")
        return
    }
    if unknownSynth {
        pump("irregular110_started_unknown_continue_drains", timeout: 40) { cyclePayload(id)["workers_drained"]?.boolValue == true }
        let value = cyclePayload(id), events = (report(id)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        require(value["input_state"]?.intValue == 4 && value["ui_frozen"]?.boolValue == true &&
            events.filter { $0["kind"]?.intValue == 5 && $0["outcome"]?.intValue == 4 }.count == 1 &&
            events.filter { $0["kind"]?.intValue == 3 }.count == 1 && events.allSatisfy { $0["kind"]?.intValue != 4 } && NG2Fake.taps().count == 2,
            "irregular110_kind5_started_unknown_never_resends_or_restarts")
        ir110Publish(id, frozen: true)
        let nextStart = call("necro_native_start", identity())
        require(nextStart.1 != nil && NG2Fake.taps().count == 2, "irregular110_unknown_poison_blocks_other_uuid")
        return
    }
    if unknownMenu {
        pump("irregular110_unknown_menu_continue_outcome_durable", timeout: 30) {
            (ir110State(id)["continue_outcome_ns"]?.intValue ?? 0) > 0
        }
        parentDeadline = ir110State(id)["parent_deadline_ns"]!.intValue!
        clock.advance(4_100_000_000)
        pump("irregular110_unknown_menu_held_drained", timeout: 40) { cyclePayload(id)["workers_drained"]?.boolValue == true }
        require(ir110State(id)["held_reason"]?.stringValue == "menu_unrecognized" &&
            ir110State(id)["parent_deadline_ns"]?.intValue == parentDeadline && NG2Fake.taps().count == 2 &&
            (report(id)["events"]?.arrayValue ?? []).filter { $0.objectValue?["kind"]?.intValue == 3 }.count == 1,
            "irregular110_unknown_menu_has_no_blind_restart_or_deadline_refresh")
        ir110Publish(id)
        return
    }
    pump("irregular110_first_new_floor_normal_candidate_before_next_capture", timeout: 40) {
        cycleCompanion(id)["outcome"]?.stringValue == "candidate" &&
            (ir110State(id)["outcome_ns"]?.intValue ?? 0) > 0
    }
    let first = ir110Locked(gate) { newFloor }, expectedGoods = ir110Locked(gate) { goodsSource }
    let expectedLast = ir110Locked(gate) { laterGoods ? lastTail : newFloor }
    require(first != 0 && expectedGoods != 0 && report(id)["last_capture_id"]?.intValue == Int(expectedLast) &&
        cycleCompanion(id)["capture_id"]?.intValue == Int(expectedGoods) &&
        cycleCompanion(id)["completed_shops"]?.intValue == 1 && ir110Locked(gate) { classifierCalls } == 1,
        "irregular110_same_first_floor_worker_adopted_after_outcome_before_any_new_capture")
    let current = report(id), events = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    require(current["restarts"]?.intValue == 2 && current["inputs"]?.intValue == 0 && current["moves"]?.intValue == 0 &&
        (current["motion_references"]?.arrayValue ?? []).isEmpty &&
        events.filter { $0["kind"]?.intValue == 5 && $0["outcome"]?.intValue == 2 }.count == 1 &&
        events.filter { $0["kind"]?.intValue == 3 && $0["outcome"]?.intValue == 2 }.count == 2,
        "irregular110_continue_and_restart_ack_truthful_without_move_credit")
    let records = ir110Records(root, id), kinds = records.compactMap { $0["kind"]?.stringValue }
    let ordered = ["irregular_checkpoint", "irregular_continue_intent", "irregular_continue_outcome",
                   "irregular_restart_intent", "irregular_restart_outcome"]
    require(kinds.filter { $0.hasPrefix("irregular_") } == ordered,
        "irregular110_each_actual_fsync_record_has_its_own_kind_and_order")
    for kind in ordered {
        require(ir110Record(root, id, kind)?["irregular"]?.objectValue?["episode_id"]?.intValue == 1,
            "irregular110_records_bound_to_one_episode")
    }
    let continueIntent = ir110Record(root, id, "irregular_continue_intent")!
    require((continueIntent["command"]?.objectValue?["source_start_ns"]?.intValue ?? 0) >=
        (continueIntent["irregular"]?.objectValue?["durable_ns"]?.intValue ?? Int.max),
        "irregular110_first_continue_uses_capture_started_after_checkpoint_durable")
    let last = ir110Record(root, id, "irregular_restart_outcome")!
    let row = ir110FrameRows(last).first { $0["role"]?.stringValue == "new_floor" }
    require(row?["capture_id"]?.intValue == Int(first) && row?["rgba_sha256"]?.stringValue == NG2CycleWire.hash(laterGoods ? nextEmpty : next),
        "irregular110_immutable_first_floor_actual_rgba_hash_saved")
    ir110CheckFootprint(id)
    if laterGoods { ir110Locked(gate) { postPhase = 3 } }
    ir110ReleaseCaptures(); clock.advance(220_000_000)
    pump("irregular110_candidate_pause_terminal_actual_drain", timeout: 40) { cyclePayload(id)["workers_drained"]?.boolValue == true }
    if laterGoods {
        let final = report(id)
        let pauses = (final["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
            .filter { $0["kind"]?.intValue == 2 && $0["outcome"]?.intValue == 2 }
        let pause = pauses.last
        let observed = (final["captures"]?.arrayValue ?? []).compactMap { $0.objectValue }
            .first { $0["id"]?.intValue == pause?["observed_capture_id"]?.intValue }
        require(pauses.count == 1 && (pause?["observed_capture_id"]?.intValue ?? 0) > 0 &&
            (observed?["start_ns"]?.intValue ?? 0) >= (pause?["end_ns"]?.intValue ?? Int.max) &&
            observed?["completed_prefix_start"]?.intValue == pause?["id"]?.intValue &&
            observed?["completed_prefix_end"]?.intValue == pause?["id"]?.intValue &&
            observed?["inflight_start"]?.boolValue == false && observed?["inflight_end"]?.boolValue == false &&
            observed?["stable"]?.boolValue == true && final["paused"]?.intValue == 1,
            "irregular110_later_goods_normal_pause_requires_one_ack_and_fresh_same_prefix_observation")
        require(ir110Record(root, id, "checkpoint")?["raw_sha256"]?.stringValue == NG2CycleWire.hash(next),
            "irregular110_later_goods_actual_worker_rgba_digest_survives_unknown_tail")
    }
    if saturated {
        for capture in history {
            let path = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
                .appendingPathComponent(String(format: "frame-%016llx.rgba", capture))
            let bytes = try? Data(contentsOf: path)
            let expected = ir110Locked(gate) { rawHashes[capture] }
            require(expected != nil && bytes != nil && bytes.map { NG2CycleWire.hash($0) } == expected,
                "irregular110_trim_preserves_every_durable_history_raw_hash")
        }
    }
    if variant == "recovery_lifecycle" {
        let before = ir110State(id), touches = NG2Fake.countTouches(), recovered = cycleReadBack(id)
        let recoveredState = recovered["irregular"]?.objectValue ?? [:]
        require(recovered["input_state"]?.intValue == 0 && recovered["ui_frozen"]?.boolValue == false &&
            recovered["cycle"]?.objectValue?["completed_shops"]?.intValue == 1 &&
            ["prefix", "continue_command_id", "continue_capture_id", "restart_command_id", "next_floor_capture_id"].allSatisfy {
                recoveredState[$0]?.intValue == before[$0]?.intValue
            } && NG2Fake.countTouches() == touches && NG2Fake.paths().isEmpty,
            "irregular110_completed_continue_and_restart_recover_known_without_move_or_retry")
        ir110Publish(id, required: [Int(first)])
    } else { ir110Publish(id, required: Set(history.map { Int($0) }).union([Int(first)])) }
}
func testIrregular110AnalysisVetoPublic(_ root: URL, promptOnly: Bool) {
    _ = ir110Reset(root)
    let id = identity(), source = promptOnly ? ir110Overlay(cyclePixels(goods: false), 2) : cyclePixels(goods: false)
    if promptOnly {
        var scene = NG2Scene(), companion = NG2IrregularObservation()
        let normal = source.withUnsafeBytes { ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress, source.count, 896 * 4, &scene) }
        let separate = source.withUnsafeBytes { ng2_analyze_irregular_rgba($0.bindMemory(to: UInt8.self).baseAddress, source.count, 896 * 4, 0, &companion) }
        require(normal == 0 && scene.state == 2 && separate == 0 && companion.kind == 0 && companion.matches == 1,
            "irregular110_prompt_only_is_actual_old_floor_with_positive_new_veto")
    } else { NG2RuntimeCycleTestHooks.irregularRGBA = { _ in Data() } }
    NG2RuntimeCycleTestHooks.rgba = { _ in source }
    ir110Start(id)
    pump("irregular110_unchecked_companion_never_authorizes_ui", timeout: 40) { cyclePayload(id)["workers_drained"]?.boolValue == true }
    require(NG2Fake.countTouches() == 0 && NG2Fake.paths().isEmpty && report(id)["inputs"]?.intValue == 0,
        "irregular110_analysis_or_death_present_veto_has_zero_game_input")
    if promptOnly { require(report(id)["reason"]?.intValue == 17, "irregular110_prompt_only_ends_the_run") }
    else { require(report(id)["capture_failure"]?.objectValue?["stage"]?.stringValue == "analysis",
        "irregular110_actual_companion_failure_is_analysis_failure") }
    ir110Publish(id)
}
func testIrregular110PendingCandidatePublic(_ root: URL, variant: String = "candidate") {
    let clock = ir110Reset(root), id = identity(), gate = NSLock(), release = DispatchSemaphore(value: 0)
    let checkpointRelease = DispatchSemaphore(value: 0)
    let live = cyclePixels(), dead = ir110Overlay(cyclePixels(goods: false), 1)
    let menu = ir110Overlay(live, 3), next = cyclePixels(worldX: 36, goods: false)
    let allowRetry = variant == "unknown" || variant == "negative"
    var deadVisible = false, workerEntered = false, checkpointWrites = 0, classifierCalls = 0, uiPhase = 0
    NG2RuntimeCycleTestHooks.rgba = { _ in
        ir110Locked(gate) {
            if uiPhase == 1 { clock.advance(20_000_000); return menu } // the time a restart waits
            if uiPhase == 2 { return next }
            return deadVisible ? dead : live
        }
    }
    NG2RuntimeCycleTestHooks.beforeClassification = { _ in
        let first = ir110Locked(gate) { () -> Bool in
            classifierCalls += 1
            if !workerEntered { workerEntered = true; return true }
            return false
        }
        if first { release.wait() }
    }
    NG2RuntimeCycleTestHooks.classificationResult = { _, scene, result in
        if variant == "invalid" {
            ng2_fixture_partial_unknown110(scene, result.started_ns, NG2Runtime.now(), &result)
            result.rows.0.slots.0.icon_score = Double.nan
        } else if variant == "unknown" {
            ng2_fixture_partial_unknown110(scene, result.started_ns, NG2Runtime.now(), &result)
        } else {
            ng2_fixture_cycle_result(scene, result.started_ns, NG2Runtime.now(), variant == "negative" ? 3 : 2, &result)
        }
    }
    NG2RuntimeCycleTestHooks.beforeIrregularWrite = { kind, _ in
        if kind == "irregular_checkpoint" {
            ir110Locked(gate) { checkpointWrites += 1 }
            if allowRetry { checkpointRelease.wait() }
        }
    }
    NG2Fake.cycleTap = { x, y in
        if x == 90 && y == 447 { ir110Locked(gate) { uiPhase = 1 } }
        else if x == 144 && y == 448 {
            ir110Locked(gate) { uiPhase = 2 }
            NG2Fake.lock.lock(); NG2Fake.walkPaused = false; NG2Fake.lock.unlock()
        }
    }
    ir110Start(id)
    pump("irregular110_pending_actual_worker_entered", timeout: 20) { ir110Locked(gate) { workerEntered } }
    ir110Locked(gate) { deadVisible = true }
    pump("irregular110_death_quiesces_pending_worker", timeout: 20) { ir110State(id)["stage"]?.stringValue == "quiesce" }
    require(ir110Locked(gate) { checkpointWrites } == 0 && NG2Fake.countTouches() == 0,
        "irregular110_pending_worker_drains_before_checkpoint_or_ui")
    release.signal()
    if allowRetry {
        pump("irregular110_ok_nonpositive_worker_reaches_real_checkpoint_writer", timeout: 30) {
            ir110Locked(gate) { checkpointWrites } == 1
        }
        let cycle = cycleCompanion(id)
        require(ir110State(id)["stage"]?.stringValue == "checkpoint" &&
            cycle["completed_shops"]?.intValue == 0 && cycle["outcome"]?.stringValue == "unknown" &&
            cycle["candidate_latched"]?.boolValue == false && NG2Fake.countTouches() == 0 &&
            ir110Record(root, id, "irregular_checkpoint") == nil && ir110Record(root, id, "checkpoint") == nil,
            "irregular110_ok_unknown_or_negative_quiesce_grants_no_shop_negative_credit_or_unsaved_ui")
        checkpointRelease.signal()
        pump("irregular110_ok_nonpositive_worker_actual_retry_outcome_durable", timeout: 40) {
            (ir110State(id)["outcome_ns"]?.intValue ?? 0) > 0
        }
        let current = report(id), events = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        let checkpoint = ir110Record(root, id, "irregular_checkpoint")
        let hint = checkpoint?["assessment_hint"]?.objectValue
        require(current["restarts"]?.intValue == 1 && cycleCompanion(id)["level_id"]?.intValue == 2 &&
            cycleCompanion(id)["completed_shops"]?.intValue == 0 && cycleCompanion(id)["candidate_latched"]?.boolValue == false &&
            ir110Locked(gate) { classifierCalls } == 1 && NG2Fake.countTouches() == 2 && NG2Fake.paths().isEmpty &&
            hint?["status"]?.stringValue == "ok" && hint?["outcome"]?.stringValue == variant &&
            events.filter { $0["kind"]?.intValue == 5 && $0["outcome"]?.intValue == 2 }.count == 1 &&
            events.filter { $0["kind"]?.intValue == 3 && $0["outcome"]?.intValue == 2 }.count == 1 &&
            ir110Record(root, id, "checkpoint") == nil && ir110Record(root, id, "restart_intent") == nil,
            "irregular110_ok_nonpositive_pending_result_retries_once_without_normal_negative_credit")
        cancel(id)
        pump("irregular110_ok_nonpositive_retry_actual_terminal_drain", timeout: 30) {
            cyclePayload(id)["workers_drained"]?.boolValue == true
        }
        ir110Publish(id)
        return
    }
    pump("irregular110_pending_positive_held_and_drained", timeout: 40) { cyclePayload(id)["workers_drained"]?.boolValue == true }
    require(ir110State(id)["held_reason"]?.stringValue == (variant == "invalid" ? "classification" : "candidate") && cycleCompanion(id)["completed_shops"]?.intValue == 0 &&
        NG2Fake.countTouches() == 0 && ir110Locked(gate) { checkpointWrites } == 0,
        "irregular110_pending_positive_wins_without_negative_shop_credit_or_retry")
    clock.advance(1)
    ir110Publish(id)
}
// The immutable-session fault is injected only after the actual run has
// drained. Recovery must reject an unknown explicit profile before any UI.
func testIrregular110RecoveryProfileBoundaryPublic(_ root: URL) {
    _ = ir110Reset(root)
    let id = identity(), unknown = ir110Blank()
    NG2RuntimeCycleTestHooks.rgba = { _ in unknown }
    ir110Start(id)
    cancel(id)
    pump("irregular110_profile_fault_run_actually_drained", timeout: 30) {
        cyclePayload(id)["workers_drained"]?.boolValue == true
    }
    let session = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id).appendingPathComponent("session.json")
    guard let original = try? Data(contentsOf: session),
          var header = (try? JSONSerialization.jsonObject(with: original)) as? [String: Any],
          var provenance = header["provenance"] as? [String: Any] else {
        require(false, "irregular110_actual_session_profile_available"); return
    }
    provenance["native_profile"] = "normal-1-1-v1"
    header["provenance"] = provenance
    do { try rewriteSpoolFile(session, JSONSerialization.data(withJSONObject: header, options: [.sortedKeys])) }
    catch { require(false, "irregular110_session_profile_fault_injected") }
    runtime.testRestartApp()
    pump("irregular110_unknown_explicit_profile_recovery_rejected", timeout: 30) {
        irregular(id, "manifest").1?.code == -32096
    }
    require(NG2Fake.countTouches() == 0 && NG2Fake.paths().isEmpty,
        "irregular110_unknown_profile_never_falls_back_or_sends_input")
    do { try rewriteSpoolFile(session, original) }
    catch { require(false, "irregular110_original_session_restored_for_fixture_publication") }
    runtime.testRestartApp()
    ir110Publish(id)
}
// One real procedural MOVE calibrates lead. The independent world then keeps
// the second LEFT destination occupied; synth still returns its real ACK.
func testIrregular110EnemyRetentionPublic(_ root: URL) {
    _ = ir110Reset(root)
    NG2Fake.reset(.shop)
    NG2Fake.lock.lock(); let epoch = NG2Fake.phaseBase; NG2Fake.lock.unlock()
    let world = SmallShopWorld(direction: 1, iron: false, epoch: epoch)
    NG2Fake.lock.lock(); NG2Fake.shopWorld = world; NG2Fake.lock.unlock()
    NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
    NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
    let id = identity(), gate = NSLock(), next = cyclePixels(worldX: 36)
    var enemy = false, nextVisible = false, firstProof: UInt64 = 0, firstAccepted = 0
    var rawHashes = [UInt64: String](), restartTouches = 0
    alignInitialFixtureMove(id, withinWindow: true)
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
        let state = ir110Locked(gate) { (enemy, nextVisible) }
        if state.1 { return paused ? original : next }
        if world.snapshot().paused { return original }
        return state.0 ? ir110Overlay(original, 4, direction: 1, hearts: 1) : original
    }
    NG2RuntimeCycleTestHooks.afterIrregularAnalysis = { capture, bytes, _ in
        ir110Locked(gate) { rawHashes[capture] = NG2CycleWire.hash(bytes) }
    }
    NG2Fake.applyShopGesture = { _ in
        if world.snapshot().moves == 0 { return true }
        ir110Locked(gate) { enemy = true }
        // The old period remains520ms. More than25 actual captures fit
        // between its two eligible strict comparisons without extra attempts.
        NG2Fake.lock.lock(); NG2Fake.fixedCaptureAdvance = 10_000_000; NG2Fake.lock.unlock()
        return false
    }
    NG2RuntimeTestHooks.scheduleTicket = { command, callback in
        let events = (report(id)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        guard events.contains(where: { $0["id"]?.intValue == Int(command) && $0["kind"]?.intValue == 4 }) else { return false }
        // The second step is staged like the first one: its window opens when the first one is admitted.
        NG2RuntimeTestHooks.beforeMainAuthority = { admitFirstFixtureMove(id, expectedID: command) { _ in
            if world.snapshot().moves == 0 { Test174WindowSteps.shared.open(id) }
        } }
        callback(); return true
    }
    NG2RuntimeCycleTestHooks.classificationResult = { _, scene, result in
        ng2_fixture_cycle_result(scene, result.started_ns, NG2Runtime.now(), 1, &result)
    }
    NG2Fake.cycleTap = { x, y in
        if x == 144 && y == 448 {
            ir110Locked(gate) { nextVisible = true; enemy = false; restartTouches += 1 }
            NG2Fake.lock.lock(); NG2Fake.mode = .walk; NG2Fake.walkPaused = false; NG2Fake.lock.unlock()
        }
    }
    ir110Start(id)
    pump("irregular110_first_enemy_zero_is_actual_idle_hint", timeout: 40) {
        _ = campaignStatus(id)
        let value = ir110State(id)
        return value["stage"]?.stringValue == "idle" && value["episode_id"]?.intValue == 0 &&
            (value["proof_capture_id"]?.intValue ?? 0) > 0
    }
    firstProof = UInt64(ir110State(id)["proof_capture_id"]!.intValue!)
    firstAccepted = report(id)["accepted_frames"]!.intValue!
    let originalDeadline = report(id)["motion_wait"]?.objectValue?["deadline_ns"]?.intValue
    let originalPeriod = report(id)["beat_period_ns"]?.intValue
    require((originalDeadline ?? 0) > 0 && (originalPeriod ?? 0) > 0 &&
        report(id)["motion_wait"]?.objectValue?["active"]?.boolValue == true,
        "irregular110_first_zero_keeps_original_live_motion_deadline_and_period")
    pump("irregular110_first_zero_survives_25_accepted_images", timeout: 40) {
        _ = campaignStatus(id)
        return (report(id)["accepted_frames"]?.intValue ?? 0) >= firstAccepted + 25
    }
    require(ir110State(id)["episode_id"]?.intValue == 0 &&
        ir110State(id)["proof_capture_id"]?.intValue == Int(firstProof) && NG2Fake.paths().count == 2 &&
        report(id)["moves"]?.intValue == 1 && report(id)["motion_wait"]?.objectValue?["deadline_ns"]?.intValue == originalDeadline,
        "irregular110_first_zero_hint_has_no_ui_credit_or_extended_original_motion_bound")
    ir110CheckFootprint(id)
    pump("irregular110_enemy_retry_candidate_actual_drain", timeout: 60) {
        _ = campaignStatus(id)
        return cyclePayload(id)["workers_drained"]?.boolValue == true
    }
    require(ir110Locked(gate) { restartTouches } == 1 && NG2Fake.paths().count == 2 &&
        report(id)["moves"]?.intValue == 1 && report(id)["inputs"]?.intValue == 2 &&
        cycleCompanion(id)["outcome"]?.stringValue == "candidate",
        "irregular110_enemy_restart_never_resends_move_or_credits_blockage")
    guard let checkpoint = ir110Record(root, id, "irregular_checkpoint"),
          let zero1 = ir110FrameRows(checkpoint).first(where: { $0["role"]?.stringValue == "zero1" }),
          let zero2 = ir110FrameRows(checkpoint).first(where: { $0["role"]?.stringValue == "zero2" }) else {
        require(false, "irregular110_both_original_enemy_proofs_saved"); return
    }
    let events = (report(id)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    let pause = events.first { $0["kind"]?.intValue == 2 && $0["outcome"]?.intValue == 2 }
    let restartIntent = ir110Record(root, id, "irregular_restart_intent")
    require((pause?["source_start_ns"]?.intValue ?? 0) >=
        (restartIntent?["irregular"]?.objectValue?["durable_ns"]?.intValue ?? Int.max),
        "irregular110_first_pause_uses_capture_started_after_checkpoint_durable")
    let expected = ir110Locked(gate) { rawHashes[firstProof] }
    let rawPath = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
        .appendingPathComponent(String(format: "frame-%016llx.rgba", firstProof))
    let raw = try? Data(contentsOf: rawPath)
    require(expected != nil && raw != nil && zero1["capture_id"]?.intValue == Int(firstProof) && zero1["rgba_sha256"]?.stringValue == expected &&
        raw.map { NG2CycleWire.hash($0) } == expected &&
        (zero2["capture_id"]?.intValue ?? 0) > Int(firstProof) &&
        (zero2["start_ns"]?.intValue ?? 0) - (zero1["start_ns"]?.intValue ?? Int.max) >= (originalPeriod ?? Int.max) &&
        (zero2["end_ns"]?.intValue ?? Int.max) <= (originalDeadline ?? 0) &&
        (checkpoint["proofs"]?.arrayValue ?? []).count == 2 &&
        checkpoint["command"]?.objectValue?["kind"]?.intValue == 4 &&
        checkpoint["ack"]?.objectValue?["outcome"]?.stringValue == "acked",
        "irregular110_saved_first_zero_is_original_actual_rgba_after_long_period_wait")
    ir110Publish(id, required: [Int(firstProof), zero2["capture_id"]!.intValue!])
}
// TEST110 selected production Runtime callback contract. All pixels, clocks,
// classifier results and game reactions below are procedural host fixtures.
// The queue roles correspond to TEST109 249->250, not archived phone images.
func testIrregular110ProfilePreparePublic(_ root: URL) {
    _ = resetCycleFixture(root)
    let answer = irregular(identity(), "prepare")
    require(answer.1 == nil && answer.0?["schema"]?.stringValue == NG2CycleWire.schema &&
        answer.0?["profile"]?.stringValue == NG2CycleWire.profile,
        "test110_new_profile_prepare_accepted_with_own_closed_envelope")
    require(NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0,
        "test110_prepare_has_no_game_input")
}
func testFullData110QueueRetentionPublic(_ root: URL, candidateFirst: Bool = false) {
    let clock = resetCycleFixture(root), gate = NSLock(), release = DispatchSemaphore(value: 0)
    let id = identity(), partial = cycleSearchPixels(worldX: 0, variant: 0, goods: 2)
    let full = cycleSearchPixels(worldX: 0, variant: 0, goods: 1)
    let expectedSHA = NG2CycleWire.hash(full)
    var produceFull = false, offeredFull = false, entered = [UInt64](), latestCapture: UInt64 = 0
    var firstJob: UInt64 = 0, heldRestart: UInt64 = 0, sentinelPending = false, sentinelCapture: UInt64 = 0
    NG2RuntimeContinuousTestHooks.rootPlaysAtOnce = false
    NG2Fake.lock.lock(); NG2Fake.walkPaused = true; NG2Fake.lock.unlock()
    NG2Fake.cycleTap = { x, y in
        if x == 144 && y == 448 {
            NG2Fake.lock.lock(); NG2Fake.walkPaused = false; NG2Fake.mode = .walk; NG2Fake.lock.unlock()
        }
    }
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
        if paused { return original }
        gate.lock(); defer { gate.unlock() }
        if sentinelPending { sentinelPending = false; return full }
        if produceFull && !offeredFull { offeredFull = true; return full }
        return partial
    }
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = { capture, _, _, _, stable in
        gate.lock(); latestCapture = capture
        if !stable && sentinelCapture == 0 { sentinelCapture = capture }
        gate.unlock()
    }
    NG2RuntimeTestHooks.scheduleTicket = { command, callback in
        gate.lock(); heldRestart = command; gate.unlock()
        NG2Fake.lock.lock(); NG2Fake.mode = .hold; NG2Fake.lock.unlock()
        NG2Fake.holdTicket(command, callback)
        return true
    }
    NG2RuntimeCycleTestHooks.beforeClassification = { job in
        gate.lock(); entered.append(job); let first = entered.count == 1
        if first { firstJob = job }; gate.unlock()
        if first { release.wait() }
    }
    NG2RuntimeCycleTestHooks.classificationResult = { job, scene, result in
        let started = result.started_ns
        gate.lock(); let first = job == firstJob; gate.unlock()
        if first && !candidateFirst {
            ng2_fixture_partial_unknown110(scene, started, NG2Runtime.now(), &result)
        } else { ng2_fixture_cycle_result(scene, started, NG2Runtime.now(), 1, &result) }
    }
    cycleStart(id)
    pump("test110_restart_held_with_capture_started", timeout: 20) {
        gate.lock(); let held = heldRestart != 0; gate.unlock()
        NG2Fake.lock.lock(); let captureHeld = !NG2Fake.callbacks.isEmpty; NG2Fake.lock.unlock()
        return held && captureHeld
    }
    // Occupy the existing first-FULL `found` slot with a correctly rejected
    // cross-prefix image. This is a real capture/restart boundary, not a cache
    // mutation; the later queued FULL must therefore survive on its own ID.
    NG2RuntimeTestHooks.scheduleTicket = nil
    gate.lock(); let restart = heldRestart; gate.unlock()
    NG2Fake.releaseTicket(restart)
    pump("test110_restart_actual_ack", timeout: 20) { report(id)["last_completed_id"]?.intValue == Int(restart) }
    gate.lock(); sentinelPending = true; gate.unlock()
    NG2Fake.lock.lock(); let callbacks = NG2Fake.callbacks; NG2Fake.callbacks = []; NG2Fake.lock.unlock()
    require(callbacks.count == 1, "test110_exact_one_cross_prefix_capture")
    callbacks[0](NG2Fake.pausePNG, nil)
    pump("test110_first_partial_worker_parked", timeout: 20) {
        gate.lock(); defer { gate.unlock() }; return entered.count == 1
    }
    let initial = cycleCompanion(id)
    require(initial["partial"]?.boolValue == true && initial["pending"]?.boolValue == true,
        "test110_public_partial_job_is_real_C_pending")
    gate.lock(); let rejectedSentinel = sentinelCapture; gate.unlock()
    require(rejectedSentinel != 0 && (initial["capture_id"]?.intValue ?? 0) > Int(rejectedSentinel) &&
        (report(id)["discarded_frames"]?.intValue ?? 0) > 0,
        "test110_prior_full_sentinel_is_cross_prefix_rejected_before_partial_job")
    gate.lock(); produceFull = true; gate.unlock()
    pump("test110_first_full_queued_by_actual_C", timeout: 20) {
        (cycleCompanion(id)["queued_capture_id"]?.intValue ?? 0) > 0
    }
    let queued = cycleCompanion(id)["queued_capture_id"]!.intValue!
    let queuedStart = cycleCompanion(id)["queued_capture_start_ns"]!.intValue!
    let acceptedAtQueue = report(id)["accepted_frames"]!.intValue!
    pump("test110_queued_source_older_than_recent_four", timeout: 20) {
        gate.lock(); let idsAdvanced = latestCapture >= UInt64(queued + 32); gate.unlock()
        let state = report(id)
        return idsAdvanced && (state["accepted_frames"]?.intValue ?? 0) >= acceptedAtQueue + 32 &&
            state["last_completed_id"]?.intValue == Int(restart)
    }
    require(cycleCompanion(id)["queued_capture_id"]?.intValue == queued && NG2Fake.countTouches() == 1,
        "test110_first_full_queue_not_replaced_or_resynthesized")
    require(runtime.testKeptPixels(id, captureIDs: [UInt64(queued)]) == nil &&
        pinnedCount(id) == 24,
        "test110_queued_source_evicted_from_real_recent_and_pin_fallback")
    release.signal()
    if candidateFirst {
        pump("test110_candidate_precedes_queued_negative", timeout: 20) {
            cycleCompanion(id)["candidate_latched"]?.boolValue == true
        }
        gate.lock(); let workers = entered.count; gate.unlock()
        require(workers == 1 && cycleCompanion(id)["capture_id"]?.intValue == initial["capture_id"]?.intValue,
            "test110_candidate_never_starts_queued_worker")
    } else {
        pump("test110_queue_first_source_transferred_to_actual_worker", timeout: 20) {
            gate.lock(); defer { gate.unlock() }; return entered.count == 2
        }
        pump("test110_queued_result_adopted", timeout: 20) {
            cycleCompanion(id)["candidate_latched"]?.boolValue == true
        }
        let state = cycleCompanion(id)
        require(state["capture_id"]?.intValue == queued && state["capture_start_ns"]?.intValue == queuedStart &&
            state["deadline_ns"]!.intValue! <= queuedStart + 150_000_000 &&
            state["deadline_ns"]!.intValue! <= state["worker_started_ns"]!.intValue! + 100_000_000 &&
            state["continuation_deadline_ns"]!.intValue! <= queuedStart + 3_000_000_000,
            "test110_queued_worker_uses_source_bound_deadlines_without_runtime_extension")
    }
    // The earlier real restart keeps PAUSE ineligible during the parked worker.
    // Let its existing 200ms UI interval elapse only after classifier adoption.
    clock.advance(220_000_000)
    pump("test110_checkpoint_from_actual_worker", timeout: 30) {
        (cycleCompanion(id)["durable_ns"]?.intValue ?? 0) > 0
    }
    if !candidateFirst {
        let files = FileManager.default.enumerator(at: root, includingPropertiesForKeys: nil)!
        var matched = false
        for case let url as URL in files where url.lastPathComponent.contains("checkpoint") {
            guard let bytes = try? Data(contentsOf: url),
                  let envelope = try? JSONDecoder().decode([String: JSONValue].self, from: bytes),
                  let body = envelope["payload"]?.objectValue,
                  body["cycle"]?.objectValue?["capture_id"]?.intValue == queued else { continue }
            matched = body["raw_sha256"]?.stringValue == expectedSHA && body["assessment_adopted"]?.boolValue == true
        }
        require(matched, "test110_actual_queued_worker_rgba_digest_persisted")
    }
    require(NG2Fake.paths().isEmpty && NG2Fake.taps().count == 2,
        "test110_no_move_or_second_restart_or_unknown_resend")
    cancel(id)
    pump("test110_cancel_drains_actual_callbacks", timeout: 30) { cycleDrained(id) }
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = nil
    publishFixtureClaim(id)
}
// TEST111 selected actual Runtime/C callbacks. Pixel factories, the clock,
// classifier overrides and UI responses are procedural host fixtures. Every
// worker still hashes its retained RGBA and calls the real Ring kernel first.
// This covers the unchanged Swift raw handover also used by the independently
// tested pre-MOVED data bridge; it does not replay e5bb or claim phone success.
func runtime111Advance(_ clock: CycleFixtureClock, to target: UInt64) {
    let now = clock.now()
    if now < target { clock.advance(target - now) }
}
func runtime111Manifest(_ id: String, required: Set<Int>) {
    var manifest: [String: JSONValue]?
    pump("test111_frozen_manifest_ready", timeout: 30) {
        let reply = irregular(id, "manifest")
        if let error = reply.1 { require(error.code == -32094, "test111_manifest_only_pending_retried") }
        if let json = reply.0?["payload"]?.objectValue?["manifest_json"]?.stringValue,
           let bytes = json.data(using: .utf8) {
            manifest = try? JSONDecoder().decode([String: JSONValue].self, from: bytes)
        }
        return manifest != nil
    }
    let images = Set((manifest?["images"]?.arrayValue ?? []).compactMap { $0.objectValue?["capture_id"]?.intValue })
    require(manifest?["terminal"]?.boolValue == true && manifest?["workers_drained"]?.boolValue == true &&
        required.isSubset(of: images), "test111_first_source_and_retry_png_retained_in_frozen_manifest")
}
func runtime111PersistedPixels(_ root: URL, capture: UInt64, expected: Data) {
    let rawName = String(format: "frame-%016llx.rgba", capture)
    let pngName = String(format: "png-%016llx.png", capture)
    let files = FileManager.default.enumerator(at: root, includingPropertiesForKeys: nil)!
    var rawMatch = false, pngMatch = false
    for case let url as URL in files {
        if url.lastPathComponent == rawName, let bytes = try? Data(contentsOf: url) {
            rawMatch = bytes == expected && NG2CycleWire.hash(bytes) == NG2CycleWire.hash(expected)
        }
        if url.lastPathComponent == pngName, let bytes = try? Data(contentsOf: url), let rgba = NG2Raster.decode(bytes) {
            pngMatch = rgba == expected && NG2CycleWire.hash(rgba) == NG2CycleWire.hash(expected)
        }
    }
    require(rawMatch && pngMatch, "test111_exact_original_rgba_and_exported_png_" + String(capture))
}
func testFreshDeadline111CallbacksPublic(_ root: URL, variant: String) {
    let clock = resetCycleFixture(root), gate = NSLock(), id = identity()
    let workerRelease = DispatchSemaphore(value: 0), commitRelease = DispatchSemaphore(value: 0)
    let captureRelease = DispatchSemaphore(value: 0)
    let original = cyclePixels()
    // A diagnostic HUD-corner byte distinguishes raw sources without changing
    // the factory's actual FULL goods, exact ITEM/protection or static plane.
    var fresh = original
    fresh[fresh.count - 4] = 17; fresh[fresh.count - 3] = 19; fresh[fresh.count - 2] = 23
    require(NG2CycleWire.hash(original) != NG2CycleWire.hash(fresh), "test111_distinct_raw_full_sources")
    var exposeFresh = false, pauseCaptures = false, captureParked = false
    var entered = [UInt64](), commits = [UInt64](), timeoutJobs = Set<UInt64>()
    var kernelCalls = 0, ticks = 0, observedFrames = 0, scheduled = [UInt64]()
    NG2RuntimeCycleTestHooks.rgba = { pixels in
        NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
        if paused { return pixels }
        gate.lock(); let useFresh = exposeFresh; gate.unlock()
        return useFresh ? fresh : original
    }
    NG2RuntimeTestHooks.beforeCaptureAdmission = {
        gate.lock(); let park = pauseCaptures
        if park { captureParked = true }; gate.unlock()
        if park {
            require(captureRelease.wait(timeout: .now() + 30) == .success, "test111_capture_gate_bounded")
            gate.lock(); captureParked = false; gate.unlock()
        }
    }
    NG2RuntimeTestHooks.beforeControlTick = { gate.lock(); ticks += 1; gate.unlock() }
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = { _, _, _, _, _ in
        gate.lock(); observedFrames += 1; gate.unlock()
    }
    NG2RuntimeTestHooks.scheduleTicket = { command, callback in
        gate.lock(); scheduled.append(command); gate.unlock()
        NG2Fake.holdTicket(command, callback)
        return true
    }
    NG2RuntimeCycleTestHooks.beforeClassification = { job in
        gate.lock(); entered.append(job); let count = entered.count
        let actualCalls = kernelCalls, actualCommits = commits.count; gate.unlock()
        require(count == 1 || (actualCalls == count - 1 && actualCommits == count - 1),
            "test111_next_worker_requires_previous_actual_kernel_and_commit_callback")
        require(workerRelease.wait(timeout: .now() + 30) == .success, "test111_worker_park_bounded")
    }
    NG2RuntimeCycleTestHooks.afterClassificationCall = { mode, _, _ in
        require(mode == Int32(NG2_RING_MODE_TARGET_ONLY), "test111_real_kernel_called_in_target_only_mode")
        gate.lock(); kernelCalls += 1; gate.unlock()
    }
    NG2RuntimeCycleTestHooks.classificationResult = { job, scene, result in
        gate.lock(); let expired = timeoutJobs.contains(job); gate.unlock()
        let began = result.started_ns
        ng2_fixture_cycle_result(scene, began, NG2Runtime.now(), expired ? 0 : 1, &result)
        if expired {
            result.status = UInt32(NG2_RING_DEADLINE)
            if variant == "late_candidate" { result.outcome = UInt32(NG2_RING_CANDIDATE) }
        }
    }
    NG2RuntimeCycleTestHooks.beforeClassificationCommit = { job in
        gate.lock(); commits.append(job); let expired = timeoutJobs.contains(job); gate.unlock()
        if expired { require(commitRelease.wait(timeout: .now() + 30) == .success, "test111_commit_callback_park_bounded") }
    }
    cycleStart(id)
    pump("test111_initial_actual_full_worker_parked", timeout: 20) {
        gate.lock(); defer { gate.unlock() }; return entered.count == 1
    }
    let rootState = cycleCompanion(id)
    let firstCapture = UInt64(rootState["capture_id"]!.intValue!), firstJob = UInt64(rootState["job_id"]!.intValue!)
    let rootHold = rootState["hold_started_ns"]!.intValue!, rootD = rootState["continuation_deadline_ns"]!.intValue!
    require(rootState["partial"]?.boolValue == false && rootState["pending"]?.boolValue == true &&
        rootState["full_seen"]?.boolValue == true && NG2Fake.countTouches() == 0,
        "test111_initial_full_has_no_prior_move_or_ui")
    var retryCapture: UInt64 = 0
    let rounds = variant == "limit" ? 3 : 1
    for round in 1...rounds {
        let active = cycleCompanion(id), job = UInt64(active["job_id"]!.intValue!)
        let sourceStart = UInt64(active["capture_start_ns"]!.intValue!)
        let workerStart = UInt64(active["worker_started_ns"]!.intValue!)
        let deadline = UInt64(active["deadline_ns"]!.intValue!)
        // TEST172 (FR-172-RETAKE-WORKER-TIME): the first judgement keeps both
        // bounds. A retake's picture has been compared with the view it reads
        // again and no step follows its answer, so it is bounded by its
        // worker's 100 ms and the parent, whatever the age of its picture.
        if round == 1 {
            require(deadline <= sourceStart + 150_000_000 && deadline <= workerStart + 100_000_000,
                "test111_first_job_keeps_source150ms_and_worker100ms_bounds")
        } else {
            require(deadline == min(workerStart + 100_000_000, UInt64(rootD)) && workerStart >= sourceStart,
                "test172_retake_keeps_worker100ms_and_root_D_bounds")
        }
        require(active["hold_started_ns"]?.intValue == rootHold && active["continuation_deadline_ns"]?.intValue == rootD,
            "test111_every_retry_keeps_original_hold_and_root_D")
        gate.lock(); pauseCaptures = true; gate.unlock()
        pump("test111_capture_parked_before_clock_advance", timeout: 20) {
            gate.lock(); defer { gate.unlock() }; return captureParked
        }
        gate.lock(); exposeFresh = true; gate.unlock()
        runtime111Advance(clock, to: max(sourceStart + 150_000_001, workerStart + 100_000_001))
        gate.lock(); let beforeTicks = ticks; gate.unlock()
        pump("test111_expiry_reaches_actual_control_ticks", timeout: 20) {
            gate.lock(); defer { gate.unlock() }; return ticks >= beforeTicks + 2
        }
        let expired = cycleCompanion(id)
        gate.lock(); let askedUI = scheduled.count, actualWorkers = entered.count; timeoutJobs.insert(job); gate.unlock()
        require(expired["job_id"]?.intValue == Int(job) && expired["capture_id"]?.intValue == active["capture_id"]?.intValue &&
            expired["pending"]?.boolValue == true && actualWorkers == round && askedUI == 0 && NG2Fake.countTouches() == 0,
            "test111_expired_worker_drains_before_job_change_or_ui")
        require(cyclePayload(id)["workers_drained"]?.boolValue == false,
            "test111_parked_real_worker_never_reports_drained")
        workerRelease.signal()
        pump("test111_expired_real_kernel_reaches_commit_callback", timeout: 20) {
            gate.lock(); defer { gate.unlock() }; return commits.contains(job)
        }
        // The real kernel and hash have returned; the actual C assess callback
        // remains parked. A second worker or PAUSE is still forbidden here.
        let beforeCommit = cycleCompanion(id)
        gate.lock(); let commitWorkers = entered.count, commitUI = scheduled.count, realCalls = kernelCalls; gate.unlock()
        require(beforeCommit["job_id"]?.intValue == Int(job) && beforeCommit["pending"]?.boolValue == true &&
            commitWorkers == round && realCalls == round && commitUI == askedUI && NG2Fake.countTouches() == 0,
            "test111_kernel_return_alone_cannot_retire_old_callback")
        // The answer came late: the next still picture is judged instead, at
        // most twice, within the first judgement's own time.
        gate.lock(); pauseCaptures = false; gate.unlock(); captureRelease.signal()
        commitRelease.signal()
        if variant == "late_candidate" || round == 3 {
            pump("test111_late_hint_or_retry_limit_settled", timeout: 20) {
                cycleCompanion(id)["pending"]?.boolValue == false
            }
            let stopped = cycleCompanion(id)
            gate.lock(); let workerCount = entered.count; gate.unlock()
            require(workerCount == round && stopped["job_id"]?.intValue == Int(job) &&
                stopped["capture_id"]?.intValue == active["capture_id"]?.intValue,
                "test111_late_candidate_or_third_timeout_cannot_start_replacement")
            if variant == "late_candidate" {
                require(stopped["candidate_latched"]?.boolValue == true && stopped["outcome"]?.stringValue == "candidate" &&
                    stopped["assessment_status"]?.stringValue == "deadline",
                    "test111_late_candidate_is_held")
            } else {
                require(stopped["assessment_status"]?.stringValue == "deadline" && stopped["outcome"]?.stringValue == "unknown" &&
                    stopped["candidate_latched"]?.boolValue == false,
                    "test111_initial_plus_two_retries_never_certifies_unknown_as_negative")
            }
        } else {
            pump("test111_fresh_full_reaches_next_actual_worker", timeout: 20) {
                gate.lock(); defer { gate.unlock() }; return entered.count == round + 1
            }
            let retried = cycleCompanion(id)
            require(retried["job_id"]?.intValue == Int(firstJob) + round &&
                (retried["capture_id"]?.intValue ?? 0) > (active["capture_id"]?.intValue ?? Int.max) &&
                (retried["capture_start_ns"]?.intValue ?? 0) > Int(sourceStart) && retried["prefix"]?.intValue == rootState["prefix"]?.intValue &&
                retried["hold_started_ns"]?.intValue == rootHold && retried["continuation_deadline_ns"]?.intValue == rootD &&
                retried["pending"]?.boolValue == true && retried["partial"]?.boolValue == false && NG2Fake.countTouches() == 0,
                "test111_new_worker_judges_a_newer_picture_within_the_original_root_D")
            retryCapture = UInt64(retried["capture_id"]!.intValue!)
        }
    }
    if variant == "retry" {
        workerRelease.signal()
        pump("test111_fresh_result_candidate_adopted", timeout: 20) {
            cycleCompanion(id)["candidate_latched"]?.boolValue == true
        }
        require(cycleCompanion(id)["capture_id"]?.intValue == Int(retryCapture) &&
            cycleCompanion(id)["assessment_status"]?.stringValue == "ok",
            "test111_fresh_worker_result_is_current_source_candidate")
    }
    if variant == "limit" {
        gate.lock(); let observed = observedFrames; pauseCaptures = false; gate.unlock(); captureRelease.signal()
        pump("test111_after_limit_fresh_full_still_cannot_create_job_four", timeout: 20) {
            gate.lock(); defer { gate.unlock() }; return observedFrames >= observed + 2
        }
        gate.lock(); let count = entered.count; gate.unlock()
        require(count == 3 && cycleCompanion(id)["job_id"]?.intValue == Int(firstJob) + 2 &&
            NG2Fake.countTouches() == 0, "test111_initial_and_maximum_two_retries_is_closed")
        cancel(id)
    } else {
        gate.lock(); pauseCaptures = false; gate.unlock(); captureRelease.signal()
    }
    NG2RuntimeTestHooks.scheduleTicket = nil
    NG2Fake.lock.lock(); let held = Array(NG2Fake.heldTickets.keys); NG2Fake.lock.unlock()
    for command in held { NG2Fake.releaseTicket(command) }
    pump("test111_terminal_actual_worker_capture_and_main_drain", timeout: 30) { cycleDrained(id) }
    require(NG2Fake.paths().isEmpty && NG2Fake.taps().allSatisfy { $0.x == 390 && $0.y == 448 },
        "test111_no_move_restart_purchase_or_unknown_resend")
    gate.lock(); let allCalls = kernelCalls, allWorkers = entered.count; gate.unlock()
    require(allCalls == allWorkers && allWorkers == (variant == "retry" ? 2 : variant == "limit" ? 3 : 1),
        "test111_each_admitted_worker_executes_real_kernel_exactly_once")
    let required: Set<Int> = variant == "retry" ? [Int(firstCapture), Int(retryCapture)] : [Int(firstCapture)]
    runtime111Manifest(id, required: required)
    runtime111PersistedPixels(root, capture: firstCapture, expected: original)
    if variant == "retry" {
        runtime111PersistedPixels(root, capture: retryCapture, expected: fresh)
        let files = FileManager.default.enumerator(at: root, includingPropertiesForKeys: nil)!
        var matched = false
        for case let url as URL in files where url.lastPathComponent.contains("checkpoint") {
            guard let bytes = try? Data(contentsOf: url),
                  let envelope = try? JSONDecoder().decode([String: JSONValue].self, from: bytes),
                  let body = envelope["payload"]?.objectValue,
                  body["cycle"]?.objectValue?["capture_id"]?.intValue == Int(retryCapture) else { continue }
            matched = body["raw_sha256"]?.stringValue == NG2CycleWire.hash(fresh) && body["assessment_adopted"]?.boolValue == true
        }
        require(matched, "test111_fresh_worker_exact_rgba_sha_and_adoption_persisted")
    }
    publishFixtureClaim(id, requiredCaptureIDs: required)
    NG2RuntimeCycleTestHooks.afterClassificationCall = nil
    NG2RuntimeTestHooks.beforeCaptureAdmission = nil
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = nil
}
func runtime112State(_ id: String) -> [String: JSONValue] { runtime.testRestartYield(id) ?? [:] }
func runtime112RecordAdmission(_ id: String, _ state: [String: JSONValue], label: String) {
    let source = state["capture_start_ns"]?.intValue ?? 0, worker = state["worker_started_ns"]?.intValue ?? 0
    let deadline = state["deadline_ns"]?.intValue ?? 0
    require(source > 0 && worker >= source && worker <= deadline && worker-source <= 150_000_000 &&
        deadline <= source+150_000_000 && deadline <= worker+100_000_000,
        "test112_actual_admission_source_age_within150_worker_deadline100")
}
func runtime112Reset(_ root: URL) {
    do {
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true,
            attributes: [.posixPermissions: NSNumber(value: 0o700)])
        let attributes = try FileManager.default.attributesOfItem(atPath: root.path)
        let type = attributes[.type] as? FileAttributeType
        let mode = (attributes[.posixPermissions] as? NSNumber)?.intValue ?? 0
        require(FileManager.default.fileExists(atPath: root.path) && type == .typeDirectory &&
            type != .typeSymbolicLink && (mode & 0o777) == 0o700,
            "test112_support_root_exists_private_directory_without_symlink")
    } catch { require(false, "test112_support_root_creation_failed") }
    _ = resetCycleFixture(root)
    NG2RuntimeCycleTestHooks.afterClassificationCall = nil
    NG2RuntimeCycleTestHooks.afterClassificationEnqueueBeforeReturn = nil
    NG2RuntimeCycleTestHooks.beforeClassificationCommitReturn = nil
    NG2RuntimeCycleTestHooks.beforeRestartOutcomeWrite = nil
    NG2RuntimeTestHooks.afterCaptureBackendReply = nil
    NG2RuntimeTestHooks.beforeCaptureControlConsume = nil
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = nil
    NG2RuntimeTestHooks.beforeControlTick = nil
    NG2Fake.useFixedCaptureClock()
    NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
    NG2RuntimeTestHooks.beforeCaptureAdmission = { test060_revalidationCaptureBoundary() }
}
// The first level uses the unchanged walking fixture. Only an actual real
// direction gesture reveals its goods, and only its real MOVED observation
// allows the old negative/PAUSE/checkpoint/intent/RESTART path to complete.
final class Runtime112World {
    let gate = NSLock()
    let id: String
    let empty = cycleSearchPixels(worldX: 36, variant: 1)
    let partial = cycleSearchPixels(worldX: 36, variant: 1, goods: 2)
    let full = cycleSearchPixels(worldX: 36, variant: 1, goods: 1)
    let unknown = ir110Blank()
    var stage = 0, restarts = 0, pausesAfterRestart = 0, phaseFrames = 0
    var aligned = false, settled = false, candidateReady = false, pinPressureChecked = false, firstFloor = 0
    var post = "empty", resultMode = "normal", kernelCalls = 0, workerCalls = 0
    var oldJob: UInt64 = 0, postJobs = [UInt64]()
    var postWorkerCaptures = [UInt64](), postWorkerHashes = [String]()
    var activeID: String
    init(_ id: String) { self.id = id; activeID = id }
    func locked<T>(_ body: () -> T) -> T { gate.lock(); defer { gate.unlock() }; return body() }
    func install() {
        NG2RuntimeCycleTestHooks.rgba = { original in
            NG2Fake.lock.lock(); let paused = NG2Fake.walkPaused; NG2Fake.lock.unlock()
            if paused { return original }
            return self.locked {
                if self.stage == 0 { return original }
                if self.stage == 2 || self.candidateReady { return self.full }
                self.phaseFrames += 1
                switch self.post {
                case "sequence":
                    if self.phaseFrames == 1 { return self.partial }
                    if self.phaseFrames == 2 { return self.full }
                    return self.unknown
                case "first_full": return self.phaseFrames == 1 ? self.full : self.unknown
                case "full": return self.full
                case "partial": return self.partial
                case "death": return ir110Overlay(self.full, 1)
                case "late": return self.phaseFrames == 1 ? self.empty : self.partial
                default: return self.empty
                }
            }
        }
        NG2Fake.cycleTap = { x, y in
            if x == 144 && y == 448 {
                self.locked { self.restarts += 1 }
                // Stop only the next fixture admission. An already admitted
                // old-prefix capture drains normally; it cannot become the
                // first stable ACK-bound new-floor source.
                NG2Fake.lock.lock(); NG2Fake.walkPaused = false
                NG2Fake.captureLimit = NG2Fake.requests; NG2Fake.lock.unlock()
            }
            if x == 390 && y == 448 { self.locked { if self.stage > 0 { self.pausesAfterRestart += 1 } } }
        }
        NG2RuntimeTestHooks.afterTicketReturned = { command in
            let run = self.locked { self.activeID }
            let events = (report(run)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
            guard let restart = events.first(where: { $0["id"]?.intValue == Int(command) && $0["kind"]?.intValue == 3 && $0["outcome"]?.intValue == 2 }) else { return }
            require(NG2Fake.changeClockAtCaptureBoundary {
                let floorAt = UInt64(restart["end_ns"]!.intValue!) + 220_000_000, now = NG2Fake.virtualClock()
                if now < floorAt { NG2Fake.advance(floorAt-now) }
                self.locked { self.stage = 1; self.phaseFrames = 0 }
                NG2Fake.lock.lock(); NG2Fake.captureLimit = nil; NG2Fake.lock.unlock()
            }, "test112_new_floor_pixels_only_after_actual_restart_callback_return")
        }
        NG2RuntimeTestHooks.scheduleTicket = { command, callback in
            let run = self.locked { self.activeID }
            let events = (report(run)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
            guard events.contains(where: { $0["id"]?.intValue == Int(command) && $0["kind"]?.intValue == 4 }) else { return false }
            NG2RuntimeTestHooks.beforeMainAuthority = { admitFirstFixtureMove(run, expectedID: command) }
            callback(); return true
        }
        NG2RuntimeTestHooks.beforeControlTick = {
            let run = self.locked { self.activeID }
            _ = campaignStatus(run)
            let current = report(run)
            let checkPins = self.locked { () -> Bool in
                guard self.stage == 0, !self.pinPressureChecked, (current["accepted_frames"]?.intValue ?? 0) > 0 else { return false }
                self.pinPressureChecked = true; return true
            }
            if checkPins {
                let ordinary = runtime.testRestartYieldPinPressure(run, protectAll: false) ?? [:]
                let protected = runtime.testRestartYieldPinPressure(run, protectAll: true) ?? [:]
                require(ordinary["accepted"]?.boolValue == true && ordinary["pin_count"]?.intValue == 24 &&
                    ordinary["incoming_retained"]?.boolValue == true && ordinary["evicted"]?.intValue == 1,
                    "test112_actual_pin_allocator_full_ordinary_evicts_one_keeps_incoming")
                require(protected["accepted"]?.boolValue == false && protected["pin_count"]?.intValue == 24 &&
                    protected["protected_preserved"]?.boolValue == true && protected["incoming_retained"]?.boolValue == false &&
                    protected["evicted"]?.intValue == 0,
                    "test112_actual_pin_allocator_all_protected_holds_without_evicting")
            }
            let ready = (current["beat_period_ns"]?.intValue ?? 0) > 0 &&
                !(current["events"]?.arrayValue ?? []).contains(where: { $0.objectValue?["kind"]?.intValue == 4 })
            let align = self.locked { () -> Bool in
                if self.stage != 0 || self.aligned || !ready { return false }; self.aligned = true; return true
            }
            if align {
                require(NG2Fake.changeClockAtCaptureBoundary {
                    let now = NG2Fake.virtualClock()
                    NG2Fake.lock.lock(); let epoch = NG2Fake.phaseBase; NG2Fake.lock.unlock()
                    let period: UInt64 = 520_000_000, position = (now-epoch+150_000_000) % period
                    NG2Fake.advance((period+100_000_000-position) % period)
                }, "test112_actual_walking_initial_alignment")
            }
            let state = cycleCompanion(run)
            let advance = self.locked { () -> Bool in
                guard self.stage == 0, !self.settled, (state["pause_capture_id"]?.intValue ?? 0) > 0,
                      state["pending"]?.boolValue == false, state["outcome"]?.stringValue == "negative",
                      (state["durable_ns"]?.intValue ?? 0) > 0 else { return false }
                self.settled = true; return true
            }
            if advance { NG2Fake.advance(220_000_000) }
        }
        NG2RuntimeCycleTestHooks.beforeClassification = { job in
            self.locked { self.workerCalls += 1; if self.stage == 0 { self.oldJob = job } else { self.postJobs.append(job) } }
            // Keep the existing source150ms/worker100ms contract. This only
            // stops a procedural capture loop from racing the virtual clock.
            NG2Fake.lock.lock(); NG2Fake.fixedCaptureAdvance = 1_000; NG2Fake.lock.unlock()
            let run = self.locked { self.activeID }, state = cycleCompanion(self.locked { self.activeID })
            runtime112RecordAdmission(run, state, label: self.locked { self.stage == 0 ? "old_walk" : "retained_goods" })
            let sourceStart = state["capture_start_ns"]?.intValue ?? 0, worker = state["worker_started_ns"]?.intValue ?? 0
            let deadline = state["deadline_ns"]?.intValue ?? 0
            require(sourceStart > 0 && worker > 0 && deadline <= sourceStart + 150_000_000 && deadline <= worker + 100_000_000,
                "test112_each_actual_worker_keeps_source150_worker100")
            if self.locked({ self.stage > 0 }) {
                let capture = UInt64(state["capture_id"]?.intValue ?? 0)
                let rawHash = runtime.testKeptPixels(run, captureIDs: [capture])?[capture].map(NG2CycleWire.hash) ?? ""
                self.locked { self.postWorkerCaptures.append(capture); self.postWorkerHashes.append(rawHash) }
            }
        }
        NG2RuntimeCycleTestHooks.afterClassificationCall = { mode, _, _ in
            require(mode == Int32(NG2_RING_MODE_TARGET_ONLY), "test112_every_worker_calls_real_target_only_kernel")
            self.locked { self.kernelCalls += 1 }
        }
        NG2RuntimeCycleTestHooks.classificationResult = { _, scene, result in
            let phase = self.locked { self.stage }, behavior = self.locked { self.post }
            let late = phase > 0 && self.locked { self.resultMode == "late_candidate" }
            let outcome: Int32 = phase == 0 ? 3 : (behavior == "full" && !late ? 0 : 1)
            if late { NG2Fake.advance(101_000_001) }
            let partialUnknown = phase > 0 && behavior == "sequence" && scene.pointee.goods == Int32(NG2_GOODS_PARTIAL)
            if partialUnknown { ng2_fixture_partial_unknown110(scene, result.started_ns, NG2Runtime.now(), &result) }
            else { ng2_fixture_cycle_result(scene, result.started_ns, NG2Runtime.now(), outcome, &result) }
            if late { result.status = UInt32(NG2_RING_DEADLINE) }
            if phase > 0 && outcome == 1 && !partialUnknown {
                self.locked { self.candidateReady = true }
                NG2Fake.lock.lock(); NG2Fake.captureLimit = nil; NG2Fake.lock.unlock()
            }
        }
    }
}
func runtime112RequireBlocked(_ world: Runtime112World, _ label: String, workers: Int? = nil) {
    let id = world.locked { world.activeID }, state = runtime112State(world.locked { world.activeID })
    require((state["unique_retained_frame_count"]?.intValue ?? Int.max) <= 44 &&
        (runtime.testRetainedIDs(id)?["pinned"]?.count ?? Int.max) <= 24,
        "test112_" + label + "_raw_unique44_pin24_bounds")
    require(world.locked { world.pausesAfterRestart == 0 } && cyclePayload(id)["terminal"]?.boolValue != true,
        "test112_" + label + "_no_pause_or_end")
    if let root = NG2RuntimeCycleTestHooks.spoolRoot {
        require(!ir110Records(root, id).contains { $0["kind"]?.stringValue == "terminal" },
            "test112_" + label + "_actual_terminal_record_not_written")
    }
    if let workers { require(world.locked { world.postJobs.count == workers }, "test112_" + label + "_no_replacement_job") }
    let next = call("necro_native_start", identity())
    require(next.1 != nil && runtime.hasLease && state["control_ready"]?.boolValue != true,
        "test112_" + label + "_next_start_zero")
}
func runtime112FinishCandidate(_ root: URL, _ world: Runtime112World, required: Set<Int>) {
    let id = world.locked { world.activeID }
    pump("test112_actual_late_candidate_latched", timeout: 30) { cycleCompanion(id)["candidate_latched"]?.boolValue == true }
    pump("test112_candidate_capture_worker_main_actual_drain", timeout: 30) { cycleDrained(id) }
    let native = report(id), events = (report(id)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    let restart = events.last { $0["kind"]?.intValue == 3 }?["id"]?.intValue ?? 0
    let pause = events.last { $0["kind"]?.intValue == 2 && ($0["id"]?.intValue ?? 0) > restart }
    require(native["reason"]?.intValue == 1 && native["terminal"]?.intValue == 1 &&
        native["paused"]?.intValue == 1 && native["input_state"]?.intValue == 0 &&
        native["current_command_id"]?.intValue == 0 && pause?["outcome"]?.intValue == 2 &&
        (pause?["observed_capture_id"]?.intValue ?? 0) > 0,
        "test112_candidate_requires_observed_holding_pause_not_watchdog_or_ack_wait")
    require(runtime116Children(id).count == 1 && world.locked { world.restarts == 1 },
        "test112_candidate_vetoes_the_next_run_and_a_second_restart")
    require(world.locked { world.kernelCalls == world.workerCalls }, "test112_each_admitted_worker_has_real_kernel")
    runtime111Manifest(id, required: required)
    publishFixtureClaim(id, requiredCaptureIDs: required)
}
func runtime112AssertNormalChain(_ root: URL, _ world: Runtime112World) {
    let id = world.id, rows = ir110Records(root, id)
    let kinds = rows.compactMap { $0["kind"]?.stringValue }
    guard let checkpoint = rows.first(where: { $0["kind"]?.stringValue == "checkpoint" })?["payload"]?.objectValue,
          let intent = rows.first(where: { $0["kind"]?.stringValue == "restart_intent" })?["payload"]?.objectValue,
          let outcome = rows.first(where: { $0["kind"]?.stringValue == "restart_outcome" })?["payload"]?.objectValue else {
        require(false, "test112_actual_checkpoint_intent_outcome_chain_present"); return
    }
    let old = checkpoint["cycle"]?.objectValue ?? [:], rs = intent["cycle"]?.objectValue ?? [:]
    let next = outcome["cycle"]?.objectValue ?? [:]
    require(kinds.filter { $0 == "restart_intent" }.count == 1 && kinds.filter { $0 == "restart_outcome" }.count == 1 &&
        old["outcome"]?.stringValue == "negative" && checkpoint["assessment_adopted"]?.boolValue == true &&
        old["job_id"]?.intValue == rs["job_id"]?.intValue && rs["job_id"]?.intValue == next["job_id"]?.intValue &&
        (next["next_floor_capture_id"]?.intValue ?? 0) > 0 && next["outcome_ns"]?.intValue == 0 &&
        (runtime112State(id)["epoch_restart_id"]?.intValue ?? 0) > 0,
        "test112_actual_old_negative_same_job_durable_restart_new_floor_chain")
    let events = (report(id)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    guard let restart = events.first(where: { $0["kind"]?.intValue == 3 && $0["outcome"]?.intValue == 2 }) else {
        require(false, "test112_actual_restart_ack_present"); return
    }
    let command = restart["id"]?.intValue ?? 0
    require(events.contains { $0["kind"]?.intValue == 4 && $0["outcome"]?.intValue == 2 &&
            $0["motion"]?.intValue == 1 && ($0["id"]?.intValue ?? 0) < command } &&
        !NG2Fake.paths().isEmpty && (report(id)["inputs"]?.intValue ?? 0) > 0 &&
        events.allSatisfy { ($0["id"]?.intValue ?? 0) <= command },
        "test112_real_direction_before_restart_and_no_command_after_new_floor")
}
/// The old run ends on the new floor, and the next one begins there.
func runtime112EndsWithNextRun(_ root: URL, _ world: Runtime112World, _ state: Runtime116State, required: Set<Int> = []) {
    let id = world.id, floor = runtime112State(id)["first_floor_capture_id"]?.intValue ?? 0
    require(world.locked { world.restarts == 1 && world.pausesAfterRestart == 0 } && state.locked({ state.admitted == 1 }) &&
        runtime116Children(id).count == 2 && storedController(id)["reason"]?.intValue == 14,
        "test112_one_restart_then_the_next_run_without_another_tap")
    runtime112AssertNormalChain(root, world)
    require(floor == 0 || storedRecords(id).contains { $0.kind == "restart_outcome" &&
        $0.payload["cycle"]?.objectValue?["next_floor_capture_id"]?.intValue == floor },
        "test112_the_new_floor_is_the_recorded_one")
    for run in runtime116Children(id).compactMap({ $0["run_id"]?.stringValue }) {
        publishFixtureClaim(run, requiredCaptureIDs: run == id ? required : [])
    }
}
func testRestartYield112Happy(_ root: URL) {
    runtime112Reset(root); let id = identity(), world = Runtime112World(id), state = Runtime116State()
    world.install(); runtime116CancelAfterAdmission(id, state)
    NG2RuntimeContinuousTestHooks.afterSealEnqueueBeforeReturn = { run in
        guard run == id else { return }
        let boundary = runtime112State(id)
        require((boundary["first_floor_capture_id"]?.intValue ?? 0) > 0 && boundary["control_ready"]?.boolValue == true,
            "test112_the_old_run_ends_on_an_observed_new_floor")
        world.locked { world.firstFloor = boundary["first_floor_capture_id"]!.intValue! }
    }
    cycleStart(id)
    pump("test112_walk_negative_restart_new_floor_yield_actual_drain", timeout: 40) { cycleDrained(id) }
    let floor = world.locked { world.firstFloor }
    require(floor > 0, "test112_real_walk_negative_restart_fresh_floor")
    runtime112EndsWithNextRun(root, world, state, required: [floor])
}
func testRestartYield112FirstSources(_ root: URL, firstFull: Bool, variant: String) {
    let cancelWriter = variant != "candidate", deathBeforeCancel = variant == "death_cancel"
    runtime112Reset(root); let id = identity(), world = Runtime112World(id), release = DispatchSemaphore(value: 0)
    let controlRelease = DispatchSemaphore(value: 0), writerGate = NSLock()
    var writerParked = false, controlParked = false
    world.post = "sequence"; world.install()
    if firstFull { world.post = "first_full" }
    NG2RuntimeTestHooks.beforeCaptureControlConsume = { capture in
        guard world.locked({ world.stage == 1 }), runtime112State(id)["first_floor_capture_id"]?.intValue == Int(capture) else { return }
        writerGate.lock(); let first = !controlParked; controlParked = true; writerGate.unlock()
        if first { require(controlRelease.wait(timeout: .now() + 30) == .success, "test112_first_floor_control_callback_park_bounded") }
    }
    NG2RuntimeCycleTestHooks.beforeRestartOutcomeWrite = { _ in
        writerGate.lock(); writerParked = true; writerGate.unlock()
        require(release.wait(timeout: .now() + 30) == .success, "test112_old_restart_outcome_writer_park_bounded")
    }
    cycleStart(id)
    pump("test112_first_floor_actual_control_callback_parked", timeout: 30) { writerGate.lock(); defer { writerGate.unlock() }; return controlParked }
    pump("test112_later_unknown_replaces_latest_before_first_floor_control_returns", timeout: 20) {
        world.locked { world.phaseFrames >= 4 }
    }
    let first = runtime112State(id)
    require(first["basis_pending"]?.boolValue == false &&
        (first["first_full_capture_id"]?.intValue ?? 0) > 0 &&
        (firstFull || (first["first_partial_capture_id"]?.intValue ?? 0) > 0),
        "test112_immutable_original_partial_full_slots_before_latest_replacement_and_outcome")
    controlRelease.signal(); NG2RuntimeTestHooks.beforeCaptureControlConsume = nil
    pump("test112_restart_outcome_writer_parked", timeout: 30) { writerGate.lock(); defer { writerGate.unlock() }; return writerParked }
    pump("test112_first_partial_full_slots_survive_later_unknown", timeout: 20) {
        let state = runtime112State(id), count = world.locked { world.phaseFrames }
        return (state["first_full_capture_id"]?.intValue ?? 0) > 0 &&
            (firstFull || (state["first_partial_capture_id"]?.intValue ?? 0) > 0) && count >= 32
    }
    let saved = runtime112State(id), floor = saved["first_floor_capture_id"]!.intValue!
    let partial = saved["first_partial_capture_id"]?.intValue ?? 0, full = saved["first_full_capture_id"]!.intValue!
    NG2Fake.lock.lock(); NG2Fake.captureLimit = NG2Fake.requests; NG2Fake.lock.unlock()
    require(saved["basis_pending"]?.boolValue == false && saved["first_goods_submitted"]?.boolValue == false &&
        saved["epoch_restart_id"]?.intValue == report(id)["last_completed_id"]?.intValue &&
        world.locked { world.postJobs.isEmpty }, "test112_capture_slots_arm_at_actual_ack_before_old_outcome_durable")
    ir110CheckFootprint(id); runtime112RequireBlocked(world, "raw_slots_before_outcome", workers: 0)
    let required = Set([floor, full, partial].filter { $0 > 0 })
    let evidence = runtime.testKeptPixels(id, captureIDs: required.map { UInt64($0) })
    require(evidence?.count == required.count && saved["first_goods_raw_sha256"]?.stringValue == NG2CycleWire.hash(firstFull ? world.full : world.partial),
        "test112_first_original_goods_hash_not_unknown_replacement")
    if deathBeforeCancel {
        world.locked { world.post = "death" }
        NG2Fake.lock.lock(); NG2Fake.captureLimit = nil; NG2Fake.lock.unlock()
        pump("test112_actual_death_before_boundary_data_classification", timeout: 20) { ir110State(id)["kind"]?.stringValue == "death" }
        require(world.locked { world.postJobs.isEmpty } && runtime112State(id)["basis_pending"]?.boolValue == false,
            "test112_actual_death_has_no_uncommitted_budget_data_or_pause_permission")
    }
    if cancelWriter { cancel(id) }
    release.signal(); NG2RuntimeCycleTestHooks.beforeRestartOutcomeWrite = nil
    if cancelWriter {
        NG2Fake.lock.lock(); NG2Fake.captureLimit = nil; NG2Fake.lock.unlock()
        pump("test112_cancel_with_uncommitted_old_outcome_and_raw_slots_drains", timeout: 30) { cycleDrained(id) }
        require(world.locked { world.postJobs.isEmpty && world.pausesAfterRestart == 0 && world.restarts == 1 } &&
            runtime116Children(id).count == 1,
            "test112_cancel_keeps_original_slots_but_no_data_job_pause_or_next_run")
        if deathBeforeCancel {
            let irregular = ir110Record(root, id, "terminal")?["irregular"]?.objectValue ?? [:]
            require(irregular["kind"]?.stringValue == "death" && runtime112State(id)["first_goods_submitted"]?.boolValue == false,
                "test112_death_unsubmitted_partial_full_are_retained_unassessed_never_normal_handoff")
        }
        runtime111Manifest(id, required: required); publishFixtureClaim(id, requiredCaptureIDs: required)
        if partial > 0 { runtime111PersistedPixels(root, capture: UInt64(partial), expected: world.partial) }
        runtime111PersistedPixels(root, capture: UInt64(full), expected: world.full)
        return
    }
    runtime112FinishCandidate(root, world, required: required)
    let submitted = Set((runtime112State(id)["submitted_goods_ids"]?.arrayValue ?? []).compactMap { $0.intValue })
    require(submitted.contains(firstFull ? full : partial) && world.locked { world.postWorkerCaptures.first == UInt64(firstFull ? full : partial) },
        "test112_first_serial_real_data_worker_uses_first_retained_goods_id")
    if !firstFull {
        require(partial < full && submitted.contains(full) &&
            world.locked { world.postWorkerCaptures == [UInt64(partial), UInt64(full)] &&
                world.postWorkerHashes == [NG2CycleWire.hash(world.partial), NG2CycleWire.hash(world.full)] },
            "test112_first_partial_unknown_then_first_full_positive_serial_real_callbacks")
    }
    if partial > 0 { runtime111PersistedPixels(root, capture: UInt64(partial), expected: world.partial) }
    runtime111PersistedPixels(root, capture: UInt64(full), expected: world.full)
}
func testRestartYield112ReturnFence(_ root: URL, producer: Bool, variant: String) {
    runtime112Reset(root); let id = identity(), world = Runtime112World(id), release = DispatchSemaphore(value: 0)
    let parkGate = NSLock(), state = Runtime116State(); var parked = false, parkedJob: UInt64 = 0
    world.post = "full"; world.resultMode = variant; world.install(); runtime116CancelAfterAdmission(id, state)
    let park: (UInt64) -> Void = { job in
        guard world.locked({ world.stage == 1 }) else { return }
        let first = world.locked { world.postJobs.first == job }
        guard first else { return }
        parkGate.lock(); parked = true; parkedJob = job; parkGate.unlock()
        require(release.wait(timeout: .now() + 30) == .success, "test112_actual_return_fence_park_bounded")
    }
    if producer { NG2RuntimeCycleTestHooks.afterClassificationEnqueueBeforeReturn = park }
    else { NG2RuntimeCycleTestHooks.beforeClassificationCommitReturn = park }
    cycleStart(id)
    pump("test112_actual_post_restart_return_closure_parked", timeout: 30) { parkGate.lock(); defer { parkGate.unlock() }; return parked }
    if producer {
        pump("test112_enqueue_producer_park_allows_logical_commit", timeout: 20) {
            cycleCompanion(id)["pending"]?.boolValue == false &&
                (variant == "late_candidate" || runtime112State(id)["C_ready"]?.boolValue == true)
        }
    }
    let snapshot = runtime112State(id)
    parkGate.lock(); let job = parkedJob; parkGate.unlock()
    require(snapshot["drain_token_count"]?.intValue == 1 && cycleCompanion(id)["pending"]?.boolValue == false &&
        cycleCompanion(id)["job_id"]?.intValue == Int(job) && cyclePayload(id)["workers_drained"]?.boolValue == false,
        "test112_logical_false_is_not_actual_" + (producer ? "producer" : "commit") + "_return")
    runtime112RequireBlocked(world, producer ? "producer_return" : "commit_return", workers: 1)
    if variant == "late_candidate" {
        require(cycleCompanion(id)["candidate_latched"]?.boolValue == true && runtime112State(id)["C_invalid"]?.boolValue == true,
            "test112_late_positive_hint_vetoes_even_before_actual_callback_returns")
    }
    if variant == "cancel" {
        cancel(id)
        require(!cycleDrained(id) && runtime.hasLease && world.locked { world.pausesAfterRestart == 0 },
            "test112_cancel_after_logical_clear_keeps_actual_return_lease_and_input_zero")
    }
    release.signal()
    NG2RuntimeCycleTestHooks.afterClassificationEnqueueBeforeReturn = nil
    NG2RuntimeCycleTestHooks.beforeClassificationCommitReturn = nil
    if variant == "cancel" {
        pump("test112_cancel_old_return_tokens_actual_drain", timeout: 30) { cycleDrained(id) }
        require(runtime116Children(id).count == 1 &&
            world.locked { world.pausesAfterRestart == 0 && world.restarts == 1 } &&
            runtime112State(id)["drain_token_count"]?.intValue == 0,
            "test112_canceled_return_cannot_pause_or_begin_the_next_run")
        publishFixtureClaim(id); return
    }
    if variant == "late_candidate" {
        runtime112FinishCandidate(root, world, required: [runtime112State(id)["first_full_capture_id"]!.intValue!]); return
    }
    pump("test112_both_actual_returns_allow_the_next_run", timeout: 30) { cycleDrained(id) }
    runtime112EndsWithNextRun(root, world, state)
}
func testRestartYield112CaptureDrain(_ root: URL, boundary: String) {
    runtime112Reset(root); let id = identity(), world = Runtime112World(id), next = Runtime116State()
    let writerRelease = DispatchSemaphore(value: 0), frameRelease = DispatchSemaphore(value: 0), gate = NSLock()
    let writerReady = DispatchSemaphore(value: 0)
    var writer = false, frame = false, admissionWaited = false, parkedID: UInt64 = 0
    let staleEmpty = boundary == "stale_empty"
    world.post = staleEmpty ? "empty" : "late"; world.install(); runtime116CancelAfterAdmission(id, next)
    NG2RuntimeCycleTestHooks.beforeRestartOutcomeWrite = { _ in
        gate.lock(); writer = true; gate.unlock(); writerReady.signal()
        require(writerRelease.wait(timeout: .now() + 30) == .success, "test112_capture_drain_outcome_writer_bounded")
    }
    NG2RuntimeTestHooks.beforeCaptureAdmission = {
        test060_revalidationCaptureBoundary()
        let afterFloor = world.locked { world.stage == 1 && world.phaseFrames >= 1 }
        gate.lock(); let wait = afterFloor && !admissionWaited
        if wait { admissionWaited = true }; gate.unlock()
        if wait { require(writerReady.wait(timeout: .now() + 30) == .success, "test112_first_goods_capture_waits_for_actual_outcome_writer_park") }
    }
    let park: (UInt64) -> Void = { capture in
        guard world.locked({ world.stage == 1 && world.phaseFrames >= 1 }) else { return }
        gate.lock(); let should = writer && !frame
        if should { frame = true; parkedID = capture }; gate.unlock()
        if should { require(frameRelease.wait(timeout: .now() + 30) == .success, "test112_actual_capture_pipeline_boundary_park_bounded") }
    }
    switch boundary {
    case "capture", "stale_empty": NG2RuntimeTestHooks.afterCaptureBackendReply = park
    case "decode": NG2RuntimeTestHooks.beforeCaptureDecode = park
    case "analysis": NG2RuntimeTestHooks.beforeAnalysisFrameCommit = { capture, _, _, _, _ in park(capture) }
    case "control": NG2RuntimeTestHooks.beforeCaptureControlConsume = park
    default: require(false, "test112_unknown_pipeline_boundary")
    }
    cycleStart(id)
    pump("test112_actual_" + boundary + "_pipeline_parked_after_new_floor", timeout: 30) { gate.lock(); defer { gate.unlock() }; return frame }
    writerRelease.signal(); NG2RuntimeCycleTestHooks.beforeRestartOutcomeWrite = nil
    // Analysis/control hooks run on the serial control queue: their real
    // callback itself blocks C service, which is a stronger precondition than
    // observing a stale ready projection from another queue.
    if boundary == "capture" || boundary == "decode" || staleEmpty {
        pump("test112_C_ready_while_" + boundary + "_lease_alive", timeout: 20) { runtime112State(id)["C_ready"]?.boolValue == true }
    }
    gate.lock(); let capture = parkedID; gate.unlock()
    let leases = runtime.testRetainedIDs(id)?["capture_pipeline"] ?? []
    require(leases.contains(capture) || (runtime112State(id)["capture_control_token_count"]?.intValue ?? 0) > 0,
        "test112_" + boundary + "_actual_pipeline_lease_retained")
    if staleEmpty {
        // FRESH is3s and the immutable restart parent is4s. This admitted
        // empty frame may expire, but cannot renew the old UI source. The
        // Runtime must unpause bounded capture, then use a genuinely fresh
        // frame inside the same original parent; no goods deadline changes.
        NG2Fake.advance(3_100_000_000)
        pump("test112_expired_ui_source_reopens_only_capture_within_parent", timeout: 20) {
            runtime112State(id)["C_ready"]?.boolValue == false && runtime112State(id)["capture_paused"]?.boolValue == false
        }
        runtime112RequireBlocked(world, "stale_empty_source")
        frameRelease.signal(); NG2RuntimeTestHooks.afterCaptureBackendReply = nil
        pump("test112_fresh_empty_source_reacquired_then_yield_drains", timeout: 30) { cycleDrained(id) }
        let source = (storedController(id)["continuous_campaign"]?.objectValue ?? [:])["source_capture_id"]?.intValue ?? 0
        require(source > Int(capture) && world.locked { world.postJobs.isEmpty },
            "test112_stale_ui_never_reused_fresh_same_parent_floor_allows_the_next_run")
        runtime112EndsWithNextRun(root, world, next); return
    }
    runtime112RequireBlocked(world, "capture_" + boundary)
    frameRelease.signal()
    NG2RuntimeTestHooks.afterCaptureBackendReply = nil; NG2RuntimeTestHooks.beforeCaptureDecode = nil
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = nil; NG2RuntimeTestHooks.beforeCaptureControlConsume = nil
    runtime112FinishCandidate(root, world, required: [Int(capture)])
    require(world.locked { world.postWorkerCaptures.contains(capture) }, "test112_" + boundary + "_late_first_goods_actual_worker_veto")
}
func testRuntime113TerminalStatus(_ root: URL) {
    runtime112Reset(root)
    let id = identity(), world = Runtime112World(id), state = Runtime116State()
    let gate = NSLock(), writerRelease = DispatchSemaphore(value: 0)
    var writerParked = false
    world.install(); runtime116CancelAfterAdmission(id, state)
    // The real terminal persistence worker holds its actual file-sync lease.
    // This does not alter a status/result, controller clock, or game response.
    NG2CycleSpoolTestHooks.beforeBoundary = { boundary in
        guard boundary == "file_sync", cyclePayload(id)["terminal"]?.boolValue == true else { return true }
        gate.lock()
        let first = !writerParked
        if first { writerParked = true }
        gate.unlock()
        if first {
            require(writerRelease.wait(timeout: .now() + 30) == .success,
                "test113_actual_terminal_writer_park_is_bounded")
        }
        return true
    }
    defer { NG2CycleSpoolTestHooks.beforeBoundary = nil; writerRelease.signal() }
    cycleStart(id)
    pump("test113_real_terminal_file_sync_lease_parked", timeout: 45) {
        gate.lock(); defer { gate.unlock() }; return writerParked
    }
    let during = cyclePayload(id)
    require(during["state"]?.stringValue == "draining" &&
        during["terminal"]?.boolValue == true && during["workers_drained"]?.boolValue == false &&
        runtime.hasLease && !cycleDrained(id),
        "test113_public_terminal_draining_is_real_pending_persistence_not_a_final_collection")
    let before = NG2Fake.countTouches()
    let denied = call("necro_native_start", identity())
    require(denied.1?.code == -32095 && NG2Fake.countTouches() == before,
        "test113_draining_cannot_start_another_uuid_or_emit_ui")
    require(irregular(id, "manifest").1 != nil,
        "test113_draining_cannot_export_before_actual_writer_return")
    writerRelease.signal()
    pump("test113_terminal_writer_returns_before_public_stopped", timeout: 45) { cycleDrained(id) }
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    let final = cyclePayload(id)
    require(final["state"]?.stringValue == "stopped" &&
        final["terminal"]?.boolValue == true && final["workers_drained"]?.boolValue == true &&
        final["input_state"]?.intValue == 0 && final["native_inflight"]?.boolValue == false &&
        final["ui_frozen"]?.boolValue == false,
        "test113_public_stopped_requires_actual_drain_and_known_input")
    runtime112EndsWithNextRun(root, world, state)
}
// The C wrapper returns the real begin result unchanged. Its callback models
// time spent by C; it neither edits C state nor adds a call site to Runtime.
// This lets the exact before-Runtime bytes exercise the same assertion.
final class Runtime115BeginClock {
    let gate = NSLock(), run: String, variant: String
    var command: UInt64 = 0, notBefore: UInt64 = 0, deadline: UInt64 = 0, queryStart: UInt64 = 0
    var queries = [UInt64: UInt64]()
    var before: UInt64 = 0, after: UInt64 = 0, calls = 0, returned = false
    var cancelQueued = false, cancelCompleted = false
    init(_ run: String, _ variant: String) { self.run = run; self.variant = variant }
    func locked<T>(_ body: () -> T) -> T { gate.lock(); defer { gate.unlock() }; return body() }
    func advanceAfterBegin(_ id: UInt64, _ now: UInt64, _ result: Int32) {
        guard locked({ id == command && command != 0 }) else { return }
        require(result == 1 && Thread.isMainThread, "test115_clock_wrapper_follows_actual_successful_begin_on_main")
        let bound = locked { deadline }, query = locked { queryStart }
        let at: UInt64
        switch variant {
        case "late", "late_cancel": at = bound+1
        case "equal": at = bound
        case "authority": at = max(bound+1, query+1_000_000_001)
        default: at = bound-1
        }
        let actual = NG2Fake.virtualClock()
        require(actual == now && actual <= at, "test115_clock_advance_is_after_normal_begin_without_moving_original_ticket")
        NG2Fake.advance(at-actual)
        if variant == "owner" {
            RemoteSession.shared.paused = true
        } else if variant == "locked" { LockStateMonitor.monitor.isLocked = true }
        locked { before = now; after = at; calls += 1 }
        if variant == "late_cancel" {
            let attempted = DispatchSemaphore(value: 0)
            locked { cancelQueued = true }
            DispatchQueue.global().async {
                attempted.signal()
                cancel(self.run)
                self.locked { self.cancelCompleted = true }
            }
            require(attempted.wait(timeout: .now()+2) == .success,
                "test115_cancel_request_started_while_begin_return_gate_is_owned")
        }
    }
}
func runtime115BeginClockReturned(_ context: UnsafeMutableRawPointer?, _ command: UInt64,
    _ now: UInt64, _ result: Int32) {
    guard let context else { return }
    Unmanaged<Runtime115BeginClock>.fromOpaque(context).takeUnretainedValue().advanceAfterBegin(command, now, result)
}
func testRuntime115PostBeginVariant(_ root: URL, variant: String) {
    runtime112Reset(root)
    NG2RuntimeCycleTestHooks.rgba = nil
    NG2Fake.lock.lock(); NG2Fake.walkGoodsEnabled = false; NG2Fake.lock.unlock()
    let id = identity(), state = Runtime115BeginClock(id, variant)
    alignInitialFixtureMove(id)
    ng2_fixture_begin_install(runtime115BeginClockReturned, Unmanaged.passUnretained(state).toOpaque())
    defer { ng2_fixture_begin_install(nil, nil) }
    NG2Fake.lock.lock()
    NG2Fake.beforeForegroundQuery = {
        let command = UInt64(report(id)["current_command_id"]?.intValue ?? 0)
        state.locked { state.queries[command] = NG2Fake.virtualClock() }
    }
    NG2Fake.lock.unlock()
    NG2RuntimeTestHooks.scheduleTicket = { command, callback in
        let snapshot = report(id), events = (snapshot["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        guard let ticket = events.first(where: { $0["id"]?.intValue == Int(command) }),
              ticket["kind"]?.intValue == 4 else { return false }
        require(state.locked({ state.command == 0 }), "test115_post_begin_fixture_never_schedules_a_second_move")
        // The first MOVE intentionally has preparation epoch0, so Runtime
        // owns a local returned authority without a reusable cached lease.
        // Observe the actual foreground query instead of inventing a cache.
        let queried = state.locked { state.queries[command] ?? 0 }
        require(queried > 0, "test115_post_begin_original_actual_authority_sample_exists")
        state.locked {
            state.command = command; state.notBefore = UInt64(ticket["not_before_ns"]!.intValue!)
            state.deadline = UInt64(ticket["deadline_ns"]!.intValue!); state.queryStart = queried
        }
        NG2Fake.holdTicket(command, callback)
        NG2Fake.lock.lock(); NG2Fake.captureLimit = NG2Fake.requests; NG2Fake.lock.unlock()
        return true
    }
    NG2RuntimeTestHooks.afterTicketReturned = { command in
        if state.locked({ command == state.command }) {
            state.locked { state.returned = true }
            cancel(id)
            NG2Fake.lock.lock(); NG2Fake.captureLimit = nil; NG2Fake.lock.unlock()
        }
    }
    cycleStart(id); diagnoseFixture(id)
    pump("test115_post_begin_first_owned_floor_ticket", timeout: 30) {
        state.locked({ state.command != 0 }) || report(id)["terminal"]?.intValue == 1
    }
    let selected = state.locked { state.command }, before = report(id)
    require(selected != 0 && before["inputs"]?.intValue == 0 && before["moves"]?.intValue == 0,
        "test115_post_begin_ticket_has_no_previous_input_or_move")
    NG2RuntimeTestHooks.beforeMainAuthority = {
        admitFirstFixtureMove(id, expectedID: selected, afterAlignment: { _ in
            NG2Fake.lock.lock(); NG2Fake.captureLimit = NG2Fake.requests; NG2Fake.lock.unlock()
        })
    }
    NG2Fake.releaseTicket(selected)
    pump("test115_post_begin_actual_selected_callback_and_workers_drain", timeout: 30) {
        state.locked({ state.returned }) && drained(id)
    }
    if variant == "late_cancel" {
        pump("test115_post_begin_queued_cancel_actually_returns") { state.locked { state.cancelCompleted } }
    }
    // Restoring the fake external environment is only for reading/exporting
    // this already-drained run. It cannot grant a new command or owner epoch.
    RemoteSession.shared.paused = false
    LockStateMonitor.monitor.isLocked = false
    let snapshot = report(id)
    let events = (snapshot["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    let moves = events.filter { $0["kind"]?.intValue == 4 }
    guard let event = moves.first(where: { $0["id"]?.intValue == Int(selected) }) else {
        require(false, "test115_post_begin_actual_event_is_retained_in_results"); return
    }
    let source = event["source_capture_id"]?.intValue ?? 0
    let exported = recordedIDs(id)
    let sent = variant == "within" || variant == "equal"
    // The C core granted the begin in time; the clock passed the deadline after it.
    if variant == "late" {
        require(NG2Fake.paths().isEmpty && snapshot["inputs"]?.intValue == 0 &&
            event["outcome"]?.intValue == 3 && (event["begin_ns"]?.intValue ?? 0) > 0,
            "test115_post_begin_deadline_crossing_never_calls_gesture")
    }
    require(state.locked({ state.calls == 1 && state.before >= state.notBefore && state.before <= state.deadline }) &&
        moves.count == 1 && (event["begin_ns"]?.intValue ?? 0) == Int(state.locked { state.before }) &&
        (event["end_ns"]?.intValue ?? 0) >= Int(state.locked { state.after }) &&
        snapshot["input_state"]?.intValue != 4 && snapshot["moves"]?.intValue == 0 &&
        NG2Fake.paths().count == (sent ? 1 : 0) && snapshot["inputs"]?.intValue == (sent ? 1 : 0) &&
        event["outcome"]?.intValue == (sent ? 2 : 3) && exported.contains(source),
        "test115_post_begin_real_event_credit_gesture_and_export_match_known_send_state")
    if variant == "late_cancel" {
        require(state.locked({ state.cancelQueued && state.cancelCompleted }) &&
            event["outcome"]?.intValue == 3 && snapshot["inputs"]?.intValue == 0,
            "test115_post_begin_known_no_send_settles_before_queued_cancel_can_make_unknown")
    }
    fixtureFailureSnapshot = nil
}
func runtime116Payload(_ id: String, keepalive: Bool = true) -> [String: JSONValue] {
    campaignStatus(id, keepalive: keepalive).0?["payload"]?.objectValue ?? [:]
}
func runtime116Children(_ id: String) -> [[String: JSONValue]] {
    (runtime116Payload(id, keepalive: false)["children"]?.arrayValue ?? []).compactMap { $0.objectValue }
}
func runtime116Drained(_ id: String) -> Bool {
    let value = runtime116Payload(id, keepalive: false)
    return value["terminal"]?.boolValue == true && value["workers_drained"]?.boolValue == true
}
func runtime116Reset(_ root: URL) {
    runtime112Reset(root)
    NG2RuntimeContinuousTestHooks.rootDurationNS = nil
    NG2RuntimeContinuousTestHooks.failCoreCreation = false
    NG2RuntimeContinuousTestHooks.afterPersistenceEnqueueBeforeReturn = nil
    NG2RuntimeContinuousTestHooks.beforePersistenceCommitReturn = nil
    NG2RuntimeContinuousTestHooks.afterSealEnqueueBeforeReturn = nil
    NG2RuntimeContinuousTestHooks.beforeSealCommitReturn = nil
    NG2RuntimeContinuousTestHooks.afterCaptureThreadEnqueueBeforeReturn = nil
    NG2RuntimeContinuousTestHooks.beforeSuccessorCommit = nil
    NG2RuntimeContinuousTestHooks.afterChildAdmitted = nil
    NG2RuntimeContinuousTestHooks.beforeBootstrapAdmission = nil
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
}
func runtime116Heartbeat(_ id: String) {
    let prior = NG2RuntimeTestHooks.beforeControlTick
    NG2RuntimeTestHooks.beforeControlTick = {
        _ = campaignStatus(id)
        prior?()
    }
}
func runtime116LiveExportBlocked(_ id: String) {
    require(irregular(id, "manifest").1?.code == -32094, "test116_live_root_and_child_heavy_export_cannot_clone_input_lease")
}
func runtime116RawHashes(_ root: URL, _ id: String) -> [String: String] {
    let folder = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(id)
    guard let files = try? FileManager.default.contentsOfDirectory(at: folder,
            includingPropertiesForKeys: [.isRegularFileKey]) else { return [:] }
    var result = [String: String]()
    for file in files where file.lastPathComponent.hasSuffix(".rgba") {
        guard let raw = try? Data(contentsOf: file) else {
            require(false, "test116_saved_original_rgba_is_readable"); return [:]
        }
        result[file.lastPathComponent] = NG2CycleWire.hash(raw)
    }
    return result
}
struct Runtime116PreparedExport {
    let manifest: [String: JSONValue], status: [String: JSONValue], bytes: Data
}
func runtime116PrepareSyntheticExport(_ id: String) -> Runtime116PreparedExport? {
    guard let manifest = irregular(id, "manifest").0?["payload"]?.objectValue,
          let text = manifest["manifest_json"]?.stringValue, let bytes = text.data(using: .utf8),
          let value = try? JSONDecoder().decode([String: JSONValue].self, from: bytes),
          let exportID = manifest["export_id"]?.stringValue else {
        require(false, "cycle094_exact_manifest_parse"); return nil
    }
    let status = cyclePayload(id)
    require(NG2CycleWire.hash(bytes) == manifest["manifest_sha256"]?.stringValue &&
        value["terminal"]?.boolValue == true && value["workers_drained"]?.boolValue == true &&
        status["terminal"]?.boolValue == true && status["workers_drained"]?.boolValue == true,
        "cycle094_frozen_manifest_identity")
    var records = [String: JSONValue](), seen = Set<Int>()
    for row in value["records"]?.arrayValue ?? [] {
        guard let ref = row.objectValue, let sequence = ref["sequence"]?.intValue,
              let count = ref["bytes"]?.intValue, count > 0, count <= 2*1024*1024,
              let hash = ref["sha256"]?.stringValue, seen.insert(sequence).inserted else {
            require(false, "test116_prepublication_record_inventory_is_exact_and_bounded"); return nil
        }
        var data = Data()
        while data.count < count {
            let offset = data.count
            var page: [String: JSONValue]?
            pump("test116_prepublication_record_page_ready", timeout: 30) {
                let reply = irregular(id, "record", ["export_id": .string(exportID),
                    "sequence": .int(sequence), "offset": .int(offset)])
                if let error = reply.1 { require(error.code == -32094, "test116_record_only_pending_is_retried") }
                page = reply.0?["payload"]?.objectValue
                return page != nil
            }
            guard let page, let encoded = page["data_base64"]?.stringValue,
                  let part = Data(base64Encoded: encoded) else {
                require(false, "test116_record_page_contains_actual_bytes"); return nil
            }
            require(page["export_id"]?.stringValue == exportID && page["sequence"]?.intValue == sequence &&
                page["offset"]?.intValue == offset && page["total_bytes"]?.intValue == count &&
                page["sha256"]?.stringValue == hash && part.count == min(NG2CycleWire.chunkBytes,count-offset) &&
                page["next_offset"]?.intValue == offset+part.count &&
                page["eof"]?.boolValue == (offset+part.count == count),
                "test116_every_record_page_has_exact_child_offset_hash_and_eof")
            data.append(part)
        }
        require(data.count == count && NG2CycleWire.hash(data) == hash,
            "test116_prepublication_all_record_bytes_match_frozen_manifest")
        records[String(sequence)] = .string(data.base64EncodedString())
    }
    require(!records.isEmpty, "test116_prepublication_records_include_real_session_and_terminal_chain")
    return Runtime116PreparedExport(manifest: manifest, status: status, bytes: bytes)
}
func runtime116PublishFixtureClaim(_ id: String, manifest: [String: JSONValue], retired: Bool) -> [String: JSONValue] {
    // The TEST094 frozen-manifest/ACK assertions are retained in this explicit
    // order. The original helpers remain unchanged for their historical scope.
    // Current callbacks retire heavy noncurrent exports as soon as ACK wins.
    guard let exportID = manifest["export_id"]?.stringValue,
          let manifestSHA = manifest["manifest_sha256"]?.stringValue else {
        require(false, "test116_publication_uses_prepared_exact_child_manifest"); return [:]
    }
    let claim = String(repeating: "a", count: 64) // Explicit simulated client receipt, as in TEST094.
    let request: [String: JSONValue] = ["export_id": .string(exportID),
        "manifest_sha256": .string(manifestSHA), "archive_sha256": .string(claim)]
    var attempts = 0, accepted = 0, pendingAfterAccepted = 0
    var firstAccepted: [String: JSONValue]?
    pump("cycle094_publication_ack", timeout: 30) {
        let reply = irregular(id, "published", request)
        let payload = reply.0?["payload"]?.objectValue
        attempts += 1
        if payload?["accepted"]?.boolValue == true {
            accepted += 1
            if firstAccepted == nil { firstAccepted = payload }
            require(payload == firstAccepted, "test116_repeated_publication_ack_has_identical_receipt")
        } else if firstAccepted != nil { pendingAfterAccepted += 1 }
        if let error = reply.1 { require(error.code == -32094, "cycle094_receipt_only_pending_is_retried") }
        return payload?["accepted"]?.boolValue == true
    }
    require(accepted >= 2 && pendingAfterAccepted == 0 &&
        firstAccepted?["export_id"] == request["export_id"] &&
        firstAccepted?["manifest_sha256"] == request["manifest_sha256"] &&
        firstAccepted?["archive_sha256"] == request["archive_sha256"] &&
        firstAccepted?["receipt_sha256"]?.stringValue?.count == 64,
        "test116_successful_publication_is_immediately_idempotent_after_cache_retirement")
    let touches = NG2Fake.countTouches(), activations = NG2Fake.countActivations()
    if retired {
        for key in ["export_id", "manifest_sha256", "archive_sha256"] {
            var conflicting = request
            let original = request[key]!.stringValue!
            conflicting[key] = .string((original.first == "a" ? "b" : "a") + String(original.dropFirst()))
            let rejected = irregular(id, "published", conflicting)
            require(rejected.0 == nil && rejected.1?.code == -32602,
                "test116_retired_receipt_rejects_each_different_publication_identity")
        }
    }
    for _ in 0..<2 {
        let duplicate = irregular(id, "published", request)
        require(duplicate.1 == nil && duplicate.0?["payload"]?.objectValue == firstAccepted,
            "test116_same_child_same_publication_retransmit_preserves_ack_and_receipt")
    }
    require(NG2Fake.countTouches() == touches && NG2Fake.countActivations() == activations,
        "test116_receipt_only_retransmits_cannot_reactivate_or_issue_input")
    return firstAccepted ?? [:]
}
func runtime116ExportAll(_ root: URL, _ id: String, normal: Bool = true) {
    require(runtime116Drained(id) && !runtime.hasLease, "test116_full_campaign_actually_drained_before_export")
    require(campaignStatus(id, keepalive: false).1 == nil, "test116_stopped_root_still_answers_its_status")
    let children = runtime116Children(id)
    require(!children.isEmpty && children.count <= 16, "test116_all_child_ids_retained_for_export")
    for (index, child) in children.enumerated() {
        guard let childID = child["run_id"]?.stringValue else {
            require(false, "test116_export_child_uuid_present"); return
        }
        require(child["index"]?.intValue == index &&
            child["predecessor_id"] == (index == 0 ? .null : children[index-1]["run_id"]),
            "test116_root_child_predecessor_order_is_not_reconstructed_from_latest_only")
        let saved = runtime116RawHashes(root, childID)
        runtime111Manifest(childID, required: [])
        for (name, hash) in saved {
            let folder = root.appendingPathComponent("NGG2Cycles").appendingPathComponent(childID)
            let suffix = String(name.dropFirst("frame-".count).dropLast(".rgba".count))
            let png = folder.appendingPathComponent("png-"+suffix+".png")
            let raw = try? Data(contentsOf: folder.appendingPathComponent(name))
            let encoded = try? Data(contentsOf: png)
            require(raw.map(NG2CycleWire.hash) == hash &&
                encoded.flatMap(NG2Raster.decode).map(NG2CycleWire.hash) == hash,
                "test116_each_child_original_rgba_and_normal_png_have_exact_same_hash")
        }
        if normal { require(child["escrow_sealed"]?.boolValue == true,
            "test116_normal_child_has_durable_escrow_not_only_ram") }
        guard let prepared = runtime116PrepareSyntheticExport(childID) else { return }
        _ = runtime116PublishFixtureClaim(childID, manifest: prepared.manifest,
            retired: index+1 < children.count)
    }
}
final class Runtime116State {
    let gate = NSLock()
    var child = "", admitted = 0, rootRaw = [String: String](), uiAfterRestart = 0
    func locked<T>(_ body: () -> T) -> T { gate.lock(); defer { gate.unlock() }; return body() }
}
final class Runtime116Park {
    let gate = NSLock(), release = DispatchSemaphore(value: 0)
    var entered = false
    func isEntered() -> Bool { gate.lock(); defer { gate.unlock() }; return entered }
    func wait(_ name: String) {
        gate.lock(); let first = !entered; if first { entered = true }; gate.unlock()
        if first { require(release.wait(timeout: .now()+40) == .success, "test116_bounded_actual_return_park_"+name) }
    }
}
func runtime116AssertHeld(_ id: String, _ label: String) {
    let payload = runtime116Payload(id)
    require(runtime.hasLease && payload["workers_drained"]?.boolValue == false &&
        runtime116Children(id).count == 1,
        "test116_"+label+"_real_return_pending_keeps_root_lease_and_no_successor")
    runtime116LiveExportBlocked(id)
}
func runtime116InstallFaultWorld(_ id: String) -> Runtime112World {
    let world = Runtime112World(id); world.install(); runtime116Heartbeat(id)
    return world
}
func runtime116CancelAfterAdmission(_ id: String, _ state: Runtime116State) {
    NG2RuntimeContinuousTestHooks.afterChildAdmitted = { rootID, oldID, childID, index in
        require(rootID == id && oldID == id && index == 1, "test116_only_next_fresh_uuid_admitted")
        state.locked { state.child = childID; state.admitted += 1 }
        cancel(rootID)
    }
}
func testRuntime116NewMode(_ root: URL) {
    runtime116Reset(root); let id = identity()
    cycleStart(id)
    require(runtime116Payload(id)["root_id"]?.stringValue == id,
        "test116_root_status_binds_same_native_campaign_identity")
    runtime116LiveExportBlocked(id)
    cancel(id); NG2Fake.release()
    pump("test116_new_mode_cancel_returns_all_real_callbacks", timeout: 40) { runtime116Drained(id) }
    require(runtime116Children(id).count == 1 && NG2Fake.paths().isEmpty,
        "test116_admission_alone_cannot_move_or_create_a_successor")
}
/// The campaign is over: its number and its children's are not played again.
func runtime116CheckHistory(_ id: String, _ child: String) {
    let touches = NG2Fake.countTouches(), activations = NG2Fake.countActivations()
    let another = identity()
    require(call("necro_native_start", another).1 == nil, "test116_a_new_campaign_follows_a_published_one")
    pump("test116_an_ended_campaign_is_not_kept_in_memory") { runtime.testRetainedIDs(child) == nil }
    require(call("necro_native_start", child).1?.code == -32095, "test116_an_archived_child_is_not_started")
    let same = call("necro_native_start", id)
    require(same.1 == nil && same.0?["run_id"]?.stringValue == id && same.0?["state"]?.stringValue == "stopped",
        "test116_the_start_of_an_ended_campaign_only_reads_its_state")
    cancel(another)
    pump("test116_the_other_campaign_drained", timeout: 20) { drained(another) }
    let archivedRoot = runtime116Payload(id, keepalive: false)
    require(NG2Fake.countTouches() == touches && NG2Fake.countActivations() == activations &&
        runtime116Children(id).count == 2 && archivedRoot["active_run_id"]?.stringValue == child &&
        archivedRoot["terminal"]?.boolValue == true && archivedRoot["workers_drained"]?.boolValue == true,
        "test116_rejected_history_never_changes_ui_children_or_final_active_identity")
}
func testRuntime116Candidate(_ root: URL, late: Bool) {
    runtime116Reset(root); let id = identity(), world = runtime116InstallFaultWorld(id)
    let previous = NG2RuntimeCycleTestHooks.classificationResult
    NG2RuntimeCycleTestHooks.classificationResult = { mode, scene, result in
        previous?(mode, scene, &result)
        ng2_fixture_cycle_result(scene, result.started_ns, NG2Runtime.now(), 1, &result)
        if late { NG2Fake.advance(101_000_001); result.status = UInt32(NG2_RING_DEADLINE) }
    }
    cycleStart(id)
    pump("test116_known_candidate_or_late_positive_stops_campaign", timeout: 40) { runtime116Drained(id) }
    require(world.locked({ world.restarts == 0 }) && runtime116Children(id).count == 1 &&
        NG2Fake.countActivations() == 1 && ["candidate", "target"].contains(runtime116Payload(id)["stop_reason"]?.stringValue ?? ""),
        "test116_positive_hint_even_after_worker_deadline_cannot_start_another_uuid_or_restart")
    runtime116ExportAll(root, id)
}
func testRuntime116ReturnPark(_ root: URL, kind: String) {
    runtime116Reset(root); let id = identity(), world = runtime116InstallFaultWorld(id)
    let park = Runtime116Park(), state = Runtime116State()
    runtime116CancelAfterAdmission(id, state)
    switch kind {
    case "producer": NG2RuntimeCycleTestHooks.afterClassificationEnqueueBeforeReturn = { _ in park.wait(kind) }
    case "classification_commit": NG2RuntimeCycleTestHooks.beforeClassificationCommitReturn = { _ in park.wait(kind) }
    case "capture_decode": NG2RuntimeTestHooks.beforeCaptureDecode = { _ in
        if world.locked({ world.stage > 0 }) { park.wait(kind) }
    }
    case "capture_control": NG2RuntimeTestHooks.beforeCaptureControlConsume = { _ in
        if world.locked({ world.stage > 0 }) { park.wait(kind) }
    }
    case "capture_thread_return": NG2RuntimeContinuousTestHooks.afterCaptureThreadEnqueueBeforeReturn = { run in
        if run == id { park.wait(kind) }
    }
    case "seal_producer": NG2RuntimeContinuousTestHooks.afterSealEnqueueBeforeReturn = { _ in park.wait(kind) }
    case "seal_commit": NG2RuntimeContinuousTestHooks.beforeSealCommitReturn = { _ in park.wait(kind) }
    default:
        let pieces = kind.split(separator: ":").map(String.init)
        require(pieces.count == 2, "test116_known_persistence_park_kind")
        if pieces[0] == "writer" {
            NG2RuntimeContinuousTestHooks.afterPersistenceEnqueueBeforeReturn = { run, phase in
                if run == id && phase == pieces[1] { park.wait(kind) }
            }
        } else {
            require(pieces[0] == "commit", "test116_known_persistence_commit_park_kind")
            NG2RuntimeContinuousTestHooks.beforePersistenceCommitReturn = { run, phase in
                if run == id && phase == pieces[1] { park.wait(kind) }
            }
        }
    }
    cycleStart(id)
    pump("test116_selected_actual_return_park_entered_"+kind, timeout: 40) { park.isEntered() || runtime116Drained(id) }
    require(park.isEntered(), "test116_expected_return_boundary_is_really_executed_"+kind)
    runtime116AssertHeld(id, kind)
    if kind == "capture_thread_return" {
        require(ir110Record(root, id, "terminal") == nil,
            "test116_capture_done_flag_and_enqueued_callback_do_not_replace_thread_return_before_terminal_record")
    }
    let paths = NG2Fake.paths().count, taps = NG2Fake.taps().count
    RunLoop.current.run(until: Date().addingTimeInterval(0.03))
    runtime116AssertHeld(id, kind)
    // A durably committed result may finish the OLD child's known PAUSE/RS.
    // Actual-return fences prohibit a successor and lease release, rather
    // than invalidating already committed old-child input authority.
    if kind.hasPrefix("seal_") || kind.hasPrefix("capture_") || kind.hasSuffix(":outcome") || kind.hasSuffix(":terminal") {
        require(NG2Fake.paths().count == paths && NG2Fake.taps().count == taps,
            "test116_post_restart_or_terminal_return_cannot_issue_later_input_"+kind)
    }
    park.release.signal()
    pump("test116_released_return_all_callbacks_settle_"+kind, timeout: 50) { runtime116Drained(id) }
    require(state.locked({ state.admitted == 1 }), "test116_only_one_successor_after_real_return_"+kind)
    runtime116ExportAll(root, id)
}
func testRuntime116SwapCancellation(_ root: URL, after: Bool) {
    runtime116Reset(root); let id = identity(), _ = runtime116InstallFaultWorld(id), state = Runtime116State()
    var swaps = 0, countAtGate = 0
    let noticeGate = NSLock(); var notices = [String: Int]()
    NG2RuntimeCycleTestHooks.afterNotification = { child in
        noticeGate.lock(); notices[child, default: 0] += 1; noticeGate.unlock()
    }
    if after {
        NG2RuntimeContinuousTestHooks.afterChildAdmitted = { rootID, _, childID, index in
            require(rootID == id && index == 1, "test116_active_child_cancel_targets_only_new_uuid")
            state.locked { state.child = childID; state.admitted += 1 }
            countAtGate = NG2Fake.countTouches()
            cancel(childID)
        }
    } else {
        NG2RuntimeContinuousTestHooks.beforeSuccessorCommit = { rootID, oldID, childID in
            require(rootID == id && oldID == id && childID != id, "test116_cancel_gate_has_prepared_fresh_uuid")
            swaps += 1; countAtGate = NG2Fake.countTouches()
            cancel(rootID)
        }
        NG2RuntimeContinuousTestHooks.afterChildAdmitted = { _, _, _, _ in state.locked { state.admitted += 1 } }
    }
    cycleStart(id)
    pump("test116_swap_cancel_real_queues_drain", timeout: 50) { runtime116Drained(id) }
    require(NG2Fake.countTouches() == countAtGate && NG2Fake.countActivations() == 1 &&
        state.locked({ state.admitted == (after ? 1 : 0) }) && (after || swaps == 1),
        "test116_cancel_linearizes_before_or_after_exchange_without_new_child_ui")
    if !after {
        let children = runtime116Children(id)
        require(children.count == 2 && children[0]["escrow_sealed"]?.boolValue == true &&
            children[1]["state"]?.stringValue == "stopped" && children[1]["escrow_sealed"]?.boolValue == false,
            "test116_prepared_orphan_stays_indexed_as_diagnostic_not_gameplay_or_complete")
        let orphan = children[1]["run_id"]!.stringValue!
        noticeGate.lock(); let count = notices.count; noticeGate.unlock()
        require(count == 0, "test116_only_a_find_is_said_by_a_run_itself")
        var manifest: [String: JSONValue]?
        pump("test116_prepared_orphan_readonly_diagnostic_export", timeout: 30) {
            if let text = irregular(orphan, "manifest").0?["payload"]?.objectValue?["manifest_json"]?.stringValue,
               let bytes = text.data(using: .utf8) { manifest = try? JSONDecoder().decode([String: JSONValue].self, from: bytes) }
            return manifest != nil
        }
        require(manifest?["complete"]?.boolValue == false && manifest?["input_state"]?.intValue == 4,
            "test116_orphan_has_no_manufactured_terminal_or_known_input_proof")
    }
}
func testRuntime116Bootstrap(_ root: URL, deadline: Bool) {
    runtime116Reset(root); let id = identity(), park = Runtime116Park()
    if deadline { NG2RuntimeContinuousTestHooks.rootDurationNS = 1_000_000 }
    NG2RuntimeContinuousTestHooks.beforeBootstrapAdmission = { runID, index in
        require(runID == id && index == 0, "test116_only_initial_bootstrap_selected")
        DispatchQueue.global().async {
            require(runtime.hasLease && NG2Fake.countActivations() == 0 && NG2Fake.countTouches() == 0,
                "test116_root_bootstrap_before_admission_has_no_ui_and_keeps_lease")
            if deadline {
                let bound = UInt64(runtime116Payload(id, keepalive: false)["deadline_ns"]!.intValue!)
                let now = NG2Fake.virtualClock(); if now < bound { NG2Fake.advance(bound-now) }
            } else { cancel(id) }
            park.release.signal()
        }
        park.wait(deadline ? "bootstrap_deadline" : "bootstrap_cancel")
    }
    cycleStart(id)
    pump("test116_bootstrap_cancel_or_deadline_actually_drained", timeout: 40) { runtime116Drained(id) }
    require(park.isEntered() && NG2Fake.countActivations() == 0 && NG2Fake.countTouches() == 0 &&
        runtime116Children(id).count == 1,
        "test116_root_cancel_or_deadline_while_main_parked_prevents_game_activation_and_all_ui")
}
func testRuntime116QualifiedCancel(_ root: URL) {
    runtime116Reset(root); let id = identity(), _ = runtime116InstallFaultWorld(id)
    let park = Runtime116Park(), state = Runtime116State()
    NG2RuntimeContinuousTestHooks.afterSealEnqueueBeforeReturn = { run in if run == id { park.wait("qualified_cancel") } }
    NG2RuntimeContinuousTestHooks.afterChildAdmitted = { _, _, _, _ in state.locked { state.admitted += 1 } }
    cycleStart(id)
    pump("test116_qualified_old_child_seal_producer_park", timeout: 40) { park.isEntered() || runtime116Drained(id) }
    require(park.isEntered(), "test116_qualified_terminal_is_really_saved_before_cancel")
    let proof = ir110Record(root, id, "terminal")?["controller"]?.objectValue?["continuous_campaign"]?.objectValue ?? [:]
    require(proof["qualified"]?.boolValue == true, "test116_last_qualified_proof_is_unused_when_root_cancel_wins")
    runtime116AssertHeld(id, "qualified_cancel")
    let touches = NG2Fake.countTouches()
    cancel(id); park.release.signal()
    pump("test116_qualified_cancel_real_seal_and_callback_returns", timeout: 40) { runtime116Drained(id) }
    require(state.locked({ state.admitted == 0 }) && runtime116Children(id).count == 1 &&
        NG2Fake.countTouches() == touches && runtime116Payload(id)["stop_reason"]?.stringValue == "cancelled",
        "test116_unused_qualified_old_child_stops_without_new_uuid_or_ui")
    runtime116ExportAll(root, id)
}
func testRuntime116SuccessorExternal(_ root: URL, variant: String) {
    runtime116Reset(root); let id = identity(), _ = runtime116InstallFaultWorld(id), state = Runtime116State()
    var touches = 0, paths = 0
    var lossApplied = false
    NG2RuntimeContinuousTestHooks.afterChildAdmitted = { _, _, child, _ in state.locked { state.child = child; state.admitted += 1 } }
    NG2RuntimeContinuousTestHooks.beforeBootstrapAdmission = { _, index in
        guard index == 1 else { return }
        touches = NG2Fake.countTouches(); paths = NG2Fake.paths().count
        if variant == "locked" { LockStateMonitor.monitor.isLocked = true }
        else {
            NG2Fake.lock.lock()
            if variant == "foreground" { NG2Fake.frontPID = 99 }
            NG2Fake.lock.unlock()
            if variant == "owner" { RemoteSession.shared.paused = true }
        }
        state.locked { lossApplied = true }
    }
    cycleStart(id)
    if variant == "owner" {
        pump("test116_owner_loss_drains_known_child_while_campaign_status_stays_unauthorized", timeout: 45) {
            let observed = state.locked { (lossApplied, state.child) }
            guard observed.0 && !observed.1.isEmpty else { return false }
            let denied = campaignStatus(id, keepalive: false)
            require(denied.0 == nil && denied.1?.code == -32602,
                "test116_inactive_owner_cannot_query_authenticated_campaign_status")
            return !runtime.hasLease && drained(observed.1)
        }
        require(NG2Fake.countTouches() == touches && NG2Fake.paths().count == paths &&
            NG2Fake.countActivations() == 1,
            "test116_owner_remains_inactive_until_all_real_callbacks_drain_without_ui")
        RemoteSession.shared.paused = false
    }
    pump("test116_successor_external_guard_drains_"+variant, timeout: 45) { runtime116Drained(id) }
    require(state.locked({ state.admitted == 1 && !state.child.isEmpty }) && NG2Fake.countTouches() == touches &&
        NG2Fake.countActivations() == 1 && NG2Fake.paths().count == paths,
        "test116_successor_external_loss_never_reactivates_game_or_issues_another_input")
    let reason = runtime116Payload(id, keepalive: false)["stop_reason"]?.stringValue
    require(reason == (variant == "locked" ? "locked" : "owner"), "test116_external_loss_has_its_own_stop_reason")
    let final = runtime116Payload(id, keepalive: false)
    require(final["input_state"]?.intValue == 0 && final["native_inflight"]?.boolValue == false &&
        final["ui_frozen"]?.boolValue == false && final["workers_drained"]?.boolValue == true,
        "test116_external_loss_is_known_input_and_fully_drained_after_observation_authority_returns")
    // Restore external test state solely after actual gameplay drain.
    RemoteSession.shared.paused = false
    NG2Fake.lock.lock(); NG2Fake.frontPID = 42; NG2Fake.lock.unlock()
    LockStateMonitor.monitor.isLocked = false
    runtime116ExportAll(root, id)
}
func testRuntime116MainReturn(_ root: URL) {
    runtime116Reset(root); let id = identity(), _ = runtime116InstallFaultWorld(id), park = Runtime116Park()
    let previous = NG2RuntimeTestHooks.scheduleTicket
    var selected = false
    NG2RuntimeTestHooks.scheduleTicket = { command, callback in
        let handled = previous?(command, callback) ?? false
        if handled && !selected {
            selected = true
            let before = NG2RuntimeTestHooks.beforeMainAuthority
            NG2RuntimeTestHooks.beforeMainAuthority = {
                before?()
                DispatchQueue.global().async {
                    runtime116AssertHeld(id, "main")
                    require(NG2Fake.paths().isEmpty, "test116_main_callback_before_begin_has_no_physical_direction")
                    cancel(id)
                    park.release.signal()
                }
                park.wait("main")
            }
        }
        return handled
    }
    cycleStart(id)
    pump("test116_main_return_cancel_fully_drained", timeout: 40) { runtime116Drained(id) }
    require(park.isEntered() && NG2Fake.paths().isEmpty && runtime116Children(id).count == 1,
        "test116_main_return_then_sticky_cancel_cannot_issue_move_or_successor")
}
func testRuntime116RootClock(_ root: URL, variant: String) {
    runtime116Reset(root)
    NG2RuntimeContinuousTestHooks.rootDurationNS = 6_000_000_000
    NG2RuntimeCycleTestHooks.rgba = nil
    NG2Fake.lock.lock(); NG2Fake.walkGoodsEnabled = false; NG2Fake.lock.unlock()
    let id = identity(), actualVariant = variant == "ticket_before" ? "within" : variant
    let state = Runtime115BeginClock(id, actualVariant)
    alignInitialFixtureMove(id)
    ng2_fixture_begin_install(runtime115BeginClockReturned, Unmanaged.passUnretained(state).toOpaque())
    defer { ng2_fixture_begin_install(nil, nil) }
    var rootBound: UInt64 = 0, ticketBound: UInt64 = 0, beforeInputs = 0
    NG2Fake.lock.lock()
    NG2Fake.beforeForegroundQuery = {
        let command = UInt64(report(id)["current_command_id"]?.intValue ?? 0)
        state.locked { state.queries[command] = NG2Fake.virtualClock() }
    }
    NG2Fake.lock.unlock()
    NG2RuntimeTestHooks.scheduleTicket = { command, callback in
        let snapshot = report(id), events = (snapshot["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        guard let event = events.first(where: { $0["id"]?.intValue == Int(command) }), event["kind"]?.intValue == 4 else { return false }
        rootBound = UInt64(runtime116Payload(id)["deadline_ns"]!.intValue!)
        ticketBound = UInt64(event["deadline_ns"]!.intValue!)
        beforeInputs = snapshot["inputs"]?.intValue ?? -1
        require(state.locked({ state.command == 0 }) && ticketBound <= rootBound &&
            UInt64(event["not_before_ns"]!.intValue!) <= ticketBound,
            "test116_frozen_command_respects_same_absolute_root_deadline")
        state.locked {
            state.command = command; state.notBefore = UInt64(event["not_before_ns"]!.intValue!)
            state.deadline = variant == "ticket_before" ? ticketBound : rootBound
            state.queryStart = state.queries[command] ?? 0
        }
        NG2Fake.holdTicket(command, callback)
        NG2Fake.lock.lock(); NG2Fake.captureLimit = NG2Fake.requests; NG2Fake.lock.unlock()
        return true
    }
    NG2RuntimeTestHooks.afterTicketReturned = { command in
        if state.locked({ state.command == command }) {
            state.locked { state.returned = true }
            if variant == "ticket_before" { cancel(id) }
            NG2Fake.lock.lock(); NG2Fake.captureLimit = nil; NG2Fake.lock.unlock()
        }
    }
    cycleStart(id)
    pump("test116_root_clock_has_real_fresh_move_reservation", timeout: 30) {
        state.locked({ state.command != 0 }) || runtime116Drained(id)
    }
    let command = state.locked { state.command }
    require(command != 0, "test116_root_clock_reaches_actual_begin_boundary")
    NG2RuntimeTestHooks.beforeMainAuthority = {
        _ = campaignStatus(id)
        admitFirstFixtureMove(id, expectedID: command)
    }
    NG2Fake.releaseTicket(command)
    pump("test116_post_begin_root_clock_actual_return_and_terminal", timeout: 40) { runtime116Drained(id) }
    let final = report(id), events = (final["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    let event = events.first(where: { $0["id"]?.intValue == Int(command) }) ?? [:]
    let sent = variant == "ticket_before"
    require(state.locked({ state.calls == 1 && state.before >= state.notBefore }) &&
        state.locked({ state.before <= ticketBound && state.after >= state.before }) &&
        NG2Fake.paths().count == (sent ? 1 : 0) && final["inputs"]?.intValue == beforeInputs+(sent ? 1 : 0) &&
        event["outcome"]?.intValue == (sent ? 2 : 3) && final["input_state"]?.intValue != 4,
        "test116_actual_clock_after_successful_c_begin_keeps_frozen_minimum_bound_and_known_send_state")
}
func testRuntime116Heartbeat(_ root: URL) {
    runtime116Reset(root); let id = identity(), park = Runtime116Park()
    NG2RuntimeContinuousTestHooks.beforeBootstrapAdmission = { runID, index in
        require(runID == id && index == 0, "test116_heartbeat_checks_first_unactivated_child")
        DispatchQueue.global().async {
            guard let before = runtime.testHeartbeats(id), before.count == 3 else {
                require(false, "test116_heartbeat_readonly_root_and_active_child_snapshot"); return
            }
            NG2Fake.advance(1_000_000)
            _ = campaignStatus(id, keepalive: false); _ = irregular(id, "manifest")
            require(runtime.testHeartbeats(id) == before,
                "test116_only_a_keepalive_renews_the_root_or_its_run")
            let refreshedAt = NG2Fake.virtualClock()
            _ = campaignStatus(id)
            let refreshed = runtime.testHeartbeats(id) ?? []
            require(refreshed == [refreshedAt, refreshedAt, before[2]] && refreshedAt > before[0],
                "test116_only_root_keepalive_renews_exact_active_child_without_extending_absolute_deadline")
            NG2Fake.advance(5_000_000_001)
            _ = campaignStatus(id, keepalive: false); _ = irregular(id, "manifest")
            require(runtime.testHeartbeats(id) == refreshed,
                "test116_expired_root_is_not_kept_alive_by_other_questions")
            let until = Date().addingTimeInterval(3)
            while report(id)["cancel_requested"]?.boolValue != true && Date() < until {
                Thread.sleep(forTimeInterval: 0.01)
            }
            require(report(id)["cancel_requested"]?.boolValue == true && runtime.hasLease &&
                NG2Fake.countActivations() == 0 && NG2Fake.countTouches() == 0,
                "test116_real_watchdog_expires_heartbeat_but_keeps_parked_main_lease_and_ui_zero")
            park.release.signal()
        }
        park.wait("heartbeat")
    }
    cycleStart(id)
    pump("test116_root_heartbeat_expiry_releases_only_after_main_return", timeout: 40) { runtime116Drained(id) }
    require(park.isEntered() && NG2Fake.countActivations() == 0 && NG2Fake.countTouches() == 0 &&
        runtime116Children(id).count == 1,
        "test116_expired_root_has_no_hidden_child_authority_or_ui_activation")
}
func testRuntime116NilCore(_ root: URL) {
    runtime116Reset(root); let id = identity(), noticeGate = NSLock()
    var notices = 0
    NG2RuntimeContinuousTestHooks.failCoreCreation = true
    NG2RuntimeCycleTestHooks.afterNotification = { run in
        if run == id { noticeGate.lock(); notices += 1; noticeGate.unlock() }
    }
    cycleStart(id)
    pump("test116_failed_core_creation_finitely_releases_root_after_real_initialization_return", timeout: 40) {
        runtime116Drained(id)
    }
    let payload = runtime116Payload(id, keepalive: false), children = runtime116Children(id)
    require(!runtime.hasLease && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0 &&
        payload["input_state"]?.intValue == 4 && payload["ui_frozen"]?.boolValue == true &&
        children.count == 1 && children[0]["escrow_sealed"]?.boolValue == false &&
        ir110Record(root, id, "terminal") == nil,
        "test116_nil_core_has_no_ui_or_fabricated_native_terminal_and_keeps_diagnostic_uncertainty")
    var manifest: [String: JSONValue]?
    pump("test116_failed_core_has_readonly_diagnostic_manifest", timeout: 20) {
        if let text = irregular(id, "manifest").0?["payload"]?.objectValue?["manifest_json"]?.stringValue,
           let bytes = text.data(using: .utf8) { manifest = try? JSONDecoder().decode([String: JSONValue].self, from: bytes) }
        return manifest != nil
    }
    require(manifest?["complete"]?.boolValue == false && manifest?["input_state"]?.intValue == 4 &&
        manifest?["interrupted"]?.boolValue == true,
        "test116_nil_core_archive_cannot_claim_complete_native_execution")
    noticeGate.lock(); let count = notices; noticeGate.unlock()
    require(count == 0 && cyclePayload(id)["notification"]?.objectValue?["state"]?.stringValue == "not_requested",
        "test116_only_a_find_is_said_by_the_run_itself")
}
// TEST117's three real Swift Runtime/normal Perception/Ring/Spool cases.
// The shop, HUD and UI are procedural. Wall-clock computation is charged;
// there is no fitted-phase adjustment, classification clock freeze or result
// override. The separate C Scene cuts are run and labelled by the checker.
func runtime117Events(_ id: String) -> [[String: JSONValue]] {
    (report(id)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
}
// A shared host must not decide these cases: the product bounds a send to
// 10 ms after not_before, a judgement to 150 ms after its picture (100 ms for
// the worker) and the initial RS to 3 s after its source. Both Swift cases run
// as on a host this many times faster: the clock Runtime, the C core and the
// fixture world read advances this many times slower than the host's, and real
// waits standing for world time are stretched by the same factor.
let runtime117Slowdown: UInt64 = 4
// Runtime turns "not_before minus now" straight into a host delay, which on
// the slowed clock would fire early. A ticket with a later not_before is
// dispatched by the fixture at that instant; a due ticket keeps Runtime's own
// inline path. (The mechanism of TEST118's Runtime118Schedule.)
func runtime117Schedule(_ ticket: UInt64, _ run: @escaping () -> Void) -> Bool {
    let target = ng2_fixture_not_before(ticket), now = NG2Fake.virtualClock()
    guard target > now else { return false }
    NG2Fake.lock.lock(); let factor = NG2Fake.slowdown; NG2Fake.lock.unlock()
    // Strict: an ordinary delayed block may be coalesced by a tenth of its
    // delay, which can exceed the send window.
    let timer = DispatchSource.makeTimerSource(flags: .strict,
        queue: DispatchQueue.global(qos: .userInteractive))
    timer.schedule(deadline: .now() + .nanoseconds(Int((target - now) * factor)), leeway: .nanoseconds(0))
    timer.setEventHandler { timer.cancel(); run() }
    timer.resume()
    return true
}
func runtime117Reset(_ root: URL) {
    runtime116Reset(root)
    NG2RuntimeContinuousTestHooks.rootPlaysAtOnce = false
    // The physical epoch is fixed at reset and is never moved to a C fit.
    NG2Fake.lock.lock(); NG2Fake.fixedClock = nil; NG2Fake.offset = 0; NG2Fake.lock.unlock()
    NG2Fake.lock.lock()
    NG2Fake.slowdown = runtime117Slowdown; NG2Fake.slowdownBase = DispatchTime.now().uptimeNanoseconds
    NG2Fake.lock.unlock()
    NG2RuntimeTestHooks.beforeCaptureAdmission = nil
    NG2RuntimeTestHooks.scheduleTicket = runtime117Schedule
    NG2RuntimeCycleTestHooks.classificationResult = nil
}
final class Runtime117World {
    let gate = NSLock(), rootID: String, physicalEpoch: UInt64
    let initialX: Int32, initialY: Int32
    var captureStart: UInt64 = 0, captureEnd: UInt64 = 0
    var restarts = 0, normalCalls = 0, negativeCalls = 0, childID = "", parentRaw = [String: String]()
    var actualStartAccepted = false
    var partialJobs = 0, fullJobs = 0
    var admissions = [[String: JSONValue]](), workerDurations = [UInt64]()
    var workerStart: UInt64 = 0, rawSources = [UInt64: Data]()
    // The level after the shop's restart is a floor with a door out of reach.
    // In an endless world it is a closed room instead, which the run leaves:
    // the level after that one has a shop again, and so on.
    static let closedRoom: [UInt8] = (0..<1089).map { cell in
        let x = abs(cell % 33 - 16), y = abs(cell / 33 - 16)
        return x <= 2 && y <= 2 ? 1 : x <= 3 && y <= 3 ? 4 : 0
    }
    let endless: Bool
    var activeID: String
    init(_ id: String, floorInitially: Bool, endless: Bool = false) {
        self.rootID = id; self.activeID = id; self.endless = endless
        // From here the end of the goods' row is out of view.
        initialX = floorInitially ? 0 : 3
        initialY = floorInitially ? 0 : 2
        physicalEpoch = NG2Fake.virtualClock()
        NG2Fake.lock.lock(); NG2Fake.walkPaused = !floorInitially; NG2Fake.lock.unlock()
    }
    func locked<T>(_ body: () -> T) -> T { gate.lock(); defer { gate.unlock() }; return body() }
    func install() {
        NG2RuntimeTestHooks.beforeCaptureAdmission = {
            self.locked { self.captureStart = NG2Fake.virtualClock() }
        }
        NG2RuntimeTestHooks.afterCaptureBackendReply = { _ in
            self.locked { self.captureEnd = NG2Fake.virtualClock() }
        }
        NG2RuntimeCycleTestHooks.rgba = { original in
            NG2Fake.lock.lock()
            let paused = NG2Fake.walkPaused, dx = NG2Fake.walkX, dy = NG2Fake.walkY
            NG2Fake.lock.unlock()
            if paused { return original }
            let values = self.locked { (self.captureStart, self.captureEnd, self.restarts >= 2 && (!self.endless || self.restarts % 2 == 0)) }
            let midpoint = values.0+(values.1 >= values.0 ? (values.1-values.0)/2 : 0)
            let elapsed = midpoint >= self.physicalEpoch ? midpoint-self.physicalEpoch : 0
            let q = Double(519_999_999-(elapsed % 520_000_000))/520_000_000.0
            if values.2 {
                // The real second RESTART tap changes the physical level.
                // This future floor must be observed and ACKed before a child
                // can be admitted; child admission never causes this change.
                var bytes = Data(count: 896*414*4); let count = bytes.count
                bytes.withUnsafeMutableBytes {
                    let out = $0.bindMemory(to: UInt8.self).baseAddress
                    require((self.endless ? ng2_fixture_shop_rgba(out, count, dx, dy, q, Self.closedRoom, 1089, 16, 16, 1, 0) :
                        ng2_fixture_floor_pixels_rgba(out, count, 0, 0, q, 0)) == 1, "test117_successor_procedural_floor")
                }
                return bytes
            }
            var bytes = Data(count: 896*414*4); let count = bytes.count
            bytes.withUnsafeMutableBytes {
                require(ng2_fixture_drawn_shop_rgba($0.bindMemory(to: UInt8.self).baseAddress,
                    count, self.initialX+dx, self.initialY+dy, q) == 1,
                    "test117_public_shop_factory_actual_direction_gesture_pose")
            }
            return bytes
        }
        NG2Fake.cycleTap = { x, y in
            if x == 144 && y == 448 {
                self.locked { self.restarts += 1 }
                NG2Fake.lock.lock(); NG2Fake.walkPaused = false
                if self.endless { NG2Fake.walkX = 0; NG2Fake.walkY = 0 }
                NG2Fake.lock.unlock()
            }
        }
        NG2Fake.applyShopGesture = { _ in
            // The existing handler updates walkX/Y from the actual gesture
            // coordinates after this return. Charge the recorded ACK duration
            // to the wall clock; neither a ticket nor a fit moves the actor.
            Thread.sleep(forTimeInterval: 0.271861834 * Double(runtime117Slowdown))
            return true
        }
        NG2RuntimeCycleTestHooks.beforeClassification = { _ in
            let id = self.locked { self.activeID }, state = cycleCompanion(id)
            runtime112RecordAdmission(id, state, label: "test117_normal_wall_clock")
            let capture = UInt64(state["capture_id"]?.intValue ?? 0)
            guard let raw = runtime.testKeptPixels(id, captureIDs: [capture])?[capture] else {
                require(false, "test117_actual_worker_immutable_source_present"); return
            }
            let scene = UnsafeMutablePointer<NG2Scene>.allocate(capacity: 1)
            scene.initialize(to: NG2Scene()); defer { scene.deinitialize(count: 1); scene.deallocate() }
            let status = raw.withUnsafeBytes {
                ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress, raw.count, 896*4, scene)
            }
            let items = withUnsafeBytes(of: scene.pointee.tiles) { $0.filter { $0 == 6 }.count }
            require(status == 0 && scene.pointee.state == 2 &&
                (scene.pointee.goods == 1 && items > 0 || scene.pointee.goods == 2 && items == 3),
                "test117_normal_Perception_partial_then_full_without_scene_injection")
            self.locked {
                if scene.pointee.goods == 1 { self.partialJobs += 1 }
                if scene.pointee.goods == 2 { self.fullJobs += 1 }
                self.rawSources[capture] = raw; self.admissions.append(state)
                self.workerStart = NG2Fake.virtualClock()
            }
        }
        NG2RuntimeCycleTestHooks.afterClassificationCall = { mode, status, outcome in
            require(mode == Int32(NG2_RING_MODE_TARGET_ONLY) && status == 0,
                "test117_actual_normal_target_worker_returns_before_unchanged_budget")
            self.locked {
                self.normalCalls += 1
                if outcome == UInt32(NG2_RING_NEGATIVE) { self.negativeCalls += 1 }
                self.workerDurations.append(NG2Fake.virtualClock()-self.workerStart)
            }
        }
        NG2RuntimeTestHooks.beforeControlTick = { _ = campaignStatus(self.rootID) }
    }
}
func runtime117CheckChain(_ root: URL) {
    runtime117Reset(root); let id = identity()
    let world = Runtime117World(id, floorInitially: false); world.install()
    NG2RuntimeContinuousTestHooks.afterChildAdmitted = { rootID, old, child, index in
        require(rootID == id && old == id && child != id && index == 1,
            "test117_one_sealed_parent_admits_one_fresh_child")
        require(ir110Record(root, id, "continuation_seal") != nil,
            "test117_continuation_is_disk_seal_before_successor")
        let raw = runtime116RawHashes(root, old)
        require(!raw.isEmpty, "test117_parent_pictures_are_on_disk_before_its_child")
        world.locked { world.childID = child; world.parentRaw = raw }
    }
    cycleStart(id)
    world.locked { world.actualStartAccepted = true }
    pump("test117_normal_negative_persists_and_restarts_into_fresh_child", timeout: 50 * Double(runtime117Slowdown)) {
        let child = world.locked { world.childID }
        return !child.isEmpty && (report(child)["last_capture_id"]?.intValue ?? 0) > 0 || runtime116Drained(id)
    }
    let child = world.locked { world.childID }, terminal = ir110Record(root, id, "terminal")?["controller"]?.objectValue ?? [:]
    let events = (terminal["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    let actual = world.locked { (world.restarts, world.normalCalls, world.negativeCalls, world.workerDurations) }
    require(!child.isEmpty && actual.0 == 2 && actual.1 > 0 && actual.2 > 0 &&
        actual.3.allSatisfy { $0 < 100_000_000 }, "test117_initial_RS_then_normal_negative_RS_not_stopped_after_door")
    require((terminal["inputs"]?.intValue ?? 0) > 0 && (terminal["moves"]?.intValue ?? 0) > 0 &&
        world.locked { world.fullJobs > 0 && world.partialJobs > 0 && world.normalCalls > world.negativeCalls } &&
        events.contains { $0["kind"]?.intValue == 4 && $0["outcome"]?.intValue == 2 &&
            $0["motion"]?.intValue == 1 },
        "test117_actual_direction_ACK_and_MOTION_precede_full_goods_and_negative_restart")
    require(events.filter { $0["kind"]?.intValue == 3 && $0["outcome"]?.intValue == 2 }.count == 2 &&
        ir110Record(root, id, "checkpoint") != nil && ir110Record(root, id, "restart_intent") != nil &&
        ir110Record(root, id, "restart_outcome") != nil,
        "test117_normal_negative_has_checkpoint_durable_intent_ACK_and_new_floor")
    require(report(child)["restarts"]?.intValue == 0 &&
        runtime117Events(child).allSatisfy { $0["kind"]?.intValue != 3 },
        "test117_successor_floor_has_no_duplicate_initial_restart")
    require(runtime116RawHashes(root, id) == world.locked({ world.parentRaw }),
        "test117_parent_pictures_are_unchanged_by_its_child")
    require(runtime.testRetainedIDs(id)?.values.allSatisfy { $0.isEmpty } == true, "test117_a_played_run_keeps_no_picture_in_memory")
    cancel(id); NG2Fake.release()
    pump("test117_actual_root_and_child_drain", timeout: 40 * Double(runtime117Slowdown)) { runtime116Drained(id) }
    runtime116ExportAll(root, id)
    runtime116CheckHistory(id, child)
}
/// A run that finds a floor pauses it, and restarts it from there.
func testRuntime117RootFloor(_ root: URL) {
    runtime117Reset(root)
    let id = identity(), world = Runtime117World(id, floorInitially: true)
    // Only the first two commands are looked at: the run is ended after its restart.
    world.install(); NG2RuntimeCycleTestHooks.beforeClassification = nil
    NG2RuntimeCycleTestHooks.afterClassificationCall = nil
    cycleStart(id)
    pump("test117_initial_floor_actual_PAUSE_then_RS", timeout: 20 * Double(runtime117Slowdown)) {
        world.locked { world.restarts >= 1 } && report(id)["restarts"]?.intValue == 1 || drained(id)
    }
    cancel(id); NG2Fake.release()
    pump("test117_initial_floor_cancel_drains", timeout: 30 * Double(runtime117Slowdown)) { drained(id) }
    let kinds = runtime117Events(id).filter { $0["outcome"]?.intValue == 2 }.compactMap { $0["kind"]?.intValue }
    require(Array(kinds.prefix(2)) == [2,3] && world.locked { world.restarts == 1 },
        "test117_initial_FLOOR_PAUSE_RS")
    publishFixtureClaim(id)
}

// The cases ---------------------------------------------------------------------
// Each has its own spool.
/// The spool reads only files of its owner alone; a rewritten file keeps that.
func rewriteSpoolFile(_ url: URL, _ data: Data) throws {
    try data.write(to: url, options: .atomic)
    try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: url.path)
}
func cycleCase(_ name: String, _ body: (URL) -> Void) {
    guard runsCase(name) else { return }
    let root = FileManager.default.temporaryDirectory.appendingPathComponent("ngg2-cycle-" + UUID().uuidString)
    do {
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true,
            attributes: [.posixPermissions: NSNumber(value: 0o700)])
    } catch { require(false, "cycle_case_has_its_own_folder") }
    defer { try? FileManager.default.removeItem(at: root) }
    NG2RuntimeCycleTestHooks.spoolRoot = root
    NG2RuntimeCycleTestHooks.notificationAuthorization = "authorized"
    pump("cycle_prepare_ready") { irregular(identity(), "prepare").0?["payload"]?.objectValue?["ready"]?.boolValue == true }
    body(root)
}
cycleCase("worker_cancel_drain") { testCycle094WorkerCancelAndDrain($0) }
cycleCase("initial_storage_recovery") { testCycle094InitialStorageRecovery($0) }
cycleCase("candidate_one_shot") { testCycle094CandidateOneShot($0) }
cycleCase("late_result") { testCycle094LateAndStorageHold($0, storage: false) }
cycleCase("storage_fault") { testCycle094LateAndStorageHold($0, storage: true) }
cycleCase("intent_cancel") { testCycle094IntentCancel($0, whileWriting: false) }
cycleCase("intent_cancel_written") { testCycle094IntentCancel($0, whileWriting: true) }
cycleCase("search_restart") { testCycle094SearchRestart($0) }
cycleCase("crack_restart") { testCrackRestart($0) }
cycleCase("started_unknown_completion") { testCycle094StartedUnknownCompletion($0) }
cycleCase("slow_pause_candidate") { testCycle096SlowPause($0, negative: false) }
cycleCase("slow_pause_negative") { testCycle096SlowPause($0, negative: true) }
cycleCase("hung_worker_deadline") { testCycle096HungWorkerDeadline($0) }
cycleCase("terminal_projection") { testCycle099TerminalProjection($0) }
cycleCase("fault_projection") { testCycle099FaultProjection($0) }
cycleCase("pin_and_snapshot") { testCycle099PinAndSnapshot($0) }
cycleCase("irregular_profile_prepare") { testIrregular110ProfilePreparePublic($0) }
cycleCase("queue_retention") { testFullData110QueueRetentionPublic($0) }
cycleCase("queue_retention_candidate") { testFullData110QueueRetentionPublic($0, candidateFirst: true) }
cycleCase("death_lifecycle") { testIrregular110DeathCallbacksPublic($0, variant: "lifecycle") }
cycleCase("death_partial_floor") { testIrregular110DeathCallbacksPublic($0, variant: "partial_floor") }
cycleCase("death_later_goods") { testIrregular110DeathCallbacksPublic($0, variant: "later_goods") }
cycleCase("death_third_menu") { testIrregular110DeathCallbacksPublic($0, variant: "third_menu") }
cycleCase("death_unknown_menu") { testIrregular110DeathCallbacksPublic($0, variant: "unknown_menu") }
cycleCase("death_unknown_continue") { testIrregular110DeathCallbacksPublic($0, variant: "unknown_continue") }
cycleCase("death_pin24") { testIrregular110DeathCallbacksPublic($0, variant: "pin24") }
cycleCase("death_cancel_pin24") { testIrregular110DeathCallbacksPublic($0, variant: "cancel_pin24") }
cycleCase("death_cancel_continue") { testIrregular110DeathCallbacksPublic($0, variant: "cancel_continue") }
cycleCase("death_cancel_restart") { testIrregular110DeathCallbacksPublic($0, variant: "cancel_restart") }
cycleCase("death_owner_checkpoint") { testIrregular110DeathCallbacksPublic($0, variant: "owner_checkpoint") }
cycleCase("death_late_checkpoint") { testIrregular110DeathCallbacksPublic($0, variant: "late_checkpoint") }
cycleCase("death_storage_checkpoint") { testIrregular110DeathCallbacksPublic($0, variant: "storage_checkpoint") }
cycleCase("death_recovery_lifecycle") { testIrregular110DeathCallbacksPublic($0, variant: "recovery_lifecycle") }
cycleCase("death_decode_park") { testIrregular110DeathCallbacksPublic($0, variant: "decode_park") }
cycleCase("death_outcome_storage") { testIrregular110DeathCallbacksPublic($0, variant: "outcome_storage") }
cycleCase("invalid_companion") { testIrregular110AnalysisVetoPublic($0, promptOnly: false) }
cycleCase("prompt_only") { testIrregular110AnalysisVetoPublic($0, promptOnly: true) }
cycleCase("pending_candidate") { testIrregular110PendingCandidatePublic($0, variant: "candidate") }
cycleCase("pending_invalid") { testIrregular110PendingCandidatePublic($0, variant: "invalid") }
cycleCase("pending_unknown") { testIrregular110PendingCandidatePublic($0, variant: "unknown") }
cycleCase("pending_negative") { testIrregular110PendingCandidatePublic($0, variant: "negative") }
cycleCase("enemy_retention") { testIrregular110EnemyRetentionPublic($0) }
cycleCase("recovery_unknown_profile") { testIrregular110RecoveryProfileBoundaryPublic($0) }
cycleCase("fresh_deadline_retry") { testFreshDeadline111CallbacksPublic($0, variant: "retry") }
cycleCase("fresh_deadline_late_candidate") { testFreshDeadline111CallbacksPublic($0, variant: "late_candidate") }
cycleCase("fresh_deadline_limit") { testFreshDeadline111CallbacksPublic($0, variant: "limit") }
cycleCase("yield_walk") { testRestartYield112Happy($0) }
cycleCase("first_partial_candidate") { testRestartYield112FirstSources($0, firstFull: false, variant: "candidate") }
cycleCase("first_partial_cancel") { testRestartYield112FirstSources($0, firstFull: false, variant: "cancel") }
cycleCase("first_partial_death_cancel") { testRestartYield112FirstSources($0, firstFull: false, variant: "death_cancel") }
cycleCase("first_full_candidate") { testRestartYield112FirstSources($0, firstFull: true, variant: "candidate") }
cycleCase("first_full_cancel") { testRestartYield112FirstSources($0, firstFull: true, variant: "cancel") }
cycleCase("first_full_death_cancel") { testRestartYield112FirstSources($0, firstFull: true, variant: "death_cancel") }
cycleCase("producer_return_normal") { testRestartYield112ReturnFence($0, producer: true, variant: "normal") }
cycleCase("producer_return_late_candidate") { testRestartYield112ReturnFence($0, producer: true, variant: "late_candidate") }
cycleCase("producer_return_cancel") { testRestartYield112ReturnFence($0, producer: true, variant: "cancel") }
cycleCase("commit_return_normal") { testRestartYield112ReturnFence($0, producer: false, variant: "normal") }
cycleCase("commit_return_late_candidate") { testRestartYield112ReturnFence($0, producer: false, variant: "late_candidate") }
cycleCase("commit_return_cancel") { testRestartYield112ReturnFence($0, producer: false, variant: "cancel") }
cycleCase("drain_capture") { testRestartYield112CaptureDrain($0, boundary: "capture") }
cycleCase("drain_decode") { testRestartYield112CaptureDrain($0, boundary: "decode") }
cycleCase("drain_analysis") { testRestartYield112CaptureDrain($0, boundary: "analysis") }
cycleCase("drain_control") { testRestartYield112CaptureDrain($0, boundary: "control") }
cycleCase("drain_stale_empty") { testRestartYield112CaptureDrain($0, boundary: "stale_empty") }
cycleCase("terminal_status") { testRuntime113TerminalStatus($0) }
cycleCase("begin_clock_late") { testRuntime115PostBeginVariant($0, variant: "late") }
cycleCase("begin_clock_within") { testRuntime115PostBeginVariant($0, variant: "within") }
cycleCase("begin_clock_equal") { testRuntime115PostBeginVariant($0, variant: "equal") }
cycleCase("begin_clock_late_cancel") { testRuntime115PostBeginVariant($0, variant: "late_cancel") }
cycleCase("begin_clock_owner") { testRuntime115PostBeginVariant($0, variant: "owner") }
cycleCase("begin_clock_locked") { testRuntime115PostBeginVariant($0, variant: "locked") }
cycleCase("begin_clock_authority") { testRuntime115PostBeginVariant($0, variant: "authority") }
cycleCase("chain_start_and_cancel") { testRuntime116NewMode($0) }
cycleCase("chain_real_judgement") { runtime117CheckChain($0) }
cycleCase("chain_initial_restart_floor") { testRuntime117RootFloor($0) }
cycleCase("chain_no_core") { testRuntime116NilCore($0) }
cycleCase("chain_candidate") { testRuntime116Candidate($0, late: false) }
cycleCase("chain_late_candidate") { testRuntime116Candidate($0, late: true) }
cycleCase("chain_cancel_before_swap") { testRuntime116SwapCancellation($0, after: false) }
cycleCase("chain_cancel_after_swap") { testRuntime116SwapCancellation($0, after: true) }
cycleCase("chain_bootstrap_cancel") { testRuntime116Bootstrap($0, deadline: false) }
cycleCase("chain_bootstrap_deadline") { testRuntime116Bootstrap($0, deadline: true) }
cycleCase("chain_qualified_cancel") { testRuntime116QualifiedCancel($0) }
cycleCase("chain_successor_owner") { testRuntime116SuccessorExternal($0, variant: "owner") }
cycleCase("chain_successor_locked") { testRuntime116SuccessorExternal($0, variant: "locked") }
cycleCase("chain_successor_foreground") { testRuntime116SuccessorExternal($0, variant: "foreground") }
cycleCase("chain_main_return") { testRuntime116MainReturn($0) }
cycleCase("chain_heartbeat") { testRuntime116Heartbeat($0) }
cycleCase("chain_clock_before") { testRuntime116RootClock($0, variant: "before") }
cycleCase("chain_clock_equal") { testRuntime116RootClock($0, variant: "equal") }
cycleCase("chain_clock_late") { testRuntime116RootClock($0, variant: "late") }
cycleCase("chain_clock_ticket_before") { testRuntime116RootClock($0, variant: "ticket_before") }
cycleCase("chain_return_producer") { testRuntime116ReturnPark($0, kind: "producer") }
cycleCase("chain_return_classification_commit") { testRuntime116ReturnPark($0, kind: "classification_commit") }
cycleCase("chain_return_capture_decode") { testRuntime116ReturnPark($0, kind: "capture_decode") }
cycleCase("chain_return_capture_control") { testRuntime116ReturnPark($0, kind: "capture_control") }
cycleCase("chain_return_capture_thread_return") { testRuntime116ReturnPark($0, kind: "capture_thread_return") }
cycleCase("chain_return_seal_producer") { testRuntime116ReturnPark($0, kind: "seal_producer") }
cycleCase("chain_return_seal_commit") { testRuntime116ReturnPark($0, kind: "seal_commit") }
cycleCase("chain_return_writer_checkpoint") { testRuntime116ReturnPark($0, kind: "writer:checkpoint") }
cycleCase("chain_return_commit_checkpoint") { testRuntime116ReturnPark($0, kind: "commit:checkpoint") }
cycleCase("chain_return_writer_intent") { testRuntime116ReturnPark($0, kind: "writer:intent") }
cycleCase("chain_return_commit_intent") { testRuntime116ReturnPark($0, kind: "commit:intent") }
cycleCase("chain_return_writer_outcome") { testRuntime116ReturnPark($0, kind: "writer:outcome") }
cycleCase("chain_return_commit_outcome") { testRuntime116ReturnPark($0, kind: "commit:outcome") }
cycleCase("chain_return_writer_terminal") { testRuntime116ReturnPark($0, kind: "writer:terminal") }
cycleCase("chain_return_commit_terminal") { testRuntime116ReturnPark($0, kind: "commit:terminal") }
cycleCase("rejected_pair_kept") {
    do { try runtime.test101Retention($0) } catch { require(false, "retention101_no_error") }
}
