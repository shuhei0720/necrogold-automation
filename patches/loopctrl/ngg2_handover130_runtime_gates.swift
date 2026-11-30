// Runs after the immutable public TEST130 fixture's setup/catalog prefix.
func g130Wait(_ semaphore: DispatchSemaphore) -> Bool {
    let end = Date().addingTimeInterval(10)
    repeat {
        if semaphore.wait(timeout: .now()) == .success { return true }
        RunLoop.current.run(until: Date().addingTimeInterval(0.005))
    } while Date() < end
    return false
}
func g130Denied(_ answer: ([String: JSONValue]?, JSONRPCError?), _ label: String) {
    if let error = answer.1 { r130Check(error.code == -32094, label + "_busy_rpc") }
    else {
        let value = r130Payload(answer)
        r130Check(value["state"] == .string("blocked") && value["reason"] == .string("busy"), label + "_busy_status")
    }
}
func g130Success() {
    let value = r130Payload(r130Call("compressed_chunk", extras: r130Extras))
    r130Check(value["schema"] == .string("ngg2-storage-compressed-chunk-v1")
        && value["operation_id"] == .string(r130Operation) && value["inventory_sha256"] == .string(r130Inventory)
        && value["plain_bytes"] == .int(1024*1024), "gates_released_read_resumes")
}
if r130Case == "stream_busy" {
    r130Check(r130Runtime.beginStreamCapture(), "gate_stream_admitted_before_read")
    g130Denied(r130Call("compressed_chunk", extras: r130Extras), "active_stream_blocks_compressed_read")
    r130Runtime.endStreamCapture()
    g130Success()
} else if r130Case == "legacy_return" {
    let entered = DispatchSemaphore(value: 0), releaseBody = DispatchSemaphore(value: 0)
    let tail = DispatchSemaphore(value: 0), releaseTail = DispatchSemaphore(value: 0), complete = DispatchSemaphore(value: 0)
    let item = DispatchWorkItem {
        entered.signal(); _ = releaseBody.wait(timeout: .now() + 15)
        tail.signal(); _ = releaseTail.wait(timeout: .now() + 15)
    }
    r130Check(r130Runtime.registerLegacyStorageWork(item), "legacy_worker_registered_before_enqueue")
    DispatchQueue.global().async(execute: item)
    r130Check(g130Wait(entered), "legacy_actual_worker_entered")
    g130Denied(r130Call("compressed_chunk", extras: r130Extras), "legacy_body_blocks_compressed_read")
    releaseBody.signal(); r130Check(g130Wait(tail), "legacy_body_done_but_tail_entered")
    r130Check(item.wait(timeout: .now()) == .timedOut, "legacy_tail_not_actual_return")
    g130Denied(r130Call("compressed_chunk", extras: r130Extras), "legacy_actual_tail_blocks_compressed_read")
    item.notify(queue: .global()) { complete.signal() }
    releaseTail.signal(); r130Check(g130Wait(complete), "legacy_actual_dispatch_completion")
    g130Success()
} else if r130Case == "read_exclusive" {
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), returned = DispatchSemaphore(value: 0)
    let answerLock = NSLock()
    var answer: ([String: JSONValue]?, JSONRPCError?)?
    NG2RuntimeHandoverTestHooks.afterExclusiveAdmission = { entered.signal(); _ = release.wait(timeout: .now() + 15) }
    DispatchQueue.global().async {
        let result = r130Call("compressed_chunk", extras: r130Extras)
        answerLock.lock(); answer = result; answerLock.unlock(); returned.signal()
    }
    r130Check(g130Wait(entered), "compressed_read_actual_exclusive_entered")
    r130Check(r130Runtime.hasLease && !r130Runtime.beginStreamCapture(), "compressed_read_owns_short_exclusive")
    g130Denied(r130Call("compressed_chunk", extras: r130Extras), "second_compressed_read_cannot_overlap")
    let start = r130Runtime.handle(method: "necro_native_start", params: ["run_id": .string(h128ID(1_300_099)),
        "profile": .string("normal-1-1-irregular-v1"), "continuous_campaign": .bool(true), "_necro_owner": .string("fixture-owner")])
    r130Check(start.1?.code == -32095, "game_start_cannot_overlap_compressed_read")
    NG2RuntimeHandoverTestHooks.afterExclusiveAdmission = nil; release.signal()
    r130Check(g130Wait(returned), "compressed_read_actual_returned")
    answerLock.lock(); let result = answer; answerLock.unlock()
    r130Check(result != nil && result!.1 == nil
        && r130Payload(result!)["schema"] == .string("ngg2-storage-compressed-chunk-v1"), "held_read_returns_valid_new_payload")
    r130Check(!r130Runtime.hasLease && r130Runtime.beginStreamCapture(), "compressed_read_defer_releases_exclusive")
    r130Runtime.endStreamCapture(); g130Success()
} else { r130Check(false, "unknown_gate_case") }
r130Check(try h128Originals(r130Root) == r130Before, "gated_reads_keep_all_original_bytes_modes")
r130Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0 && NG2Fake.paths().isEmpty,
    "gated_reads_issue_no_capture_activation_touch_or_gesture")
print("PASS TEST130 handover Runtime gates " + r130Case)
