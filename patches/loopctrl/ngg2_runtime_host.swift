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
    // The pair of pictures of a first step that was taken back is kept while the
    // pictures of other decisions leave room, and is named missing when they do not.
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
                recovery: NG2ControllerRecoveryStatus(), recoveryRecords: [],
                stopDetail: stop, handoff: NG2ControllerHandoff())
        }
        func prepare(_ profile: String = Self.cycleProfile, fault: String = "", full: Bool = false)
            -> (NG2Run, [UInt64: NG2Frame], NG2ControllerSnapshot) {
            let id = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
            let run = NG2Run(owner: "fixture-owner", id: id, now: base, profile: profile)
            var frames: [UInt64: NG2Frame] = [:]
            for id in oldPriority.union([43,200,436,500,501,502,503]) { frames[id] = frame(id) }
            if fault == "source_generation" { frames[436] = frame(436, generation: 2) }
            if fault == "observed_generation" { frames[437] = frame(437, generation: 2) }
            if fault == "source_prefix" { frames[436] = frame(436, prefix: 8) }
            if fault == "observed_prefix" { frames[437] = frame(437, prefix: 8) }
            let source = frames[436]!, observed = frames[437]!
            run.initial = frames[200]; run.found = frames[201]; run.prefix = 7
            run.images = [frames[500]!, frames[501]!, source, observed]
            let priorIDs = profile == Self.cycleProfile ? oldPriority.union(full ? [43] : []) : oldPriority.subtracting([40,41,42])
            for id in priorIDs { run.pinned[id] = frames[id] }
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
            run.references.formUnion([436,437])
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
        func status(_ run: NG2Run) -> [String: JSONValue] {
            handle(method: "necro_native_status", params: ["run_id": .string(run.id),
                "_necro_owner": .string(run.owner)]).0?["report"]?.objectValue ?? [:]
        }
        func missing(_ run: NG2Run) -> Set<Int> {
            Set((status(run)["missing_capture_ids"]?.arrayValue ?? []).compactMap { $0.intValue })
        }
        let (run, frames, previous) = prepare()
        pressure(run, frames, previous)
        let expected = oldPriority.union([436])
        require(selected(run) == expected && run.pinned.count == 24,
                   "retention101_coherent_source_and_observed_survive_recent_eviction")
        require(run.images.count == 4 && !run.images.contains(where: { $0.id == 436 || $0.id == 437 }),
                   "retention101_pair_is_outside_recent_four")
        register(run)
        require(!missing(run).contains(436) && !missing(run).contains(437), "retention101_retained_pair_has_no_missing_reference")
        run.cycle!.spool = try NG2CycleSpool.testCreate(rootURL: root, runID: run.id, owner: run.owner)
        persistCycleTerminal(run)
        pump("retention101_actual_terminal_persistence") { run.lock.ng2Locked { run.cycle!.terminalPersisted } }
        var wire: [String: JSONValue] = [:]
        pump("retention101_public_cycle_manifest") {
            let answer = self.handle(method: "necro_native_cycle", params: ["run_id": .string(run.id),
                "mode": .string("manifest"), "_necro_owner": .string(run.owner)])
            if let error = answer.1 { require(error.code == -32094, "retention101_only_pending_export_retries") }
            wire = answer.0?["payload"]?.objectValue ?? [:]
            return wire["manifest_json"]?.stringValue != nil
        }
        let manifest = try JSONDecoder().decode([String: JSONValue].self, from: Data(wire["manifest_json"]!.stringValue!.utf8))
        let images = (manifest["images"]?.arrayValue ?? []).compactMap { $0.objectValue }
        require(Set(images.compactMap { $0["capture_id"]?.intValue }) == Set(expected.map { Int($0) }),
                   "retention101_all_old_priorities_and_pair_in_normal_export")
        let spool = run.cycle!.spool!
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
            var png = Data()
            while png.count < row["bytes"]!.intValue! {
                var chunk: [String: JSONValue] = [:]
                pump("retention101_normal_png_chunk") {
                    let answer = self.handle(method: "necro_native_cycle", params: ["run_id": .string(run.id),
                        "mode": .string("chunk"), "_necro_owner": .string(run.owner), "export_id": wire["export_id"]!,
                        "capture_id": .int(Int(id)), "offset": .int(png.count)])
                    if let error = answer.1 { require(error.code == -32094, "retention101_only_pending_chunk_retries") }
                    chunk = answer.0?["payload"]?.objectValue ?? [:]
                    return chunk["data_base64"]?.stringValue != nil
                }
                png.append(Data(base64Encoded: chunk["data_base64"]!.stringValue!)!)
            }
            require(png.count == row["bytes"]?.intValue && NG2CycleWire.hash(png) == row["sha256"]?.stringValue,
                       "retention101_pair_png_bytes_match_manifest")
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
            register(late)
            require(missing(late).contains(436) && !missing(late).contains(437),
                       "retention101_evicted_optional_reference_remains_truthfully_missing")
            unregister(late)
        }
        let (full, all, fullPrevious) = prepare(full: true)
        pressure(full, all, fullPrevious, full: true)
        full.images = [all[500]!,all[501]!,all[502]!,all[503]!]
        full.lock.ng2Locked { retainEvidenceLocked(full,full.controllerSnapshot!) }
        register(full)
        require(full.pinned.count == 24 && !selected(full).contains(436) && missing(full).contains(436),
                   "retention101_full_legacy_budget_does_not_promise_optional_source")
        unregister(full)
        for fault in ["source_generation","observed_generation","source_prefix","observed_prefix","phase_sample","begun"] {
            let (bad, values, before) = prepare(fault: fault); pressure(bad,values,before)
            require(!selected(bad).contains(436) && bad.initialRejectedCaptureID == nil,
                       "retention101_mismatched_pair_is_not_promoted_"+fault)
        }
        let (legacy, legacyFrames, legacyPrevious) = prepare(Self.evidenceProfile)
        pressure(legacy,legacyFrames,legacyPrevious)
        require(legacy.pinned.count <= 20 && selected(legacy).contains(437) && !selected(legacy).contains(436),
                   "retention101_profile2_keeps_observed_only_and_twenty_limit")
    }
}
