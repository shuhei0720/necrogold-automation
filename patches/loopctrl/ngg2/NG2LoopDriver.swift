// TEST165: the loop behind the one-tap 「開始」.
//
// It drives the same necro_native_* requests an outside client sends, in the
// same order: prepare, start a campaign, keep it alive, collect every run,
// acknowledge it, clean up, start the next one.  It decides nothing about the
// game: the controller plays, restarts and pauses as before.  What is new is
// what happens after a campaign ends.  A picture that could not be read used
// to end the session; here the run is written down with its pictures and the
// level is restarted.  It stops for the ring or anything that may be it, for
// the user, and when it cannot go on.
//
// TEST166: a run the campaign has moved on from is written down while the next
// one is played, so that the game waits only for the last run of a campaign.
import Foundation

protocol NG2LoopPort: AnyObject {
    /// One native request; the port adds the in-app owner.
    func call(_ method: String, _ params: [String: JSONValue]) -> ([String: JSONValue]?, JSONRPCError?)
    func now() -> Double                 // monotonic seconds
    func date() -> Double                // seconds since 1970
    func sleep(_ seconds: Double)
    func quiet(_ on: Bool)               // the caller's work steps behind the player's
    func identifier() -> String          // 32 lower-case hexadecimal digits, never used before
    func gameInFront() -> Bool
    func inFront() -> NG2LoopFront       // asked only when the game is not in front
    func paused() -> Bool                // the remote control is paused from outside
    func freeBytes() -> Int64?           // of the iPhone; nil when it cannot be told
    func notify(title: String, body: String)
    var build: String { get }
}

/// What is in front of the user (TEST171).  `other` is an app that is neither
/// the game nor LoopCtrl nor the home screen; `unknown` when it cannot be told.
enum NG2LoopFront: Equatable { case game, loopCtrl, home, other, unknown }

/// How one campaign ended, from the campaign status and its runs' own records.
struct NG2LoopCampaignEnd {
    var stopReason: String
    var inputUnknown: Bool               // nobody knows whether a tap is still on its way, or a frozen screen
    var runs: [NG2LoopRunFacts]
}

struct NG2LoopRunFacts: Equatable {
    var runID = ""
    var index = 0
    var reason = 0
    var reasonName = "none"
    var goods = 0
    var restarts = 0, moves = 0, inputs = 0, shops = 0
    var outcome = "unknown"              // of the shop: unknown, negative, candidate, target
    var assessed = ""                    // the outcome of the check on the stored pictures, "" when there was none
    var candidate = false                // latched, or a hint held by the irregular handling
    var fullSeen = false
    var shopCapture = 0
    var crackCaptures: [Int] = []        // the pictures its cracked-wall judgements were made on
    var paused = false
    var pauseUnseen = false              // TEST171: its last sent input is a pause whose pause screen was never there
    var closed = false                   // the run wrote its terminal record
    var interrupted = false              // it did not, or LoopCtrl ended before it was collected

