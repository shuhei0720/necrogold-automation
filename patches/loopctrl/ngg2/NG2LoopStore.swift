// TEST165: what the one-tap loop writes down, and the files it sends.
//
// The loop runs in the test bundle and the リセマラ screen in the app: one
// process and one container, two Swift modules.  This file is compiled into
// both.  The loop (NG2LoopDriver) is the only writer of the state, the run
// list, the archives and the pictures; the screen is the only writer of the
// list of runs it has sent and of the folder it shares.  Nothing here gives a
// game input or reads the game.
import Foundation
#if canImport(CryptoKit)
import CryptoKit
#endif

enum NG2LoopHash {
    #if canImport(CryptoKit)
    static func sha256(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
    /// A run's file can hold its whole trace: it is read a piece at a time.
    static func sha256(file: URL) throws -> (bytes: Int, digest: String) {
        let handle = try FileHandle(forReadingFrom: file)
        defer { try? handle.close() }
        var hash = SHA256(), count = 0
        while let piece = try handle.read(upToCount: 1024 * 1024), !piece.isEmpty { hash.update(data: piece); count += piece.count }
        return (count, hash.finalize().map { String(format: "%02x", $0) }.joined())
    }
    #else
    // The host tests set it: Linux has no CryptoKit.
    static var host: (Data) -> String = { _ in fatalError("NG2LoopHash.host is not set") }
    static func sha256(_ data: Data) -> String { host(data) }
    static func sha256(file: URL) throws -> (bytes: Int, digest: String) {
        let data = try Data(contentsOf: file); return (data.count, host(data))
    }
    #endif
    static func crc32(_ data: Data) -> UInt32 {
        var value: UInt32 = 0xffff_ffff
        data.withUnsafeBytes { (raw: UnsafeRawBufferPointer) in
            tables.withUnsafeBufferPointer { t in
                // Eight bytes at a time: a run holds tens of megabytes.
                var at = 0
                while at + 8 <= raw.count {
                    let low = UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: at, as: UInt32.self)) ^ value
                    let high = UInt32(littleEndian: raw.loadUnaligned(fromByteOffset: at + 4, as: UInt32.self))
                    value = t[1792 + Int(low & 0xff)] ^ t[1536 + Int(low >> 8 & 0xff)]
                    value ^= t[1280 + Int(low >> 16 & 0xff)] ^ t[1024 + Int(low >> 24)]
                    value ^= t[768 + Int(high & 0xff)] ^ t[512 + Int(high >> 8 & 0xff)]
                    value ^= t[256 + Int(high >> 16 & 0xff)] ^ t[Int(high >> 24)]
                    at += 8
                }
                while at < raw.count { value = t[Int((value ^ UInt32(raw[at])) & 0xff)] ^ (value >> 8); at += 1 }
            }
        }
        return value ^ 0xffff_ffff
    }
    /// Table k says what a byte does k places before the end.
    private static let tables: [UInt32] = {
        var all: [UInt32] = []
        for index in 0..<256 {
            var value = UInt32(index)
            for _ in 0..<8 { value = value & 1 == 1 ? 0xedb8_8320 ^ (value >> 1) : value >> 1 }
            all.append(value)
        }
        for at in 256..<2048 {
            let last = all[at - 256]
            all.append(all[Int(last & 0xff)] ^ (last >> 8))
        }
        return all
    }()
}

