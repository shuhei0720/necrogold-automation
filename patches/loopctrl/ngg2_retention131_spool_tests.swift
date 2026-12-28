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
func s131Cleanup(operation: String = s131Operation) throws -> [String: Any] {
    try NG2CycleSpool.testRetentionCleanup(rootURL: s131Root, operationID: operation, owner: s131Owner,
        deadline: s131Deadline())
}
func s131Status(operation: String = s131Operation) throws -> [String: Any] {
    try NG2CycleSpool.testRetentionStatus(rootURL: s131Root, operationID: operation, owner: s131Owner)
}
/// A run that was received once and stays: a later sending of it was never received.
func s131Unsent(_ id: String) throws {
    _ = try t131Create(s131Root, id: id)
    _ = try NG2CycleSpool.testRecover(rootURL: s131Root, runID: id, owner: s131Owner)
        .createRecoveryExport(owner: s131Owner, forceFresh: true)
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
// TEST142: the controller replay trace takes only the terminal room the
// Spool sets aside, never another record's share. A trace that does not fit
// is dropped or noted, and the terminal record itself always commits.
func s131TraceExport(level: Int, random: Int, zeros: Int = 4096) -> Data {
    var data = Data(count: 128 + random + zeros)
    data.withUnsafeMutableBytes { raw in
        let bytes = raw.bindMemory(to: UInt8.self)
        var state = UInt64(0x9e37_79b9_7f4a_7c15) &* UInt64(level + 1)
        for index in 0..<random {
            state = state &* 6364136223846793005 &+ 1442695040888963407
            bytes[128 + index] = UInt8(truncatingIfNeeded: state >> 33)
        }
        for (index, byte) in "NG2TRACE".utf8.enumerated() { bytes[index] = byte }
        bytes[8] = 1; bytes[16] = UInt8(level)
    }
    return data
}
let s131TracePayloadBase: [String: Any] = ["controller": ["terminal": 1, "input_state": 0, "current_command_id": 0]]
func s131TraceEntry(_ exports: [Data], limit: Int) -> [String: Any] {
    NG2ReplayTrace.entry(exports: exports, limit: limit, payload: s131TracePayloadBase) ?? [:]
}
func s131TracePayload(_ trace: [String: Any]?) -> [String: Any] {
    var controller = s131TracePayloadBase["controller"] as! [String: Any], payload = s131TracePayloadBase
    if let trace { controller["trace"] = trace }
    payload["controller"] = controller
    return payload
}
// The payload's bytes as the Spool encodes them, independently of NG2ReplayTrace.
func s131TraceSize(_ trace: [String: Any]) throws -> Int {
    try t131Canonical(s131TracePayload(trace)).count
}
// The largest level-1 trace that fits `limit`, found by its random length.
func s131FullTrace(limit: Int) throws -> ([String: Any], Int) {
    var low = 0, high = limit
    while low < high {
        let middle = (low + high + 1) / 2
        if s131TraceEntry([s131TraceExport(level: 1, random: middle)], limit: limit)["data_base64"] != nil {
            low = middle
        } else { high = middle - 1 }
    }
    let trace = s131TraceEntry([s131TraceExport(level: 1, random: low)], limit: limit)
    return (trace, try s131TraceSize(trace))
}
// After a terminal record holding the largest trace, every other final
// record still fits at its own largest size: a PNG and its metadata, a
// 384 KiB export manifest and the publication receipt.
func s131FinishAfterTrace(_ store: NG2CycleSpool, exportID: String, _ label: String) throws {
    let frame = try store.frames()[0]
    _ = try store.commitPNG(captureID: frame.captureID, bytes: NG2CycleSpool.storedPNG(rgba: raw116),
        metadata: ["raw_sha256": frame.rawSHA256, "padding": String(repeating: "p", count: 3500)])
    var manifest: [String: Any] = ["schema": "ngg2-cycle-manifest-v1", "run_id": store.runID, "export_id": exportID,
        "padding": ""]
    let empty = try t131Canonical(manifest).count
    manifest["padding"] = String(repeating: "m", count: 384 * 1024 - empty)
    let bytes = try t131Canonical(manifest)
    t131Check(bytes.count == 384 * 1024, label + "_largest_manifest_built")
    let ref = try store.commitExportManifest(exportID: exportID, bytes: bytes)
    _ = try store.commitPublication(exportID: exportID, manifestSHA256: ref.sha256,
        archiveSHA256: String(repeating: "a", count: 64))
    t131Check(!store.readOnly, label + "_spool_writable_after_publication")
}
func s131TerminalTraceRoom() throws {
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
    let room = 512 * 1024
    // Selection: the most detailed export that fits, each held level once.
    let large = s131TraceExport(level: 0, random: 700_000)
    let middle = s131TraceExport(level: 1, random: 200_000)
    let small = s131TraceExport(level: 2, random: 0, zeros: 60_000)
    let picked = s131TraceEntry([large, middle, small], limit: room)
    t131Check(picked["level"] as? Int == 1 && picked["encoding"] as? String == "deflate-raw"
        && picked["raw_bytes"] as? Int == middle.count && picked["limit_bytes"] as? Int == room
        && picked["raw_sha256"] as? String == t131SHA(middle), "trace_falls_back_to_the_next_level_that_fits")
    let packed = Data(base64Encoded: picked["data_base64"] as? String ?? "") ?? Data()
    t131Check(picked["compressed_bytes"] as? Int == packed.count && packed.count > 0, "trace_compressed_length_recorded")
    // The exact edge: the whole payload plus the 1 KiB envelope margin.
    let size = try s131TraceSize(picked)
    t131Check(size + NG2ReplayTrace.envelope <= room, "trace_body_within_room")
    let edge = size + NG2ReplayTrace.envelope
    t131Check(s131TraceEntry([middle, small], limit: edge)["level"] as? Int == 1, "trace_fits_at_the_exact_room")
    t131Check(s131TraceEntry([middle, small], limit: edge - 1)["level"] as? Int == 2, "trace_one_byte_over_falls_back")
    // A level repeated by the C export (its image was not complete) is tried once.
    let again = s131TraceEntry([large, s131TraceExport(level: 0, random: 650_000)], limit: room)
    let tried = again["candidates"] as? [[String: Any]] ?? []
    t131Check(again["omitted"] as? String == "no-room" && again["level"] as? Int == 3 && tried.count == 1
        && tried[0]["level"] as? Int == 0 && tried[0]["raw_bytes"] as? Int == large.count
        && tried[0]["compressed_bytes"] as? Int == 0, "repeated_level_tried_once_and_noted")
    let none = s131TraceEntry([Data(count: 500)], limit: room)
    t131Check(none["omitted"] as? String == "no-trace" && (none["candidates"] as? [Any])?.isEmpty == true, "no_export_noted")
    t131Check(NG2ReplayTrace.entry(exports: [large], limit: 600, payload: s131TracePayloadBase) == nil
        && NG2ReplayTrace.entry(exports: [large], limit: 0, payload: s131TracePayloadBase) == nil,
        "no_trace_key_when_the_note_does_not_fit")

    // No final budget and less than 512 KiB left: the room is what remains
    // after every later final record at its largest size.
    let plain = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(142), owner: s131Owner,
        provenance: ["native_profile": "normal-1-1-irregular-v1", "clock_id": t131ID(7142)])
    _ = try plain.commitFrame(captureID: 1, rgba: raw116, metadata: ["generation": 1, "stable_prefix": true])
    t131Check(plain.terminalRecordLimit == room, "whole_room_with_ample_metadata")
    for index in 0..<3 {
        _ = try plain.commitRecord(kind: "test_filler", cycle: 0, payload: ["index": index,
            "filler": String(repeating: "f", count: 393_000)])
    }
    let limited = plain.terminalRecordLimit
    t131Check(limited > 200 * 1024 && limited < 400 * 1024, "room_shrinks_below_512k_with_other_records")
    let (fullPlain, plainSize) = try s131FullTrace(limit: limited)
    t131Check(plainSize + NG2ReplayTrace.envelope <= limited && plainSize + NG2ReplayTrace.envelope > limited - 64,
        "largest_trace_fills_the_limited_room")
    let plainRecord = try plain.commitRecord(kind: "terminal", cycle: 0, payload: s131TracePayload(fullPlain))
    let plainBytes = try plain.recordBytes(plainRecord).count
    t131Check(!plain.readOnly && plainBytes <= limited && plain.terminalRecordLimit == 0,
        "terminal_with_trace_commits_in_limited_room")
    try s131FinishAfterTrace(plain, exportID: t131ID(8142), "limited_room")

    // An irregular final budget: no room while an episode holds its credit,
    // the whole 512 KiB terminal credit once it is released.
    let irregular = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(143), owner: s131Owner,
        provenance: ["native_profile": "normal-1-1-irregular-v1", "clock_id": t131ID(7143)])
    _ = try irregular.commitFrame(captureID: 1, rgba: raw116, metadata: ["generation": 1, "stable_prefix": true])
    let token = try irregular.reserveIrregular(episode: 1, prefix: 0, generation: 1, knownCaptureIDs: [],
        futureRoles: 0, pinnedCaptureIDs: [])
    t131Check(irregular.terminalRecordLimit == 0, "no_room_while_irregular_episode_holds_credit")
    try irregular.releaseIrregular(token)
    t131Check(irregular.terminalRecordLimit == room, "terminal_credit_room_after_release")
    let (fullIrregular, irregularSize) = try s131FullTrace(limit: room)
    t131Check(irregularSize + NG2ReplayTrace.envelope > room - 64, "largest_trace_fills_the_terminal_credit")
    let irregularRecord = try irregular.commitRecord(kind: "terminal", cycle: 0, payload: s131TracePayload(fullIrregular))
    let irregularBytes = try irregular.recordBytes(irregularRecord).count
    t131Check(!irregular.readOnly && irregularBytes <= room
        && irregular.terminalRecordLimit == 0,
        "terminal_with_trace_commits_within_final_credit")
    try s131FinishAfterTrace(irregular, exportID: t131ID(8143), "final_budget")
}
// TEST143: the phone's state shares the terminal room with the payload. It is
// in the record when the whole payload plus the envelope margin fits and is
// left out, with the payload unchanged, when it does not. The trace is then
// sized against the payload that was kept.
func s131TerminalEnvironmentRoom() throws {
    let environment: [String: Any] = ["schema": "ngg2-environment-v1", "os": "Version 26.1 (Build 23B85)",
        "machine": "iPhone15,3", "processors": 6, "physical_memory": 5_917_114_368, "uptime_ns": 86_400_000_000_000,
        "thermal_state": 1, "low_power": false, "bundle_version": "5027"]
    let base = s131TracePayloadBase
    var controller = base["controller"] as! [String: Any], expected = base
    controller["environment"] = environment; expected["controller"] = controller
    let plain = try t131Canonical(base), whole = try t131Canonical(expected)
    t131Check(whole.count > plain.count + 200, "environment_fixture_has_a_size")
    let edge = whole.count + NG2ReplayTrace.envelope
    let kept = try t131Canonical(NG2ReplayTrace.described(payload: base, environment: environment, limit: edge))
    t131Check(kept == whole, "environment_kept_at_the_exact_room")
    let left = try t131Canonical(NG2ReplayTrace.described(payload: base, environment: environment, limit: edge - 1))
    t131Check(left == plain, "environment_left_out_one_byte_under_and_payload_unchanged")
    // Between the two sizes the record is what it was before the addition:
    // the same payload, and the trace note sized against it.
    let between = plain.count + NG2ReplayTrace.envelope + 170
    let saved = NG2ReplayTrace.described(payload: base, environment: environment, limit: between)
    let savedBytes = try t131Canonical(saved)
    let note = NG2ReplayTrace.entry(exports: [Data(count: 500)], limit: between, payload: saved) ?? [:]
    let before = NG2ReplayTrace.entry(exports: [Data(count: 500)], limit: between, payload: base) ?? [:]
    let noteBytes = try t131Canonical(note), beforeBytes = try t131Canonical(before)
    t131Check(savedBytes == plain && before["omitted"] as? String == "no-trace" && noteBytes == beforeBytes,
        "record_without_environment_is_saved_as_before")
    let none = try t131Canonical(NG2ReplayTrace.described(payload: base, environment: environment, limit: 0))
    t131Check(none == plain, "environment_left_out_without_room")
    // No controller object, or a state that is not JSON: the payload unchanged.
    let bare: [String: Any] = ["cycle": ["completed_shops": 0]]
    let bareBytes = try t131Canonical(bare)
    let bareAfter = try t131Canonical(NG2ReplayTrace.described(payload: bare, environment: environment, limit: 512 * 1024))
    t131Check(bareAfter == bareBytes, "payload_without_controller_unchanged")
    let invalid = NG2ReplayTrace.described(payload: base, environment: ["when": Date()], limit: 512 * 1024)
    t131Check(JSONSerialization.isValidJSONObject(invalid), "state_that_is_not_json_left_out")
    let invalidBytes = try t131Canonical(invalid)
    t131Check(invalidBytes == plain, "state_that_is_not_json_leaves_the_payload_unchanged")
}
// TEST146: the run's trace parts, from the controller's creation call, are
// `trace_part` records in their own room. They spend no metadata, no
// terminal credit and no record slot a final record needs; nothing comes
// after the terminal; recovery counts them in the same room.
func s131TracePart(number: Int, final: Bool, random: Int, zeros: Int = 4096) -> Data {
    var data = Data(count: 96 + random + zeros)
    data.withUnsafeMutableBytes { raw in
        let bytes = raw.bindMemory(to: UInt8.self)
        var state = UInt64(0x9e37_79b9_7f4a_7c15) &* UInt64(number + 7)
        for index in 0..<random {
            state = state &* 6364136223846793005 &+ 1442695040888963407
            bytes[96 + index] = UInt8(truncatingIfNeeded: state >> 33)
        }
        for (index, byte) in "NG2PART".utf8.enumerated() { bytes[index] = byte }
        func put(_ at: Int, _ value: Int) { for k in 0..<4 { bytes[at + k] = UInt8(truncatingIfNeeded: value >> (8 * k)) } }
        put(8, 1); put(12, 96); put(16, number); put(20, final ? 1 : 0); put(88, random + zeros)
    }
    return data
}
func s131TracePartsRoom() throws {
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
    // A whole part compresses alone and keeps its number, flag and digest.
    let raw = s131TracePart(number: 0, final: false, random: 1000, zeros: 200_000)
    let part = NG2ReplayTrace.pack(raw)
    t131Check(part?.number == 0 && part?.final == false && part?.rawBytes == raw.count
        && part?.rawSHA256 == t131SHA(raw) && (part?.packed.count ?? 0) > 0
        && (part?.packed.count ?? raw.count) < raw.count / 10, "part_packs_with_its_number_flag_and_digest")
    var unnamed = raw; unnamed[unnamed.startIndex] = 0
    t131Check(NG2ReplayTrace.pack(unnamed) == nil, "a_part_without_its_header_is_refused")
    t131Check(NG2ReplayTrace.pack(raw.dropLast()) == nil, "a_part_of_the_wrong_length_is_refused")
    t131Check(NG2ReplayTrace.pack(s131TracePart(number: 3, final: true, random: 0, zeros: 10))?.final == true,
        "the_last_part_is_marked")
    // About 1 MiB compressed per record, in order; an incompressible part alone.
    let big = (0..<3).compactMap { NG2ReplayTrace.pack(s131TracePart(number: $0, final: false, random: 1_000_000, zeros: 0)) }
    let bigGroups = NG2ReplayTrace.recordGroups(big)
    t131Check(big.count == 3 && bigGroups.map { $0.count } == [1, 1, 1], "incompressible_parts_take_a_record_each")
    let small = (0..<40).compactMap { NG2ReplayTrace.pack(s131TracePart(number: $0, final: $0 == 39, random: 30_000)) }
    let groups = NG2ReplayTrace.recordGroups(small)
    t131Check(small.count == 40 && groups.count == 2 && groups.flatMap { $0 }.map { $0.number } == Array(0..<40)
        && groups.allSatisfy { g in g.reduce(0) { $0 + $1.packed.count } <= NG2ReplayTrace.recordPackedBytes },
        "small_parts_share_records_in_order")
    let store = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(146), owner: s131Owner,
        provenance: ["native_profile": "normal-1-1-irregular-v1", "clock_id": t131ID(7146)])
    _ = try store.commitFrame(captureID: 1, rgba: raw116, metadata: ["generation": 1, "stable_prefix": true])
    let room = store.terminalRecordLimit, metadata = store.testRoomBytes()["metadata"] ?? -1
    let all = bigGroups + groups
    let bound = all.reduce(0) { $0 + NG2ReplayTrace.recordBound($1) }
    t131Check(store.traceRoom(records: all.count, bytes: bound), "room_for_every_part")
    t131Check(!store.traceRoom(records: 1, bytes: NG2CycleSpool.maximumTraceBytes + 1)
        && !store.traceRoom(records: 512, bytes: 1), "no_room_past_the_trace_room_or_the_record_slots")
    var refs: [NG2CycleSpool.RecordRef] = [], stored = 0
    for group in all {
        let ref = try store.commitRecord(kind: NG2CycleSpool.traceKind, cycle: 0, payload: NG2ReplayTrace.recordPayload(group))
        let bytes = try store.recordBytes(ref)
        t131Check(bytes.count <= 2 * 1024 * 1024 && bytes.count <= NG2ReplayTrace.recordBound(group), "record_within_its_bound")
        stored += bytes.count; refs.append(ref)
    }
    let counted = store.testRoomBytes()
    t131Check(counted["trace"] == stored && counted["metadata"] == metadata && store.terminalRecordLimit == room,
        "parts_spend_no_metadata_and_no_terminal_room")
    t131Check(refs.allSatisfy { $0.payload["parts"] == nil && $0.payload["schema"] as? String == NG2ReplayTrace.partRecordSchema },
        "parts_stay_on_disk_not_in_memory")
    let saved = try JSONSerialization.jsonObject(with: store.recordBytes(refs[3])) as! [String: Any]
    let rows = (saved["payload"] as! [String: Any])["parts"] as! [[String: Any]]
    t131Check(rows.count == groups[0].count && Data(base64Encoded: rows[0]["data_base64"] as! String) == small[0].packed
        && rows[0]["raw_sha256"] as? String == small[0].rawSHA256 && rows[0]["number"] as? Int == 0,
        "the_record_holds_the_compressed_parts")
    _ = try store.commitRecord(kind: "terminal", cycle: 0, payload: s131TracePayload(nil))
    t131Check(!store.readOnly && !store.traceRoom(records: 1, bytes: 1), "no_parts_after_the_terminal")
    try s131FinishAfterTrace(store, exportID: t131ID(8146), "after_trace_parts")
    let recovered = try NG2CycleSpool.testRecover(rootURL: s131Root, runID: t131ID(146), owner: s131Owner)
    let again = recovered.testRoomBytes()
    t131Check(again["trace"] == stored && (again["metadata"] ?? 0) < 2 * 1024 * 1024
        && again["records"] == store.testRoomBytes()["records"], "recovery_counts_parts_in_their_own_room")
    t131Check(try recovered.records().filter { $0.kind == NG2CycleSpool.traceKind }.allSatisfy { $0.payload["parts"] == nil },
        "recovery_keeps_parts_on_disk")
    // A part after the terminal is refused (the refusal freezes that store).
    let late = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(147), owner: s131Owner,
        provenance: ["native_profile": "normal-1-1-irregular-v1", "clock_id": t131ID(7147)])
    _ = try late.commitRecord(kind: "terminal", cycle: 0, payload: s131TracePayload(nil))
    s131Throws("a_part_after_the_terminal_is_refused") {
        _ = try late.commitRecord(kind: NG2CycleSpool.traceKind, cycle: 0, payload: NG2ReplayTrace.recordPayload([small[0]]))
    }
}
// TEST146 review P0-1: a continuous spool written by a build before TEST146
// names its successor's 156 MiB slot. Such spools stay on the phone (the
// retention keeps the last round); a new build still reads them whole.
func s131PreviousSlotReservation() throws {
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
    let rootID = t131ID(146_100), childID = t131ID(146_101), clock = t131ID(7_146_100)
    let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: s131Root, rootID: rootID, owner: s131Owner)
    let token = try quota.reserveNext(runID: rootID, index: 0, predecessorID: nil)
    let source = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: rootID, owner: s131Owner,
        provenance: provenance116(token, clock: clock), quota: quota, reservation: token)
    let next = try quota.reserveNext(runID: childID, index: 1, predecessorID: rootID)
    var previous = next.payload
    previous["slot_bytes"] = 156 * 1024 * 1024
    var accepted = true
    do { _ = try source.commitRecord(kind: "continuation_reservation", cycle: 0, payload: previous) } catch { accepted = false }
    t131Check(accepted && !source.readOnly, "a_156_mib_reservation_record_is_accepted")
    let recovered = try NG2CycleSpool.testRecover(rootURL: s131Root, runID: rootID, owner: s131Owner)
    let kept = try recovered.records()
    t131Check(!recovered.diagnosticInterrupted && kept.contains(where: { $0.kind == "continuation_reservation" }),
        "a_spool_with_a_156_mib_reservation_recovers_whole")
    var other = next.payload
    other["slot_bytes"] = 200 * 1024 * 1024
    t131Check(NG2CycleSpool.testReservationValue(other) == nil && NG2CycleSpool.testReservationValue(previous) != nil
        && NG2CycleSpool.testReservationValue(next.payload) != nil, "only_the_two_known_slot_sizes_are_read")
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
    // TEST142: with no irregular final budget, the terminal room is set
    // aside after a whole final budget and closes once the terminal exists.
    t131Check(source.terminalRecordLimit == 512 * 1024, "terminal_room_before_terminal")
    let terminal = try source.commitRecord(kind: "terminal", cycle: 0,
        payload: ["controller": ["terminal": 1, "input_state": 0, "current_command_id": 0, "continuous_campaign": controller]])
    t131Check(source.terminalRecordLimit == 0, "terminal_room_closed_after_terminal")
    _ = try source.sealContinuation(rootID: rootID, index: 0, predecessorID: nil, clockID: rootClock,
        terminal: terminal, continuation: controller, successor: next)
    t131Check(source.terminalRecordLimit == 0, "terminal_room_closed_after_seal")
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
    let pending = try? NG2CycleSpool.testUnpublishedRunIDs(rootURL: s131Root)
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
// TEST133: characterize accepted witness refusal without relaxing any guard.
let s133Keys = ["dev", "ino", "mode", "bytes", "ctime_s", "ctime_ns", "uid", "nlink"]
func s133Attributes(_ path: URL) -> [String: UInt64] {
    var value = stat()
    t131Check(lstat(path.path, &value) == 0 && value.st_dev >= 0 && value.st_size >= 0, "diagnostic133_stat")
    #if canImport(Darwin)
    let seconds = value.st_ctimespec.tv_sec, nanos = value.st_ctimespec.tv_nsec
    #else
    let seconds = value.st_ctim.tv_sec, nanos = value.st_ctim.tv_nsec
    #endif
    t131Check(seconds >= 0 && nanos >= 0, "diagnostic133_stat_time")
    return ["dev": UInt64(value.st_dev), "ino": UInt64(value.st_ino), "mode": UInt64(value.st_mode & 0o7777),
        "bytes": UInt64(value.st_size), "ctime_s": UInt64(seconds), "ctime_ns": UInt64(nanos),
        "uid": UInt64(value.st_uid), "nlink": UInt64(value.st_nlink)]
}
func s133Mask(_ before: [String: UInt64], _ after: [String: UInt64], directory: Bool) -> Int {
    var mask = 0
    for (index, key) in s133Keys.enumerated() where !directory || index < 3 {
        if before[key] != after[key] { mask |= 1 << index }
    }
    return mask
}
func s133Evidence(_ value: [String: Any]) throws {
    print("EVIDENCE RETENTION133 " + String(data: try t131Canonical(value), encoding: .utf8)!)
}
func s133JSON(_ path: URL) throws -> [String: Any] {
    try JSONSerialization.jsonObject(with: Data(contentsOf: path)) as! [String: Any]
}
func s133Snapshot() throws -> String {
    var rows: [String: Any] = [:]
    for kind in ["NGG2Cycles", "NGG2RecoveryExports", "NGG2Retention/quarantine/" + s131Operation] {
        let base = s131Root.appendingPathComponent(kind)
        guard FileManager.default.fileExists(atPath: base.path) else { continue }
        for case let relative as String in FileManager.default.enumerator(atPath: base.path)! {
            let path = base.appendingPathComponent(relative)
            var value = stat()
            t131Check(lstat(path.path, &value) == 0, "diagnostic133_snapshot_stat")
            let regular = value.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG)
            t131Check(regular || value.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR), "diagnostic133_snapshot_known_type")
            var row: [String: Any] = ["attributes": s133Attributes(path), "regular": regular]
            if regular { row["sha256"] = t131SHA(try Data(contentsOf: path)) }
            rows[kind + "/" + relative] = row
        }
    }
    return t131SHA(try t131Canonical(rows))
}
func s133Expected(_ kind: String, mask: Int) -> String {
    let stage = kind == "file_ctime" ? "file" : kind
    return "retention_" + stage + "_diff_" + String(format: "%02x", mask)
}
func s133Seed(_ kind: String) throws {
    t131Check(["active", "quarantine", "file_ctime"].contains(kind), "diagnostic133_known_seed")
    _ = try t131Create(s131Root, id: t131ID(1))
    _ = try t131Create(s131Root, id: t131ID(2), published: false)
    let cut = kind == "active" ? "retention_after_intent_sync" : "retention_after_directory_rename"
    var reached = 0
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if point == cut && reached == 0 { reached += 1; return false }
        return true
    }
    do { _ = try s131Cleanup() } catch {}
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    t131Check(reached == 1, "diagnostic133_requested_accepted_cut")
    let journalPath = s131Root.appendingPathComponent("NGG2Retention/journal.json")
    let journalBytes = try Data(contentsOf: journalPath), journal = try s133JSON(journalPath)
    let rows = journal["directories"] as! [[String: Any]]
    t131Check(rows.count == 1 && rows[0]["root"] as? String == "NGG2Cycles"
        && rows[0]["directory"] as? String == t131ID(1), "diagnostic133_one_exact_published_source")
    let id = rows[0]["source_id"] as! String
    let plan = try s133JSON(s131Root.appendingPathComponent("NGG2Retention/" + s131Operation + "/" + id + ".json"))
    let files = plan["files"] as! [[String: Any]]
    t131Check(!files.isEmpty, "diagnostic133_plan_has_files")
    let source = kind == "active" ? s131Root.appendingPathComponent("NGG2Cycles/" + t131ID(1))
        : s131Root.appendingPathComponent("NGG2Retention/quarantine/" + s131Operation + "/" + id)
    let target = kind == "file_ctime" ? source.appendingPathComponent(files[0]["name"] as! String) : source
    let before = s133Attributes(target)
    let contents: Data
    if kind == "file_ctime" { contents = try Data(contentsOf: target) } else { contents = Data() }
    t131Check(before["mode"] == (kind == "file_ctime" ? 0o600 : 0o700), "diagnostic133_original_private_mode")
    let access: Int32 = kind == "file_ctime" ? O_RDWR : O_RDONLY
    let fd = open(target.path, access | O_NOFOLLOW | O_CLOEXEC)
    t131Check(fd >= 0, "diagnostic133_mutation_open")
    if kind == "file_ctime" {
        for _ in 0..<32 {
            t131Check(fchmod(fd, 0o400) == 0 && fchmod(fd, 0o600) == 0, "diagnostic133_ctime_chmod")
            if s133Mask(before, s133Attributes(target), directory: false) != 0 { break }
        }
    } else {
        t131Check(fchmod(fd, 0o500) == 0, "diagnostic133_directory_chmod")
    }
    t131Check(fsync(fd) == 0, "diagnostic133_mutation_sync")
    close(fd)
    let after = s133Attributes(target), mask = s133Mask(before, after, directory: kind != "file_ctime")
    if kind == "file_ctime" {
        let afterContents = try Data(contentsOf: target)
        t131Check([0x10, 0x20, 0x30].contains(mask) && before["dev"] == after["dev"] && before["ino"] == after["ino"]
            && before["mode"] == after["mode"] && before["bytes"] == after["bytes"]
            && contents == afterContents, "diagnostic133_measured_ctime_only_same_payload")
    } else {
        t131Check(mask == 0x04, "diagnostic133_measured_mode_only")
    }
    let status = try s131Status()
    t131Check(status["state"] as? String == "running" && status["phase"] as? String == "commit"
        && status["retired_runs"] as? Int == 1, "diagnostic133_accepted_durable_journal")
    let keepPrefix = "NGG2Cycles/" + t131ID(2) + "/"
    let keepFiles = try t131Originals(s131Root).filter { $0.key.hasPrefix(keepPrefix) }
    t131Check(!keepFiles.isEmpty, "diagnostic133_has_protected_files")
    let expectation: [String: Any] = ["kind": kind, "cut": cut, "mask": mask, "expected_code": s133Expected(kind, mask: mask),
        "keep_files": keepFiles, "source_id": id, "retired_bytes": status["retired_bytes"]!,
        "before": before, "after": after, "journal_sha256": t131SHA(journalBytes), "source_snapshot_sha256": try s133Snapshot()]
    try t131Canonical(expectation).write(to: s131Root.appendingPathComponent("diagnostic133-expectation.json"))
    try s133Evidence(["phase": "seed", "kind": kind, "cut": cut, "mask": mask, "before": before, "after": after,
        "accepted": true, "payload_unchanged": true, "expected_code": s133Expected(kind, mask: mask)])
}
func s133Resume(_ kind: String) throws {
    let expectation = try s133JSON(s131Root.appendingPathComponent("diagnostic133-expectation.json"))
    let mask = (expectation["mask"] as! NSNumber).intValue
    let expected = s133Expected(kind, mask: mask)
    t131Check(expectation["kind"] as? String == kind && expectation["expected_code"] as? String == expected
        && (kind == "file_ctime" ? [0x10, 0x20, 0x30].contains(mask) : mask == 0x04), "diagnostic133_expected_shape")
    var observed = "no_error"
    do { try NG2CycleSpool.testReconcileRetention(rootURL: s131Root) }
    catch NG2CycleSpool.Failure.invalid(let code) { observed = code }
    catch { observed = "unexpected_error" }
    var blocked = false
    do { _ = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(55), owner: s131Owner) }
    catch { blocked = true }
    if kind == "file_ctime" {
        let journalPath = s131Root.appendingPathComponent("NGG2Retention/journal.json")
        let protected = expectation["keep_files"] as! [String: String]
        let keepPrefix = "NGG2Cycles/" + t131ID(2) + "/"
        let after = try t131Originals(s131Root).filter { $0.key.hasPrefix(keepPrefix) }
        let status = try s131Status()
        let id = expectation["source_id"] as! String
        let held = s131Root.appendingPathComponent("NGG2RetentionHeld/" + s131Operation + "/" + id + "/payload")
        let reclaimed = status["state"] as? String == "completed" && status["retired_runs"] as? Int == 1
            && status["retired_directories"] as? Int == 1 && status["retired_bytes"] as? Int == expectation["retired_bytes"] as? Int
            && !s131Exists(t131ID(1)) && !FileManager.default.fileExists(atPath: held.path)
        let journalPresent = FileManager.default.fileExists(atPath: journalPath.path)
        try s133Evidence(["phase": "resume", "kind": kind, "mask": mask, "expected_code": expected,
            "observed_code": observed, "new_source_blocked": blocked, "keep_preserved": after == protected,
            "accepted_journal_preserved": journalPresent, "reclaimed_verified_unchanged_source": reclaimed])
        t131Check(observed == "no_error" && !blocked && !journalPresent && after == protected && reclaimed,
            "same_device_ctime_verified_cleanup_and_new_source")
        return
    }
    t131Check(blocked, "diagnostic133_failed_reconcile_still_blocks_new_source")
    let journal = try Data(contentsOf: s131Root.appendingPathComponent("NGG2Retention/journal.json"))
    let snapshot = try s133Snapshot()
    t131Check(t131SHA(journal) == expectation["journal_sha256"] as? String
        && snapshot == expectation["source_snapshot_sha256"] as? String, "diagnostic133_failure_preserves_exact_source_and_journal")
    try s133Evidence(["phase": "resume", "kind": kind, "mask": mask, "expected_code": expected, "observed_code": observed,
        "new_source_blocked": blocked, "originals_preserved": true, "accepted_journal_preserved": true])
    t131Check(observed == expected, "diagnostic133_" + kind + "_fixed_condition")
}