    init() {}
    init(runID: String, index: Int, terminal: [String: Any]) {
        self.init(); self.runID = runID; self.index = index
        read("terminal", terminal)
    }
    /// The terminal record says how the run ended.  A run that could not write
    /// one still has its checkpoints: what they say about a possible ring counts.
    mutating func read(_ kind: String, _ payload: [String: Any]) {
        if kind == "terminal" {
            note(payload); closed = true
            // TEST171: the inputs of the run as its end lists them (kind 2 is
            // the pause, outcome 2 answered, begin_ns 0 never sent,
            // observed_capture_id the picture that showed its pause screen).
            // `paused` alone is the last picture: the pictures of an app the
            // user went to after a pause that worked say "not paused" too.
            let events = (payload["controller"] as? [String: Any])?["events"] as? [[String: Any]] ?? []
            if !paused, let sent = events.last(where: { ($0["begin_ns"] as? NSNumber)?.uint64Value ?? 0 != 0 }) {
                pauseUnseen = (sent["kind"] as? NSNumber)?.intValue == 2 && (sent["outcome"] as? NSNumber)?.intValue == 2
                    && (sent["observed_capture_id"] as? NSNumber).map { $0.uint64Value == 0 } ?? false
            }
            return
        }
        guard !closed else { return }
        if kind == "checkpoint" {
            let ring = target, seen = held
            note(payload); candidate = candidate || seen
            if ring { outcome = "target" }
        }
        let hint = (payload["assessment_hint"] as? [String: Any])?["outcome"] as? String
        if (payload["irregular"] as? [String: Any])?["held_reason"] as? String == "candidate"
            || hint == "target" || hint == "candidate" { candidate = true }
    }
    private mutating func note(_ terminal: [String: Any]) {
        func number(_ value: Any?) -> Int { (value as? NSNumber)?.intValue ?? 0 }
        let controller = terminal["controller"] as? [String: Any] ?? [:]
        let cycle = terminal["cycle"] as? [String: Any] ?? [:]
        let irregular = terminal["irregular"] as? [String: Any] ?? [:]
        reason = number(controller["reason"]); reasonName = controller["reason_name"] as? String ?? "none"
        paused = number(controller["paused"]) == 1
        goods = number(controller["goods"]); restarts = number(controller["restarts"])
        moves = number(controller["moves"]); inputs = number(controller["inputs"])
        shops = number(cycle["completed_shops"]); outcome = cycle["outcome"] as? String ?? "unknown"
        assessed = (terminal["assessment"] as? [String: Any])?["outcome"] as? String ?? ""
        candidate = (cycle["candidate_latched"] as? Bool ?? false) || irregular["held_reason"] as? String == "candidate"
        fullSeen = cycle["full_seen"] as? Bool ?? false
        shopCapture = number(cycle["capture_id"])
        crackCaptures = ((controller["crack"] as? [String: Any])?["records"] as? [[String: Any]] ?? [])
            .map { number($0["capture_id"]) }.filter { $0 > 0 }
    }
    /// Either check saying so is enough: a possible ring is never restarted away.
    var target: Bool { outcome == "target" || assessed == "target" }
    /// The native side tells the user of such a run itself, the moment the game is paused.
    var told: Bool { paused && (outcome == "target" || outcome == "candidate") }
    var held: Bool { target || candidate || outcome == "candidate" || assessed == "candidate" }
    /// A shop was in front of the player and nobody could say what was in it.
    var undecided: Bool {
        !held && outcome != "negative" && (fullSeen || !assessed.isEmpty || NG2LoopPolicy.goodsReasons.contains(reason))
    }
    func kind(stopped: Bool) -> NG2LoopRun.Kind {
        if target { return .target }
        if held { return .candidate }
        if interrupted { return .interrupted }
        if outcome == "negative" && NG2LoopPolicy.boundaryReasons.contains(reason) { return .confirmed }
        if stopped || NG2LoopPolicy.boundaryReasons.contains(reason) { return .ended }
        return undecided ? .undecided : .unreadable
    }
}

enum NG2LoopPolicy {
    // Reason numbers of the controller (NG2Controller.h).
    static let goodsReasons: Set<Int> = [1, 13]
    static let boundaryReasons = NG2LoopRun.boundaryReasons
    /// Campaign ends that are a budget, not a fault.
    static let boundaries: Set<String> = ["native_limit", "run_limit", "escrow_quota", "session"]
    enum Step: Equatable { case proceed, hold(target: Bool), stop(Stop) }
    enum Stop: String {
        case user, leftGame, gameNotOpened, locked, paused, inputUnknown, storage, notStarted, noProgress
        case notifications, records
    }
    /// Three campaigns in a row that could not restart even once: the game is
    /// not on the pause screen of 1-1, or does not take the input.
    static let idleCampaigns = 3
    /// The picture is never readable: a setting of the game is different.
    static let unreadableCampaigns = 10

    /// Whether a tap may still be on its way when a campaign has ended.
    /// Input states of the controller (NG2Controller.h): 0 none, 1 reserved
    /// and never sent, 2 being sent, 3 sent and answered, 4 not known.  After
    /// 3 the tap is over and only its effect on the screen was not seen: the
    /// next campaign reads the screen before it sends anything, so it goes on
    /// like every other run that could not be read (TEST170, e34a0a4e: the
    /// user's finger kept the pause screen away).  After 2, 4, a value this
    /// code does not know, or a frozen screen, nothing more is sent.
    static func inputUnknown(state: Int, frozen: Bool) -> Bool { frozen || ![0, 1, 3].contains(state) }

    static func decide(_ end: NG2LoopCampaignEnd, stopRequested: Bool, first: Bool,
                       idle: Int, unreadable: Int, back: Bool = false) -> Step {
        // The ring comes before everything else, also before the user's stop:
        // the shop is on the screen and the next restart would throw it away.
        if let hit = end.runs.last(where: { $0.held }) { return .hold(target: hit.target) }
        if end.stopReason == "target" || end.stopReason == "candidate" { return .hold(target: end.stopReason == "target") }
        if stopRequested || end.stopReason == "cancelled" { return .stop(.user) }
        if end.inputUnknown { return .stop(.inputUnknown) }
        let last = end.runs.last ?? NG2LoopRunFacts()
        // Without the end of the run nobody can say what its shop had.
        if end.stopReason == "storage" && !last.closed { return .stop(.storage) }
        switch last.reason {
        case 2: return .stop(.user)
        // `back`: the loop goes back to the game (`returns`), so leaving does
        // not stop here; everything asked after it still does.
        case 3: if !back { return .stop(first && last.inputs == 0 && last.restarts == 0 ? .gameNotOpened : .leftGame) }
        case 4: return .stop(.locked)
        case 5: return .stop(.paused)
        case 11: return .stop(.inputUnknown)
        default: break
        }
        if end.stopReason == "locked" { return .stop(.locked) }
        if idle >= idleCampaigns || unreadable >= unreadableCampaigns { return .stop(.noProgress) }
        return .proceed
    }