/// An uncompressed ZIP written front to back.  The pictures are PNG and the
/// trace parts are compressed already, so storing costs a few percent.
final class NG2LoopZip {
    enum Failure: Error { case create, write, size, name }
    private let handle: FileHandle
    private var directory = Data()
    private var count = 0
    private var offset = 0
    private var names = Set<String>()
    init(_ url: URL) throws {
        guard FileManager.default.createFile(atPath: url.path, contents: nil),
              let opened = try? FileHandle(forWritingTo: url) else { throw Failure.create }
        handle = opened
    }
    /// Little-endian fields, as (value, bytes).
    private static func fields(_ rows: [(Int, Int)]) -> Data {
        var data = Data()
        for (value, bytes) in rows { for index in 0..<bytes { data.append(UInt8((value >> (8 * index)) & 0xff)) } }
        return data
    }
    func add(_ name: String, _ data: Data) throws {
        let path = Data(name.utf8)
        guard !name.isEmpty, path.count < 0xffff, !name.hasPrefix("/"), !name.contains(".."),
              names.insert(name).inserted else { throw Failure.name }
        guard offset + data.count + path.count < 0x7fff_ffff, count < 0xfffe else { throw Failure.size }
        // version, flags, method (stored), time, date (1980-01-01), CRC, sizes, name length, extra length
        let crc = Int(NG2LoopHash.crc32(data))
        let common = Self.fields([(20, 2), (0, 2), (0, 2), (0, 2), (0x21, 2), (crc, 4), (data.count, 4), (data.count, 4),
                                  (path.count, 2), (0, 2)])
        var local = Self.fields([(0x0403_4b50, 4)])
        local += common; local += path
        do { try handle.write(contentsOf: local); try handle.write(contentsOf: data) } catch { throw Failure.write }
        // version made by, the fields above, comment length, disk, attributes, offset of the local header
        directory += Self.fields([(0x0201_4b50, 4), (20, 2)])
        directory += common
        directory += Self.fields([(0, 2), (0, 2), (0, 2), (0, 4), (offset, 4)])
        directory += path
        offset += local.count + data.count; count += 1
    }
    func close() throws {
        let end = Self.fields([(0x0605_4b50, 4), (0, 2), (0, 2), (count, 2), (count, 2), (directory.count, 4), (offset, 4), (0, 2)])
        do { try handle.write(contentsOf: directory + end); try handle.synchronize(); try handle.close() }
        catch { throw Failure.write }
    }
}

struct NG2LoopCounts: Codable, Equatable {
    var shops = 0        // shops whose three goods were judged (the ring was not there, or was found)
    var restarts = 0
    var unreadable = 0   // the picture could not be read: restarted and went on
    var undecided = 0    // a shop was reached but its goods could not be judged: restarted and went on
    var campaigns = 0
    var runs = 0
}

/// What the screen shows.  Written whole at every change of phase.
struct NG2LoopState: Codable, Equatable {
    static let schema = "necro-loop-state-v1"
    enum Phase: String, Codable { case preparing, playing, collecting, found, finished }
    struct Found: Codable, Equatable {
        var runID: String
        var target: Bool     // the ring itself; false: something that may be it
        var picture: String?
    }
    struct End: Codable, Equatable {
        var code: String
        var title: String
        var detail: String
        var relaunch: Bool   // LoopCtrl has to be quit and opened again
    }
    /// How long the game waited between two campaigns, in monotonic seconds.
    struct Pause: Codable, Equatable {
        var campaign: String
        var ended: Double, drained: Double
        var collected = 0.0, cleaned = 0.0
        /// TEST173: the free space of the iPhone before and after the cleaning,
        /// and what the native side said it removed and kept.
        var freeBefore: Int64?, freeAfter: Int64?
        var retention: Retention?
    }
    /// The last answer of the native cleaning, as numbers and its three words.
    struct Retention: Codable, Equatable {
        var state = "none", phase = "", reason = ""
        var asks = 0
        var retiredRuns = 0, retiredDirectories = 0
        var retiredBytes: Int64 = 0
        var preservedRuns = 0, preservedUnpublished = 0, preservedUnknown = 0
    }
    var schema = NG2LoopState.schema
    var session: String
    var phase: Phase
    var startedAt: Double
    var elapsed: Double = 0
    var counts = NG2LoopCounts()
    var note = ""
    var end: End?
    var found: Found?
    var build = ""
    var pauses: [Pause]?     // the latest ones
    /// TEST171: a campaign that began by opening the game again over another app.
    struct Return: Codable, Equatable {
        var campaign: String
        var at: Double       // seconds since 1970
    }
    var returns: [Return]?   // the latest ones
    var active: Bool { phase != .found && phase != .finished }
}

