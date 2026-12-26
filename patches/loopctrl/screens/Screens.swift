// The リセマラ screen of the product, in the iOS simulator, with made-up
// numbers and drawn pictures: what check_screens.py photographs.  Not part of
// the app that is built for the iPhone.
import SwiftUI
import UIKit

@MainActor
private final class StillHost: NG2LoopHost {
    let scene: String
    init(_ scene: String) { self.scene = scene }
    var mounted: Bool { scene != "setup" }
    var freeBytes: Int64? { scene == "stopped" ? 2_300_000_000 : 21_000_000_000 }
    /// A made-up container, so that the row shows a number: one file that
    /// has a length and takes no room on the disk.
    var home: URL? {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("screens-home")
        let file = root.appendingPathComponent("Library/Application Support/NecroLoop/archives/sample.zip")
        if !FileManager.default.fileExists(atPath: file.path) {
            try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
            FileManager.default.createFile(atPath: file.path, contents: nil)
            truncate(file.path, 412_000_000)
        }
        return root
    }
    var build: String { "5050" }
    func serverAnswers() async -> Bool { !["first", "setup"].contains(scene) }
    func startServer() throws {}
    func send(_ command: String) -> String? { scene == "running" ? "active" : "idle" }
}

private func drawn(_ hue: CGFloat) -> Data {
    let size = CGSize(width: 896, height: 414), format = UIGraphicsImageRendererFormat()
    format.scale = 1
    return UIGraphicsImageRenderer(size: size, format: format).pngData { context in
        UIColor.black.setFill(); context.fill(CGRect(origin: .zero, size: size))
        for row in 0..<8 {
            for column in 0..<14 where (row * column + row) % 3 != 0 {
                UIColor(hue: hue, saturation: 0.55, brightness: 0.25 + CGFloat((row + column) % 4) * 0.12, alpha: 1).setFill()
                context.fill(CGRect(x: 170 + column * 40, y: 40 + row * 40, width: 38, height: 38))
            }
        }
    }
}

@MainActor
private func sample(_ scene: String) -> NG2LoopModel {
    let root = FileManager.default.temporaryDirectory.appendingPathComponent("screens-" + scene)
    try? FileManager.default.removeItem(at: root)
    let store = try! NG2LoopStore(root: root)
    let now = 1_798_100_000.0
    if scene != "first" && scene != "setup" {
        let kinds: [(NG2LoopRun.Kind, Int)] = [(.confirmed, 14), (.unreadable, 10), (.confirmed, 14), (.undecided, 1), (.confirmed, 14),
                                               (.unreadable, 9), (.ended, 14), (scene == "maybe" ? .candidate : .target, 1)]
        for (index, row) in kinds.enumerated() {
            let id = String(format: "%032x", 0x9fb2_9766 + index)
            try! drawn(CGFloat(index) / 8).write(to: store.pictureURL(id + ".png"))
            try! store.append(NG2LoopRun(runID: id, campaign: "c", index: index, session: "s", at: now + Double(index) * 240,
                kind: row.0, reason: row.1, reasonName: "", campaignReason: "", shops: 1, restarts: 12 + index, moves: 7 + index,
                outcome: "", picture: id + ".png", archive: nil, whole: false, bytes: 0, sha256: ""))
        }
    }
    var state = NG2LoopState(session: "s", phase: .finished, startedAt: now)
    state.elapsed = 47 * 60; state.counts = NG2LoopCounts(shops: 36, restarts: 418, unreadable: 2, undecided: 1, campaigns: 6, runs: 40)
    let last = store.runs().last
    switch scene {
    case "running": state.phase = .collecting; state.note = "記録をまとめています"; store.save(state)
    case "found", "maybe":
        state.phase = .found; state.found = NG2LoopState.Found(runID: last!.runID, target: scene == "found", picture: last!.picture); store.save(state)
    case "stopped":
        state.end = NG2LoopState.End(code: "storage", title: "iPhoneの空き容量が足りません",
            detail: "空き容量を4GB以上にしてから「開始」を押してください。", relaunch: false); store.save(state)
    case "ready", "list": state.end = NG2LoopState.End(code: "user", title: "止めました", detail: "", relaunch: false); store.save(state)
    default: break
    }
    let model = NG2LoopModel(host: StillHost(scene), store: store)
    if scene == "setup" { model.start() }
    return model
}

@main
struct Screens: App {
    private static let scene = ProcessInfo.processInfo.environment["SCENE"] ?? "ready"
    @StateObject private var model = sample(Screens.scene)
    var body: some Scene {
        WindowGroup {
            NavigationStack {
                if Self.scene == "list" { NG2LoopResults(model: model) }
                else { NG2LoopHome(model: model) { Text(verbatim: "LoopCtrl") } }
            }
        }
    }
}