    /// TEST171: whether the next campaign may open the game again although
    /// the game is not in front.  Leaving the game ends the loop, because the
    /// next campaign would open the game over what the user went to.  One
    /// case is the loop's own doing: its pause was sent and answered, the
    /// pause screen never came, and an app that is neither the game nor
    /// LoopCtrl nor the home screen is in front (the tap went onto a
    /// notification, which opened that app).  A pause that worked shows its
    /// pause screen at once and the controller marks the pause with that
    /// picture, so who left after it was the user.  Never twice in a row:
    /// `again` says that the campaign before began this way.
    static func returns(last: NG2LoopRunFacts?, front: NG2LoopFront, again: Bool) -> Bool {
        !again && front == .other && (last?.pauseUnseen ?? false)
    }

    static func words(_ stop: Stop) -> (title: String, detail: String, relaunch: Bool) {
        switch stop {
        case .user: return ("止めました", "ゲームを1-1のポーズ画面にして「開始」を押すと、また始まります。", false)
        case .leftGame: return ("ゲームから離れたので止めました", "ゲームを1-1のポーズ画面にして「開始」を押すと、また始まります。", false)
        case .gameNotOpened: return ("ゲームを開けませんでした", "ゲームを起動し、1-1のポーズ画面にしてから「開始」を押してください。", false)
        case .locked: return ("画面がロックされたので止めました", "ロックを外し、ゲームを1-1のポーズ画面にしてから「開始」を押してください。", false)
        case .paused: return ("リモート操作が一時停止中です", "LoopCtrlの通知から一時停止を解除して、「開始」を押してください。", false)
        case .inputUnknown: return ("操作の結果を確かめられず止めました", "LoopCtrlを完全に終了して開き直してから、「開始」を押してください。", true)
        case .storage: return ("iPhoneの空き容量が足りません", "空き容量を4GB以上にしてから「開始」を押してください。", false)
        case .notStarted: return ("始められませんでした", "LoopCtrlを完全に終了して開き直してから、「開始」を押してください。", true)
        case .noProgress: return ("ゲームを進められませんでした", "ゲームが通常オールゾーン1-1のポーズ画面か確かめて、「開始」を押してください。", false)
        case .notifications: return ("通知が許可されていません", "設定アプリ→通知→LoopCtrlで通知を許可してから、「開始」を押してください。", false)
        case .records: return ("前回の記録を取り出せませんでした", "LoopCtrlを完全に終了して開き直してから、「開始」を押してください。", true)
        }
    }
}

final class NG2LoopDriver {
    private struct Halt: Error { let stop: NG2LoopPolicy.Stop }
    private enum Collect: Error { case retired, refused(String) }
    private static let query = "necro_native_irregular"
    private static let pending = -32094, notStarted = -32095, unavailable = -32096, retired = -32098
    private static let chunk = 64 * 1024

    private let port: NG2LoopPort
    private let store: NG2LoopStore
    private let gate = NSLock()
    private var state: NG2LoopState
    private var stopping = false
    private var startedAt = 0.0
    private var before = 0.0
    private var passed: String?          // the find the user has just let go
    private var told = false             // the native side has said that something was found
    /// The campaign being played, and what of it is written down already.
    private final class Play {
        let root: String
        var status: [String: JSONValue] = [:]
        var asked = -1.0, lost = 0, cancelled = false
        var ended: Double?               // the last run is over
        var over = false                 // and every worker of it has returned
        var saved: [String: NG2LoopRunFacts] = [:]
        var later = Set<String>()        // could not be saved during play: at the end
        init(_ root: String) { self.root = root }
    }
    private var play: Play?

    /// `resume` goes on with the counters of the last session (「見送って続ける」).
    init(port: NG2LoopPort, store: NG2LoopStore, resume: Bool) {
        self.port = port; self.store = store
        let date = port.date()
        var value = NG2LoopState(session: NG2LoopStore.stamp(Date(timeIntervalSince1970: date)), phase: .preparing, startedAt: date)
        if resume, let last = store.loadState() {
            value.session = last.session; value.startedAt = last.startedAt; value.counts = last.counts
            before = last.elapsed; passed = last.found?.runID
        }
        value.note = "準備しています"; value.build = port.build
        state = value; startedAt = port.now(); state.elapsed = before
        store.save(state)
    }
    var snapshot: NG2LoopState { gate.lock(); defer { gate.unlock() }; return state }
    func requestStop() { gate.lock(); stopping = true; gate.unlock() }
    private var stopRequested: Bool { gate.lock(); defer { gate.unlock() }; return stopping }
    private func update(_ body: (inout NG2LoopState) -> Void) {
        gate.lock()
        body(&state); state.elapsed = before + max(0, port.now() - startedAt)
        let copy = state
        gate.unlock()
        store.save(copy)
    }

