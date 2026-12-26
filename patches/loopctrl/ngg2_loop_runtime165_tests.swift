// TEST165: the production loop (NG2LoopDriver, NG2LoopStore) on the production
// Runtime, spool and exporter, with the fake screen of ngg2_runtime_fakes.
// TEST116 and TEST131 helpers precede it.  It proves that the in-app owner is
// accepted, that every run is collected, acknowledged and dropped, and that a
// run that ended without a result is followed by the next one.  It is not a
// model of the game and not an iPhone.
private let loop165Case = CommandLine.arguments.dropFirst().first ?? ""
private func check165(_ value: Bool, _ what: String, line: Int = #line) {
    if value { return }
    print("FAIL loop165 \(loop165Case):\(line) \(what)"); exit(1)
}
private final class HostPort165: NG2LoopPort {
    var notices: [String] = []
    var refused: [String] = []
    var fetched: [String: Int] = [:]
    /// What each campaign said of its last input and of its end, when it was over, in the order of the campaigns.
    var ends: [(root: String, input: Int, frozen: Bool, reason: String)] = []
    func call(_ method: String, _ params: [String: JSONValue]) -> ([String: JSONValue]?, JSONRPCError?) {
        var owned = params; owned[NG2Runtime.ownerParam] = .string(NG2Runtime.appOwner)
        let answer = NG2Runtime.shared.handle(method: method, params: owned)
        if let error = answer.1, error.code != -32094 { refused.append("\(method) \(params["mode"]?.stringValue ?? "") \(error.code) \(error.message)") }
        if params["mode"]?.stringValue == "manifest", answer.0 != nil { fetched[params["run_id"]!.stringValue!, default: 0] += 1 }
        if params["mode"]?.stringValue == "campaign_status", let status = answer.0?["payload"]?.objectValue,
           status["terminal"] == .bool(true), status["workers_drained"] == .bool(true),
           let root = params["run_id"]?.stringValue, ends.last?.root != root {
            ends.append((root, status["input_state"]?.intValue ?? -1, status["ui_frozen"] != .bool(false),
                         status["stop_reason"]?.stringValue ?? ""))
        }
        return answer
    }
    func paused() -> Bool { RemoteSession.shared.paused }
    func freeBytes() -> Int64? { nil }
    func now() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1_000_000_000 }
    func date() -> Double { Date().timeIntervalSince1970 }
    func sleep(_ seconds: Double) { Thread.sleep(forTimeInterval: seconds) }
    func quiet(_ on: Bool) {}
    func identifier() -> String { UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased() }
    func gameInFront() -> Bool { ForegroundApp.frontmostPID() == 42 }
    /// The game is process 42 of the fakes and process 7 is another app.
    func inFront() -> NG2LoopFront {
        let front = ForegroundApp.frontmostPID()
        return front == 42 ? .game : (front == 7 ? .other : .home)
    }
    func notify(title: String, body: String) { notices.append(title + " " + body) }
    var build: String { "5050" }
}
private let store165 = try NG2LoopStore(root: root116.appendingPathComponent("NecroLoop"))
private let port165 = HostPort165()
private func directories165() -> [String] {
    ((try? FileManager.default.contentsOfDirectory(atPath: root116.appendingPathComponent("NGG2Cycles").path)) ?? [])
        .filter { $0.count == 32 }.sorted()
}
private func play165(until limit: Double = 200, _ during: ((NG2LoopDriver, NG2LoopState) -> Void)? = nil) -> NG2LoopState {
    let driver = NG2LoopDriver(port: port165, store: store165, resume: false)
    var done = false
    let thread = Thread { driver.run(); DispatchQueue.main.async { done = true } }
    thread.start()
    let end = Date().addingTimeInterval(limit)
    while !done && Date() < end {
        RunLoop.current.run(until: Date().addingTimeInterval(0.01)); during?(driver, driver.snapshot)
    }
    let state = driver.snapshot
    print("EVIDENCE loop165 \(loop165Case) phase=\(state.phase) end=\(state.end?.code ?? "none") counts=\(state.counts) runs=\(store165.runs().map { "\($0.kind):\($0.reasonName):\($0.campaignReason)" }) refused=\(port165.refused)")
    check165(done, "the loop did not end")
    check165(store165.loadState() == state, "the written state is the last state")
    return state
}
/// Every recording opens, and nothing of the native side is left behind.
private func stored165(_ count: Int) {
    let runs = store165.runs()
    check165(runs.count == count, "\(runs.count) runs kept, \(count) expected")
    for run in runs {
        let url = store165.archiveURL(run.archive ?? "none")
        guard let hash = try? NG2LoopHash.sha256(file: url) else { check165(false, "no recording of \(run.runID)"); return }
        check165(hash.digest == run.sha256 && hash.bytes == run.bytes, "the recording is the acknowledged one")
    }
    check165(directories165().isEmpty, "left on the native side: \(directories165())")
    check165(port165.fetched.count == count && port165.fetched.values.allSatisfy { $0 == 1 }, "each run is fetched once: \(port165.fetched)")
}

