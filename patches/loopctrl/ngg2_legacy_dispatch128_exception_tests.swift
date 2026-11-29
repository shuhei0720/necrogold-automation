// Source-bound wrapper and original caller mappings are injected at the markers.
// Real Foundation NSException/DispatchWorkItem; procedural legacy bodies only.
import Foundation

func h128ExceptionCheck(_ condition: Bool, _ label: String) {
    if !condition { print("FAIL " + label); exit(1) }
}

// This observer verifies wrapper ownership, completion and denial. The actual
// production Runtime admission is exercised separately by its public cases.
final class NG2Runtime {
    static let shared = NG2Runtime()
    private let gate = NSLock()
    private var items: [DispatchWorkItem] = []
    var permits = true
    func registerLegacyStorageWork(_ item: DispatchWorkItem) -> Bool {
        gate.lock(); defer { gate.unlock() }
        guard permits else { return false }
        items.append(item); return true
    }
    func leaseError(_ method: String) -> JSONRPCError? { nil }
    func noLockHeld() -> Bool {
        guard gate.try() else { return false }; gate.unlock(); return true
    }
    func reset(_ allowed: Bool = true) { gate.lock(); items = []; permits = allowed; gate.unlock() }
    func count() -> Int { gate.lock(); defer { gate.unlock() }; return items.count }
    func allReturned() -> Bool {
        gate.lock(); let copied = items; gate.unlock()
        return copied.allSatisfy { $0.wait(timeout: .now()) == .success }
    }
}

final class H128ExceptionActionHandler {
    var bodyCalls = 0
    // H128_PRODUCTION_WRAPPER
    private func dispatchLegacyStorageBody(method: String, params: [String: JSONValue]?) -> ([String: JSONValue]?, JSONRPCError?) {
        h128ExceptionCheck(NG2Runtime.shared.noLockHeld(), "legacy128_no_registry_lock_across_legacy_body")
        bodyCalls += 1
        if method == "throw" {
            h128_raise_legacy_exception()
            return (nil, .internalError)
        }
        if method == "batch" {
            let m = "throw", stepParams: [String: JSONValue]? = nil
            var result: ([String: JSONValue]?, JSONRPCError?) = (nil, nil)
            // H128_ORIGINAL_BATCH_MAPPING
            return result
        }
        return (["main_thread": .bool(Thread.isMainThread)], nil)
    }
}

func h128OriginalTop(_ handler: H128ExceptionActionHandler, method: String) -> ([String: JSONValue]?, JSONRPCError?) {
    let params: [String: JSONValue]? = nil
    var result: ([String: JSONValue]?, JSONRPCError?) = (nil, nil)
    // H128_ORIGINAL_TOP_MAPPING
    h128ExceptionCheck(NG2Runtime.shared.noLockHeld(), "legacy128_no_registry_lock_across_outer_exception_mapping")
    return result
}

let selectedException128 = CommandLine.arguments.dropFirst().first ?? "top_level"
let handlerException128 = H128ExceptionActionHandler()
let expectedReason128 = "fixture-legacy-exception"
let expectedMessage128 = ("throw failed: " + expectedReason128
    + ". The element may be gone/off-screen/not hittable, or the UI changed — re-check with page_source and retry.")
switch selectedException128 {
case "top_level":
    let answer = h128OriginalTop(handlerException128, method: "throw")
    h128ExceptionCheck(answer.0 == nil && answer.1?.code == -32000
        && answer.1?.message == expectedMessage128 && answer.1?.data == nil,
        "legacy128_original_top_level_exception_shape_and_reason_are_preserved")
    h128ExceptionCheck(handlerException128.bodyCalls == 1 && NG2Runtime.shared.count() == 1
        && NG2Runtime.shared.allReturned(), "legacy128_item_really_returns_before_outer_exception_mapping")
case "nested_batch":
    let answer = h128OriginalTop(handlerException128, method: "batch")
    h128ExceptionCheck(answer.0 == nil && answer.1?.code == -32000 && answer.1?.message == expectedMessage128
        && answer.1?.data == ["outcome": .string("failed"), "retry_safe": .bool(true)],
        "legacy128_original_nested_batch_exception_shape_and_reason_are_preserved")
    h128ExceptionCheck(handlerException128.bodyCalls == 2 && NG2Runtime.shared.count() == 2
        && NG2Runtime.shared.allReturned(), "legacy128_both_nested_owned_items_really_return_after_exception")
case "original_thread":
    let done = DispatchSemaphore(value: 0)
    var answer: ([String: JSONValue]?, JSONRPCError?) = (nil, .internalError)
    DispatchQueue.global(qos: .userInitiated).async {
        answer = h128OriginalTop(handlerException128, method: "normal")
        done.signal()
    }
    h128ExceptionCheck(done.wait(timeout: .now() + 5) == .success,
        "legacy128_synchronous_wrapper_preserves_original_caller_thread")
    h128ExceptionCheck(answer.1 == nil && answer.0 == ["main_thread": .bool(false)]
        && NG2Runtime.shared.count() == 1 && NG2Runtime.shared.allReturned(),
        "legacy128_original_off_main_body_and_real_completion_are_preserved")
case "denied":
    NG2Runtime.shared.reset(false)
    let answer = h128OriginalTop(handlerException128, method: "throw")
    h128ExceptionCheck(answer.0 == nil && answer.1?.code == -32004
        && answer.1?.data == ["outcome": .string("not_sent"), "retry_safe": .bool(false)]
        && handlerException128.bodyCalls == 0 && NG2Runtime.shared.count() == 0,
        "legacy128_refused_registration_never_enters_body_or_raises_exception")
    for method in ["logs", "recent_logs", "is_locked"] {
        let diagnostic = h128OriginalTop(handlerException128, method: method)
        h128ExceptionCheck(diagnostic.1 == nil && diagnostic.0 == ["main_thread": .bool(true)],
            "legacy128_original_pure_diagnostic_bypass_is_preserved_" + method)
    }
    h128ExceptionCheck(handlerException128.bodyCalls == 3 && NG2Runtime.shared.count() == 0,
        "legacy128_only_three_original_pure_diagnostics_bypass_maintenance")
default:
    h128ExceptionCheck(false, "legacy128_known_exception_case")
}
print("PASS TEST128 legacy exception " + selectedException128)
