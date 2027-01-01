// The Runtime's own cases (after ngg2_runtime_support.swift).
/// The detail is there and says that nothing was seen.
func diagnosticIsNull(_ value: JSONValue?) -> Bool {
    if case .null? = value { return true }; return false
}
func nilReplyDiagnostic(_ value: [String: JSONValue]?) -> Bool {
    guard let value else { return false }
    let keys = Set(["capture_id", "stage", "code", "start_ns", "end_ns", "encoded_bytes",
        "source_width", "source_height", "orientation"])
    return Set(value.keys) == keys && value["capture_id"]?.intValue == 1 &&
        value["stage"]?.stringValue == "reply" && value["code"]?.stringValue == "other" &&
        (value["start_ns"]?.intValue ?? 0) > 0 &&
        (value["end_ns"]?.intValue ?? 0) > (value["start_ns"]?.intValue ?? 0) &&
        ["encoded_bytes", "source_width", "source_height", "orientation"].allSatisfy { diagnosticIsNull(value[$0]) }
}
if runsCase("capture_failure_nil_reply") {
NG2Fake.reset(.empty)
let nilReply = identity()
require(start(nilReply).1 == nil, "capture_failure_nil_reply_fixture_start")
pump("capture_failure_nil_reply_fixture_drained") { drained(nilReply) }
let nilReplyReport = report(nilReply)
require(NG2Fake.countRequests() == 1 && NG2Fake.countTouches() == 0 &&
    nilReplyReport["reason"]?.intValue == 20, "capture_failure_nil_reply_fixture_reached_capture_guard")
require(nilReplyDiagnostic(nilReplyReport["capture_failure"]?.objectValue) &&
    nilReplyDiagnostic(storedController(nilReply)["capture_failure"]?.objectValue),
    "capture_failure_actual_nil_reply_is_reported")
} // end case capture_failure_nil_reply

