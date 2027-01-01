import Foundation

func permits(_ cancelled: Bool = false, generation: UInt64 = 1,
             current: UInt64 = 1, owner: Bool = true, foreground: Bool = true,
             locked: Bool = false, now: UInt64 = 100, earliest: UInt64 = 90,
             deadline: UInt64 = 110) -> Bool {
    NG2TicketGuard.permits(expectedGeneration: generation,
        currentGeneration: current, cancelled: cancelled, ownerActive: owner,
        foreground: foreground, locked: locked, now: now,
        notBefore: earliest, deadline: deadline)
}
func require(_ value: Bool, _ label: String) {
    if !value { print("FAIL \(label)"); exit(1) }
}
require(!permits(true), "cancelled_ticket_not_sent")
require(!permits(generation: 0, current: 0), "zero_generation_refused")
require(!permits(current: 2), "changed_generation_not_sent")
require(!permits(owner: false), "owner_pause_not_sent")
require(!permits(foreground: false), "foreground_changed_not_sent")
require(!permits(locked: true), "locked_not_sent")
require(!permits(now: 89), "early_not_sent")
require(!permits(now: 111), "late_not_sent")
require(!permits(earliest: 111), "reversed_interval_not_sent")
require(permits(now: 90), "earliest_inclusive")
require(permits(now: 110), "deadline_inclusive")
require(permits(), "valid_ticket")
require(!NG2TicketGuard.canReleaseLease(captureWorkerDone: false, captureOutstanding: true,
    mainOutstanding: false, legacyCaptures: 0), "timed_out_capture_holds_lease")
require(!NG2TicketGuard.canReleaseLease(captureWorkerDone: true, captureOutstanding: false,
    mainOutstanding: true, legacyCaptures: 0), "queued_main_holds_lease")
require(!NG2TicketGuard.canReleaseLease(captureWorkerDone: true, captureOutstanding: false,
    mainOutstanding: false, legacyCaptures: 1), "legacy_capture_holds_lease")
require(NG2TicketGuard.canReleaseLease(captureWorkerDone: true, captureOutstanding: false,
    mainOutstanding: false, legacyCaptures: 0), "drained_releases_lease")
require(NG2TicketGuard.authoritySampleIsFresh(start: 100, end: 100, now: 100), "authority_query_zero_duration")
require(NG2TicketGuard.authoritySampleIsFresh(start: 100, end: 101, now: 1_000_000_099), "authority_query_below_boundary")
require(NG2TicketGuard.authoritySampleIsFresh(start: 100, end: 101, now: 1_000_000_100), "authority_query_boundary_inclusive")
require(!NG2TicketGuard.authoritySampleIsFresh(start: 100, end: 101, now: 1_000_000_101), "authority_query_over_boundary")
require(!NG2TicketGuard.authoritySampleIsFresh(start: 100, end: 99, now: 101), "authority_query_reversed_interval")
require(!NG2TicketGuard.authoritySampleIsFresh(start: 100, end: 102, now: 101), "authority_query_future_end")
// PAUSE, the restart row, UP, DOWN, LEFT and RIGHT: the points of the core, and where they lie with the phone turned round.
let touches: [(core: (Double, Double), turned: (Double, Double))] = [((390, 448), (24, 448)), ((144, 448), (270, 448)),
    ((290, 838), (124, 58)), ((124, 838), (290, 58)), ((207, 49), (207, 847)), ((207, 838), (207, 58))]
require(touches.allSatisfy { NG2Touch.point(x: $0.core.0, y: $0.core.1, orientation: 8) == $0.core }, "touch_left_side_down_is_the_point_of_the_core")
require(touches.allSatisfy { NG2Touch.point(x: $0.core.0, y: $0.core.1, orientation: 1) == $0.core }, "touch_without_a_mark_is_the_point_of_the_core")
require(touches.allSatisfy { NG2Touch.point(x: $0.core.0, y: $0.core.1, orientation: 6) == $0.turned }, "touch_turned_round_is_the_opposite_point")
print("PASS 29 pure Swift ticket/drain/heartbeat/authority contracts; UIKit/device not executed")
