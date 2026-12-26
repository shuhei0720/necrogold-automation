// TEST166: a finished run is read and published while the next one is played.
// The pixels, the UI and the clock are procedural; Ring, controller, Runtime,
// Spool and exporter are the production ones.  No phone and no game.
func save166Pixels(_ seed: Int) -> Data {
    var bytes = Data(count: NG2CycleSpool.rasterBytes)
    bytes.withUnsafeMutableBytes { raw in
        let p = raw.bindMemory(to: UInt8.self)
        for at in stride(from: 0, to: p.count, by: 4) {
            p[at] = UInt8(truncatingIfNeeded: at / 7 + seed); p[at+1] = UInt8(seed); p[at+2] = 71; p[at+3] = 255
        }
    }
    return bytes
}
func save166Folder(_ root: URL, _ name: String) throws -> URL {
    let folder = root.appendingPathComponent(name)
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true,
        attributes: [.posixPermissions: NSNumber(value: 0o700)])
    return folder
}
func save166Object(_ text: JSONValue?) -> [String: Any] {
    (try? JSONSerialization.jsonObject(with: Data((text?.stringValue ?? "").utf8))) as? [String: Any] ?? [:]
}
let save166Status: [String: JSONValue] = ["terminal": .bool(true), "workers_drained": .bool(true),
    "native_inflight": .bool(false), "input_state": .int(0), "ui_frozen": .bool(false)]
func save166Answer(_ label: String, _ work: () -> ([String: JSONValue]?, String?)) -> [String: JSONValue] {
    var answer: [String: JSONValue]?
    pump(label, timeout: 30) {
        let value = work()
        require(value.0 != nil || value.1 == "pending", label + "_only_waits")
        answer = value.0
        return answer != nil
    }
    return answer ?? [:]
}
func save166Picture(_ exporter: NG2CycleExport, _ row: [String: Any]) -> Data {
    let id = (row["capture_id"] as! NSNumber).uint64Value, total = row["bytes"] as! Int
    var bytes = Data()
    while bytes.count < total {
        let part = save166Answer("save166_picture_part") { exporter.chunk(captureID: id, offset: bytes.count) }
        bytes.append(Data(base64Encoded: part["data_base64"]!.stringValue!)!)
        require(part["next_offset"]?.intValue == bytes.count, "save166_picture_part_follows")
    }
    require(NG2CycleWire.hash(bytes) == row["sha256"] as? String, "save166_picture_is_the_listed_one")
    return bytes
}
func save166Spool(_ folder: URL, _ frames: Int) throws -> NG2CycleSpool {
    let spool = try NG2CycleSpool.testCreate(rootURL: folder, runID: identity(), owner: "fixture-owner")
    for index in 1...frames {
        _ = try spool.commitFrame(captureID: UInt64(index), rgba: save166Pixels(index), metadata: ["index": index])
    }
    return spool
}