// The held callback must already own a fresh foreground
// sample; querying only after release spends the original ten-millisecond window.
if runsCase("prepared_move_final_callback") {
NG2Fake.reset(.walk)
let preparedMove = identity()
diagnoseFixture(preparedMove)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
alignInitialFixtureMove(preparedMove, withinWindow: true)
var preparedMoveQueries = 0
var preparedQueryIsMove = false
var preparedMoveID: UInt64 = 0
var preparedMoveCommand: [String: JSONValue] = [:]
NG2RuntimeTestHooks.beforeMainAdmission = {
    let current = report(preparedMove)
    let currentID = current["current_command_id"]?.intValue ?? 0
    let events = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    NG2Fake.lock.lock()
    preparedQueryIsMove = events.contains(where: { $0["id"]?.intValue == currentID && $0["kind"]?.intValue == 4 })
    NG2Fake.lock.unlock()
}
NG2Fake.lock.lock()
NG2Fake.beforeForegroundQuery = {
    NG2Fake.lock.lock(); let isMove = preparedQueryIsMove
    if isMove { preparedMoveQueries += 1 }; NG2Fake.lock.unlock()
    if isMove { NG2Fake.advance(20_000_000) }
}
NG2Fake.lock.unlock()
NG2RuntimeTestHooks.beforeMainAuthority = { admitFirstFixtureMove(preparedMove) }
NG2RuntimeTestHooks.scheduleTicket = { id, callback in
    let current = report(preparedMove)
    let events = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    guard let event = events.first(where: { $0["id"]?.intValue == Int(id) && $0["kind"]?.intValue == 4 }) else { return false }
    NG2Fake.lock.lock(); let queries = preparedMoveQueries; NG2Fake.lock.unlock()
    require(queries == 1, "move_foreground_prepared_before_final_callback_is_offered")
    preparedMoveID = id; preparedMoveCommand = event
    NG2Fake.holdTicket(id, callback)
    return true
}
require(start(preparedMove).1 == nil, "prepared_move_public_start")
pump("prepared_move_final_callback_held", timeout: 12) { preparedMoveID != 0 }
require(runtime.hasLease && report(preparedMove)["main_ticket_outstanding"]?.boolValue == true,
    "prepared_move_pipeline_retains_lease_between_prepare_and_final")
NG2Fake.releaseTicket(preparedMoveID)
pump("prepared_move_single_synth", timeout: 5) { (report(preparedMove)["inputs"]?.intValue ?? 0) == 1 || drained(preparedMove) }
let preparedEvent = (report(preparedMove)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    .first { $0["id"]?.intValue == Int(preparedMoveID) }
require(preparedEvent != nil && ["target_ns", "not_before_ns", "deadline_ns"].allSatisfy {
    preparedEvent?[$0]?.intValue == preparedMoveCommand[$0]?.intValue
}, "prepared_move_preserves_original_target_and_dispatch_window")
NG2Fake.lock.lock(); let preparedQueriesAtSend = preparedMoveQueries; NG2Fake.lock.unlock()
require(preparedQueriesAtSend == 1 && NG2Fake.paths().count == 1 &&
    NG2Fake.paths().first?.first?.last?.t == 0.05, "prepared_move_final_has_no_AX_and_one_50ms_gesture")
cancelDrain(preparedMove)
fixtureFailureSnapshot = nil
} // end case prepared_move_final_callback

if runsCase("published_frame_stride") {
require(NG2Runtime.testFrameStride < 512, "published_Frame_keeps_large_C_scene_off_value_stack")
} // end case published_frame_stride

// Generation alone can revoke a still-owned final callback. No cancellation,
// owner loss or old command ID may mask this final admission requirement.
if runsCase("final_generation_revocation") {
NG2Fake.reset(.walk)
let finalGeneration = identity()
diagnoseFixture(finalGeneration)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
alignInitialFixtureMove(finalGeneration, withinWindow: true)
var generationTicket: UInt64 = 0
let generationReturnLock = NSLock()
var generationReturned = false
NG2RuntimeTestHooks.scheduleTicket = { id, callback in
    let events = (report(finalGeneration)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    guard events.contains(where: { $0["id"]?.intValue == Int(id) && $0["kind"]?.intValue == 4 }) else { return false }
    generationTicket = id; NG2Fake.holdTicket(id, callback); return true
}
NG2RuntimeTestHooks.afterTicketReturned = { id in
    if id == generationTicket { generationReturnLock.lock(); generationReturned = true; generationReturnLock.unlock() }
}
NG2RuntimeTestHooks.beforeMainAuthority = {
    admitFirstFixtureMove(finalGeneration)
    _ = runtime.testGeneration(finalGeneration, advance: true)
}
require(start(finalGeneration).1 == nil, "final_generation_revocation_public_start")
pump("final_generation_live_ticket_reserved", timeout: 12) { generationTicket != 0 }
NG2Fake.releaseTicket(generationTicket)
pump("final_generation_callback_actually_returned") {
    generationReturnLock.lock(); defer { generationReturnLock.unlock() }; return generationReturned
}
require(NG2Fake.paths().isEmpty && report(finalGeneration)["cancel_requested"]?.boolValue == false &&
    diagnosticIsNull(report(finalGeneration)["dispatch_failure"]), "final_generation_only_revocation_prevents_synth")
cancelDrain(finalGeneration)
fixtureFailureSnapshot = nil
} // end case final_generation_revocation

// Holding the real pure-perception call must leave the reserved control ticket
// runnable. The fixed gate clock removes GCD wake-up jitter from this contract.
if runsCase("pure_analysis_hold") {
NG2Fake.reset(.walk)
let scanningMove = identity()
diagnoseFixture(scanningMove)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
alignInitialFixtureMove(scanningMove, withinWindow: true)
let scanningLock = NSLock()
let scanningRelease = DispatchSemaphore(value: 0)
var scanningHeld = false
var scanningMoveID: UInt64 = 0
var scanningNotBefore: UInt64 = 0
NG2RuntimeTestHooks.scheduleTicket = { id, callback in
    let events = (report(scanningMove)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    guard let move = events.first(where: { $0["id"]?.intValue == Int(id) && $0["kind"]?.intValue == 4 }) else { return false }
    scanningLock.lock(); scanningMoveID = id; scanningNotBefore = UInt64(move["not_before_ns"]!.intValue!); scanningLock.unlock()
    NG2RuntimeTestHooks.analysisRGBA = { rgba in
        scanningLock.lock(); let first = !scanningHeld; scanningHeld = true; scanningLock.unlock()
        if first { _ = scanningRelease.wait(timeout: .now()+5) }
        return rgba
    }
    NG2Fake.holdTicket(id, callback)
    return true
}
require(start(scanningMove).1 == nil, "pure_analysis_hold_public_start")
pump("pure_analysis_worker_reaches_hold", timeout: 12) {
    scanningLock.lock(); defer { scanningLock.unlock() }; return scanningHeld && scanningMoveID != 0
}
scanningLock.lock(); let scanningAt = scanningNotBefore, scanningID = scanningMoveID; scanningLock.unlock()
NG2RuntimeTestHooks.clock = { scanningAt }
NG2Fake.releaseTicket(scanningID)
let scanProgressDeadline = Date().addingTimeInterval(2)
while NG2Fake.paths().isEmpty && Date() < scanProgressDeadline { RunLoop.current.run(until: Date().addingTimeInterval(0.005)) }
require(NG2Fake.paths().count == 1, "pure_analysis_hold_does_not_block_final_MOVE")
require(runtime.hasLease && report(scanningMove)["workers_drained"]?.boolValue == false,
    "pure_analysis_worker_keeps_lease_until_actual_return")
let scanningCurrent = NG2Fake.virtualClock()
if scanningCurrent < scanningAt { NG2Fake.advance(scanningAt-scanningCurrent) }
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
cancel(scanningMove)
NG2RuntimeTestHooks.analysisRGBA = nil
scanningRelease.signal()
pump("pure_analysis_cancelled_worker_drained") { drained(scanningMove) }
let scanningSource = (report(scanningMove)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    .first { $0["id"]?.intValue == Int(scanningID) }?["source_capture_id"]?.intValue
require(NG2Fake.paths().count == 1 && scanningSource != nil &&
    ids(report(scanningMove)["recorded_capture_ids"]).contains(scanningSource!),
    "pure_analysis_cancel_keeps_one_synth_and_the_picture_of_its_step")
fixtureFailureSnapshot = nil
} // end case pure_analysis_hold

// This wait deliberately never pumps main: queued bootstrap work must stay
// queued while the independent watchdog and public status lane are exercised.
func waitWithoutMain(_ name: String, timeout: Double = 3, _ condition: () -> Bool) {
    let deadline = Date().addingTimeInterval(timeout)
    while !condition() && Date() < deadline { Thread.sleep(forTimeInterval: 0.005) }
    require(condition(), name)
}
final class WatchdogObservation {
    private let lock = NSLock()
    private var last: UInt64?
    func record(_ time: UInt64) { lock.lock(); last = time; lock.unlock() }
    func latest() -> UInt64? { lock.lock(); defer { lock.unlock() }; return last }
}
func observeWatchdog(_ id: String) -> WatchdogObservation {
    let observation = WatchdogObservation()
    NG2RuntimeTestHooks.afterWatchdogCheck = { checkedID, time in
        if checkedID == id { observation.record(time) }
    }
    return observation
}

func captureFailureRecord(_ id: String) -> [String: JSONValue]? { report(id)["capture_failure"]?.objectValue }
func recordHasNoFailure(_ id: String) -> Bool {
    let last = storedController(id)
    return !last.isEmpty && last["capture_failure"] == nil && last["dispatch_failure"] == nil
}
func failureRoundtrip(_ id: String) -> Bool {
    guard let expected = captureFailureRecord(id),
          let result = storedController(id)["capture_failure"]?.objectValue else { return false }
    let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
    guard let first = try? encoder.encode(expected), let second = try? encoder.encode(result) else { return false }
    return first == second
}
func captureFailureFixture(_ data: Data?, _ error: String?, stage: String, code: String) -> [String: JSONValue] {
    NG2Fake.reset(.reply)
    NG2Fake.lock.lock(); NG2Fake.replyData = data; NG2Fake.replyError = error; NG2Fake.lock.unlock()
    let id = identity()
    require(start(id).1 == nil, "capture_failure_fixture_start_"+code)
    pump("capture_failure_fixture_drained_"+code) { drained(id) }
    let snapshot = report(id), value = captureFailureRecord(id)
    require(NG2Fake.countRequests() == 1 && NG2Fake.countTouches() == 0 && snapshot["reason"]?.intValue == 20 &&
        snapshot["analyzed_capture_count"]?.intValue == 0 && snapshot["captures"]?.arrayValue?.isEmpty == true,
        "capture_failure_without_retry_input_or_success_trace_"+code)
    require(value?["capture_id"]?.intValue == 1 && value?["stage"]?.stringValue == stage &&
        value?["code"]?.stringValue == code && failureRoundtrip(id), "capture_failure_public_stage_code_"+code)
    return value!
}
if runsCase("capture_failure_bridge_codes") {
let bridgeFailures: [(String?, String)] = [
    (nil, "missing_data"), ("direct capture API unavailable", "api_unavailable"),
    ("direct capture session unavailable", "session_unavailable"),
    ("direct capture display unprepared", "display_unprepared"),
    ("direct capture request unavailable", "request_unavailable"),
    ("direct capture failed", "capture_failed"), ("direct capture bytes invalid", "bytes_invalid"),
    ("direct capture reply exception", "reply_exception"),
    ("direct capture request exception", "request_exception"),
    ("PRIVATE-UNEXPECTED-CAPTURE-ERROR", "other")]
for (error, code) in bridgeFailures {
    let value = captureFailureFixture(nil, error, stage: "reply", code: code)
    require(["encoded_bytes", "source_width", "source_height", "orientation"].allSatisfy { diagnosticIsNull(value[$0]) },
        "capture_failure_reply_unobserved_metadata_stays_null_"+code)
    let encoded = String(data: try! JSONEncoder().encode(value), encoding: .utf8)!
    require(!encoded.contains("PRIVATE") && !encoded.contains("direct capture"), "capture_failure_never_saves_bridge_text_"+code)
}
for (bytes, code) in [(Data(), "encoded_empty"), (Data(count: 8*1024*1024+1), "encoded_limit")] {
    let value = captureFailureFixture(bytes, nil, stage: "source", code: code)
    require(value["encoded_bytes"]?.intValue == bytes.count && diagnosticIsNull(value["source_width"]) &&
        diagnosticIsNull(value["source_height"]) && diagnosticIsNull(value["orientation"]),
        "capture_failure_source_bytes_and_unknown_metadata_"+code)
}
} // end case capture_failure_bridge_codes
if runsCase("capture_failure_incomplete_png") {
// ImageIO can accept a provisional source for incomplete bytes. Observe its
// actual factory boundary before choosing the expected production failure.
let incompleteBytes = Data([1, 2, 3])
let incompleteSource = CGImageSourceCreateWithData(incompleteBytes as CFData, nil)
let incompleteCode: String
if let source = incompleteSource {
    if CGImageSourceGetCount(source) != 1 { incompleteCode = "image_count" }
    else {
        require(CGImageSourceCreateImageAtIndex(source, 0, nil) == nil, "capture_failure_incomplete_bytes_fixture_has_no_image")
        incompleteCode = "image_create"
    }
} else { incompleteCode = "source_open" }
let incompleteFailure = captureFailureFixture(incompleteBytes, nil, stage: "source", code: incompleteCode)
require(incompleteFailure["encoded_bytes"]?.intValue == incompleteBytes.count,
    "capture_failure_incomplete_source_keeps_actual_encoded_size")
let invalidAspect = captureFailureFixture(NG2Fake.squarePNG, nil, stage: "metadata", code: "aspect")
require(invalidAspect["encoded_bytes"]?.intValue == NG2Fake.squarePNG.count &&
    invalidAspect["source_width"]?.intValue == 2 && invalidAspect["source_height"]?.intValue == 2 &&
    diagnosticIsNull(invalidAspect["orientation"]), "capture_failure_invalid_aspect_preserves_source_metadata")
} // end case capture_failure_incomplete_png

if runsCase("invalid_interval") {
NG2Fake.reset(.empty)
NG2RuntimeTestHooks.clock = { 1_000_000_000_000 }
let invalidInterval = identity()
require(start(invalidInterval).1 == nil, "capture_failure_interval_start")
pump("capture_failure_interval_drained") { drained(invalidInterval) }
let intervalFailure = captureFailureRecord(invalidInterval)
require(intervalFailure?["stage"]?.stringValue == "interval" && intervalFailure?["code"]?.stringValue == "invalid_interval" &&
    intervalFailure?["start_ns"]?.intValue == 1_000_000_000_000 && intervalFailure?["end_ns"]?.intValue == 1_000_000_000_000 &&
    diagnosticIsNull(intervalFailure?["encoded_bytes"]) && failureRoundtrip(invalidInterval),
    "capture_failure_equal_interval_is_preserved_without_retry")
} // end case invalid_interval

if runsCase("invalid_analysis") {
NG2Fake.reset(.pause)
let invalidAnalysis = identity()
diagnoseFixture(invalidAnalysis)
let untaggedSource = CGImageSourceCreateWithData(NG2Fake.pausePNG as CFData, nil)!
let untaggedProperties = CGImageSourceCopyPropertiesAtIndex(untaggedSource, 0, nil) as! [CFString: Any]
require(CGImageSourceGetCount(untaggedSource) == 1 && untaggedProperties[kCGImagePropertyOrientation] == nil,
    "capture_failure_PNG_fixture_has_no_EXIF_orientation")
NG2RuntimeTestHooks.analysisRGBA = { _ in Data() }
require(start(invalidAnalysis).1 == nil, "capture_failure_analysis_start")
pump("capture_failure_analysis_drained") { drained(invalidAnalysis) }
let analysisFailure = captureFailureRecord(invalidAnalysis)
require(analysisFailure?["stage"]?.stringValue == "analysis" && analysisFailure?["code"]?.stringValue == "invalid_rgba" &&
    analysisFailure?["capture_id"]?.intValue == 1 && analysisFailure?["encoded_bytes"]?.intValue == NG2Fake.pausePNG.count &&
    analysisFailure?["source_width"]?.intValue == 896 && analysisFailure?["source_height"]?.intValue == 414 &&
    diagnosticIsNull(analysisFailure?["orientation"]) && failureRoundtrip(invalidAnalysis) && NG2Fake.countTouches() == 0,
    "capture_failure_real_C_analysis_rejection_is_reported")
} // end case invalid_analysis

if runsCase("oriented_analysis") {
NG2Fake.reset(.reply)
let portraitBytes = NG2Fake.portraitTIFF
let portraitSource = CGImageSourceCreateWithData(portraitBytes as CFData, nil)!
let portraitProperties = CGImageSourceCopyPropertiesAtIndex(portraitSource, 0, nil) as! [CFString: Any]
require(CGImageSourceGetCount(portraitSource) == 1 &&
    (portraitProperties[kCGImagePropertyPixelWidth] as? NSNumber)?.intValue == 414 &&
    (portraitProperties[kCGImagePropertyPixelHeight] as? NSNumber)?.intValue == 896 &&
    (portraitProperties[kCGImagePropertyOrientation] as? NSNumber)?.intValue == 8,
    "capture_failure_EXIF8_fixture_serializes_real_orientation")
NG2Fake.lock.lock(); NG2Fake.replyData = portraitBytes; NG2Fake.lock.unlock()
NG2RuntimeTestHooks.analysisRGBA = { _ in Data() }
let orientedAnalysis = identity()
diagnoseFixture(orientedAnalysis)
require(start(orientedAnalysis).1 == nil, "capture_failure_EXIF8_analysis_start")
pump("capture_failure_EXIF8_analysis_drained") { drained(orientedAnalysis) }
let orientedFailure = captureFailureRecord(orientedAnalysis)
require(orientedFailure?["stage"]?.stringValue == "analysis" && orientedFailure?["code"]?.stringValue == "invalid_rgba" &&
    orientedFailure?["encoded_bytes"]?.intValue == portraitBytes.count &&
    orientedFailure?["source_width"]?.intValue == 414 && orientedFailure?["source_height"]?.intValue == 896 &&
    orientedFailure?["orientation"]?.intValue == 8 && failureRoundtrip(orientedAnalysis) && NG2Fake.countTouches() == 0,
    "capture_failure_analysis_preserves_observed_EXIF8")
fixtureFailureSnapshot = nil
} // end case oriented_analysis

// Change only the generation after decoding failed and before its production
// commit. Cancellation and owner checks remain true at that exact boundary.
if runsCase("old_failure_generation") {
NG2Fake.reset(.reply)
let oldFailureGeneration = identity()
NG2Fake.lock.lock(); NG2Fake.replyError = "direct capture failed"; NG2Fake.lock.unlock()
var generationChangedWhileActive = false
NG2RuntimeTestHooks.beforeCaptureFailureCommit = { id in
    require(id == oldFailureGeneration, "capture_failure_generation_fixture_identity")
    let old = runtime.testGeneration(id)!
    let current = runtime.testGeneration(id, advance: true)!
    generationChangedWhileActive = current == old+1 && report(id)["cancel_requested"]?.boolValue == false && !RemoteSession.shared.paused
    NG2RuntimeTestHooks.beforeCaptureFailureCommit = nil
}
require(start(oldFailureGeneration).1 == nil, "capture_failure_generation_start")
pump("capture_failure_generation_drained") { drained(oldFailureGeneration) }
require(generationChangedWhileActive, "capture_failure_generation_fixture_changes_only_generation")
require(diagnosticIsNull(report(oldFailureGeneration)["capture_failure"]) &&
    recordHasNoFailure(oldFailureGeneration),
    "capture_failure_generation_only_revocation_does_not_publish")
} // end case old_failure_generation

if runsCase("failure_revoked") {
for revoked in ["cancel", "owner"] {
    NG2Fake.reset(.reply)
    NG2Fake.lock.lock(); NG2Fake.replyError = "direct capture failed"; NG2Fake.lock.unlock()
    let id = identity()
    NG2RuntimeTestHooks.beforeCaptureFailureCommit = { expected in
        require(expected == id, "capture_failure_revocation_fixture_identity_"+revoked)
        if revoked == "cancel" { runtime.testCancelRun(id) }
        else { RemoteSession.shared.paused = true }
        NG2RuntimeTestHooks.beforeCaptureFailureCommit = nil
    }
    require(start(id).1 == nil, "capture_failure_revocation_start_"+revoked)
    pump("capture_failure_revocation_drained_"+revoked) { drained(id) }
    require(diagnosticIsNull(report(id)["capture_failure"]) && NG2Fake.countTouches() == 0,
        "capture_failure_revoked_commit_never_publishes_"+revoked)
    RemoteSession.shared.paused = false
    require(recordHasNoFailure(id),
        "capture_failure_revoked_record_stays_null_"+revoked)
}
} // end case failure_revoked

// Competing failures exercise the real first-only gate while a daemon request
// is held. Setup submits A and B; only the report and the last record determine success.
if runsCase("first_failure_wins") {
NG2Fake.reset(.hold)
let firstFailure = identity()
require(start(firstFailure).1 == nil, "capture_failure_first_start")
pump("capture_failure_first_request_held") { NG2Fake.countRequests() == 1 }
let firstGeneration = runtime.testGeneration(firstFailure)!
let failureA = NG2Raster.Failure(stage: .metadata, code: .orientation, encodedBytes: 4,
    sourceWidth: 0, sourceHeight: -1, orientation: 9)
let failureB = NG2Raster.Failure(stage: .source, code: .sourceOpen, encodedBytes: 3)
require(runtime.testCommitFailure(firstFailure, generation: firstGeneration, captureID: 11, start: 10, end: 9, failure: failureA),
    "capture_failure_first_A_fixture_committed")
let secondAccepted = runtime.testCommitFailure(firstFailure, generation: firstGeneration, captureID: 12, start: 20, end: 21, failure: failureB)
let firstRecord = captureFailureRecord(firstFailure)
require(!secondAccepted && firstRecord?["capture_id"]?.intValue == 11 && firstRecord?["code"]?.stringValue == "orientation" &&
    firstRecord?["source_width"]?.intValue == 0 && firstRecord?["source_height"]?.intValue == -1 && firstRecord?["orientation"]?.intValue == 9,
    "capture_failure_first_record_is_immutable")
let nextFailureGeneration = runtime.testGeneration(firstFailure, advance: true)!
let staleAccepted = runtime.testCommitFailure(firstFailure, generation: firstGeneration, captureID: 13, start: 30, end: 31, failure: failureB)
let laterAccepted = runtime.testCommitFailure(firstFailure, generation: nextFailureGeneration, captureID: 14, start: 40, end: 41, failure: failureB)
require(!staleAccepted && !laterAccepted && captureFailureRecord(firstFailure)?["capture_id"]?.intValue == 11,
    "capture_failure_later_generations_do_not_replace_first_record")
cancelDrain(firstFailure)
require(failureRoundtrip(firstFailure), "capture_failure_first_record_survives_drain_and_results")
} // end case first_failure_wins

// The cancellation is deliberately placed after the capture loop's outer
// condition and before its admission lock. This catches deletion at the actual
// production capture call site, not merely a helper's standalone behavior.
var captureRace = ""
if runsCase("capture_admission_race") {
NG2Fake.reset(.empty)
captureRace = identity()
NG2RuntimeTestHooks.beforeCaptureAdmission = {
    runtime.testCancelRun(captureRace)
    NG2RuntimeTestHooks.beforeCaptureAdmission = nil
}
require(start(captureRace).1 == nil, "capture_race_start")
pump("capture_cancel_drained") { drained(captureRace) }
require(NG2Fake.countRequests() == 0 && NG2Fake.countTouches() == 0, "cancel_between_loop_and_admission_no_capture")
} // end case capture_admission_race

if runsCase("ticket_race") {
NG2Fake.reset(.pause)
let ticketRace = identity()
NG2RuntimeTestHooks.beforeMainAdmission = {
    cancel(ticketRace)
    NG2RuntimeTestHooks.beforeMainAdmission = nil
}
require(start(ticketRace).1 == nil, "ticket_race_start")
pump("main_cancel_drained") { drained(ticketRace) }
require(NG2Fake.countRequests() > 0 && NG2Fake.countTouches() == 0, "production_capture_C_ticket_main_cancel_no_synth")
} // end case ticket_race

// Time can advance after main was entered while its final admission lock is
// pending. The authorization must sample the clock at begin, not before it.
if runsCase("stale_main_clock") {
NG2Fake.reset(.pause)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
let staleMainClock = identity()
var advancedAtAdmission = false
NG2RuntimeTestHooks.beforeMainAuthority = {
    let events = report(staleMainClock)["events"]?.arrayValue ?? []
    let deadline = events.last?.objectValue?["deadline_ns"]?.intValue ?? 0
    let current = NG2Fake.virtualClock()
    require(deadline > 0 && UInt64(deadline) >= current, "main_clock_fixture_ticket_still_valid")
    NG2Fake.advance(UInt64(deadline)-current+1)
    advancedAtAdmission = true
    NG2RuntimeTestHooks.beforeMainAuthority = nil
}
require(start(staleMainClock).1 == nil, "main_clock_start")
pump("main_clock_admission_completed") {
    advancedAtAdmission && report(staleMainClock)["main_ticket_outstanding"]?.boolValue == false
}
require(NG2Fake.countTouches() == 0, "expired_during_main_admission_no_synth")
cancelDrain(staleMainClock)
} // end case stale_main_clock

// An image decoded and analyzed before cancellation is still untrusted when
// its result is committed afterwards. Such results must not reach C or export.
if runsCase("analysis_commit_revoked") {
for revoked in ["cancel", "owner"] {
    NG2Fake.reset(.pause)
    let analysisRace = identity()
    let ownerWatchdog = revoked == "owner" ? TestOwnerWatchdogFence(analysisRace) : nil
    NG2RuntimeObserveTestHooks.beforeObserve = { NG2Fake.enterObserveBoundary() }
    NG2RuntimeObserveTestHooks.afterObserve = { NG2Fake.leaveObserveBoundary() }
    NG2RuntimeTestHooks.beforeAnalysisCommit = {
        if revoked == "cancel" { runtime.testCancelRun(analysisRace) }
        // Pause is visible before its off-lock notification is delivered.
        else { ownerWatchdog!.park(); RemoteSession.shared.paused = true }
        NG2RuntimeTestHooks.beforeAnalysisCommit = nil
    }
    require(start(analysisRace).1 == nil, "analysis_race_start_"+revoked)
    pump("analysis_race_drained_"+revoked) { drained(analysisRace) }
    let snapshot = report(analysisRace)
    require(snapshot["accepted_frames"]?.intValue == 0 && snapshot["analyzed_capture_count"]?.intValue == 0 &&
        ids(snapshot["recent_capture_ids"]).isEmpty, "revoked_analysis_never_observed_or_retained_"+revoked)
    require(NG2Fake.countTouches() == 0, "revoked_analysis_no_input_"+revoked)
    let boundaries = NG2Fake.observeBoundaries()
    require(snapshot["captures"]?.arrayValue?.isEmpty == true && boundaries == (0, 0),
        "revoked_analysis_never_publishes_capture_or_observe_start_"+revoked)
    RemoteSession.shared.paused = false
    ownerWatchdog?.finish()
    require(ids(report(analysisRace)["recorded_capture_ids"]).isEmpty, "revoked_analysis_is_not_in_the_record_"+revoked)
}
} // end case analysis_commit_revoked

// A generation replacement alone revokes the analyzed frame. Keep the next
// capture outside admission until the actual cycle has rejected this one;
// cancellation used for drain happens only after observing that rejection.
if runsCase("observe_generation_race") {
NG2Fake.reset(.pause)
let observeGenerationRace = identity()
let releaseGenerationCapture = DispatchSemaphore(value: 0)
var observeGenerationRevoked = false
var observeGenerationProcessed = false
NG2RuntimeTestHooks.beforeCaptureAdmission = {
    if NG2Fake.countRequests() > 0 { releaseGenerationCapture.wait() }
}
NG2RuntimeTestHooks.beforeAnalysisCommit = {
    _ = runtime.testGeneration(observeGenerationRace, advance: true)
    NG2Fake.lock.lock(); observeGenerationRevoked = true; NG2Fake.lock.unlock()
    NG2RuntimeTestHooks.beforeAnalysisCommit = nil
}
NG2RuntimeTestHooks.beforeControlTick = {
    NG2Fake.lock.lock()
    if observeGenerationRevoked { observeGenerationProcessed = true }
    NG2Fake.lock.unlock()
}
NG2RuntimeObserveTestHooks.beforeObserve = { NG2Fake.enterObserveBoundary() }
NG2RuntimeObserveTestHooks.afterObserve = { NG2Fake.leaveObserveBoundary() }
require(start(observeGenerationRace).1 == nil, "observe_start_generation_fixture_start")
pump("observe_start_generation_actual_cycle_processed") {
    NG2Fake.lock.lock(); defer { NG2Fake.lock.unlock() }; return observeGenerationProcessed
}
let observeGenerationSnapshot = report(observeGenerationRace)
let observeGenerationBoundaries = NG2Fake.observeBoundaries()
require(observeGenerationSnapshot["cancel_requested"]?.boolValue == false &&
    observeGenerationSnapshot["accepted_frames"]?.intValue == 0 &&
    observeGenerationSnapshot["analyzed_capture_count"]?.intValue == 0 &&
    observeGenerationSnapshot["captures"]?.arrayValue?.isEmpty == true &&
    observeGenerationBoundaries == (0, 0),
    "generation_only_revoked_analysis_never_publishes_capture_or_observe_start")
cancel(observeGenerationRace)
releaseGenerationCapture.signal()
pump("observe_start_generation_public_drain") { drained(observeGenerationRace) }
require(ids(report(observeGenerationRace)["recorded_capture_ids"]).isEmpty && NG2Fake.countTouches() == 0,
    "generation_only_revoked_analysis_is_not_in_the_record_and_sends_nothing")
} // end case observe_generation_race

// The real foreground PID lookup performs synchronous XCTest IPC. Holding it
// must leave the status of the campaign and its cancellation responsive.
if runsCase("held_foreground_query") {
NG2Fake.reset(.pause)
let heldForeground = identity()
let enteredForeground = DispatchSemaphore(value: 0)
let releaseForeground = DispatchSemaphore(value: 0)
let finishedForegroundProbe = DispatchSemaphore(value: 0)
let foregroundProbeLock = NSLock()
var foregroundProbeResponsive = false
NG2RuntimeTestHooks.beforeMainAdmission = {
    NG2Fake.lock.lock()
    NG2Fake.beforeForegroundQuery = {
        NG2Fake.lock.lock(); NG2Fake.beforeForegroundQuery = nil; NG2Fake.lock.unlock()
        enteredForeground.signal()
        _ = releaseForeground.wait(timeout: .now()+2)
    }
    NG2Fake.lock.unlock()
    NG2RuntimeTestHooks.beforeMainAdmission = nil
    DispatchQueue.global().async {
        let entered = enteredForeground.wait(timeout: .now()+2) == .success
        let statusDone = DispatchSemaphore(value: 0)
        let cancelDone = DispatchSemaphore(value: 0)
        DispatchQueue.global().async { _ = campaignStatus(heldForeground); statusDone.signal() }
        DispatchQueue.global().async { cancel(heldForeground); cancelDone.signal() }
        let statusImmediate = statusDone.wait(timeout: .now()+0.25) == .success
        let cancelImmediate = cancelDone.wait(timeout: .now()+0.25) == .success
        foregroundProbeLock.lock()
        foregroundProbeResponsive = entered && statusImmediate && cancelImmediate
        foregroundProbeLock.unlock()
        releaseForeground.signal()
        finishedForegroundProbe.signal()
    }
}
require(start(heldForeground).1 == nil, "foreground_IPC_hold_start")
pump("foreground_IPC_hold_drained") { drained(heldForeground) }
require(finishedForegroundProbe.wait(timeout: .now()+2) == .success, "foreground_IPC_probe_finished")
foregroundProbeLock.lock(); let foregroundResponsive = foregroundProbeResponsive; foregroundProbeLock.unlock()
require(foregroundResponsive, "foreground_IPC_hold_keeps_status_cancel_nonblocking")
require(NG2Fake.countTouches() == 0, "foreground_IPC_hold_cancel_no_late_synth")
} // end case held_foreground_query

// Both slow foreground IPC itself and delay after its result invalidate the
// sampled authority, even when cancellation and owner flags remain unchanged.
if runsCase("old_authority") {
for delayed in ["query", "gate"] {
    NG2Fake.reset(.pause)
    NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
    let oldAuthority = identity()
    NG2RuntimeTestHooks.beforeMainAdmission = {
        if delayed == "query" {
            NG2Fake.lock.lock()
            NG2Fake.beforeForegroundQuery = {
                NG2Fake.lock.lock(); NG2Fake.beforeForegroundQuery = nil; NG2Fake.lock.unlock()
                NG2Fake.advance(1_000_000_001)
            }
            NG2Fake.lock.unlock()
        } else {
            NG2RuntimeTestHooks.afterForegroundQuery = {
                NG2Fake.advance(1_000_000_001)
                NG2RuntimeTestHooks.afterForegroundQuery = nil
            }
        }
        NG2RuntimeTestHooks.beforeMainAdmission = nil
    }
    require(start(oldAuthority).1 == nil, "authority_age_start_"+delayed)
    pump("authority_age_drained_"+delayed) { drained(oldAuthority) }
    require(report(oldAuthority)["reason"]?.intValue == 7 && NG2Fake.countTouches() == 0,
        "authority_sample_over_1s_no_synth_"+delayed)
}
} // end case old_authority

// Fresh main-thread authority checks are made after a ticket has already been
// reserved, and cancel before any synth rather than planning a cleanup input.
if runsCase("authority_loss") {
for lost in ["foreground", "lock", "owner"] {
    NG2Fake.reset(.pause)
    let authority = identity()
    NG2RuntimeTestHooks.beforeMainAdmission = {
        if lost == "foreground" { NG2Fake.lock.lock(); NG2Fake.frontPID = 0; NG2Fake.lock.unlock() }
        else if lost == "lock" { LockStateMonitor.monitor.isLocked = true }
        else { RemoteSession.shared.paused = true }
        NG2RuntimeTestHooks.beforeMainAdmission = nil
    }
    require(start(authority).1 == nil, "authority_start_"+lost)
    pump("authority_drained_"+lost) { drained(authority) }
    let reason = lost == "foreground" ? 3 : (lost == "lock" ? 4 : 5)
    require(report(authority)["reason"]?.intValue == reason && NG2Fake.countTouches() == 0,
        "final_authority_loss_no_synth_or_cleanup_"+lost)
}
} // end case authority_loss

if runsCase("queued_bootstrap_cancel") {
NG2Fake.reset(.empty)
let queued = identity()
require(start(queued).1 == nil, "queued_start")
waitWithoutMain("queued_bootstrap_fixture_reached_main_barrier") { report(queued)["main_ticket_outstanding"]?.boolValue == true }
require(runtime.leaseError("gesture") != nil && runtime.leaseError("device_info") != nil, "legacy_UI_receipt_blocked")
require(campaignStatus(queued).1 == nil, "status_answers_while_main_not_pumped")
cancel(queued)
pump("queued_cancel_drained") { drained(queued) }
require(NG2Fake.countActivations() == 0 && NG2Fake.countRequests() == 0, "queued_bootstrap_cancel_no_late_activation")
} // end case queued_bootstrap_cancel

if runsCase("readonly_status_heartbeat") {
NG2Fake.reset(.empty)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
let readOnly = identity()
let readOnlyWatchdog = observeWatchdog(readOnly)
require(start(readOnly).1 == nil, "readonly_start")
waitWithoutMain("readonly_watchdog_fixture_started") { readOnlyWatchdog.latest() != nil }
NG2Fake.advance(6_000_000_000)
require(campaignStatus(readOnly, keepalive: false).1 == nil, "readonly_status")
waitWithoutMain("readonly_watchdog_cancel_observed_without_main") { report(readOnly)["cancel_requested"]?.boolValue == true }
require(report(readOnly)["cancel_requested"]?.boolValue == true, "status_without_keepalive_does_not_extend_watchdog")
pump("readonly_drained") { drained(readOnly) }
require(report(readOnly)["reason"]?.intValue == 19 && NG2Fake.countActivations() == 0, "heartbeat_stops_queued_bootstrap")
} // end case readonly_status_heartbeat

if runsCase("explicit_keepalive") {
NG2Fake.reset(.empty)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
let alive = identity()
let aliveWatchdog = observeWatchdog(alive)
require(start(alive).1 == nil, "keepalive_start")
waitWithoutMain("keepalive_watchdog_fixture_started") { aliveWatchdog.latest() != nil }
// Establish the heartbeat origin after startup scheduling has completed.
require(campaignStatus(alive).1 == nil, "keepalive_fixture_heartbeat_origin")
// Renew before expiry; advancing beyond expiry before sending the renewal
// would race the independent watchdog and legitimately allow cancellation.
NG2Fake.advance(4_000_000_000)
require(campaignStatus(alive).1 == nil, "explicit_keepalive")
NG2Fake.advance(2_000_000_000)
let aliveCheckAfter = NG2Fake.virtualClock()
waitWithoutMain("active_keepalive_watchdog_checked_after_advance") {
    aliveWatchdog.latest().map { $0 >= aliveCheckAfter } ?? false
}
require(report(alive)["cancel_requested"]?.boolValue == false, "active_explicit_keepalive_renews")
cancelDrain(alive)
} // end case explicit_keepalive

if runsCase("hard_session_limit") {
NG2Fake.reset(.empty)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
let hardLimit = identity()
let hardLimitWatchdog = observeWatchdog(hardLimit)
require(start(hardLimit).1 == nil, "session_limit_start")
waitWithoutMain("hard_limit_watchdog_fixture_started") { hardLimitWatchdog.latest() != nil }
NG2Fake.advance(181_000_000_000)
keepAlive(hardLimit)
waitWithoutMain("hard_limit_watchdog_cancel_observed_without_main") { report(hardLimit)["cancel_requested"]?.boolValue == true }
require(report(hardLimit)["cancel_requested"]?.boolValue == true, "hard_session_limit_despite_keepalive")
pump("hard_limit_drained") { drained(hardLimit) }
require(report(hardLimit)["reason"]?.intValue == 15 && NG2Fake.countActivations() == 0, "independent_limit_prevents_late_activation")
} // end case hard_session_limit

if runsCase("capture_timeout") {
NG2Fake.reset(.hold)
let timeout = identity()
require(start(timeout).1 == nil, "capture_timeout_start")
pump("one_capture_started") { NG2Fake.countRequests() == 1 }
pump("capture_timeout_invalidates_generation", timeout: 4) { captureFailureRecord(timeout)?["code"]?.stringValue == "timeout" }
require(!drained(timeout) && runtime.hasLease, "outstanding_daemon_keeps_lease")
require(call("necro_native_start", identity()).1 != nil, "new_run_refused_before_capture_drain")
require(call("necro_native_start", timeout).1 == nil && NG2Fake.countRequests() == 1, "same_run_idempotent_no_second_worker")
cancelDrain(timeout)
require(captureFailureRecord(timeout)?["stage"]?.stringValue == "reply" && failureRoundtrip(timeout), "capture_timeout_is_in_the_last_record")
} // end case capture_timeout

if runsCase("owner_pause_admission") {
NG2Fake.reset(.empty)
let paused = identity()
NG2RuntimeTestHooks.beforeCaptureAdmission = {
    RemoteSession.shared.paused = true; runtime.ownerChanged()
    NG2RuntimeTestHooks.beforeCaptureAdmission = nil
}
require(start(paused).1 == nil, "owner_pause_start")
pump("owner_pause_drained") { drained(paused) }
require(NG2Fake.countRequests() == 0 && NG2Fake.countTouches() == 0, "owner_pause_between_capture_loop_and_admission")
require(irregular(paused, "manifest").1 != nil, "paused_owner_cannot_export_images")
RemoteSession.shared.paused = false
} // end case owner_pause_admission

if runsCase("legacy_stream_drain") {
NG2Fake.reset(.empty)
require(runtime.beginStreamCapture(), "legacy_stream_admitted_before_run")
let legacy = identity()
require(start(legacy).1 == nil, "legacy_drain_start")
require(!runtime.beginStreamCapture(), "new_stream_capture_suspended")
RunLoop.current.run(until: Date().addingTimeInterval(0.05))
require(NG2Fake.countRequests() == 0, "native_waits_for_preexisting_capture")
cancel(legacy)
runtime.endStreamCapture()
pump("legacy_capture_drained") { drained(legacy) }
} // end case legacy_stream_drain

// A legacy daemon wait can finish before the actual daemon request. Native
// admission must remain blocked by that actual pending callback count.
if runsCase("legacy_actual_reply") {
NG2Fake.reset(.empty)
NG2Fake.lock.lock(); NG2Fake.pending = 1; NG2Fake.lock.unlock()
let legacyTimeout = identity()
require(start(legacyTimeout).1 != nil, "legacy_timeout_actual_request_blocks_native_run")
NG2Fake.lock.lock(); NG2Fake.pending = 0; NG2Fake.lock.unlock()
require(call("necro_native_start", legacyTimeout).1 == nil, "legacy_actual_reply_allows_new_run")
cancelDrain(legacyTimeout)
} // end case legacy_actual_reply

// Run real perception, beat fitting, BFS, timed direction input, translated
// motion observation and goods holding against procedural (non-device) frames.
// One run of the walk world: a single real step, then the holding PAUSE at the goods.
// With marks, the phone is held as the first one says and is turned to the second one right after the step.
func startWalk(marks: (Int, Int)? = nil) -> String {
    NG2Fake.reset(.walk)
    NG2Fake.lock.lock(); NG2Fake.phoneMark = marks?.0; NG2Fake.phoneMarkAfterStep = marks?.1; NG2Fake.lock.unlock()
    let walk = identity()
    diagnoseFixture(walk)
    NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
    NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
    alignInitialFixtureMove(walk, withinWindow: true)
    NG2RuntimeTestHooks.beforeMainAuthority = { admitFirstFixtureMove(walk) }
    NG2RuntimeTestHooks.scheduleTicket = { id, callback in
        let current = report(walk)
        let events = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        guard current["inputs"]?.intValue == 0,
            events.contains(where: { $0["id"]?.intValue == Int(id) && $0["kind"]?.intValue == 4 }) else { return false }
        // Test real C begin/main admission without depending on a GCD timer wake
        // landing in a 10ms window while unrelated fixture analysis is queued.
        callback()
        return true
    }
    require(start(walk).1 == nil, "native_walk_start")
    pump("native_walk_first_input", timeout: 12) {
        let snapshot = keepAlive(walk)
        return (snapshot["inputs"]?.intValue ?? 0) >= 1 || snapshot["workers_drained"]?.boolValue == true
    }
    return walk
}
func finishWalk(_ walk: String) {
    pump("native_walk_goods_hold_drained", timeout: 8) {
        keepAlive(walk)
        return drained(walk)
    }
}
if runsCase("native_walk") {
let walk = startWalk()
let paths = NG2Fake.paths()
var validDirectionPath = paths.count == 1
if let fingers = paths.first, fingers.count == 1, let finger = fingers.first, finger.count == 2 {
    validDirectionPath = validDirectionPath && finger[0].point == CGPoint(x: 290, y: 838)
    validDirectionPath = validDirectionPath && finger[1].point == finger[0].point
    validDirectionPath = validDirectionPath && finger[0].t == 0 && finger[1].t == 0.05
} else { validDirectionPath = false }
require(validDirectionPath, "native_walk_uses_single_50ms_direction_gesture")
finishWalk(walk)
let walked = report(walk)
require(walked["moves"]?.intValue == 1 && walked["inputs"]?.intValue == 1 &&
    walked["lead_confirmed"]?.intValue == 1 && walked["goods"]?.intValue == 1 && walked["paused"]?.intValue == 1,
    "native_walk_real_perception_fit_BFS_motion_goods_pause")
require(walked["terminal"]?.intValue == 1 && walked["ended"]?.boolValue == true, "native_walk_completed")
let taps = NG2Fake.taps()
require(taps.count == 1 && taps.first == CGPoint(x: 390, y: 448) && NG2Fake.countTouches() == 2,
    "native_walk_one_direction_one_holding_pause")
let movementEvents = (walked["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.filter { $0["kind"]?.intValue == 4 }
require(movementEvents.count == 1 && movementEvents.first?["outcome"]?.intValue == 2 &&
    (movementEvents.first?["observed_capture_id"]?.intValue ?? 0) > 0, "native_walk_ACK_has_motion_observation")
let walkKept = ids(walked["recorded_capture_ids"])
require(walkKept.count >= 4 && walkKept.isSuperset(of: movementEvents.flatMap {
    [$0["source_capture_id"]?.intValue, $0["observed_capture_id"]?.intValue].compactMap { $0 } }) &&
    walkKept.contains(walked["last_capture_id"]?.intValue ?? 0), "native_walk_initial_motion_goods_stop_images_recorded")
fixtureFailureSnapshot = nil
} // end case native_walk

// The phone is turned round in the middle of a run (TEST180): the game and its buttons turn with it, the points of
// the glass do not. Every touch goes to where the button is now, and the run reaches its end as with a phone at rest.
func finishTurnedWalk(_ walk: String, step: CGPoint, pause: CGPoint) {
    require(NG2Fake.paths().first?.first?.map { $0.point } == [step, step], "turned_phone_step_goes_to_the_button")
    pump("turned_phone_pause_is_sent", timeout: 8) { keepAlive(walk); return !NG2Fake.taps().isEmpty }
    require(NG2Fake.taps() == [pause], "turned_phone_pause_goes_to_the_button")
    finishWalk(walk)
    let walked = report(walk)
    require(walked["moves"]?.intValue == 1 && walked["goods"]?.intValue == 1 && walked["paused"]?.intValue == 1,
        "turned_phone_run_goes_on")
    let marks = ids(walked["recorded_capture_ids"]).compactMap { capture -> Int? in
        let file = NG2RuntimeCycleTestHooks.spoolRoot!.appendingPathComponent("NGG2Cycles").appendingPathComponent(walk)
            .appendingPathComponent(String(format: "frame-%016llx.json", UInt64(capture)))
        guard let data = try? Data(contentsOf: file),
            let saved = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
        return (saved["metadata"] as? [String: Any])?["orientation"] as? Int
    }
    require(Set(marks) == [8, 6], "turned_phone_is_in_the_record")
    fixtureFailureSnapshot = nil
}
if runsCase("turned_phone") { finishTurnedWalk(startWalk(marks: (8, 6)), step: CGPoint(x: 290, y: 838), pause: CGPoint(x: 24, y: 448)) }
if runsCase("turned_back_phone") { finishTurnedWalk(startWalk(marks: (6, 8)), step: CGPoint(x: 124, y: 58), pause: CGPoint(x: 390, y: 448)) }

// The same procedural world is genuinely UNKNOWN at35px and MOVED at36px.
// Keep the holding PAUSE callback queued while later FLOOR images evict the
// first ambiguous observation from recent4; only cumulative event pins save it.
if runsCase("subtile_motion") {
NG2Fake.reset(.walk)
let subtile = identity()
diagnoseFixture(subtile)
NG2Fake.lock.lock(); NG2Fake.walkPixelInset = 1; NG2Fake.walkGoodsEnabled = false; NG2Fake.lock.unlock()
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
NG2RuntimeTestHooks.beforeCaptureAdmission = {
    let pendingWait = report(subtile)["motion_wait"]?.objectValue ?? [:]
    NG2Fake.lock.lock(); let explicitBoundary = NG2Fake.boundaryClockChange != nil; NG2Fake.lock.unlock()
    if pendingWait["active"]?.boolValue == true && !explicitBoundary {
        // Each scripted 35px/36px transition depends on the previous public
        // C assessment. Do not let the producer render three 35px frames
        // while its first UNKNOWN is still being cached on controlQueue.
        let previousRequest = NG2Fake.countRequests()
        let end = Date().addingTimeInterval(2)
        func previousAssessmentPublished() -> Bool {
            let snapshot = report(subtile)
            guard let capture = snapshot["captures"]?.arrayValue?.last?.objectValue,
                (capture["id"]?.intValue ?? 0) >= previousRequest else { return false }
            // Capture rows are appended before the C status/cache projection.
            // An eligible stable matching-prefix frame must also reach that
            // latter snapshot. Stable captures from before the ACK can still
            // have an old prefix and be legitimately discarded by C.
            let eligible = capture["stable"]?.boolValue == true &&
                capture["completed_prefix_end"] == snapshot["last_completed_id"]
            return !eligible ||
                (snapshot["last_capture_id"]?.intValue ?? 0) >= previousRequest
        }
        var committed = previousAssessmentPublished()
        while !committed && Date() < end {
            Thread.sleep(forTimeInterval: 0.001)
            committed = previousAssessmentPublished()
        }
        require(committed, "subtile_previous_assessment_is_public_before_rendering_followup")
    }
    test174_captureBoundary()
    let current = report(subtile)
    let wait = current["motion_wait"]?.objectValue ?? [:]
    if wait["active"]?.boolValue == true && wait["attempts"]?.intValue == 1 {
        require(wait["last_motion"]?.intValue == 0 && current["input_state"]?.intValue == 3 &&
            NG2Fake.paths().count == 1, "subtile_UNKNOWN_ACK_wait_has_no_followup_MOVE")
        let assessmentEvent = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.first {
            $0["id"] == wait["command_id"]
        }
        require(assessmentEvent?["kind"]?.intValue == 4 && assessmentEvent?["outcome"]?.intValue == 2 &&
            assessmentEvent?["motion"]?.intValue == 0 &&
            assessmentEvent?["observed_capture_id"] == wait["last_capture_id"],
            "motion_first_UNKNOWN_event_reference_matches_assessment")
        NG2Fake.lock.lock()
        if NG2Fake.firstUnknownID == 0 { NG2Fake.firstUnknownID = UInt64(wait["last_capture_id"]!.intValue!) }
        NG2Fake.walkPixelInset = 0
        // Reveal goods in the very same full36px frame. Enabling them only
        // after moves1 was published could lose the next dispatch race.
        NG2Fake.walkGoodsEnabled = true
        NG2Fake.lock.unlock()
        NG2RuntimeTestHooks.beforeControlTick = {
            let snapshot = report(subtile), resolved = report(subtile)["motion_wait"]?.objectValue ?? [:]
            guard snapshot["moves"]?.intValue == 1 else { return }
            require(resolved["active"]?.boolValue == false && (resolved["attempts"]?.intValue ?? 0) >= 2 &&
                resolved["last_motion"]?.intValue == 1, "subtile_original_ACK_query_resolves_after_UNKNOWN")
            NG2Fake.lock.lock(); NG2Fake.subtileResolvedWait = true; NG2Fake.lock.unlock()
            NG2RuntimeTestHooks.beforeControlTick = nil
        }
    }
}
alignInitialFixtureMove(subtile, withinWindow: true)
NG2RuntimeTestHooks.beforeMainAuthority = { admitFirstFixtureMove(subtile) }
scheduleFirstFixtureMove(subtile, holdingPause: true)
require(start(subtile).1 == nil, "subtile_walk_start")
pump("subtile_UNKNOWN_then_MOVED_and_goods_holding_pause", timeout: 12) {
    let current = keepAlive(subtile)
    NG2Fake.lock.lock(); let held = !NG2Fake.heldTickets.isEmpty, unknownID = Int(NG2Fake.firstUnknownID); NG2Fake.lock.unlock()
    let recent = ids(current["recent_capture_ids"])
    return held && unknownID > 0 && recent.count == 4 && !recent.contains(unknownID) && current["moves"]?.intValue == 1
}
let subtileReport = report(subtile)
NG2Fake.lock.lock()
let subtileUnknownID = Int(NG2Fake.firstUnknownID), subtileTickets = Array(NG2Fake.heldTickets.keys), subtileResolved = NG2Fake.subtileResolvedWait
NG2Fake.lock.unlock()
let subtileMove = (subtileReport["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.first { $0["kind"]?.intValue == 4 }
require(subtileResolved && subtileMove?["motion"]?.intValue == 1 && subtileReport["inputs"]?.intValue == 1 && NG2Fake.paths().count == 1,
    "subtile_36px_confirms_original_ACK_without_extra_MOVE")
cancel(subtile)
for id in subtileTickets { NG2Fake.releaseTicket(id) }
pump("subtile_held_callback_drained") { drained(subtile) }
require(ids(report(subtile)["recorded_capture_ids"]).contains(subtileUnknownID), "motion_first_UNKNOWN_frame_pinned_beyond_recent_window")
fixtureFailureSnapshot = nil
} // end case subtile_motion

// Cross the original motion deadline before committing an analyzed image,
// while its request and analysis end remain before it. The next production tick
// must use its actual clock. A second tick may never repair a missed first one.
if runsCase("motion_deadline_late") {
// Two places must use the actual clock. Since TEST061 the observation commit
// itself ends an expired wait, so a crossing before that commit never reaches
// the tick's own check: the second pass crosses after the commit, before the tick.
for crossAtTick in [false, true] {
var crossBeforeTick: (() -> Void)?
NG2Fake.reset(.walk)
let motionLate = identity()
diagnoseFixture(motionLate)
NG2Fake.lock.lock(); NG2Fake.walkPixelInset = 1; NG2Fake.walkGoodsEnabled = false; NG2Fake.lock.unlock()
// Host scheduling and PNG/analysis cost do not advance this fixture's clock
// after the admitted MOVE. Keep every real capture interval positive, advance
// to an eligible post-ACK phase, then cross only at the explicit boundary below.
let motionFixtureClockLock = NSLock()
var motionFixtureClock: UInt64?
var motionFixtureLastClock: UInt64 = 0
func motionFixtureNow() -> UInt64 {
    motionFixtureClockLock.lock(); defer { motionFixtureClockLock.unlock() }
    let value = max(motionFixtureClock ?? NG2Fake.virtualClock(), motionFixtureLastClock+1)
    motionFixtureLastClock = value
    if motionFixtureClock != nil { motionFixtureClock = value+1 }
    return value
}
NG2RuntimeTestHooks.clock = { motionFixtureNow() }
NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary(); NG2Fake.waitForCapturePermit() }
// The wrapper's own capture clock is needed after MOVE admission. Before
// admission retain the ordinary fixed HUD/capture midpoint and82ms cadence;
// using its80ms provider here can jump from just above100ms to below50ms.
alignInitialFixtureMove(motionLate, withinWindow: true)
NG2RuntimeTestHooks.beforeMainAuthority = {
    admitFirstFixtureMove(motionLate, afterAlignment: { aligned in
        motionFixtureClockLock.lock()
        motionFixtureClock = max(aligned, motionFixtureLastClock+1)
        motionFixtureClockLock.unlock()
        NG2Fake.lock.lock(); NG2Fake.captureTimeProvider = { motionFixtureNow() }; NG2Fake.lock.unlock()
    })
}
NG2RuntimeTestHooks.afterTicketReturned = { id in
    let snapshot = report(motionLate)
    let events = (snapshot["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    guard let move = events.first(where: { $0["id"]?.intValue == Int(id) && $0["kind"]?.intValue == 4 }) else { return }
    let eligible = UInt64(move["target_ns"]!.intValue!)+80_000_001
    let deadline = UInt64(snapshot["motion_wait"]!.objectValue!["deadline_ns"]!.intValue!)
    require(snapshot["input_state"]?.intValue == 3 && eligible < deadline,
        "motion_deadline_fixture_actual_ACK_has_original_observation_window")
    motionFixtureClockLock.lock()
    motionFixtureClock = max(eligible, motionFixtureLastClock+1)
    motionFixtureClockLock.unlock()
    NG2RuntimeTestHooks.afterTicketReturned = nil
    if crossAtTick { NG2RuntimeTestHooks.beforeControlTick = crossBeforeTick }
}
scheduleFirstFixtureMove(motionLate, holdingPause: true)
var crossedMotionDeadline = false
var deadlineTicks = 0
let crossMotionDeadline: () -> Void = {
    let wait = report(motionLate)["motion_wait"]?.objectValue ?? [:]
    guard !crossedMotionDeadline, wait["active"]?.boolValue == true && wait["attempts"]?.intValue == 1 else { return }
    let deadline = UInt64(wait["deadline_ns"]!.intValue!)
    require(motionFixtureNow() < deadline, "motion_deadline_fixture_analysis_starts_before_original_deadline")
    require(NG2Fake.changeClockAtCaptureBoundary {
        let now = NG2Fake.virtualClock()
        if now <= deadline { NG2Fake.advance(deadline+1-now) }
        motionFixtureClockLock.lock(); motionFixtureClock = deadline+1; motionFixtureClockLock.unlock()
        NG2Fake.lock.lock(); NG2Fake.captureLimit = NG2Fake.requests; NG2Fake.lock.unlock()
    }, "motion_deadline_fixture_crosses_at_capture_boundary")
    crossedMotionDeadline = true
    NG2RuntimeTestHooks.beforeControlTick = {
        deadlineTicks += 1
        if deadlineTicks > 1 {
            let events = (report(motionLate)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
            require(events.contains(where: { $0["kind"]?.intValue == 2 }), "motion_deadline_rechecked_after_analysis_before_next_tick")
        }
    }
}
if crossAtTick {
    // This hook call itself precedes the first tick after the crossing.
    crossBeforeTick = { crossMotionDeadline(); if crossedMotionDeadline { deadlineTicks = 1 } }
} else {
    NG2RuntimeTestHooks.beforeAnalysisCommit = crossMotionDeadline
}
require(start(motionLate).1 == nil, "motion_deadline_walk_start")
pump("motion_deadline_fresh_prefix_holding_pause", timeout: 12) {
    keepAlive(motionLate)
    NG2Fake.lock.lock(); let held = !NG2Fake.heldTickets.isEmpty; NG2Fake.lock.unlock()
    return held
}
let lateReport = report(motionLate), lateWait = report(motionLate)["motion_wait"]?.objectValue ?? [:]
let lateEvents = (lateReport["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
require(lateEvents.contains { $0["kind"]?.intValue == 4 } && lateEvents.contains { $0["kind"]?.intValue == 2 },
    "motion_deadline_fixture_reaches_actual_MOVE_then_holding_PAUSE")
let lateMove = lateEvents.first { $0["kind"]?.intValue == 4 }!
let latePause = lateEvents.first { $0["kind"]?.intValue == 2 }!
let lateSource = (lateReport["captures"]?.arrayValue ?? []).compactMap { $0.objectValue }.first {
    $0["id"]?.intValue == latePause["source_capture_id"]?.intValue
}
require(lateReport["reason"]?.intValue == 9 && lateWait["active"]?.boolValue == false &&
    lateReport["inputs"]?.intValue == 1 && lateReport["moves"]?.intValue == 0 && NG2Fake.paths().count == 1 &&
    latePause["source_capture_id"]?.intValue != lateMove["source_capture_id"]?.intValue &&
    lateSource?["stable"]?.boolValue == true && lateSource?["completed_prefix_end"]?.intValue == lateMove["id"]?.intValue &&
    (lateSource?["end_ns"]?.intValue ?? Int.max) <= (lateWait["deadline_ns"]?.intValue ?? 0) &&
    (lateSource?["analysis_end_ns"]?.intValue ?? Int.max) < (lateWait["deadline_ns"]?.intValue ?? 0),
    "motion_deadline_rechecked_after_analysis_before_next_tick")
NG2RuntimeTestHooks.beforeAnalysisCommit = nil
NG2RuntimeTestHooks.beforeControlTick = nil
NG2Fake.lock.lock(); NG2Fake.captureLimit = nil; let lateTickets = Array(NG2Fake.heldTickets.keys); NG2Fake.lock.unlock()
for id in lateTickets { NG2Fake.releaseTicket(id) }
pump("motion_deadline_known_ACK_fresh_cleanup_drained") { drained(motionLate) }
require(report(motionLate)["paused"]?.intValue == 1 && NG2Fake.taps().count == 1 && NG2Fake.paths().count == 1,
    "motion_deadline_cleanup_uses_new_prefix_once_without_followup_MOVE")
fixtureFailureSnapshot = nil
}
} // end case motion_deadline_late

// A fresh matching-prefix goods frame takes priority even while its35px
// camera position has not established displacement for the known synth ACK.
if runsCase("ambiguous_goods_priority") {
NG2Fake.reset(.walk)
let ambiguousGoods = identity()
diagnoseFixture(ambiguousGoods)
NG2Fake.lock.lock(); NG2Fake.walkPixelInset = 1; NG2Fake.lock.unlock()
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
alignInitialFixtureMove(ambiguousGoods, withinWindow: true)
NG2RuntimeTestHooks.beforeMainAuthority = { admitFirstFixtureMove(ambiguousGoods) }
scheduleFirstFixtureMove(ambiguousGoods)
require(start(ambiguousGoods).1 == nil, "motion_goods_priority_start")
pump("motion_goods_priority_drained", timeout: 12) {
    keepAlive(ambiguousGoods)
    return drained(ambiguousGoods)
}
let goodsWait = report(ambiguousGoods)["motion_wait"]?.objectValue ?? [:]
require(report(ambiguousGoods)["goods"]?.intValue == 1 && report(ambiguousGoods)["paused"]?.intValue == 1 &&
    report(ambiguousGoods)["moves"]?.intValue == 0 && goodsWait["active"]?.boolValue == false &&
    goodsWait["attempts"]?.intValue == 1 && goodsWait["last_motion"]?.intValue == 0 &&
    NG2Fake.paths().count == 1 && NG2Fake.taps().count == 1,
    "motion_UNKNOWN_position_goods_priority_holds_without_followup_MOVE")
fixtureFailureSnapshot = nil
} // end case ambiguous_goods_priority

// Revoke the original queued first-move ticket using one real remote-cell
// change. Execute its actual callback before/after the replacement callback.
// All perception, same-position proof, new planning and begin calls are real.

// A step is reserved and its callback held back.  The next picture shows the
// player one cell further, although nothing was sent: the step is taken back
// and a new one planned.  The late callback of the old one touches nothing.
if runsCase("replan_stale_callback") {
for staleFirst in [true, false] {
    NG2Fake.reset(.walk)
    NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
    let replan = identity()
    diagnoseFixture(replan)
    NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
    alignInitialFixtureMove(replan, withinWindow: true)
    NG2RuntimeTestHooks.scheduleTicket = { id, callback in
        let current = report(replan)
        let moves = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.filter { $0["kind"]?.intValue == 4 }
        guard moves.contains(where: { $0["id"]?.intValue == Int(id) }),
            (current["inputs"]?.intValue ?? 0) == 0 else { return false }
        NG2Fake.holdTicket(id, callback)
        NG2Fake.lock.lock(); NG2Fake.walkY = -1; NG2Fake.lock.unlock()
        return true
    }
    NG2RuntimeTestHooks.afterTicketReturned = { id in
        NG2Fake.lock.lock(); NG2Fake.returnedTickets.insert(id); NG2Fake.lock.unlock()
    }
    NG2RuntimeTestHooks.afterCaptureDrainProcessed = { id in
        NG2Fake.lock.lock(); NG2Fake.captureDrainedRuns.insert(id); NG2Fake.lock.unlock()
    }
    require(start(replan).1 == nil, "replan_runtime_start")
    pump("replan_runtime_replacement_reserved", timeout: 12) {
        let current = keepAlive(replan)
        NG2Fake.lock.lock(); let held = NG2Fake.heldTickets.count; NG2Fake.lock.unlock()
        return held >= 2 || current["terminal"]?.intValue == 1
    }
    let prepared = report(replan)
    let moves = (prepared["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.filter { $0["kind"]?.intValue == 4 }
    NG2Fake.lock.lock(); let preparedHeld = Set(NG2Fake.heldTickets.keys); NG2Fake.lock.unlock()
    require(moves.count == 2 && moves.allSatisfy({ preparedHeld.contains(UInt64($0["id"]!.intValue!)) }),
        "replan_fixture_two_move_tickets_are_queued")
    require(moves[0]["outcome"]?.intValue == 3 && moves[0]["begin_ns"]?.intValue == 0,
        "replan_runtime_old_ticket_definitely_unsent")
    let oldID = UInt64(moves[0]["id"]!.intValue!)
    let newID = UInt64(moves[1]["id"]!.intValue!)
    require(moves[1]["source_capture_id"]!.intValue! > moves[0]["source_capture_id"]!.intValue! &&
        moves[1]["target_ns"]!.intValue! > moves[0]["target_ns"]!.intValue!, "replan_runtime_new_step_from_the_new_picture")
    var oldQueries = 0
    func releaseOld() {
        NG2Fake.lock.lock(); NG2Fake.frontPID = 0
        NG2Fake.beforeForegroundQuery = { oldQueries += 1 }; NG2Fake.lock.unlock()
        var staleFinalHooks = 0
        NG2RuntimeTestHooks.beforeMainAuthority = { staleFinalHooks += 1 }
        NG2Fake.releaseTicket(oldID)
        pump("replan_stale_callback_returned") {
            NG2Fake.lock.lock(); defer { NG2Fake.lock.unlock() }; return NG2Fake.returnedTickets.contains(oldID)
        }
        require(oldQueries == 0, "replan_stale_callback_skips_AX_and_shared_authority")
        require(staleFinalHooks == 0, "replan_stale_callback_skips_final_authority_hook")
        NG2RuntimeTestHooks.beforeMainAuthority = nil
        require(diagnosticIsNull(report(replan)["dispatch_failure"]), "stale_ticket_does_not_publish_dispatch_failure")
        NG2Fake.lock.lock(); NG2Fake.frontPID = 42; NG2Fake.beforeForegroundQuery = nil; NG2Fake.lock.unlock()
    }
    if staleFirst {
        releaseOld()
        let afterOld = report(replan)
        require(afterOld["current_command_id"]?.intValue == Int(newID) &&
            afterOld["input_state"]?.intValue == 1 && afterOld["main_ticket_outstanding"]?.boolValue == true &&
            afterOld["cancel_requested"]?.boolValue == false && NG2Fake.countTouches() == 0,
            "replan_old_return_does_not_release_new_ticket")
    }
    NG2RuntimeTestHooks.beforeMainAuthority = { admitFirstFixtureMove(replan, expectedID: newID) }
    NG2Fake.releaseTicket(newID)
    pump("replan_replacement_only_one_input", timeout: 8) {
        let current = keepAlive(replan)
        return (current["inputs"]?.intValue ?? 0) > 0 || current["terminal"]?.intValue == 1
    }
    require(report(replan)["inputs"]?.intValue == 1 && NG2Fake.paths().count == 1,
        "replan_replacement_is_only_direction_synth")
    pump("replan_terminal_hold", timeout: 8) {
        keepAlive(replan)
        return report(replan)["terminal"]?.intValue == 1
    }
    if !staleFirst {
        pump("replan_capture_worker_drained_and_cycle_processed") {
            NG2Fake.lock.lock(); defer { NG2Fake.lock.unlock() }
            return NG2Fake.captureDrainedRuns.contains(replan)
        }
        // The run ended and every picture came back; only the old callback has not.
        let gate = NSLock()
        var passes = 0
        NG2RuntimeCycleTestHooks.afterTerminalDrainPass = { _, _, _, _ in gate.lock(); passes += 1; gate.unlock() }
        pump("replan_run_waits_for_the_old_callback", timeout: 8) {
            gate.lock(); defer { gate.unlock() }; return passes >= 50
        }
        NG2RuntimeCycleTestHooks.afterTerminalDrainPass = nil
        require(report(replan)["last_record_begun"]?.boolValue == false && !drained(replan) && runtime.hasLease && call("necro_native_start", identity()).1 != nil,
            "replan_queued_stale_callback_keeps_core_and_lease")
        releaseOld()
    }
    pump("replan_all_callbacks_drained") { drained(replan) }
    let final = report(replan)
    require(final["paused"]?.intValue == 1 && final["cancel_requested"]?.boolValue == false && NG2Fake.paths().count == 1,
        "replan_stale_callback_never_cancels_or_synthesizes")
    fixtureFailureSnapshot = nil
}
} // end case replan_stale_callback

// The planned step no longer fits what a picture shows (here the player was
// moved by hand).  Both pictures of that difference are kept, though later
// ones evict them from the four-frame recent window; no later movement can
// supply them by accident, because the step is never sent.
if runsCase("rejected_difference_pins") {
NG2Fake.reset(.walk)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
let rejectedDifference = identity()
diagnoseFixture(rejectedDifference)
NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
alignInitialFixtureMove(rejectedDifference, withinWindow: true)
NG2RuntimeTestHooks.scheduleTicket = { id, callback in
    let movements = (report(rejectedDifference)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.filter { $0["kind"]?.intValue == 4 }
    guard movements.contains(where: { $0["id"]?.intValue == Int(id) }) else { return false }
    NG2Fake.holdTicket(id, callback)
    NG2Fake.lock.lock(); NG2Fake.walkY = -5; NG2Fake.lock.unlock()   // above the door that was ahead
    NG2RuntimeTestHooks.beforeCaptureAdmission = { NG2Fake.performBoundaryClockChange() }
    return true
}
require(start(rejectedDifference).1 == nil, "rejected_difference_start")
pump("rejected_difference_and_five_more_pictures", timeout: 12) {
    let current = keepAlive(rejectedDifference)
    let observed = current["scene_changes"]?.arrayValue?.first?.objectValue?["observed_capture_id"]?.intValue
    return observed.map { (current["last_capture_id"]?.intValue ?? 0) - $0 >= 5 } ?? false || current["terminal"]?.intValue == 1
}
cancel(rejectedDifference)
let rejectedReport = report(rejectedDifference)
let rejectedChanges = rejectedReport["scene_changes"]?.arrayValue ?? []
require(rejectedChanges.count == 1 && rejectedChanges[0].objectValue?["replan_allowed"]?.boolValue == false &&
    rejectedReport["inputs"]?.intValue == 0, "the_step_that_no_longer_fits_is_not_sent")
let rejected = rejectedChanges[0].objectValue!
require(rejectedReport["last_capture_id"]!.intValue! - rejected["observed_capture_id"]!.intValue! >= 5,
    "rejected_difference_fixture_exceeds_recent_window")
let lastAnalyzedIDs = ids(rejectedReport["recent_capture_ids"])
require(lastAnalyzedIDs.count == 4 && !lastAnalyzedIDs.contains(rejected["observed_capture_id"]!.intValue!),
    "rejected_difference_fixture_evicted_from_recent_analysis_window")
NG2Fake.lock.lock(); let rejectedIDs = Array(NG2Fake.heldTickets.keys); NG2Fake.lock.unlock()
for id in rejectedIDs { NG2Fake.releaseTicket(id) }
pump("rejected_difference_drained") { drained(rejectedDifference) }
require(ids(report(rejectedDifference)["recorded_capture_ids"]).isSuperset(of: [rejected["source_capture_id"]!.intValue!,
    rejected["observed_capture_id"]!.intValue!]), "rejected_difference_frames_pinned_beyond_recent_window")
fixtureFailureSnapshot = nil
} // end case rejected_difference_pins

// Each code is induced at the public walk path, never by a client-side
// fabricated report. Clock changes occur between complete raw captures.
func sameDispatchFailure(_ a: [String: JSONValue]?, _ b: [String: JSONValue]?) -> Bool {
    guard let a, let b else { return false }
    let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
    return (try? encoder.encode(a)) == (try? encoder.encode(b))
}
let dispatchFailureKeys = Set(["command_id", "not_before_ns", "deadline_ns", "query_start_ns", "query_end_ns",
    "main_entry_ns", "gate_ns", "code"])
if runsCase("dispatch_failure_codes") {
for failureCode in ["foreground", "locked", "owner", "authority_stale", "too_early", "too_late", "controller_rejected"] {
    NG2Fake.reset(.walk)
    let failedMove = identity()
    diagnoseFixture(failedMove)
    NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
    NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
    alignInitialFixtureMove(failedMove, withinWindow: true)
    var failedCommand: [String: JSONValue] = [:]
    var finalGateVisited = false
    var externalQueryEntry: UInt64 = 0, externalQueryExit: UInt64 = 0
    var externalFinalEntry: UInt64 = 0, externalFinalExit: UInt64 = 0
    let ownerWatchdog = failureCode == "owner" ? TestOwnerWatchdogFence(failedMove) : nil
    let ownerCallbackReturned = DispatchSemaphore(value: 0)
    let ownerCallbackLock = NSLock()
    var ownerCallbackID: UInt64 = 0
    if failureCode == "owner" {
        NG2RuntimeTestHooks.afterTicketReturned = { commandID in
            ownerCallbackLock.lock(); let expectedID = ownerCallbackID; ownerCallbackLock.unlock()
            if commandID == expectedID && expectedID != 0 { ownerCallbackReturned.signal() }
        }
    }
    NG2Fake.lock.lock()
    NG2Fake.beforeForegroundQuery = {
        let entered = NG2Fake.virtualClock()
        let current = report(failedMove)
        let currentID = current["current_command_id"]?.intValue ?? 0
        let commands = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        guard commands.contains(where: { $0["id"]?.intValue == currentID && $0["kind"]?.intValue == 4 }) else { return }
        if failureCode == "foreground" {
            NG2Fake.lock.lock(); NG2Fake.frontPID = 0; NG2Fake.lock.unlock()
            // Give this observed AX interval distinct endpoints on the fixed
            // clock so swapping query_start with query_end remains detectable.
            NG2Fake.advance(1_000)
        }
        if failureCode == "authority_stale" { NG2Fake.advance(1_000_000_001) }
        externalQueryEntry = entered; externalQueryExit = NG2Fake.virtualClock()
    }
    NG2Fake.lock.unlock()
    NG2RuntimeTestHooks.scheduleTicket = { id, callback in
        let commands = (report(failedMove)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        guard let command = commands.first(where: { $0["id"]?.intValue == Int(id) && $0["kind"]?.intValue == 4 }) else { return false }
        require(diagnosticIsNull(report(failedMove)["dispatch_failure"]), "dispatch_failure_null_before_first_rejection_"+failureCode)
        failedCommand = command
        if failureCode == "owner" {
            ownerCallbackLock.lock(); ownerCallbackID = id; ownerCallbackLock.unlock()
        }
        callback(); return true
    }
    NG2RuntimeTestHooks.beforeMainAuthority = {
        let entered = NG2Fake.virtualClock()
        let current = report(failedMove)
        let currentID = current["current_command_id"]?.intValue ?? 0
        let commands = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        guard let command = commands.first(where: { $0["id"]?.intValue == currentID && $0["kind"]?.intValue == 4 }) else { return }
        finalGateVisited = true
        if failureCode == "too_early" {
            require(NG2Fake.virtualClock() < UInt64(command["not_before_ns"]!.intValue!), "dispatch_early_fixture_precedes_original_notBefore")
            NG2RuntimeTestHooks.beforeMainAuthority = nil
        } else if failureCode == "authority_stale" {
            NG2RuntimeTestHooks.beforeMainAuthority = nil
        } else {
            admitFirstFixtureMove(failedMove)
            if failureCode == "locked" { LockStateMonitor.monitor.isLocked = true }
            if failureCode == "owner" { ownerWatchdog!.park(); RemoteSession.shared.paused = true }
            if failureCode == "too_late" {
                let deadline = UInt64(command["deadline_ns"]!.intValue!)
                require(NG2Fake.changeClockAtCaptureBoundary {
                    let now = NG2Fake.virtualClock()
                    if now <= deadline { NG2Fake.advance(deadline-now+1) }
                }, "dispatch_late_fixture_capture_boundary")
            }
            if failureCode == "controller_rejected" {
                runtime.testCancelInCore(failedMove)
            }
        }
        externalFinalEntry = entered; externalFinalExit = NG2Fake.virtualClock()
    }
    require(start(failedMove).1 == nil, "dispatch_failure_public_start_"+failureCode)
    pump("dispatch_failure_committed_"+failureCode, timeout: 12) {
        keepAlive(failedMove)
        return report(failedMove)["dispatch_failure"]?.objectValue != nil || drained(failedMove)
    }
    let firstFailure = report(failedMove)["dispatch_failure"]?.objectValue
    if failureCode == "foreground" {
        require(externalQueryExit > externalQueryEntry, "dispatch_foreground_fixture_has_positive_query_interval")
    }
    require(finalGateVisited && firstFailure?["code"]?.stringValue == failureCode && Set(firstFailure?.keys.map { $0 } ?? []) == dispatchFailureKeys &&
        firstFailure?["command_id"]?.intValue == failedCommand["id"]?.intValue &&
        ["not_before_ns", "deadline_ns"].allSatisfy { firstFailure?[$0]?.intValue == failedCommand[$0]?.intValue } &&
        (firstFailure?["query_start_ns"]?.intValue ?? 0) > 0 &&
        UInt64(firstFailure?["query_start_ns"]?.intValue ?? 0) <= externalQueryEntry &&
        externalQueryEntry <= externalQueryExit &&
        externalQueryExit <= UInt64(firstFailure?["query_end_ns"]?.intValue ?? 0) &&
        (firstFailure?["query_end_ns"]?.intValue ?? 0) <= (firstFailure?["main_entry_ns"]?.intValue ?? 0) &&
        UInt64(firstFailure?["main_entry_ns"]?.intValue ?? 0) <= externalFinalEntry &&
        externalFinalEntry <= externalFinalExit && externalFinalExit <= UInt64(firstFailure?["gate_ns"]?.intValue ?? 0),
        "dispatch_failure_actual_producer_exact_schema_and_reason_"+failureCode)
    require(NG2Fake.paths().isEmpty && report(failedMove)["inputs"]?.intValue == 0,
        "dispatch_failure_actual_producer_sends_no_direction_"+failureCode)
    if failureCode == "owner" {
        require(ownerCallbackReturned.wait(timeout: .now()+2) == .success,
            "dispatch_owner_final_callback_actually_returned_before_watchdog_release")
        NG2RuntimeTestHooks.afterTicketReturned = nil
    }
    // Restore public authority solely to let an explicit cancellation drain.
    NG2Fake.lock.lock(); NG2Fake.frontPID = 42; NG2Fake.beforeForegroundQuery = nil; NG2Fake.lock.unlock()
    RemoteSession.shared.paused = false; LockStateMonitor.monitor.isLocked = false
    ownerWatchdog?.finish()
    NG2RuntimeTestHooks.beforeMainAuthority = nil
    cancelDrain(failedMove)
    require(sameDispatchFailure(firstFailure, report(failedMove)["dispatch_failure"]?.objectValue) &&
        sameDispatchFailure(firstFailure, storedController(failedMove)["dispatch_failure"]?.objectValue),
        "dispatch_failure_first_record_survives_drain_and_storage_"+failureCode)
    fixtureFailureSnapshot = nil
}
} // end case dispatch_failure_codes

// Competing records use the real production storage function. Only setup is
// HOST_TEST: the actual command comes from the public reserved-MOVE event.
if runsCase("competing_dispatch_record") {
NG2Fake.reset(.walk)
let competingDispatch = identity()
diagnoseFixture(competingDispatch)
NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
NG2RuntimeTestHooks.beforeCaptureAdmission = { test174_captureBoundary() }
alignInitialFixtureMove(competingDispatch, withinWindow: true)
var competingCommand: [String: JSONValue]?
var competingTicket = NG2Command()
var immutableDispatch: [String: JSONValue]?
NG2RuntimeTestHooks.scheduleTicket = { id, callback in
    let commands = (report(competingDispatch)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    guard let command = commands.first(where: { $0["id"]?.intValue == Int(id) && $0["kind"]?.intValue == 4 }) else { return false }
    NG2Fake.holdTicket(id, callback)
    competingTicket.id = id; competingTicket.kind = 4
    competingTicket.not_before_ns = UInt64(command["not_before_ns"]!.intValue!)
    competingTicket.deadline_ns = UInt64(command["deadline_ns"]!.intValue!)
    // Keep these generation-only setup operations inside this exact control
    // callback, so a timer cannot commit an unrelated old frame between them.
    let originalDispatchGeneration = runtime.testGeneration(competingDispatch)!
    let nextDispatchGeneration = runtime.testGeneration(competingDispatch, advance: true)!
    let competingAt = competingTicket.not_before_ns-1
    func submit(_ ticket: NG2Command, generation: UInt64, code: String) {
        runtime.testRecordDispatchFailure(competingDispatch, generation: generation, command: ticket,
            start: competingAt-2, end: competingAt-1, entry: competingAt, now: competingAt, code: code)
    }
    submit(competingTicket, generation: originalDispatchGeneration, code: "too_late")
    require(diagnosticIsNull(report(competingDispatch)["dispatch_failure"]), "dispatch_failure_stale_generation_does_not_publish")
    var staleDispatchTicket = competingTicket; staleDispatchTicket.id += 1
    submit(staleDispatchTicket, generation: nextDispatchGeneration, code: "too_late")
    require(diagnosticIsNull(report(competingDispatch)["dispatch_failure"]), "dispatch_failure_stale_command_does_not_publish")
    submit(competingTicket, generation: nextDispatchGeneration, code: "too_early")
    immutableDispatch = report(competingDispatch)["dispatch_failure"]?.objectValue
    require(immutableDispatch?["code"]?.stringValue == "too_early", "dispatch_failure_first_record_public_storage")
    submit(competingTicket, generation: nextDispatchGeneration, code: "too_late")
    require(sameDispatchFailure(immutableDispatch, report(competingDispatch)["dispatch_failure"]?.objectValue),
        "dispatch_failure_first_record_is_immutable")
    competingCommand = command
    return true
}
require(start(competingDispatch).1 == nil, "dispatch_competing_record_start")
pump("dispatch_competing_actual_MOVE_reserved", timeout: 12) { competingCommand != nil }
require(runtime.hasLease && report(competingDispatch)["main_ticket_outstanding"]?.boolValue == true && NG2Fake.paths().isEmpty,
    "dispatch_generation_revocation_retains_queued_callback_lease")
cancel(competingDispatch)
NG2Fake.releaseTicket(competingTicket.id)
pump("dispatch_competing_callback_drained") { drained(competingDispatch) }
require(sameDispatchFailure(immutableDispatch, storedController(competingDispatch)["dispatch_failure"]?.objectValue),
    "dispatch_failure_immutable_first_record_survives_in_the_storage")
fixtureFailureSnapshot = nil
} // end case competing_dispatch_record

final class StartupCaptureFence {
    private let lock = NSLock()
    private var requested = false
    private let arrived = DispatchSemaphore(value: 0)
    private let resume = DispatchSemaphore(value: 0)
    func boundary() {
        NG2Fake.performBoundaryClockChange()
        lock.lock(); let hold = requested; lock.unlock()
        if hold { arrived.signal(); resume.wait() }
    }
    func hold(_ change: @escaping () -> Void = {}) {
        lock.lock(); requested = true; lock.unlock()
        require(NG2Fake.changeClockAtCaptureBoundary(change), "startup_complete_capture_boundary_reached")
        require(arrived.wait(timeout: .now()+2) == .success, "startup_capture_worker_held_before_next_request")
    }
    func release() {
        lock.lock(); requested = false; lock.unlock()
        resume.signal()
    }
}
func testStartupRemotePixelProof() {
    guard runsCase("testStartupRemotePixelProof") else { return }
    var scenes = [NG2Scene]()
    for variant in [Int32(0), 1, 2, 1] {
        var bytes = Data(count: 896*414*4)
        let count = bytes.count
        require(bytes.withUnsafeMutableBytes {
            ng2_fixture_floor_pixels_rgba($0.bindMemory(to: UInt8.self).baseAddress, count, 0, 0, 0.5, 0)
        } == 1 && bytes.withUnsafeMutableBytes {
            ng2_fixture_remote_cell($0.bindMemory(to: UInt8.self).baseAddress, count, variant)
        } == 1, "startup_four_remote_pixel_frames_generated")
        var scene = NG2Scene()
        require(bytes.withUnsafeBytes {
            ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress, count, 896*4, &scene)
        } == 0 && scene.state == 2 && scene.gold_state == 2 && scene.goods == 0,
            "startup_remote_frames_pass_actual_perception")
        scenes.append(scene)
    }
    var visits = [UInt16](repeating: 0, count: 1089); visits[16*33+16] = 1
    var choices = [NG2Decision]()
    for index in scenes.indices {
        var choice = NG2Decision()
        require(visits.withUnsafeBufferPointer {
            ng2_choose(&scenes[index], 0, 0, $0.baseAddress, $0.count, nil, &choice)
        } == 1, "startup_remote_frames_have_actual_planner_choice")
        choices.append(choice)
    }
    for index in 1..<scenes.count {
        var before = scenes[index-1], after = scenes[index], motion = NG2Motion()
        let oldTiles = withUnsafeBytes(of: before.tiles) { Array($0) }
        let newTiles = withUnsafeBytes(of: after.tiles) { Array($0) }
        let a = choices[index-1], b = choices[index]
        require(oldTiles != newTiles && oldTiles.indices.filter { oldTiles[$0] == 2 } ==
            newTiles.indices.filter { newTiles[$0] == 2 } &&
            withUnsafeBytes(of: before.protected_cells, { Data($0) }) ==
            withUnsafeBytes(of: after.protected_cells, { Data($0) }) &&
            a.direction == b.direction && a.reason == b.reason && a.target_x == b.target_x &&
            a.target_y == b.target_y && a.obstacle == b.obstacle &&
            ng2_motion(&before, &after, a.direction, &motion) == 1 && motion.kind == 2 && motion.dx == 0 && motion.dy == 0,
            "startup_three_real_remote_changes_same_choice_gold_protected_and_strict_BLOCKED")
    }
}
func testInitialSlotPreparationPublic() {
    guard runsCase("testInitialSlotPreparationPublic") else { return }
    for slowQuery in [false, true] {
        NG2Fake.reset(.walk)
        NG2Fake.useFixedCaptureClock()
        NG2RuntimeTestHooks.clock = { NG2Fake.virtualClock() }
        let id = identity(), fence = StartupCaptureFence(), stateLock = NSLock()
        diagnoseFixture(id)
        var aligned = false, armRecorded = false, stageChanges = false
        var firstTickAt: UInt64 = 0, firstSlotTarget: UInt64 = 0, firstSlotNB: UInt64 = 0
        var oldNearNB: UInt64 = 0, nextVariant = 0
        var changedCaptureIDs: [Int: Int] = [:], observedChangeIDs = Set<Int>()
        var publicationAt: UInt64 = 0, queryStart: UInt64 = 0, queryEnd: UInt64 = 0, mainEntry: UInt64 = 0
        var heldID: UInt64 = 0, heldCommand: [String: JSONValue] = [:], queryCount = 0
        // slowQuery only: the first ticket. Its too_late rejection is followed by
        // the TEST061 initial reacquisition, which publishes one further ticket.
        var rejectedID: UInt64 = 0
        NG2RuntimeTestHooks.beforeCaptureAdmission = {
            fence.boundary()
            stateLock.lock()
            let changing = stageChanges && nextVariant < 3
            let variant: Int32
            if changing {
                nextVariant += 1
                variant = [Int32(1), 2, 1][nextVariant-1]
                changedCaptureIDs[NG2Fake.countRequests()+1] = nextVariant
            } else { variant = 1 }
            stateLock.unlock()
            if changing { NG2Fake.lock.lock(); NG2Fake.remoteVariant = variant; NG2Fake.lock.unlock() }
        }
        NG2RuntimeTestHooks.beforeControlTick = {
            let current = report(id)
            let moves = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.filter { $0["kind"]?.intValue == 4 }
            stateLock.lock(); let wasAligned = aligned, wasArmed = armRecorded; stateLock.unlock()
            if !wasAligned && (current["beat_period_ns"]?.intValue ?? 0) > 0 && moves.isEmpty {
                fence.hold {
                    let now = NG2Fake.virtualClock()
                    NG2Fake.lock.lock(); let epoch = NG2Fake.phaseBase; NG2Fake.fixedCaptureAdvance = 20_000_000; NG2Fake.lock.unlock()
                    let period: UInt64 = 520_000_000
                    let phase = (now-epoch+150_000_000) % period
                    let nextNB = now + period-phase
                    // TEST156 (first beat model after 1.25 s) can leave the
                    // beat only a few ms ahead here. The jump must exceed the
                    // Runtime's 50 ms status cache interval, or the armed slot
                    // is never published while the capture worker is held.
                    let nearNB = nextNB-now > 52_570_056 ? nextNB : nextNB+period
                    NG2Fake.advance(nearNB-2_570_056-now)
                    stateLock.lock(); aligned = true; firstTickAt = NG2Fake.virtualClock(); oldNearNB = nearNB; stateLock.unlock()
                }
                return
            }
            if wasAligned && !wasArmed {
                let target = UInt64(current["next_target_ns"]?.intValue ?? 0)
                guard target > 150_000_000 else { return }
                let nb = target-150_000_000
                stateLock.lock(); let selectedAt = firstTickAt, near = oldNearNB; stateLock.unlock()
                require(nb >= selectedAt+50_000_000 && abs(Int64(nb)-Int64(near+520_000_000)) < 5_000_000,
                    "startup_first_slot_reserves_foreground_preparation_margin")
                require(moves.isEmpty && current["input_state"]?.intValue == 0 && current["current_command_id"]?.intValue == 0,
                    "startup_armed_slot_has_no_ticket_before_publication_window")
                stateLock.lock(); armRecorded = true; stageChanges = true; firstSlotTarget = target; firstSlotNB = nb; stateLock.unlock()
                fence.release()
            }
            let captureID = current["last_capture_id"]?.intValue ?? 0
            stateLock.lock()
            if changedCaptureIDs[captureID] != nil { observedChangeIDs.insert(captureID) }
            let changing = stageChanges, observed = observedChangeIDs.count
            stateLock.unlock()
            if changing && observed < 3 {
                require(moves.isEmpty && current["input_state"]?.intValue == 0 &&
                    (current["scene_changes"]?.arrayValue ?? []).isEmpty,
                    "startup_three_remote_changes_do_not_consume_initial_reservations")
            }
        }
        NG2RuntimeTestHooks.beforeMainAdmission = {
            let current = report(id)
            let currentID = current["current_command_id"]?.intValue ?? 0
            let command = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
                .first { $0["id"]?.intValue == currentID && $0["kind"]?.intValue == 4 }
            guard let command else { return }
            stateLock.lock(); let furtherTicket = rejectedID != 0 && UInt64(currentID) != rejectedID; stateLock.unlock()
            if furtherTicket { fence.hold(); return }
            stateLock.lock()
            let observed = observedChangeIDs.count, target = firstSlotTarget, nb = firstSlotNB
            publicationAt = NG2Fake.virtualClock()
            stateLock.unlock()
            require(observed == 3 && (current["scene_changes"]?.arrayValue ?? []).isEmpty &&
                command["target_ns"]?.intValue == Int(target) && command["not_before_ns"]?.intValue == Int(nb),
                "startup_publication_waits_for_latest_three_changes_without_replan_budget")
            require(nb >= publicationAt+50_000_000 && nb <= publicationAt+100_000_000,
                "startup_first_ticket_is_published_inside_50_to_100ms_window")
            fence.hold()
        }
        NG2Fake.lock.lock()
        NG2Fake.beforeForegroundQuery = {
            let current = report(id)
            let currentID = current["current_command_id"]?.intValue ?? 0
            guard (current["events"]?.arrayValue ?? []).contains(where: {
                $0.objectValue?["id"]?.intValue == currentID && $0.objectValue?["kind"]?.intValue == 4
            }) else { return }
            stateLock.lock(); queryCount += 1; queryStart = NG2Fake.virtualClock()
            let slowThisQuery = slowQuery && queryCount == 1
            stateLock.unlock()
            NG2Fake.advance(slowThisQuery ? 120_000_000 : 11_692_042)
            stateLock.lock(); queryEnd = NG2Fake.virtualClock(); stateLock.unlock()
        }
        NG2Fake.lock.unlock()
        NG2RuntimeTestHooks.beforeMainAuthority = {
            let current = report(id)
            let currentID = current["current_command_id"]?.intValue ?? 0
            guard (current["events"]?.arrayValue ?? []).contains(where: {
                $0.objectValue?["id"]?.intValue == currentID && $0.objectValue?["kind"]?.intValue == 4
            }) else { return }
            stateLock.lock(); mainEntry = NG2Fake.virtualClock(); stateLock.unlock()
            NG2Fake.advance(1_668_791)
        }
        NG2RuntimeTestHooks.scheduleTicket = { commandID, callback in
            let command = (report(id)["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
                .first { $0["id"]?.intValue == Int(commandID) && $0["kind"]?.intValue == 4 }
            guard let command else { return false }
            stateLock.lock(); heldID = commandID; heldCommand = command; stateLock.unlock()
            NG2Fake.holdTicket(commandID, callback)
            return true
        }
        NG2RuntimeTestHooks.afterTicketReturned = { commandID in
            stateLock.lock(); let direction = commandID == heldID
            let further = rejectedID != 0 && commandID != rejectedID
            let target = further ? UInt64(heldCommand["target_ns"]?.intValue ?? 0) : firstSlotTarget
            stateLock.unlock()
            guard direction else { return }
            if !slowQuery || further {
                let observation = target+80_000_000, now = NG2Fake.virtualClock()
                require(now <= observation, "startup_first_move_returns_before_original_observation_horizon")
                NG2Fake.lock.lock(); NG2Fake.walkObservationAfter = observation; NG2Fake.lock.unlock()
                NG2Fake.advance(observation-now)
            }
            NG2Fake.lock.lock(); NG2Fake.returnedTickets.insert(commandID); NG2Fake.lock.unlock()
            fence.release()
        }
        require(start(id).1 == nil, "startup_public_run_starts")
        pump("startup_first_prepared_callback_is_held", timeout: 15) {
            keepAlive(id)
            stateLock.lock(); defer { stateLock.unlock() }; return heldID != 0
        }
        stateLock.lock()
        let commandID = heldID, original = heldCommand, queries = queryCount
        let queryDuration = queryEnd-queryStart, selectedNB = firstSlotNB, queriedEnd = queryEnd
        stateLock.unlock()
        require(queries == 1 && queryDuration == (slowQuery ? 120_000_000 : 11_692_042) && NG2Fake.paths().isEmpty,
            "startup_actual_AX_cost_precedes_callback_without_sending_input")
        if slowQuery { stateLock.lock(); rejectedID = commandID; stateLock.unlock() }
        let now = NG2Fake.virtualClock()
        if now < selectedNB { NG2Fake.advance(selectedNB-now) }
        NG2Fake.releaseTicket(commandID)
        if slowQuery {
            pump("startup_slow_AX_rejection_publishes_one_further_ticket", timeout: 15) {
                keepAlive(id)
                stateLock.lock(); defer { stateLock.unlock() }; return heldID != commandID
            }
            stateLock.lock()
            let entry = mainEntry, furtherID = heldID, further = heldCommand
            stateLock.unlock()
            let rejected = report(id)
            let events = (rejected["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.filter { $0["kind"]?.intValue == 4 }
            let failure = rejected["dispatch_failure"]?.objectValue ?? [:]
            require(rejected["inputs"]?.intValue == 0 && rejected["moves"]?.intValue == 0 && NG2Fake.paths().isEmpty &&
                events.first?["id"]?.intValue == Int(commandID) &&
                events.first?["begin_ns"]?.intValue == 0 && failure["code"]?.stringValue == "too_late" &&
                failure["query_end_ns"]?.intValue == Int(queriedEnd) && failure["main_entry_ns"]?.intValue == Int(entry) &&
                failure["gate_ns"]?.intValue == Int(entry+1_668_791),
                "startup_slow_AX_still_rejects_at_original_10ms_deadline_without_retry")
            require(events.count == 2 && furtherID != commandID &&
                rejected["recovery"]?.objectValue?["initial_reacquisitions"]?.intValue == 1 &&
                (rejected["scene_changes"]?.arrayValue ?? []).isEmpty,
                "startup_slow_AX_rejection_reacquires_exactly_once_without_replan_budget")
            let furtherNB = UInt64(further["not_before_ns"]?.intValue ?? 0), later = NG2Fake.virtualClock()
            if later < furtherNB { NG2Fake.advance(furtherNB-later) }
            NG2Fake.releaseTicket(furtherID)
        }
        pump("startup_actual_callback_and_capture_workers_drained", timeout: 15) {
            keepAlive(id)
            return drained(id)
        }
        let final = report(id)
        let moves = (final["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.filter { $0["kind"]?.intValue == 4 }
        require(moves.count == (slowQuery ? 2 : 1) && ["target_ns", "not_before_ns", "deadline_ns", "ordinal", "direction"].allSatisfy {
            moves[0][$0] == original[$0]
        }, "startup_one_original_slot_survives_prepare_callback_and_drain")
        stateLock.lock(); let entry = mainEntry; stateLock.unlock()
        if slowQuery {
            require(final["inputs"]?.intValue == 1 && NG2Fake.paths().count == 1 && moves[0]["begin_ns"]?.intValue == 0 &&
                moves[0]["id"] != moves[1]["id"] &&
                final["recovery"]?.objectValue?["initial_reacquisitions"]?.intValue == 1,
                "startup_slow_AX_further_ticket_sends_once_and_rejected_ticket_is_never_retried")
        } else {
            require(final["inputs"]?.intValue == 1 && final["moves"]?.intValue == 1 && final["goods"]?.intValue == 1 &&
                diagnosticIsNull(final["dispatch_failure"]) && NG2Fake.paths().count == 1 &&
                moves[0]["begin_ns"]?.intValue == Int(selectedNB+1_668_791) &&
                moves[0]["begin_ns"]!.intValue! <= original["deadline_ns"]!.intValue!,
                "startup_measured_AX_and_main_cost_send_one_move_in_original_window")
        }
        require(final["paused"]?.intValue == 1 && final["workers_drained"]?.boolValue == true &&
            (final["scene_changes"]?.arrayValue ?? []).isEmpty && NG2Fake.taps().count == 1 && !runtime.hasLease,
            "startup_final_pause_and_complete_actual_callback_drain")
        fixtureFailureSnapshot = nil
    }
}
// TEST053 PUBLIC FIXTURES END.
// The pictures a run keeps: comparisons, steps and the last one before the rest.
func evidenceChange(_ source: UInt64, _ observed: UInt64) -> NG2ControllerSceneChange {
    var change = NG2ControllerSceneChange(); change.source_capture_id = source; change.observed_capture_id = observed
    return change
}
func keepingRun(rootX: Int32 = 0) -> String {
    var bytes = Data(count: 896*414*4)
    let count = bytes.count, id = identity()
    require(bytes.withUnsafeMutableBytes {
        ng2_fixture_floor_pixels_rgba($0.bindMemory(to: UInt8.self).baseAddress, count, rootX, 0, 0.5, 0)
    } == 1 && runtime.testKeepingRun(id, rgba: bytes), "kept_pictures_run")
    return id
}
func testStopEvidenceRetentionPublic() {
    guard runsCase("testStopEvidenceRetentionPublic") else { return }
    // This is synthetic diagnostic pressure on one real committed raster.
    // It supplies no C decision, game response, movement, or shop progress.
    let id = keepingRun()
    let comparisons = [evidenceChange(8, 9), evidenceChange(10, 11), evidenceChange(12, 13)]
    require(runtime.testKeptComparisons(id, pinned: Array(200...222)+[14],
        recent: [10, 11, 12, 13], initial: 200, found: 201, terminal: 0,
        changes: comparisons, moves: [219, 14]), "stop_evidence_saturated_fixture_seed")
    require(runtime.testKeptComparisons(id, pinned: nil, recent: [15, 16, 17, 18],
        initial: 200, found: 201, terminal: 15, changes: comparisons, moves: [219, 14]),
        "stop_evidence_recent_window_advanced_through_real_cache")
    let pressure = report(id), recorded = ids(pressure["recorded_capture_ids"])
    require(ids(pressure["pinned_capture_ids"]).count == 24 && ids(pressure["recent_capture_ids"]) == [15, 16, 17, 18] &&
        pressure["last_capture_id"]?.intValue == 15 && recorded.count == 24 &&
        recorded.isSuperset(of: [10, 11, 12, 13, 14, 15, 200, 201]),
        "stop_evidence_latest_scene_comparisons_survive_pin_saturation")
    require(recorded.isDisjoint(with: [8, 9]), "stop_evidence_a_picture_that_was_never_kept_is_not_invented")
    for count in 0...3 {
        let variant = keepingRun()
        let selected = Array([evidenceChange(90, 91), evidenceChange(1, 2), evidenceChange(3, 4)].suffix(count))
        require(runtime.testKeptComparisons(variant, pinned: Array(100...123),
            recent: [1, 2, 3, 4], initial: 100, found: 101, terminal: 4,
            changes: selected, moves: [103, 102]), "stop_evidence_comparison_count_seed")
        var needed: Set<Int> = [100, 101, 102, 4]
        for change in selected.suffix(2) { needed.insert(Int(change.source_capture_id)); needed.insert(Int(change.observed_capture_id)) }
        require(ids(report(variant)["recorded_capture_ids"]).isSuperset(of: needed) &&
            ids(report(variant)["pinned_capture_ids"]).count <= 24, "stop_evidence_zero_one_two_three_comparisons_"+String(count))
        require(runtime.testKeptComparisons(variant, pinned: nil, recent: [1, 2, 3, 4],
            initial: 3, found: 2, terminal: 1, changes: [evidenceChange(1, 1), evidenceChange(1, 2)],
            moves: [1]), "stop_evidence_updated_anchors_and_duplicate_seed")
        let updated = report(variant)["recorded_capture_ids"]
        require(ids(updated).isSuperset(of: [1, 2, 3]) && updated?.arrayValue?.count == ids(updated).count,
            "stop_evidence_updated_anchors_and_duplicates_recorded_once")
    }
}
testStartupRemotePixelProof()
testInitialSlotPreparationPublic()
testStopEvidenceRetentionPublic()

if runsCase("unknown_input_freeze") {
NG2Fake.reset(.pause)
NG2Fake.lock.lock(); NG2Fake.failTouch = true; NG2Fake.lock.unlock()
let unknown = identity()
require(start(unknown).1 == nil, "unknown_start")
pump("unknown_terminal_drained") { drained(unknown) }
require(report(unknown)["input_state"]?.intValue == 4 && NG2Fake.countTouches() == 1, "started_unknown_no_retry_or_cleanup")

require(report(unknown)["ui_frozen"]?.boolValue == true && runtime.hasLease, "unknown_global_UI_freeze_survives_worker_drain")
require(runtime.leaseError("gesture") != nil && runtime.leaseError("screenshot") != nil && runtime.leaseError("device_info") != nil,
    "unknown_blocks_all_later_UI_and_capture")
require(!runtime.beginStreamCapture(), "unknown_blocks_legacy_stream_capture")
require(call("necro_native_start", identity()).1 != nil, "unknown_blocks_same_owner_new_run")
require(call("necro_native_start", identity(), owner: "other-owner").1 != nil, "unknown_blocks_other_owner_new_run")
require(call("necro_native_start", unknown).1 == nil && NG2Fake.countTouches() == 1,
    "unknown_same_run_recovery_idempotent")
require(cancel(unknown).1 == nil && cancel(unknown, owner: "other-owner").1 != nil, "unknown_cancel_is_answered_and_owner_bound")
require(campaignStatus(unknown).1 == nil && campaignStatus(unknown, owner: "other-owner").1 != nil,
    "unknown_status_is_answered_and_owner_bound")
require(NG2Fake.countTouches() == 1, "unknown_recovery_never_synthesizes")
} // end case unknown_input_freeze
