// TEST165: the one-tap loop against a scripted native side.  The driver and
// the store are the production files; the clock, the game and the requests'
// answers are scripted.  This proves the order of the requests and the
// decisions, not the game or the iPhone.
import Foundation

#if !canImport(CryptoKit)
private func rotate(_ value: UInt32, _ count: UInt32) -> UInt32 { (value >> count) | (value << (32 - count)) }
private func referenceSHA256(_ data: Data) -> String {
    func root(_ prime: Int, _ power: Double) -> UInt32 {
        let value = pow(Double(prime), power); return UInt32((value - value.rounded(.down)) * 4_294_967_296)
    }
    let primes = (2...311).filter { n in !(2..<n).contains { n % $0 == 0 && $0 * $0 <= n } }
    let k = primes.prefix(64).map { root($0, 1.0 / 3.0) }
    var h = primes.prefix(8).map { root($0, 0.5) }
    var bytes = [UInt8](data); bytes.append(0x80)
    while bytes.count % 64 != 56 { bytes.append(0) }
    let bits = UInt64(data.count) * 8
    for shift in stride(from: 56, through: 0, by: -8) { bytes.append(UInt8((bits >> UInt64(shift)) & 0xff)) }
    var w = [UInt32](repeating: 0, count: 64)
    for block in stride(from: 0, to: bytes.count, by: 64) {
        for i in 0..<16 {
            let at = block + i * 4
            w[i] = UInt32(bytes[at]) << 24 | UInt32(bytes[at + 1]) << 16 | UInt32(bytes[at + 2]) << 8 | UInt32(bytes[at + 3])
        }
        for i in 16..<64 {
            let a = w[i - 15], b = w[i - 2]
            let s0 = rotate(a, 7) ^ rotate(a, 18) ^ (a >> 3), s1 = rotate(b, 17) ^ rotate(b, 19) ^ (b >> 10)
            w[i] = w[i - 16] &+ s0 &+ w[i - 7] &+ s1
        }
        var v = h
        for i in 0..<64 {
            let s1 = rotate(v[4], 6) ^ rotate(v[4], 11) ^ rotate(v[4], 25), ch = (v[4] & v[5]) ^ (~v[4] & v[6])
            let t1 = v[7] &+ s1 &+ ch &+ k[i] &+ w[i]
            let s0 = rotate(v[0], 2) ^ rotate(v[0], 13) ^ rotate(v[0], 22), maj = (v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2])
            v = [t1 &+ s0 &+ maj, v[0], v[1], v[2], v[3] &+ t1, v[4], v[5], v[6]]
        }
        for i in 0..<8 { h[i] = h[i] &+ v[i] }
    }
    return h.map { String(format: "%08x", $0) }.joined()
}
#endif

private var caseName = ""
private func check(_ condition: Bool, _ what: String, line: Int = #line) {
    if condition { return }
    print("FAIL \(caseName):\(line) \(what)"); exit(1)
}

private struct Script {
    var stop = "native_limit"
    var input = 0
    var frozen = false
    var runs: [[String: Any]]
}
private func terminal(_ reason: Int, _ name: String, outcome: String = "unknown", goods: Int = 0, restarts: Int = 3,
                      shops: Int? = nil, latched: Bool = false, full: Bool? = nil, assessed: String? = nil,
                      held: String = "none", inputs: Int = 5) -> [String: Any] {
    ["controller": ["reason": reason, "reason_name": name, "goods": goods, "restarts": restarts, "moves": 4, "inputs": inputs],
     "cycle": ["completed_shops": shops ?? (outcome == "negative" ? 1 : 0), "outcome": outcome, "candidate_latched": latched,
               "full_seen": full ?? (outcome == "negative"), "capture_id": outcome == "unknown" && assessed == nil ? 0 : 2],
     "assessment": assessed.map { ["outcome": $0] as Any } ?? NSNull(),
     "irregular": ["held_reason": held]]
}
private let negative = terminal(14, "limit", outcome: "negative", goods: 1)
private let ring = terminal(1, "goods", outcome: "target", goods: 2)
private let unread = terminal(10, "movement")

