// TEST165: what the リセマラ screen knows and does.  It reads the state the
// loop writes (NG2LoopStore) and sends one word to the loop's door
// (NG2LoopBridge).  It never touches the game.
import Foundation
import SwiftUI
import UIKit

/// The app around the screen; the screenshots of the CI give another one.
@MainActor
protocol NG2LoopHost {
    /// The disk image is mounted, so the server can start in this app.
    var mounted: Bool { get }
    var freeBytes: Int64? { get }
    /// LoopCtrl's own container (TEST173); nil where there is none to measure.
    var home: URL? { get }
    var build: String { get }
    func serverAnswers() async -> Bool
    func startServer() throws
    /// start, resume, stop, state or game; nil while the loop's code is not loaded.
    func send(_ command: String) -> String?
}

enum NG2LoopWords {
    static func time(_ seconds: Double) -> String {
        let value = max(0, Int(seconds))
        if value < 60 { return "\(value)秒" }
        if value < 3600 { return "\(value / 60)分" }
        return "\(value / 3600)時間\(value % 3600 / 60)分"
    }
    /// The loop reserves up to 3.9 GB for the runs of one campaign.
    static func space(_ bytes: Int64?) -> (text: String, enough: Bool) {
        guard let bytes else { return ("不明", true) }
        if bytes >= 5_000_000_000 { return ("十分", true) }
        let amount = String(format: "%.1fGB", Double(bytes) / 1_000_000_000)
        return bytes >= 4_200_000_000 ? ("少なめ（\(amount)）", true) : ("不足（\(amount)・4.2GB以上必要）", false)
    }
    /// What LoopCtrl's own folders take (TEST173).
    static func used(_ bytes: Int64?) -> String {
        guard let bytes else { return "計測中" }
        if bytes < 1_000_000_000 { return "\(bytes / 1_000_000)MB" }
        return String(format: "%.1fGB", Double(bytes) / 1_000_000_000)
    }
}

@MainActor
final class NG2LoopModel: ObservableObject {
    enum Problem: Equatable {
        case setup                     // the disk image is not mounted
        case server(String)
        case storage
        var title: String {
            switch self {
            case .setup: return "先に準備が必要です"
            case .server: return "サーバーを始められませんでした"
            case .storage: return "記録の保存先を開けませんでした"
            }
        }
        var detail: String {
            switch self {
            case .setup: return "iPhoneを再起動した後などは、サーバーの準備（ディスクイメージのマウント）が要ります。"
            case .server(let why): return why
            case .storage: return "空き容量を確かめてから、もう一度「開始」を押してください。"
            }
        }
    }
    @Published private(set) var state: NG2LoopState?
    @Published private(set) var active = false
    @Published private(set) var starting = false
    @Published private(set) var stopping = false
    @Published private(set) var problem: Problem?
    @Published private(set) var serverRunning = false
    @Published private(set) var freeBytes: Int64?
    @Published private(set) var usedBytes: Int64?
    @Published private(set) var runs: [NG2LoopRun] = []
    @Published private(set) var unsent = 0
    @Published private(set) var preparingShare = false
    @Published var share: NG2LoopStore.Share?
    @Published private(set) var shareNote = ""

    let host: NG2LoopHost
    let store: NG2LoopStore?
    private var watching: Task<Void, Never>?
    private var measuring: Task<NG2LoopUsage, Never>?

    init(host: NG2LoopHost, store: NG2LoopStore? = try? NG2LoopStore.standard()) {
        self.host = host; self.store = store
        refresh(); reloadRuns()
    }

    /// The loop's last word, unless it ended without one.
    var interrupted: Bool { state?.active == true && !active && !starting && found == nil }
    /// Written the moment it was known, so it also stands when the loop ended without a last word.
    var found: NG2LoopState.Found? { active || starting ? nil : state?.found }

    // MARK: While the screen is visible