/// TEST173: how much of the iPhone LoopCtrl's own folders take.  Names of
/// folders, counts and sizes only: no file is opened and no file's name is kept.
struct NG2LoopUsage: Codable, Equatable {
    static let schema = "necro-loop-storage-v1"
    struct Kind: Codable, Equatable {
        var files = 0
        var bytes: Int64 = 0
    }
    struct Folder: Codable, Equatable {
        var path: String                  // from the container: at most three folder names
        var entries = 0                   // what lies directly in it
        var directories = 0               // folders below it, at any depth
        var files = 0                     // files in it, at any depth
        var bytes: Int64 = 0              // their lengths
        var allocated: Int64 = 0          // what they take on the disk
        var kinds: [String: Kind] = [:]   // by the end of the name, of a fixed list
    }
    var schema = NG2LoopUsage.schema
    var at: Double                        // seconds since 1970
    var free: Int64?                      // of the iPhone
    var files = 0
    var bytes: Int64 = 0
    var allocated: Int64 = 0
    var complete = true                   // false: it stopped before the end (its limit, or it was told to)
    var unread = 0                        // folders and names that could not be looked at
    var folders: [Folder] = []            // the one that takes most first
    /// The ends of names that are told apart; every other one is "other".
    static let kinds: Set<String> = ["rgba", "png", "zip", "part", "json", "jsonl", "log", "tmp", "plist", "dmg"]

    /// Walks `home` without following a link.  A folder's row is named by at
    /// most its first three names below `Library/Application Support`, its
    /// first two below `Library`, its first one elsewhere.
    static func measure(home: URL, free: Int64?, at: Double, limit: Int = 500_000,
                        stop: () -> Bool = { false }) -> NG2LoopUsage {
        var usage = NG2LoopUsage(at: at, free: free), rows: [String: Folder] = [:], named = Set<String>(), seen = 0
        func depth(_ parts: [String]) -> Int {
            parts.first != "Library" ? 1 : (parts.count > 1 && parts[1] == "Application Support" ? 3 : 2)
        }
        func walk(_ path: String, _ parts: [String]) {
            guard usage.complete else { return }
            guard let names = try? FileManager.default.contentsOfDirectory(atPath: path) else { usage.unread += 1; return }
            let key = parts.prefix(depth(parts)).joined(separator: "/")
            if parts.count <= depth(parts), !parts.isEmpty { rows[key, default: Folder(path: key)].entries = names.count }
            if parts.count == depth(parts) { named.insert(key) }    // listed also when it is empty
            for name in names {
                seen += 1
                guard usage.complete, seen <= limit, !stop() else { usage.complete = false; return }
                let child = path + "/" + name
                var info = stat()
                guard lstat(child, &info) == 0 else { usage.unread += 1; continue }
                let kind = info.st_mode & S_IFMT
                if kind == S_IFDIR {
                    if parts.count >= depth(parts) { rows[key, default: Folder(path: key)].directories += 1 }
                    walk(child, parts + [name])
                } else if kind == S_IFREG {
                    let row = parts.isEmpty ? "." : key
                    let size = Int64(info.st_size), taken = Int64(info.st_blocks) * 512
                    let end = URL(fileURLWithPath: name).pathExtension.lowercased()
                    let label = kinds.contains(end) ? end : "other"
                    var folder = rows[row, default: Folder(path: row)]
                    folder.files += 1; folder.bytes += size; folder.allocated += taken
                    folder.kinds[label, default: Kind()].files += 1; folder.kinds[label, default: Kind()].bytes += size
                    rows[row] = folder
                    usage.files += 1; usage.bytes += size; usage.allocated += taken
                }
            }
        }
        walk(home.path, [])
        usage.folders = rows.values.filter { $0.files > 0 || named.contains($0.path) }
            .sorted { $0.bytes != $1.bytes ? $0.bytes > $1.bytes : $0.path < $1.path }
        return usage
    }
}

struct NG2LoopRun: Codable, Equatable {
    enum Kind: String, Codable {
        case confirmed    // a shop's goods were judged, the ring was not there
        case unreadable, undecided
        case target, candidate
        case interrupted  // left by a LoopCtrl that ended in the middle
        case ended        // stopped by the user, or ended before a shop
    }
    var runID: String
    var campaign: String
    var index: Int
    var session: String
    var at: Double
    var kind: Kind
    var reason: Int
    var reasonName: String
    var campaignReason: String
    var shops: Int
    var restarts: Int
    var moves: Int
    var outcome: String
    var picture: String?
    var archive: String?
    var whole: Bool       // with its pictures; false: the records only
    var bytes: Int
    var sha256: String
    // TEST166: when it was written down (monotonic seconds, the clock of the
    // run's own records), and whether the next run was played meanwhile.
    var savedFrom: Double?
    var savedTo: Double?
    var duringPlay: Bool?
    /// A run a person or a developer has to look at.
    var notable: Bool { kind != .confirmed && kind != .ended }