    // MARK: The loop

    /// Returns when the loop has ended.  Runs on its own thread.
    func run() {
        do { try loop() }
        catch let halt as Halt { finish(halt.stop) }
        catch { finish(.notStarted) }
    }
    /// A possible ring is written down the moment it is known, before its run
    /// is acknowledged and before anything that may fail or be asked for.
    private func found(_ id: String, target: Bool, picture: String? = nil) {
        guard id != passed else { return }
        update {
            if let old = $0.found, old.runID != id, old.target, !target { return }
            $0.found = NG2LoopState.Found(runID: id, target: target, picture: picture)
        }
    }
    private func finish(_ stop: NG2LoopPolicy.Stop) {
        // The game stays paused in front of the shop and the user decides:
        // whatever ended the loop, the next start would restart the ring away.
        if let hit = snapshot.found {
            update { $0.phase = .found; $0.note = "" }
            if !told {
                port.notify(title: hit.target ? "のろいのゆびわを見つけました" : "のろいのゆびわかもしれない商品を見つけました",
                            body: "店の前で止めました。LoopCtrlを開いて確かめてください。")
            }
            return
        }
        let words = NG2LoopPolicy.words(stop)
        update {
            $0.phase = .finished; $0.note = ""
            $0.end = NG2LoopState.End(code: stop.rawValue, title: words.title, detail: words.detail, relaunch: words.relaunch)
        }
        // The user who stopped it knows; everything else has to be said.
        if stop != .user && stop != .leftGame { port.notify(title: "リセマラを止めました", body: words.title + "。" + words.detail) }
    }
    private func loop() throws {
        try prepare()
        var first = true, idle = 0, unreadable = 0
        var last: NG2LoopRunFacts?, again = false   // TEST171: the run before, and whether this campaign began by going back
        while true {
            if stopRequested { throw Halt(stop: .user) }
            // The user leaves by going to the home screen or another app.  The
            // next campaign would open the game again over it.  It does so on
            // purpose only where NG2LoopPolicy.returns says so (TEST171).
            var back = false
            if !first && !port.gameInFront() {
                guard NG2LoopPolicy.returns(last: last, front: port.inFront(), again: again) else { throw Halt(stop: .leftGame) }
                back = true
                update { $0.note = "ゲームへ戻っています" }
            }
            let root = try start()
            again = back
            if back {
                let entry = NG2LoopState.Return(campaign: root, at: port.date())
                update { $0.returns = Array((($0.returns ?? []) + [entry]).suffix(200)) }
            }
            update { $0.phase = .playing; $0.note = "ゲームを進めています"; $0.counts.campaigns += 1 }
            let played = try watch(root)
            let hit = ["target", "candidate"].contains(played.status["stop_reason"]?.stringValue ?? "")
            var pause = NG2LoopState.Pause(campaign: root, ended: played.ended ?? port.now(), drained: port.now())
            update { $0.phase = .collecting; $0.note = hit ? "見つけました。記録をまとめています" : "記録をまとめています" }
            let end = try collect(played)
            pause.collected = port.now()
            idle = end.runs.reduce(0) { $0 + $1.restarts } == 0 && !end.runs.contains { $0.shops > 0 } ? idle + 1 : 0
            unreadable = NG2LoopPolicy.boundaries.contains(end.stopReason) || end.runs.contains { $0.shops > 0 } ? 0 : unreadable + 1
            var step = NG2LoopPolicy.decide(end, stopRequested: stopRequested, first: first, idle: idle, unreadable: unreadable)
            last = end.runs.last
            // The run itself was ended because the game was not in front: the same question as before a
            // campaign.  (An unseen pause was sent to the game, so the game had been opened.)  Only that
            // stop is taken back: the locked screen and the campaigns without progress are asked again.
            if step == .stop(.leftGame) || step == .stop(.gameNotOpened),
               NG2LoopPolicy.returns(last: last, front: port.inFront(), again: again) {
                step = NG2LoopPolicy.decide(end, stopRequested: stopRequested, first: first, idle: idle,
                                            unreadable: unreadable, back: true)
            }
            if case .hold(let target) = step {
                if snapshot.found == nil { found(end.runs.last?.runID ?? root, target: target) }
                told = hit && end.runs.contains { $0.told }
            }
            pause.freeBefore = port.freeBytes()
            pause.retention = cleanup()
            pause.cleaned = port.now(); pause.freeAfter = port.freeBytes()
            update { $0.pauses = Array((($0.pauses ?? []) + [pause]).suffix(200)) }
            switch step {
            case .hold: throw Halt(stop: .user)
            case .stop(let stop): throw Halt(stop: stop)
            case .proceed: first = false
            }
        }
    }

