// Actual immutable-source / manifest sibling / receipt-only sibling relations.
func t131AddRecoveryPublication(_ root: URL, runID: String, ordinal: Int = 1) throws -> RetentionFixture131 {
    let source = try NG2CycleSpool.testRecover(rootURL: root, runID: runID, owner: "fixture-owner")
    let ledger = try source.createRecoveryExport(owner: "fixture-owner", forceFresh: true)
    let exportID = ledger.recoveryExportID!
    var rows: [[String: Any]] = [], images: [[String: Any]] = []
    if let bytes = try source.sessionBytes() {
        rows.append(["sequence": 0, "kind": "session", "cycle": 0, "bytes": bytes.count, "sha256": t131SHA(bytes)])
    }
    for record in try source.records() where record.kind != "published" {
        let bytes = try source.recordBytes(record)
        rows.append(["sequence": record.sequence, "kind": record.kind, "cycle": record.cycle, "bytes": bytes.count, "sha256": t131SHA(bytes)])
    }
    for (index, frame) in try source.frames().enumerated() {
        let bytes = try source.frameEnvelopeBytes(frame), png = try source.pngs().first(where: { $0.captureID == frame.captureID })!
        rows.append(["sequence": 513 + index, "kind": "frame", "cycle": 0, "bytes": bytes.count, "sha256": t131SHA(bytes)])
        images.append(["name": String(format: "capture-%06llu.png", frame.captureID), "capture_id": frame.captureID,
            "bytes": png.bytes, "sha256": png.sha256, "raw_sha256": frame.rawSHA256, "width": 896, "height": 414])
    }
    let value: [String: Any] = ["schema": "ngg2-cycle-manifest-v1", "run_id": runID, "profile": "normal-1-1-irregular-v1",
        "export_id": exportID, "complete": false, "interrupted": true, "terminal": true, "workers_drained": true,
        "input_state": 0, "native_inflight": false, "ui_frozen": true, "images": images, "records": rows,
        "diagnostics": [["code": "procedural_recovery_diagnostic", "authority": false]],
        "total_bytes": images.reduce(0) { $0 + ($1["bytes"] as! Int) } + rows.reduce(0) { $0 + ($1["bytes"] as! Int) },
        "chunk_bytes": NG2CycleWire.chunkBytes]
    let manifest = try ledger.commitExportManifest(exportID: exportID, bytes: t131Canonical(value))
    let archive = String(repeating: ordinal % 2 == 0 ? "c" : "b", count: 64)
    _ = try source.commitRecoveredPublication(owner: "fixture-owner", exportID: exportID,
        manifestSHA256: manifest.sha256, archiveSHA256: archive)
    let siblings = try source.recoveryExports(owner: "fixture-owner")
    t131Check(try siblings.contains { try $0.records().last?.kind == "published" && $0.exportManifest() == nil }, "real_receipt_only_recovery_sibling_present")
    return RetentionFixture131(id: runID, exportID: exportID, manifestSHA: manifest.sha256, archiveSHA: archive)
}