/// Published runs of a campaign hold what they really have, open ones a whole slot.
func testSave166Quota(_ folder: URL) throws {
    let slot = NG2CycleSpool.CampaignQuota.slotBytes, whole = NG2CycleSpool.CampaignQuota.maximumBytes
    let measured = Array(repeating: 42_000_000, count: 80)
    require(NG2CycleSpool.CampaignQuota.admits(published: measured, unpublished: 1), "save166_eighty_saved_runs_leave_room")
    require(NG2CycleSpool.CampaignQuota.admits(published: [whole - slot], unpublished: 0) &&
        !NG2CycleSpool.CampaignQuota.admits(published: [whole - slot + 1], unpublished: 0) &&
        !NG2CycleSpool.CampaignQuota.admits(published: [whole - slot], unpublished: 1),
        "save166_the_total_is_the_same_one")
}
/// Every place of the alpha is looked at.
func testSave166Alpha(_ folder: URL) throws {
    for place in [3, 7, 11, 896 * 414 * 2 + 3, NG2CycleSpool.rasterBytes - 5, NG2CycleSpool.rasterBytes - 1] {
        var bytes = save166Pixels(3)
        bytes[place] = 254
        var refused = false
        let spool = try NG2CycleSpool.testCreate(rootURL: folder, runID: identity(), owner: "fixture-owner")
        do { _ = try spool.commitFrame(captureID: 1, rgba: bytes, metadata: [:]) }
        catch NG2CycleSpool.Failure.invalid(let reason) { refused = reason == "raster-alpha" }
        require(refused, "save166_a_transparent_pixel_is_refused_at_" + String(place))
    }
    _ = try save166Spool(folder, 1)
}
/// One picture is converted and listed; every frame stays in the records.
func testSave166Limited(_ folder: URL) throws {
    let spool = try save166Spool(folder, 6)
    let exporter = NG2CycleExport(spool: spool, status: save166Status, recovered: false, owner: "fixture-owner", pictures: [4])
    exporter.prepare()
    let payload = save166Answer("save166_limited_manifest") { exporter.manifest() }
    let manifest = save166Object(payload["manifest_json"])
    let images = manifest["images"] as? [[String: Any]] ?? [], records = manifest["records"] as? [[String: Any]] ?? []
    require(images.count == 1 && (images[0]["capture_id"] as? NSNumber)?.intValue == 4,
        "save166_only_the_wanted_picture_is_listed")
    require(records.filter({ $0["kind"] as? String == "frame" }).count == 6, "save166_every_frame_stays_in_the_records")
    require(manifest["complete"] as? Bool == false && manifest["interrupted"] as? Bool == false &&
        manifest["terminal"] as? Bool == true, "save166_a_limited_export_never_says_complete")
    require(NG2Raster.decode(save166Picture(exporter, images[0])) == save166Pixels(4), "save166_the_picture_is_the_original")
    let files = try FileManager.default.contentsOfDirectory(atPath: folder.appendingPathComponent("NGG2Cycles/" + spool.runID).path)
    require(files.filter({ $0.hasSuffix(".png") }).count == 1 && files.filter({ $0.hasSuffix(".rgba") }).count == 6,
        "save166_no_picture_is_converted_for_nothing_and_no_original_is_removed")
    require(exporter.chunk(captureID: 5, offset: 0).1 == "invalid_cycle_export_range", "save166_a_picture_left_out_is_no_picture_of_it")
    // The same manifest after the app was started again, by any reader.
    let reopened = try NG2CycleSpool.testRecover(rootURL: folder, runID: spool.runID, owner: "another-owner")
    let again = NG2CycleExport(spool: reopened, status: save166Status, recovered: true, owner: "another-owner")
    again.prepare()
    require(save166Answer("save166_recovered_manifest") { again.manifest() } == payload, "save166_the_frozen_manifest_says_itself_what_it_has")
}
/// TEST170: the pictures the cracked-wall judgements of an ordinary run were
/// made on are kept with its shop: every one that is stored.
func testSave170CrackPictures(_ folder: URL) throws {
    let stored = Set((1...6).map { UInt64($0) })
    require(NG2CycleExport.ordinaryPictures(shop: 4, cracks: [], stored: stored) == [4], "save170_a_run_without_a_crack_keeps_its_shop_alone")
    require(NG2CycleExport.ordinaryPictures(shop: 4, cracks: [2, 5], stored: stored) == [2, 4, 5], "save170_the_judged_pictures_go_with_the_shop")
    require(NG2CycleExport.ordinaryPictures(shop: 4, cracks: [2, 9], stored: stored) == [2, 4], "save170_a_picture_that_is_not_stored_is_not_promised")
    require(NG2CycleExport.ordinaryPictures(shop: 6, cracks: [1, 2, 3, 4, 5], stored: stored) == [1, 2, 3, 4, 5, 6], "save170_every_judged_picture")
    require(NG2CycleExport.ordinaryPictures(shop: 4, cracks: [4, 4], stored: stored) == [4], "save170_a_judgement_on_the_shop_picture_is_one_picture")
    let spool = try save166Spool(folder, 6)
    let exporter = NG2CycleExport(spool: spool, status: save166Status, recovered: false, owner: "fixture-owner",
        pictures: NG2CycleExport.ordinaryPictures(shop: 4, cracks: [2, 5], stored: stored))
    exporter.prepare()
    let manifest = save166Object(save166Answer("save170_manifest") { exporter.manifest() }["manifest_json"])
    let images = manifest["images"] as? [[String: Any]] ?? [], records = manifest["records"] as? [[String: Any]] ?? []
    require(images.compactMap({ ($0["capture_id"] as? NSNumber)?.intValue }).sorted() == [2, 4, 5], "save170_the_shop_and_the_judged_pictures_are_listed")
    require(records.filter({ $0["kind"] as? String == "frame" }).count == 6, "save170_every_frame_stays_in_the_records")
    for row in images {
        let capture = (row["capture_id"] as! NSNumber).intValue
        require(NG2Raster.decode(save166Picture(exporter, row)) == save166Pixels(capture), "save170_each_picture_is_the_original")
    }
    let files = try FileManager.default.contentsOfDirectory(atPath: folder.appendingPathComponent("NGG2Cycles/" + spool.runID).path)
    require(files.filter({ $0.hasSuffix(".png") }).count == 3 && files.filter({ $0.hasSuffix(".rgba") }).count == 6,
        "save170_no_other_picture_is_converted")
}
/// Side by side or one after another: the same pictures.
func testSave166Parallel(_ folder: URL) throws {
    var hashes: [[String]] = []
    for quiet in [true, false] {
        let spool = try save166Spool(folder, 7)
        let exporter = NG2CycleExport(spool: spool, status: save166Status, recovered: false, owner: "fixture-owner", quiet: quiet)
        exporter.prepare()
        let manifest = save166Object(save166Answer("save166_manifest_of_all") { exporter.manifest() }["manifest_json"])
        let images = manifest["images"] as? [[String: Any]] ?? []
        require(manifest["complete"] as? Bool == true && images.compactMap({ ($0["capture_id"] as? NSNumber)?.intValue }) == Array(1...7),
            "save166_all_pictures_in_their_order")
        for (index, row) in images.enumerated() where index % 3 == 0 {
            require(NG2Raster.decode(save166Picture(exporter, row)) == save166Pixels(index + 1), "save166_each_picture_is_its_own_original")
        }
        hashes.append(images.map { $0["sha256"] as? String ?? "" })
    }
    require(hashes[0] == hashes[1] && Set(hashes[0]).count == 7, "save166_the_pace_changes_no_picture")
}