    // MARK: Requests

    private func query(_ id: String, _ mode: String, _ extra: [String: JSONValue] = [:],
                       method: String = NG2LoopDriver.query) -> ([String: JSONValue]?, JSONRPCError?) {
        var params: [String: JSONValue] = ["run_id": .string(id), "mode": .string(mode)]
        for (key, value) in extra { params[key] = value }
        let answer = port.call(method, params)
        return (answer.0?["payload"]?.objectValue, answer.1)
    }

    /// Until the native side may start: the notification is allowed, the scan
    /// of the storage is done, and nothing of an earlier session is left.  A
    /// run left in the middle that held the ring ends the loop: the game may
    /// still be paused in front of it.
    private func prepare() throws {
        let began = port.now()
        var failures: [String: Int] = [:]
        while true {
            if stopRequested { throw Halt(stop: .user) }
            if port.paused() { throw Halt(stop: .paused) }
            let (value, _) = query(port.identifier(), "prepare", ["request_authorization": .bool(true)])
            if let value {
                if value["ready"] == .bool(true) {
                    if snapshot.found != nil { cleanup(); throw Halt(stop: .user) }
                    return
                }
                let permission = value["notification_authorization"]?.stringValue ?? ""
                if value["reason"]?.stringValue == "unpublished_cycle", case .array(let ids)? = value["unpublished_run_ids"] {
                    update { $0.note = "前回の記録を取り出しています" }
                    for id in ids.compactMap({ $0.stringValue }) {
                        do { try keep(id, root: id, index: 0, campaignReason: "interrupted", leftOver: true)
                        } catch Collect.retired { continue
                        } catch {
                            failures[id, default: 0] += 1
                            if failures[id]! >= 3 { throw Halt(stop: .records) }
                        }
                    }
                // The first answers are the ones of the last look: the setting
                // may have been changed since.
                } else if ["denied", "unavailable"].contains(permission) && port.now() - began > 2 {
                    throw Halt(stop: .notifications)
                } else if value["recovery_scan"]?.stringValue == "failed" { throw Halt(stop: .records) }
            }
            guard port.now() - began < 300 else { throw Halt(stop: .notStarted) }
            port.sleep(0.25)
        }
    }

    private func start() throws -> String {
        var refusals = 0
        while true {
            if stopRequested { throw Halt(stop: .user) }
            if port.paused() { throw Halt(stop: .paused) }
            let root = port.identifier()
            let (value, error) = port.call("necro_native_start", ["run_id": .string(root),
                "profile": .string("normal-1-1-irregular-v1"), "continuous_campaign": .bool(true), "initial_restart": .bool(true)])
            if value != nil { return root }
            // Every refusal is an answer of the same process: nothing was
            // started, so a new identity may be tried after a moment.
            refusals += 1
            if refusals >= 40 {
                let storage = error?.data?["storage_admission"] != nil
                throw Halt(stop: storage ? .storage : .notStarted)
            }
            if refusals % 10 == 0 { cleanup(); try prepare() }
            port.sleep(0.5)
        }
    }

