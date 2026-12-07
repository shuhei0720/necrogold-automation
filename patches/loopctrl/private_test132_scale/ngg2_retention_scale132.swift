// Private actual-FS scale diagnostic. Procedural data only; no phone input.
// Appended to the immutable TEST116/131 helpers by the private checker.
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif
let p132Case = CommandLine.arguments[1]
let p132Root = URL(fileURLWithPath: CommandLine.arguments[2])
let p132Owner = "fixture-owner", p132Operation = t131ID(992132)
let p132ExpectedFiles = 12_885, p132CutUnlinks = 257
let p132Started = DispatchTime.now().uptimeNanoseconds
var p132PhaseStarted = p132Started
var p132Boundaries: [String: Int] = [:]
var p132ContentReads: [String: Int] = [:]
var p132Phase = "setup"
func p132JSON(_ value: [String: Any]) -> String {
    String(data: try! t131Canonical(value), encoding: .utf8)!
}
func p132Inventory() throws -> [String: Int] {
    var directories = 0, files = 0, bytes = 0, rawFiles = 0, rawBytes = 0, pngFiles = 0
    for relative in ["NGG2Cycles", "NGG2RecoveryExports", "NGG2Retention/quarantine/" + p132Operation] {
        let root = p132Root.appendingPathComponent(relative)
        guard FileManager.default.fileExists(atPath: root.path) else { continue }
        directories += try FileManager.default.contentsOfDirectory(atPath: root.path).count
        for case let path as URL in FileManager.default.enumerator(at: root, includingPropertiesForKeys: nil)! {
            var value = stat()
            guard lstat(path.path, &value) == 0 else { throw NG2CycleSpool.Failure.io("scale-stat") }
            if value.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG) {
                files += 1; bytes += Int(value.st_size)
                if path.path.hasSuffix(".rgba") { rawFiles += 1; rawBytes += Int(value.st_size) }
                if path.path.hasSuffix(".png") { pngFiles += 1 }
            }
        }
    }
    return ["source_directories": directories, "source_files": files, "source_bytes": bytes,
        "raw_files": rawFiles, "raw_bytes": rawBytes, "png_files": pngFiles]
}
func p132Metric(_ event: String, extra: [String: Any] = [:]) {
    var value: [String: Any] = ["case": p132Case, "event": event, "phase": p132Phase,
        "elapsed_ns": DispatchTime.now().uptimeNanoseconds - p132Started,
        "phase_elapsed_ns": DispatchTime.now().uptimeNanoseconds - p132PhaseStarted,
        "boundary_counts": p132Boundaries, "content_reads": p132ContentReads,
        "fsync_calls": "not_instrumented", "device_test": "not_run"]
    for (key, item) in extra { value[key] = item }
    print("METRICS RETENTION132_SCALE " + p132JSON(value))
    fflush(stdout)
}
func p132Status() throws -> [String: Any] {
    try NG2CycleSpool.testRetentionStatus(rootURL: p132Root, operationID: p132Operation,
        owner: p132Owner, keepRunID: nil)
}
func p132InstallHooks(cut: Bool) {
    NG2CycleSpoolTestHooks.beforeContentRead = { name in
        let kind = name.hasSuffix(".rgba") ? "raw" : (name.hasSuffix(".png") ? "png" : "metadata")
        p132ContentReads[kind, default: 0] += 1
        return true
    }
    NG2CycleSpoolTestHooks.beforeBoundary = { name in
        p132Boundaries[name, default: 0] += 1
        if cut && name == "retention_after_unlink" && p132Boundaries[name] == p132CutUnlinks {
            do {
                let status = try p132Status(), inventory = try p132Inventory()
                t131Check(status["state"] as? String == "running" && status["phase"] as? String == "commit"
                    && status["retired_runs"] as? Int == 128 && status["retired_directories"] as? Int == 128,
                    "scale_accepted_partial_reclaim_keeps_initial_durable_commit_status")
                t131Check(inventory["source_files"] == p132ExpectedFiles - p132CutUnlinks,
                    "scale_cut_exact_known_unlinked_file_count")
                p132Metric("accepted_cut", extra: ["cut": name, "cut_ordinal": p132CutUnlinks,
                    "status": status, "remaining": inventory])
                print("PASS TEST132 retention scale scale_seed"); fflush(stdout); exit(0)
            } catch {
                p132Metric("cut_observation_failed", extra: ["source_error": String(describing: error)])
                print("FAIL TEST132 retention scale cut_observation"); fflush(stdout); exit(1)
            }
        }
        return true
    }
}
func p132PublishDiagnostic(_ store: NG2CycleSpool, exportID: String) throws {
    var rows: [[String: Any]] = []
    let session = try store.sessionBytes()!
    rows.append(["sequence": 0, "kind": "session", "cycle": 0, "bytes": session.count, "sha256": t131SHA(session)])
    for record in try store.records() {
        let bytes = try store.recordBytes(record)
        rows.append(["sequence": record.sequence, "kind": record.kind, "cycle": record.cycle,
            "bytes": bytes.count, "sha256": t131SHA(bytes)])
    }
    for (index, frame) in try store.frames().enumerated() {
        let bytes = try store.frameEnvelopeBytes(frame)
        rows.append(["sequence": 513 + index, "kind": "frame", "cycle": 0,
            "bytes": bytes.count, "sha256": t131SHA(bytes)])
    }
    // A diagnostic export may contain no PNGs. Its original RAW still exists
    // locally and is never copied into the diagnostic artifact.
    let manifest: [String: Any] = ["schema": "ngg2-cycle-manifest-v1", "run_id": store.runID,
        "profile": "normal-1-1-irregular-v1", "export_id": exportID, "complete": false,
        "interrupted": true, "terminal": true, "workers_drained": true, "input_state": 0,
        "native_inflight": false, "ui_frozen": true, "images": [[String: Any]](), "records": rows,
        "diagnostics": [["code": "procedural_scale_no_png", "authority": false]],
        "total_bytes": rows.reduce(0) { $0 + ($1["bytes"] as! Int) }, "chunk_bytes": NG2CycleWire.chunkBytes]
    let ref = try store.commitExportManifest(exportID: exportID, bytes: t131Canonical(manifest))
    _ = try store.commitPublication(exportID: exportID, manifestSHA256: ref.sha256,
        archiveSHA256: String(repeating: "a", count: 64))
}
do {
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
    if p132Case == "scale_seed" {
        try FileManager.default.createDirectory(at: p132Root, withIntermediateDirectories: false,
            attributes: [.posixPermissions: NSNumber(value: 0o700)])
        for index in 1...128 {
            try autoreleasepool {
                let store = try NG2CycleSpool.testCreate(rootURL: p132Root, runID: t131ID(index), owner: p132Owner,
                    provenance: ["native_profile": "normal-1-1-irregular-v1", "clock_id": t131ID(7000 + index)])
                _ = try store.commitFrame(captureID: 1, rgba: raw116, metadata: ["generation": 1, "stable_prefix": true])
                for ordinal in 0..<(index <= 85 ? 95 : 94) {
                    _ = try store.commitRecord(kind: "checkpoint", cycle: UInt64(ordinal),
                        payload: ["schema": "test132-scale-procedural-v1", "ordinal": ordinal, "input_authority": false])
                }
                _ = try store.commitRecord(kind: "terminal", cycle: 0,
                    payload: ["controller": ["terminal": 1, "input_state": 0, "current_command_id": 0]])
                try p132PublishDiagnostic(store, exportID: t131ID(8000 + index))
            }
        }
        let expected = try p132Inventory()
        t131Check(expected["source_directories"] == 128 && expected["source_files"] == p132ExpectedFiles
            && expected["raw_files"] == 128 && expected["raw_bytes"] == 128 * NG2CycleSpool.rasterBytes
            && expected["png_files"] == 0, "scale_real_producers_exact_128_sources_12885_files")
        try t131Canonical(expected).write(to: p132Root.appendingPathComponent("scale-expectations.json"))
        p132Metric("producer_complete", extra: ["initial": expected])
        p132Phase = "accepted_cleanup"
        p132PhaseStarted = DispatchTime.now().uptimeNanoseconds
        p132InstallHooks(cut: true)
        _ = try NG2CycleSpool.testRetentionCleanup(rootURL: p132Root, operationID: p132Operation, owner: p132Owner,
            keepRunID: nil, deadline: DispatchTime.now().uptimeNanoseconds + 3_600_000_000_000,
            progress: { status in p132Metric("progress", extra: ["status": status]) })
        t131Check(false, "scale_requested_accepted_partial_reclaim_cut_reached")
    } else if p132Case == "scale_resume" {
        let expected = try JSONSerialization.jsonObject(with: Data(contentsOf: p132Root.appendingPathComponent("scale-expectations.json"))) as! [String: Any]
        let before = try p132Inventory(), prior = try p132Status()
        t131Check(before["source_files"] == p132ExpectedFiles - p132CutUnlinks
            && prior["state"] as? String == "running" && prior["phase"] as? String == "commit",
            "scale_fresh_process_reads_same_partial_accepted_transaction")
        p132Phase = "accepted_reconcile"
        p132PhaseStarted = DispatchTime.now().uptimeNanoseconds
        p132InstallHooks(cut: false)
        p132Metric("resume_begin", extra: ["prior_status": prior, "remaining": before])
        try NG2CycleSpool.testReconcileRetention(rootURL: p132Root)
        let status = try p132Status(), after = try p132Inventory()
        p132Metric("reconcile_returned", extra: ["status": status, "remaining": after])
        t131Check(status["state"] as? String == "completed" && status["phase"] as? String == "done"
            && status["retired_runs"] as? Int == 128 && status["retired_directories"] as? Int == 128
            && status["retired_bytes"] as? Int == expected["source_bytes"] as? Int
            && status["preserved_unpublished"] as? Int == 0 && status["preserved_unknown"] as? Int == 0,
            "scale_same_accepted_journal_completes_exact_planned_scope")
        t131Check(after["source_files"] == 0 && after["source_directories"] == 0,
            "scale_every_known_original_removed_after_verified_retention")
        for index in 1...128 {
            t131Check(try NG2CycleSpool.testRetiredIdentity(rootURL: p132Root, id: t131ID(index)) != nil,
                "scale_every_consumed_identity_remains_retired")
        }
        t131Check(p132Boundaries["retention_after_unlink"] == p132ExpectedFiles - p132CutUnlinks
            && p132ContentReads["raw", default: 0] == 0 && p132ContentReads["png", default: 0] == 0,
            "scale_reconcile_unlinks_exact_remainder_without_raster_content_reads")
        print("PASS TEST132 retention scale scale_resume")
    } else { t131Check(false, "scale_known_private_case") }
} catch {
    var failure: [String: Any] = ["description": String(describing: error)]
    switch error {
    case NG2CycleSpool.Failure.invalid(let code): failure["kind"] = "invalid"; failure["code"] = code
    case NG2CycleSpool.Failure.io(let code): failure["kind"] = "io"; failure["code"] = code
    case NG2CycleSpool.Failure.limit(let code): failure["kind"] = "limit"; failure["code"] = code
    default: failure["kind"] = "other"
    }
    p132Metric("source_failure", extra: ["source_failure": failure,
        "durable_status": (try? p132Status()) as Any? ?? NSNull(),
        "remaining": (try? p132Inventory()) as Any? ?? NSNull()])
    print("FAIL TEST132 retention scale " + p132Case); fflush(stdout); exit(1)
}
