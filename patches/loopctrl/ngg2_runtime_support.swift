// What the Runtime cases share: one process runs one case, named by argv[1].
// check_ngg2.py puts this file in front of the case files.
import Foundation
import ImageIO

var fixtureFailureSnapshot: (() -> [String: JSONValue])?
func require(_ condition: Bool, _ name: String) {
    if !condition {
        if let diagnostic = fixtureFailureSnapshot?(), let bytes = try? JSONEncoder().encode(diagnostic),
            let line = String(data: bytes, encoding: .utf8) { print("DIAGNOSTIC runtime_fixture " + line) }
        print("FAIL \(name)"); exit(1)
    }
}
let runtime = NG2Runtime.shared
let ngg2SelectedCase = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : ""
// "slow-host" as the second argument: a host whose main thread needs 0.3s before
// it admits a staged MOVE (check_ngg2.py runs every such case that way too).
let ngg2SlowHost = CommandLine.arguments.count > 2 && CommandLine.arguments[2] == "slow-host"
var ngg2CaseRan = false
func runsCase(_ name: String) -> Bool { if ngg2SelectedCase == name { ngg2CaseRan = true }; return ngg2SelectedCase == name }
var sequence = 0
func identity() -> String { sequence += 1; return String(format: "%032x", sequence) }
func call(_ method: String, _ id: String, keepalive: Bool? = nil, owner: String = "fixture-owner") -> ([String: JSONValue]?, JSONRPCError?) {
    var params: [String: JSONValue] = ["run_id": .string(id), "_necro_owner": .string(owner)]
    if method == "necro_native_start" { params["profile"] = .string("normal-1-1-v1") }
    if let keepalive { params["keepalive"] = .bool(keepalive) }
    return runtime.handle(method: method, params: params)
}
func report(_ id: String) -> [String: JSONValue] { call("necro_native_status", id).0?["report"]?.objectValue ?? [:] }
func pump(_ name: String, timeout: Double = 5, _ condition: () -> Bool) {
    let end = Date().addingTimeInterval(timeout)
    while !condition() && Date() < end { RunLoop.current.run(until: Date().addingTimeInterval(0.005)) }
    require(condition(), name)
}
func drained(_ id: String) -> Bool { report(id)["workers_drained"]?.boolValue == true }
func cancelDrain(_ id: String) {
    _ = call("necro_native_cancel", id); NG2Fake.release()
    pump("run_drained") { drained(id) }
}
func diagnoseFixture(_ id: String) {
    fixtureFailureSnapshot = {
        let snapshot = report(id)
        NG2Fake.lock.lock()
        let held = NG2Fake.heldTickets.keys.sorted(), returned = NG2Fake.returnedTickets.sorted()
        let phase = NG2Fake.phaseBase, pending = NG2Fake.pending, variant = NG2Fake.remoteVariant
        let captureDrained = NG2Fake.captureDrainedRuns.contains(id)
        NG2Fake.lock.unlock()
        return ["report": .object(snapshot), "held_ticket_ids": .array(held.map { .int(Int($0)) }),
            "returned_ticket_ids": .array(returned.map { .int(Int($0)) }),
            "fake_now_ns": .int(Int(NG2Fake.virtualClock())), "phase_base_ns": .int(Int(phase)),
            "pending_captures": .int(pending), "remote_variant": .int(Int(variant)),
            "capture_drain_processed": .bool(captureDrained),
            "path_count": .int(NG2Fake.paths().count), "touch_count": .int(NG2Fake.countTouches())]
    }
}
func admitFirstFixtureMove(_ id: String, expectedID: UInt64? = nil, afterAlignment: ((UInt64) -> Void)? = nil) {
    if ngg2SlowHost { Thread.sleep(forTimeInterval: 0.3) }
    let current = report(id)
    let currentID = current["current_command_id"]?.intValue ?? 0
    let events = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
    guard (expectedID == nil || currentID == Int(expectedID!)),
        let command = events.first(where: { $0["id"]?.intValue == currentID && $0["kind"]?.intValue == 4 }) else {
        // A stale callback may return before this hook is reached. Never let
        // its setup clock operation leak into a later holding PAUSE.
        NG2RuntimeTestHooks.beforeMainAuthority = nil
        return
    }
    let at = UInt64(command["not_before_ns"]!.intValue!)
    let deadline = UInt64(command["deadline_ns"]!.intValue!)
    NG2Fake.lock.lock(); NG2Fake.walkObservationAfter = UInt64(command["target_ns"]!.intValue!)+80_000_000; NG2Fake.lock.unlock()
    require(NG2Fake.changeClockAtCaptureBoundary {
        let now = NG2Fake.virtualClock()
        require(now <= deadline, "fixture_current_move_not_late_before_admission")
        Test174WindowSteps.shared.close()
        if now < at { NG2Fake.advance(at-now) }
        afterAlignment?(max(now, at))
    }, "fixture_move_admission_capture_boundary")
    NG2RuntimeTestHooks.beforeMainAuthority = nil
}
// Set when the control queue has finished what was queued before.
final class Test171ControlDrained {
    private let lock = NSLock()
    private var drained = false
    func set() { lock.lock(); drained = true; lock.unlock() }
    var value: Bool { lock.lock(); defer { lock.unlock() }; return drained }
}
// The boundary before a capture: a held callback owns the clock.  Captures stop
// at `captureLimit`, and an explicit clock change is served first, without the
// 80 ms of an ordinary capture.
func test060_revalidationCaptureBoundary() {
    var changed = false
    while true {
        NG2Fake.lock.lock()
        let blocked = NG2Fake.captureLimit.map { NG2Fake.requests >= $0 } ?? false
        let change = NG2Fake.boundaryClockChange
        NG2Fake.boundaryClockChange = nil
        // Permit and the ordinary clock step are one Fake-lock operation;
        // a limit installed after a permit read cannot be bypassed later.
        if !blocked && change == nil && !changed, let now = NG2Fake.fixedClock {
            NG2Fake.fixedClock = now + NG2Fake.fixedCaptureAdvance
        }
        NG2Fake.lock.unlock()
        if let change { change(); changed = true }
        if !blocked { break }
        // No fake, run or fixture lock is held while parked or executing it.
        Thread.sleep(forTimeInterval: 0.001)
    }
}
// The capture worker sees these original procedural pixels before publishing
// the frame to controlQueue. Freeze its next admission here, independently of
// when the replacement ticket is committed, prepared or offered.
final class test060_RevalidationImageFence {
    private let x: Int, y: Int
    private let rgb: (Int, Int, Int)
    private let noisy: Bool
    private var oldID: UInt64 = 0
    private var armed = false
    init(x: Int, y: Int, rgb: (Int, Int, Int), noisy: Bool = false) {
        self.x = x; self.y = y; self.rgb = rgb; self.noisy = noisy
    }
    func arm(_ commandID: UInt64) {
        NG2Fake.lock.lock()
        if oldID == 0 { oldID = commandID; armed = true }
        NG2Fake.lock.unlock()
    }
    func inspect(_ rgba: Data) -> Data {
        NG2Fake.lock.lock()
        let eligible = armed && NG2Fake.heldTickets[oldID] != nil
        NG2Fake.lock.unlock()
        guard eligible && rgba.count == 896*414*4 else { return rgba }
        let matches = rgba.withUnsafeBytes { raw -> Bool in
            let pixels = raw.bindMemory(to: UInt8.self)
            for py in y-12...y+12 { for px in x-12...x+12 {
                let at = (py*896+px)*4
                let delta = Int(pixels[at])-rgb.0
                if pixels[at+3] != 255 || (noisy ? abs(delta) > 4 : delta != 0) ||
                    Int(pixels[at+1])-rgb.1 != delta || Int(pixels[at+2])-rgb.2 != delta { return false }
            } }
            return true
        }
        guard matches else { return rgba }
        NG2Fake.lock.lock()
        if armed && NG2Fake.heldTickets[oldID] != nil {
            // One shot: the same marker remains in later goods images.
            armed = false
            NG2Fake.captureLimit = NG2Fake.requests
        }
        NG2Fake.lock.unlock()
        return rgba
    }
    func releaseForNonMove() {
        NG2Fake.lock.lock()
        armed = false
        // A rejected replan can produce a holding PAUSE without newID. Its
        // original pixels/drain must still reach the existing named asserts.
        if oldID != 0 { NG2Fake.captureLimit = nil }
        NG2Fake.lock.unlock()
    }
}
// TEST174: the fake clock moves 80ms with every ordinary capture, while a staged
// MOVE waits, by the host's clock, for the main thread that admits it.  On a slow
// host the next capture came first and carried the clock past that MOVE's deadline
// (fixture_current_move_not_late_before_admission, rehearsal 51937196091: 64.5ms
// late, exactly one step).  From the initial alignment until the staged MOVE is
// admitted, two orders are therefore fixed for a scenario that asks for them
// (withinWindow: true; others park the control queue while captures go on):
//
// 1. The ordinary step is taken by the control queue at the start of a tick, so
//    never in the middle of issuing a MOVE.  No tick runs while a reserved MOVE
//    waits for the main thread: the boundary then takes the step itself, and only
//    when the clock stays within the deadline of that MOVE.  Otherwise it waits
//    for the explicit change of the admission, which owns the boundary as before.
// 2. The capture goes on when that control turn has ended: what a scenario
//    changes where a MOVE is reserved is in the next picture.
//
// Both waits are bounded.
final class Test174WindowSteps {
    static let shared = Test174WindowSteps()
    private let lock = NSLock()
    private var openRun: String?, wanted = false
    func open(_ id: String) { lock.lock(); openRun = id; wanted = false; lock.unlock() }
    func close() { lock.lock(); openRun = nil; wanted = false; lock.unlock() }
    func request() -> String? { lock.lock(); defer { lock.unlock() }; wanted = openRun != nil; return openRun }
    func withdraw() -> Bool { lock.lock(); defer { lock.unlock() }; let had = wanted; wanted = false; return had }
    var isWanted: Bool { lock.lock(); defer { lock.unlock() }; return wanted }
    // The clock has moved before anybody can see that the request was served.
    func serve(_ step: UInt64) { lock.lock(); if wanted { NG2Fake.advance(step); wanted = false }; lock.unlock() }
}
func test174_unsentMoveDeadline(_ id: String) -> UInt64? {
    let current = report(id)
    let unsent = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }.first {
        $0["id"]?.intValue == current["current_command_id"]?.intValue && $0["kind"]?.intValue == 4 &&
            $0["outcome"]?.intValue == 0 && $0["begin_ns"]?.intValue == 0
    }
    return unsent?["deadline_ns"]?.intValue.map { UInt64($0) }
}
func test174_stepWithin(_ deadline: UInt64?) {
    NG2Fake.lock.lock(); let step = NG2Fake.fixedCaptureAdvance; NG2Fake.lock.unlock()
    // The reply of the capture that follows adds its own 2ms.
    if let deadline, NG2Fake.virtualClock() + step + 2_000_000 > deadline { return }
    Test174WindowSteps.shared.serve(step)
}
func test174_captureBoundary() {
    let steps = Test174WindowSteps.shared
    guard let id = steps.request() else { NG2Fake.performBoundaryClockChange(); return }
    var turn: Test171ControlDrained?
    let end = Date().addingTimeInterval(2)
    while Date() < end {
        NG2Fake.lock.lock()
        let change = NG2Fake.boundaryClockChange
        NG2Fake.boundaryClockChange = nil
        NG2Fake.lock.unlock()
        if let change { _ = steps.withdraw(); change(); return }
        if let turn {
            if turn.value { return }
        } else if !steps.isWanted {
            let ended = Test171ControlDrained()
            turn = ended
            runtime.testHandoverDrainNonMain { ended.set() }
        } else if let deadline = test174_unsentMoveDeadline(id) {
            test174_stepWithin(deadline)
        }
        Thread.sleep(forTimeInterval: 0.0005)
    }
    if steps.withdraw() { NG2Fake.performBoundaryClockChange() }
}
func alignInitialFixtureMove(_ id: String, withinWindow: Bool = false) {
    // Every caller uses the matching synthetic virtual clock (or its owned
    // motion-deadline wrapper). The real raster/perception/beat path now sees
    // the HUD at the exact fixed capture midpoint, independent of host load.
    NG2Fake.useFixedCaptureClock()
    Test174WindowSteps.shared.close()
    NG2RuntimeTestHooks.beforeControlTick = {
        let current = report(id)
        guard (current["beat_period_ns"]?.intValue ?? 0) > 0 &&
            !(current["events"]?.arrayValue ?? []).contains(where: { $0.objectValue?["kind"]?.intValue == 4 }) else { return }
        // Move the known world/clock together between complete captures. The
        // real planner then has about420ms until its own next dispatch point,
        // enough for a later capture boundary or a changed-frame observation.
        require(NG2Fake.changeClockAtCaptureBoundary {
            let now = NG2Fake.virtualClock()
            NG2Fake.lock.lock(); let epoch = NG2Fake.phaseBase; NG2Fake.lock.unlock()
            let period: UInt64 = 520_000_000
            let position = (now-epoch+150_000_000) % period
            NG2Fake.advance((period+100_000_000-position) % period)
            if withinWindow { Test174WindowSteps.shared.open(id) }
        }, "fixture_initial_alignment_capture_boundary")
        NG2RuntimeTestHooks.beforeControlTick = withinWindow ? { if Test174WindowSteps.shared.isWanted { test174_stepWithin(test174_unsentMoveDeadline(id)) } } : nil
    }
}
func scheduleFirstFixtureMove(_ run: String, holdingPause: Bool = false) {
    NG2RuntimeTestHooks.scheduleTicket = { id, callback in
        let current = report(run)
        let events = (current["events"]?.arrayValue ?? []).compactMap { $0.objectValue }
        guard let event = events.first(where: { $0["id"]?.intValue == Int(id) }) else { return false }
        if event["kind"]?.intValue == 4 && current["inputs"]?.intValue == 0 { callback(); return true }
        if holdingPause && event["kind"]?.intValue == 2 { NG2Fake.holdTicket(id, callback); return true }
        return false
    }
}

