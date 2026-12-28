// What the Runtime keeps of a run's first levels, and how it waits for the first picture.
import CryptoKit
func test081Floor() -> Data {
    var rgba = Data(count: 896*414*4), tiles = [UInt8](repeating: 1, count: 33*33)
    tiles[6*33+26] = 4
    let size = rgba.count
    let valid = tiles.withUnsafeBufferPointer { map in rgba.withUnsafeMutableBytes { raw in
        ng2_fixture_shop_rgba(raw.bindMemory(to: UInt8.self).baseAddress, size, 0, 0, 0.3,
            map.baseAddress, map.count, 10, -10, 3, 0)
    } }
    require(valid == 1, "test081_floor_procedural_pixels")
    return rgba
}
func test081ExportFixture(evidence: Bool = true) -> String {
    NG2Fake.reset(.reply)
    NG2Fake.lock.lock(); NG2Fake.replyData = NG2Fake.pausePNG; NG2Fake.replyError = nil; NG2Fake.lock.unlock()
    let id = identity()
    NG2RuntimeTestHooks.scheduleTicket = { _, callback in
        _ = call("necro_native_cancel", id); callback(); return true
    }
    let result = runtime.handle(method: "necro_native_start", params: ["run_id": .string(id),
        "_necro_owner": .string("fixture-owner"),
        "profile": .string(evidence ? "normal-1-1-evidence-v2" : "normal-1-1-v1")])
    require(result.1 == nil, "test081_actual_public_profile_start")
    pump("test081_actual_public_capture_and_drain") { drained(id) }
    NG2RuntimeTestHooks.scheduleTicket = nil
    require(NG2Fake.countTouches() == 0 && (report(id)["retained_image_count"]?.intValue ?? 0) > 0,
        "test081_actual_committed_image_without_input")
    return id
}
func test081IDs(_ value: JSONValue?) -> Set<Int> { Set((value?.arrayValue ?? []).compactMap { $0.intValue }) }
func test081Seed(_ id: String, level: Int32 = 0, source: UInt64 = 24, command: UInt64 = 300,
                 variant: String = "valid", deferred: Bool = true) {
    require(runtime.test081SeedDecision(id, level: level, source: source, command: command,
        rgba: test081Floor(), variant: variant, deferred: deferred), "test081_seed_actual_retention_snapshot")
}
func test081AllLevels(_ id: String, deferred: Bool = true) {
    for level in Int32(0)...Int32(11) {
        test081Seed(id, level: level, source: UInt64(24+level), command: UInt64(300+level), deferred: deferred)
    }
}
func test081Pressure(_ id: String) {
    require(runtime.test081PressureDecisions(id), "test081_actual_cache_eviction_pressure")
}
func test081Digest(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
func test081PaddedPNGs() {
    NG2RuntimeExportTestHooks.transformExportPNG = { png, _ in
        require(png.count <= 512*1024, "test081_real_PNG_within_per_image_limit")
        var padded = png; padded.append(Data(repeating: 0, count: 512*1024-png.count)); return padded
    }
}
func test081ReadAllChunks(_ id: String, _ manifest: [String: JSONValue]) {
    let exportID = manifest["export_id"]!.stringValue!
    for row in (manifest["images"]?.arrayValue ?? []).compactMap({ $0.objectValue }) {
        let capture = row["capture_id"]!.intValue!, length = row["byte_length"]!.intValue!
        var bytes = Data()
        while bytes.count < length {
            let value = pagedCall(id, mode: .string("chunk"), extra: ["export_id": .string(exportID),
                "capture_id": .int(capture), "offset": .int(bytes.count)])
            require(value.1 == nil && value.0?["offset"]?.intValue == bytes.count &&
                value.0?["byte_length"]?.intValue == length && value.0?["sha256"] == row["sha256"],
                "test081_actual_chunk_identity")
            let part = Data(base64Encoded: value.0!["data_base64"]!.stringValue!)!
            require(!part.isEmpty && part.count <= 64*1024 && bytes.count+part.count <= length,
                "test081_actual_chunk_bound")
            bytes.append(part)
        }
        require(bytes.count == length && test081Digest(bytes) == row["sha256"]!.stringValue!,
            "test081_every_selected_PNG_complete_length_and_hash")
    }
}
func test081AllRestartDecisionsSurvivePressure() {
    let id = test081ExportFixture(); test081AllLevels(id); test081Pressure(id)
    let manifest = pagedCall(id)
    require(manifest.1 == nil && Set(24...35).isSubset(of: test081IDs(manifest.0?["exported_capture_ids"])),
        "test081_all_restart_decision_sources_survive_pressure")
    require(NG2Fake.countTouches() == 0 && report(id)["pinned_image_count"]?.intValue == 20,
        "test081_diagnostic_pressure_never_sends_input_or_adds_pin_slot")
}
func test081LatestDecisionPerLevelAndMetadata() {
    let id = test081ExportFixture()
    for offset in UInt64(0)...UInt64(39) {
        test081Seed(id, source: 24+offset, command: 300+offset)
    }
    test081Seed(id, level: 1, source: 64, command: 340); test081Pressure(id)
    let manifest = pagedCall(id), ids = test081IDs(manifest.0?["exported_capture_ids"])
    require(manifest.1 == nil && ids.contains(63) && ids.contains(64) && ids.isDisjoint(with: Set(24...62)),
        "test081_latest_reissued_source_per_level_replaces_old_reservation")
    let row = (manifest.0?["images"]?.arrayValue ?? []).compactMap { $0.objectValue }.first { $0["capture_id"]?.intValue == 63 }!
    let bytes = NG2Raster.png(test081Floor())!
    require(row["sha256"]?.stringValue == test081Digest(bytes) && row["completed_prefix_start"]?.intValue == 338 &&
        row["completed_prefix_end"]?.intValue == 338 && row["stable_prefix"]?.boolValue == true &&
        row["inflight_start"]?.boolValue == false && row["inflight_end"]?.boolValue == false,
        "test081_original_source_PNG_hash_and_prefix_are_preserved")
    test081ReadAllChunks(id, manifest.0!)
}
func test081InvalidDecisionEvidence() {
    for fault in ["state", "gold", "goods", "generation", "start_prefix", "prefix", "inflight", "end_inflight",
                  "unstable", "missing", "reason", "terminal", "input", "current", "kind", "started", "outcome", "owner", "cancelled", "stopped"] {
        let id = test081ExportFixture(); test081Seed(id, variant: fault); test081Pressure(id)
        let manifest = pagedCall(id)
        require(manifest.1 == nil && !test081IDs(manifest.0?["exported_capture_ids"]).contains(24),
            "test081_invalid_source_not_promoted_"+fault)
        require(NG2Fake.countTouches() == 0, "test081_invalid_evidence_no_input_"+fault)
    }
    for level in [Int32(-1), 12] {
        let id = test081ExportFixture(); test081Seed(id, level: level); test081Pressure(id)
        let manifest = pagedCall(id)
        require(manifest.1 == nil && !test081IDs(manifest.0?["exported_capture_ids"]).contains(24),
            "test081_restart_index_must_be_zero_through_eleven")
    }
}
func test081BothDecisionCachePaths() {
    for deferred in [false, true] {
        let id = test081ExportFixture(); test081AllLevels(id, deferred: deferred); test081Pressure(id)
        let manifest = pagedCall(id)
        require(manifest.1 == nil && Set(24...35).isSubset(of: test081IDs(manifest.0?["exported_capture_ids"])),
            "test081_all_levels_in_both_cache_paths_"+String(deferred))
    }
    let overlap = test081ExportFixture()
    test081Seed(overlap, source: 12); test081Seed(overlap, level: 1, source: 14, command: 301)
    test081Pressure(overlap)
    let manifest = pagedCall(overlap)
    let selected = (manifest.0?["exported_capture_ids"]?.arrayValue ?? []).compactMap { $0.intValue }
    require(manifest.1 == nil && Set(selected).count == selected.count && Set([12, 14]).isSubset(of: Set(selected)) &&
        (report(overlap)["pinned_image_count"]?.intValue ?? 21) <= 20,
        "test081_map_and_critical_priority_overlap_uses_one_image_slot")
}
func test081ProfileBudgetsAndCompletePagedExport() {
    let id = test081ExportFixture(); test081AllLevels(id); test081Pressure(id); test081PaddedPNGs()
    defer { NG2RuntimeExportTestHooks.transformExportPNG = nil }
    let manifest = pagedCall(id)
    let critical: Set<Int> = [15, 201, 10, 11, 12, 13, 14]
    require(manifest.1 == nil && critical.union(Set(24...35)).isSubset(of: test081IDs(manifest.0?["exported_capture_ids"])) &&
        manifest.0?["profile"]?.stringValue == "normal-1-1-evidence-v2" &&
        manifest.0?["retained_images"]?.intValue == 20 && manifest.0?["exported_images"]?.intValue == 20 &&
        manifest.0?["total_bytes"]?.intValue == 10*1024*1024 && report(id)["pinned_image_count"]?.intValue == 20,
        "test081_twelve_decisions_seven_critical_and_full_20_PNG_10MiB_bound")
    require(call("necro_native_results", id).1 != nil, "test081_evidence_profile_requires_paged_export")
    test081ReadAllChunks(id, manifest.0!)
    NG2RuntimeExportTestHooks.transformExportPNG = nil
    let old = test081ExportFixture(evidence: false); test081AllLevels(old); test081Pressure(old); test081PaddedPNGs()
    let legacy = call("necro_native_results", old), oldManifest = pagedCall(old)
    require(legacy.1 == nil && oldManifest.1 == nil && oldManifest.0?["profile"]?.stringValue == "normal-1-1-v1" &&
        test081IDs(oldManifest.0?["exported_capture_ids"]) == critical.union([1]) &&
        oldManifest.0?["exported_capture_ids"] == legacy.0?["exported_capture_ids"] &&
        oldManifest.0?["total_bytes"]?.intValue == 4*1024*1024,
        "test081_legacy_profile_preserves_original_eight_priorities_and_4MiB")
}
func test081DecisionOwnershipAndMissingEvidence() {
    let id = test081ExportFixture(); test081AllLevels(id); test081Pressure(id)
    require(pagedCall(id, owner: "other-owner").1 != nil && call("necro_native_results", id, owner: "other-owner").1 != nil,
        "test081_public_export_owner_fence")
    let mismatch = runtime.handle(method: "necro_native_start", params: ["run_id": .string(id),
        "_necro_owner": .string("fixture-owner"), "profile": .string("normal-1-1-v1")])
    require(mismatch.1 != nil, "test081_same_run_cannot_change_immutable_profile")
    let manifest = pagedCall(id)
    require(manifest.1 == nil && !test081IDs(manifest.0?["exported_capture_ids"]).contains(1) &&
        test081IDs(manifest.0?["omitted_capture_ids"]).contains(1), "test081_old_bootstrap_image_honestly_omitted")
    require(NG2Fake.countTouches() == 0 && report(id)["workers_drained"]?.boolValue == true,
        "test081_preservation_never_claims_or_issues_game_progress")
    _ = test081ExportFixture()
    let historicalMismatch = runtime.handle(method: "necro_native_start", params: ["run_id": .string(id),
        "_necro_owner": .string("fixture-owner"), "profile": .string("normal-1-1-v1")])
    require(historicalMismatch.1 != nil, "test081_historical_run_cannot_change_immutable_profile")
}
let test091Critical: Set<Int> = [15, 201, 10, 11, 12, 13, 14]
let test091Decisions = Set(24...35)
let test091InvalidRejections = ["old_input", "old_current", "old_reason", "old_lead", "old_x",
    "old_kind", "old_started", "old_outcome", "no_transition", "capture_id", "capture_start", "capture_end",
    "last_completed", "input_changed", "moves", "lead", "x", "y", "current", "input", "reason", "terminal",
    "event_id", "kind", "source_id", "started", "outcome", "event_reason", "event_end", "generation",
    "start_prefix", "prefix", "start_inflight", "end_inflight", "unstable", "cancelled", "stopped",
    "run_inflight", "owner", "source_generation", "source_start_prefix", "source_prefix", "source_start_inflight",
    "source_end_inflight", "source_unstable", "source_missing", "source_state", "source_gold", "source_goods",
    "old_source_start", "source_zero", "capture_order", "command_ordinal", "command_target", "command_not_before",
    "command_deadline", "command_source_start", "command_phase_sample", "command_direction", "command_x", "command_y"]
func test091Seed(_ id: String, source: UInt64 = 174, rejected: UInt64 = 175, command: UInt64 = 14,
                 variant: String = "valid", deferred: Bool = false, recovering: Bool = false) {
    require(runtime.test091SeedInitialRejection(id, source: source, rejected: rejected, command: command,
        rgba: test081Floor(), variant: variant, deferred: deferred, recovering: recovering),
        "test091_seed_coherent_initial_rejection_snapshots")
}
func test091InitialRejectionSurvivesPressure() {
    let id = test081ExportFixture(); test081AllLevels(id); test091Seed(id); test081Pressure(id)
    let manifest = pagedCall(id)
    require(manifest.1 == nil && test081IDs(manifest.0?["exported_capture_ids"]).contains(175),
        "test091_initial_rejection_source_survives_pressure")
    require(test081IDs(manifest.0?["exported_capture_ids"]) == test091Critical.union(test091Decisions).union([175]) &&
        report(id)["pinned_image_count"]?.intValue == 20 && NG2Fake.countTouches() == 0,
        "test091_critical_seven_map_twelve_and_one_rejection_share_twenty_slots")
}
func test091InitialRejectionMetadataAndDeferred() {
    for deferred in [false, true] { for recovering in [false, true] {
        let id = test081ExportFixture(); test081AllLevels(id)
        test091Seed(id, variant: "gold_only", deferred: deferred, recovering: recovering)
        guard let expected = runtime.testOriginalFrameEvidence(id, captureIDs: [175])?[175] else {
            require(false, "test091_original_retained_rejection_raster"); return
        }
        test081Pressure(id)
        let manifest = pagedCall(id)
        let row = (manifest.0?["images"]?.arrayValue ?? []).compactMap { $0.objectValue }
            .first { $0["capture_id"]?.intValue == 175 }
        require(manifest.1 == nil && row != nil && test081Digest(expected.0) == row?["sha256"]?.stringValue &&
            expected.1.allSatisfy { key, value in row?[key] == value } &&
            row?["completed_prefix_start"]?.intValue == 13 && row?["completed_prefix_end"]?.intValue == 13 &&
            row?["stable_prefix"]?.boolValue == true && row?["inflight_start"]?.boolValue == false &&
            row?["inflight_end"]?.boolValue == false && NG2Fake.countTouches() == 0,
            "test091_original_PNG_hash_times_prefix_and_immediate_deferred_recovery_paths")
    } }
}
func test091InitialRejectionGuards() {
    for fault in test091InvalidRejections {
        let id = test081ExportFixture(); test091Seed(id, variant: fault); test081Pressure(id)
        let manifest = pagedCall(id)
        require(manifest.1 == nil && !test081IDs(manifest.0?["exported_capture_ids"]).contains(175),
            "test091_invalid_initial_rejection_not_promoted_"+fault)
        require(NG2Fake.countTouches() == 0, "test091_invalid_initial_rejection_never_sends_input_"+fault)
    }
}
func test091InitialRejectionReplacementAndMissing() {
    let id = test081ExportFixture(); test081AllLevels(id); test091Seed(id)
    test091Seed(id, source: 180, rejected: 181, command: 15); test081Pressure(id)
    let manifest = pagedCall(id), ids = test081IDs(manifest.0?["exported_capture_ids"])
    require(manifest.1 == nil && ids == test091Critical.union(test091Decisions).union([181]) &&
        !ids.contains(175) && test081IDs(manifest.0?["omitted_capture_ids"]).contains(175),
        "test091_one_rejection_reservation_replaces_prior_slot_honestly")
    let missing = test081ExportFixture(); test091Seed(missing, variant: "missing"); test081Pressure(missing)
    let absent = pagedCall(missing)
    require(absent.1 == nil && !test081IDs(absent.0?["exported_capture_ids"]).contains(175) &&
        test081IDs(absent.0?["omitted_capture_ids"]).contains(175) && NG2Fake.countTouches() == 0,
        "test091_missing_rejection_has_no_substitute_or_synthetic_PNG")
}
func test091InitialRejectionBudgetsAndOwner() {
    let id = test081ExportFixture(); test081AllLevels(id); test091Seed(id); test081Pressure(id)
    test081PaddedPNGs(); defer { NG2RuntimeExportTestHooks.transformExportPNG = nil }
    let manifest = pagedCall(id)
    require(manifest.1 == nil && manifest.0?["retained_images"]?.intValue == 20 &&
        manifest.0?["exported_images"]?.intValue == 20 && manifest.0?["total_bytes"]?.intValue == 10*1024*1024 &&
        manifest.0?["profile"]?.stringValue == "normal-1-1-evidence-v2" &&
        test081IDs(manifest.0?["exported_capture_ids"]) == test091Critical.union(test091Decisions).union([175]),
        "test091_exact_twenty_PNG_ten_MiB_with_all_existing_protected_evidence")
    require(pagedCall(id, owner: "other-owner").1 != nil && call("necro_native_results", id).1 != nil &&
        report(id)["workers_drained"]?.boolValue == true && NG2Fake.countTouches() == 0,
        "test091_same_owner_paged_only_drained_without_input")
    test081ReadAllChunks(id, manifest.0!)
    NG2RuntimeExportTestHooks.transformExportPNG = nil
    let old = test081ExportFixture(evidence: false); test081AllLevels(old); test091Seed(old); test081Pressure(old)
    test081PaddedPNGs()
    let legacy = call("necro_native_results", old), oldManifest = pagedCall(old)
    require(legacy.1 == nil && oldManifest.1 == nil && oldManifest.0?["profile"]?.stringValue == "normal-1-1-v1" &&
        test081IDs(oldManifest.0?["exported_capture_ids"]) == test091Critical.union([1]) &&
        oldManifest.0?["exported_capture_ids"] == legacy.0?["exported_capture_ids"] &&
        oldManifest.0?["total_bytes"]?.intValue == 4*1024*1024 && NG2Fake.countTouches() == 0,
        "test091_original_legacy_eight_priorities_and_four_MiB_are_unchanged")
}
final class Test092Clock {
    private let lock = NSLock()
    private var value: UInt64 = 1_000_000_000_000
    func now() -> UInt64 { lock.lock(); defer { lock.unlock() }; return value }
    func advance(_ ns: UInt64) { lock.lock(); value += ns; lock.unlock() }
}
final class Test092Flag {
    private let lock = NSLock()
    private var value = false
    func set() { lock.lock(); value = true; lock.unlock() }
    func get() -> Bool { lock.lock(); defer { lock.unlock() }; return value }
}
func test092Portrait(width: Int = 414, height: Int = 896, orientation: Int? = 1) -> Data {
    let bytes = Data(count: width*height*4)
    let provider = CGDataProvider(data: bytes as CFData)!
    let image = CGImage(width: width, height: height, bitsPerComponent: 8, bitsPerPixel: 32,
        bytesPerRow: width*4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
        bitmapInfo: CGBitmapInfo(rawValue: CGBitmapInfo.byteOrder32Big.rawValue |
            CGImageAlphaInfo.premultipliedLast.rawValue), provider: provider,
        decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
    let output = NSMutableData()
    let destination = CGImageDestinationCreateWithData(output, "public.tiff" as CFString, 1, nil)!
    let properties: CFDictionary? = orientation.map { [kCGImagePropertyOrientation: $0] as CFDictionary }
    CGImageDestinationAddImage(destination, image, properties)
    require(CGImageDestinationFinalize(destination), "test092_portrait_fixture_encoding")
    return output as Data
}
let test092Landscape = NG2Raster.png(test081Floor())!
func test092Configure(_ bytes: Data?, error: String? = nil) -> Test092Clock {
    NG2Fake.reset(.reply)
    let clock = Test092Clock()
    NG2RuntimeTestHooks.clock = { clock.now() }
    NG2Fake.lock.lock()
    NG2Fake.replyData = bytes; NG2Fake.replyError = error
    NG2Fake.captureTimeProvider = { clock.advance(1_000_000); return clock.now() }
    NG2Fake.lock.unlock()
    return clock
}
func test092Failure(_ id: String) -> [String: JSONValue]? { report(id)["capture_failure"]?.objectValue }
func test092Start(_ id: String) {
    diagnoseFixture(id)
    require(call("necro_native_start", id).1 == nil, "test092_public_start")
}
func test092Clean(_ id: String) {
    cancelDrain(id)
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = nil
    NG2Fake.lock.lock(); NG2Fake.beforeForegroundQuery = nil; NG2Fake.lock.unlock()
    fixtureFailureSnapshot = nil
}
// The no-input requirement ends at the first independently normal raster.
// Its controller may legitimately pause after observing that raster. Observe
// the boundary before C receives it instead of forbidding every later input.
func test092FirstNormalFence(minimumCaptureID: UInt64) -> Test092Flag {
    let seen = Test092Flag()
    NG2RuntimeTestHooks.beforeAnalysisFrameCommit = { capture, start, end, prefix, stable in
        guard !seen.get() else { return }
        require(capture >= minimumCaptureID && start < end && prefix == 0 && stable &&
            NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 1,
            "test092_portrait_wait_has_no_input_before_first_normal_raster_reaches_C")
        seen.set()
    }
    return seen
}
func test092NormalSources(_ id: String, excluding rejected: Set<Int>) -> Bool {
    let value = report(id)
    let captures = (value["captures"]?.arrayValue ?? []).compactMap { $0.objectValue?["id"]?.intValue }
    let events = (value["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    return events.filter { ($0["begin_ns"]?.intValue ?? 0) > 0 }.allSatisfy {
        guard let source = $0["source_capture_id"]?.intValue else { return false }
        return captures.contains(source) && !rejected.contains(source)
    }
}
func test092FirstPortraitWaitsForLandscape() {
    for orientation in [Int?(1), nil] { for scale in [1, 2] {
        let portrait = test092Portrait(width: 414*scale, height: 896*scale, orientation: orientation)
        _ = test092Configure(portrait)
        let id = identity()
        let normal = test092FirstNormalFence(minimumCaptureID: 2)
        NG2RuntimeTestHooks.beforeCaptureAdmission = {
            if NG2Fake.countRequests() > 0 {
                NG2Fake.lock.lock(); NG2Fake.replyData = test092Landscape; NG2Fake.lock.unlock()
            }
        }
        test092Start(id)
        pump("test092_first_portrait_reaches_terminal_or_normal_raster") {
            (report(id)["analyzed_capture_count"]?.intValue ?? 0) > 0 || drained(id)
        }
        let raster = report(id)["raster_samples"]?.arrayValue?.first?.objectValue
        require(normal.get() && (report(id)["analyzed_capture_count"]?.intValue ?? 0) > 0 &&
            test092Failure(id) == nil && NG2Fake.countRequests() >= 2 && NG2Fake.countActivations() == 1 &&
            raster?["source_width"]?.intValue == 896 && raster?["source_height"]?.intValue == 414 &&
            raster?["orientation"]?.intValue == 1 &&
            test092NormalSources(id, excluding: [1]),
            "test092_first_portrait_waits_for_landscape_without_rotation_input_or_relaunch")
        test092Clean(id)
    } }
}
func test092StartupBounds() {
    let portrait = test092Portrait()
    _ = test092Configure(portrait)
    var id = identity(); test092Start(id)
    pump("test092_finite_portrait_count_drains", timeout: 30) { drained(id) }
    require(NG2Fake.countRequests() == 64 && NG2Fake.countTouches() == 0 &&
        report(id)["reason"]?.intValue == 20 && report(id)["analyzed_capture_count"]?.intValue == 0 &&
        test092Failure(id)?["capture_id"]?.intValue == 64,
        "test092_portrait_count_is_finite_and_last_original_failure_is_reported")
    test092Clean(id)
    let clock = test092Configure(portrait)
    id = identity()
    NG2RuntimeTestHooks.beforeCaptureAdmission = {
        if NG2Fake.countRequests() == 1 {
            clock.advance(2_998_000_000)
        }
    }
    test092Start(id)
    pump("test092_original_deadline_equality_drains") { drained(id) }
    require(NG2Fake.countRequests() == 2 && report(id)["reason"]?.intValue == 20 &&
        test092Failure(id)?["capture_id"]?.intValue == 2 && NG2Fake.countTouches() == 0,
        "test092_original_activation_deadline_is_not_renewed")
    test092Clean(id)
    let admissionClock = test092Configure(portrait)
    id = identity()
    NG2RuntimeTestHooks.beforeCaptureAdmission = {
        if NG2Fake.countRequests() == 1 { admissionClock.advance(2_999_000_000) }
    }
    test092Start(id)
    pump("test092_no_request_at_original_deadline") { drained(id) }
    require(NG2Fake.countRequests() == 1 && test092Failure(id)?["capture_id"]?.intValue == 1 &&
        report(id)["reason"]?.intValue == 20 && NG2Fake.countTouches() == 0,
        "test092_deadline_equality_does_not_admit_another_capture")
    test092Clean(id)
}
func test092LateAdmittedNormalKeepsCaptureContract() {
    let clock = test092Configure(test092Portrait())
    let id = identity()
    let normal = test092FirstNormalFence(minimumCaptureID: 2)
    NG2RuntimeTestHooks.beforeCaptureAdmission = {
        if NG2Fake.countRequests() == 1 {
            clock.advance(2_998_000_000)
            NG2Fake.lock.lock(); NG2Fake.replyData = test092Landscape; NG2Fake.lock.unlock()
        }
    }
    NG2Fake.lock.lock()
    NG2Fake.captureTimeProvider = {
        clock.advance(NG2Fake.countRequests() == 1 ? 1_000_000_000 : 1_000_000)
        return clock.now()
    }
    NG2Fake.lock.unlock()
    test092Start(id)
    pump("test092_admitted_normal_raster_finishes_after_startup_deadline") {
        (report(id)["analyzed_capture_count"]?.intValue ?? 0) > 0 || drained(id)
    }
    require(normal.get() && (report(id)["analyzed_capture_count"]?.intValue ?? 0) > 0 && test092Failure(id) == nil &&
        NG2Fake.countRequests() >= 2 && test092NormalSources(id, excluding: [1]),
        "test092_normal_reply_already_admitted_before_deadline_retains_original_capture_contract")
    test092Clean(id)
}
func test092OtherFailuresRemainImmediate() {
    let fixtures: [(Data?, String?, String, String)] = [
        (NG2Fake.squarePNG, nil, "metadata", "aspect"),
        (Data(), nil, "source", "encoded_empty"),
        (nil, "direct capture failed", "reply", "capture_failed"),
        (test092Portrait(orientation: 3), nil, "metadata", "aspect"),
        (test092Portrait(width: 896, height: 414, orientation: 8), nil, "metadata", "aspect")]
    for (bytes, error, stage, code) in fixtures {
        _ = test092Configure(bytes, error: error)
        let id = identity(); test092Start(id)
        pump("test092_other_failure_drains") { drained(id) }
        require(NG2Fake.countRequests() == 1 && NG2Fake.countTouches() == 0 &&
            report(id)["reason"]?.intValue == 20 && test092Failure(id)?["stage"]?.stringValue == stage &&
            test092Failure(id)?["code"]?.stringValue == code,
            "test092_other_metadata_source_reply_and_EXIF_failures_are_not_retried")
        test092Clean(id)
    }
}
func test092NormalAndAnalysisFailuresEndWait() {
    _ = test092Configure(test092Landscape)
    let portrait = test092Portrait()
    var id = identity()
    let normal = test092FirstNormalFence(minimumCaptureID: 1)
    NG2RuntimeTestHooks.beforeCaptureAdmission = {
        if NG2Fake.countRequests() > 0 {
            let deadline = Date().addingTimeInterval(2)
            while (report(id)["analyzed_capture_count"]?.intValue ?? 0) == 0 && Date() < deadline {
                Thread.sleep(forTimeInterval: 0.001)
            }
            NG2Fake.lock.lock(); NG2Fake.replyData = portrait; NG2Fake.lock.unlock()
        }
    }
    test092Start(id)
    pump("test092_portrait_after_normal_raster_drains") { drained(id) }
    require(normal.get() && NG2Fake.countRequests() == 2 && report(id)["analyzed_capture_count"]?.intValue == 1 &&
        report(id)["reason"]?.intValue == 20 && test092Failure(id)?["capture_id"]?.intValue == 2 &&
        test092NormalSources(id, excluding: [2]), "test092_first_normal_raster_permanently_ends_startup_wait")
    test092Clean(id)
    _ = test092Configure(test092Landscape)
    id = identity(); NG2RuntimeTestHooks.analysisRGBA = { _ in Data() }
    test092Start(id)
    pump("test092_analysis_failure_drains") { drained(id) }
    require(NG2Fake.countRequests() == 1 && test092Failure(id)?["stage"]?.stringValue == "analysis" &&
        test092Failure(id)?["code"]?.stringValue == "invalid_rgba" && NG2Fake.countTouches() == 0,
        "test092_analysis_failure_is_never_treated_as_pending_presentation")
    test092Clean(id)
}
func test092AuthorityFences() {
    for fault in ["cancel", "owner", "lock", "foreground", "generation", "stale", "deadline"] {
        let clock = test092Configure(test092Portrait())
        let id = identity(), entered = Test092Flag()
        NG2Fake.lock.lock()
        NG2Fake.beforeForegroundQuery = {
            guard NG2Fake.countRequests() > 0, !entered.get() else { return }
            entered.set()
            if fault == "cancel" { _ = call("necro_native_cancel", id) }
            else if fault == "owner" { RemoteSession.shared.paused = true }
            else if fault == "lock" { LockStateMonitor.monitor.isLocked = true }
            else if fault == "foreground" { NG2Fake.lock.lock(); NG2Fake.frontPID = 41; NG2Fake.lock.unlock() }
            else if fault == "generation" { require(runtime.testFailureGeneration(id, advance: true) != nil, "test092_advance_generation") }
            else if fault == "stale" { clock.advance(1_000_000_001) }
            else { clock.advance(3_000_000_000) }
        }
        NG2Fake.lock.unlock()
        test092Start(id)
        pump("test092_fresh_query_is_reached") { entered.get() || drained(id) }
        require(entered.get(), "test092_portrait_rechecks_actual_foreground")
        if fault == "generation" { _ = call("necro_native_cancel", id) }
        pump("test092_lost_authority_query_drains") { drained(id) }
        let reason = report(id)["reason"]?.intValue
        let expected = ["cancel": 2, "owner": 5, "lock": 4, "foreground": 3]
        require(NG2Fake.countRequests() == 1 && NG2Fake.countTouches() == 0 &&
            NG2Fake.countActivations() == 1 && (expected[fault] == nil || reason == expected[fault]),
            "test092_query_return_cannot_revive_cancel_owner_lock_foreground_or_stale_authority")
        if fault == "generation" {
            require(test092Failure(id) == nil, "test092_old_generation_failure_does_not_mutate_current_run")
        }
        RemoteSession.shared.paused = false; LockStateMonitor.monitor.isLocked = false
        test092Clean(id)
    }
}
func test092QueuedQueryCancelRetainsLease() {
    _ = test092Configure(test092Portrait())
    let id = identity(), admitted = Test092Flag(), release = DispatchSemaphore(value: 0)
    NG2RuntimeTestHooks.beforeCaptureAdmission = {
        if NG2Fake.countRequests() == 0 {
            admitted.set(); require(release.wait(timeout: .now()+5) == .success, "test092_release_first_capture")
        }
    }
    test092Start(id)
    pump("test092_bootstrap_reaches_first_capture") { admitted.get() }
    release.signal()
    let deadline = Date().addingTimeInterval(3)
    while report(id)["main_ticket_outstanding"]?.boolValue != true && Date() < deadline {
        Thread.sleep(forTimeInterval: 0.002)
    }
    require(report(id)["main_ticket_outstanding"]?.boolValue == true, "test092_portrait_query_is_queued_on_main")
    _ = call("necro_native_cancel", id)
    require(!drained(id) && call("necro_native_start", identity()).1 != nil,
        "test092_queued_query_keeps_lease_until_actual_main_return")
    pump("test092_cancelled_main_query_drains") { drained(id) }
    require(NG2Fake.countRequests() == 1 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 1 &&
        test092Failure(id) == nil, "test092_queued_cancel_has_no_late_query_retry_input_or_failure")
    test092Clean(id)
}
func test092TimeoutStillDrainsExactCallback() {
    _ = test092Configure(test092Portrait())
    let id = identity()
    NG2RuntimeTestHooks.beforeCaptureAdmission = {
        if NG2Fake.countRequests() == 1 { NG2Fake.lock.lock(); NG2Fake.mode = .hold; NG2Fake.lock.unlock() }
    }
    test092Start(id)
    pump("test092_second_capture_timeout_is_visible", timeout: 4) { report(id)["capture_timed_out"]?.boolValue == true }
    require(!drained(id) && call("necro_native_start", identity()).1 != nil && NG2Fake.countRequests() == 2,
        "test092_timed_out_capture_retains_worker_and_lease")
    NG2Fake.release()
    pump("test092_exact_timed_out_callback_drains") { drained(id) }
    require(report(id)["reason"]?.intValue == 6 && NG2Fake.countTouches() == 0 &&
        test092Failure(id) == nil, "test092_timeout_is_not_hidden_by_startup_portrait_wait")
    test092Clean(id)
}
func test092StableInitialGuards() {
    for field in ["prefix", "inflight", "pid"] {
        _ = test092Configure(test092Portrait())
        let id = identity()
        NG2RuntimeTestHooks.beforeCaptureAdmission = {
            if NG2Fake.countRequests() == 0 {
                require(runtime.test092ChangeInitialCapture(id, field: field), "test092_initial_guard_setup")
                NG2RuntimeTestHooks.beforeCaptureAdmission = nil
            }
        }
        test092Start(id)
        pump("test092_invalid_initial_capture_drains") { drained(id) }
        require(NG2Fake.countRequests() == 1 && NG2Fake.countTouches() == 0 &&
            report(id)["analyzed_capture_count"]?.intValue == 0,
            "test092_changed_prefix_inflight_or_expected_pid_cannot_supply_retry_authority")
        test092Clean(id)
    }
}
if runsCase("all_restart_decisions_survive_pressure") { test081AllRestartDecisionsSurvivePressure() }
if runsCase("latest_decision_per_level_and_metadata") { test081LatestDecisionPerLevelAndMetadata() }
if runsCase("invalid_decision_evidence") { test081InvalidDecisionEvidence() }
if runsCase("both_decision_cache_paths") { test081BothDecisionCachePaths() }
if runsCase("profile_budgets_and_complete_paged_export") { test081ProfileBudgetsAndCompletePagedExport() }
if runsCase("decision_ownership_and_missing_evidence") { test081DecisionOwnershipAndMissingEvidence() }
if runsCase("initial_rejection_survives_pressure") { test091InitialRejectionSurvivesPressure() }
if runsCase("initial_rejection_metadata_and_deferred") { test091InitialRejectionMetadataAndDeferred() }
if runsCase("initial_rejection_guards") { test091InitialRejectionGuards() }
if runsCase("initial_rejection_replacement_and_missing") { test091InitialRejectionReplacementAndMissing() }
if runsCase("initial_rejection_budgets_and_owner") { test091InitialRejectionBudgetsAndOwner() }
if runsCase("first_portrait_waits_for_landscape") { test092FirstPortraitWaitsForLandscape() }
if runsCase("startup_bounds") { test092StartupBounds() }
if runsCase("late_admitted_normal_keeps_capture_contract") { test092LateAdmittedNormalKeepsCaptureContract() }
if runsCase("other_failures_remain_immediate") { test092OtherFailuresRemainImmediate() }
if runsCase("normal_and_analysis_failures_end_wait") { test092NormalAndAnalysisFailuresEndWait() }
if runsCase("authority_fences") { test092AuthorityFences() }
if runsCase("queued_query_cancel_retains_lease") { test092QueuedQueryCancelRetainsLease() }
if runsCase("timeout_still_drains_exact_callback") { test092TimeoutStillDrainsExactCallback() }
if runsCase("stable_initial_guards") { test092StableInitialGuards() }