/// The campaign of the TEST116 world, with a new made-up floor for every run.
func save166Campaign(_ root: URL) -> (String, Runtime116State) {
    runtime116Reset(root)
    let id = identity(), state = Runtime116State()
    let first = Runtime112UpperWorld(id, mirrored: false, cancelPartial: false)
    state.worlds.append(first); first.install(); runtime116Heartbeat(id)
    NG2RuntimeContinuousTestHooks.afterChildAdmitted = { _, _, childID, _ in
        let next = Runtime112UpperWorld(childID, mirrored: false, cancelPartial: false)
        state.locked { state.child = childID; state.admitted += 1; state.worlds.append(next) }
        next.install(); runtime116Heartbeat(id)
    }
    runtime116Begin(id)
    return (id, state)
}
/// While the next run plays, the finished one gives its records and the one
/// picture asked for, and takes its receipt.  The player goes on.
func testSave166DuringPlay(_ root: URL) {
    let (id, state) = save166Campaign(root)
    func moves(_ run: String) -> Int { report(run)["moves"]?.intValue ?? 0 }
    pump("save166_the_next_run_plays", timeout: 50) {
        _ = runtime116Status(id)
        let child = state.locked { state.child }
        return !child.isEmpty && moves(child) >= 1 || runtime116Drained(id)
    }
    let child = state.locked { state.child }, before = moves(child), touches = NG2Fake.countTouches()
    require(!child.isEmpty && runtime.hasLease && !runtime116Drained(id), "save166_the_campaign_is_being_played")
    let originals = runtime116RawHashes(root, id)
    require(originals.count > 1, "save166_the_finished_run_has_more_than_one_picture")
    let bad = cycleCall(id, "manifest", extra: ["images": .string("all")])
    require(bad.1?.code == -32602, "save166_only_the_known_choice_of_pictures_is_taken")
    var ready = false
    pump("save166_a_finished_run_is_readable_during_play", timeout: 12) {
        _ = runtime116Status(id)
        let answer = cycleCall(id, "manifest", extra: ["images": .string("shop")])
        if let error = answer.1 { require(error.code == -32094, "save166_the_manifest_only_waits") }
        ready = answer.0 != nil
        return ready
    }
    require(ready && runtime.hasLease && !runtime116Drained(id), "save166_reading_does_not_end_the_campaign")
    runtime116LiveExportBlocked(child)
    guard let prepared = runtime116PrepareSyntheticExport(id, label: "during_play", rootReplyBytes: Data()) else { return }
    let manifest = save166Object(.string(String(decoding: prepared.bytes, as: UTF8.self)))
    let images = manifest["images"] as? [[String: Any]] ?? [], records = manifest["records"] as? [[String: Any]] ?? []
    let shop = cyclePayload(id)["cycle"]?.objectValue?["capture_id"]?.intValue
    require(images.count == 1 && shop != nil && (images[0]["capture_id"] as? NSNumber)?.intValue == shop,
        "save166_an_ordinary_run_gives_its_shop_picture_only")
    require(records.filter({ $0["kind"] as? String == "frame" }).count == originals.count,
        "save166_the_records_of_all_its_pictures_are_there")
    // The receipt, again and again, and never for another archive.
    _ = runtime116PublishFixtureClaim(id, manifest: prepared.manifest, retired: true)
    require(runtime116RawHashes(root, id) == originals, "save166_nothing_is_removed_while_the_campaign_plays")
    runtime116LiveExportBlocked(child)
    pump("save166_the_player_goes_on", timeout: 50) {
        _ = runtime116Status(id)
        return moves(child) > before || state.locked { state.admitted } > 1 || runtime116Drained(id)
    }
    require(NG2Fake.countTouches() > touches || NG2Fake.paths().count > before,
        "save166_the_input_of_the_next_run_was_not_held_back")
    require(runtime116Payload(id, keepalive: false)["stop_reason"]?.stringValue ?? "none" == "none",
        "save166_saving_is_no_reason_to_stop")
    _ = call("necro_native_cancel", id); NG2Fake.release()
    pump("save166_the_campaign_ends", timeout: 50) { runtime116Drained(id) }
    let children = runtime116Children(id)
    guard let last = children.last?["run_id"]?.stringValue else { require(false, "save166_the_last_run_is_listed"); return }
    let all = runtime116RawHashes(root, last)
    // The run was stopped before its shop was judged: asking for the shop
    // only does not leave out a picture of such a run.
    let outcome = cyclePayload(last)["cycle"]?.objectValue?["outcome"]?.stringValue
    require(outcome != "negative" && all.count > 1, "save166_the_last_run_is_not_an_ordinary_one_" + (outcome ?? "none"))
    pump("save166_the_manifest_of_a_run_that_is_not_ordinary", timeout: 30) {
        let answer = cycleCall(last, "manifest", extra: ["images": .string("shop")])
        if let error = answer.1 { require(error.code == -32094, "save166_the_manifest_only_waits") }
        return answer.0 != nil
    }
    guard let whole = { () -> Runtime116PreparedExport? in
        runtime111Manifest(last, required: [])
        return runtime116PrepareSyntheticExport(last, label: "last", rootReplyBytes: Data())
    }() else { return }
    let end = save166Object(.string(String(decoding: whole.bytes, as: UTF8.self)))
    require((end["images"] as? [[String: Any]])?.count == all.count && end["complete"] as? Bool == true,
        "save166_the_last_run_keeps_every_picture")
}
/// The condition that refused the next run is in the records of the last one.
func testSave166Refused(_ root: URL) {
    let (id, state) = save166Campaign(root)
    // Room for what this run may still write, not for one more.
    NG2RuntimeCycleTestHooks.beforeIntentWrite = { _ in NG2CycleSpoolTestHooks.availableBytes = 300 * 1024 * 1024 }
    pump("save166_a_campaign_without_room_ends", timeout: 50) { _ = runtime116Status(id); return runtime116Drained(id) }
    let payload = runtime116Payload(id, keepalive: false)
    require(payload["stop_reason"]?.stringValue == "escrow_quota" && state.locked({ state.admitted == 0 }),
        "save166_no_run_is_started_without_room")
    let note = ir110Record(root, id, "storage_admission") ?? [:]
    require(note["condition"]?.stringValue == "quota_available_bytes" &&
        note["available_bytes"]?.intValue == 300 * 1024 * 1024 && ir110Record(root, id, "terminal") != nil,
        "save166_the_condition_is_recorded_before_the_end_of_the_run")
}
/// The one-tap loop itself, on the campaign of the TEST116 world.
final class Save166Port: NG2LoopPort {
    var ready: ((String) -> Void)?
    var refused: [String] = [], quietNow = false, loud = 0
    func call(_ method: String, _ params: [String: JSONValue]) -> ([String: JSONValue]?, JSONRPCError?) {
        var owned = params
        owned["_necro_owner"] = .string("fixture-owner")
        if method == "necro_native_start" {
            // This world begins on the floor, not on the pause screen.
            owned["initial_restart"] = nil; ready?(params["run_id"]!.stringValue!)
        }
        if params["mode"]?.stringValue == "campaign_status", quietNow { loud += 1 }
        let answer = runtime.handle(method: method, params: owned)
        if let error = answer.1, error.code != -32094 { refused.append("\(method) \(params["mode"]?.stringValue ?? "") \(error.code) \(error.message)") }
        return answer
    }
    func now() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1_000_000_000 }
    func date() -> Double { Date().timeIntervalSince1970 }
    func sleep(_ seconds: Double) { Thread.sleep(forTimeInterval: seconds) }
    func quiet(_ on: Bool) { quietNow = on }
    func identifier() -> String { UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased() }
    func gameInFront() -> Bool { true }
    func inFront() -> NG2LoopFront { .game }
    func paused() -> Bool { false }
    func freeBytes() -> Int64? { nil }
    func notify(title: String, body: String) {}
    var build: String { "5051" }
}
func testSave166Loop(_ root: URL) throws {
    runtime116Reset(root)
    let state = Runtime116State(), port = Save166Port()
    func world(_ id: String, _ campaign: String) {
        let next = Runtime112UpperWorld(id, mirrored: false, cancelPartial: false)
        state.locked { state.child = id; state.admitted += 1; state.worlds.append(next) }
        next.install(); runtime116Heartbeat(campaign)
    }
    port.ready = { world($0, $0) }
    NG2RuntimeContinuousTestHooks.afterChildAdmitted = { campaign, _, child, _ in world(child, campaign) }
    let output = CommandLine.arguments.count > 2 ? URL(fileURLWithPath: CommandLine.arguments[1]) : root
    let store = try NG2LoopStore(root: output.appendingPathComponent("NecroLoop"))
    let driver = NG2LoopDriver(port: port, store: store, resume: false)
    let gate = NSLock(); var done = false
    let thread = Thread { driver.run(); gate.lock(); done = true; gate.unlock() }
    thread.start()
    // The first run is written down while the campaign goes on.
    pump("save166_the_loop_writes_a_run_down_during_play", timeout: 80) { store.runs().count == 1 && driver.snapshot.counts.runs == 1 }
    let first = store.runs()[0]
    let raw = runtime116RawHashes(root, first.runID).values      // the clean-up at the end removes them
    require(driver.snapshot.phase == .playing && runtime.hasLease && first.duringPlay == true && first.kind == .confirmed && !first.whole
        && first.picture != nil, "save166_it_is_the_ordinary_one_and_the_game_is_being_played")
    driver.requestStop(); NG2Fake.release()
    pump("save166_the_loop_ends", timeout: 80) { gate.lock(); defer { gate.unlock() }; return done }
    let runs = store.runs(), end = driver.snapshot
    require(end.end?.code == "user" && runs.count == state.locked { state.admitted } && end.counts.runs == runs.count,
        "save166_every_run_is_written_down_once_" + String(runs.count))
    require(runs.last?.whole == true && runs.dropLast().allSatisfy { $0.duringPlay == true && !$0.whole }, "save166_only_the_last_one_after_it")
    require(port.refused.isEmpty && port.loud == 0, "save166_nothing_is_refused " + port.refused.joined(separator: "; "))
    let picture = try Data(contentsOf: store.pictureURL(first.picture!))
    require(raw.count > 1 && NG2Raster.decode(picture).map(NG2CycleWire.hash).map(raw.contains) == true, "save166_its_picture_is_one_of_its_originals")
    let share = try store.makeShare(build: "5051")
    require(share.runIDs.count == runs.count && share.left == 0, "save166_every_run_can_be_sent")
}