    /// Ends of a run that are a normal end or a budget (NG2Controller.h).
    static let boundaryReasons: Set<Int> = [0, 14, 15]
    /// What it ended on, in the words of the 「結果の一覧」.
    var words: String {
        switch kind {
        case .confirmed: return "商品を確認（のろいのゆびわなし）"
        case .target: return "のろいのゆびわを確認"
        case .candidate: return "のろいのゆびわかもしれない商品"
        case .undecided: return "商品を判定できずにやり直し"
        case .interrupted: return "途中で終わった回の記録"
        case .ended: return Self.boundaryReasons.contains(reason) ? "店に着く前に区切り" : "途中で終了"
        case .unreadable: break
        }
        switch reason {
        case 6, 7: return "画面を取れずにやり直し"
        case 8: return "ビートを読めずにやり直し"
        case 9: return "操作が間に合わずにやり直し"
        case 10: return "動いたか読めずにやり直し"
        case 12: return "道を決められずにやり直し"
        case 16: return "リスタートを確かめられずにやり直し"
        default: return "画面を読めずにやり直し"
        }
    }
}

final class NG2LoopStore {
    struct Limits {
        var notable = 40, ordinary = 5, records = 60, pictures = 120, lines = 4000
        var bytes = 1024 * 1024 * 1024
        var shareWhole = 18                       // one message of the Claude app takes 20 files
        var shareSessionBytes = 25 * 1024 * 1024
    }
    let root: URL
    let limits: Limits
    private let gate = NSLock()
    init(root: URL, limits: Limits = Limits()) throws {
        self.root = root; self.limits = limits
        for name in ["", "archives", "pictures"] {
            try FileManager.default.createDirectory(at: root.appendingPathComponent(name), withIntermediateDirectories: true)
        }
        #if !os(Linux)
        var directory = root
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        try? directory.setResourceValues(values)
        #endif
    }
    static func standard() throws -> NG2LoopStore {
        guard let support = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first else {
            throw CocoaError(.fileNoSuchFile)
        }
        return try NG2LoopStore(root: support.appendingPathComponent("NecroLoop"))
    }
    private var stateURL: URL { root.appendingPathComponent("state.json") }
    private var runsURL: URL { root.appendingPathComponent("runs.jsonl") }
    private var sentURL: URL { root.appendingPathComponent("sent.json") }
    func archiveURL(_ name: String) -> URL { root.appendingPathComponent("archives").appendingPathComponent(name) }
    func pictureURL(_ name: String) -> URL { root.appendingPathComponent("pictures").appendingPathComponent(name) }
    private static func encoder() -> JSONEncoder {
        let value = JSONEncoder(); value.outputFormatting = [.sortedKeys]; return value
    }

    func loadState() -> NG2LoopState? {
        guard let data = try? Data(contentsOf: stateURL),
              let value = try? JSONDecoder().decode(NG2LoopState.self, from: data),
              value.schema == NG2LoopState.schema else { return nil }
        return value
    }
    func save(_ state: NG2LoopState) {
        guard let data = try? Self.encoder().encode(state) else { return }
        try? data.write(to: stateURL, options: .atomic)
    }
    /// Oldest first.  A line cut by a crash is skipped.
    func runs() -> [NG2LoopRun] {
        gate.lock(); defer { gate.unlock() }
        return readRuns()
    }
    private func readRuns() -> [NG2LoopRun] {
        guard let data = try? Data(contentsOf: runsURL) else { return [] }
        let decoder = JSONDecoder()
        var order: [String] = [], rows: [String: NG2LoopRun] = [:]
        for line in data.split(separator: 0x0a) {
            guard let row = try? decoder.decode(NG2LoopRun.self, from: Data(line)) else { continue }
            if rows[row.runID] == nil { order.append(row.runID) }
            rows[row.runID] = row
        }
        return order.compactMap { rows[$0] }
    }
    private func write(_ rows: [NG2LoopRun]) throws {
        var data = Data()
        for row in rows { data += try Self.encoder().encode(row); data.append(0x0a) }
        try data.write(to: runsURL, options: .atomic)
    }
    func append(_ run: NG2LoopRun) throws {
        gate.lock(); defer { gate.unlock() }
        try write((readRuns().filter { $0.runID != run.runID } + [run]).suffix(limits.lines))
    }