NG2RuntimeCycleTestHooks.spoolRoot = root116
NG2CycleSpoolTestHooks.availableBytes = 64 * 1024 * 1024 * 1024
switch loop165Case {
case "goes_on_until_the_guard":
    // The fake screen stays on the pause menu: no restart is ever confirmed.
    NG2Fake.reset(.pause)
    let state = play165()
    check165(state.end?.code == "noProgress" && state.counts.campaigns == NG2LoopPolicy.idleCampaigns, "three campaigns, then the guard")
    check165(state.counts.runs == state.counts.campaigns && state.counts.shops == 0, "one run each")
    check165(port165.notices.count == 1, "says that it stopped")
    check165(store165.runs().allSatisfy { $0.whole && $0.picture != nil }, "with their pictures")
    stored165(state.counts.runs)
    let share = try store165.makeShare(build: "5050")
    check165(share.files.count == state.counts.runs + 1, "files to send")
    let copy = URL(fileURLWithPath: CommandLine.arguments[3]).appendingPathComponent("share")
    try? FileManager.default.removeItem(at: copy)
    try FileManager.default.copyItem(at: store165.root.appendingPathComponent("share"), to: copy)
case "a_pause_that_did_nothing":
    // TEST170, e34a0a4e: a PAUSE is sent and answered and the game stays on
    // its floor, as under the finger of the user.  The run ends without its
    // pause screen, the tap being over (input state 3).  The loop starts the
    // next campaign, and that one reads the floor before it pauses and restarts.
    NG2Fake.reset(.walk)
    NG2Fake.lock.lock(); NG2Fake.walkGoodsEnabled = false; NG2Fake.lock.unlock()
    // The pause menu of this case has its restart label, as in the game.
    var menu171 = Data(count: 896 * 414 * 4)
    menu171.withUnsafeMutableBytes { ng2_test_pause_restart($0.bindMemory(to: UInt8.self).baseAddress, $0.count) }
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); defer { NG2Fake.lock.unlock() }
        return NG2Fake.walkPaused ? menu171 : original
    }
    var taps171: [String] = []
    NG2Fake.cycleTap = { x, y in
        NG2Fake.lock.lock(); defer { NG2Fake.lock.unlock() }
        if x == 390 && y == 448 {
            if taps171.isEmpty { NG2Fake.walkPaused = false; taps171.append("pause without effect") } else { taps171.append("pause") }
        } else if x == 144 && y == 448 { NG2Fake.walkPaused = false; taps171.append("restart") }
        else { taps171.append("other \(x) \(y)") }
    }
    let state = play165 { driver, _ in
        NG2Fake.lock.lock(); let restarted = taps171.contains("restart"); NG2Fake.lock.unlock()
        if restarted { driver.requestStop() }
    }
    NG2RuntimeCycleTestHooks.rgba = nil
    NG2Fake.lock.lock(); let taps = taps171; NG2Fake.lock.unlock()
    print("EVIDENCE loop165 \(loop165Case) taps=\(taps)")
    check165(state.end?.code == "user" && state.counts.campaigns == 2, "the next campaign is started: \(state.end?.code ?? "none"), \(state.counts.campaigns)")
    check165(Array(taps.prefix(3)) == ["pause without effect", "pause", "restart"], "it pauses the floor it reads, then restarts: \(taps)")
    let first = store165.runs().first
    check165(first?.kind == .unreadable && first?.reasonName == "capture" && first?.whole == true, "the run that lost its pause screen is kept whole")
    // The end this case is about: the tap was sent and answered (3), and the
    // Runtime has not frozen its screen.  Without it the case proves nothing.
    print("EVIDENCE loop165 \(loop165Case) ends=\(port165.ends.map { "\($0.input):\($0.frozen):\($0.reason)" })")
    check165(port165.ends.first?.input == 3 && port165.ends.first?.frozen == false && port165.ends.first?.reason == "unknown",
             "the first campaign ends with an answered tap: \(port165.ends)")
    check165(port165.refused.isEmpty && port165.notices.isEmpty, "nothing is refused and nothing is told: \(port165.refused)")
    stored165(2)