let root166 = FileManager.default.temporaryDirectory.appendingPathComponent("save166-" + UUID().uuidString)
try FileManager.default.createDirectory(at: root166, withIntermediateDirectories: true,
    attributes: [.posixPermissions: NSNumber(value: 0o700)])
let case166 = CommandLine.arguments.last ?? ""
let folder166 = try save166Folder(root166, "case")
switch case166 {
case "quota": try testSave166Quota(folder166)
case "alpha": try testSave166Alpha(folder166)
case "limited": try testSave166Limited(folder166)
case "parallel": try testSave166Parallel(folder166)
case "crack_pictures": try testSave170CrackPictures(folder166)
case "during_play", "refused_next", "loop":
    NG2RuntimeCycleTestHooks.spoolRoot = root166
    NG2RuntimeCycleTestHooks.notificationAuthorization = "authorized"
    cycleFixtureProfile = "normal-1-1-irregular-v1"
    pump("save166_prepare_ready") { cycleCall(identity(), "prepare").0?["payload"]?.objectValue?["ready"]?.boolValue == true }
    switch case166 {
    case "during_play": testSave166DuringPlay(folder166)
    case "refused_next": testSave166Refused(folder166)
    default: try testSave166Loop(folder166)
    }
default: require(false, "save166_unknown_case")
}
try? FileManager.default.removeItem(at: root166)
print("PASS save166 " + case166)
