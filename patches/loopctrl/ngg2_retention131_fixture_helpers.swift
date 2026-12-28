// TEST131 realistic immutable run-publication fixtures; never game input.
import Foundation
import CryptoKit

/// Who wrote the made-up runs; the checks of the Runtime name the app here.
var t131Owner = "fixture-owner"

func t131Check(_ value: Bool, _ label: String) {
    if !value { print("FAIL retention131_" + label); exit(1) }
}
func t131ID(_ value: Int) -> String { String(format: "%032x", value) }
func t131SHA(_ bytes: Data) -> String { SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined() }
func t131Canonical(_ value: [String: Any]) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .withoutEscapingSlashes])
}
struct RetentionFixture131 {
    let id: String
    let exportID: String
    let manifestSHA: String
    let archiveSHA: String
}
func t131Publish(_ store: NG2CycleSpool, exportID: String, diagnostic: Bool = false,
                 profile: String = "normal-1-1-irregular-v1") throws -> RetentionFixture131 {
    var rows: [[String: Any]] = []
    if let bytes = try store.sessionBytes() {
        rows.append(["sequence": 0, "kind": "session", "cycle": 0, "bytes": bytes.count, "sha256": t131SHA(bytes)])
    }
    for record in try store.records() where record.kind != "published" {
        let bytes = try store.recordBytes(record)
        rows.append(["sequence": record.sequence, "kind": record.kind, "cycle": record.cycle,
                     "bytes": bytes.count, "sha256": t131SHA(bytes)])
    }
    let frames = try store.frames()
    var images: [[String: Any]] = []
    for (index, frame) in frames.enumerated() {
        let bytes = try store.frameEnvelopeBytes(frame)
        rows.append(["sequence": 513 + index, "kind": "frame", "cycle": 0,
                     "bytes": bytes.count, "sha256": t131SHA(bytes)])
        // TEST166: the picture of an ordinary run is not converted; its frame is still listed.
        guard let png = try store.pngs().first(where: { $0.captureID == frame.captureID }) else { continue }
        images.append(["name": String(format: "capture-%06llu.png", frame.captureID), "capture_id": frame.captureID,
                       "bytes": png.bytes, "sha256": png.sha256, "raw_sha256": frame.rawSHA256, "width": 896, "height": 414])
    }
    let object: [String: Any] = ["schema": "ngg2-cycle-manifest-v1", "run_id": store.runID,
        "profile": profile, "export_id": exportID, "complete": !diagnostic && images.count == frames.count,
        "interrupted": diagnostic, "terminal": true, "workers_drained": true, "input_state": 0,
        "native_inflight": false, "ui_frozen": true, "images": images, "records": rows,
        "diagnostics": diagnostic ? [["code": "procedural_diagnostic", "authority": false]] : [],
        "total_bytes": images.reduce(0) { $0 + ($1["bytes"] as! Int) } + rows.reduce(0) { $0 + ($1["bytes"] as! Int) },
        "chunk_bytes": NG2CycleWire.chunkBytes]
    let manifest = try store.commitExportManifest(exportID: exportID, bytes: t131Canonical(object))
    let archive = String(repeating: "a", count: 64)
    _ = try store.commitPublication(exportID: exportID, manifestSHA256: manifest.sha256, archiveSHA256: archive)
    return RetentionFixture131(id: store.runID, exportID: exportID, manifestSHA: manifest.sha256, archiveSHA: archive)
}
func t131Create(_ root: URL, id: String, published: Bool = true, diagnostic: Bool = false,
                converted: Bool = true, profile: String = "normal-1-1-irregular-v1") throws -> RetentionFixture131 {
    NG2CycleSpoolTestHooks.availableBytes = 4 * 1024 * 1024 * 1024
    let store = try NG2CycleSpool.testCreate(rootURL: root, runID: id, owner: t131Owner,
        provenance: ["native_profile": profile, "clock_id": t131ID(7000 + Int(id.suffix(4), radix: 16)!)])
    _ = try store.commitFrame(captureID: 1, rgba: raw116, metadata: ["generation": 1, "stable_prefix": true])
    _ = try store.commitRecord(kind: "terminal", cycle: 0,
        payload: ["controller": ["terminal": 1, "input_state": 0, "current_command_id": 0]])
    let frame = try store.frames()[0]
    if converted {
        _ = try store.commitPNG(captureID: 1, bytes: NG2CycleSpool.storedPNG(rgba: raw116), metadata: ["raw_sha256": frame.rawSHA256])
    }
    if published { return try t131Publish(store, exportID: t131ID(8000 + Int(id.suffix(4), radix: 16)!), diagnostic: diagnostic, profile: profile) }
    return RetentionFixture131(id: id, exportID: t131ID(8000), manifestSHA: String(repeating: "b", count: 64), archiveSHA: String(repeating: "a", count: 64))
}
func t131Originals(_ root: URL) throws -> [String: String] {
    // Foundation may expose /var and /private/var for the same fixture root.
    // Use the same POSIX representation for both sides of the containment test.
    func physicalPath(_ url: URL) throws -> String {
        guard let pointer = realpath(url.path, nil) else {
            throw NSError(domain: "retention131-original-realpath", code: Int(errno), userInfo: nil)
        }
        defer { free(pointer) }
        return String(cString: pointer)
    }
    let physicalRoot = try physicalPath(root)
    let rootPrefix = physicalRoot.hasSuffix("/") ? physicalRoot : physicalRoot + "/"
    var result: [String: String] = [:]
    for kind in ["NGG2Cycles", "NGG2RecoveryExports"] {
        let directory = root.appendingPathComponent(kind)
        guard FileManager.default.fileExists(atPath: directory.path) else { continue }
        for case let path as URL in FileManager.default.enumerator(at: directory, includingPropertiesForKeys: nil)! {
            var attributes = stat()
            t131Check(lstat(path.path, &attributes) == 0, "original_stat")
            if attributes.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG) {
                let physicalFile = try physicalPath(path)
                t131Check(physicalFile.hasPrefix(rootPrefix), "original_physical_containment")
                result[String(physicalFile.dropFirst(rootPrefix.count))] = t131SHA(try Data(contentsOf: path))
            }
        }
    }
    return result
}
