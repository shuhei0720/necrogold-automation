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
    var input: Int? = 0                // nil: the status does not carry the state of the input
    var frozen = false
    var looks = 3                      // the campaign ends at this look at its status
    var runs: [[String: Any]]
}
private func terminal(_ reason: Int, _ name: String, outcome: String = "unknown", goods: Int = 0, restarts: Int = 3,
                      shops: Int? = nil, latched: Bool = false, full: Bool? = nil, assessed: String? = nil,
                      held: String = "none", inputs: Int = 5, paused: Int = 1, cracks: [Int] = [],
                      events: [[String: Any]]? = nil) -> [String: Any] {
    var controller: [String: Any] = ["reason": reason, "reason_name": name, "goods": goods, "restarts": restarts, "moves": 4,
                                     "inputs": inputs, "paused": paused]
    if let events { controller["events"] = events }
    // The captures the cracked-wall judgements of the run were made on, as the native side reports them.
    if !cracks.isEmpty {
        controller["crack"] = ["schema": "ngg2-crack-v2",
                               "records": cracks.map { ["kind": "dirt", "capture_id": $0] as [String: Any] }] as [String: Any]
    }
    return ["controller": controller,
     "cycle": ["completed_shops": shops ?? (outcome == "negative" ? 1 : 0), "outcome": outcome, "candidate_latched": latched,
               "full_seen": full ?? (outcome == "negative"), "capture_id": outcome == "unknown" && assessed == nil ? 0 : 2],
     "assessment": assessed.map { ["outcome": $0] as Any } ?? NSNull(),
     "irregular": ["held_reason": held]]
}
/// An input as the terminal record lists it: kind 2 pause, 3 restart, 4 move;
/// outcome 2 answered, 3 withdrawn; begin 0 when it was never sent; seen is
/// the picture that showed its result (0 when none did).
private func input(_ id: Int, _ kind: Int, outcome: Int = 2, begin: Int = 14_880_000_000_000, seen: Int? = nil) -> [String: Any] {
    ["id": id, "kind": kind, "outcome": outcome, "begin_ns": begin == 0 ? 0 : begin + id, "end_ns": begin + id + 30_000_000,
     "observed_capture_id": seen ?? (kind == 2 || begin == 0 || outcome != 2 ? 0 : 100 + id)]
}
/// TEST171: the loop's own pause was sent and answered and no pause screen came.
private let pauseUnseen = terminal(17, "screen", paused: 0, events: [input(1, 3), input(2, 4), input(3, 2)])
private let negative = terminal(14, "limit", outcome: "negative", goods: 1)
private let ring = terminal(1, "goods", outcome: "target", goods: 2)
private let unread = terminal(10, "movement")
/// A run whose terminal record was never written, with the records it has.
private func unfinished(_ rows: [(String, [String: Any])]) -> [String: Any] {
    ["without_end": rows.map { ["kind": $0.0, "payload": $0.1] as [String: Any] }]
}