private final class FakePort: NG2LoopPort {
    var clock = 100.0
    var scripts: [Script] = []
    var log: [String] = []
    var notices: [String] = []
    var front = true
    var refuse: [JSONRPCError] = []
    var permission = "authorized"
    var permissionAfter: (Double, String)?
    var leftOver: [String: [String: Any]] = [:]
    var corrupt = false
    var retentionStates = ["queued", "running", "completed"]
    var onPlay: (() -> Void)?
    var stopAfterStart: (() -> Void)?
    var retired = Set<Int>()           // children whose record is gone already, by start order
    private static var made = 0
    var retiredDone = false
    private var live: [String: (Script, [String], Int)] = [:]
    private var runs: [String: (payload: [String: Any], published: Bool)] = [:]
    private var manifests: [String: (text: String, records: [Data], images: [Data])] = [:]
    private var waits: [String: Int] = [:]
    private var retention: [String: Int] = [:]
    private(set) var cancelled = 0
    var build: String { "5050" }
    func now() -> Double { clock }
    func date() -> Double { 1_798_000_000 + clock }
    func sleep(_ seconds: Double) { clock += seconds }
    func identifier() -> String { Self.made += 1; return String(format: "%032x", Self.made) }
    func gameInFront() -> Bool { front }
    func notify(title: String, body: String) { notices.append(title + " " + body) }

    private func failure(_ code: Int, _ message: String = "x", data: [String: JSONValue]? = nil) -> ([String: JSONValue]?, JSONRPCError?) {
        (nil, JSONRPCError(code: code, message: message, data: data))
    }
    private func reply(_ payload: [String: JSONValue]) -> ([String: JSONValue]?, JSONRPCError?) { (["payload": .object(payload)], nil) }
    var starts: Int { log.filter { $0 == "start" }.count }
    var unpublished: [String] { runs.filter { !$0.value.published && !(retiredDone && live[$0.key] != nil && retired.contains(live[$0.key]!.1.count)) }.map { $0.key }.sorted() + leftOver.keys.sorted() }

