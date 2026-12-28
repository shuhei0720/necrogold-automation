// What only a check can ask or set. The checkers append this file to NG2Runtime.swift.

/// A failed check ends the case; what the case shows of its state is printed before.
var fixtureFailureSnapshot: (() -> [String: JSONValue])?
func require(_ condition: Bool, _ name: String) {
    if !condition {
        if let diagnostic = fixtureFailureSnapshot?(), let bytes = try? JSONEncoder().encode(diagnostic),
            let line = String(data: bytes, encoding: .utf8) { print("DIAGNOSTIC runtime_fixture " + line) }
        print("FAIL \(name)"); exit(1)
    }
}
func pump(_ name: String, timeout: Double = 5, _ condition: () -> Bool) {
    let end = Date().addingTimeInterval(timeout)
    while !condition() && Date() < end { RunLoop.current.run(until: Date().addingTimeInterval(0.005)) }
    require(condition(), name)
}

extension NG2Runtime {
    // Readers ------------------------------------------------------------------

    /// The run in play or at its end, else one kept for its export or read back.
    private func testRun(_ id: String) -> NG2Run? {
        lock.ng2Locked { () -> NG2Run? in
            guard let run = current, run.id == id else { return recoveredCycles[id] }
            let unread = run.lock.ng2Locked { run.cycle.spool == nil && run.terminal && !run.lease }
            return unread ? recoveredCycles[id] ?? run : run
        }
    }
    /// What the core last said, as the records hold it, and the state of the run around it.
    func testReport(_ id: String) -> [String: JSONValue] {
        guard let run = testRun(id) else { return [:] }
        let snapshot = run.lock.ng2Locked { run.controllerSnapshot }
        var report = snapshot.map { encodeSnapshot($0) }
            ?? ["events": .array([]), "recovery": encodeRecovery(NG2ControllerRecoveryStatus(), records: [])]
        let campaign = run.campaign.map { root in root.gate.ng2Locked { root.lease } } ?? false
        run.lock.ng2Locked {
            var kept = run.pinned
            for frame in run.images + [run.initial, run.found].compactMap({ $0 }) { kept[frame.id] = frame }
            report["captures"] = .array(kept.values.sorted { $0.id < $1.id }.map { frame in
                .object(["id": number(frame.id), "start_ns": number(frame.start), "end_ns": number(frame.end),
                    "analysis_end_ns": number(frame.analysisEnd), "completed_prefix_start": number(frame.startPrefix),
                    "completed_prefix_end": number(frame.prefix), "stable": .bool(frame.stable),
                    "inflight_start": .bool(frame.startInFlight), "inflight_end": .bool(frame.endInFlight),
                    "source_width": .int(frame.rasterTrace.sourceWidth), "source_height": .int(frame.rasterTrace.sourceHeight),
                    "orientation": .int(Int(frame.rasterTrace.orientation))])
            })
            report["recent_capture_ids"] = .array(run.images.map { number($0.id) })
            report["pinned_capture_ids"] = .array(run.pinned.keys.sorted().map { number($0) })
            report["recorded_capture_ids"] = .array(selectedExportFrames(run).map { number($0.id) })
            report["analyzed_capture_count"] = number(run.analyzedFrames)
            report["cancel_requested"] = .bool(run.cancelReason != 0)
            report["capture_outstanding"] = .bool(run.captureOutstanding)
            report["main_ticket_outstanding"] = .bool(run.mainOutstanding)
            report["last_record_begun"] = .bool(run.cycle.terminalPersistenceStarted)
            report["native_inflight"] = .bool(run.inFlight)
            report["ui_frozen"] = .bool(run.uiFrozen)
            report["ended"] = .bool(run.terminal && !run.lease)
            report["workers_drained"] = .bool(!run.lease && !campaign)
            report["capture_failure"] = run.captureFailure.map { .object($0) } ?? .null
            report["dispatch_failure"] = run.dispatchFailure.map { .object($0) } ?? .null
        }
        return report
    }
    /// The state the export starts from. For a run that is only in the storage
    /// this asks for its manifest, which reads it back, as the app does.
    func testStatus(_ id: String) -> ([String: JSONValue]?, JSONRPCError?) {
        if let run = testRun(id), run.lock.ng2Locked({ run.cycle.spool != nil || !run.terminal || run.lease }) {
            return (cyclePayload(run), nil)
        }
        let answer = handle(method: "necro_native_irregular",
            params: ["run_id": .string(id), "mode": .string("manifest"), Self.ownerParam: .string(Self.appOwner)])
        return (nil, answer.1 ?? JSONRPCError(code: -32094, message: "read back", data: nil))
    }
    /// The heartbeats of a campaign and of the run it plays, and its deadline.
    func testHeartbeats(_ rootID: String) -> [UInt64]? {
        guard let root = lock.ng2Locked({ campaigns[rootID] }) else { return nil }
        return root.gate.ng2Locked {
            guard let active = root.active else { return nil }
            return active.lock.ng2Locked { [root.heartbeat, active.heartbeat, root.deadline] }
        }
    }
    /// The pictures a run holds in memory; nil when nothing holds the run.
    func testRetainedIDs(_ id: String) -> [String: [UInt64]]? {
        let ended = lock.ng2Locked { campaigns.values.compactMap { $0.active }.first { $0.id == id } }
        guard let run = testRun(id) ?? ended else { return nil }
        let boundary = run.restartYield
        return run.lock.ng2Locked {
            ["pinned": run.pinned.keys.sorted(), "irregular": run.irregular.frames.keys.sorted(),
             "cycle": run.cycle.frames.keys.sorted(), "recent": run.images.map { $0.id },
             "initial_found": [run.initial?.id, run.found?.id].compactMap { $0 },
             "latest": [run.latest?.id].compactMap { $0 },
             "restart": (boundary.classificationFrames + boundary.goodsFrames + [boundary.firstFloor].compactMap { $0 }).map { $0.id },
             "capture_pipeline": run.capturePipelineIDs.sorted()]
        }
    }
    /// How far the first pictures behind a restart are.
    func testRestartYield(_ id: String) -> [String: JSONValue]? {
        guard let run = testRun(id) else { return nil }
        let boundary = run.restartYield
        return run.lock.ng2Locked {
            ["basis_pending": .bool(boundary.companion.pending == 1), "C_ready": .bool(boundary.companion.ready == 1),
             "C_invalid": .bool(boundary.companion.invalid != 0),
             "first_floor_capture_id": number(boundary.firstFloor?.id ?? 0),
             "first_goods_capture_id": number(boundary.firstGoods?.id ?? 0),
             "first_partial_capture_id": number(boundary.firstPartial?.id ?? 0),
             "first_full_capture_id": number(boundary.firstFull?.id ?? 0),
             "submitted_goods_ids": .array(boundary.submittedGoodsIDs.sorted().map { number($0) }),
             "first_goods_raw_sha256": boundary.firstGoods.map { .string(NG2CycleWire.hash($0.rgba)) } ?? .null,
             "first_goods_submitted": .bool(boundary.firstGoods != nil && boundary.firstGoodsSubmitted),
             "drain_token_count": .int(run.cycle.classificationDrainTokens.count),
             "capture_paused": .bool(boundary.capturePaused), "control_ready": .bool(boundary.controlReady),
             "capture_control_token_count": .int(boundary.captureControlTokens.count),
             "unique_retained_frame_count": .int(restartYieldRetainedIDsLocked(run).count),
             "classification_source_ids": .array(boundary.classificationSources.keys.sorted().map { number($0) }),
             "epoch_restart_id": number(boundary.epoch?.restart ?? 0)]
        }
    }
    /// The kept pixels of these captures; nil when one of them is not kept.
    func testKeptPixels(_ id: String, captureIDs: [UInt64]) -> [UInt64: Data]? {
        guard let run = testRun(id) else { return nil }
        let frames = run.lock.ng2Locked {
            captureIDs.compactMap { capture in run.pinned[capture] ?? run.images.first(where: { $0.id == capture })
                ?? run.restartYield.classificationSources[capture]?.frame }
        }
        guard frames.count == captureIDs.count else { return nil }
        return Dictionary(frames.map { ($0.id, $0.rgba) }, uniquingKeysWith: { first, _ in first })
    }
    static var testFrameStride: Int { MemoryLayout<NG2Frame>.stride }