    /// Old recordings go; every run keeps its line.  The newest notable runs
    /// are the last to go, because they are what a fix is made from, and a
    /// recording that was already sent goes before one that was not.
    func prune() {
        gate.lock(); defer { gate.unlock() }
        let rows = readRuns()
        let kept = Set(Self.retained(rows, limits: limits, sent: sent()).map { $0.runID })
        let archives = Set(rows.filter { kept.contains($0.runID) }.compactMap { $0.archive })
        let pictures = Set(rows.reversed().filter { $0.picture != nil }.prefix(limits.pictures).compactMap { $0.picture })
        for (folder, names) in [("archives", archives), ("pictures", pictures)] {
            let directory = root.appendingPathComponent(folder)
            for name in (try? FileManager.default.contentsOfDirectory(atPath: directory.path)) ?? [] where !names.contains(name) {
                try? FileManager.default.removeItem(at: directory.appendingPathComponent(name))
            }
        }
        let next = rows.map { row -> NG2LoopRun in
            var value = row
            if let name = value.archive, !archives.contains(name) { value.archive = nil }
            if let name = value.picture, !pictures.contains(name) { value.picture = nil }
            return value
        }
        if next != rows { try? write(next) }
    }
    static func retained(_ rows: [NG2LoopRun], limits: Limits, sent: Set<String> = []) -> [NG2LoopRun] {
        // TEST170: the sending takes the newest first, so what waits for the
        // next sending is the oldest.  Within the same limits (the count of
        // each kind, the bytes of all), what was not sent yet is kept before
        // what was; the newest first in each.
        let stored = rows.reversed().filter { $0.archive != nil }
        let held = stored.filter { !sent.contains($0.runID) } + stored.filter { sent.contains($0.runID) }
        let groups = [Array(held.filter { $0.notable }.prefix(limits.notable)),
                      Array(held.filter { !$0.notable && $0.whole }.prefix(limits.ordinary)),
                      Array(held.filter { !$0.notable && !$0.whole }.prefix(limits.records))]
        var bytes = 0
        var result: [NG2LoopRun] = []
        for waits in [true, false] {
            for group in groups {
                for row in group where sent.contains(row.runID) != waits && bytes + row.bytes <= limits.bytes {
                    bytes += row.bytes; result.append(row)
                }
            }
        }
        return result
    }

    // MARK: Sending

