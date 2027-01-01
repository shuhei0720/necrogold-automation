import Foundation
import CoreGraphics
import ImageIO

private extension NSLock {
    func fixtureLocked<T>(_ body: () -> T) -> T { lock(); defer { unlock() }; return body() }
}
// This fixture-only hook type lets the exact old Runtime compile unchanged:
// its producer has no call sites, while new HOST_TEST Runtime can expose the
// committed C boundary without adding release symbols or a production clock.
enum NG2RuntimeObserveTestHooks {
    static var beforeObserve: (() -> Void)?
    static var afterObserve: (() -> Void)?
}
// Synthetic diagnostic snapshots only. This does not produce controller
// decisions or game responses; the Runtime's real retention/export code runs.
enum NG2RuntimeEvidenceTestHooks {
    static var snapshot: (events: [NG2ControllerEvent], changes: [NG2ControllerSceneChange])?
}
// TEST058's finite synthetic game. It consumes only the actual touch path and
// its own map/520ms clock; no planner decision, Runtime report or expected path
// is available here. This is host coverage, not a model of game acceptance.
struct ShopWorldPoint: Equatable {
    let x: Int32
    let y: Int32
    static func + (a: ShopWorldPoint, b: ShopWorldPoint) -> ShopWorldPoint {
        ShopWorldPoint(x: a.x+b.x, y: a.y+b.y)
    }
}
struct ShopWorldOperation {
    let at: UInt64
    let direction: Int32
    let before: ShopWorldPoint
    let after: ShopWorldPoint
    let result: String
    let accepted: Bool
}
struct ShopWorldSnapshot {
    let player: ShopWorldPoint
    let paused: Bool
    let pauses: Int
    let moves: Int
    let doors: Int
    let digs: Int
    let operations: [ShopWorldOperation]
}
final class SmallShopWorld {
    static let period: UInt64 = 520_000_000
    static let lead: UInt64 = 150_000_000
    static let tolerance: UInt64 = 10_000_000
    let epoch: UInt64
    let direction: Int32
    let gate: ShopWorldPoint
    let goodsVariant: Int32
    private let lock = NSLock()
    private var tiles = [UInt8](repeating: 3, count: 33*33)
    private var player = ShopWorldPoint(x: 0, y: 0)
    private var paused = false
    private var pauses = 0, moves = 0, doors = 0, digs = 0
    private var lastBeat: UInt64?
    private var operations: [ShopWorldOperation] = []
    static func vector(_ direction: Int32) -> ShopWorldPoint {
        switch direction {
        case 1: return ShopWorldPoint(x: -1, y: 0)
        case 2: return ShopWorldPoint(x: 1, y: 0)
        case 3: return ShopWorldPoint(x: 0, y: -1)
        case 4: return ShopWorldPoint(x: 0, y: 1)
        default: return ShopWorldPoint(x: 0, y: 0)
        }
    }
    static func rotate(_ x: Int32, _ y: Int32, direction: Int32) -> ShopWorldPoint {
        switch direction {
        case 2: return ShopWorldPoint(x: -y, y: x)
        case 4: return ShopWorldPoint(x: -x, y: -y)
        case 1: return ShopWorldPoint(x: y, y: -x)
        default: return ShopWorldPoint(x: x, y: y)
        }
    }
    init(direction: Int32, iron: Bool, detour: Bool = false, goodsVariant: Int32 = 0, epoch: UInt64) {
        precondition((1...4).contains(direction) && (0...2).contains(goodsVariant))
        self.epoch = epoch; self.direction = direction; self.goodsVariant = goodsVariant
        gate = Self.rotate(0, -3, direction: direction)
        let normal = Self.vector(direction), center = gate + ShopWorldPoint(x: 2*normal.x, y: 2*normal.y)
        for y in center.y-2...center.y+2 { for x in center.x-2...center.x+2 {
            if (x-gate.x)*normal.x+(y-gate.y)*normal.y >= 1 { set(ShopWorldPoint(x: x, y: y), 1) }
        } }
        set(ShopWorldPoint(x: 0, y: 0), 1)
        if detour {
            let corridor: [(Int32, Int32, UInt8)] = [(-1,0,1),(-1,-1,1),(-1,-2,4),(0,-2,1)]
            for (x, y, material) in corridor {
                set(Self.rotate(x, y, direction: direction), material)
            }
        } else {
            set(Self.rotate(0, -1, direction: direction), 1)
            set(Self.rotate(0, -2, direction: direction), 1)
        }
        // The facade is five cells wide. Its outer gold cells remain visible
        // when the south entrance's central bracket overlaps the fixed HUD.
        for x in [Int32(-2),-1,1,2] { set(Self.rotate(x, -3, direction: direction), 2) }
        set(gate, iron ? 3 : 7)
    }
    private func index(_ point: ShopWorldPoint) -> Int? {
        guard (-16...16).contains(point.x), (-16...16).contains(point.y) else { return nil }
        return Int((point.y+16)*33+point.x+16)
    }
    private func set(_ point: ShopWorldPoint, _ tile: UInt8) { if let i = index(point) { tiles[i] = tile } }
    func snapshot() -> ShopWorldSnapshot {
        lock.fixtureLocked { ShopWorldSnapshot(player: player, paused: paused, pauses: pauses,
            moves: moves, doors: doors, digs: digs, operations: operations) }
    }
    func tap(x: Double, y: Double) {
        lock.fixtureLocked {
            if x == 390 && y == 448 && !paused { paused = true; pauses += 1 }
        }
    }
    @discardableResult
    func gesture(_ fingers: [[(point: CGPoint, t: Double)]], at: UInt64) -> Bool {
        lock.fixtureLocked {
            let before = player
            var d: Int32 = 0
            if fingers.count == 1, let path = fingers.first, path.count == 2,
                path[0].point == path[1].point, path[0].t == 0, path[1].t == 0.05 {
                switch path[0].point {
                case CGPoint(x: 207, y: 49): d = 1
                case CGPoint(x: 207, y: 838): d = 2
                case CGPoint(x: 290, y: 838): d = 3
                case CGPoint(x: 124, y: 838): d = 4
                default: break
                }
            }
            var result = "shape", accepted = false
            if d != 0 {
                result = "paused"
                if !paused && at >= epoch {
                    let elapsed = at-epoch
                    let beat = (elapsed+Self.lead+Self.period/2)/Self.period
                    let nominal = beat*Self.period
                    let led = elapsed+Self.lead
                    let error = led > nominal ? led-nominal : nominal-led
                    result = "off_beat"
                    if error <= Self.tolerance {
                        result = "duplicate_beat"
                        if lastBeat != beat {
                            lastBeat = beat; accepted = true
                            let next = player + Self.vector(d)
                            let material = index(next).map { tiles[$0] } ?? 0
                            if next == gate && material != 1 {
                                set(next, 1); doors += 1; result = "door_opened"
                            } else if material == 4 {
                                set(next, 1); digs += 1; result = "terrain_opened"
                            } else if material == 1 {
                                player = next; moves += 1; result = "moved"
                            } else { result = "blocked" }
                        }
                    }
                }
            }
            operations.append(ShopWorldOperation(at: at, direction: d, before: before,
                after: player, result: result, accepted: accepted))
            return accepted
        }
    }
    func rgba(at: UInt64) -> Data {
        lock.fixtureLocked {
            let elapsed = at >= epoch ? at-epoch : 0
            let remaining = Double(Self.period-1-(elapsed % Self.period))/Double(Self.period)
            var bytes = Data(count: 896*414*4)
            let count = bytes.count
            let valid = tiles.withUnsafeBufferPointer { map in
                bytes.withUnsafeMutableBytes { raw in
                    ng2_fixture_shop_rgba(raw.bindMemory(to: UInt8.self).baseAddress, count,
                        player.x, player.y, remaining, map.baseAddress, map.count,
                        gate.x, gate.y, direction, goodsVariant)
                }
            }
            precondition(valid == 1)
            return bytes
        }
    }
    func png(at: UInt64) -> Data {
        if snapshot().paused { return NG2Fake.pausePNG }
        return NG2Raster.png(rgba(at: at))!
    }
}
enum NG2Fake {
    enum Mode { case empty, pause, hold, walk, reply, shop }
    static let lock = NSLock()
    static var mode = Mode.empty
    static var requests = 0
    static var activations = 0
    static var touches = 0
    static var failTouch = false
    static var frontPID: pid_t = 42
    static var beforeForegroundQuery: (() -> Void)?
    static var cycleTap: ((Double, Double) -> Void)?
    static var gesturePaths: [[[(point: CGPoint, t: Double)]]] = []
    static var tapPoints: [CGPoint] = []
    static var walkX: Int32 = 0
    static var walkY: Int32 = 0
    static var walkMoves = 0
    static var walkCapturesAfterMove = 0
    static var walkObservationAfter: UInt64 = 0
    static var walkGoodsEnabled = true
    static var walkPixelInset: Int32 = 0
    static var walkPaused = false
    // How the phone is held: the EXIF mark of its pictures, 8 with the left
    // side down and 6 turned round (nil: pictures without a mark).
    static var phoneMark: Int?
    static var phoneMarkAfterStep: Int?
    static var applyShopGesture: ((UInt64) -> Bool)?
    static var shopWorld: SmallShopWorld?
    static var shopFailNextDirection = false
    static var phaseBase: UInt64 = 0
    static var remoteVariant: Int32 = 0
    static var heldTickets: [UInt64: () -> Void] = [:]
    static var returnedTickets = Set<UInt64>()
    static var unknownFrames = 0
    static var boundaryClockChange: (() -> Void)?
    static var captureDrainedRuns = Set<String>()
    static var captureLimit: Int?
    static var firstUnknownID: UInt64 = 0
    static var subtileResolvedWait = false
    static var callbacks: [(Data?, String?) -> Void] = []
    static var offset: UInt64 = 0
    // Walking fixtures opt into explicit logical capture boundaries. PNG
    // painting/encoding CPU time must not move their synthetic HUD behind
    // the timestamps supplied to the real C beat model. Other modes retain
    // their wall-clock and explicit watchdog/deadline-advance contracts.
    static var fixedClock: UInt64?
    // A host this many times slower than the clock a case reads: a slow moment of
    // the machine then stays within the product's own time bounds.
    static var slowdown: UInt64 = 1, slowdownBase: UInt64 = 0
    static var fixedCaptureAdvance: UInt64 = 80_000_000
    static var pending = 0
    static var replyData: Data?
    static var replyError: String?
    static var captureTimeProvider: (() -> UInt64)?
    static var observeEntries = 0, observeExits = 0
    static func reset(_ next: Mode) {
        lock.fixtureLocked { mode = next; requests = 0; activations = 0; touches = 0; failTouch = false; frontPID = 42; callbacks = []; offset = 0; fixedClock = nil; slowdown = 1; slowdownBase = 0; fixedCaptureAdvance = 80_000_000; pending = 0 }
        lock.fixtureLocked {
            replyData = nil; replyError = nil
            captureTimeProvider = nil
            observeEntries = 0; observeExits = 0
            beforeForegroundQuery = nil
            gesturePaths = []; tapPoints = []; walkX = 0; walkY = 0
            walkMoves = 0; walkCapturesAfterMove = 0; walkObservationAfter = 0; walkPaused = false
            phoneMark = nil; phoneMarkAfterStep = nil
            shopWorld = nil
            shopFailNextDirection = false
            walkGoodsEnabled = true; walkPixelInset = 0; captureLimit = nil; firstUnknownID = 0; subtileResolvedWait = false
            remoteVariant = 0; heldTickets = [:]; returnedTickets = []; unknownFrames = 0
            boundaryClockChange = nil
            captureDrainedRuns = []
            phaseBase = DispatchTime.now().uptimeNanoseconds
        }
        RemoteSession.shared.paused = false
        // The walking fixture begins on its floor, as a run after a restart does.
        NG2RuntimeContinuousTestHooks.rootPlaysAtOnce = next == .walk || next == .shop
        NG2RuntimeTestHooks.beforeCaptureAdmission = nil
        NG2RuntimeTestHooks.beforeMainAdmission = nil
        NG2RuntimeTestHooks.beforeMainAuthority = nil
        NG2RuntimeTestHooks.beforeAnalysisCommit = nil
        NG2RuntimeTestHooks.afterForegroundQuery = nil
        NG2RuntimeTestHooks.beforeControlTick = nil
        NG2RuntimeTestHooks.scheduleTicket = nil
        NG2RuntimeTestHooks.afterTicketReturned = nil
        NG2RuntimeTestHooks.afterCaptureDrainProcessed = nil
        NG2RuntimeTestHooks.beforeCaptureFailureCommit = nil
        NG2RuntimeTestHooks.analysisRGBA = nil
        NG2RuntimeCycleTestHooks.rgba = nil
        cycleTap = nil
        applyShopGesture = nil
        NG2RuntimeTestHooks.afterWatchdogCheck = nil
        LockStateMonitor.monitor.isLocked = false
        NG2RuntimeTestHooks.clock = nil
        NG2RuntimeObserveTestHooks.beforeObserve = nil
        NG2RuntimeObserveTestHooks.afterObserve = nil
    }
    // How often the controller was given a picture, and came back from it.
    static func enterObserveBoundary() { lock.fixtureLocked { observeEntries += 1 } }
    static func leaveObserveBoundary() { lock.fixtureLocked { observeExits += 1 } }
    static func observeBoundaries() -> (Int, Int) { lock.fixtureLocked { (observeEntries, observeExits) } }
    static func countRequests() -> Int { lock.fixtureLocked { requests } }
    static func countTouches() -> Int { lock.fixtureLocked { touches } }
    static func countActivations() -> Int { lock.fixtureLocked { activations } }
    static func release() {
        let pending = lock.fixtureLocked { () -> [(Data?, String?) -> Void] in let old = callbacks; callbacks = []; return old }
        for callback in pending { callback(nil, "fixture release") }
    }
    static func paths() -> [[[(point: CGPoint, t: Double)]]] { lock.fixtureLocked { gesturePaths } }
    static func taps() -> [CGPoint] { lock.fixtureLocked { tapPoints } }
    static func holdTicket(_ id: UInt64, _ callback: @escaping () -> Void) {
        lock.fixtureLocked { heldTickets[id] = callback }
    }
    static func releaseTicket(_ id: UInt64) {
        let callback = lock.fixtureLocked { heldTickets.removeValue(forKey: id) }
        callback?()
    }
    // The production capture loop invokes beforeCaptureAdmission only after
    // the preceding raw callback, decode and publication have completed.
    // Clock jumps used by these fixtures must occur at that exact boundary.
    static func changeClockAtCaptureBoundary(_ change: @escaping () -> Void) -> Bool {
        let finished = DispatchSemaphore(value: 0)
        lock.fixtureLocked {
            precondition(boundaryClockChange == nil)
            boundaryClockChange = { change(); finished.signal() }
        }
        return finished.wait(timeout: .now()+2) == .success
    }
    static func performBoundaryClockChange() {
        let change = lock.fixtureLocked { () -> (() -> Void)? in
            let old = boundaryClockChange; boundaryClockChange = nil
            // An explicit admission/crossing owns its exact logical time.
            // Ordinary captures default to a stable 82ms cadence: +80ms here,
            // +2ms at reply, with the drawn HUD at the 1ms midpoint. TEST053
            // opts into +20ms only after its first phase fit.
            if old == nil, let now = fixedClock { fixedClock = now + fixedCaptureAdvance }
            return old
        }
        change?()
    }
    static func waitForCapturePermit() {
        while lock.fixtureLocked({ captureLimit.map { requests >= $0 } ?? false }) {
            Thread.sleep(forTimeInterval: 0.001)
        }
    }
    static func walkedPNG(capturedAt time: UInt64) -> Data {
        let unknown = lock.fixtureLocked { () -> Bool in
            if unknownFrames == 0 { return false }; unknownFrames -= 1; return true
        }
        if unknown { return unknownPNG }
        let state = lock.fixtureLocked { () -> (Int32, Int32, Int32, Bool, UInt64) in
            if walkMoves > 0 { walkCapturesAfterMove += 1 }
            // This known world reveals goods at the first real C ticket's
            // target+80ms, before its next beat. Eligibility uses this fake
            // request's entry clock, not the later PNG painting clock. A frame
            // count alone could beat the motion observation horizon.
            let goods = walkGoodsEnabled && walkMoves > 0 && walkObservationAfter > 0 && time >= walkObservationAfter
            return (36*walkX, 36*walkY + (walkMoves > 0 ? walkPixelInset : 0), goods ? 1 : 0, walkPaused, phaseBase)
        }
        if state.3 { return pausePNG }
        let period: UInt64 = 520_000_000
        let elapsed = time >= state.4 ? time-state.4 : 0
        let fraction = Double(period-1-(elapsed % period))/Double(period)
        var rgba = Data(count: 896*414*4)
        let count = rgba.count
        let valid = rgba.withUnsafeMutableBytes {
            ng2_fixture_floor_pixels_rgba($0.bindMemory(to: UInt8.self).baseAddress, count, state.0, state.1, fraction, state.2)
        }
        precondition(valid == 1)
        let remote = lock.fixtureLocked { remoteVariant }
        if state.0 == 0 && state.1 == 0 {
            precondition(rgba.withUnsafeMutableBytes {
                ng2_fixture_remote_cell($0.bindMemory(to: UInt8.self).baseAddress, count, remote)
            } == 1)
        }
        return NG2Raster.png(rgba)!
    }
    /// The picture as the daemon gives it: the glass is upright, and the mark says how the game lies on it.
    static func held(_ picture: Data) -> Data {
        guard let mark = lock.fixtureLocked({ phoneMark }) else { return picture }
        guard case .success(let upright) = NG2Raster.decodeDetailed(picture) else { preconditionFailure("the picture of the fixture is readable") }
        var glass = Data(count: upright.rgba.count)
        let count = glass.count
        let copied = upright.rgba.withUnsafeBytes { source in glass.withUnsafeMutableBytes { target in
            // The two marks undo each other.
            ng2_orient_rgba(source.bindMemory(to: UInt8.self).baseAddress, count, 896, 414, mark == 8 ? 6 : 8,
                target.bindMemory(to: UInt8.self).baseAddress, count)
        } }
        precondition(copied == 896*414)
        return portrait(glass, mark: mark)
    }
    /// Where the game receives a touch of the glass. Called under the lock.
    static func received(_ point: CGPoint) -> CGPoint {
        phoneMark == 6 ? CGPoint(x: 414-point.x, y: 896-point.y) : point
    }
    static func virtualClock() -> UInt64 {
        lock.fixtureLocked {
            if let value = fixedClock { return value }
            let host = DispatchTime.now().uptimeNanoseconds
            return (slowdown == 1 ? host : slowdownBase + (host - slowdownBase) / slowdown) + offset
        }
    }
    static func advance(_ ns: UInt64) {
        lock.fixtureLocked {
            if let value = fixedClock { fixedClock = value + ns } else { offset += ns }
        }
    }
    static func useFixedCaptureClock() { lock.fixtureLocked { fixedClock = phaseBase + 1_000 } }
    static let pausePNG: Data = {
        var bytes = Data(count: 896*414*4)
        let count = bytes.count
        bytes.withUnsafeMutableBytes { ng2_test_pause($0.bindMemory(to: UInt8.self).baseAddress, count) }
        return NG2Raster.png(bytes)!
    }()
    static let unknownPNG = NG2Raster.png(Data(count: 896*414*4))!
    static let squarePNG: Data = {
        let bytes = Data(repeating: 0, count: 16)
        let provider = CGDataProvider(data: bytes as CFData)!
        let source = CGImage(width: 2, height: 2, bitsPerComponent: 8, bitsPerPixel: 32,
            bytesPerRow: 8, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGBitmapInfo(rawValue: CGBitmapInfo.byteOrder32Big.rawValue |
                CGImageAlphaInfo.premultipliedLast.rawValue), provider: provider,
            decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
        let output = NSMutableData()
        let destination = CGImageDestinationCreateWithData(output, "public.png" as CFString, 1, nil)!
        CGImageDestinationAddImage(destination, source, nil)
        precondition(CGImageDestinationFinalize(destination))
        return output as Data
    }()
    static let portraitTIFF = portrait(Data(repeating: 0, count: 414*896*4), mark: 8)
    static func portrait(_ bytes: Data, mark: Int) -> Data {
        let provider = CGDataProvider(data: bytes as CFData)!
        let source = CGImage(width: 414, height: 896, bitsPerComponent: 8, bitsPerPixel: 32,
            bytesPerRow: 414*4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGBitmapInfo(rawValue: CGBitmapInfo.byteOrder32Big.rawValue |
                CGImageAlphaInfo.premultipliedLast.rawValue), provider: provider,
            decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
        let output = NSMutableData()
        let destination = CGImageDestinationCreateWithData(output, "public.tiff" as CFString, 1, nil)!
        CGImageDestinationAddImage(destination, source, [kCGImagePropertyOrientation: mark] as CFDictionary)
        precondition(CGImageDestinationFinalize(destination))
        return output as Data
    }
}
final class RemoteSession {
    static let shared = RemoteSession()
    private let lock = NSLock()
    private var value = false
    var paused: Bool { get { lock.fixtureLocked { value } } set { lock.fixtureLocked { value = newValue } } }
}
final class LockStateMonitor {
    static let monitor = LockStateMonitor()
    static func shared() -> LockStateMonitor { monitor }
    var isLocked = false
}
enum ForegroundApp {
    static func openBundleID(_ id: String) -> Bool { NG2Fake.lock.fixtureLocked { NG2Fake.activations += 1 }; return true }
    static func processID(forBundleID id: String) -> pid_t { 42 }
    static func frontmostPID() -> pid_t {
        let hook = NG2Fake.lock.fixtureLocked { NG2Fake.beforeForegroundQuery }
        hook?()
        return NG2Fake.lock.fixtureLocked { NG2Fake.frontPID }
    }
}
final class XCUIApplication { init(bundleIdentifier: String) {} }
enum ObjCException { static func catching(_ body: () -> Void) -> String? { body(); return nil } }
final class FastActionHandler {
    init(app: XCUIApplication) {}
    private func touch(forceFailure: Bool = false) -> ([String: JSONValue]?, JSONRPCError?) {
        let failed = NG2Fake.lock.fixtureLocked { () -> Bool in NG2Fake.touches += 1; return forceFailure || NG2Fake.failTouch }
        return failed ? (nil, .serverError("fixture started synth failure")) : (["message": .string("fixture ACK")], nil)
    }
    func fastTap(x: Double, y: Double) -> ([String: JSONValue]?, JSONRPCError?) {
        let (world, game) = NG2Fake.lock.fixtureLocked {
            (NG2Fake.mode == .shop ? NG2Fake.shopWorld : nil, NG2Fake.received(CGPoint(x: x, y: y)))
        }
        world?.tap(x: x, y: y)
        NG2Fake.lock.fixtureLocked {
            NG2Fake.tapPoints.append(CGPoint(x: x, y: y))
            if NG2Fake.mode == .walk && game == CGPoint(x: 390, y: 448) { NG2Fake.walkPaused = true }
        }
        NG2Fake.cycleTap?(x, y)
        return touch()
    }
    func fastGesture(_ fingers: [[(point: CGPoint, t: Double)]]) -> ([String: JSONValue]?, JSONRPCError?) {
        let now = NG2Fake.virtualClock()
        let shop = NG2Fake.lock.fixtureLocked { () -> (SmallShopWorld?, Bool) in
            guard NG2Fake.mode == .shop else { return (nil, false) }
            let failure = NG2Fake.shopFailNextDirection
            NG2Fake.shopFailNextDirection = false
            return (NG2Fake.shopWorld, failure)
        }
        if NG2Fake.applyShopGesture?(now) ?? true { shop.0?.gesture(fingers, at: now) }
        NG2Fake.lock.fixtureLocked {
            NG2Fake.gesturePaths.append(fingers)
            if NG2Fake.mode == .walk, let point = (fingers.first?.first?.point).map(NG2Fake.received) {
                if point.x == 290 && point.y == 838 { NG2Fake.walkY -= 1 }
                else if point.x == 124 && point.y == 838 { NG2Fake.walkY += 1 }
                else if point.x == 207 && point.y == 49 {
                    // A DIRT probe ACK supplies no displacement evidence. This
                    // fixture stops at ACK and supplies no invented open/moved
                    // frame; the two lead-in UP motions use the real texture.
                    NG2Fake.walkX -= 1
                }
                else if point.x == 207 && point.y == 838 { NG2Fake.walkX += 1 }
                NG2Fake.walkMoves += 1
                if let mark = NG2Fake.phoneMarkAfterStep { NG2Fake.phoneMark = mark; NG2Fake.phoneMarkAfterStep = nil }
            }
        }
        return touch(forceFailure: shop.1)
    }
}
enum NG2CaptureBridge {
    static var pendingRequests: UInt { NG2Fake.lock.fixtureLocked { UInt(NG2Fake.pending) } }
    static func prepare() -> Bool { Thread.isMainThread }
    static func requestJPEG(_ reply: @escaping (Data?, String?) -> Void) {
        let timeProvider = NG2Fake.lock.fixtureLocked { NG2Fake.captureTimeProvider }
        let capturedAt = timeProvider?() ?? NG2Fake.virtualClock()
        // The motion-deadline fixture owns both Runtime and request clocks;
        // preserve that wrapper's positive intervals and explicit crossings.
        let fixedCapture = timeProvider == nil && NG2Fake.lock.fixtureLocked { NG2Fake.fixedClock != nil }
        let mode = NG2Fake.lock.fixtureLocked { () -> NG2Fake.Mode in
            NG2Fake.requests += 1; NG2Fake.pending += 1
            if NG2Fake.mode == .hold {
                NG2Fake.callbacks.append { data, error in
                    NG2Fake.lock.fixtureLocked { NG2Fake.pending -= 1 }
                    reply(data, error)
                }
            }
            return NG2Fake.mode
        }
        if mode == .hold { return }
        DispatchQueue.global().asyncAfter(deadline: .now()+0.005) {
            NG2Fake.lock.fixtureLocked { NG2Fake.pending -= 1 }
            if mode == .reply {
                let value = NG2Fake.lock.fixtureLocked { (NG2Fake.replyData, NG2Fake.replyError) }
                reply(value.0, value.1); return
            }
            let data: Data?
            if mode == .walk { data = NG2Fake.held(NG2Fake.walkedPNG(capturedAt: capturedAt + (fixedCapture ? 1_000_000 : 0))) }
            else if mode == .shop {
                let world = NG2Fake.lock.fixtureLocked { NG2Fake.shopWorld }
                data = world?.png(at: capturedAt + (fixedCapture ? 1_000_000 : 0))
            } else { data = mode == .pause ? NG2Fake.pausePNG : nil }
            if fixedCapture { NG2Fake.advance(2_000_000) }
            reply(data, "fixture capture")
        }
    }
}