    // Setters ------------------------------------------------------------------

    /// Everything that was queued before has run, except on the main thread.
    func testAfterQueuedWork(_ completed: @escaping () -> Void) {
        controlQueue.async {
            self.classificationQueue.async {
                self.persistenceQueue.async { self.persistenceQueue.async { completed() } }
            }
        }
    }
    /// The app is closed and opened again: only what is in the storage is left.
    func testRestartApp() {
        lock.ng2Locked {
            current = nil; campaigns = [:]; recoveredCycles = [:]; cycleRecoveryFailures = [:]
            receipts = [:]; receiptOrder = []; seen = []; unpublishedCycles = []; poisoned = false
            storageRecoveryBlocked = false; cycleScanStarted = false; cycleScanState = "pending"
        }
    }
    func testGeneration(_ id: String, advance: Bool = false) -> UInt64? {
        guard let run = testRun(id) else { return nil }
        return run.lock.ng2Locked {
            if advance { run.generation &+= 1 }
            return run.generation
        }
    }
    @discardableResult
    func testCommitFailure(_ id: String, generation: UInt64, captureID: UInt64,
                           start: UInt64, end: UInt64, failure: NG2Raster.Failure) -> Bool {
        guard let run = testRun(id) else { return false }
        return commitCaptureFailure(run, generation: generation, id: captureID, start: start, end: end, failure: failure)
    }
    /// Called at the last gate of the main thread, while controlQueue waits for that call.
    func testCancelInCore(_ id: String) {
        guard let run = testRun(id), let core = run.core else { return }
        ng2_controller_cancel(core, Self.now(), 1)
    }
    /// The end of a run as its watchdog sets it: at once, on the caller's thread.
    /// A request to cancel first passes the control queue.
    func testCancelRun(_ id: String) { testRun(id)?.cancel(2) }
    func testRecordDispatchFailure(_ id: String, generation: UInt64, command: NG2Command,
                                   start: UInt64, end: UInt64, entry: UInt64, now: UInt64, code: String) {
        guard let run = testRun(id) else { return }
        run.lock.ng2Locked {
            recordDispatchFailure(run, command, generation: generation,
                authority: AuthoritySample(start: start, end: end, foreground: true), entry: entry, now: now, code: code)
        }
    }
    private static func testCopy(_ source: NG2Frame, id: UInt64) -> NG2Frame {
        NG2Frame(id: id, start: source.start, end: source.end, decodeEnd: source.decodeEnd, generation: source.generation,
            analysisStart: source.analysisStart, analysisEnd: source.analysisEnd, analysis: source.analysis,
            startPrefix: source.startPrefix, prefix: source.prefix, startInFlight: source.startInFlight,
            endInFlight: source.endInFlight, stable: source.stable, rgba: source.rgba, rasterTrace: source.rasterTrace,
            encodedBytes: source.encodedBytes, diagnosticOrientation: source.diagnosticOrientation)
    }
    /// Every place for a kept picture is taken, by copies of the last one or
    /// not: does one more find a place, and does no protected one lose its own?
    func testRestartYieldPinPressure(_ id: String, protectAll: Bool) -> [String: JSONValue]? {
        guard let run = testRun(id) else { return nil }
        return run.lock.ng2Locked {
            guard let source = run.images.last else { return nil }
            let original = run.pinned
            defer { run.pinned = original }
            run.pinned.removeAll()
            for index in 0..<Self.evidencePinLimit {
                let capture = UInt64(1_000_000 + index)
                run.pinned[capture] = Self.testCopy(source, id: capture)
            }
            let before = Set(run.pinned.keys)
            let protected = protectAll ? before.union([source.id]) : Set([source.id])
            let accepted = reserveRestartYieldPinLocked(run, frame: source, protected: protected)
            return ["accepted": .bool(accepted), "pin_count": .int(run.pinned.count),
                    "evicted": .int(before.subtracting(run.pinned.keys).count),
                    "protected_preserved": .bool(protected.subtracting([source.id]).isSubset(of: Set(run.pinned.keys))),
                    "incoming_retained": .bool(run.pinned[source.id] != nil)]
        }
    }

