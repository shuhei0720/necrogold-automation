// Targeted public storage admission/drain; no phone or complete game replay.
// Immutable TEST116 helpers and procedural full-byte fixture helpers precede it.
func r128Check(_ value: Bool, _ label: String) {
    if !value { print("FAIL runtime_handover128_" + label); exit(1) }
}
let r128StatusKeys: Set<String> = ["schema", "operation_id", "state", "phase", "reason", "inventory_sha256",
    "inventory_bytes", "cycles_count", "recovery_count", "source_count", "file_count", "byte_count", "pending_count",
    "bundle_index_sha256", "bundle_bytes", "volume_count", "restart_required", "expires_at_ns"]
func r128Payload(_ answer: ([String: JSONValue]?, JSONRPCError?), _ id: String) -> [String: JSONValue] {
    r128Check(answer.1 == nil, "public_handover_has_no_rpc_error")
    let envelope = answer.0 ?? [:], value = envelope["payload"]?.objectValue ?? [:]
    r128Check(Set(envelope.keys) == ["schema", "run_id", "profile", "mode", "payload"]
        && envelope["schema"] == .string("ngg2-irregular-cycle-v1")
        && envelope["run_id"] == .string(id) && envelope["profile"] == .string("normal-1-1-irregular-v1")
        && envelope["mode"] == .string("storage_handover") && Set(value.keys) == r128StatusKeys
        && value["schema"] == .string("ngg2-storage-handover-v1") && value["operation_id"] == .string(id),
        "exact_public_envelope_and18fields")
    return value
}
func r128Wait(_ label: String, _ body: () -> Bool) {
    let end = Date().addingTimeInterval(40)
    while !body() && Date() < end { RunLoop.current.run(until: Date().addingTimeInterval(0.005)) }
    r128Check(body(), label)
}
func r128Signaled(_ semaphore: DispatchSemaphore, timeout: Double = 10) -> Bool {
    let end = Date().addingTimeInterval(timeout)
    repeat {
        if semaphore.wait(timeout: .now()) == .success { return true }
        RunLoop.current.run(until: Date().addingTimeInterval(0.005))
    } while Date() < end
    return false
}
#if NG2_HANDOVER_LEGACY_RED
// Red-only compatibility seam models the old untracked legacy worker. It
// supplies an unavailable signature, NEVER a Green result or production hook.
extension NG2Runtime {
    func registerLegacyStorageWork(_ item: DispatchWorkItem) -> Bool { true }
}
#endif
func r128NoAuthority() {
    r128Check(NG2Fake.requests == 0 && NG2Fake.countTouches() == 0 && NG2Fake.countActivations() == 0
        && NG2Fake.paths().isEmpty, "zero_capture_activation_touch_or_gesture")
}
func r128Snapshot(_ root: URL) throws -> [String: String] {
    var result: [String: String] = [:]
    for kind in ["NGG2Cycles", "NGG2RecoveryExports"] {
        let directory = root.appendingPathComponent(kind)
        guard FileManager.default.fileExists(atPath: directory.path) else { continue }
        let paths = [directory] + (FileManager.default.enumerator(at: directory,
            includingPropertiesForKeys: [.isRegularFileKey])?.allObjects as? [URL] ?? [])
        for path in paths {
            var value = stat(); r128Check(lstat(path.path, &value) == 0, "snapshot_stat")
            let key = String(path.path.dropFirst(root.path.count + 1))
            let identity = "\(value.st_dev):\(value.st_ino):\(value.st_uid):\(value.st_mode)"
            result[key] = value.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR) ? identity
                : identity + ":" + h128SHA(try Data(contentsOf: path))
        }
    }
    return result
}
let r128Case = CommandLine.arguments.dropFirst().first ?? "closed_wire"
let r128External = CommandLine.arguments.count > 2 ? URL(fileURLWithPath: CommandLine.arguments[2]) : nil
NG2Fake.reset(.empty)
let r128Root = r128External ?? root116
var r128Fixture: HandoverFixture128?
if r128Case != "retired_profiles" && r128Case != "retired_corruption" {
    r128Fixture = try h128Fixture(root: r128Root)
}
NG2RuntimeCycleTestHooks.spoolRoot = r128Root
let r128Runtime = NG2Runtime.shared
let r128Operation = h128ID(1_000_000)
func r128Call(_ action: String, extras: [String: JSONValue] = [:], operation: String = r128Operation,
              owner: String = "fixture-owner") -> ([String: JSONValue]?, JSONRPCError?) {
    var params: [String: JSONValue] = ["run_id": .string(operation), "mode": .string("storage_handover"),
        "action": .string(action), "_necro_owner": .string(owner)]
    for (key, value) in extras { params[key] = value }
    return r128Runtime.handle(method: "necro_native_irregular", params: params)
}
func r128Ready() -> [String: JSONValue] {
    let first = r128Payload(r128Call("preview"), r128Operation)
    r128Check(first["state"] == .string("queued"), "preview_admitted_as_noninput_queued")
    var status = first
    r128Wait("preview_real_worker_returns_ready") {
        status = r128Payload(r128Call("status"), r128Operation)
        return status["state"] == .string("ready")
    }
    r128Check(status["phase"] == .string("transfer") && status["reason"] == .string("none"), "preview_ready_shape")
    return status
}
func r128Inventory(_ status: [String: JSONValue]) throws -> Data {
    let sha = status["inventory_sha256"]!.stringValue!, total = status["inventory_bytes"]!.intValue!
    var bytes = Data(), offset = 0
    while offset < total {
        let answer = r128Call("inventory", extras: ["inventory_sha256": .string(sha), "offset": .int(offset)])
        let page = answer.0?["payload"]?.objectValue ?? [:]
        r128Check(answer.1 == nil && page["schema"] == .string("ngg2-storage-inventory-page-v1")
            && page["operation_id"] == .string(r128Operation) && page["inventory_sha256"] == .string(sha)
            && page["offset"] == .int(offset) && page["total_bytes"] == .int(total), "inventory_public_page_binding")
        let raw = Data(base64Encoded: page["data_base64"]?.stringValue ?? "") ?? Data()
        r128Check(!raw.isEmpty && raw.count <= 65536 && page["next_offset"] == .int(offset + raw.count), "inventory_page_length")
        bytes.append(raw); offset += raw.count
    }
    r128Check(h128SHA(bytes) == sha && bytes.count == total, "inventory_raw_byte_sha")
    return bytes
}
// Actual host ZIP bytes/CRC/fsync for these procedural fixture records. This
// small boundary helper is NOT the product iSH/Python3.9 helper acceptance.
let r128CustodyPython = #"""
import hashlib,json,os,stat,sys,zipfile
from pathlib import Path
root,folder,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
H=lambda b:hashlib.sha256(b).hexdigest()
def fsync_dir(path):
 fd=os.open(str(path),os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
def atomic(name,data):
 p=folder/(name+'.part')
 fd=os.open(str(p),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 os.replace(p,folder/name);fsync_dir(folder)
rows=[json.loads(line) for line in (folder/'inventory.ndjson').read_bytes().splitlines()]
header=rows[0];sources={r['source_id']:r for r in rows if r['kind']=='directory'}
files=[r for r in rows if r['kind']=='file']
assert len(files)==header['file_count'] and sum(r['bytes'] for r in files)==header['byte_count']
assert len(files)<=1024 and header['byte_count']<=64*1024*1024
zip_path=folder/'volume-0001.zip'
if mode=='build' and files:
 temp=folder/'volume-0001.zip.part'
 with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
  for row in files:
   source=sources[row['source_id']];data=(root/source['root']/source['directory']/row['name']).read_bytes()
   assert len(data)==row['bytes'] and H(data)==row['sha256']
   info=zipfile.ZipInfo('files/'+row['source_id']+'/'+row['artifact_id']);info.create_system=3
   info.external_attr=(stat.S_IFREG|row['mode'])<<16
   with z.open(info,'w',force_zip64=True) as f:f.write(data)
 with open(temp,'rb') as f:os.fsync(f.fileno())
 os.replace(temp,zip_path);fsync_dir(folder)
if files:
 with zipfile.ZipFile(zip_path) as z:
  assert z.testzip() is None and len(z.infolist())==len(files)
  for row in files:
   name='files/'+row['source_id']+'/'+row['artifact_id'];data=z.read(name)
   assert len(data)==row['bytes'] and H(data)==row['sha256']
   assert (z.getinfo(name).external_attr>>16)&0o7777==row['mode']
raw=zip_path.read_bytes() if files else b''
index=dict(schema='runtime-handover128-procedural-custody-v1',inventory_sha256=H((folder/'inventory.ndjson').read_bytes()),
 source_count=header['source_count'],file_count=len(files),byte_count=header['byte_count'],
 volumes=[] if not files else [dict(name=zip_path.name,bytes=len(raw),sha256=H(raw))])
index_raw=(json.dumps(index,sort_keys=True,separators=(',',':'))+'\n').encode()
if mode=='build':atomic('bundle-index.json',index_raw)
else:assert (folder/'bundle-index.json').read_bytes()==index_raw
with open(folder/'inventory.ndjson','rb') as f:os.fsync(f.fileno())
with open(folder/'bundle-index.json','rb') as f:os.fsync(f.fileno())
fsync_dir(folder);fsync_dir(root);fsync_dir(root.parent)
print(json.dumps(dict(schema='ngg2-full-handover-proof-v1',inventory_sha256=index['inventory_sha256'],
 bundle_index_sha256=H(index_raw),bundle_bytes=len(raw),volume_count=1 if files else 0,
 source_count=header['source_count'],file_count=len(files),byte_count=header['byte_count'],verification='sha256-crc-fsync-v1')))
"""#
var r128Custody: URL?
func r128ArchiveProof(_ ready: [String: JSONValue]) throws -> [String: JSONValue] {
    let catalog = try r128Inventory(ready)
    let directory = r128Root.appendingPathComponent("runtime-custody-" + r128Operation)
    try h128Directory(directory)
    try catalog.write(to: directory.appendingPathComponent("inventory.ndjson"))
    try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)],
        ofItemAtPath: directory.appendingPathComponent("inventory.ndjson").path)
    r128Custody = directory
    return try r128CustodyProof("build")
}
func r128CustodyProof(_ mode: String) throws -> [String: JSONValue] {
    let process = Process(), output = Pipe()
    process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
    process.arguments = ["python3", "-c", r128CustodyPython, r128Root.path, r128Custody!.path, mode]
    process.standardOutput = output
    try process.run(); let raw = output.fileHandleForReading.readDataToEndOfFile(); process.waitUntilExit()
    r128Check(process.terminationStatus == 0, "actual_host_zip_crc_sha_fsync_" + mode)
    return try JSONDecoder().decode([String: JSONValue].self, from: raw)
}
func r128Retire(_ ready: [String: JSONValue]) throws -> [String: JSONValue] {
    let proof = try r128ArchiveProof(ready)
    // Host validation may outlast idle TTL; perform the contract's fresh,
    // same-operation readonly revalidation before its sole destructive ACK.
    let refreshed = r128Ready()
    r128Check(refreshed["inventory_sha256"] == ready["inventory_sha256"], "same_snapshot_refresh_before_retire")
    var result = r128Payload(r128Call("retire", extras: ["proof": .object(proof)]), r128Operation)
    r128Wait("retire_actual_storage_worker_returns") {
        result = r128Payload(r128Call("status"), r128Operation)
        return result["state"] == .string("completed")
    }
    r128Check(try r128CustodyProof("verify") == proof, "actual_full_zip_survives_native_retirement")
    let accepted = r128Payload(r128Call("status", extras: ["proof": .object(proof)]), r128Operation)
    r128Check(accepted["state"] == .string("completed")
        && accepted["bundle_index_sha256"] == proof["bundle_index_sha256"],
        "resolver_never_closes_or_cancels_accepted_custody")
    return result
}

switch r128Case {
case "closed_wire":
    let before = try r128Snapshot(r128Root)
    let invalid: [[String: JSONValue]] = [
        ["run_id": .string(r128Operation), "mode": .string("storage_handover"), "action": .string("start"), "_necro_owner": .string("fixture-owner")],
        ["run_id": .string(r128Operation), "mode": .string("storage_handover"), "action": .string("preview"), "path": .string("/tmp"), "_necro_owner": .string("fixture-owner")]]
    for params in invalid {
        r128Check(r128Runtime.handle(method: "necro_native_irregular", params: params).1?.code == -32602, "reject_closed_action_or_extra_key")
    }
    r128Check(r128Call("preview", owner: "foreign-owner").1?.code == -32602, "reject_unauthenticated_owner")
    RemoteSession.shared.paused = true
    r128Check(r128Call("preview").1?.code == -32602, "reject_paused_owner")
    RemoteSession.shared.paused = false
    r128Check(try r128Snapshot(r128Root) == before, "invalid_requests_preserve_all_originals")
    _ = r128Ready(); r128NoAuthority()
case "request_reader":
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0), returned = DispatchSemaphore(value: 0)
    NG2RuntimeHandoverTestHooks.afterStorageReaderAdmission = { entered.signal(); _ = release.wait(timeout: .now() + 15) }
    DispatchQueue.global().async {
        _ = r128Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(h128ID(2_000_001)),
            "mode": .string("trial_support"), "_necro_owner": .string("fixture-owner")]); returned.signal()
    }
    r128Check(r128Signaled(entered), "real_rpc_reader_entered")
    r128Check(r128Payload(r128Call("preview"), r128Operation)["reason"] == .string("busy"), "rpc_reader_blocks_exclusive_claim")
    NG2RuntimeHandoverTestHooks.afterStorageReaderAdmission = nil; release.signal()
    r128Check(r128Signaled(returned), "real_rpc_reader_returned")
    _ = r128Ready(); r128NoAuthority()
case "persistence_return":
    let before = try r128Snapshot(r128Root), entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
    NG2RuntimeHandoverTestHooks.afterPersistenceEnqueueBeforeReturn = { entered.signal(); _ = release.wait(timeout: .now() + 15) }
    _ = r128Payload(r128Call("preview"), r128Operation)
    r128Check(r128Signaled(entered), "real_preview_writer_at_tail")
    r128Check(r128Payload(r128Call("status"), r128Operation)["state"] == .string("queued")
        && r128Runtime.hasLease && !r128Runtime.beginStreamCapture(), "writer_actual_return_owns_exclusion")
    #if NG2_HANDOVER_LEGACY_CASES
    let lateLegacy = DispatchWorkItem { r128Check(false, "refused_legacy_body_must_not_execute") }
    r128Check(r128Runtime.storageMaintenanceBlocksLegacy && !r128Runtime.registerLegacyStorageWork(lateLegacy),
        "maintenance_refuses_legacy_before_perform_and_skips_keepawake")
    #endif
    let start = r128Runtime.handle(method: "necro_native_start", params: ["run_id": .string(h128ID(2_000_002)),
        "profile": .string("normal-1-1-irregular-v1"), "continuous_campaign": .bool(true), "_necro_owner": .string("fixture-owner")])
    r128Check(start.1?.code == -32095, "late_fresh_start_cannot_pass_active_writer")
    r128Check(try r128Snapshot(r128Root) == before, "writer_wait_preserves_originals")
    NG2RuntimeHandoverTestHooks.afterPersistenceEnqueueBeforeReturn = nil; release.signal()
    r128Wait("writer_tail_return_releases_exclusion") { r128Payload(r128Call("status"), r128Operation)["state"] == .string("ready") }
    r128Check(!r128Runtime.hasLease, "no_exclusion_after_actual_return"); r128NoAuthority()
    #if NG2_HANDOVER_LEGACY_CASES
    r128Check(!r128Runtime.storageMaintenanceBlocksLegacy, "completed_maintenance_restores_ordinary_keepawake")
    #endif
case "resident_cancel_io":
    let id = h128ID(2_000_004), base: [String: JSONValue] = ["run_id": .string(h128ID(2_000_004)), "_necro_owner": .string("fixture-owner")]
    var start = base; start["profile"] = .string("normal-1-1-v1")
    r128Check(r128Runtime.handle(method: "necro_native_start", params: start).1 == nil, "resident_run_admitted_before_disk_fault")
    let shard = r128Root.appendingPathComponent("NGG2Retired").appendingPathComponent(String(id.prefix(2)))
    try h128Directory(shard)
    let marker = shard.appendingPathComponent(id + ".json")
    try Data("corrupt marker for the already resident identity".utf8).write(to: marker)
    try FileManager.default.setAttributes([.posixPermissions: NSNumber(value: 0o600)], ofItemAtPath: marker.path)
    var rejectedLookup = false
    do { _ = try NG2CycleSpool.testRetiredIdentity(rootURL: r128Root, id: id) } catch { rejectedLookup = true }
    r128Check(rejectedLookup, "actual_persistent_lookup_failure_established")
    r128Check(r128Runtime.handle(method: "necro_native_cancel", params: base).1 == nil,
        "resident_cancel_does_not_wait_for_failed_persistent_lookup")
    r128Wait("resident_cached_status_survives_disk_fault") {
        r128Runtime.handle(method: "necro_native_status", params: base).0?["report"]?.objectValue?["workers_drained"] == .bool(true)
    }
    r128Check(r128Runtime.handle(method: "necro_native_start", params: start).1?.code == -32094,
        "fresh_start_still_fails_closed_on_corrupt_identity")
    r128NoAuthority()
case "main_return":
    let gate = NSLock(), rpcReturned = DispatchSemaphore(value: 0), nonMainDrained = DispatchSemaphore(value: 0)
    var mainActive = false, mainFinished = false, observedLiveMain = false
    NG2RuntimeHandoverTestHooks.beforeStorageWork = {
        gate.lock(); observedLiveMain = observedLiveMain || mainActive; gate.unlock()
    }
    DispatchQueue.main.async {
        r128Check(r128Runtime.leaseError("tap") == nil, "legacy_main_work_admitted_before_exclusive")
        gate.lock(); mainActive = true; gate.unlock()
        DispatchQueue.global().async { _ = r128Call("preview"); rpcReturned.signal() }
        r128Check(rpcReturned.wait(timeout: .now() + 15) == .success, "exclusive_claim_while_old_main_closure_runs")
        r128Runtime.testHandoverDrainNonMain { nonMainDrained.signal() }
        r128Check(nonMainDrained.wait(timeout: .now() + 15) == .success, "real_nonmain_fences_run_while_main_is_held")
        gate.lock(); mainActive = false; mainFinished = true; gate.unlock()
    }
    r128Wait("legacy_main_closure_returned") { gate.lock(); defer { gate.unlock() }; return mainFinished }
    r128Wait("preview_only_after_real_main_fifo_return") { r128Payload(r128Call("status"), r128Operation)["state"] == .string("ready") }
    gate.lock(); let overlapped = observedLiveMain; gate.unlock()
    r128Check(!overlapped, "main_actual_return_precedes_originals_catalog")
    NG2RuntimeHandoverTestHooks.beforeStorageWork = nil; r128NoAuthority()
case "noncampaign_capture_return":
    let heldLock = NSLock(), release = DispatchSemaphore(value: 0)
    var held = false
    NG2RuntimeHandoverTestHooks.afterCaptureThreadEnqueueBeforeReturn = { _ in
        heldLock.lock(); held = true; heldLock.unlock(); _ = release.wait(timeout: .now() + 15)
    }
    let id = h128ID(2_000_003), base: [String: JSONValue] = ["run_id": .string(h128ID(2_000_003)), "_necro_owner": .string("fixture-owner")]
    var params = base; params["profile"] = .string("normal-1-1-v1")
    r128Check(r128Runtime.handle(method: "necro_native_start", params: params).1 == nil, "noncampaign_public_start")
    _ = r128Runtime.handle(method: "necro_native_cancel", params: base)
    r128Wait("noncampaign_real_thread_at_return_tail") { heldLock.lock(); defer { heldLock.unlock() }; return held }
    let cached = r128Runtime.handle(method: "necro_native_status", params: base)
    r128Check(cached.0?["report"]?.objectValue?["workers_drained"] == .bool(false) && r128Runtime.hasLease,
        "noncampaign_done_flag_is_not_actual_thread_termination")
    #if NG2_HANDOVER_LEGACY_CASES
    r128Check(!r128Runtime.storageMaintenanceBlocksLegacy, "ordinary_native_lease_does_not_disable_keepawake")
    #endif
    r128Check(r128Payload(r128Call("preview"), r128Operation)["reason"] == .string("busy"), "live_noncampaign_thread_blocks_handover")
    NG2RuntimeHandoverTestHooks.afterCaptureThreadEnqueueBeforeReturn = nil; release.signal()
    r128Wait("noncampaign_thread_really_finished") {
        r128Runtime.handle(method: "necro_native_status", params: ["run_id": .string(id), "_necro_owner": .string("fixture-owner")]).0?["report"]?.objectValue?["workers_drained"] == .bool(true)
    }
    _ = r128Ready(); r128NoAuthority()
#if NG2_HANDOVER_LEGACY_CASES
case "legacy_sync_return":
    let entered = DispatchSemaphore(value: 0), releaseToMain = DispatchSemaphore(value: 0)
    let mainRan = DispatchSemaphore(value: 0), itemReturned = DispatchSemaphore(value: 0)
    let maintenanceEntered = DispatchSemaphore(value: 0), releaseMaintenance = DispatchSemaphore(value: 0)
    let gate = NSLock(); var lateMainDuringExclusion = false
    NG2RuntimeHandoverTestHooks.beforeStorageWork = {
        maintenanceEntered.signal(); _ = releaseMaintenance.wait(timeout: .now() + 15)
    }
    let item = DispatchWorkItem {
        entered.signal(); _ = releaseToMain.wait(timeout: .now() + 15)
        DispatchQueue.main.sync {
            gate.lock(); lateMainDuringExclusion = r128Runtime.hasLease; gate.unlock()
            mainRan.signal()
        }
    }
    r128Check(r128Runtime.registerLegacyStorageWork(item), "legacy_sync_registered_before_perform")
    DispatchQueue.global().async { item.perform(); itemReturned.signal() }
    r128Check(r128Signaled(entered), "legacy_sync_actual_perform_parked_before_main_enqueue")
    let answer = r128Payload(r128Call("preview"), r128Operation)
    if answer["state"] == .string("queued") {
        r128Check(r128Signaled(maintenanceEntered), "maintenance_passed_old_main_fifo_before_late_enqueue")
        releaseToMain.signal(); r128Check(r128Signaled(mainRan), "admitted_sync_dispatch_enqueues_main_after_fifo")
        gate.lock(); let overlap = lateMainDuringExclusion; gate.unlock()
        r128NoAuthority()
        print("EVIDENCE RUNTIME128 legacy_sync_item_perform_inflight=true maintenance_passed_main_fence=true late_main_during_exclusion=" + String(overlap))
    }
    r128Check(answer["state"] == .string("blocked") && answer["reason"] == .string("busy"),
        "legacy_sync_dispatch_actual_return_prevents_late_main_race")
    NG2RuntimeHandoverTestHooks.beforeStorageWork = nil
    releaseToMain.signal(); releaseMaintenance.signal()
    r128Check(r128Signaled(mainRan) && r128Signaled(itemReturned), "legacy_sync_dispatch_and_main_really_returned")
    let complete = DispatchSemaphore(value: 0)
    item.notify(queue: .global()) { complete.signal() }
    r128Check(r128Signaled(complete), "legacy_sync_dispatch_item_is_complete")
    _ = r128Ready(); r128NoAuthority()
case "legacy_async_return":
    let entered = DispatchSemaphore(value: 0), releaseBody = DispatchSemaphore(value: 0)
    let tail = DispatchSemaphore(value: 0), releaseTail = DispatchSemaphore(value: 0)
    let item = DispatchWorkItem {
        entered.signal(); _ = releaseBody.wait(timeout: .now() + 15)
        tail.signal(); _ = releaseTail.wait(timeout: .now() + 15)
    }
    r128Check(r128Runtime.registerLegacyStorageWork(item), "legacy_work_registration_before_enqueue")
    DispatchQueue.global().async(execute: item)
    r128Check(r128Signaled(entered), "real_legacy_dispatch_item_started")
    let answer = r128Payload(r128Call("preview"), r128Operation)
    r128NoAuthority()
    print("EVIDENCE RUNTIME128 legacy_actual_dispatch_item_inflight=true preview_state=" + (answer["state"]?.stringValue ?? "missing"))
    r128Check(answer["state"] == .string("blocked") && answer["reason"] == .string("busy"),
        "legacy_async_actual_return_prevents_preview")
    releaseBody.signal(); r128Check(r128Signaled(tail), "legacy_body_finished_callback_tail_still_running")
    r128Check(item.wait(timeout: .now()) == .timedOut
        && r128Payload(r128Call("preview"), r128Operation)["reason"] == .string("busy"),
        "legacy_dispatch_completion_is_stronger_than_body_done")
    let complete = DispatchSemaphore(value: 0)
    item.notify(queue: .global()) { complete.signal() }
    releaseTail.signal()
    r128Check(r128Signaled(complete), "legacy_dispatch_item_actual_completion")
    _ = r128Ready(); r128NoAuthority()
#endif
case "owner_loss", "deadline_before_worker":
    let before = try r128Snapshot(r128Root), entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
    let returned = DispatchSemaphore(value: 0), clockLock = NSLock()
    var now = DispatchTime.now().uptimeNanoseconds
    if r128Case == "deadline_before_worker" {
        NG2RuntimeTestHooks.clock = { clockLock.lock(); defer { clockLock.unlock() }; return now }
        NG2CycleSpoolTestHooks.handoverClock = NG2RuntimeTestHooks.clock
    }
    NG2RuntimeHandoverTestHooks.afterExclusiveAdmission = { entered.signal(); _ = release.wait(timeout: .now() + 15) }
    DispatchQueue.global().async { _ = r128Call("preview"); returned.signal() }
    r128Check(r128Signaled(entered), "exclusive_claim_before_owner_or_deadline_loss")
    if r128Case == "owner_loss" { NG2Fake.lock.lock(); NG2Fake.authenticatedOwnerActive = false; NG2Fake.lock.unlock() }
    else { clockLock.lock(); now += 300_000_000_000; clockLock.unlock() }
    NG2RuntimeHandoverTestHooks.afterExclusiveAdmission = nil; release.signal()
    r128Check(r128Signaled(returned), "preview_call_returned_without_input")
    r128Wait("cancelled_maintenance_actual_return") { !r128Runtime.hasLease }
    NG2Fake.lock.lock(); NG2Fake.authenticatedOwnerActive = true; NG2Fake.lock.unlock()
    let result = r128Payload(r128Call("status"), r128Operation)
    r128Check(result["state"] == .string("blocked")
        && result["reason"] == .string(r128Case == "owner_loss" ? "owner_inactive" : "expired"), "preintent_loss_is_definitive_no_retirement")
    r128Check(try r128Snapshot(r128Root) == before, "preintent_loss_preserves_originals"); r128NoAuthority()
case "stream_busy":
    r128Check(r128Runtime.beginStreamCapture(), "legacy_capture_admission_owned")
    r128Check(r128Payload(r128Call("preview"), r128Operation)["reason"] == .string("busy"), "legacy_capture_blocks_preview")
    r128Runtime.endStreamCapture(); _ = r128Ready(); r128NoAuthority()
case "exporter_return":
    let source = r128Fixture!.physicalIDs[0]
    func query(_ mode: String, _ extra: [String: JSONValue] = [:]) -> ([String: JSONValue]?, JSONRPCError?) {
        var params: [String: JSONValue] = ["run_id": .string(source), "mode": .string(mode), "_necro_owner": .string("fixture-owner")]
        for (key, value) in extra { params[key] = value }
        return r128Runtime.handle(method: "necro_native_irregular", params: params)
    }
    var manifest: [String: JSONValue] = [:]
    r128Wait("real_readonly_exporter_manifest") {
        let answer = query("manifest"); manifest = answer.0?["payload"]?.objectValue ?? [:]
        return answer.1 == nil && manifest["manifest_json"]?.stringValue != nil
    }
    let publication: [String: JSONValue] = ["export_id": manifest["export_id"]!,
        "manifest_sha256": manifest["manifest_sha256"]!, "archive_sha256": .string(String(repeating: "c", count: 64))]
    let entered = DispatchSemaphore(value: 0), release = DispatchSemaphore(value: 0)
    NG2CycleExportHandoverTestHooks.afterWorkBeforeReturn = { entered.signal(); _ = release.wait(timeout: .now() + 15) }
    _ = query("published", publication)
    r128Check(r128Signaled(entered), "real_export_publication_at_queue_tail")
    let accepted = query("published", publication)
    r128Check(accepted.1 == nil && accepted.0?["payload"]?.objectValue?["accepted"] == .bool(true), "published_retry_detaches_recovered_run")
    let before = try r128Snapshot(r128Root)
    _ = r128Payload(r128Call("preview"), r128Operation)
    r128Check(r128Payload(r128Call("status"), r128Operation)["state"] == .string("queued") && r128Runtime.hasLease,
        "weak_registry_fences_detached_exporter_actual_return")
    r128Check(try r128Snapshot(r128Root) == before, "detached_exporter_hold_cannot_modify_originals")
    NG2CycleExportHandoverTestHooks.afterWorkBeforeReturn = nil; release.signal()
    r128Wait("detached_exporter_return_then_preview_ready") { r128Payload(r128Call("status"), r128Operation)["state"] == .string("ready") }
    r128NoAuthority()
case "resolver_close":
    let ready = r128Ready(), proof = try r128ArchiveProof(ready)
    let before = try r128Snapshot(r128Root)
    let plain = r128Payload(r128Call("status"), r128Operation)
    r128Check(plain["state"] == .string("ready") && plain["bundle_index_sha256"] == .null,
        "plain_status_does_not_close_unapproved_operation")
    let resolved = r128Call("status", extras: ["proof": .object(proof)])
    r128Check(try r128Snapshot(r128Root) == before, "resolver_precondition_has_no_raw_retirement")
    r128NoAuthority()
    print("EVIDENCE RUNTIME128 resolver_unapproved_fullzip_verified=true rpc_error=" + String(resolved.1?.code ?? 0))
    // Resolver-specific preimplementation Red: the core handover implementation
    // still rejects this extra proof key. Every other precondition passed.
    var terminal = resolved.0?["payload"]?.objectValue ?? [:]
    if resolved.1 == nil {
        let end = Date().addingTimeInterval(40)
        while terminal["state"] != .string("failed") && Date() < end {
            RunLoop.current.run(until: Date().addingTimeInterval(0.005))
            terminal = r128Payload(r128Call("status", extras: ["proof": .object(proof)]), r128Operation)
        }
    }
    r128Check(resolved.1 == nil && terminal["state"] == .string("failed") && terminal["reason"] == .string("not_accepted"),
        "resolver_authoritatively_closes_unaccepted_operation")
    r128Check(terminal["phase"] == .string("none") && terminal["expires_at_ns"] == .null
        && terminal["inventory_sha256"] == ready["inventory_sha256"]
        && terminal["bundle_index_sha256"] == .null && terminal["bundle_bytes"] == .null && terminal["volume_count"] == .null,
        "durable_close_is_not_a_custody_acceptance")
    var lateRetire = r128Payload(r128Call("retire", extras: ["proof": .object(proof)]), r128Operation)
    r128Wait("late_old_retire_is_permanently_rejected") {
        if lateRetire["reason"] != .string("not_accepted") { lateRetire = r128Payload(r128Call("status"), r128Operation) }
        return lateRetire["reason"] == .string("not_accepted")
    }
    var latePreview = r128Payload(r128Call("preview"), r128Operation)
    r128Wait("closed_operation_preview_cannot_reopen") {
        if latePreview["reason"] != .string("not_accepted") { latePreview = r128Payload(r128Call("status"), r128Operation) }
        return latePreview["reason"] == .string("not_accepted")
    }
    // The preview retry deliberately removed the in-memory proof shortcut.
    // Reconciliation must not turn a native proof conflict into old success.
    var wrongProof = proof
    wrongProof["bundle_index_sha256"] = .string(String(repeating: "f", count: 64))
    if wrongProof["bundle_index_sha256"] == proof["bundle_index_sha256"] {
        wrongProof["bundle_index_sha256"] = .string(String(repeating: "0", count: 64))
    }
    var conflict = r128Payload(r128Call("status", extras: ["proof": .object(wrongProof)]), r128Operation)
    r128Wait("mismatching_closed_proof_gets_definitive_result") {
        if ["queued", "retiring"].contains(conflict["state"]?.stringValue ?? "") {
            conflict = r128Payload(r128Call("status"), r128Operation)
        }
        return !["queued", "retiring"].contains(conflict["state"]?.stringValue ?? "")
    }
    r128Check(conflict["state"] == .string("blocked") && conflict["reason"] == .string("conflict"),
        "reconciliation_preserves_mismatching_closed_proof_conflict")
    r128Check(try r128Snapshot(r128Root) == before && r128CustodyProof("verify") == proof,
        "closed_operation_keeps_all_raw_and_verified_host_volumes")
    r128NoAuthority()
case "seen_preserved", "poisoned_preserved":
    if r128Case == "seen_preserved" {
        for number in 0..<128 {
            let id = h128ID(3_000_000 + number)
            let base: [String: JSONValue] = ["run_id": .string(id), "_necro_owner": .string("fixture-owner")]
            var start = base; start["profile"] = .string("normal-1-1-v1")
            r128Check(r128Runtime.handle(method: "necro_native_start", params: start).1 == nil, "public_start_consumes_seen_identity")
            _ = r128Runtime.handle(method: "necro_native_cancel", params: base)
            r128Wait("public_cancel_drains_before_next_seen_identity") {
                r128Runtime.handle(method: "necro_native_status", params: base).0?["report"]?.objectValue?["workers_drained"] == .bool(true)
            }
        }
        r128NoAuthority()
    } else {
        NG2Fake.reset(.pause); NG2Fake.lock.lock(); NG2Fake.failTouch = true; NG2Fake.lock.unlock()
        let id = h128ID(3_000_000)
        _ = r128Runtime.handle(method: "necro_native_start", params: ["run_id": .string(id),
            "profile": .string("normal-1-1-v1"), "_necro_owner": .string("fixture-owner")])
        r128Wait("real_controller_unknown_callback_drains") {
            let report = r128Runtime.handle(method: "necro_native_status", params: ["run_id": .string(id), "_necro_owner": .string("fixture-owner")]).0?["report"]?.objectValue
            return report?["workers_drained"] == .bool(true) && report?["input_state"] == .int(4)
        }
        r128Check(NG2Fake.countTouches() == 1 && r128Runtime.hasLease, "real_unknown_poison_is_established")
    }
    let before = [NG2Fake.requests, NG2Fake.countActivations(), NG2Fake.countTouches(), NG2Fake.paths().count]
    let ready = r128Ready(), completed = try r128Retire(ready)
    r128Check(ready["restart_required"] == .bool(true) && completed["restart_required"] == .bool(true), "handover_never_resets_seen_or_poisoned")
    let denied = r128Runtime.handle(method: "necro_native_start", params: ["run_id": .string(h128ID(4_000_000)),
        "profile": .string("normal-1-1-v1"), "_necro_owner": .string("fixture-owner")])
    r128Check(denied.1 != nil && before == [NG2Fake.requests, NG2Fake.countActivations(), NG2Fake.countTouches(), NG2Fake.paths().count],
        "retirement_gives_no_new_input_after_safety_limit")
    if r128Case == "poisoned_preserved" { r128Check(r128Runtime.hasLease, "logical_unknown_ui_freeze_survives_handover") }
case "retired_profiles", "retired_corruption":
    r128Check(r128External != nil && CommandLine.arguments.count > 3, "fresh_process_requires_actual_retired_bridge")
    let ids = try JSONDecoder().decode([String].self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[3])))
    r128Check(r128Case == "retired_corruption" ? ids.count == 1 : ids.count >= 2,
        "bridge_has_required_consumed_identity_set")
    for id in ids {
        for profile in ["normal-1-1-v1", "normal-1-1-evidence-v2", "normal-1-1-cycle-v1", "normal-1-1-irregular-v1"] {
            var params: [String: JSONValue] = ["run_id": .string(id), "profile": .string(profile), "_necro_owner": .string("fixture-owner")]
            if profile == "normal-1-1-irregular-v1" { params["continuous_campaign"] = .bool(true); params["initial_restart"] = .bool(true) }
            let answer = r128Runtime.handle(method: "necro_native_start", params: params)
            r128Check(answer.0 == nil && answer.1?.code == (r128Case == "retired_corruption" ? -32094 : -32098), "fresh_process_all_profiles_reject_consumed_identity")
        }
        let answer = r128Runtime.handle(method: "necro_native_irregular", params: ["run_id": .string(id),
            "mode": .string("status"), "_necro_owner": .string("fixture-owner")])
        r128Check(answer.0 == nil && answer.1?.code == (r128Case == "retired_corruption" ? -32094 : -32098), "fresh_process_recovery_does_not_recreate_retired_raw")
        if r128Case == "retired_profiles", let saved = try NG2CycleSpool.testRetiredIdentity(rootURL: r128Root, id: id),
           let publication = saved["publication"] as? [String: Any], let profile = publication["profile"] as? String,
           let raw = publication["payload"] as? [String: Any] {
            let payload = try NG2CycleWire.decode(raw)
            let method = profile == "normal-1-1-irregular-v1" ? "necro_native_irregular" : "necro_native_cycle"
            let receipt = r128Runtime.handle(method: method, params: ["run_id": .string(id), "mode": .string("published"),
                "_necro_owner": .string("fixture-owner"), "export_id": payload["export_id"]!,
                "manifest_sha256": payload["manifest_sha256"]!, "archive_sha256": payload["archive_sha256"]!])
            r128Check(receipt.1 == nil && receipt.0?["payload"]?.objectValue == payload,
                "fresh_retired_original_publication_tuple_remains_idempotent")
        }
    }
    if r128Case == "retired_profiles" {
        // A fresh process must distinguish a consumed UUID from an eligible
        // fresh one; rejecting every start would not prove correct retirement.
        let fresh = h128ID(6_000_001)
        r128Check(!ids.contains(fresh), "fresh_control_identity_is_not_consumed")
        let base: [String: JSONValue] = ["run_id": .string(fresh), "_necro_owner": .string("fixture-owner")]
        var start = base; start["profile"] = .string("normal-1-1-v1")
        r128Check(r128Runtime.handle(method: "necro_native_start", params: start).1 == nil,
            "fresh_process_still_admits_eligible_new_identity")
        r128Check(r128Runtime.handle(method: "necro_native_cancel", params: base).1 == nil,
            "fresh_control_cancelled_before_main_bootstrap")
        r128Wait("fresh_control_actual_workers_drained") {
            r128Runtime.handle(method: "necro_native_status", params: base).0?["report"]?.objectValue?["workers_drained"] == .bool(true)
        }
    }
    r128NoAuthority()
default: r128Check(false, "known_case")
}
print("PASS TEST128 handover Runtime " + r128Case)