case "returns_after_the_own_pause":
    // TEST171: the first PAUSE goes onto a notification.  It is sent and
    // answered, the game shows no pause screen, and another app is in front
    // from that tap on.  The run ends without its pause screen.  The loop
    // begins the next campaign although the game is not in front, the Runtime
    // opens the game as at the first run of every campaign, and that campaign
    // reads the floor, pauses and restarts.  While the other app is in front
    // the pictures are that app's (a light page), and nothing is tapped.
    NG2Fake.reset(.walk)
    NG2Fake.lock.lock(); NG2Fake.walkGoodsEnabled = false; NG2Fake.lock.unlock()
    var menu171 = Data(count: 896 * 414 * 4)
    menu171.withUnsafeMutableBytes { ng2_test_pause_restart($0.bindMemory(to: UInt8.self).baseAddress, $0.count) }
    let page171 = Data(repeating: 235, count: 896 * 414 * 4)
    var pages171 = 0
    NG2RuntimeCycleTestHooks.rgba = { original in
        NG2Fake.lock.lock(); defer { NG2Fake.lock.unlock() }
        if NG2Fake.frontPID == 7 { pages171 += 1; return page171 }
        return NG2Fake.walkPaused ? menu171 : original
    }
    var taps171: [String] = []
    NG2Fake.cycleTap = { x, y in
        NG2Fake.lock.lock(); defer { NG2Fake.lock.unlock() }
        if NG2Fake.frontPID == 7 { taps171.append("other: a tap onto the other app \(x) \(y)") }
        else if x == 390 && y == 448 {
            if taps171.isEmpty { NG2Fake.walkPaused = false; NG2Fake.frontPID = 7; taps171.append("pause onto a notification") }
            else { taps171.append("pause") }
        } else if x == 144 && y == 448 { NG2Fake.walkPaused = false; taps171.append("restart") }
        else { taps171.append("other \(x) \(y)") }
    }
    var opened171 = NG2Fake.countActivations(), came171 = 0
    let state = play165 { driver, _ in
        NG2Fake.lock.lock()
        // The game comes to the front when the Runtime opens it, and only then.
        if NG2Fake.activations > opened171 {
            opened171 = NG2Fake.activations
            if NG2Fake.frontPID == 7 { NG2Fake.frontPID = 42; came171 += 1 }
        }
        let restarted = taps171.contains("restart")
        NG2Fake.lock.unlock()
        if restarted { driver.requestStop() }
    }
    NG2RuntimeCycleTestHooks.rgba = nil
    NG2Fake.lock.lock(); let taps = taps171; NG2Fake.lock.unlock()
    let first171 = store165.runs().first
    print("EVIDENCE loop165 \(loop165Case) taps=\(taps) opened=\(opened171) came=\(came171) returns=\(state.returns?.count ?? 0) pages=\(pages171) first=\(first171?.reasonName ?? "none")")
    print("EVIDENCE loop165 \(loop165Case) ends=\(port165.ends.map { "\($0.input):\($0.frozen):\($0.reason)" })")
    check165(state.end?.code == "user" && state.counts.campaigns == 2, "the next campaign is started: \(state.end?.code ?? "none"), \(state.counts.campaigns)")
    check165(came171 == 1 && state.returns?.count == 1, "the game is opened again once, and it is written down: \(came171), \(state.returns?.count ?? 0)")
    check165(Array(taps.prefix(3)) == ["pause onto a notification", "pause", "restart"] && !taps.contains { $0.hasPrefix("other") },
             "nothing is tapped while the other app is in front: \(taps)")
    check165(state.returns?.first?.campaign == store165.runs().last?.campaign, "the campaign that went back is named")
    // The first run ended over the other app's picture without its pause screen (a page that is
    // not the game's picture ends it with `geometry`), and the loop went back before the next campaign.
    check165(pages171 > 0 && first171?.kind == .unreadable && ["geometry", "screen", "capture", "foreground"].contains(first171?.reasonName ?? ""),
             "the first run ended over the other app: \(first171?.reasonName ?? "none"), \(pages171)")
    check165(port165.ends.first?.input == 3, "its pause was sent and answered: \(port165.ends)")
    check165(port165.notices.isEmpty, "nothing is told: \(port165.notices)")
    stored165(2)