    func sent() -> Set<String> {
        guard let data = try? Data(contentsOf: sentURL),
              let ids = try? JSONDecoder().decode([String].self, from: data) else { return [] }
        return Set(ids)
    }
    func markSent(_ ids: [String]) {
        let known = Set(runs().map { $0.runID })
        let next = sent().union(ids).intersection(known).sorted()
        if let data = try? Self.encoder().encode(next) { try? data.write(to: sentURL, options: .atomic) }
    }
    struct Share {
        var files: [URL]
        var runIDs: [String]
        var left: Int       // recordings that did not fit in this one and wait for the next
        var resent: Bool    // nothing new: the latest recordings again
    }
    /// The recordings not sent yet, as the files tools/device_data.py takes:
    /// whole runs one by one, the rest in one session file.
    /// `home`: LoopCtrl's container; its folders are measured into the session file (TEST173).
    func makeShare(now: Date = Date(), build: String, home: URL? = nil, free: Int64? = nil) throws -> Share {
        let all = runs(), known = sent()
        var rows = all.filter { !known.contains($0.runID) }
        let resent = rows.isEmpty
        if resent { rows = Array(all.suffix(limits.lines)) }
        let folder = root.appendingPathComponent("share")
        try? FileManager.default.removeItem(at: folder)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        // Before anything is copied for the sending: the copies go again.
        let usage = home.map { NG2LoopUsage.measure(home: $0, free: free, at: now.timeIntervalSince1970) }
        // Notable runs first, newest first, then the newest ordinary whole runs.
        let whole = rows.reversed().filter { $0.whole && $0.archive != nil }
        let ordered = whole.filter { $0.notable } + whole.filter { !$0.notable }
        // TEST170: one rule for whatever was not put into the files, a whole
        // run or the records of one, because it did not fit or because its
        // file could not be read or copied: it stays unsent and is counted,
        // so that the next sending takes it.  Nothing waits when the latest
        // are sent again, and nothing waits for what no sending can take
        // (records larger than a whole session file, a file that is gone,
        // and whatever is left when a sending could take no recording at
        // all: the next one would take nothing either, the note to press
        // again would stay for ever and the latest could not be sent again).
        var files: [URL] = [], returned = Set<String>(), waiting = Set<String>()
        func wait(_ row: NG2LoopRun) {
            if !resent && FileManager.default.fileExists(atPath: archiveURL(row.archive!).path) { waiting.insert(row.runID) }
        }
        for row in ordered {
            guard files.count < limits.shareWhole else { wait(row); continue }
            let target = folder.appendingPathComponent(row.archive!)
            do { try FileManager.default.copyItem(at: archiveURL(row.archive!), to: target) } catch { wait(row); continue }
            files.append(target); returned.insert(row.runID)
        }
        let session = Self.stamp(now)
        let url = folder.appendingPathComponent("session-" + session + ".zip")
        let zip = try NG2LoopZip(url)
        var budget = limits.shareSessionBytes, records = Set<String>()
        for row in rows.reversed() where !row.whole && row.archive != nil {
            guard row.bytes <= budget else {
                if row.bytes <= limits.shareSessionBytes { wait(row) }
                continue
            }
            guard let data = try? Data(contentsOf: archiveURL(row.archive!)) else { wait(row); continue }
            try zip.add("runs/" + row.archive!, data); budget -= data.count; records.insert(row.runID)
        }
        if returned.isEmpty && records.isEmpty { waiting.removeAll() }
        if let data = try? Data(contentsOf: stateURL) { try zip.add("loop/state.json", data) }
        if let usage, let data = try? Self.encoder().encode(usage) { try zip.add("loop/storage.json", data) }
        try zip.add("session.json", try Self.sessionRecord(rows, session: session, build: build,
            closedBy: loadState()?.end?.code ?? "", whole: returned, records: records))
        try zip.close()
        return Share(files: files + [url], runIDs: rows.map { $0.runID }.filter { !waiting.contains($0) },
                     left: waiting.count, resent: resent)
    }
    static func stamp(_ date: Date) -> String {
        let format = DateFormatter()
        format.locale = Locale(identifier: "en_US_POSIX"); format.timeZone = TimeZone(secondsFromGMT: 0)
        format.dateFormat = "yyyyMMdd'T'HHmmss'Z'"
        return format.string(from: date)
    }
    private static func sessionRecord(_ rows: [NG2LoopRun], session: String, build: String, closedBy: String,
                                      whole: Set<String>, records: Set<String>) throws -> Data {
        var order: [String] = [], groups: [String: [NG2LoopRun]] = [:]
        for row in rows {
            if groups[row.campaign] == nil { order.append(row.campaign) }
            groups[row.campaign, default: []].append(row)
        }
        let campaigns: [[String: Any]] = order.map { id in
            let runs: [[String: Any]] = groups[id]!.map { row in
                var value: [String: Any] = ["run_id": row.runID, "index": row.index, "outcome": row.outcome, "controller_reason": row.reason,
                 "reason_name": row.reasonName, "restarts": row.restarts, "moves": row.moves, "shops": row.shops,
                 "kind": row.kind.rawValue, "session": row.session, "at": row.at, "archive_bytes": row.bytes,
                 "archive_sha256": row.sha256,
                 "returned": whole.contains(row.runID) ? "whole" : (records.contains(row.runID) ? "records" : "none")]
                if let from = row.savedFrom, let to = row.savedTo { value["saved"] = [from, to] }
                if let aside = row.duringPlay { value["saved_during_play"] = aside }
                return value
            }
            return ["campaign_id": id, "stop_reason": groups[id]!.last!.campaignReason, "runs": runs]
        }
        let value: [String: Any] = ["schema": "necrogold-field-session-v1", "session": session, "source": "loopctrl-app",
            "client": ["build": Int(build) ?? 0], "closed_by": closedBy, "executions": [["number": 1, "campaigns": campaigns]]]
        return try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
    }
}