    func call(_ method: String, _ params: [String: JSONValue]) -> ([String: JSONValue]?, JSONRPCError?) {
        let id = params["run_id"]!.stringValue!
        if method == "necro_native_start" {
            check(Set(params.keys) == ["run_id", "profile", "continuous_campaign", "initial_restart"], "start parameters")
            check(params["initial_restart"] == .bool(true) && params["continuous_campaign"] == .bool(true), "start mode")
            if !refuse.isEmpty { let first = refuse.removeFirst(); log.append("refused"); return (nil, first) }
            check(unpublished.isEmpty, "a start with a run that was not collected")
            check(!scripts.isEmpty, "one campaign more than scripted")
            log.append("start")
            let script = scripts.removeFirst()
            let ids = script.runs.indices.map { $0 == 0 ? id : identifier() }
            for (index, run) in ids.enumerated() { runs[run] = (script.runs[index], false) }
            live[id] = (script, ids, 0)
            stopAfterStart?()
            return (["state": .string("starting")], nil)
        }
        if method == "necro_native_cancel" { cancelled += 1; log.append("cancel"); return (["state": .string("draining")], nil) }
        switch params["mode"]!.stringValue! {
        case "prepare":
            if let change = permissionAfter, clock >= change.0 { permission = change.1 }
            let open = leftOver.keys.sorted()
            let allowed = permission == "authorized"
            return reply(["ready": .bool(allowed && open.isEmpty), "notification_authorization": .string(permission),
                "recovery_scan": .string("ready"), "unpublished_run_ids": .array(open.map { .string($0) }),
                "reason": .string(!open.isEmpty ? "unpublished_cycle" : (allowed ? "none" : "need_open_loopctrl_notifications"))])
        case "campaign_status":
            guard var row = live[id] else { return failure(-32097) }
            row.2 += 1; live[id] = row
            let done = row.2 >= 3 || cancelled > 0
            if row.2 == 1 { onPlay?() }
            if cancelled == 0 { check(params["keepalive"] == .bool(true), "keepalive while playing") }
            let children: [JSONValue] = row.1.enumerated().map { index, run in
                .object(["index": .int(index), "run_id": .string(run), "state": .string("sealed")])
            }
            return reply(["terminal": .bool(done), "workers_drained": .bool(done && row.2 >= 4 || cancelled > 0),
                "native_inflight": .bool(false), "stop_reason": .string(cancelled > 0 ? "cancelled" : row.0.stop),
                "input_state": .int(row.0.input), "ui_frozen": .bool(row.0.frozen), "children": .array(children)])
        case "storage_retention":
            let action = params["action"]!.stringValue!
            check(params["keep_run_id"] == .null, "retention keeps nothing")
            if action == "cleanup" && retention[id] == nil { retention[id] = 0; log.append("cleanup") } else { retention[id, default: 0] += 1 }
            return reply(["state": .string(retentionStates[min(retention[id]!, retentionStates.count - 1)])])
        case let mode:
            // The answers are prepared on another queue: the first look is early.
            let key = "\(id) \(mode) \(params["sequence"]?.intValue ?? -1) \(params["capture_id"]?.intValue ?? -1) \(params["offset"]?.intValue ?? -1)"
            waits[key, default: 0] += 1
            if waits[key]! % 2 == 1 { return failure(-32094, "pending") }
            return evidence(id, mode, params)
        }
    }
    private func evidence(_ id: String, _ mode: String, _ params: [String: JSONValue]) -> ([String: JSONValue]?, JSONRPCError?) {
        if let campaign = live[id], retired.contains(campaign.1.count) { return failure(-32098, "evidence_retired") }
        guard let payload = runs[id]?.payload ?? leftOver[id] else { return failure(-32097, "unknown run") }
        if manifests[id] == nil {
            let session = try! JSONSerialization.data(withJSONObject: ["run_id": id, "provenance": ["accepted_started_ns": 5]], options: [.sortedKeys])
            let end = try! JSONSerialization.data(withJSONObject: ["kind": "terminal", "payload": payload], options: [.sortedKeys])
            let trace = Data((0..<140_000).map { UInt8(truncatingIfNeeded: $0 &* 31) })
            let records = [session, trace, end]
            let images = (1...3).map { index in Data((0..<(70_000 + index)).map { UInt8(truncatingIfNeeded: $0 &* index) }) }
            let kinds = ["session", "trace_part", "terminal"]
            let object: [String: Any] = ["run_id": id, "profile": "normal-1-1-irregular-v1", "interrupted": false,
                "records": records.enumerated().map { ["sequence": $0, "kind": kinds[$0], "cycle": 0, "bytes": $1.count,
                                                       "sha256": NG2LoopHash.sha256($1)] as [String: Any] },
                "images": images.enumerated().map { ["name": "capture-00000\($0 + 1).png", "capture_id": $0 + 1, "bytes": $1.count,
                    "sha256": NG2LoopHash.sha256($1), "raw_sha256": "", "width": 896, "height": 414] as [String: Any] }]
            manifests[id] = (String(decoding: try! JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]), as: UTF8.self), records, images)
        }
        let stored = manifests[id]!, export = "e" + String(id.dropFirst())
        if mode == "manifest" {
            return reply(["export_id": .string(export), "manifest_sha256": .string(NG2LoopHash.sha256(Data(stored.text.utf8))),
                          "manifest_json": .string(stored.text)])
        }
        check(params["export_id"] == .string(export), "export identity")
        if mode == "published" {
            check(params["manifest_sha256"] == .string(NG2LoopHash.sha256(Data(stored.text.utf8))), "manifest identity")
            let names = (try? FileManager.default.contentsOfDirectory(atPath: storeRoot.appendingPathComponent("archives").path)) ?? []
            let name = names.first { $0.contains(id) && !$0.hasSuffix(".part") }
            check(name != nil, "acknowledged before the archive was stored")
            let archive = try! Data(contentsOf: storeRoot.appendingPathComponent("archives").appendingPathComponent(name!))
            check(params["archive_sha256"] == .string(NG2LoopHash.sha256(archive)), "acknowledged another archive")
            log.append("published")
            if runs[id] != nil { runs[id]!.published = true } else { leftOver.removeValue(forKey: id) }
            return reply(["accepted": .bool(true)])
        }
        let offset = params["offset"]!.intValue!
        check(offset % 65536 == 0, "chunk offset")
        var data = mode == "record" ? stored.records[params["sequence"]!.intValue!] : stored.images[params["capture_id"]!.intValue! - 1]
        if corrupt { data[data.count - 1] ^= 1 }
        func part(_ at: Int) -> [String: JSONValue] {
            let end = min(data.count, at + 65536)
            return ["offset": .int(at), "data_base64": .string(Data(data[at..<end]).base64EncodedString()),
                    "next_offset": .int(end), "eof": .bool(end == data.count)]
        }
        if mode == "record" { return reply(part(offset)) }
        check(mode == "batch" && params["count"] == .int(4), "batch parameters")
        let offsets = (0..<4).map { offset + $0 * 65536 }.filter { $0 < data.count }
        return reply(["chunks": .array(offsets.map { .object(part($0)) })])
    }
}