case "leaves_with_the_game":
    // Process 7 is another app (HostPort165.inFront).  The pause screen of
    // this world is there, so who left is the user: the loop ends (TEST171).
    NG2Fake.reset(.pause)
    let state = play165 { _, state in
        if state.phase == .playing && NG2Fake.requests > 3 { NG2Fake.lock.lock(); NG2Fake.frontPID = 7; NG2Fake.lock.unlock() }
    }
    check165(["leftGame", "gameNotOpened"].contains(state.end?.code ?? "") && state.counts.campaigns == 1, "ends with the game")
    stored165(1)
case "user_stop":
    NG2Fake.reset(.pause)
    let state = play165 { driver, state in if state.phase == .playing && NG2Fake.requests > 3 { driver.requestStop() } }
    check165(state.end?.code == "user" && port165.notices.isEmpty && state.counts.campaigns == 1, "ends quietly")
    stored165(1)
case "left_over_of_another_client":
    // A run an iSH client started and never collected.
    let old = try t131Create(root116, id: t131ID(165), published: false)
    NG2Fake.reset(.pause)
    let state = play165 { driver, state in if state.phase == .playing { driver.requestStop() } }
    check165(state.counts.campaigns == 1, "starts after the old run is collected")
    check165(store165.runs().first?.runID == old.id && store165.runs().first?.kind == .interrupted, "the old run comes first")
    stored165(2)
case "ring_left_over":
    // LoopCtrl ended in front of the ring, before the loop had collected the run.
    let id = t131ID(166)
    let spool = try NG2CycleSpool.testCreate(rootURL: root116, runID: id, owner: "fixture-owner",
        provenance: ["native_profile": "normal-1-1-irregular-v1", "clock_id": t131ID(7166)])
    _ = try spool.commitFrame(captureID: 2, rgba: raw116, metadata: ["generation": 1, "stable_prefix": true])
    _ = try spool.commitRecord(kind: "terminal", cycle: 0, payload: ["cycle": ["outcome": "target", "capture_id": 2, "completed_shops": 1],
        "controller": ["terminal": 1, "input_state": 0, "current_command_id": 0, "reason": 1, "goods": 2, "reason_name": "goods"]])
    let frame = try spool.frames()[0]
    _ = try spool.commitPNG(captureID: 2, bytes: NG2CycleSpool.storedPNG(rgba: raw116), metadata: ["raw_sha256": frame.rawSHA256])
    NG2Fake.reset(.pause)
    let state = play165()
    check165(state.phase == .found && state.found?.runID == id && state.found?.target == true && state.found?.picture != nil, "held")
    check165(state.counts.campaigns == 0 && store165.runs().map { $0.kind } == [.target], "nothing is started")
    stored165(1)
case "remote_pause":
    NG2Fake.reset(.pause)
    let paused = play165 { _, state in if state.phase == .playing && NG2Fake.requests > 3 { RemoteSession.shared.paused = true } }
    check165(paused.end?.code == "paused" && paused.counts.campaigns == 1 && port165.notices.count == 1, "says that it was paused from outside")
    RemoteSession.shared.paused = false
    NG2Fake.reset(.pause)
    let next = play165 { driver, state in if state.phase == .playing { driver.requestStop() } }
    check165(next.end?.code == "user" && store165.runs().count == 2, "the next start collects what the pause left")
    stored165(2)
case "owner_boundary":
    NG2Fake.reset(.pause)
    let id = port165.identifier()
    func prepare165(_ owner: String) -> JSONRPCError? {
        NG2Runtime.shared.handle(method: "necro_native_irregular", params: ["run_id": .string(id), "mode": .string("prepare"),
            "request_authorization": .bool(false), "_necro_owner": .string(owner)]).1
    }
    check165(prepare165(NG2Runtime.appOwner) == nil && prepare165("fixture-owner") == nil, "the loop and a paired client")
    check165(prepare165("necro-app-loop2") != nil && prepare165("") != nil, "nobody else")
    RemoteSession.shared.paused = true
    check165(prepare165(NG2Runtime.appOwner) != nil, "the user's pause also stops the loop")
    RemoteSession.shared.paused = false
default: check165(false, "unknown case")
}
print("PASS loop165 \(loop165Case)")