    /// Keeps the campaign alive until every worker has returned, and writes
    /// down meanwhile what it is done with.
    private func watch(_ root: String) throws -> Play {
        let value = Play(root)
        play = value
        defer { play = nil; port.quiet(false) }
        try beat(value)
        while !value.over {
            if let (id, index) = finished(value) {
                port.quiet(true)
                do { value.saved[id] = try keep(id, root: root, index: index, campaignReason: "continued", leftOver: false, last: false) }
                catch let halt as Halt { throw halt }
                catch { value.later.insert(id) }     // as before: once the campaign has ended
                port.quiet(false)
            } else { port.sleep(0.25) }
            if !value.over { try beat(value) }
        }
        return value
    }
    /// The oldest run that has a successor and is not written down.  None once
    /// the campaign is ending: then nothing has to step back any more.
    private func finished(_ value: Play) -> (String, Int)? {
        guard value.ended == nil, !stopRequested, case .array(let rows)? = value.status["children"] else { return nil }
        for (position, row) in rows.dropLast().enumerated() {
            guard let row = row.objectValue, let id = row["run_id"]?.stringValue, row["escrow_sealed"] == .bool(true),
                  value.saved[id] == nil, !value.later.contains(id) else { continue }
            return (id, row["index"]?.intValue ?? position)
        }
        return nil
    }
    /// Between two requests of a saving: the campaign ends without its
    /// keepalive, and a find or the user's stop does not wait for the saving.
    private func attend() throws {
        guard let play, !play.over, port.now() - play.asked >= 0.25 else { return }
        port.quiet(false)
        try beat(play)
        port.quiet(play.ended == nil)
    }
    private func beat(_ value: Play) throws {
        value.asked = port.now()
        let wanted = stopRequested
        if wanted && !value.cancelled {
            value.cancelled = true
            _ = port.call("necro_native_cancel", ["run_id": .string(value.root)])
        }
        if let status = query(value.root, "campaign_status", ["keepalive": .bool(!wanted)]).0 {
            value.lost = 0; value.status = status
            if status["terminal"] == .bool(true) {
                let reason = status["stop_reason"]?.stringValue ?? ""
                if value.ended == nil {
                    value.ended = port.now()
                    if ["target", "candidate"].contains(reason) {
                        found(status["active_run_id"]?.stringValue ?? value.root, target: reason == "target")
                    }
                }
                value.over = status["workers_drained"] == .bool(true) && status["native_inflight"] != .bool(true)
            }
        } else {
            // A paused remote control ends the run and answers nothing
            // more; its records are collected by the next start.
            if port.paused() { throw Halt(stop: .paused) }
            value.lost += 1; if value.lost > 240 { throw Halt(stop: .notStarted) }
        }
        if let ended = value.ended, !value.over, port.now() - ended > 60 { throw Halt(stop: .inputUnknown) }
    }

    // MARK: Records

    private func collect(_ played: Play) throws -> NG2LoopCampaignEnd {
        let root = played.root, status = played.status
        guard case .array(let rows)? = status["children"] else { throw Halt(stop: .records) }
        let reason = status["stop_reason"]?.stringValue ?? "unknown"
        // A status without the state of the input is read as "not known".
        let input = status["input_state"]?.intValue ?? 4
        var end = NG2LoopCampaignEnd(stopReason: reason,
            inputUnknown: NG2LoopPolicy.inputUnknown(state: input, frozen: status["ui_frozen"] == .bool(true)), runs: [])
        let children = rows.compactMap { $0.objectValue }
        for (position, row) in children.enumerated() {
            guard let id = row["run_id"]?.stringValue else { throw Halt(stop: .records) }
            if let facts = played.saved[id] { end.runs.append(facts); continue }
            let last = position == children.count - 1
            var attempt = 0
            while true {
                do {
                    end.runs.append(try keep(id, root: root, index: row["index"]?.intValue ?? position,
                                             campaignReason: last ? reason : "continued", leftOver: false,
                                             last: last, stopped: stopRequested || ["cancelled", "locked", "owner"].contains(reason)))
                    break
                } catch Collect.retired { break      // published and dropped already
                } catch {
                    if port.paused() { throw Halt(stop: .paused) }
                    attempt += 1
                    if attempt >= 3 { throw Halt(stop: .records) }
                    port.sleep(1)
                }
            }
        }
        return end
    }

    /// Retries while the native side is still preparing the answer.
    private func fetch(_ id: String, _ mode: String, _ extra: [String: JSONValue] = [:], method: String) throws -> [String: JSONValue] {
        let deadline = port.now() + 180
        var wait = 0.002
        while true {
            try attend()
            let (value, error) = query(id, mode, extra, method: method)
            if let value { return value }
            guard let error else { throw Collect.refused("empty") }
            if error.code == Self.retired { throw Collect.retired }
            guard error.code == Self.pending else { throw Collect.refused(error.message) }
            guard port.now() < deadline else { throw Collect.refused("deadline") }
            port.sleep(wait); wait = min(wait * 1.5, 0.1)
        }
    }