private var storeRoot = URL(fileURLWithPath: "/")
private func freshStore(_ limits: NG2LoopStore.Limits = NG2LoopStore.Limits()) -> NG2LoopStore {
    storeRoot = URL(fileURLWithPath: CommandLine.arguments[1]).appendingPathComponent(caseName)
    try? FileManager.default.removeItem(at: storeRoot)
    return try! NG2LoopStore(root: storeRoot, limits: limits)
}
private func play(_ scripts: [Script], resume: Bool = false, store: NG2LoopStore? = nil,
                  _ setup: (FakePort) -> Void = { _ in }) -> (FakePort, NG2LoopStore, NG2LoopState) {
    let store = store ?? freshStore(), port = FakePort()
    port.scripts = scripts; setup(port)
    let driver = NG2LoopDriver(port: port, store: store, resume: resume)
    let before = port.onPlay
    if before != nil { port.onPlay = { before?() } }
    current = driver
    driver.run()
    check(store.loadState() == driver.snapshot, "the written state is the last state")
    check(port.scripts.isEmpty, "the loop ended before the last scripted campaign")
    return (port, store, driver.snapshot)
}
private var current: NG2LoopDriver?

private let cases: [(String, () -> Void)] = [
    ("ring_after_negative", {
        let (port, store, state) = play([Script(stop: "escrow_quota", runs: [negative, negative]), Script(stop: "target", runs: [negative, ring])])
        check(state.phase == .found && state.found?.target == true, "holds at the ring")
        check(state.counts == NG2LoopCounts(shops: 4, restarts: 12, unreadable: 0, undecided: 0, campaigns: 2, runs: 4), "counts \(state.counts)")
        check(port.log == ["start", "published", "published", "cleanup", "start", "published", "published", "cleanup"], "order \(port.log)")
        check(port.notices.isEmpty, "the native side has told the user already")
        let runs = store.runs()
        check(runs.map { $0.kind } == [.confirmed, .confirmed, .confirmed, .target], "kinds")
        check(runs.map { $0.whole } == [false, true, false, true], "the last run of a campaign and the find keep their pictures")
        check(state.found?.runID == runs[3].runID && state.found?.picture == runs[3].picture && runs[3].picture != nil, "the picture of the shop")
    }),
    ("unreadable_goes_on", {
        // TEST164 laps 2 and 5: 「何歩か歩いて停止した」.
        let (port, store, state) = play([Script(stop: "unknown", runs: [negative, unread]), Script(stop: "unknown", runs: [unread]),
                                         Script(stop: "target", runs: [ring])])
        check(state.phase == .found && port.starts == 3, "goes on after a picture that could not be read")
        check(state.counts.unreadable == 2 && state.counts.shops == 2, "counts \(state.counts)")
        let rows = store.runs().filter { $0.kind == .unreadable }
        check(rows.count == 2 && rows.allSatisfy { $0.whole && $0.picture != nil && $0.archive != nil && $0.reasonName == "movement" }, "reason and pictures are kept")
        check(rows[0].words == "動いたか読めずにやり直し", "words")
        check(port.notices.isEmpty, "nothing to tell")
    }),
    ("every_unreadable_reason_goes_on", {
        for (reason, name) in [(6, "capture"), (7, "stale"), (8, "beat"), (9, "late"), (10, "movement"), (12, "no_path"),
                               (16, "restart"), (17, "screen"), (18, "generation"), (19, "heartbeat"), (20, "geometry"), (21, "crack")] {
            let end = NG2LoopCampaignEnd(stopReason: reason == 19 ? "owner" : "unknown", inputUnknown: false,
                                         runs: [NG2LoopRunFacts(runID: "a", index: 0, terminal: terminal(reason, name))])
            check(NG2LoopPolicy.decide(end, stopRequested: false, first: false, idle: 0, unreadable: 1) == .proceed, "goes on after \(name)")
        }
    }),
    ("undecided_goods_go_on", {
        let (port, store, state) = play([Script(stop: "unknown", runs: [terminal(1, "goods", goods: 1, full: true, assessed: "unknown")]),
                                         Script(stop: "unknown", runs: [terminal(13, "partial_goods")]),
                                         Script(stop: "target", runs: [ring])])
        check(state.phase == .found && port.starts == 3, "goes on")
        check(state.counts.undecided == 2 && state.counts.unreadable == 0 && state.counts.shops == 1, "not counted as a judged shop: \(state.counts)")
        check(store.runs().prefix(2).allSatisfy { $0.kind == .undecided && $0.picture != nil && $0.whole }, "pictures are kept")
    }),
    ("possible_ring_is_held", {
        for payload in [terminal(1, "goods", outcome: "candidate", latched: true), terminal(17, "screen", latched: true),
                        terminal(17, "screen", assessed: "candidate"), terminal(9, "late", full: true, assessed: "target"),
                        terminal(17, "screen", held: "candidate")] {
            let (port, _, state) = play([Script(stop: "unknown", runs: [payload])])
            check(state.phase == .found && port.starts == 1, "a possible ring is never restarted away")
            check(state.found?.picture != nil, "with its picture")
        }
        let (_, _, state) = play([Script(stop: "candidate", runs: [terminal(1, "goods", outcome: "candidate", latched: true)])])
        check(state.found?.target == false, "a candidate is not called the ring")
    }),
    ("ring_wins_over_stop", {
        let end = NG2LoopCampaignEnd(stopReason: "cancelled", inputUnknown: true, runs: [NG2LoopRunFacts(runID: "a", index: 0, terminal: ring)])
        check(NG2LoopPolicy.decide(end, stopRequested: true, first: true, idle: 3, unreadable: 10) == .hold(target: true), "held")
    }),
    ("user_stop", {
        let (port, store, state) = play([Script(stop: "native_limit", runs: [terminal(2, "cancelled")])]) { port in port.onPlay = { current?.requestStop() } }
        check(port.cancelled == 1 && port.starts == 1, "cancelled once: \(port.log)")
        check(state.phase == .finished && state.end?.code == "user" && port.notices.isEmpty, "ends quietly")
        check(store.runs().map { $0.kind } == [.ended] && port.log.contains("published"), "its record is kept")
    }),
    ("leaving_the_game", {
        let (port, _, state) = play([Script(stop: "owner", runs: [terminal(3, "foreground")])])
        check(state.end?.code == "gameNotOpened" || state.end?.code == "leftGame", "ends")
        check(port.starts == 1, "the game is not opened again")
        let (second, _, after) = play([Script(stop: "escrow_quota", runs: [negative])]) { port in port.onPlay = { port.front = false } }
        check(after.end?.code == "leftGame" && second.starts == 1 && second.notices.isEmpty, "also between two campaigns")
        let (_, _, closed) = play([Script(stop: "owner", runs: [terminal(3, "foreground", restarts: 0, inputs: 0)])])
        check(closed.end?.code == "gameNotOpened", "the game never came up")
    }),
    ("other_stops", {
        for (payload, code) in [(terminal(4, "locked"), "locked"), (terminal(5, "owner_paused"), "paused"), (terminal(11, "unknown_input"), "inputUnknown")] {
            let (port, _, state) = play([Script(stop: "unknown", runs: [payload])])
            check(state.end?.code == code && port.starts == 1 && port.notices.count == 1, "\(code): \(String(describing: state.end))")
        }
        let (_, _, frozen) = play([Script(stop: "unknown", frozen: true, runs: [unread])])
        check(frozen.end?.code == "inputUnknown" && frozen.end?.relaunch == true, "an unknown input is never followed by another")
        for input in [2, 3, 4] {
            let (port, _, unknown) = play([Script(stop: "unknown", input: input, runs: [unread])])
            check(unknown.end?.code == "inputUnknown" && port.starts == 1, "input state \(input)")
        }
    }),
    ("no_progress", {
        let idle = Script(stop: "unknown", runs: [terminal(20, "geometry", restarts: 0)])
        let (port, _, state) = play([idle, idle, idle])
        check(state.end?.code == "noProgress" && port.starts == 3 && port.notices.count == 1, "not on the pause screen of 1-1")
        let blind = Script(stop: "unknown", runs: [unread])
        let (second, _, after) = play(Array(repeating: blind, count: 10))
        check(after.end?.code == "noProgress" && second.starts == 10, "never readable")
        let (third, _, reached) = play(Array(repeating: blind, count: 9) + [Script(stop: "unknown", runs: [negative, unread])]
            + Array(repeating: blind, count: 9) + [Script(stop: "target", runs: [ring])])
        check(reached.phase == .found && third.starts == 20, "a judged shop starts the count again")
    }),
    ("left_over_runs_first", {
        let old = String(repeating: "a", count: 32)
        let (port, store, state) = play([Script(stop: "target", runs: [ring])]) { $0.leftOver = [old: unread] }
        check(port.log.first == "published" && port.starts == 1, "collected before the start: \(port.log)")
        check(store.runs()[0].kind == .interrupted && state.counts.runs == 1, "not one of this session's runs")
        let (held, _, found) = play([]) { $0.leftOver = [old: ring] }
        check(held.starts == 0 && found.phase == .found, "a ring left by an ended LoopCtrl is not restarted away")
    }),
    ("start_refused", {
        let busy = JSONRPCError(code: -32095, message: "draining", data: ["outcome": .string("definitive_not_started")])
        let (port, _, state) = play([Script(stop: "target", runs: [ring])]) { $0.refuse = Array(repeating: busy, count: 12) }
        check(state.phase == .found && port.starts == 1, "tries again")
        let full = JSONRPCError(code: -32095, message: "quota", data: ["storage_admission": .object([:])])
        let (_, _, storage) = play([]) { $0.refuse = Array(repeating: full, count: 60) }
        check(storage.end?.code == "storage", "says the space is short")
        let (_, _, never) = play([]) { $0.refuse = Array(repeating: busy, count: 60) }
        check(never.end?.code == "notStarted" && never.end?.relaunch == true, "says to open LoopCtrl again")
    }),
    ("damaged_record_is_not_acknowledged", {
        let (port, store, state) = play([Script(stop: "unknown", runs: [unread])]) { $0.corrupt = true }
        check(state.end?.code == "records" && !port.log.contains("published") && store.runs().isEmpty, "nothing acknowledged: \(port.log)")
        let files = try! FileManager.default.contentsOfDirectory(atPath: storeRoot.appendingPathComponent("archives").path)
        check(files.isEmpty, "no partial file is left: \(files)")
    }),
    ("cleanup_problems_do_not_stop", {
        for states in [["blocked", "blocked", "completed"], ["queued", "failed", "running", "completed"], ["queued", "failed", "failed"]] {
            let (_, _, state) = play([Script(runs: [negative]), Script(stop: "target", runs: [ring])]) { $0.retentionStates = states }
            check(state.phase == .found, "goes on after \(states)")
        }
        let (port, _, state) = play([Script(runs: [negative]), Script(stop: "target", runs: [ring])]) { $0.retentionStates = ["blocked"] }
        check(state.phase == .found && port.starts == 2, "gives up the cleaning, not the loop")
    }),
    ("notification_permission", {
        let (_, _, state) = play([]) { $0.permission = "denied" }
        check(state.end?.code == "notifications", "says what to change")
        let (_, _, later) = play([Script(stop: "target", runs: [ring])]) { $0.permission = "denied"; $0.permissionAfter = (101, "authorized") }
        check(later.phase == .found, "the first answer may be the last look")
        let (_, _, asked) = play([Script(stop: "target", runs: [ring])]) { $0.permission = "not_determined"; $0.permissionAfter = (130, "authorized") }
        check(asked.phase == .found, "waits for the answer")
    }),
    ("resume_keeps_the_counts", {
        let store = freshStore()
        let (_, _, first) = play([Script(stop: "candidate", runs: [negative, terminal(1, "goods", outcome: "candidate", latched: true)])], store: store)
        let (_, _, next) = play([Script(stop: "target", runs: [ring])], resume: true, store: store)
        check(first.session == next.session && next.counts.shops == first.counts.shops + 1 && next.elapsed > first.elapsed, "one session: \(next.counts)")
        let (_, _, fresh) = play([Script(stop: "target", runs: [ring])], store: store)
        check(fresh.counts.shops == 1, "a new start counts from zero")
    }),
    ("share", {
        let store = freshStore()
        _ = play([Script(stop: "escrow_quota", runs: [negative, negative, negative]), Script(stop: "unknown", runs: [negative, unread]),
                  Script(stop: "target", runs: [ring])], store: store)
        let share = try! store.makeShare(now: Date(timeIntervalSince1970: 1_798_000_000), build: "5050")
        check(share.files.count == 4 && share.left == 0 && !share.resent, "files \(share.files.map { $0.lastPathComponent })")
        check(share.runIDs.count == 6, "covers every run")
        store.markSent(share.runIDs)
        let again = try! store.makeShare(now: Date(timeIntervalSince1970: 1_798_000_100), build: "5050")
        check(again.resent && again.files.count == 4, "nothing new: the same recordings again")
        _ = play([Script(stop: "target", runs: [ring])], store: store)
        let next = try! store.makeShare(now: Date(timeIntervalSince1970: 1_798_000_200), build: "5050")
        check(next.runIDs.count == 1 && next.files.count == 2, "only the new run")
    }),
    ("share_limit", {
        var limits = NG2LoopStore.Limits(); limits.shareWhole = 2
        let store = freshStore(limits)
        _ = play(Array(repeating: Script(stop: "unknown", runs: [unread]), count: 4) + [Script(stop: "target", runs: [ring])], store: store)
        let share = try! store.makeShare(build: "5050")
        check(share.files.count == 3 && share.left == 3 && share.runIDs.count == 2, "\(share.runIDs.count) \(share.left)")
        store.markSent(share.runIDs)
        let next = try! store.makeShare(build: "5050")
        check(next.runIDs.count == 2 && next.left == 1, "the rest the next time")
    }),
    ("old_recordings_go", {
        var limits = NG2LoopStore.Limits(); limits.notable = 2; limits.ordinary = 1; limits.records = 2; limits.pictures = 3
        let store = freshStore(limits)
        _ = play(Array(repeating: Script(stop: "unknown", runs: [negative, negative, unread]), count: 4)
            + [Script(runs: [negative]), Script(runs: [negative]), Script(stop: "target", runs: [ring])], store: store)
        let runs = store.runs(), files = try! FileManager.default.contentsOfDirectory(atPath: storeRoot.appendingPathComponent("archives").path)
        check(runs.count == 15, "every run keeps its line")
        check(files.count == 5 && Set(files) == Set(runs.compactMap { $0.archive }), "files \(files.count)")
        check(runs.last!.archive != nil && runs.filter { $0.notable && $0.archive != nil }.count == 2, "the newest find and the newest unreadable")
        check(try! FileManager.default.contentsOfDirectory(atPath: storeRoot.appendingPathComponent("pictures").path).count == 3, "pictures")
    }),
    ("retired_run_is_passed", {
        // A record the native side has dropped already does not hold up the others.
        let end = play([Script(stop: "unknown", runs: [negative, unread]), Script(stop: "target", runs: [ring])]) { $0.retired = [2]; $0.retiredDone = true }
        check(end.2.phase == .found && end.2.counts.runs == 2 && end.2.counts.unreadable == 1, "goes on: \(end.2.counts)")
    }),
    ("words", {
        let words = NG2LoopPolicy.words(.noProgress)
        check(!words.title.isEmpty && !words.relaunch, "words")
        for stop in [NG2LoopPolicy.Stop.user, .leftGame, .gameNotOpened, .locked, .paused, .inputUnknown, .storage, .notStarted, .noProgress, .notifications, .records] {
            check(!NG2LoopPolicy.words(stop).detail.isEmpty, "every stop says what to do next")
        }
    }),
    ("zip_and_hash", {
        check(NG2LoopHash.crc32(Data("123456789".utf8)) == 0xcbf4_3926, "CRC-32")
        check(NG2LoopHash.sha256(Data("abc".utf8)) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", "SHA-256")
        let store = freshStore(), url = store.archiveURL("a.zip")
        let zip = try! NG2LoopZip(url)
        try! zip.add("a/b.txt", Data("hello".utf8)); try! zip.add("empty", Data())
        for name in ["a/b.txt", "", "/x", "../x"] {
            do { try zip.add(name, Data()); check(false, "accepted \(name)") } catch {}
        }
        try! zip.close()
        check(try! NG2LoopHash.sha256(file: url).bytes == Data(contentsOf: url).count, "file size")
    }),
]

#if !canImport(CryptoKit)
NG2LoopHash.host = referenceSHA256
#endif
let wanted = Set(CommandLine.arguments.dropFirst(2))
for (name, body) in cases where wanted.isEmpty || wanted.contains(name) {
    caseName = name; body(); print("PASS \(name)")
}