// Owner-only guard proofs must reach that guard before the independent
// watchdog cancels. Other watchdog tests and production behavior stay active.
final class TestOwnerWatchdogFence {
    private let id: String
    private let entered = DispatchSemaphore(value: 0)
    private let release = DispatchSemaphore(value: 0)
    private let returned = DispatchSemaphore(value: 0)
    private let lock = NSLock()
    private var claimed = false
    init(_ id: String) { self.id = id }
    func park() {
        NG2RuntimeTestHooks.afterWatchdogCheck = { [self] checkedID, _ in
            guard checkedID == id else { return }
            lock.lock(); let first = !claimed; claimed = true; lock.unlock()
            guard first else { return }
            entered.signal()
            require(release.wait(timeout: .now()+20) == .success,
                "owner_guard_watchdog_release_after_exact_test_gate")
            returned.signal()
        }
        // No run, fake, or fixture lock is held across this wait. The signal
        // follows one real healthy owner/session/heartbeat check for this ID.
        require(entered.wait(timeout: .now()+2) == .success,
            "owner_guard_exact_run_healthy_watchdog_check_is_parked")
    }
    func finish() {
        release.signal()
        require(returned.wait(timeout: .now()+2) == .success,
            "owner_guard_watchdog_callback_actually_returns")
        NG2RuntimeTestHooks.afterWatchdogCheck = nil
    }
}
