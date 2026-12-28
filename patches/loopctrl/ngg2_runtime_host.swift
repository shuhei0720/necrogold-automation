// Set-up only the host can do: check_ngg2.py appends this file to NG2Runtime.swift.
extension NG2Runtime {
    // HOST-only raster/metadata pressure. It does not create C decisions or
    // game responses; actual cache, pin, eviction and public export run.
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
            guard let run = lock.ng2Locked({ current }), run.id == id, run.core == nil,
                  let core = ng2_controller_create(Self.now()) else { return false }
            run.core = core
            defer { NG2RuntimeEvidenceTestHooks.snapshot = nil; ng2_controller_destroy(core); run.core = nil }
            let prefix = command-1
            let prepared = lock.ng2Locked { run.lock.ng2Locked { () -> Bool in
                guard exportEligibleLocked(run), run.exportBuildID == nil,
                      let original = selectedExportFrames(run).first else { return false }
                let frame = NG2Frame(id: source, start: original.start, end: original.end,
                    decodeEnd: original.decodeEnd, generation: variant == "generation" ? run.generation+1 : run.generation,
                    analysisStart: original.analysisStart, analysisEnd: original.analysisEnd, analysis: analysis,
                    startPrefix: variant == "start_prefix" ? prefix+1 : prefix,
                    prefix: variant == "prefix" ? prefix+1 : prefix,
                    startInFlight: variant == "inflight", endInFlight: variant == "end_inflight", stable: variant != "unstable",
                    rgba: rgba, rasterTrace: original.rasterTrace, encodedBytes: original.encodedBytes,
                    diagnosticOrientation: original.diagnosticOrientation)
                run.images = variant == "missing" ? [] : [frame]
                run.references.insert(source); run.exportCache = nil
                return true
            } }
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
            NG2Fake.lock.lock(); let owner = NG2Fake.authenticatedOwnerActive
            if variant == "owner" { NG2Fake.authenticatedOwnerActive = false }
            NG2Fake.lock.unlock()
            cache(run, status, retainEvidence: !deferred)
            NG2Fake.lock.lock(); NG2Fake.authenticatedOwnerActive = owner; NG2Fake.lock.unlock()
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
            guard let run = lock.ng2Locked({ current }), run.id == id, run.core == nil,
                  let core = ng2_controller_create(Self.now()) else { return false }
            run.core = core
            defer { NG2RuntimeEvidenceTestHooks.snapshot = nil; ng2_controller_destroy(core); run.core = nil }
            guard let original = lock.ng2Locked({ run.lock.ng2Locked { () -> NG2Frame? in
                guard exportEligibleLocked(run), run.exportBuildID == nil else { return nil }
                run.exportCache = nil
                return selectedExportFrames(run).first
            } }) else { return false }
            func clone(_ capture: UInt64) -> NG2Frame {
                if let retained = run.pinned[capture] ?? run.images.first(where: { $0.id == capture }) { return retained }
                return NG2Frame(id: capture, start: original.start, end: original.end, decodeEnd: original.decodeEnd,
                    generation: run.generation, analysisStart: original.analysisStart, analysisEnd: original.analysisEnd,
                    analysis: original.analysis, startPrefix: original.startPrefix, prefix: original.prefix,
                    startInFlight: original.startInFlight, endInFlight: original.endInFlight, stable: original.stable,
                    rgba: original.rgba, rasterTrace: original.rasterTrace, encodedBytes: original.encodedBytes,
                    diagnosticOrientation: original.diagnosticOrientation)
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
            guard let run = lock.ng2Locked({ current }), run.id == id, run.core == nil,
                  let core = ng2_controller_create(Self.now()) else { return false }
            run.core = core
            defer { NG2RuntimeEvidenceTestHooks.snapshot = nil; ng2_controller_destroy(core); run.core = nil }
            let prefix = command-1
            var authorityStart: UInt64 = 0, authorityEnd: UInt64 = 0
            let prepared = lock.ng2Locked { run.lock.ng2Locked { () -> Bool in
                guard exportEligibleLocked(run), run.exportBuildID == nil,
                      let original = selectedExportFrames(run).first else { return false }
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
                // Only the explicit missing-raster fault seeds an already
                // referenced absent ID; the product must not invent its PNG.
                if variant == "missing" { run.references.insert(rejected) }
                run.exportCache = nil
                return true
            } }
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
            NG2Fake.lock.lock(); let owner = NG2Fake.authenticatedOwnerActive
            if variant == "owner" { NG2Fake.authenticatedOwnerActive = false }
            NG2Fake.lock.unlock()
            NG2RuntimeEvidenceTestHooks.snapshot = ([failed], [])
            cache(run, stopped, retainEvidence: !deferred)
            // An older deferred snapshot must not replace this capture's pin.
            if let previous { retainEvidence(run, previous) }
            NG2Fake.lock.lock(); NG2Fake.authenticatedOwnerActive = owner; NG2Fake.lock.unlock()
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
}