if s131Case == "diagnostic_seed" {
    try s133Seed(CommandLine.arguments[3])
} else if ["diagnostic_active", "diagnostic_quarantine", "diagnostic_file_ctime"].contains(s131Case) {
    try s133Resume(String(s131Case.dropFirst("diagnostic_".count)))
} else if s131Case == "sent_and_unsent" {
    let old = try t131Create(s131Root, id: t131ID(1))
    let diagnostic = try t131Create(s131Root, id: t131ID(3), diagnostic: true)
    let pending = try t131Create(s131Root, id: t131ID(4), published: false)
    let before = try t131Originals(s131Root)
    let result = try s131Cleanup()
    s131Done(result, runs: 2, dirs: 2)
    let after = try t131Originals(s131Root)
    t131Check(!s131Exists(old.id) && !s131Exists(diagnostic.id) && s131Exists(pending.id)
        && after.allSatisfy { before[$0.key] == $0.value } && result["preserved_unpublished"] as? Int == 1, "unpublished_bytes_untouched_diagnostic_published_eligible")
    let tombstone = try NG2CycleSpool.testRetiredIdentity(rootURL: s131Root, id: old.id)!
    t131Check(tombstone["schema"] as? String == "ngg2-retired-identity-v2" && tombstone["bundle_index_sha256"] == nil
        && tombstone["disposition"] as? String == "published-log-retention", "disposition_never_claims_full_original_custody")
    s131Throws("retired_direct_create_refused") { _ = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: old.id, owner: s131Owner) }
    s131Done(try s131Cleanup(), runs: 2)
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
} else if s131Case == "terminal_trace_room" {
    try s131TerminalTraceRoom()
} else if s131Case == "terminal_environment_room" {
    try s131TerminalEnvironmentRoom()
} else if s131Case == "trace_parts_room" {
    try s131TracePartsRoom()
} else if s131Case == "previous_slot_reservation" {
    try s131PreviousSlotReservation()
} else if s131Case == "campaign_unpublished" || s131Case == "campaign_broken" {
    let (root, child) = try s131Campaign(child: true, publishedChild: false, brokenChild: s131Case == "campaign_broken")
    let before = try t131Originals(s131Root)
    let result = try s131Cleanup()
    s131Done(result, runs: 0, dirs: 0)
    t131Check(try t131Originals(s131Root) == before && s131Exists(root) && s131Exists(child), "uncollected_child_preserves_parent_links")
} else if s131Case == "consumed_uncreated" {
    let (root, missing) = try s131Campaign(child: false)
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
        deadline: s131Deadline())
    t131Check(closed["state"] as? String == "closed" && closed["reason"] as? String == "not_accepted", "unknown_authoritatively_closed")
    t131Check(try s131Cleanup()["state"] as? String == "closed", "late_cleanup_same_operation_permanently_refused")
    t131Check(try t131Originals(s131Root) == before, "closed_operation_keeps_all_original_bytes")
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
    let badRecovery = try t131Create(s131Root, id: t131ID(4), published: false)
    let sent = try t131AddRecoveryPublication(s131Root, runID: badRecovery.id)
    let folder = s131Root.appendingPathComponent("NGG2RecoveryExports")
    for name in try FileManager.default.contentsOfDirectory(atPath: folder.path) where name.hasPrefix(badRecovery.id) {
        for file in try FileManager.default.contentsOfDirectory(atPath: folder.appendingPathComponent(name).path) where file.hasSuffix("-published.json") {
            try s132RewriteJSON(folder.appendingPathComponent(name + "/" + file)) { value in
                var payload = value["payload"] as! [String: Any]
                t131Check(payload["manifest_sha256"] as? String == sent.manifestSHA, "startup_the_receipt_of_the_recovery")
                payload["manifest_sha256"] = String(repeating: "f", count: 64)
                value["payload"] = payload
            }
        }
    }
    let before = try t131Originals(s131Root), probe = s132StartupProbe()
    t131Check(probe.pending == [badACK.id, changedSession.id, missingTarget.id, badRecovery.id] && probe.rawReads == 0 && probe.pngReads == 0,
        "startup_bad_ack_changed_session_missing_manifest_and_bad_recovery_ack_remain_pending")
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
    let stale = try damaged.testRecoveryExports(owner: s131Owner)
    t131Check(!stale.contains { $0.recoveryExportID == export.recoveryExportID },
        "explicit_export_never_reuses_pre_corruption_source_snapshot")
    NG2CycleSpoolTestHooks.beforeContentRead = nil
} else if s131Case == "left_over_files" {
    // A file of an earlier build and one of an interrupted write go; anything unknown stops the cleaning.
    _ = try t131Create(s131Root, id: t131ID(1), published: false)
    s131Done(try s131Cleanup(), runs: 0)
    let folder = s131Root.appendingPathComponent("NGG2Retention")
    func leave(_ name: String) throws {
        let file = folder.appendingPathComponent(name)
        try Data("{}".utf8).write(to: file)
        try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: file.path)
    }
    func left() throws -> [String] { try FileManager.default.contentsOfDirectory(atPath: folder.path).sorted() }
    let clean = try left()
    try leave("policy.json"); try leave(".tmp-" + UUID().uuidString)
    let later = try NG2CycleSpool.testRetentionCleanup(rootURL: s131Root, operationID: t131ID(990129), owner: s131Owner,
        deadline: s131Deadline())
    t131Check(later["state"] as? String == "completed", "left_over_files_do_not_stop_the_cleaning")
    t131Check(try left() == clean, "left_over_files_are_removed")
    try leave("unknown.json")
    s131Throws("an_unknown_file_stops_the_cleaning") {
        let answer = try NG2CycleSpool.testRetentionCleanup(rootURL: s131Root, operationID: t131ID(990128), owner: s131Owner,
            deadline: s131Deadline())
        if answer["state"] as? String != "completed" { throw NG2CycleSpool.Failure.invalid("stopped") }
    }
    t131Check(try left().contains("unknown.json") && s131Exists(t131ID(1)), "an_unknown_file_and_the_unsent_run_stay")
} else if s131Case == "stage_seed" {
    _ = try t131Create(s131Root, id: t131ID(1)); _ = try t131Create(s131Root, id: t131ID(2), published: false)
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
        deadline: s131Deadline(), cancelled: { cancelled })
    t131Check(false, "requested_unaccepted_exit_cut_reached")
} else if s131Case == "stage_resume" {
    let before = try t131Originals(s131Root)
    let closed = try NG2CycleSpool.testRetentionResolve(rootURL: s131Root, operationID: s131Operation, owner: s131Owner,
        deadline: s131Deadline())
    let after = try t131Originals(s131Root)
    t131Check(closed["state"] as? String == "closed" && after == before, "fresh_close_keeps_originals_and_cleans_only_known_unaccepted_stage")
    t131Check(!FileManager.default.fileExists(atPath: s131Root.appendingPathComponent("NGG2Retention/" + s131Operation).path)
        && !FileManager.default.fileExists(atPath: s131Root.appendingPathComponent("NGG2Retention/active.json").path), "unaccepted_stage_and_pointer_removed_durably")
    s131Done(try s131Cleanup(operation: t131ID(990133)), runs: 1)
} else if s131Case == "crash_seed" {
    let converted = CommandLine.arguments.last != "unconverted"
    _ = try t131Create(s131Root, id: t131ID(1), converted: converted); try s131Unsent(t131ID(2))
    let cut = CommandLine.arguments[3]
    var injected = false
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if point == cut && !injected { injected = true; return false }; return true
    }
    do { _ = try s131Cleanup() } catch {}
    t131Check(injected, "actual_requested_crash_boundary_reached")
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    s131Throws("accepted_incomplete_transaction_blocks_new_source") { _ = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(55), owner: s131Owner) }
    print("EVIDENCE RETENTION131 accepted_crash_cut=" + cut)
} else if s131Case == "crash_resume" {
    let before = try t131Originals(s131Root).filter { $0.key.contains(t131ID(2)) }
    // A name that is there but was never synced with its directory is synced by the retry.
    let repairs = ["lookup_after_retired_mkdir_before_parent_sync": "lookup_existing_retired_directory_sync",
        "lookup_after_retired_rename_before_parent_sync": "lookup_existing_retired_file_sync",
        "lookup_after_receipt_rename_before_parent_sync": "lookup_existing_receipt_file_sync"]
    var passed = Set<String>()
    NG2CycleSpoolTestHooks.beforeBoundary = { passed.insert($0); return true }
    try NG2CycleSpool.testReconcileRetention(rootURL: s131Root)
    NG2CycleSpoolTestHooks.beforeBoundary = nil
    if let repair = repairs[CommandLine.arguments[3]] { t131Check(passed.contains(repair), "retry_syncs_what_the_cut_left") }
    s131Done(try s131Status(), runs: 1, dirs: 1)
    let after = try t131Originals(s131Root)
    t131Check(!s131Exists(t131ID(1)) && s131Exists(t131ID(2)) && after == before, "fresh_process_reconcile_completes_only_accepted_scope")
    t131Check(try NG2CycleSpool.testRetiredIdentity(rootURL: s131Root, id: t131ID(1)) != nil, "fresh_process_disposition_tombstone_preserved")
// Accepted volume-change recovery. The checker constructs only test data and
// verifies content, identities and namespace results independently after this exits.
} else if s131Case == "volume_recovery_seed" {
    let source = try t131Create(s131Root, id: t131ID(1), published: false)
    _ = try t131AddRecoveryPublication(s131Root, runID: source.id)
    try s131Unsent(t131ID(2))
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if point == "retention_after_intent_sync" {
            print("EVIDENCE RETENTION131 accepted_crash_cut=" + point)
            print("PASS TEST131 retention Spool volume_recovery_seed")
            exit(0)
        }
        return true
    }
    _ = try s131Cleanup()
    t131Check(false, "volume134_recovery_seed_cut_missing")
} else if s131Case == "volume_interrupt" {
    let cut = CommandLine.arguments[3]
    NG2CycleSpoolTestHooks.beforeBoundary = { point in
        if point == cut {
            print("EVIDENCE RETENTION134 cut=" + cut)
            print("PASS TEST131 retention Spool volume_interrupt")
            exit(0)
        }
        return true
    }
    try NG2CycleSpool.testReconcileRetention(rootURL: s131Root)
    t131Check(false, "volume134_requested_cut_missing")
} else if s131Case == "startup_only" {
    try NG2CycleSpool.testReconcileRetention(rootURL: s131Root)
    try NG2CycleSpool.testReconcileRetention(rootURL: s131Root)
} else if s131Case == "volume_resume" {
    if CommandLine.arguments.count == 6 {
        let scenario = CommandLine.arguments[4]
        let target = URL(fileURLWithPath: CommandLine.arguments[5])
        var injected = false
        func mutateOnce() {
            guard !injected else { return }
            injected = true
            do {
                let file = try FileHandle(forUpdating: target)
                defer { file.closeFile() }
                if scenario == "race_unlink_size" {
                    file.seekToEndOfFile()
                    file.write(Data([88]))
                } else {
                    let first = file.readData(ofLength: 1)
                    guard let byte = first.first else { t131Check(false, "race136_original_nonempty"); return }
                    file.seek(toFileOffset: 0)
                    file.write(Data([byte ^ 1]))
                }
                file.synchronizeFile()
                print("EVIDENCE RETENTION136 injected=" + scenario)
            } catch { t131Check(false, "race136_mutation_succeeded") }
        }
        if scenario == "same_device_time_only" {
            // Nothing but the change time, on every file and only once the plan is accepted.
            NG2CycleSpoolTestHooks.beforeBoundary = { point in
                guard point == "retention_before_unlink", !injected else { return true }
                injected = true
                let names = (try? FileManager.default.contentsOfDirectory(atPath: target.path)) ?? []
                for name in names {
                    let file = target.appendingPathComponent(name), before = s133Attributes(file)
                    for _ in 0..<64 where s133Mask(before, s133Attributes(file), directory: false) == 0 {
                        t131Check(chmod(file.path, 0o400) == 0 && chmod(file.path, 0o600) == 0, "time_only_chmod")
                    }
                    t131Check([0x10, 0x20, 0x30].contains(s133Mask(before, s133Attributes(file), directory: false)), "time_only_mask")
                }
                t131Check(!names.isEmpty, "time_only_names")
                print("EVIDENCE RETENTION136 injected=" + scenario)
                return true
            }
        } else if scenario.hasPrefix("race_read_") || scenario.hasPrefix("race_active_") {
            NG2CycleSpoolTestHooks.beforeContentRead = { name in
                if name == target.lastPathComponent { mutateOnce() }
                return true
            }
        } else {
            let boundary: String
            switch scenario {
            case "race_before_unlink": boundary = "retention_before_unlink"
            default: boundary = "retention_after_unlink"
            }
            NG2CycleSpoolTestHooks.beforeBoundary = { point in
                if point == boundary { mutateOnce() }
                return true
            }
        }
    }
    var reason = "none", completed = false, admitted = false
    var retiredBytes = -1, retiredDirectories = -1, retiredRuns = -1
    do {
        try NG2CycleSpool.testReconcileRetention(rootURL: s131Root)
        let first = try s131Status()
        try NG2CycleSpool.testReconcileRetention(rootURL: s131Root)
        let second = try s131Status()
        retiredBytes = first["retired_bytes"] as? Int ?? -1
        retiredDirectories = first["retired_directories"] as? Int ?? -1
        retiredRuns = first["retired_runs"] as? Int ?? -1
        let identical = try t131Canonical(first) == t131Canonical(second)
        completed = first["state"] as? String == "completed" && identical
    } catch NG2CycleSpool.Failure.invalid(let code) { reason = code }
    catch { reason = "unexpected_error" }
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
    do {
        _ = try NG2CycleSpool.testCreate(rootURL: s131Root, runID: t131ID(55), owner: s131Owner)
        admitted = true
    } catch {}
    let result: [String: Any] = ["reason": reason, "completed": completed, "admitted": admitted,
        "retired_bytes": retiredBytes, "retired_directories": retiredDirectories, "retired_runs": retiredRuns]
    print("EVIDENCE RETENTION134 " + String(data: try t131Canonical(result), encoding: .utf8)!)
    let progressExpected = CommandLine.arguments.count == 3 || CommandLine.arguments[3] == "progress"
    t131Check(progressExpected ? (completed && admitted) : (!completed && !admitted && reason != "none"), "volume134_expected_recovery")

} else { t131Check(false, "known_spool_case") }
print("PASS TEST131 retention Spool " + s131Case)
