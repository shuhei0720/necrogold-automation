import Foundation

// NG-G2 pure ticket boundary. Baseline assertion Red was observed in
// Actions run42332613748 before this implementation.
enum NG2TicketGuard {
    static func permits(expectedGeneration: UInt64, currentGeneration: UInt64,
                        cancelled: Bool, ownerActive: Bool, foreground: Bool,
                        locked: Bool, now: UInt64, notBefore: UInt64,
                        deadline: UInt64) -> Bool {
        return expectedGeneration != 0 && expectedGeneration == currentGeneration
            && !cancelled && ownerActive && foreground && !locked
            && notBefore <= deadline && now >= notBefore && now <= deadline
    }
    static func authoritySampleIsFresh(start: UInt64, end: UInt64, now: UInt64) -> Bool {
        start > 0 && end >= start && now >= end && now - start <= 1_000_000_000
    }
    static func canReleaseLease(captureWorkerDone: Bool, captureOutstanding: Bool,
                                mainOutstanding: Bool, legacyCaptures: Int) -> Bool {
        captureWorkerDone && !captureOutstanding && !mainOutstanding && legacyCaptures == 0
    }
}

/// The core gives its touch points for the game with the left side of the
/// phone down: EXIF mark 8 of a picture. iOS turns the game with the phone,
/// and a touch point stays on the glass. So with the phone turned round, when
/// the pictures say 6, every button is at the opposite point of the glass.
enum NG2Touch {
    static func point(x: Double, y: Double, orientation: Int) -> (x: Double, y: Double) {
        orientation == 6 ? (414 - x, 896 - y) : (x, y)
    }
}