    /// Only while it is in front: the game must not share the CPU with it.
    func watch(_ visible: Bool) {
        watching?.cancel(); watching = nil
        guard visible else { return }
        measure()
        watching = Task { [weak self] in
            var turn = 0
            while !Task.isCancelled {
                guard let self else { return }
                self.refresh()
                if turn % 6 == 0 {
                    self.freeBytes = self.host.freeBytes
                    self.serverRunning = await self.host.serverAnswers()
                }
                turn += 1
                try? await Task.sleep(nanoseconds: 500_000_000)
            }
        }
    }
    private func refresh() {
        let was = active
        active = host.send("state") == "active"
        if !active { stopping = false }
        let next = store?.loadState()
        if next != state { state = next }
        if was && !active { reloadRuns(); measure() }
    }
    /// What LoopCtrl's folders take, counted behind the screen.  Never while
    /// the loop runs: the game must not share the disk with it, so `start`
    /// ends a count that is still going on.
    private func measure() {
        guard measuring == nil, !active, !starting, let home = host.home else { return }
        let task = Task.detached(priority: .utility) {
            NG2LoopUsage.measure(home: home, free: nil, at: 0, stop: { Task.isCancelled })
        }
        measuring = task
        Task {
            let usage = await task.value
            measuring = nil
            if !task.isCancelled { usedBytes = usage.bytes }
        }
    }
    func reloadRuns() {
        guard let store else { return }
        runs = store.runs().reversed()
        let sent = store.sent()
        unsent = runs.filter { !sent.contains($0.runID) }.count
    }
    func picture(_ name: String?) -> URL? { name.flatMap { store?.pictureURL($0) } }

    // MARK: The buttons

    func start(resume: Bool = false) {
        guard !starting, !active, resume || found == nil else { return }
        starting = true; problem = nil; shareNote = ""
        measuring?.cancel()
        Task {
            await begin(resume: resume)
            starting = false; refresh(); measure()   // when nothing was started
        }
    }
    private func begin(resume: Bool) async {
        var ready = await host.serverAnswers()
        if !ready || host.send("state") == nil {
            guard host.mounted else { problem = .setup; return }
            do { try host.startServer() } catch { problem = .server(error.localizedDescription); return }
            // iOS may ask for the passcode here.
            for _ in 0..<240 {
                try? await Task.sleep(nanoseconds: 500_000_000)
                ready = await host.serverAnswers()
                if ready && host.send("state") != nil { break }
            }
        }
        serverRunning = ready
        guard ready else {
            problem = .server("LoopCtrlを完全に終了して開き直してから、もう一度「開始」を押してください。"); return
        }
        switch host.send(resume ? "resume" : "start") {
        case "active": active = true
        case "storage": problem = .storage
        default: problem = .server("LoopCtrlを完全に終了して開き直してから、もう一度「開始」を押してください。")
        }
    }
    func stop() { stopping = true; _ = host.send("stop") }
    func openGame() { _ = host.send("game") }

    // MARK: Sending the recordings

    func prepareShare() {
        guard let store, !preparingShare else { return }
        preparingShare = true; shareNote = ""
        let build = host.build, home = host.home, free = host.freeBytes
        Task {
            let result = await Task.detached(priority: .userInitiated) { try? store.makeShare(build: build, home: home, free: free) }.value
            preparingShare = false
            if let result { share = result } else { shareNote = "記録をまとめられませんでした。空き容量を確かめて、もう一度押してください。" }
        }
    }
    func finishShare(_ value: NG2LoopStore.Share, completed: Bool) {
        share = nil
        guard completed else { return }
        store?.markSent(value.runIDs); reloadRuns()
        shareNote = value.left > 0 ? "一度に送りきれなかったため、あと\(value.left)回分が残っています。もう一度「記録を送る」を押してください。" : "送りました。"
    }
}

#if LOOPCTRL_ALL_IN_ONE
/// The LoopCtrl app itself.
struct NG2LoopAppHost: NG2LoopHost {
    var mounted: Bool { InProcessRunner.bootstrapped || DeveloperDiskImage.status().isMounted }
    var freeBytes: Int64? {
        let values = try? FileManager.default.attributesOfFileSystem(forPath: NSHomeDirectory())
        return (values?[.systemFreeSize] as? NSNumber)?.int64Value
    }
    var home: URL? { URL(fileURLWithPath: NSHomeDirectory()) }
    var build: String { Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "" }
    func serverAnswers() async -> Bool {
        guard let url = URL(string: "http://127.0.0.1:\(ServerPort.stored)/schema") else { return false }
        var request = URLRequest(url: url)
        request.timeoutInterval = 2; request.cachePolicy = .reloadIgnoringLocalCacheData
        guard let (_, response) = try? await URLSession.shared.data(for: request) else { return false }
        return (response as? HTTPURLResponse)?.statusCode == 200
    }
    func startServer() throws { try InProcessRunner.start() }
    /// The app does not link the test bundle: the class is reached by name.
    func send(_ command: String) -> String? {
        guard let bridge = NSClassFromString("NG2LoopBridge") as? NSObject.Type else { return nil }
        let selector = NSSelectorFromString("send:")
        guard bridge.responds(to: selector) else { return nil }
        return bridge.perform(selector, with: command as NSString)?.takeUnretainedValue() as? String
    }
}
#endif