private final class FakePort: NG2LoopPort {
    var clock = 100.0
    var scripts: [Script] = []
    var log: [String] = []
    var notices: [String] = []
    var front = true
    var app: NG2LoopFront?             // what is in front when the game is not; the home screen when nothing is said
    var frontAsked = 0                 // how often the loop asked what is in front
    var refuse: [JSONRPCError] = []
    var permission = "authorized"
    var permissionAfter: (Double, String)?
    var recovery = "ready"             // what the look at the storage of an earlier session came to
    var leftOver: [String: [String: Any]] = [:]
    var asked = Set<String>()          // left over with the answer of an earlier request for the shop only
    var corrupt = false
    var damaged = Set<String>()        // runs whose bytes do not match
    var once = 0                       // that many first records do not
    var pause = false
    var neverPublished = false
    var neverDrained = false
    var receiptLooks = 1               // answers "not yet" before the receipt is written
    var collected: [String: Int] = [:] // how often a run's manifest was given out
    var onPublished: ((String) -> Void)?
    var onRefused: (() -> Void)?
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
    // TEST166: a campaign that is played while its finished runs are written down.
    var cost = 0.0                     // seconds one request for evidence takes
    var hushed = false
    var aside: [String] = []           // runs written down during play, in order
    var quietly = true                 // every request for them stepped back
    var loudly = true                  // and no other one
    var longest = 0.0                  // between two looks at a campaign that is played
    var onAside: (() -> Void)?
    var damagedOnce = Set<String>()
    private var playing: String?
    private var looked = 0.0
    func quiet(_ on: Bool) { hushed = on }
    var build: String { "5050" }
    func now() -> Double { clock }
    func date() -> Double { 1_798_000_000 + clock }
    func sleep(_ seconds: Double) { clock += seconds }
    func identifier() -> String { Self.made += 1; return String(format: "%032x", Self.made) }
    func gameInFront() -> Bool { front }
    func inFront() -> NG2LoopFront { frontAsked += 1; return front ? .game : (app ?? .home) }
    func paused() -> Bool { pause }
    var free: [Int64?] = [nil]         // what the iPhone has free, at each question; the last one stays
    private var freeAsked = 0
    func freeBytes() -> Int64? { freeAsked += 1; return free[min(freeAsked, free.count) - 1] }
    var retentionAnswer: [String: JSONValue] = [:]   // what the cleaning says beside its state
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
            check(Set(params.keys) == ["run_id"], "start parameters")
            if !refuse.isEmpty { let first = refuse.removeFirst(); log.append("refused"); onRefused?(); return (nil, first) }
            check(unpublished.isEmpty, "a start with a run that was not collected")
            check(!scripts.isEmpty, "one campaign more than scripted")
            log.append("start")
            let script = scripts.removeFirst()
            let ids = script.runs.indices.map { $0 == 0 ? id : identifier() }
            for (index, run) in ids.enumerated() { runs[run] = (script.runs[index], false) }
            live[id] = (script, ids, 0); playing = id; looked = clock
            stopAfterStart?()
            return (["state": .string("starting")], nil)
        }
        if method == "necro_native_cancel" { cancelled += 1; log.append("cancel"); return (["state": .string("draining")], nil) }
        switch params["mode"]!.stringValue! {
        case "prepare":
            if let change = permissionAfter, clock >= change.0 { permission = change.1 }
            let open = leftOver.keys.sorted()
            let allowed = permission == "authorized"
            return reply(["ready": .bool(allowed && open.isEmpty && recovery == "ready"), "notification_authorization": .string(permission),
                "recovery_scan": .string(recovery), "unpublished_run_ids": .array(open.map { .string($0) }),
                "reason": .string(!open.isEmpty ? "unpublished_cycle" : (allowed ? "none" : "need_open_loopctrl_notifications"))])
        case "campaign_status":
            guard var row = live[id] else { return failure(-32097) }
            row.2 += 1; live[id] = row
            let done = row.2 >= row.0.looks || cancelled > 0
            let drained = !neverDrained && (done && row.2 >= row.0.looks + 1 || cancelled > 0)
            longest = max(longest, clock - looked); looked = clock
            loudly = loudly && !hushed
            if drained { playing = nil }
            if row.2 == 1 { onPlay?() }
            if pause { return failure(-32602, "paused") }
            if cancelled == 0 { check(params["keepalive"] == .bool(true), "keepalive while playing") }
            let children: [JSONValue] = row.1.enumerated().map { index, run in
                .object(["index": .int(index), "run_id": .string(run), "state": .string("stopped"),
                         "escrow_sealed": .bool(index + 1 < row.1.count || drained)])
            }
            var status: [String: JSONValue] = ["terminal": .bool(done), "workers_drained": .bool(drained),
                "native_inflight": .bool(false), "stop_reason": .string(cancelled > 0 ? "cancelled" : row.0.stop),
                "ui_frozen": .bool(row.0.frozen), "active_run_id": .string(row.1.last!),
                "children": .array(children)]
            if let input = row.0.input { status["input_state"] = .int(input) }
            return reply(status)
        case "storage_retention":
            let action = params["action"]!.stringValue!
            check(Set(params.keys) == ["run_id", "mode", "action"], "cleaning parameters")
            loudly = loudly && !hushed
            if action == "cleanup" && retention[id] == nil { retention[id] = 0; log.append("cleanup") } else { retention[id, default: 0] += 1 }
            var answer = retentionAnswer
            answer["state"] = .string(retentionStates[min(retention[id]!, retentionStates.count - 1)])
            return reply(answer)
        case let mode:
            clock += cost
            if let root = playing, let campaign = live[root], campaign.1.contains(id) {
                // Only what the campaign has moved on from is read during play.
                if id == campaign.1.last { return failure(-32094, "deferred") }
                quietly = quietly && hushed
                if mode == "manifest" && aside.last != id { aside.append(id); onAside?() }
            } else { loudly = loudly && !hushed }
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
            let ends = payload["without_end"] as? [[String: Any]] ?? [["kind": "terminal", "payload": payload]]
            let trace = Data((0..<140_000).map { UInt8(truncatingIfNeeded: $0 &* 31) })
            let frames = (1...3).map { Data("{\"capture_id\":\($0)}".utf8) }
            let records = [session, trace] + ends.map { try! JSONSerialization.data(withJSONObject: $0, options: [.sortedKeys]) } + frames
            let images = (1...3).map { index in Data((0..<(70_000 + index)).map { UInt8(truncatingIfNeeded: $0 &* index) }) }
            let kinds = ["session", "trace_part"] + ends.map { $0["kind"] as! String } + frames.map { _ in "frame" }
            // The native side leaves pictures out of an ordinary run only, and only when asked.
            let controller = payload["controller"] as? [String: Any], cycle = payload["cycle"] as? [String: Any]
            let ordinary = cycle?["outcome"] as? String == "negative" && [0, 14, 15].contains(controller?["reason"] as? Int ?? -1)
            // With the shop go the pictures the cracked-wall judgements were made on (TEST170).
            let judged = ((controller?["crack"] as? [String: Any])?["records"] as? [[String: Any]] ?? []).compactMap { $0["capture_id"] as? Int }
            let only: Set<Int>? = (params["images"] == .string("shop") || asked.contains(id)) && ordinary
                ? Set([cycle?["capture_id"] as? Int ?? 0] + judged) : nil
            let object: [String: Any] = ["run_id": id, "profile": "normal-1-1-irregular-v1", "interrupted": false,
                "records": records.enumerated().map { ["sequence": $0, "kind": kinds[$0], "cycle": 0, "bytes": $1.count,
                                                       "sha256": NG2LoopHash.sha256($1)] as [String: Any] },
                "images": images.enumerated().map { ["name": "capture-00000\($0 + 1).png", "capture_id": $0 + 1, "bytes": $1.count,
                    "sha256": NG2LoopHash.sha256($1), "raw_sha256": "", "width": 896, "height": 414] as [String: Any] }
                    .filter { only == nil || only!.contains($0["capture_id"] as? Int ?? -1) }]
            manifests[id] = (String(decoding: try! JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]), as: UTF8.self), records, images)
        }
        let stored = manifests[id]!, export = "e" + String(id.dropFirst())
        if mode == "manifest" {
            collected[id, default: 0] += 1
            if let campaign = live.values.first(where: { $0.1.contains(id) }) {
                check((params["images"] == nil) == (campaign.1.last == id), "every picture of the last run, the shop of the others")
            } else { check(params["images"] == nil, "every picture of a run left over") }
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
            waits["receipt " + id, default: 0] += 1
            if waits["receipt " + id]! <= receiptLooks { return reply(["accepted": .bool(false)]) }
            log.append("published")
            if runs[id] != nil { runs[id]!.published = true } else { leftOver.removeValue(forKey: id) }
            onPublished?(id)
            return reply(["accepted": .bool(true)])
        }
        let offset = params["offset"]!.intValue!
        check(offset % 65536 == 0, "chunk offset")
        var data = mode == "record" ? stored.records[params["sequence"]!.intValue!] : stored.images[params["capture_id"]!.intValue! - 1]
        if corrupt || damaged.contains(id) { data[data.count - 1] ^= 1 }
        if once > 0 { once -= 1; damagedOnce.insert(id); data[data.count - 1] ^= 1 }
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
private func fileMode(_ store: NG2LoopStore, _ row: NG2LoopRun, _ value: Int) {
    try! FileManager.default.setAttributes([.posixPermissions: value], ofItemAtPath: store.archiveURL(row.archive!).path)
}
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
    if !port.corrupt && !port.neverPublished { check(port.collected.allSatisfy { $0.value == 1 || port.damaged.contains($0.key) || port.damagedOnce.contains($0.key) }, "a run is fetched once") }
    return (port, store, driver.snapshot)
}
private var current: NG2LoopDriver?
/// The members of an archive written by NG2LoopZip (stored, front to back).
private func members(_ url: URL) -> [String: Data] {
    let bytes = [UInt8]((try? Data(contentsOf: url)) ?? Data())
    var at = 0, found: [String: Data] = [:]
    func field(_ offset: Int, _ count: Int) -> Int {
        var value = 0
        for index in 0..<count { value |= Int(bytes[at + offset + index]) << (8 * index) }
        return value
    }
    while at + 30 <= bytes.count, field(0, 4) == 0x0403_4b50 {
        let size = field(18, 4), name = field(26, 2), extra = field(28, 2), start = at + 30 + name + extra
        guard start + size <= bytes.count else { break }
        found[String(decoding: bytes[(at + 30)..<(at + 30 + name)], as: UTF8.self)] = Data(bytes[start..<(start + size)])
        at = start + size
    }
    return found
}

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
    ("saved_while_playing", {
        let (port, store, state) = play([Script(looks: 40, runs: [negative, negative, negative, negative]), Script(stop: "target", looks: 20, runs: [negative, ring])]) {
            $0.cost = 0.2
        }
        let runs = store.runs()
        check(port.aside == [0, 1, 2, 4].map { runs[$0].runID }, "all but the last run of a campaign, in order: \(port.aside.count)")
        check(port.log == ["start", "published", "published", "published", "published", "cleanup", "start", "published", "published", "cleanup"], "order \(port.log)")
        check(port.longest < 1, "the campaign is kept alive meanwhile: \(port.longest)")
        check(port.quietly && port.loudly, "the saving steps back, the player's own requests do not")
        check(state.phase == .found && state.counts.shops == 6 && state.counts.runs == 6 && state.counts.restarts == 18, "counted once: \(state.counts)")
        check(runs.map { $0.whole } == [false, false, false, true, false, true] && runs.allSatisfy { $0.picture != nil }, "each with the picture of its shop")
        check(runs.map { $0.campaignReason } == ["continued", "continued", "continued", "native_limit", "continued", "target"], "why each ended")
    }),
    ("the_pause_is_measured", {
        let (_, store, state) = play([Script(looks: 40, runs: [negative, negative]), Script(stop: "target", runs: [ring])]) { $0.cost = 0.2 }
        let runs = store.runs(), pauses = state.pauses ?? []
        check(runs.map { $0.duringPlay } == [true, false, false], "written down during play or not")
        check(runs.allSatisfy { $0.savedFrom! < $0.savedTo! } && runs[0].savedTo! <= runs[1].savedFrom!, "from when to when")
        check(pauses.count == 2 && pauses[0].campaign == runs[0].runID, "one pause for each campaign")
        check(pauses.allSatisfy { $0.ended <= $0.drained && $0.drained < $0.collected && $0.collected <= $0.cleaned }, "its parts \(pauses)")
        check(runs[0].savedTo! < pauses[0].ended && runs[1].savedFrom! >= pauses[0].drained, "only the last run is in the pause")
        let old = #"{"session":"s","phase":"finished","startedAt":1,"elapsed":2,"note":"","build":"5050","schema":"necro-loop-state-v1","counts":{"shops":7,"restarts":0,"unreadable":0,"undecided":0,"campaigns":0,"runs":0}}"#
        try! Data(old.utf8).write(to: storeRoot.appendingPathComponent("state.json"))
        check(store.loadState()?.counts.shops == 7, "the state of the version before is read")
    }),
    ("a_stop_does_not_wait_for_the_saving", {
        let (port, store, state) = play([Script(looks: 1000, runs: [negative, negative, terminal(2, "cancelled")])]) { port in
            port.cost = 0.2; port.onAside = { current?.requestStop() }
        }
        check(port.cancelled == 1 && port.longest < 1 && state.end?.code == "user", "sent at the next look: \(port.longest)")
        check(port.aside.count == 1 && store.runs().count == 3 && store.runs().map { $0.kind } == [.confirmed, .confirmed, .ended], "nothing is lost")
        check(port.quietly && port.loudly, "and the rest does not step back any more")
        // The end of the campaign comes in the middle of a saving.
        let (late, _, found) = play([Script(stop: "target", looks: 4, runs: [negative, negative, ring])]) { $0.cost = 0.2 }
        check(found.phase == .found && found.found?.target == true && late.longest < 1, "a find is known at once")
    }),
    ("a_saving_that_fails_is_done_at_the_end", {
        let (port, store, state) = play([Script(looks: 40, runs: [negative, negative, negative]), Script(stop: "target", runs: [ring])]) { port in
            port.once = 1
        }
        check(state.phase == .found && port.starts == 2 && store.runs().count == 4, "goes on: \(port.log)")
        check(store.runs().map { $0.duringPlay }.filter { $0 == true }.count == 1, "the damaged one after the campaign")
        let (paused, _, end) = play([Script(stop: "owner", looks: 1000, runs: [negative, unread])]) { port in port.cost = 0.2; port.onAside = { port.pause = true } }
        check(end.end?.code == "paused" && paused.starts == 1, "the remote control is paused in the middle of a saving")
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
            check(port.notices.count == 1, "only the loop knows it, so the loop says it")
        }
        let (port, _, open) = play([Script(stop: "target", runs: [terminal(9, "late", outcome: "target", paused: 0)])])
        check(open.found?.target == true && port.notices.count == 1, "the native side speaks only when the game is paused")
        let (told, _, state) = play([Script(stop: "candidate", runs: [terminal(1, "goods", outcome: "candidate", latched: true)])])
        check(state.found?.target == false && told.notices.isEmpty, "a candidate is not called the ring")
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
    ("returning_after_the_own_pause", {
        // TEST171: the loop's own pause went onto a notification and another app came to the front.
        let locked = Script(stop: "locked", runs: [terminal(4, "locked", paused: 0)])
        func leave(_ port: FakePort, to app: NG2LoopFront?, after campaign: Int = 1, backAt: Int? = 2) {
            var played = 0
            port.onPlay = {
                played += 1
                // The game is in front while a campaign that opened it is played, and is left during the named one.
                if played == campaign { port.front = false; port.app = app } else if played == backAt { port.front = true }
            }
        }
        // 1. The pause was not seen and another app is in front: the next campaign begins and opens the game.
        let (port, _, state) = play([Script(stop: "owner", input: 3, runs: [pauseUnseen]), locked]) { leave($0, to: .other) }
        check(port.starts == 2 && state.end?.code == "locked", "the loop goes on to the next campaign")
        check(state.returns?.count == 1 && state.returns?.first?.at ?? 0 > 0, "and writes down that it went back")
        // What counts is the last input that was sent: one that was only reserved after it changes nothing.
        let reservedAfter = terminal(17, "screen", paused: 0, events: [input(1, 3), input(2, 4), input(3, 2), input(4, 2, outcome: 3, begin: 0)])
        let (after, _, kept) = play([Script(stop: "owner", input: 3, runs: [reservedAfter]), locked]) { leave($0, to: .other) }
        check(after.starts == 2 && kept.end?.code == "locked" && kept.returns?.count == 1, "the last sent input decides")
        // 2. The home screen, LoopCtrl or nobody knows what: the user left.
        for app in [NG2LoopFront.home, .loopCtrl, .unknown, nil] {
            let (port, _, state) = play([Script(stop: "owner", input: 3, runs: [pauseUnseen])]) { leave($0, to: app) }
            check(port.starts == 1 && state.end?.code == "leftGame" && state.returns == nil, "stops as before in front of \(String(describing: app))")
        }
        // 3. The pause screen was there: the tap went to the game, and who left afterwards was the user.
        let seen = terminal(17, "screen", paused: 1, events: [input(1, 3), input(2, 4), input(3, 2, seen: 77)])
        // The pause screen was read for this pause and the user went to another app before the
        // restart: the pictures of that app end the run "not paused" (TEST154, 73fa4ca7).
        let seenThenLeft = terminal(17, "screen", paused: 0, events: [input(1, 3), input(2, 4), input(3, 2, seen: 77)])
        let leftBeforeRestart = terminal(3, "foreground", paused: 0,
                                         events: [input(1, 3), input(2, 4), input(3, 2, seen: 77), input(4, 3, outcome: 3, begin: 0)])
        // A run that ended on its pause screen without that picture being counted for the pause.
        let pausedAtTheEnd = terminal(17, "screen", paused: 1, events: [input(1, 3), input(2, 4), input(3, 2)])
        // A record that does not say whether the pause was seen is not taken for "not seen".
        var unsaid = input(3, 2); unsaid["observed_capture_id"] = nil
        let withoutTheMark = terminal(17, "screen", paused: 0, events: [input(1, 3), input(2, 4), unsaid])
        // 4. The last input that was sent is not the loop's own answered pause.
        let moved = terminal(10, "movement", paused: 0, events: [input(1, 2), input(2, 3), input(3, 4)])
        let restarted = terminal(17, "screen", paused: 0, events: [input(1, 2), input(2, 3)])
        let reserved = terminal(17, "screen", paused: 0, events: [input(1, 3), input(2, 4), input(3, 2, outcome: 3, begin: 0)])
        let unanswered = terminal(17, "screen", paused: 0, events: [input(1, 3), input(2, 4), input(3, 2, outcome: 0)])
        let silent = terminal(17, "screen", paused: 0)
        // A step or a restart whose result was never seen is not the tap that lies under a banner.
        let stepUnseen = terminal(17, "screen", paused: 0, events: [input(1, 2, seen: 77), input(2, 3), input(3, 4, seen: 0)])
        let restartUnseen = terminal(16, "restart", paused: 0, events: [input(1, 2, seen: 77), input(2, 3, seen: 0)])
        for (name, run) in [("seen", seen), ("seen, then another app", seenThenLeft), ("left before the restart", leftBeforeRestart),
                            ("paused at the end", pausedAtTheEnd), ("without the mark", withoutTheMark),
                            ("moved", moved), ("restarted", restarted), ("reserved", reserved),
                            ("a step never seen", stepUnseen), ("a restart never seen", restartUnseen),
                            ("unanswered", unanswered), ("without inputs", silent)] {
            let (port, _, state) = play([Script(stop: "owner", input: 3, runs: [run])]) { leave($0, to: .other) }
            check(port.starts == 1 && state.end?.code == "leftGame", "stops as before: \(name)")
        }
        // 5. The run itself ended because the game was not in front.
        let refused = terminal(3, "foreground", paused: 0, events: [input(1, 3), input(2, 4), input(3, 2)])
        let (later, _, went) = play([Script(stop: "owner", input: 3, runs: [refused]), locked]) { leave($0, to: .other) }
        check(later.starts == 2 && went.end?.code == "locked" && went.returns?.count == 1, "also when the run was ended for it")
        let refusedSeen = terminal(3, "foreground", paused: 1, events: [input(1, 3), input(2, 4), input(3, 2)])
        let (never, _, stayed) = play([Script(stop: "owner", input: 3, runs: [refusedSeen])]) { leave($0, to: .other) }
        check(never.starts == 1 && stayed.end?.code == "leftGame", "not when the pause screen was there")
        let (home, _, gone) = play([Script(stop: "owner", input: 3, runs: [refused])]) { leave($0, to: .home) }
        check(home.starts == 1 && gone.end?.code == "leftGame", "not on the home screen")
        // Only the stop for leaving is taken back.  What is asked after it still stops: the third campaign in a
        // row that could not restart, and a campaign the Runtime ended for the locked screen.
        let still = Script(stop: "unknown", input: 3, runs: [terminal(6, "capture", restarts: 0, inputs: 0, paused: 0)])
        let onBanner = terminal(3, "foreground", restarts: 0, inputs: 1, paused: 0, events: [input(1, 2)])
        let (brake, _, braked) = play([still, still, Script(stop: "owner", input: 3, runs: [onBanner])]) { leave($0, to: .other, after: 3, backAt: nil) }
        check(brake.starts == 3 && braked.end?.code == "noProgress" && braked.returns == nil,
              "three campaigns without a restart stop, also when the third met a notification: \(String(describing: braked.end))")
        let (two, _, moving) = play([still, Script(stop: "owner", input: 3, runs: [onBanner]), locked]) { leave($0, to: .other, after: 2, backAt: 3) }
        check(two.starts == 3 && moving.end?.code == "locked" && moving.returns?.count == 1, "two such campaigns go on")
        let (lock, _, shown) = play([Script(stop: "locked", input: 3, runs: [refused])]) { leave($0, to: .other) }
        check(lock.starts == 1 && shown.end?.code == "locked" && shown.returns == nil, "a campaign ended for the locked screen says so")
        // The first campaign of a loop that began on a running floor: its only input is that pause.
        let early = terminal(3, "foreground", restarts: 0, inputs: 0, paused: 0, events: [input(1, 2)])
        let (begun, _, on) = play([Script(stop: "owner", input: 3, runs: [early]), locked]) { leave($0, to: .other) }
        check(begun.starts == 2 && on.end?.code == "locked" && on.returns?.count == 1, "also in the first campaign")
        let (shut, _, never2) = play([Script(stop: "owner", input: 0, runs: [terminal(3, "foreground", restarts: 0, inputs: 0, paused: 0)])]) { leave($0, to: .other) }
        check(shut.starts == 1 && never2.end?.code == "gameNotOpened", "a game that never came to the front is said so")
        // Not twice in a row, also when the second run was ended for it.
        let (pair, _, both) = play([Script(stop: "owner", input: 3, runs: [refused]), Script(stop: "owner", input: 3, runs: [refused])]) { port in
            port.onPlay = { port.front = false; port.app = .other }
        }
        check(pair.starts == 2 && both.end?.code == "leftGame" && both.returns?.count == 1, "it goes back once, however the runs ended")
        // 6. Not twice in a row; once more after a campaign that ended in front of the game.
        let (twice, _, second) = play([Script(stop: "owner", input: 3, runs: [pauseUnseen]), Script(stop: "owner", input: 3, runs: [pauseUnseen])]) { port in
            var played = 0
            port.onPlay = { played += 1; port.front = false; port.app = .other; _ = played }
        }
        check(twice.starts == 2 && second.end?.code == "leftGame" && second.returns?.count == 1, "it goes back once")
        let (often, _, third) = play([Script(stop: "owner", input: 3, runs: [pauseUnseen]), Script(stop: "escrow_quota", runs: [negative]),
                                      Script(stop: "owner", input: 3, runs: [pauseUnseen]), locked]) { port in
            var played = 0
            port.onPlay = {
                played += 1
                port.front = played == 2 || played == 4
                port.app = .other
            }
        }
        check(often.starts == 4 && third.end?.code == "locked" && third.returns?.count == 2, "and again after a campaign in front of the game")
        // 7. What stops or holds first still does.
        let (held, _, found) = play([Script(stop: "target", input: 3, runs: [terminal(1, "goods", outcome: "target", goods: 2, paused: 0,
                                                                              events: [input(1, 2)])])]) { leave($0, to: .other) }
        check(held.starts == 1 && found.phase == .found, "a possible ring is held")
        let (unknown, _, frozen) = play([Script(stop: "owner", input: 2, runs: [pauseUnseen])]) { leave($0, to: .other) }
        check(unknown.starts == 1 && frozen.end?.code == "inputUnknown", "an input that may still be on its way stops")
        // 8. A run without its end.
        let (open, _, cut) = play([Script(stop: "owner", input: 3, runs: [unfinished([("checkpoint", pauseUnseen)])])]) { leave($0, to: .other) }
        check(open.starts == 1 && cut.end?.code == "leftGame" && cut.returns == nil, "a run that never wrote its end is not gone back for")
        // The rule itself.
        let facts = NG2LoopRunFacts(runID: "r", index: 0, terminal: pauseUnseen)
        check(facts.pauseUnseen && !NG2LoopRunFacts(runID: "r", index: 0, terminal: seen).pauseUnseen, "the fact")
        for run in [seenThenLeft, leftBeforeRestart, pausedAtTheEnd, withoutTheMark] {
            check(!NG2LoopRunFacts(runID: "r", index: 0, terminal: run).pauseUnseen, "a pause that was seen, or is not said unseen, is not unseen")
        }
        for front in [NG2LoopFront.game, .loopCtrl, .home, .other, .unknown] {
            for again in [false, true] {
                check(NG2LoopPolicy.returns(last: facts, front: front, again: again) == (front == .other && !again), "the rule for \(front) \(again)")
                check(!NG2LoopPolicy.returns(last: NG2LoopRunFacts(runID: "r", index: 0, terminal: seen), front: front, again: again), "never after a seen pause")
                check(!NG2LoopPolicy.returns(last: nil, front: front, again: again), "never without a run")
            }
        }
        // The loop asks what is in front only when the game is not.
        let (quiet, _, _) = play([Script(stop: "escrow_quota", runs: [negative]), locked])
        check(quiet.starts == 2 && quiet.frontAsked == 0, "nothing is asked while the game is in front")
    }),
    ("other_stops", {
        for (payload, code) in [(terminal(4, "locked"), "locked"), (terminal(5, "owner_paused"), "paused"), (terminal(11, "unknown_input"), "inputUnknown")] {
            let (port, _, state) = play([Script(stop: "unknown", runs: [payload])])
            check(state.end?.code == code && port.starts == 1 && port.notices.count == 1, "\(code): \(String(describing: state.end))")
        }
        let (_, _, frozen) = play([Script(stop: "unknown", frozen: true, runs: [unread])])
        check(frozen.end?.code == "inputUnknown" && frozen.end?.relaunch == true, "an unknown input is never followed by another")
        // Being sent (2), not known (4) and a value nobody defined (7).  A tap
        // that was sent and answered (3) is a_finished_tap_goes_on.
        // A status that does not say (nil) is read as "not known" too.
        for input in [2, 4, 7, nil] as [Int?] {
            let (port, _, unknown) = play([Script(stop: "unknown", input: input, runs: [unread])])
            check(unknown.end?.code == "inputUnknown" && unknown.end?.relaunch == true && port.starts == 1,
                  "input state \(String(describing: input))")
        }
    }),
    ("a_finished_tap_goes_on", {
        // TEST170, e34a0a4e: the finger of the user moved the player, the run
        // gave the level up and its PAUSE was sent and answered, but the pause
        // screen never came (reason 6, not paused, input state 3).  The tap is
        // over; the next campaign reads the screen before it sends anything.
        let touched = terminal(6, "capture", restarts: 5, inputs: 0, paused: 0)
        let (port, store, state) = play([Script(stop: "unknown", input: 3, runs: [negative, touched]),
                                         Script(stop: "target", runs: [ring])])
        check(state.phase == .found && port.starts == 2, "goes on after a tap that was sent and answered: \(String(describing: state.end))")
        check(state.counts.unreadable == 1 && state.counts.shops == 2, "counted like every run that could not be read: \(state.counts)")
        let rows = store.runs().filter { $0.kind == .unreadable }
        check(rows.count == 1 && rows[0].whole && rows[0].picture != nil && rows[0].reasonName == "capture", "its reason and pictures are kept")
        check(port.notices.isEmpty, "nothing to tell")
        // The brake of every campaign that cannot restart: three in a row, and
        // LoopCtrl does not have to be opened again for it.
        let stuck = Script(stop: "unknown", input: 3, runs: [terminal(6, "capture", restarts: 0, inputs: 0, paused: 0)])
        let (second, _, after) = play([stuck, stuck, stuck])
        check(after.end?.code == "noProgress" && after.end?.relaunch == false && second.starts == 3 && second.notices.count == 1,
              "three campaigns that could not restart: \(String(describing: after.end))")
        // Why the run ended decides as before, in its own words.
        for (payload, code) in [(terminal(3, "foreground", paused: 0), "leftGame"), (terminal(4, "locked", paused: 0), "locked"),
                                (terminal(5, "owner_paused", paused: 0), "paused")] {
            let (port, _, state) = play([Script(stop: "unknown", input: 3, runs: [negative, payload])])
            check(state.end?.code == code && state.end?.relaunch == false && port.starts == 1, "\(code): \(String(describing: state.end))")
        }
        // A possible ring is never restarted away, whatever the last tap.
        let (held, _, found) = play([Script(stop: "unknown", input: 3,
                                           runs: [terminal(1, "goods", outcome: "candidate", goods: 2, paused: 0)])])
        check(found.phase == .found && held.starts == 1 && held.notices.count == 1, "held and told: \(found.phase)")
        // A tap nobody knows the end of still ends everything.
        let (cold, _, frozen) = play([Script(stop: "unknown", input: 3, frozen: true, runs: [touched])])
        check(frozen.end?.code == "inputUnknown" && frozen.end?.relaunch == true && cold.starts == 1, "a frozen screen")
        let (lost, _, unknown) = play([Script(stop: "unknown", input: 3, runs: [terminal(11, "unknown_input", paused: 0)])])
        check(unknown.end?.code == "inputUnknown" && unknown.end?.relaunch == true && lost.starts == 1, "reason 11")
        // The whole table: only "none", "never sent" and "sent and answered" are known ends.
        for value in -1...8 {
            check(NG2LoopPolicy.inputUnknown(state: value, frozen: false) == ![0, 1, 3].contains(value), "input state \(value)")
            check(NG2LoopPolicy.inputUnknown(state: value, frozen: true), "frozen with input state \(value)")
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
        // LoopCtrl was closed between the manifest of a saving during play and
        // its receipt: the answer stays the one with the picture of the shop.
        let (_, few, _) = play([Script(stop: "target", runs: [ring])]) { $0.leftOver = [old: negative]; $0.asked = [old] }
        check(few.runs()[0].runID == old && !few.runs()[0].whole && few.runs()[0].archive!.hasSuffix(".records.zip") && few.runs()[0].picture != nil,
              "not said to be whole: \(few.runs()[0])")
        let (_, all, _) = play([Script(stop: "target", runs: [ring])]) { $0.leftOver = [old: negative] }
        check(all.runs()[0].whole && all.runs()[0].archive!.hasSuffix("\(old).zip"), "with every picture it is")
        let (held, _, found) = play([]) { $0.leftOver = [old: ring] }
        check(held.log == ["published", "cleanup"] && found.phase == .found, "a ring left by an ended LoopCtrl is not restarted away: \(held.log)")
    }),
    ("a_find_outlasts_everything", {
        let old = String(repeating: "a", count: 32), other = String(repeating: "b", count: 32)
        let (stopped, _, first) = play([]) { port in port.leftOver = [old: ring]; port.onPublished = { _ in current?.requestStop() } }
        check(first.phase == .found && first.found?.runID == old && first.found?.picture != nil && stopped.starts == 0, "the stop came after the find")
        let (_, _, second) = play([]) { $0.leftOver = [old: ring, other: unread]; $0.damaged = [other] }
        check(second.phase == .found && second.found?.runID == old, "another run could not be collected")
        let busy = JSONRPCError(code: -32095, message: "draining", data: ["outcome": .string("definitive_not_started")])
        let (refused, _, third) = play([]) { port in
            port.refuse = Array(repeating: busy, count: 12); port.onRefused = { port.leftOver = [old: ring] }
        }
        check(third.phase == .found && refused.starts == 0, "found while the start was refused: \(refused.log)")
        let (late, _, sixth) = play([Script(stop: "target", runs: [ring])]) { $0.neverDrained = true }
        check(sixth.phase == .found && sixth.found?.target == true && late.notices.count == 1, "its workers never came back")
        let store = freshStore()
        let (failed, _, fourth) = play([Script(stop: "target", runs: [negative, ring])], store: store) { $0.corrupt = true }
        check(fourth.phase == .found && fourth.found?.target == true && failed.starts == 1 && failed.notices.count == 1 && !failed.log.contains("published"), "its records could not be collected")
        // Let go by the user: the same run is collected and not shown again.
        let (next, _, fifth) = play([Script(stop: "target", runs: [ring])], resume: true, store: store) { $0.leftOver = [fourth.found!.runID: ring] }
        check(next.starts == 1 && fifth.phase == .found && fifth.found?.runID != fourth.found?.runID, "goes on after 「見送って続ける」")
    }),
    ("a_run_without_its_end", {
        let old = String(repeating: "a", count: 32), hint = ["irregular": ["held_reason": "none"], "assessment_hint": ["outcome": "candidate"]] as [String: Any]
        for rows in [[("checkpoint", ring)], [("checkpoint", ring), ("checkpoint", unread)], [("checkpoint", terminal(0, "none", latched: true)), ("checkpoint", unread)],
                     [("irregular_checkpoint", hint)], [("irregular_checkpoint", ["irregular": ["held_reason": "candidate"]])],
                     [("checkpoint", negative), ("checkpoint", terminal(0, "none", assessed: "target"))]] as [[(String, [String: Any])]] {
            let (port, _, state) = play([]) { $0.leftOver = [old: unfinished(rows)] }
            check(state.phase == .found && port.starts == 0, "its checkpoints say that the ring may be there")
            check(state.found?.target == rows.contains { $0.1["cycle"].map { ($0 as! [String: Any])["outcome"] as! String == "target" } ?? false
                || (($0.1["assessment"] as? [String: Any])?["outcome"] as? String) == "target" }, "said as what it was called")
        }
        let (_, store, state) = play([Script(stop: "target", runs: [ring])]) { $0.leftOver = [old: unfinished([("checkpoint", negative)])] }
        check(state.phase == .found && store.runs()[0].kind == .interrupted, "a judged shop is passed")
        let (port, _, full) = play([Script(stop: "storage", runs: [negative, unfinished([])])])
        check(full.end?.code == "storage" && port.starts == 1, "nobody can say what the last shop had")
        let (_, _, held) = play([Script(stop: "storage", runs: [unfinished([("checkpoint", ring)])])])
        check(held.phase == .found, "the end could not be written, the find could")
        let (_, _, whole) = play([Script(stop: "storage", runs: [negative]), Script(stop: "target", runs: [ring])])
        check(whole.phase == .found && whole.counts.campaigns == 2, "the run has its end: goes on")
    }),
    ("receipt_takes_a_moment", {
        let (port, _, state) = play([Script(stop: "escrow_quota", runs: [negative, negative]), Script(stop: "target", runs: [ring])]) { $0.receiptLooks = 8 }
        check(state.phase == .found && port.collected.count == 3, "waits for the receipt, does not fetch the run again")
        let (_, _, never) = play([Script(stop: "unknown", runs: [unread])]) { $0.receiptLooks = .max; $0.neverPublished = true }
        check(never.end?.code == "records", "but not for ever")
    }),
    ("remote_pause", {
        let (port, _, state) = play([Script(stop: "owner", runs: [unread])]) { port in port.onPlay = { port.pause = true } }
        check(state.end?.code == "paused" && port.starts == 1 && state.elapsed < 30, "says so at once: \(String(describing: state.end))")
        let (before, _, idle) = play([]) { $0.pause = true }
        check(idle.end?.code == "paused" && before.starts == 0, "nothing is started")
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
    ("cleanup_is_written_down", {
        // TEST173: where the space goes is found from the device's own
        // numbers: the free space before and after each cleaning, and what
        // the native side said it removed and kept.
        let (_, _, state) = play([Script(runs: [negative]), Script(stop: "target", runs: [ring])]) {
            $0.free = [5_000_000_000, 4_960_000_000, 4_950_000_000, 4_915_000_000]
            $0.retentionAnswer = ["phase": .string("done"), "reason": .string("none"), "retired_runs": .int(2),
                "retired_directories": .int(2), "retired_bytes": .int(74_857_187), "preserved_runs": .int(1),
                "preserved_unpublished": .int(0), "preserved_unknown": .int(1)]
        }
        let pauses = state.pauses ?? []
        check(pauses.count == 2, "one record for each campaign: \(pauses.count)")
        check(pauses.first?.freeBefore == 5_000_000_000 && pauses.first?.freeAfter == 4_960_000_000
              && pauses.last?.freeBefore == 4_950_000_000 && pauses.last?.freeAfter == 4_915_000_000,
              "the free space around each cleaning: \(pauses.map { [$0.freeBefore, $0.freeAfter] })")
        let told = pauses.first?.retention
        check(told?.state == "completed" && told?.phase == "done" && told?.reason == "none" && told?.asks == 3,
              "the last word of the cleaning and how often it was asked: \(String(describing: told))")
        check(told?.retiredRuns == 2 && told?.retiredDirectories == 2 && told?.retiredBytes == 74_857_187
              && told?.preservedRuns == 1 && told?.preservedUnpublished == 0 && told?.preservedUnknown == 1,
              "what it removed and what it kept: \(String(describing: told))")
        let (_, _, given) = play([Script(runs: [negative]), Script(stop: "target", runs: [ring])]) { $0.retentionStates = ["blocked"] }
        check(given.pauses?.first?.retention?.state == "blocked" && given.pauses?.first?.retention?.asks == 41
              && given.pauses?.first?.freeBefore == nil,
              "a cleaning that was given up is written down as it ended: \(String(describing: given.pauses?.first?.retention))")
    }),
    ("usage_counts_folders", {
        // TEST173: folder names, counts and sizes of LoopCtrl's own container.
        let home = URL(fileURLWithPath: CommandLine.arguments[1]).appendingPathComponent(caseName)
        try? FileManager.default.removeItem(at: home)
        func put(_ path: String, _ bytes: Int) {
            let url = home.appendingPathComponent(path)
            try! FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            try! Data(repeating: 7, count: bytes).write(to: url)
        }
        put("Documents/a.txt", 10)
        put("Library/Application Support/NGG2RetentionHeld/op1/run1/payload/frame-1.rgba", 3000)
        put("Library/Application Support/NGG2RetentionHeld/op1/run1/payload/frame-2.rgba", 3000)
        put("Library/Application Support/NGG2RetentionHeld/op2/run2/payload/png-1.png", 500)
        put("Library/Application Support/NecroLoop/archives/x.zip", 700)
        put("Library/Application Support/pairing.secret", 40)
        put("Library/Caches/c/d.bin", 20)
        put("tmp/t.part", 5)
        try! FileManager.default.createSymbolicLink(atPath: home.appendingPathComponent("tmp/link").path, withDestinationPath: "/")
        let usage = NG2LoopUsage.measure(home: home, free: 123, at: 1_798_000_000)
        check(usage.schema == "necro-loop-storage-v1" && usage.at == 1_798_000_000 && usage.free == 123 && usage.complete, "what it is and when")
        check(usage.files == 8 && usage.bytes == 7275 && usage.unread == 0, "every file once, no link followed: \(usage.files) \(usage.bytes)")
        let paths = usage.folders.map { $0.path }
        check(paths == ["Library/Application Support/NGG2RetentionHeld", "Library/Application Support/NecroLoop",
                        "Library/Application Support", "Library/Caches", "Documents", "tmp"],
              "at most three names deep, the largest first: \(paths)")
        let held = usage.folders[0]
        check(held.files == 3 && held.bytes == 6500 && held.entries == 2 && held.directories == 6, "the folder that takes most: \(held)")
        check(held.kinds == ["rgba": NG2LoopUsage.Kind(files: 2, bytes: 6000), "png": NG2LoopUsage.Kind(files: 1, bytes: 500)], "by kind: \(held.kinds)")
        func taken(_ paths: [String]) -> Int64 {     // asked of the disk by itself
            paths.reduce(0) { sum, path in
                var info = stat()
                precondition(lstat(home.appendingPathComponent(path).path, &info) == 0)
                return sum + Int64(info.st_blocks) * 512
            }
        }
        let aside = "Library/Application Support/NGG2RetentionHeld/"
        let kept = taken([aside + "op1/run1/payload/frame-1.rgba", aside + "op1/run1/payload/frame-2.rgba", aside + "op2/run2/payload/png-1.png"])
        check(kept > 0 && held.allocated == kept, "what they take on the disk: \(held.allocated) \(kept)")
        check(usage.allocated == kept + taken(["Documents/a.txt", "Library/Application Support/NecroLoop/archives/x.zip",
            "Library/Application Support/pairing.secret", "Library/Caches/c/d.bin", "tmp/t.part"]), "and all together: \(usage.allocated)")
        let support = usage.folders[2]
        check(support.files == 1 && support.bytes == 40 && support.entries == 3 && support.kinds == ["other": NG2LoopUsage.Kind(files: 1, bytes: 40)],
              "files directly in a folder that has measured folders: \(support)")
        check(usage.folders[5].files == 1 && usage.folders[5].entries == 2 && usage.folders[5].bytes == 5 && usage.folders[5].kinds["part"]?.files == 1,
              "a link is counted as an entry of no size: \(usage.folders[5])")
        let text = String(decoding: try! JSONEncoder().encode(usage), as: UTF8.self)
        for name in ["pairing", "secret", "frame-", "a.txt", "run1", "op1", "x.zip", "payload"] {
            check(!text.contains(name), "no file's name and no name below the third folder: \(name)")
        }
        let cut = NG2LoopUsage.measure(home: home, free: nil, at: 0, limit: 3)
        check(!cut.complete && cut.free == nil, "says when it stopped at its limit")
        let none = NG2LoopUsage.measure(home: home.appendingPathComponent("missing"), free: nil, at: 0)
        check(none.unread == 1 && none.folders.isEmpty && none.bytes == 0, "says that a folder could not be looked at: \(none)")
        var asked = 0
        let halted = NG2LoopUsage.measure(home: home, free: nil, at: 0, stop: { asked += 1; return asked > 2 })
        check(!halted.complete && halted.files < 8 && asked == 3, "ends when it is told to: \(asked) \(halted.files)")
    }),
    ("share_tells_storage", {
        // TEST173: the measured folders go with the recordings.
        let store = freshStore()
        _ = play([Script(stop: "target", runs: [ring])], store: store)
        let home = storeRoot.deletingLastPathComponent().appendingPathComponent(caseName + "-home")
        try? FileManager.default.removeItem(at: home)
        try! FileManager.default.createDirectory(at: home.appendingPathComponent("Library/Caches/k"), withIntermediateDirectories: true)
        try! Data(repeating: 1, count: 321).write(to: home.appendingPathComponent("Library/Caches/k/v.bin"))
        let share = try! store.makeShare(now: Date(timeIntervalSince1970: 1_798_000_000), build: "5058", home: home, free: 4_200_000_000)
        let session = members(share.files.last!)
        guard let data = session["loop/storage.json"], let usage = try? JSONDecoder().decode(NG2LoopUsage.self, from: data) else {
            check(false, "the session file holds loop/storage.json: \(session.keys.sorted())"); return
        }
        check(usage.at == 1_798_000_000 && usage.free == 4_200_000_000 && usage.bytes == 321
              && usage.folders.map { $0.path } == ["Library/Caches"], "what was measured when it was sent: \(usage)")
        // The copies made for sending are not what fills the iPhone.
        let own = try! store.makeShare(now: Date(timeIntervalSince1970: 1_798_000_050), build: "5058", home: storeRoot)
        let mine = session2(own)
        check(own.files.count == 2 && mine?.folders.first { $0.path == "archives" }?.files == 1
              && mine?.folders.first { $0.path == "share" }?.files == 0, "measured before anything is copied: \(String(describing: mine?.folders))")
        func session2(_ share: NG2LoopStore.Share) -> NG2LoopUsage? {
            members(share.files.last!)["loop/storage.json"].flatMap { try? JSONDecoder().decode(NG2LoopUsage.self, from: $0) }
        }
        let plain = try! store.makeShare(now: Date(timeIntervalSince1970: 1_798_000_100), build: "5058")
        check(members(plain.files.last!)["loop/storage.json"] == nil, "nothing is measured when no container is named")
    }),
    ("notification_permission", {
        let (_, _, state) = play([]) { $0.permission = "denied" }
        check(state.end?.code == "notifications", "says what to change")
        let (_, _, later) = play([Script(stop: "target", runs: [ring])]) { $0.permission = "denied"; $0.permissionAfter = (101, "authorized") }
        check(later.phase == .found, "the first answer may be the last look")
        let (_, _, asked) = play([Script(stop: "target", runs: [ring])]) { $0.permission = "not_determined"; $0.permissionAfter = (130, "authorized") }
        check(asked.phase == .found, "waits for the answer")
        let (port, _, broken) = play([]) { $0.recovery = "failed" }
        check(broken.end?.code == "records" && port.now() < 110, "a storage that cannot be read is said at once: \(String(describing: broken.end)) \(port.now())")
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
    ("share_records_wait", {
        // TEST170: a recording that did not fit in the session file stays
        // unsent and is counted, as a whole run that did not fit is.
        let store = freshStore()
        _ = play([Script(stop: "escrow_quota", runs: Array(repeating: negative, count: 6)), Script(stop: "target", runs: [ring])], store: store)
        let plain = store.runs().filter { !$0.whole && $0.archive != nil }
        let large = plain.map { $0.bytes }.max() ?? 0, small = plain.map { $0.bytes }.min() ?? 0
        check(plain.count == 5 && small > 0 && small * 3 > large * 2, "five recordings without pictures, alike in size: \(plain.map { $0.bytes })")
        var limits = NG2LoopStore.Limits(); limits.shareSessionBytes = large * 2
        let tight = try! NG2LoopStore(root: store.root, limits: limits)
        let newest = Set(plain.suffix(2).map { $0.runID }), older = Set(plain.prefix(3).map { $0.runID })
        let share = try! tight.makeShare(build: "5055")
        check(share.left == 3 && newest.isSubset(of: Set(share.runIDs)) && older.isDisjoint(with: Set(share.runIDs)),
              "the newest two now, three wait: \(share.runIDs.count) \(share.left)")
        tight.markSent(share.runIDs)
        let next = try! tight.makeShare(build: "5055")
        check(!next.resent && next.runIDs.count == 2 && Set(next.runIDs).isSubset(of: older) && next.left == 1,
              "two of the rest the next time: \(next.runIDs.count) \(next.left)")
        tight.markSent(next.runIDs)
        let last = try! tight.makeShare(build: "5055")
        check(!last.resent && last.runIDs.count == 1 && older.contains(last.runIDs[0]) && last.left == 0, "then the last one: \(last.runIDs.count) \(last.left)")
        tight.markSent(last.runIDs)
        let again = try! tight.makeShare(build: "5055")
        check(again.resent && again.left == 0, "nothing new: sent again, nothing waits")
    }),
    ("share_ordinary_whole_waits", {
        // TEST170: one rule for everything that did not fit.  An ordinary run
        // kept with its pictures waits for the next sending as well.
        var limits = NG2LoopStore.Limits(); limits.shareWhole = 2
        let store = freshStore(limits)
        _ = play(Array(repeating: Script(stop: "escrow_quota", runs: [negative]), count: 4) + [Script(stop: "target", runs: [ring])], store: store)
        let whole = store.runs().filter { $0.whole && $0.archive != nil && !$0.notable }
        check(whole.count == 4 && store.runs().count == 5, "four ordinary runs with their pictures and the ring's: \(whole.count)")
        let share = try! store.makeShare(build: "5055")
        check(share.files.count == 3 && share.left == 3 && share.runIDs.count == 2, "the ring and the newest now, three wait: \(share.runIDs.count) \(share.left)")
        store.markSent(share.runIDs)
        let next = try! store.makeShare(build: "5055")
        check(!next.resent && next.files.count == 3 && next.runIDs.count == 2 && next.left == 1 && Set(next.runIDs).isDisjoint(with: Set(share.runIDs)),
              "two more the next time: \(next.runIDs.count) \(next.left)")
        store.markSent(next.runIDs)
        let last = try! store.makeShare(build: "5055")
        check(!last.resent && last.runIDs.count == 1 && last.left == 0, "then the last one: \(last.runIDs.count) \(last.left)")
    }),
    ("share_oversize_records_do_not_wait", {
        // Records that no session file could take are not waited for, so
        // the note to press again cannot stay for ever.
        let store = freshStore()
        _ = play([Script(stop: "escrow_quota", runs: Array(repeating: negative, count: 3)), Script(stop: "target", runs: [ring])], store: store)
        let plain = store.runs().filter { !$0.whole && $0.archive != nil }
        let small = plain.map { $0.bytes }.min() ?? 0
        check(plain.count == 2 && small > 1, "two recordings without pictures: \(plain.map { $0.bytes })")
        var limits = NG2LoopStore.Limits(); limits.shareSessionBytes = small - 1
        let tight = try! NG2LoopStore(root: store.root, limits: limits)
        let share = try! tight.makeShare(build: "5055")
        check(share.left == 0 && Set(plain.map { $0.runID }).isSubset(of: Set(share.runIDs)), "not waited for: \(share.left)")
        tight.markSent(share.runIDs)
        let again = try! tight.makeShare(build: "5055")
        check(again.resent && again.left == 0, "nothing is left to send")
    }),
    ("share_again_counts_nothing", {
        // TEST170: when nothing is new and the latest are sent again,
        // nothing waits, whatever the number of stored runs: pressing again
        // as the note asks comes to an end.
        var limits = NG2LoopStore.Limits(); limits.shareWhole = 2
        let store = freshStore(limits)
        _ = play(Array(repeating: Script(stop: "unknown", runs: [unread]), count: 4) + [Script(stop: "target", runs: [ring])], store: store)
        var presses = 0, left = -1
        for _ in 0..<6 where left != 0 {
            let share = try! store.makeShare(build: "5055")
            check(!share.resent && !share.runIDs.isEmpty, "something new at every press until all is sent")
            store.markSent(share.runIDs); presses += 1; left = share.left
        }
        check(presses == 3 && left == 0, "five whole runs, two at a time: \(presses) \(left)")
        let again = try! store.makeShare(build: "5055")
        check(again.resent && again.files.count == 3 && again.left == 0, "the newest again, nothing waits: \(again.left)")
    }),
    ("share_unreadable_file_waits", {
        // TEST170: a recording whose file could not be read or copied was not
        // put into the files, so it stays unsent and is counted, like one
        // that did not fit (it was counted as sent).  A file that is gone is
        // not waited for: no sending can take it.
        let store = freshStore()
        _ = play([Script(stop: "escrow_quota", runs: Array(repeating: negative, count: 4)), Script(stop: "target", runs: [ring])], store: store)
        let plain = store.runs().filter { !$0.whole && $0.archive != nil }
        let ordinary = store.runs().filter { $0.whole && $0.archive != nil && !$0.notable }
        check(plain.count == 3 && ordinary.count == 1 && store.runs().count == 5,
              "three recordings without pictures, one ordinary run with its pictures, the ring's: \(plain.count) \(ordinary.count)")
        let locked = [ordinary[0], plain[0]], gone = plain[1], fine = plain[2]
        for row in locked { fileMode(store, row, 0) }
        check(locked.allSatisfy { (try? Data(contentsOf: store.archiveURL($0.archive!))) == nil }, "the two files cannot be read in this test")
        try! FileManager.default.removeItem(at: store.archiveURL(gone.archive!))
        let share = try! store.makeShare(build: "5055")
        let now = Set(share.runIDs), waiting = Set(locked.map { $0.runID })
        check(share.left == 2 && waiting.isDisjoint(with: now) && now.contains(fine.runID) && now.contains(gone.runID) && share.files.count == 2,
              "the two unreadable wait and are counted, the gone one is not waited for: \(share.left) \(share.runIDs.count) \(share.files.count)")
        store.markSent(share.runIDs)
        for row in locked { fileMode(store, row, 0o644) }
        let next = try! store.makeShare(build: "5055")
        check(!next.resent && Set(next.runIDs) == waiting && next.left == 0 && next.files.count == 2,
              "once they can be read, the next sending takes both: \(next.runIDs.count) \(next.left) \(next.files.count)")
        store.markSent(next.runIDs)
        let again = try! store.makeShare(build: "5055")
        check(again.resent && again.left == 0, "nothing new: sent again, nothing waits")
    }),
    ("share_unreadable_for_good_ends", {
        // TEST170: a file that can never be read must not keep the note for
        // ever, nor keep the latest from being sent again.  A sending that
        // could take no recording ends the waiting: the next one would take
        // nothing either.
        let store = freshStore()
        _ = play([Script(stop: "escrow_quota", runs: Array(repeating: negative, count: 4)), Script(stop: "target", runs: [ring])], store: store)
        let plain = store.runs().filter { !$0.whole && $0.archive != nil }
        let ordinary = store.runs().filter { $0.whole && $0.archive != nil && !$0.notable }
        check(plain.count == 3 && ordinary.count == 1, "three recordings without pictures and one ordinary run with its pictures")
        let locked = [ordinary[0], plain[0]], waiting = Set(locked.map { $0.runID })
        for row in locked { fileMode(store, row, 0) }
        let first = try! store.makeShare(build: "5055")
        check(first.left == 2 && waiting.isDisjoint(with: Set(first.runIDs)), "the two unreadable wait while others are taken: \(first.left)")
        store.markSent(first.runIDs)
        let second = try! store.makeShare(build: "5055")
        check(!second.resent && second.left == 0 && Set(second.runIDs) == waiting && second.files.count == 1,
              "a sending that could take nothing ends the waiting: \(second.left) \(second.runIDs.count) \(second.files.count)")
        store.markSent(second.runIDs)
        let again = try! store.makeShare(build: "5055")
        check(again.resent && again.left == 0, "the latest can be sent again, nothing waits")
        for row in locked { fileMode(store, row, 0o644) }
    }),
    ("unsent_recordings_go_last", {
        // TEST170: old recordings go when the store is over its limits, and
        // the sending takes the newest first.  A recording that waits for the
        // next sending is therefore the oldest, and it went before the ones
        // that were already sent.  The limits stay; what was sent goes first.
        let store = freshStore()
        _ = play([Script(stop: "escrow_quota", runs: Array(repeating: negative, count: 6)), Script(stop: "target", runs: [ring])], store: store)
        let plain = store.runs().filter { !$0.whole && $0.archive != nil }
        let large = plain.map { $0.bytes }.max() ?? 0
        check(plain.count == 5 && large > 0, "five recordings without pictures: \(plain.map { $0.bytes })")
        var limits = NG2LoopStore.Limits(); limits.shareSessionBytes = large * 2
        let tight = try! NG2LoopStore(root: store.root, limits: limits)
        let share = try! tight.makeShare(build: "5055")
        let older = Set(plain.prefix(3).map { $0.runID })
        check(share.left == 3 && older.isDisjoint(with: Set(share.runIDs)), "the newest two are sent, three wait: \(share.left)")
        tight.markSent(share.runIDs)
        limits.records = 3
        let small = try! NG2LoopStore(root: store.root, limits: limits)
        small.prune()
        let held = Set(small.runs().filter { !$0.whole && $0.archive != nil }.map { $0.runID })
        check(held == older, "room for three recordings: the three that wait stay, the two that were sent go: \(held.count) \(held.intersection(older).count)")
        // The same within the limit of all bytes: the ring's run, already
        // sent, goes before a recording that waits.
        let sentRing = small.runs().first { $0.notable && $0.archive != nil }!
        check(Set(share.runIDs).contains(sentRing.runID), "the ring's run was sent")
        limits.bytes = small.runs().filter { older.contains($0.runID) }.map { $0.bytes }.reduce(0, +) + sentRing.bytes - 1
        let full = try! NG2LoopStore(root: store.root, limits: limits)
        full.prune()
        let stored = Set(full.runs().filter { $0.archive != nil }.map { $0.runID })
        check(older.isSubset(of: stored) && !stored.contains(sentRing.runID),
              "no room for all: the three that wait stay, the ring's run that was sent goes: \(stored.intersection(older).count) \(stored.contains(sentRing.runID))")
        let next = try! full.makeShare(build: "5055")
        check(!next.resent && next.runIDs.count == 2 && Set(next.runIDs).isSubset(of: older) && next.left == 1,
              "and the next sending takes them: \(next.runIDs.count) \(next.left)")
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
        // Whatever the length and wherever the bytes lie: the definition, bit by bit.
        let bytes = (0..<300).map { UInt8(truncatingIfNeeded: $0 &* 37 &+ $0 / 7) }
        for from in 0..<9 {
            for count in Array(0..<40) + [255, 291] {
                var value: UInt32 = 0xffff_ffff
                for byte in bytes[from..<(from + count)] {
                    value ^= UInt32(byte)
                    for _ in 0..<8 { value = value & 1 == 1 ? 0xedb8_8320 ^ (value >> 1) : value >> 1 }
                }
                check(NG2LoopHash.crc32(Data(bytes)[from..<(from + count)]) == value ^ 0xffff_ffff, "CRC-32 of \(count) from \(from)")
            }
        }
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
    ("crack_pictures_stay_with_the_records", {
        // TEST170: an ordinary run that is not the last keeps, with its
        // records, the pictures its cracked-wall judgements were made on.
        let cracked = terminal(14, "limit", outcome: "negative", goods: 1, cracks: [1, 3])
        let (_, store, state) = play([Script(stop: "target", looks: 20, runs: [cracked, negative, ring])])
        let runs = store.runs()
        check(state.phase == .found && runs.map { $0.whole } == [false, false, true], "ordinary runs stay records: \(runs.map { $0.whole })")
        func pictures(_ run: NG2LoopRun) -> [String] {
            members(store.archiveURL(run.archive ?? "none")).keys.filter { $0.contains("/images/") }.map { String($0.suffix(18)) }.sorted()
        }
        check(pictures(runs[0]) == ["capture-000001.png", "capture-000003.png"], "the judged pictures are in the archive: \(pictures(runs[0]))")
        check(pictures(runs[1]).isEmpty, "a run without a cracked wall keeps no picture with its records: \(pictures(runs[1]))")
        check(runs[0].archive?.hasSuffix(".records.zip") == true && runs[0].picture != nil, "still the records of the run, its shop on the screen")
        let files = members(store.archiveURL(runs[0].archive ?? "none"))
        let journal = files.first { $0.key.hasSuffix("archive-journal.json") }
            .flatMap { (try? JSONSerialization.jsonObject(with: $0.value)) as? [String: Any] }
        let listed = (journal?["images"] as? [[String: Any]] ?? []).compactMap { $0["capture_id"] as? Int }.sorted()
        check(listed == [1, 3], "and are listed as the pictures it holds: \(listed)")
        let picture = files.first { $0.key.hasSuffix("images/capture-000003.png") }?.value
        check(picture == Data((0..<70_003).map { UInt8(truncatingIfNeeded: $0 &* 3) }), "byte for byte")
    }),
]

#if !canImport(CryptoKit)
NG2LoopHash.host = referenceSHA256
#endif
let wanted = Set(CommandLine.arguments.dropFirst(2))
for (name, body) in cases where wanted.isEmpty || wanted.contains(name) {
    caseName = name; body(); print("PASS \(name)")
}
