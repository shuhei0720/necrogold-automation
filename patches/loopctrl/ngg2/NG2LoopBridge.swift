// TEST165: the loop of NG2LoopDriver on the real iPhone, and its one door for
// the リセマラ screen.  The screen lives in the app module of the same process
// and reaches this class by name, as it reaches EarlyURLHook.
import Foundation
import UserNotifications

private final class NG2LoopNative: NG2LoopPort {
    func call(_ method: String, _ params: [String: JSONValue]) -> ([String: JSONValue]?, JSONRPCError?) {
        var owned = params
        owned[NG2Runtime.ownerParam] = .string(NG2Runtime.appOwner)
        return NG2Runtime.shared.handle(method: method, params: owned)
    }
    func now() -> Double { Double(DispatchTime.now().uptimeNanoseconds) / 1_000_000_000 }
    func date() -> Double { Date().timeIntervalSince1970 }
    func sleep(_ seconds: Double) { Thread.sleep(forTimeInterval: seconds) }
    /// The class of the exporter while something is played: behind the player,
    /// its picture reading and its input, also on the disk.
    func quiet(_ on: Bool) { pthread_set_qos_class_self_np(on ? QOS_CLASS_UTILITY : QOS_CLASS_USER_INITIATED, 0) }
    func identifier() -> String { UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased() }
    func gameInFront() -> Bool {
        DispatchQueue.main.sync {
            let game = ForegroundApp.processID(forBundleID: NG2Runtime.game)
            return game > 0 && ForegroundApp.frontmostPID() == game
        }
    }
    /// TEST171: what is in front when it is not the game.  Only process ids
    /// are compared (the game's, this process, the home screen's).  When the
    /// one in front or the home screen's cannot be read, nothing is assumed:
    /// an app is `other` only when it is known not to be the home screen.
    func inFront() -> NG2LoopFront {
        DispatchQueue.main.sync {
            let front = ForegroundApp.frontmostPID()
            guard front > 0 else { return .unknown }
            let game = ForegroundApp.processID(forBundleID: NG2Runtime.game)
            if game > 0 && front == game { return .game }
            if front == getpid() { return .loopCtrl }
            if let bundle = Bundle.main.bundleIdentifier {
                let own = ForegroundApp.processID(forBundleID: bundle)
                if own > 0 && front == own { return .loopCtrl }
            }
            let home = ForegroundApp.processID(forBundleID: "com.apple.springboard")
            guard home > 0 else { return .unknown }
            return front == home ? .home : .other
        }
    }
    func paused() -> Bool { RemoteSession.shared.paused }
    func freeBytes() -> Int64? {
        let values = try? FileManager.default.attributesOfFileSystem(forPath: NSHomeDirectory())
        return (values?[.systemFreeSize] as? NSNumber)?.int64Value
    }
    func notify(title: String, body: String) {
        let content = UNMutableNotificationContent()
        content.title = title; content.body = body; content.sound = .default
        UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: "necro-loop-end", content: content, trigger: nil))
    }
    var build: String { Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String ?? "" }
}

@objc(NG2LoopBridge)
final class NG2LoopBridge: NSObject {
    private static let gate = NSLock()
    private static var driver: NG2LoopDriver?

    /// start, resume, stop, state or game.  Never waits for the loop.
    @objc static func send(_ command: NSString) -> NSString {
        switch command as String {
        case "start", "resume":
            gate.lock(); defer { gate.unlock() }
            guard driver == nil else { return "active" }
            guard let store = try? NG2LoopStore.standard() else { return "storage" }
            let next = NG2LoopDriver(port: NG2LoopNative(), store: store, resume: command as String == "resume")
            driver = next
            let thread = Thread {
                autoreleasepool { next.run() }
                gate.lock(); if driver === next { driver = nil }; gate.unlock()
            }
            thread.name = "NecroGold loop"; thread.qualityOfService = .userInitiated
            thread.start()
            return "active"
        case "stop":
            gate.lock(); let active = driver; gate.unlock()
            active?.requestStop()
            return active == nil ? "idle" : "active"
        case "state":
            gate.lock(); defer { gate.unlock() }
            return driver == nil ? "idle" : "active"
        case "game":
            DispatchQueue.main.async { _ = ForegroundApp.openBundleID(NG2Runtime.game) }
            return "ok"
        default: return "unknown"
        }
    }
}
