// Actual Runtime.handle and filesystem refusal; no prepared/gameplay replay.
import Foundation
import CryptoKit
#if canImport(Darwin)
import Darwin
#endif

func check127(_ condition: Bool, _ label: String) {
    if !condition { print("FAIL " + label); exit(1) }
}
func id127(_ number: Int) -> String { String(format: "%032x", number) }
func snapshot127(_ root: URL) throws -> [String: String] {
    let paths = FileManager.default.enumerator(at: root, includingPropertiesForKeys: [.isDirectoryKey])!
    var result: [String: String] = [:]
    for case let path as URL in paths {
        let name = String(path.path.dropFirst(root.path.count + 1))
        let attributes = try FileManager.default.attributesOfItem(atPath: path.path)
        let mode = (attributes[.posixPermissions] as? NSNumber)?.intValue ?? -1
        if attributes[.type] as? FileAttributeType == .typeDirectory { result[name] = "directory:" + String(mode) }
        else {
            let bytes = try Data(contentsOf: path)
            result[name] = String(mode) + ":" + String(bytes.count) + ":" + SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
        }
    }
    return result
}

let selected127 = CommandLine.arguments.dropFirst().first ?? "namespace_count"
let root127 = FileManager.default.temporaryDirectory.appendingPathComponent("ngg2-storage127-" + UUID().uuidString)
try FileManager.default.createDirectory(at: root127, withIntermediateDirectories: false,
    attributes: [.posixPermissions: NSNumber(value: 0o700)])
defer { try? FileManager.default.removeItem(at: root127) }
var support127 = root127
let requested127 = id127(1000)
let names127 = root127.appendingPathComponent("NGG2Cycles")
var expected127: [String: JSONValue]?
var expectedMessage127 = "Campaign storage quota is unavailable."

func expectation127(_ stage: String, _ kind: String, _ code: String, _ condition: String,
                    count: Int? = nil, available: Int? = nil) -> [String: JSONValue] {
    ["schema": .string("ngg2-storage-admission-v1"), "stage": .string(stage),
     "failure_kind": .string(kind), "failure_code": .string(code), "condition": .string(condition),
     "namespace_count": count.map { .int($0) } ?? .null,
     "available_bytes": available.map { .int($0) } ?? .null]
}
func createNames127(_ count: Int, collision: Bool = false) throws {
    try FileManager.default.createDirectory(at: names127, withIntermediateDirectories: false,
        attributes: [.posixPermissions: NSNumber(value: 0o700)])
    for index in 1...count {
        let name = collision ? requested127 : id127(index)
        let directory = names127.appendingPathComponent(name)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false,
            attributes: [.posixPermissions: NSNumber(value: 0o700)])
        // Inspection must not change even an uninterpreted pre-existing artifact.
        try Data(("original-" + name).utf8).write(to: directory.appendingPathComponent("original.bin"))
    }
}

NG2Fake.reset(.empty)
NG2CycleSpoolTestHooks.availableBytes = UInt64(4) * 1024 * 1024 * 1024
switch selected127 {
case "namespace_count":
    try createNames127(128)
    var volume127 = statfs()
    check127(statfs(root127.path, &volume127) == 0 && UInt64(volume127.f_bavail) * UInt64(volume127.f_bsize) >= 244 * 1024 * 1024,
        "storage127_actual_fixture_volume_has_one_slot_available")
    expected127 = expectation127("reservation", "limit", "campaign-namespace", "quota_namespace_count", count: 128)
case "namespace_collision":
    try createNames127(1, collision: true)
    expected127 = expectation127("reservation", "limit", "campaign-namespace", "quota_namespace_collision", count: 1)
case "space_insufficient":
    NG2CycleSpoolTestHooks.availableBytes = 244 * 1024 * 1024 - 1
    expected127 = expectation127("reservation", "limit", "escrow-quota", "quota_available_bytes",
        count: 0, available: 244 * 1024 * 1024 - 1)
case "support_missing":
    support127 = root127.appendingPathComponent("missing-support")
    expected127 = expectation127("quota_create", "io", "campaign-support", "quota_create")
case "namespace_invalid":
    try FileManager.default.createDirectory(at: names127, withIntermediateDirectories: false,
        attributes: [.posixPermissions: NSNumber(value: 0o700)])
    try FileManager.default.createDirectory(at: names127.appendingPathComponent("invalid-name"), withIntermediateDirectories: false,
        attributes: [.posixPermissions: NSNumber(value: 0o700)])
    expected127 = expectation127("reservation", "invalid", "session-entry", "namespace_inspection")
case "paused_refusal":
    RemoteSession.shared.paused = true
    expectedMessage127 = "Owner paused native control before campaign admission."
case "missing_namespace_allowed":
    let quota = try NG2CycleSpool.testCreateCampaignQuota(rootURL: root127, rootID: requested127, owner: NG2Runtime.appOwner)
    let before = try snapshot127(root127)
    let token = try quota.reserveNext(runID: requested127, index: 0, predecessorID: nil)
    check127(token.runID == requested127 && token.index == 0 && token.predecessorID == nil,
        "storage127_missing_cycle_namespace_retains_original_reservation_success")
    check127(try snapshot127(root127) == before, "storage127_successful_reservation_creates_no_namespace_or_file")
    print("PASS TEST127 storage " + selected127)
    exit(0)
default:
    check127(false, "storage127_known_case")
}

NG2RuntimeCycleTestHooks.spoolRoot = support127
let before127 = try snapshot127(root127)
let runtime127 = NG2Runtime.shared
let answer127 = runtime127.handle(method: "necro_native_start",
    params: ["run_id": .string(requested127), "_necro_owner": .string(NG2Runtime.appOwner)])
check127(answer127.0 == nil && answer127.1?.code == -32095 && answer127.1?.message == expectedMessage127,
    "storage127_original_public_refusal_code_and_message_unchanged")
check127(try snapshot127(root127) == before127, "storage127_public_refusal_keeps_all_existing_files_and_directories")
check127(!runtime127.hasLease && NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.paths().isEmpty,
    "storage127_refusal_has_no_lease_capture_or_game_input")
let data127 = answer127.1?.data ?? [:]
check127(data127["outcome"] == .string("definitive_not_started") && data127["retry_safe"] == .bool(true),
    "storage127_original_public_definitive_refusal_shape_unchanged")
if let expected = expected127 {
    check127(data127["storage_admission"]?.objectValue != nil, "storage127_public_refusal_has_fixed_storage_diagnostic")
    check127(Set(data127.keys) == ["outcome", "retry_safe", "storage_admission"] && data127["storage_admission"]?.objectValue == expected,
        "storage127_public_storage_diagnostic_matches_exact_guard_and_actual_reached_samples")
    let encoded = String(data: try JSONEncoder().encode(data127), encoding: .utf8)!
    check127(!encoded.contains(requested127) && !encoded.contains(root127.path) && !encoded.contains(NG2Runtime.appOwner),
        "storage127_public_diagnostic_retains_no_path_owner_or_run_identity")
    print("EVIDENCE TEST127 STORAGE " + encoded)
} else {
    check127(data127 == ["outcome": .string("definitive_not_started"), "retry_safe": .bool(true)], "storage127_old_nonstorage_refusal_has_no_new_data")
}
print("PASS TEST127 storage " + selected127)