    // The pictures a run keeps -------------------------------------------------
    // One run without a game: the pictures are clones of one that is given, and
    // each state of the core is written by hand.  What is checked is the real
    // choice of the pictures that are kept and written into the last record.

    func testKeepingRun(_ id: String, rgba: Data) -> Bool {
        let analysis = NG2Analysis()
        guard rgba.withUnsafeBytes({ ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress, rgba.count,
            NG2Raster.stride, analysis.scene) }) == 0 else { return false }
        let now = Self.now(), run = NG2Run(owner: Self.appOwner, id: id, now: now)
        run.images = [NG2Frame(id: 1, start: now, end: now+1_000, decodeEnd: now+1_100, generation: 1,
            analysisStart: now+1_200, analysisEnd: now+1_300, analysis: analysis, startPrefix: 0, prefix: 0,
            startInFlight: false, endInFlight: false, stable: true, rgba: rgba,
            rasterTrace: NG2Raster.Trace(sourceWidth: 896, sourceHeight: 414, orientation: 1, sourceNs: 0, drawNs: 0,
                orientNs: 0, scaleNs: 0, copyPixels: 0), encodedBytes: 0, diagnosticOrientation: nil)]
        run.initial = run.images[0]
        run.terminal = true; run.stopped = true; run.lease = false; run.captureWorkerDone = true
        lock.ng2Locked { current = run }
        return true
    }
    /// Six decisions of the core in a row, of the run above.
    func testKeptComparisons(_ id: String, pinned: [UInt64]?, recent: [UInt64], initial: UInt64, found: UInt64 = 0,
                             terminal: UInt64, changes: [NG2ControllerSceneChange], moves: [UInt64]) -> Bool {
        controlQueue.sync {
            guard let run = testRun(id), run.core == nil, let core = ng2_controller_create_cycle(Self.now()) else { return false }
            run.core = core
            defer { NG2RuntimeEvidenceTestHooks.snapshot = nil; ng2_controller_destroy(core); run.core = nil }
            let source: NG2Frame? = run.lock.ng2Locked {
                guard let original = selectedExportFrames(run).first else { return nil }
                if let pinned { run.pinned = Dictionary(uniqueKeysWithValues: pinned.map { ($0, Self.testCopy(original, id: $0)) }) }
                run.images = recent.map { Self.testCopy(original, id: $0) }
                run.initial = initial == 0 ? nil : Self.testCopy(original, id: initial)
                run.found = found == 0 ? nil : Self.testCopy(original, id: found)
                return original
            }
            guard source != nil else { return false }
            var status = NG2ControllerStatus(); status.terminal = terminal == 0 ? 0 : 1; status.last_capture_id = terminal
            let events = moves.enumerated().map { index, capture -> NG2ControllerEvent in
                var event = NG2ControllerEvent(); event.command.id = UInt64(index+1)
                event.command.kind = 4; event.command.source_capture_id = capture
                return event
            }
            NG2RuntimeEvidenceTestHooks.snapshot = (events, changes)
            cache(run, status)
            return true
        }
    }
    func test081SeedDecision(_ id: String, level: Int32, source: UInt64, command: UInt64,
                             rgba: Data, variant: String = "valid", deferred: Bool = true) -> Bool {
        let analysis = NG2Analysis()
        let analyzed = rgba.withUnsafeBytes {
            ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress, rgba.count,
                            NG2Raster.stride, analysis.scene)
        }
        guard analyzed == 0, analysis.scene.pointee.state == 2,
              analysis.scene.pointee.gold_state == 1, analysis.scene.pointee.goods == 0 else { return false }
        if variant == "state" { analysis.scene.pointee.state = 1 }
        if variant == "gold" { analysis.scene.pointee.gold_state = 2 }
        if variant == "goods" { analysis.scene.pointee.goods = 2 }
        return controlQueue.sync {
            guard let run = testRun(id), run.core == nil,
                  let core = ng2_controller_create_cycle(Self.now()) else { return false }
            run.core = core
            defer { NG2RuntimeEvidenceTestHooks.snapshot = nil; ng2_controller_destroy(core); run.core = nil }
            let prefix = command-1
            let prepared = run.lock.ng2Locked { () -> Bool in
                guard let original = selectedExportFrames(run).first else { return false }
                let frame = NG2Frame(id: source, start: original.start, end: original.end,
                    decodeEnd: original.decodeEnd, generation: variant == "generation" ? run.generation+1 : run.generation,
                    analysisStart: original.analysisStart, analysisEnd: original.analysisEnd, analysis: analysis,
                    startPrefix: variant == "start_prefix" ? prefix+1 : prefix,
                    prefix: variant == "prefix" ? prefix+1 : prefix,
                    startInFlight: variant == "inflight", endInFlight: variant == "end_inflight", stable: variant != "unstable",
                    rgba: rgba, rasterTrace: original.rasterTrace, encodedBytes: original.encodedBytes,
                    diagnosticOrientation: original.diagnosticOrientation)
                run.images = variant == "missing" ? [] : [frame]
                return true
            }
            guard prepared else { return false }
            var status = NG2ControllerStatus()
            status.input_state = 1; status.current_command_id = command; status.last_completed_id = prefix
            status.restarts = level
            if variant == "reason" { status.reason = 10 }
            if variant == "goods" { status.goods = 1 }
            if variant == "terminal" { status.terminal = 1 }
            if variant == "input" { status.input_state = 3 }
            if variant == "current" { status.current_command_id = command+1 }
            var event = NG2ControllerEvent(); event.command.id = command
            event.command.kind = variant == "kind" ? 4 : 2
            event.command.source_capture_id = source
            if variant == "started" { event.begin_ns = 1 }
            if variant == "outcome" { event.outcome = 2 }
            NG2RuntimeEvidenceTestHooks.snapshot = ([event], [])
            let saved = run.lock.ng2Locked { () -> (Int32, Bool, Bool, UInt64) in
                let result = (run.cancelReason, run.stopped, run.terminal, run.prefix)
                run.cancelReason = variant == "cancelled" ? 2 : 0
                run.stopped = variant == "stopped"; run.terminal = false; run.prefix = prefix
                return result
            }
            RemoteSession.shared.paused = variant == "owner"
            cache(run, status, retainEvidence: !deferred)
            RemoteSession.shared.paused = false
            run.lock.ng2Locked {
                run.cancelReason = saved.0; run.stopped = saved.1; run.terminal = saved.2; run.prefix = saved.3
            }
            // A terminal snapshot cannot create a new negative judgment.
            status = NG2ControllerStatus(); status.terminal = 1; status.last_capture_id = 1
            cache(run, status)
            return true
        }
    }
    func test081PressureDecisions(_ id: String) -> Bool {
        return controlQueue.sync {
            guard let run = testRun(id), run.core == nil,
                  let core = ng2_controller_create_cycle(Self.now()) else { return false }
            run.core = core
            defer { NG2RuntimeEvidenceTestHooks.snapshot = nil; ng2_controller_destroy(core); run.core = nil }
            guard let original = run.lock.ng2Locked({ selectedExportFrames(run).first }) else { return false }
            func clone(_ capture: UInt64) -> NG2Frame {
                if let retained = run.pinned[capture] ?? run.images.first(where: { $0.id == capture }) { return retained }
                return Self.testCopy(original, id: capture)
            }
            func move(_ source: UInt64) -> NG2ControllerEvent {
                var event = NG2ControllerEvent(); event.command.id = 600+source
                event.command.kind = 4; event.command.source_capture_id = source; return event
            }
            // Preserve the previously retained map. Fill and churn ordinary
            // evidence via real cache/pin eviction, rather than erasing pins.
            var status = NG2ControllerStatus()
            for capture in UInt64(200)...UInt64(230) {
                run.lock.ng2Locked { run.images = [clone(capture)] }
                NG2RuntimeEvidenceTestHooks.snapshot = ([move(capture)], [])
                cache(run, status)
            }
            run.lock.ng2Locked { run.images = [clone(14)]; run.found = clone(201) }
            NG2RuntimeEvidenceTestHooks.snapshot = ([move(14)], []); cache(run, status)
            run.lock.ng2Locked { run.images = [10, 11, 12, 13].map { clone(UInt64($0)) } }
            let changes = [(UInt64(8), UInt64(9)), (10, 11), (12, 13)].map { source, observed -> NG2ControllerSceneChange in
                var row = NG2ControllerSceneChange(); row.source_capture_id = source; row.observed_capture_id = observed
                return row
            }
            NG2RuntimeEvidenceTestHooks.snapshot = ([move(14)], changes); cache(run, status)
            run.lock.ng2Locked {
                run.images = [15, 16, 17, 18].map { clone(UInt64($0)) }
                run.analyzedFrames = max(run.analyzedFrames, 100)
            }
            status.terminal = 1; status.last_capture_id = 15; cache(run, status)
            return true
        }
    }
    // Seed two coherent HOST-only snapshots and an original raster. Actual
    // Runtime transition validation, pin pressure and public export run; no
    // controller decision, touch or game response is fabricated as acceptance.
    func test091SeedInitialRejection(_ id: String, source: UInt64 = 174,
                                     rejected: UInt64 = 175, command: UInt64 = 14,
                                     rgba: Data, variant: String = "valid",
                                     deferred: Bool = false, recovering: Bool = false) -> Bool {
        let analysis = NG2Analysis()
        let analyzed = rgba.withUnsafeBytes {
            ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress, rgba.count,
                            NG2Raster.stride, analysis.scene)
        }
        guard analyzed == 0, analysis.scene.pointee.state == 2 else { return false }
        let authorityAnalysis = NG2Analysis()
        let authorityAnalyzed = rgba.withUnsafeBytes {
            ng2_analyze_rgba($0.bindMemory(to: UInt8.self).baseAddress, rgba.count,
                            NG2Raster.stride, authorityAnalysis.scene)
        }
        guard authorityAnalyzed == 0, authorityAnalysis.scene.pointee.state == 2,
              authorityAnalysis.scene.pointee.gold_state == 1, authorityAnalysis.scene.pointee.goods == 0 else { return false }
        if variant == "source_state" { authorityAnalysis.scene.pointee.state = 1 }
        if variant == "source_gold" { authorityAnalysis.scene.pointee.gold_state = 2 }
        if variant == "source_goods" { authorityAnalysis.scene.pointee.goods = 1 }
        // This transition need not have a SceneDetail/cell-change record.
        // A GOLD-state-only rejection must retain its original raster too.
        if variant == "gold_only" { analysis.scene.pointee.gold_state = 2 }
        return controlQueue.sync {
            guard let run = testRun(id), run.core == nil,
                  let core = ng2_controller_create_cycle(Self.now()) else { return false }
            run.core = core
            defer { NG2RuntimeEvidenceTestHooks.snapshot = nil; ng2_controller_destroy(core); run.core = nil }
            let prefix = command-1
            var authorityStart: UInt64 = 0, authorityEnd: UInt64 = 0
            let prepared = run.lock.ng2Locked { () -> Bool in
                guard let original = selectedExportFrames(run).first else { return false }
                let start = original.end+1, end = original.end+1_000
                authorityStart = original.start; authorityEnd = original.end
                let frame = NG2Frame(id: rejected, start: start, end: end,
                    decodeEnd: end+1, generation: variant == "generation" ? run.generation+1 : run.generation,
                    analysisStart: end+2, analysisEnd: end+3, analysis: analysis,
                    startPrefix: variant == "start_prefix" ? prefix+1 : prefix,
                    prefix: variant == "prefix" ? prefix+1 : prefix,
                    startInFlight: variant == "start_inflight", endInFlight: variant == "end_inflight",
                    stable: variant != "unstable", rgba: rgba, rasterTrace: original.rasterTrace,
                    encodedBytes: original.encodedBytes, diagnosticOrientation: original.diagnosticOrientation)
                let authority = NG2Frame(id: source, start: original.start, end: original.end,
                    decodeEnd: original.decodeEnd, generation: variant == "source_generation" ? run.generation+1 : run.generation,
                    analysisStart: original.analysisStart, analysisEnd: original.analysisEnd,
                    analysis: authorityAnalysis, startPrefix: variant == "source_start_prefix" ? prefix+1 : prefix,
                    prefix: variant == "source_prefix" ? prefix+1 : prefix,
                    startInFlight: variant == "source_start_inflight", endInFlight: variant == "source_end_inflight",
                    stable: variant != "source_unstable", rgba: rgba, rasterTrace: original.rasterTrace,
                    encodedBytes: original.encodedBytes, diagnosticOrientation: original.diagnosticOrientation)
                run.images = variant == "missing" ? [authority] : variant == "source_missing" ? [frame] : [authority, frame]
                return true
            }
            guard prepared else { return false }
            let saved = run.lock.ng2Locked { () -> (Int32, Bool, Bool, Bool, UInt64) in
                let result = (run.cancelReason, run.stopped, run.terminal, run.inFlight, run.prefix)
                run.cancelReason = 0; run.stopped = false; run.terminal = false; run.inFlight = false; run.prefix = prefix
                return result
            }
            var queued = NG2ControllerStatus()
            queued.input_state = variant == "old_input" ? 3 : 1
            queued.current_command_id = variant == "old_current" ? command+1 : command
            queued.last_completed_id = prefix; queued.inputs = 7; queued.restarts = 11
            queued.last_capture_id = variant == "capture_order" ? rejected : source
            queued.last_capture_start_ns = authorityStart; queued.last_capture_end_ns = authorityEnd
            if variant == "old_reason" { queued.reason = 17 }
            if variant == "old_lead" { queued.lead_confirmed = 1 }
            if variant == "old_x" { queued.x = 1 }
            var pending = NG2ControllerEvent(); pending.command.id = command
            pending.command.kind = variant == "old_kind" ? 2 : 4
            pending.command.source_capture_id = variant == "source_zero" ? 0 : source
            pending.command.source_start_ns = authorityStart+(variant == "old_source_start" ? 1 : 0)
            pending.command.direction = 1; pending.command.x = -1; pending.command.ordinal = 1
            if variant == "old_started" { pending.begin_ns = 1 }
            if variant == "old_outcome" { pending.outcome = 2 }
            NG2RuntimeEvidenceTestHooks.snapshot = ([pending], [])
            let previous = variant == "no_transition" ? nil : cache(run, queued, retainEvidence: false)
            var stopped = queued
            stopped.reason = recovering ? 0 : 17; stopped.input_state = 0; stopped.current_command_id = 0
            stopped.last_capture_id = variant == "capture_id" ? rejected+1 : rejected
            let frame = run.lock.ng2Locked { run.images.first { $0.id == rejected } }
            // Missing evidence still has a coherent recorded capture interval.
            stopped.last_capture_start_ns = frame?.start ?? 100
            stopped.last_capture_end_ns = frame?.end ?? 200
            if variant == "capture_start" { stopped.last_capture_start_ns += 1 }
            if variant == "capture_end" { stopped.last_capture_end_ns += 1 }
            if variant == "last_completed" { stopped.last_completed_id += 1 }
            if variant == "input_changed" { stopped.inputs += 1 }
            if variant == "moves" { stopped.moves = 1 }
            if variant == "lead" { stopped.lead_confirmed = 1 }
            if variant == "x" { stopped.x = 1 }
            if variant == "y" { stopped.y = 1 }
            if variant == "current" { stopped.current_command_id = command }
            if variant == "input" { stopped.input_state = 1 }
            if variant == "reason" { stopped.reason = 10 }
            if variant == "terminal" { stopped.terminal = 1 }
            var failed = pending
            failed.command.id = variant == "event_id" ? command+1 : command
            failed.command.kind = variant == "kind" ? 2 : 4
            failed.command.source_capture_id = variant == "source_id" ? rejected : source
            if variant == "command_ordinal" { failed.command.ordinal += 1 }
            if variant == "command_target" { failed.command.target_ns += 1 }
            if variant == "command_not_before" { failed.command.not_before_ns += 1 }
            if variant == "command_deadline" { failed.command.deadline_ns += 1 }
            if variant == "command_source_start" { failed.command.source_start_ns += 1 }
            if variant == "command_phase_sample" { failed.command.phase_sample_ns += 1 }
            if variant == "command_direction" { failed.command.direction = 2 }
            if variant == "command_x" { failed.command.x = 1 }
            if variant == "command_y" { failed.command.y = 1 }
            failed.begin_ns = variant == "started" ? 1 : 0
            failed.end_ns = frame?.end ?? 200
            failed.outcome = variant == "outcome" ? 2 : 3
            failed.reason = variant == "event_reason" ? 10 : 17
            if variant == "event_end" { failed.end_ns += 1 }
            if variant == "cancelled" { run.lock.ng2Locked { run.cancelReason = 2 } }
            if variant == "stopped" { run.lock.ng2Locked { run.stopped = true } }
            if variant == "run_inflight" { run.lock.ng2Locked { run.inFlight = true } }
            RemoteSession.shared.paused = variant == "owner"
            NG2RuntimeEvidenceTestHooks.snapshot = ([failed], [])
            cache(run, stopped, retainEvidence: !deferred)
            // An older deferred snapshot must not replace this capture's pin.
            if let previous { retainEvidence(run, previous) }
            RemoteSession.shared.paused = false
            run.lock.ng2Locked {
                run.cancelReason = saved.0; run.stopped = saved.1; run.terminal = saved.2
                run.inFlight = saved.3; run.prefix = saved.4
            }
            var terminal = NG2ControllerStatus(); terminal.terminal = 1; terminal.last_capture_id = 1
            cache(run, terminal)
            return true
        }
    }
    // Negative setup only: no controller decision, input or outcome is made.
    func test092ChangeInitialCapture(_ id: String, field: String) -> Bool {
        guard let run = lock.ng2Locked({ current }), run.id == id else { return false }
        return run.lock.ng2Locked {
            guard !run.stopped, run.cancelReason == 0 else { return false }
            if field == "prefix" { run.prefix = 1 }
            else if field == "inflight" { run.inFlight = true }
            else if field == "pid" { run.expectedPID = 0 }
            else { return false }
            return true
        }
    }
    // The pair of pictures of a first step that was taken back is kept while the
    // pictures of other decisions leave room, and is the first to go when they do not.
    func test101Retention(_ root: URL) throws {
        let oldPriority: Set<UInt64> = Set([15,201,10,11,12,13,14,437,40,41,42] + Array(24...35))
        require(oldPriority.count == 23, "retention101_old_priority_inventory")
        let base = Self.now() - 2_000_000
        func frame(_ id: UInt64, generation: UInt64 = 1, prefix: UInt64 = 7) -> NG2Frame {
            let analysis = NG2Analysis()
            analysis.scene.pointee.abi_version = 1
            analysis.scene.pointee.struct_size = UInt32(MemoryLayout<NG2Scene>.size)
            analysis.scene.pointee.state = 2; analysis.scene.pointee.gold_state = 1
            var raw = Data(repeating: 255, count: 896*414*4)
            raw[0] = UInt8(id & 255); raw[1] = UInt8((id >> 8) & 255); raw[2] = 101
            let start = base + id*1_000
            return NG2Frame(id: id, start: start, end: start+100, decodeEnd: start+110,
                generation: generation, analysisStart: start+120, analysisEnd: start+130,
                analysis: analysis, startPrefix: prefix, prefix: prefix, startInFlight: false,
                endInFlight: false, stable: true, rgba: raw,
                rasterTrace: NG2Raster.Trace(sourceWidth: 896, sourceHeight: 414, orientation: 1,
                    sourceNs: 0, drawNs: 0, orientNs: 0, scaleNs: 0, copyPixels: 896*414),
                encodedBytes: 0, diagnosticOrientation: 1)
        }
        func snapshot(_ status: NG2ControllerStatus, _ events: [NG2ControllerEvent],
                      _ changes: [NG2ControllerSceneChange] = [],
                      stop: NG2ControllerStopDetail = NG2ControllerStopDetail()) -> NG2ControllerSnapshot {
            NG2ControllerSnapshot(status: status, events: events, changes: changes, details: [],
                motionWait: NG2ControllerMotionWait(),
                recovery: NG2ControllerRecoveryStatus(), recoveryRecords: [], stopDetail: stop)
        }
        func prepare(fault: String = "", full: Bool = false)
            -> (NG2Run, [UInt64: NG2Frame], NG2ControllerSnapshot) {
            let id = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
            let run = NG2Run(owner: Self.appOwner, id: id, now: base)
            var frames: [UInt64: NG2Frame] = [:]
            for id in oldPriority.union([43,200,436,500,501,502,503]) { frames[id] = frame(id) }
            if fault == "source_generation" { frames[436] = frame(436, generation: 2) }
            if fault == "observed_generation" { frames[437] = frame(437, generation: 2) }
            if fault == "source_prefix" { frames[436] = frame(436, prefix: 8) }
            if fault == "observed_prefix" { frames[437] = frame(437, prefix: 8) }
            let source = frames[436]!, observed = frames[437]!
            run.initial = frames[200]; run.found = frames[201]; run.prefix = 7
            run.images = [frames[500]!, frames[501]!, source, observed]
            for id in oldPriority.union(full ? [43] : []) { run.pinned[id] = frames[id] }
            var command = NG2Command()
            command.id = 22; command.ordinal = 4; command.target_ns = base+2_000_000_000
            command.not_before_ns = command.target_ns-150_000_000; command.deadline_ns = command.not_before_ns+10_000_000
            command.source_capture_id = 436; command.source_start_ns = source.start
            command.phase_sample_ns = base; command.kind = 4; command.direction = 3; command.y = -1
            var pending = NG2ControllerEvent(); pending.command = command
            var rejected = pending; rejected.outcome = 3; rejected.reason = 17
            rejected.end_ns = observed.end; rejected.observed_capture_id = observed.id
            if fault == "phase_sample" { rejected.command.phase_sample_ns += 1 }
            if fault == "begun" { rejected.begin_ns = base+1 }
            var old = NG2ControllerStatus()
            old.abi_version = 1; old.struct_size = UInt32(MemoryLayout<NG2ControllerStatus>.size)
            old.phase = 4; old.input_state = 1; old.current_command_id = 22; old.last_completed_id = 7
            old.started_ns = base; old.last_capture_id = source.id
            old.last_capture_start_ns = source.start; old.last_capture_end_ns = source.end
            var current = old
            current.input_state = 0; current.current_command_id = 0; current.reason = 17
            current.last_capture_id = observed.id; current.last_capture_start_ns = observed.start
            current.last_capture_end_ns = observed.end
            // Establish old pressure from its own immutable snapshot first.
            // Every priority raster is already present, never invented by a
            // later lookup into this fixture's dictionary.
            pressure(run,frames,snapshot(old,[pending]),full: full)
            run.images = [frames[500]!,frames[501]!,source,observed]
            run.controllerSnapshot = snapshot(old, [pending])
            let latest = snapshot(current, [rejected])
            // Same owner/generation/prefix/identity guards as production; only
            // procedural diagnostic state is supplied to the private helper.
            run.lock.ng2Locked { retainInitialRejectionLocked(run, latest) }
            run.controllerSnapshot = latest
            return (run, frames, latest)
        }
        func pressure(_ run: NG2Run, _ frames: [UInt64: NG2Frame], _ previous: NG2ControllerSnapshot, full: Bool = false) {
            run.found = frames[201]; run.initial = frames[200]
            run.restartDecisionCaptureIDs = Dictionary(uniqueKeysWithValues: (0..<12).map { ($0, UInt64($0+24)) })
            run.images = [frames[500]!,frames[501]!,frames[502]!,frames[503]!]
            var last = previous.status; last.terminal = 1; last.last_capture_id = 15
            last.last_capture_start_ns = frames[15]!.start; last.last_capture_end_ns = frames[15]!.end
            var move = NG2ControllerEvent(); move.command.id = 23; move.command.kind = 4
            move.command.source_capture_id = 14; move.outcome = 3; move.reason = 17
            var a = NG2ControllerSceneChange(); a.source_capture_id = 8; a.observed_capture_id = 9
            var b = NG2ControllerSceneChange(); b.source_capture_id = 10; b.observed_capture_id = 11
            var c = NG2ControllerSceneChange(); c.source_capture_id = 12; c.observed_capture_id = 13
            var stop = NG2ControllerStopDetail(); stop.abi_version = 1
            stop.struct_size = UInt32(MemoryLayout<NG2ControllerStopDetail>.size)
            stop.valid = 1; stop.stage = 1; stop.reason = 17; stop.prefix = 7
            stop.source_capture_id = 40; stop.observed_capture_id = 41; stop.anchor_capture_id = 42
            stop.last_comparison_capture_id = full ? 43 : 0
            let next = snapshot(last, [move], [a,b,c],stop: stop); run.controllerSnapshot = next
            run.lock.ng2Locked { retainEvidenceLocked(run, next) }
        }
        func selected(_ run: NG2Run) -> Set<UInt64> {
            run.lock.ng2Locked { Set(selectedExportFrames(run).map { $0.id }) }
        }
        func register(_ run: NG2Run) {
            run.terminal = true; run.stopped = true; run.lease = false; run.captureWorkerDone = true
            lock.ng2Locked { current = run }
        }
        func unregister(_ run: NG2Run) {
            lock.ng2Locked { if current === run { current = nil } }
        }
        let (run, frames, previous) = prepare()
        pressure(run, frames, previous)
        let expected = oldPriority.union([436])
        require(selected(run) == expected && run.pinned.count == 24,
                   "retention101_coherent_source_and_observed_survive_recent_eviction")
        require(run.images.count == 4 && !run.images.contains(where: { $0.id == 436 || $0.id == 437 }),
                   "retention101_pair_is_outside_recent_four")
        register(run)
        run.cycle.spool = try NG2CycleSpool.testCreate(rootURL: root, runID: run.id, owner: run.owner)
        persistCycleTerminal(run)
        pump("retention101_actual_terminal_persistence") { run.lock.ng2Locked { run.cycle.terminalPersisted } }
        var wire: [String: JSONValue] = [:]
        pump("retention101_public_cycle_manifest") {
            let answer = self.handle(method: "necro_native_irregular", params: ["run_id": .string(run.id),
                "mode": .string("manifest"), "_necro_owner": .string(run.owner)])
            if let error = answer.1 { require(error.code == -32094, "retention101_only_pending_export_retries") }
            wire = answer.0?["payload"]?.objectValue ?? [:]
            return wire["manifest_json"]?.stringValue != nil
        }
        let manifest = try JSONDecoder().decode([String: JSONValue].self, from: Data(wire["manifest_json"]!.stringValue!.utf8))
        let images = (manifest["images"]?.arrayValue ?? []).compactMap { $0.objectValue }
        require(Set(images.compactMap { $0["capture_id"]?.intValue }) == Set(expected.map { Int($0) }),
                   "retention101_all_old_priorities_and_pair_in_normal_export")
        let spool = run.cycle.spool!
        for id in [UInt64(436),UInt64(437)] {
            let original = frames[id]!, row = images.first { $0["capture_id"]?.intValue == Int(id) }!
            let ref = try spool.frames().first { $0.captureID == id }!
            let metadata = try spool.frameMetadata(ref)
            require(row["raw_sha256"]?.stringValue == NG2CycleWire.hash(original.rgba) &&
                ref.rawSHA256 == NG2CycleWire.hash(original.rgba) &&
                (metadata["capture_start_ns"] as? NSNumber)?.uint64Value == original.start &&
                (metadata["capture_end_ns"] as? NSNumber)?.uint64Value == original.end &&
                (metadata["generation"] as? NSNumber)?.uint64Value == original.generation &&
                (metadata["completed_prefix_start"] as? NSNumber)?.uint64Value == 7 &&
                (metadata["completed_prefix_end"] as? NSNumber)?.uint64Value == 7,
                "retention101_original_pair_hash_time_generation_prefix_preserved")
        }
        unregister(run)
        for viaDispatch in [true,false] {
            let (late, values, before) = prepare(); pressure(late, values, before)
            late.images = [values[43]!,values[501]!,values[502]!,values[503]!]
            let prior = late.controllerSnapshot!
            var stop = prior.stopDetail; stop.last_comparison_capture_id = 43
            let incoming = snapshot(prior.status,prior.events,prior.changes,stop: stop)
            late.controllerSnapshot = incoming
            late.lock.ng2Locked {
                if viaDispatch {
                    pinDispatchSourceLocked(late,43)
                    require(Set(late.pinned.keys) == oldPriority.union([43]),
                               "retention101_dispatch_admits_old_source_before_priority_refresh")
                    // The later coherent snapshot now gives that source its
                    // diagnostic priority, without another eviction.
                    retainEvidenceLocked(late,incoming)
                } else { retainEvidenceLocked(late,incoming) }
            }
            require(late.pinned.count == 24 && selected(late) == oldPriority.union([43]),
                       "retention101_late_old_priority_evicts_only_optional_in_both_pin_paths")
        }
        let (full, all, fullPrevious) = prepare(full: true)
        pressure(full, all, fullPrevious, full: true)
        full.images = [all[500]!,all[501]!,all[502]!,all[503]!]
        full.lock.ng2Locked { retainEvidenceLocked(full,full.controllerSnapshot!) }
        require(full.pinned.count == 24 && !selected(full).contains(436),
                   "retention101_full_budget_does_not_promise_optional_source")
        for fault in ["source_generation","observed_generation","source_prefix","observed_prefix","phase_sample","begun"] {
            let (bad, values, before) = prepare(fault: fault); pressure(bad,values,before)
            require(!selected(bad).contains(436) && bad.initialRejectedCaptureID == nil,
                       "retention101_mismatched_pair_is_not_promoted_"+fault)
        }
    }
}