    /// Stores one run, acknowledges it, and says how it ended.
    @discardableResult
    private func keep(_ id: String, root: String, index: Int, campaignReason: String, leftOver: Bool,
                      last: Bool = true, stopped: Bool = false) throws -> NG2LoopRunFacts {
        let began = port.now()
        var method = Self.query
        var answer: [String: JSONValue]
        // Of an ordinary run that is not the last only the shop is kept as a
        // picture: the native side need not convert the others.
        let few = !leftOver && !last
        do { answer = try fetch(id, "manifest", few ? ["images": .string("shop")] : [:], method: method) }
        catch Collect.refused(let reason) where leftOver && reason.contains("profile") {
            method = "necro_native_cycle"          // a run of an earlier, plain profile
            answer = try fetch(id, "manifest", method: method)
        }
        guard let export = answer["export_id"]?.stringValue, let digest = answer["manifest_sha256"]?.stringValue,
              let text = answer["manifest_json"]?.stringValue, NG2LoopHash.sha256(Data(text.utf8)) == digest,
              let manifest = try? JSONSerialization.jsonObject(with: Data(text.utf8)) as? [String: Any],
              manifest["run_id"] as? String == id,
              let records = manifest["records"] as? [[String: Any]], let images = manifest["images"] as? [[String: Any]] else {
            throw Collect.refused("manifest")
        }
        func number(_ row: [String: Any], _ key: String) -> Int { (row[key] as? NSNumber)?.intValue ?? -1 }
        var facts = NG2LoopRunFacts(); facts.runID = id; facts.index = index
        let part = store.archiveURL("test-126-" + id + ".part"), folder = "test-126/cycle-" + id + "/"
        defer { try? FileManager.default.removeItem(at: part) }
        let zip = try NG2LoopZip(part)
        for row in records {
            let sequence = number(row, "sequence"), size = number(row, "bytes")
            guard sequence >= 0, size > 0, size <= 8 * 1024 * 1024, let kind = row["kind"] as? String,
                  let sha = row["sha256"] as? String, kind.allSatisfy({ $0.isLetter || $0.isNumber || $0 == "_" }) else {
                throw Collect.refused("record")
            }
            let data = try bytes(id, mode: "record", key: ["sequence": .int(sequence)], export: export, size: size, sha: sha, method: method)
            if kind == "terminal" || kind == "checkpoint" || kind.hasPrefix("irregular"),
               let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
               let payload = object["payload"] as? [String: Any] { facts.read(kind, payload) }
            try zip.add(folder + String(format: "records/record-%04d-", sequence) + kind + ".json", data)
        }
        facts.interrupted = leftOver || !facts.closed || manifest["interrupted"] as? Bool == true
        if facts.held { found(id, target: facts.target) }
        let kind = facts.kind(stopped: stopped)
        // Everything a fix is made from is kept with its pictures; of the
        // ordinary runs only the last of each campaign, the others as records.
        let pictured = kind != .confirmed || last
        // A run left over by an ended LoopCtrl may have been asked for its shop
        // only: that answer is on the disk and does not change.
        let whole = pictured && !((few || leftOver) && images.count < records.filter { $0["kind"] as? String == "frame" }.count)
        var picture: String?
        let captures = images.map { number($0, "capture_id") }
        let chosen = captures.contains(facts.shopCapture) && facts.shopCapture > 0 && kind != .unreadable
            ? facts.shopCapture : (captures.max() ?? 0)
        // TEST170: with the records of an ordinary run stay the pictures its
        // cracked-wall judgements were made on, so that they can be looked at.
        let kept = images.filter { pictured || facts.crackCaptures.contains(number($0, "capture_id")) }
        for row in images where pictured || number(row, "capture_id") == chosen || facts.crackCaptures.contains(number(row, "capture_id")) {
            let capture = number(row, "capture_id"), size = number(row, "bytes")
            guard capture > 0, size > 0, size <= 8 * 1024 * 1024, let sha = row["sha256"] as? String else { throw Collect.refused("image") }
            let data = try bytes(id, mode: "batch", key: ["capture_id": .int(capture)], export: export, size: size, sha: sha, method: method)
            if pictured || facts.crackCaptures.contains(capture) {
                try zip.add(folder + String(format: "images/capture-%06d.png", capture), data)
            }
            if capture == chosen {
                let name = id + ".png"
                if (try? data.write(to: store.pictureURL(name), options: .atomic)) != nil { picture = name }
            }
        }
        let name = "test-126-" + id + (whole ? ".zip" : ".records.zip")
        let url = store.archiveURL(name)
        try zip.add(folder + "archive-journal.json", try Self.journal(id, manifest: manifest, export: export, digest: digest,
            completed: NG2LoopPolicy.boundaryReasons.contains(facts.reason), images: kept))
        try zip.add(folder + "native-manifest.json", Data(text.utf8))
        try zip.close()
        if FileManager.default.fileExists(atPath: url.path) { try FileManager.default.removeItem(at: url) }
        try FileManager.default.moveItem(at: part, to: url)
        let (size, sha) = try NG2LoopHash.sha256(file: url)
        try store.append(NG2LoopRun(runID: id, campaign: root, index: index, session: snapshot.session, at: port.date(),
            kind: kind, reason: facts.reason, reasonName: facts.reasonName, campaignReason: campaignReason, shops: facts.shops,
            restarts: facts.restarts, moves: facts.moves, outcome: facts.outcome, picture: picture, archive: name,
            whole: whole, bytes: size, sha256: sha, savedFrom: began, savedTo: port.now(), duringPlay: play != nil))
        if facts.held { found(id, target: facts.target, picture: picture) }
        // Only now may the native side drop its originals.  It answers
        // "not yet" while the receipt is being written.
        let deadline = port.now() + 60
        while try fetch(id, "published", ["export_id": .string(export), "manifest_sha256": .string(digest),
                                          "archive_sha256": .string(sha)], method: method)["accepted"] != .bool(true) {
            guard port.now() < deadline else { throw Collect.refused("receipt") }
            port.sleep(0.05)
        }
        if !leftOver {
            update {
                $0.counts.runs += 1; $0.counts.shops += facts.shops; $0.counts.restarts += facts.restarts
                if kind == .unreadable { $0.counts.unreadable += 1 }
                if kind == .undecided { $0.counts.undecided += 1 }
                if (kind == .target || kind == .candidate) && facts.shops == 0 { $0.counts.shops += 1 }
            }
        }
        return facts
    }
    private func bytes(_ id: String, mode: String, key: [String: JSONValue], export: String, size: Int, sha: String,
                       method: String) throws -> Data {
        var data = Data(capacity: size)
        while data.count < size {
            var extra = key
            extra["export_id"] = .string(export); extra["offset"] = .int(data.count)
            if mode == "batch" { extra["count"] = .int(4) }
            let answer = try fetch(id, mode, extra, method: method)
            var parts = [answer]
            if case .array(let chunks)? = answer["chunks"] { parts = chunks.compactMap { $0.objectValue } }
            guard !parts.isEmpty else { throw Collect.refused("chunk") }
            for part in parts {
                guard part["offset"]?.intValue == data.count, let text = part["data_base64"]?.stringValue,
                      let piece = Data(base64Encoded: text), !piece.isEmpty, piece.count <= Self.chunk,
                      data.count + piece.count <= size else { throw Collect.refused("chunk") }
                data += piece
            }
        }
        guard NG2LoopHash.sha256(data) == sha else { throw Collect.refused("sha256") }
        return data
    }
    /// The same journal an iSH client writes beside the manifest, so that the
    /// tools read both the same way.
    /// `images`: the rows of the manifest whose pictures the archive holds.
    private static func journal(_ id: String, manifest: [String: Any], export: String, digest: String,
                                completed: Bool, images: [[String: Any]]) throws -> Data {
        func rows(_ list: [[String: Any]]) -> [[String: Any]] {
            list.map { row in
                var value = row
                value["offset"] = row["bytes"]; value["prefix_sha256"] = row["sha256"]; return value
            }
        }
        let value: [String: Any] = ["schema": "ngg2-cycle-client-v1", "run_id": id,
            "profile": manifest["profile"] ?? "normal-1-1-irregular-v1", "revision": "native-irregular-v1",
            "source": "loopctrl-app", "start_intent": true, "cancel_intent": false, "resolved": true, "published": false,
            "state": completed ? "completed" : "stopped", "last_error": NSNull(), "archive_sha256": NSNull(),
            "manifest_sha256": digest, "export_id": export, "records": rows(manifest["records"] as? [[String: Any]] ?? []), "images": rows(images)]
        return try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .withoutEscapingSlashes])
    }

    /// Lets the native side drop what this store has acknowledged.  A failure
    /// is not a reason to stop: the next start says when the space is short.
    /// TEST173: its last answer is returned to be written down beside the
    /// free space; it decides nothing.
    @discardableResult
    private func cleanup() -> NG2LoopState.Retention {
        store.prune()
        let id = port.identifier(), deadline = port.now() + 120
        var told = NG2LoopState.Retention()
        func ask(_ action: String) -> String {
            let (value, _) = query(id, "storage_retention", ["action": .string(action), "keep_run_id": .null])
            func number(_ key: String) -> Int { value?[key]?.intValue ?? 0 }
            told = NG2LoopState.Retention(state: value?["state"]?.stringValue ?? "none", phase: value?["phase"]?.stringValue ?? "",
                reason: value?["reason"]?.stringValue ?? "", asks: told.asks + 1,
                retiredRuns: number("retired_runs"), retiredDirectories: number("retired_directories"),
                retiredBytes: Int64(number("retired_bytes")), preservedRuns: number("preserved_runs"),
                preservedUnpublished: number("preserved_unpublished"), preservedUnknown: number("preserved_unknown"))
            return told.state
        }
        var state = ask("cleanup"), blocked = 0, resolved = false
        while port.now() < deadline {
            switch state {
            case "queued", "running": port.sleep(0.1); state = ask("status")
            case "blocked", "none":            // a last callback is still returning
                blocked += 1
                if blocked > 40 { return told }
                port.sleep(0.25); state = ask("cleanup")
            case "failed":
                if resolved { return told }
                resolved = true; state = ask("resolve")
            default: return told
            }
        }
        return told
    }
}
