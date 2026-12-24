// TEST094 private, immutable evidence store. This component never issues input.
import Foundation
import CryptoKit
import Compression
#if canImport(Darwin)
import Darwin
#else
import Glibc
#endif

#if NG2_RUNTIME_HOST_TEST
enum NG2CycleSpoolTestHooks {
    static var beforeBoundary: ((String) -> Bool)?
    static var beforeContentRead: ((String) -> Bool)?
    static var writeLimit: Int?
    static var availableBytes: UInt64?
    static var campaignDurationNS: UInt64?
    static var handoverClock: (() -> UInt64)?
}
#endif

final class NG2CycleSpool {
    static let width = 896, height = 414
    static let rasterBytes = width * height * 4
    static let maximumFrames = 44
    static let maximumRawBytes = 64 * 1024 * 1024
    static let maximumMetadataBytes = 2 * 1024 * 1024
    static let maximumExportTemporaryBytes = 2 * 1024 * 1024
    static let maximumPNGBytes = 88 * 1024 * 1024
    // TEST146: the run's controller trace from the creation call, kept as
    // `trace_part` records in their own room beside metadata: 64 MiB
    // compressed (the user's limit, 2026-12-13) as base64 with its records.
    // Metadata, the terminal credit and every other room are unchanged.
    static let maximumTraceBytes = 88 * 1024 * 1024
    static let traceKind = "trace_part"
    // 414 filter bytes + RGBA, 23 stored blocks, zlib wrapper and PNG chunks.
    static let storedPNGBytes = (width * 4 + 1) * height + 23 * 5 + 6 + 57

    // Storage reservations are never input authority. Recovery instances may
    // charge evidence/export bytes but cannot reserve or create another child.
    struct Reservation: Equatable {
        let tokenID: String
        let rootID: String
        let runID: String
        let index: Int
        let predecessorID: String?
        var payload: [String: Any] {
            ["schema": "ngg2-continuation-reservation-v1", "root_id": rootID,
             "run_id": runID, "index": index, "predecessor_id": predecessorID as Any? ?? NSNull(),
             "token_id": tokenID, "slot_bytes": CampaignQuota.slotBytes]
        }
    }
    fileprivate struct CampaignUsage {
        var raw: Int = 0
        var metadata: Int = 0
        var png: Int = 0
        var temporary: Int = 0
        var trace: Int = 0
        var total: Int { raw + metadata + png + temporary + trace }
    }
    final class CampaignQuota {
        // raw 64 + PNG 88 + metadata 2 + temporary 2 + trace 88 (TEST146).
        static let slotBytes = 244 * 1024 * 1024
        // The slot the builds before TEST146 reserved. Their spools stay on
        // the phone and are still read; new reservations use slotBytes.
        static let previousSlotBytes = 156 * 1024 * 1024
        static let maximumSlots = 16
        static let maximumBytes = maximumSlots * slotBytes
        private final class Slot {
            let token: Reservation
            var state = 0 // reserved/creating/created/sealed/published/failed
            var writers: [String: CampaignUsage] = [:]
            var activeAtomic:[String:(baseline:Int,bytes:Int)]=[:]
            init(_ token: Reservation) { self.token = token }
            func effective(_ usage:CampaignUsage,writer:String) -> CampaignUsage {
                var result=usage
                if let active=activeAtomic[writer] { result.temporary=max(result.temporary,active.baseline+active.bytes) }
                return result
            }
            var usage: CampaignUsage {
                writers.reduce(CampaignUsage()) { a, entry in
                    let b=effective(entry.value,writer:entry.key)
                    return CampaignUsage(raw:a.raw+b.raw,metadata:a.metadata+b.metadata,png:a.png+b.png,temporary:a.temporary+b.temporary,trace:a.trace+b.trace)
                }
            }
        }
        let rootID: String
        fileprivate let rootURL: URL
        private let ownerSHA256: String
        private let storageOnly: Bool
        private let gate = NSLock()
        private var slots: [String: Slot] = [:]
        private var order: [String] = []
        private var rootTimes: (UInt64, UInt64)?
        private var clocks: Set<String> = []
        fileprivate init(rootURL: URL, rootID: String, owner: String, storageOnly: Bool = false) throws {
            guard NG2CycleSpool.isHex(rootID, count: 32), !owner.isEmpty, owner.utf8.count <= 4096 else {
                throw Failure.invalid("campaign-identity")
            }
            self.rootURL = rootURL; self.rootID = rootID; self.storageOnly = storageOnly
            ownerSHA256 = NG2CycleSpool.sha(Data(owner.utf8))
            let fd = open(rootURL.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard fd >= 0 else { throw Failure.io("campaign-support") }; defer { close(fd) }
            try NG2CycleSpool.validateSupport(fd)
        }
        /// Whether one more full slot fits beside what is there.
        static func admits(published: [Int], unpublished: Int) -> Bool {
            published.reduce(0, +) + (unpublished + 1) * slotBytes <= maximumBytes
        }
        func reserveNext(runID: String, index: Int, predecessorID: String?,
                         admissionTrace: StorageAdmissionTrace? = nil) throws -> Reservation {
            gate.lock(); defer { gate.unlock() }
            admissionTrace?.beginReservation()
            guard !storageOnly, NG2CycleSpool.isHex(runID, count: 32), index == order.count,
                  index < 128, slots[runID] == nil,
                  (index == 0 ? runID == rootID && predecessorID == nil : predecessorID == order.last) else {
                throw Failure.invalid("campaign-reservation-identity")
            }
            try NG2CycleSpool.assertHandoverAdmission(rootURL: rootURL, id: runID)
            admissionTrace?.condition = .quotaSlotCount
            guard slots.values.filter({ $0.state != 4 }).count < Self.maximumSlots else {
                throw Failure.limit("escrow-quota")
            }
            admissionTrace?.condition = .namespaceInspection
            let names = try NG2CycleSpool.namespaceIDs(rootURL: rootURL)
            admissionTrace?.namespaceCount = names.count
            let notCreated = order.filter { !names.contains($0) }.count
            guard !names.contains(runID), names.count + notCreated < 128 else {
                admissionTrace?.condition = names.contains(runID) ? .quotaNamespaceCollision : .quotaNamespaceCount
                throw Failure.limit("campaign-namespace")
            }
            // TEST166: runs published while the campaign goes on leave the slot
            // count, but their files stay until it has ended.  What they
            // really hold counts against the same total.
            admissionTrace?.condition = .quotaPublishedBytes
            guard Self.admits(published: slots.values.filter({ $0.state == 4 }).map { $0.usage.total },
                              unpublished: slots.values.filter({ $0.state != 4 }).count) else {
                throw Failure.limit("escrow-quota")
            }
            try available(required: remaining() + Self.slotBytes, admissionTrace: admissionTrace)
            let token = Reservation(tokenID: UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased(),
                rootID: rootID, runID: runID, index: index, predecessorID: predecessorID)
            slots[runID] = Slot(token); order.append(runID)
            return token
        }
        fileprivate func begin(_ token: Reservation, owner: String, provenance: [String: Any]) throws {
            gate.lock(); defer { gate.unlock() }
            guard !storageOnly, ownerSHA256 == NG2CycleSpool.sha(Data(owner.utf8)),
                  let slot = slots[token.runID], slot.token == token, slot.state == 0,
                  let identity = NG2CycleSpool.continuousIdentity(provenance),
                  identity.root == token.rootID, identity.index == token.index,
                  identity.predecessor == token.predecessorID,
                  let clock = provenance["clock_id"] as? String, NG2CycleSpool.isHex(clock, count: 32),
                  !clocks.contains(clock), provenance["native_profile"] as? String == "normal-1-1-irregular-v1" else {
                throw Failure.invalid("campaign-create-token")
            }
            if token.index > 0 {
                guard let predecessor=token.predecessorID,slots[predecessor]?.state == 3 else {
                    throw Failure.invalid("campaign-predecessor-not-sealed")
                }
            }
            if let times = rootTimes {
                guard times.0 == identity.started, times.1 == identity.deadline else {
                    throw Failure.invalid("campaign-root-time")
                }
            } else {
                guard token.index == 0 else { throw Failure.invalid("campaign-root-first") }
                rootTimes = (identity.started, identity.deadline)
            }
            try available(required: remaining())
            clocks.insert(clock); slot.state = 1
        }
        fileprivate func failed(_ token: Reservation) {
            gate.lock(); defer { gate.unlock() }
            if let slot = slots[token.runID], slot.token == token, slot.state == 1 { slot.state = 5 }
        }
        fileprivate func created(_ token: Reservation, writer: String, usage: CampaignUsage) throws {
            gate.lock(); defer { gate.unlock() }
            guard let slot = slots[token.runID], slot.token == token, slot.state == 1 else {
                throw Failure.invalid("campaign-create-state")
            }
            try validate(slot: slot, writer: writer, usage: usage)
            slot.writers[writer] = usage; slot.state = 2
        }
        fileprivate func check(runID: String, writer: String, usage: CampaignUsage) throws {
            gate.lock(); defer { gate.unlock() }
            guard let slot = slots[runID], slot.state != 0 else { throw Failure.invalid("campaign-slot") }
            try validate(slot: slot, writer: writer, usage: usage)
            let additional=slot.state == 4 ? max(0,usage.total-(slot.writers[writer]?.total ?? 0))
                + NG2CycleSpool.maximumExportTemporaryBytes : 0
            try available(required: remaining()+additional)
        }
        // The part is reserved under the same quota gate as every writer.
        // Its bytes remain charged until the actual rename/fault inventory
        // replaces them; another writer cannot pass the same transient space.
        fileprivate func reserveAtomic(runID:String,writer:String,usage:CampaignUsage,bytes:Int) throws {
            gate.lock();defer { gate.unlock() }
            guard bytes > 0,bytes <= NG2CycleSpool.maximumExportTemporaryBytes,
                  let slot=slots[runID],slot.state != 0,slot.activeAtomic[writer] == nil else { throw Failure.invalid("campaign-atomic") }
            var projected=usage;projected.temporary += bytes
            try validate(slot:slot,writer:writer,usage:projected)
            let additional=slot.state == 4 ? max(0,projected.total-(slot.writers[writer]?.total ?? 0))
                + NG2CycleSpool.maximumExportTemporaryBytes : 0
            try available(required:remaining()+additional)
            slot.writers[writer]=usage
            slot.activeAtomic[writer]=(usage.temporary,bytes)
        }
        fileprivate func completeAtomic(runID:String,writer:String,usage:CampaignUsage) throws {
            gate.lock();defer { gate.unlock() }
            guard let slot=slots[runID] else { throw Failure.invalid("campaign-slot") }
            let active=slot.activeAtomic.removeValue(forKey:writer)
            do { try validate(slot:slot,writer:writer,usage:usage) }
            catch { if let active { slot.activeAtomic[writer]=active };throw error }
            slot.writers[writer]=usage
        }
        fileprivate func charge(runID: String, writer: String, usage: CampaignUsage) throws {
            gate.lock(); defer { gate.unlock() }
            guard let slot = slots[runID] else { throw Failure.invalid("campaign-slot") }
            try validate(slot: slot, writer: writer, usage: usage); slot.writers[writer] = usage
        }
        fileprivate func seal(runID: String) throws {
            gate.lock(); defer { gate.unlock() }
            guard let slot = slots[runID], slot.state == 2 else { throw Failure.invalid("campaign-seal-state") }
            slot.state = 3
        }
        fileprivate func published(runID: String) {
            gate.lock(); defer { gate.unlock() }; slots[runID]?.state = 4
        }
        fileprivate func contains(_ token: Reservation) -> Bool {
            gate.lock(); defer { gate.unlock() }
            return slots[token.runID]?.token == token && slots[token.runID]?.state == 0 && !storageOnly
        }
        // Reconstructed counters are evidence capacity only. They cannot mint
        // a live token or reopen a child, including after a process restart.
        fileprivate func restore(runID:String, identity:(root:String,index:Int,predecessor:String?,started:UInt64,deadline:UInt64),
                                 writer:String, usage:CampaignUsage, published:Bool) throws {
            gate.lock(); defer { gate.unlock() }
            guard storageOnly,identity.root == rootID,identity.index < 128 else { throw Failure.invalid("campaign-recovery") }
            if let times=rootTimes {
                guard times.0 == identity.started && times.1 == identity.deadline else { throw Failure.invalid("campaign-recovery-time") }
            } else { rootTimes=(identity.started,identity.deadline) }
            let slot:Slot
            if let existing=slots[runID] { slot=existing }
            else {
                guard slots.count < 128,(published || slots.values.filter({$0.state != 4}).count < 16),
                      !slots.values.contains(where:{$0.token.index == identity.index}) else {
                    throw Failure.limit("escrow-quota")
                }
                let token=Reservation(tokenID:UUID().uuidString.replacingOccurrences(of:"-",with:"").lowercased(),
                    rootID:rootID,runID:runID,index:identity.index,predecessorID:identity.predecessor)
                slot=Slot(token);slot.state=published ? 4 : 3;slots[runID]=slot;order.append(runID)
            }
            try validate(slot:slot,writer:writer,usage:usage);slot.writers[writer]=usage
        }
        private func validate(slot: Slot, writer: String, usage: CampaignUsage) throws {
            var all = slot.writers; all[writer] = usage
            let total = all.reduce(CampaignUsage()) { a, entry in
                let b=slot.effective(entry.value,writer:entry.key)
                return CampaignUsage(raw:a.raw+b.raw,metadata:a.metadata+b.metadata,png:a.png+b.png,temporary:a.temporary+b.temporary,trace:a.trace+b.trace)
            }
            guard total.raw >= 0, total.raw <= NG2CycleSpool.maximumRawBytes,
                  total.metadata >= 0, total.metadata <= NG2CycleSpool.maximumMetadataBytes,
                  total.png >= 0, total.png <= NG2CycleSpool.maximumPNGBytes,
                  total.temporary >= 0,total.temporary <= NG2CycleSpool.maximumExportTemporaryBytes,
                  total.trace >= 0, total.trace <= NG2CycleSpool.maximumTraceBytes,
                  total.total <= Self.slotBytes else {
                throw Failure.limit("campaign-slot-bytes")
            }
        }
        private func remaining() -> Int {
            slots.values.filter { $0.state != 4 }.reduce(0) { $0 + Self.slotBytes - $1.usage.total }
        }
        fileprivate func handoverReservationBytes() -> Int {
            gate.lock(); defer { gate.unlock() }; return remaining()
        }
        private func available(required: Int, admissionTrace: StorageAdmissionTrace? = nil) throws {
            admissionTrace?.condition = .quotaRequiredBytes
            guard required >= 0, required <= Self.maximumBytes else { throw Failure.limit("escrow-quota") }
            admissionTrace?.condition = .spaceInspection
            let fd = open(rootURL.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard fd >= 0 else { throw Failure.io("campaign-support") }; defer { close(fd) }
            try NG2CycleSpool.validateSupport(fd)
            let observed = try NG2CycleSpool.availableBytes(fd)
            admissionTrace?.availableBytes = observed <= UInt64(Int64.max) ? Int(observed) : nil
            admissionTrace?.condition = .quotaAvailableBytes
            guard observed >= UInt64(required) else { throw Failure.limit("escrow-quota") }
        }
    }
    private final class WeakCampaignQuota {
        weak var value:CampaignQuota?
        init(_ value:CampaignQuota) { self.value=value }
    }
    private static let recoveredQuotaGate=NSLock()
    private static var recoveredQuotas:[String:WeakCampaignQuota]=[:]
    private typealias RecoveryIdentity = (root:String,index:Int,predecessor:String?,started:UInt64,deadline:UInt64)
    // These values deliberately retain no spool, JSON payload, raster or ledger.
    // The context belongs to one discovery/recovery call, never input authority.
    private struct RecoveryFacts {
        let identity: RecoveryIdentity?
        let sealed: Bool
        let nextRunID: String?
        let successors: [Reservation]
        let hasMarkers: Bool
        let continuousHeader: Bool
        let usage: Result<CampaignUsage,Error>
        let ownPublication: Result<Bool,Error>
    }
    private final class RecoveryScan {
        let facts: [String:RecoveryFacts]
        var identities: [String:RecoveryIdentity] = [:]
        var conflictedRoots: Set<String> = []
        var quotas: [String:Result<CampaignQuota,Error>] = [:]
        init(_ facts: [String:RecoveryFacts]) {
            self.facts=facts
            for (id,source) in facts {
                if let identity=source.identity,
                   (identity.index == 0 ? id == identity.root : identity.predecessor != id) {
                    identities[id]=identity
                }
            }
            for (id,source) in facts where source.sealed {
                guard let child=identities[id],child.index == 1,child.predecessor == child.root else { continue }
                if identities[child.root] == nil {
                    identities[child.root]=(child.root,0,nil,child.started,child.deadline)
                }
            }
            for (id,source) in facts where source.sealed {
                guard let parent=identities[id],let next=source.nextRunID,
                      let token=source.successors.first(where:{$0.rootID == parent.root
                        && $0.index == parent.index+1 && $0.predecessorID == id}) else { continue }
                let child:RecoveryIdentity=(parent.root,token.index,id,parent.started,parent.deadline)
                if let previous=identities[next],
                   !(previous.root == child.root && previous.index == child.index && previous.predecessor == child.predecessor
                     && previous.started == child.started && previous.deadline == child.deadline) {
                    conflictedRoots.insert(previous.root);conflictedRoots.insert(child.root)
                    continue
                }
                identities[next]=child
            }
        }
    }
    static func releasingTemporaries<T>(_ body: () throws -> T) rethrows -> T {
        #if canImport(ObjectiveC)
        return try autoreleasepool(invoking:body)
        #else
        return try body()
        #endif
    }
    enum Failure: Error {
        case invalid(String), io(String), limit(String), readOnly, collision
    }
    // One fresh-start RPC owns this trace. It is never stored on a quota or
    // recovery cache, and records only values from operations already required
    // by admission. Building the refusal payload performs no filesystem reads.
    final class StorageAdmissionTrace {
        fileprivate enum Condition: String {
            case quotaCreate = "quota_create", reservationIdentity = "reservation_identity"
            case quotaSlotCount = "quota_slot_count", namespaceInspection = "namespace_inspection"
            case quotaNamespaceCollision = "quota_namespace_collision", quotaNamespaceCount = "quota_namespace_count"
            case quotaPublishedBytes = "quota_published_bytes"
            case quotaRequiredBytes = "quota_required_bytes", spaceInspection = "space_inspection"
            case quotaAvailableBytes = "quota_available_bytes"
        }
        fileprivate var condition = Condition.quotaCreate
        fileprivate var namespaceCount: Int?
        fileprivate var availableBytes: Int?
        fileprivate func beginReservation() {
            condition = .reservationIdentity; namespaceCount = nil; availableBytes = nil
        }
        func payload(_ error: Error) -> [String: Any] {
            let kind: String, label: String
            switch error {
            case Failure.invalid(let value): kind = "invalid"; label = value
            case Failure.io(let value): kind = "io"; label = value
            case Failure.limit(let value): kind = "limit"; label = value
            default: kind = "other"; label = "unclassified"
            }
            let codes: Set<String> = ["support-unavailable", "campaign-identity", "campaign-support", "support",
                "campaign-reservation-identity", "escrow-quota", "namespace", "root", "directory", "enumerate",
                "enumerate-read", "session-entry", "campaign-namespace", "space", "unclassified"]
            return ["schema": "ngg2-storage-admission-v1", "stage": condition == .quotaCreate ? "quota_create" : "reservation",
                "failure_kind": kind, "failure_code": codes.contains(label) ? label : "unclassified",
                "condition": condition.rawValue, "namespace_count": namespaceCount.map { $0 as Any } ?? NSNull(),
                "available_bytes": availableBytes.map { $0 as Any } ?? NSNull()]
        }
    }
    // Full-original handover never grants input or changes the live 128/16
    // limits. The durable receipt belongs to the authenticated custodian.
    static func handoverPreview(operationID: String, owner: String, deadline: UInt64,
        cancelled: () -> Bool, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try HandoverStore(root: applicationSupport(), operation: operationID, owner: owner)
            .preview(deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func handoverStatus(operationID: String, owner: String) throws -> [String: Any] {
        try HandoverStore(root: applicationSupport(), operation: operationID, owner: owner).status()
    }
    static func handoverResolve(operationID: String, owner: String, proof: [String: Any], deadline: UInt64,
        cancelled: () -> Bool, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try HandoverStore(root: applicationSupport(), operation: operationID, owner: owner)
            .resolve(proof, deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func handoverInventory(operationID: String, owner: String, inventorySHA: String, offset: Int) throws -> [String: Any] {
        try HandoverStore(root: applicationSupport(), operation: operationID, owner: owner).inventory(inventorySHA, offset: offset)
    }
    static func handoverChunk(operationID: String, owner: String, inventorySHA: String,
        sourceID: String, artifactID: String, offset: Int) throws -> [String: Any] {
        try HandoverStore(root: applicationSupport(), operation: operationID, owner: owner)
            .chunk(inventorySHA, sourceID: sourceID, artifactID: artifactID, offset: offset)
    }
    static func handoverCompressedChunk(operationID: String, owner: String, inventorySHA: String,
        sourceID: String, artifactID: String, offset: Int) throws -> [String: Any] {
        try HandoverStore(root: applicationSupport(), operation: operationID, owner: owner)
            .chunk(inventorySHA, sourceID: sourceID, artifactID: artifactID, offset: offset, compressed: true)
    }
    static func handoverRetire(operationID: String, owner: String, proof: [String: Any], deadline: UInt64,
        cancelled: () -> Bool, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try HandoverStore(root: applicationSupport(), operation: operationID, owner: owner)
            .retire(proof, deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func reconcileHandover() throws {
        try HandoverStore.reconcile(root: applicationSupport())
    }
    static func retiredIdentity(id: String) throws -> [String: Any]? {
        let root = try applicationSupport()
        try assertHandoverAdmission(rootURL: root, id: id, rejectRetired: false)
        return try HandoverStore.retired(root: root, id: id)
    }
    private static func assertHandoverAdmission(rootURL: URL, id: String, rejectRetired: Bool = true) throws {
        guard isHex(id, count: 32) else { throw Failure.invalid("identity") }
        try HandoverStore.checkNoJournal(root: rootURL)
        try RetentionStore.checkNoJournal(root: rootURL)
        if rejectRetired, try HandoverStore.retired(root: rootURL, id: id) != nil {
            throw Failure.invalid("evidence_retired")
        }
    }
    #if NG2_RUNTIME_HOST_TEST
    static func testHandoverPreview(rootURL: URL, operationID: String, owner: String, deadline: UInt64,
        cancelled: () -> Bool = { false }, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try HandoverStore(root: rootURL, operation: operationID, owner: owner)
            .preview(deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func testHandoverStatus(rootURL: URL, operationID: String, owner: String) throws -> [String: Any] {
        try HandoverStore(root: rootURL, operation: operationID, owner: owner).status()
    }
    static func testHandoverResolve(rootURL: URL, operationID: String, owner: String, proof: [String: Any], deadline: UInt64,
        cancelled: () -> Bool = { false }, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try HandoverStore(root: rootURL, operation: operationID, owner: owner)
            .resolve(proof, deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func testHandoverInventory(rootURL: URL, operationID: String, owner: String, inventorySHA: String, offset: Int) throws -> [String: Any] {
        try HandoverStore(root: rootURL, operation: operationID, owner: owner).inventory(inventorySHA, offset: offset)
    }
    static func testHandoverChunk(rootURL: URL, operationID: String, owner: String, inventorySHA: String,
        sourceID: String, artifactID: String, offset: Int) throws -> [String: Any] {
        try HandoverStore(root: rootURL, operation: operationID, owner: owner)
            .chunk(inventorySHA, sourceID: sourceID, artifactID: artifactID, offset: offset)
    }
    static func testHandoverCompressedChunk(rootURL: URL, operationID: String, owner: String, inventorySHA: String,
        sourceID: String, artifactID: String, offset: Int) throws -> [String: Any] {
        try HandoverStore(root: rootURL, operation: operationID, owner: owner)
            .chunk(inventorySHA, sourceID: sourceID, artifactID: artifactID, offset: offset, compressed: true)
    }
    static func testHandoverRetire(rootURL: URL, operationID: String, owner: String, proof: [String: Any], deadline: UInt64,
        cancelled: () -> Bool = { false }, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try HandoverStore(root: rootURL, operation: operationID, owner: owner)
            .retire(proof, deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func testReconcileHandover(rootURL: URL) throws { try HandoverStore.reconcile(root: rootURL) }
    static func testRetiredIdentity(rootURL: URL, id: String) throws -> [String: Any]? {
        try assertHandoverAdmission(rootURL: rootURL, id: id, rejectRetired: false)
        return try HandoverStore.retired(root: rootURL, id: id)
    }
    #endif

    static func retentionCleanup(operationID: String, owner: String, keepRunID: String?, deadline: UInt64,
        cancelled: () -> Bool, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try RetentionStore(root: applicationSupport(), operation: operationID, owner: owner, keep: keepRunID)
            .cleanup(deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func retentionStatus(operationID: String, owner: String, keepRunID: String?) throws -> [String: Any] {
        try RetentionStore(root: applicationSupport(), operation: operationID, owner: owner, keep: keepRunID).status()
    }
    static func retentionResolve(operationID: String, owner: String, keepRunID: String?, deadline: UInt64,
        cancelled: () -> Bool, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try RetentionStore(root: applicationSupport(), operation: operationID, owner: owner, keep: keepRunID)
            .resolve(deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func retentionRetiredRunIDs(operationID: String, owner: String, keepRunID: String?) throws -> [String] {
        try RetentionStore(root: applicationSupport(), operation: operationID, owner: owner, keep: keepRunID).retiredRunIDs()
    }
    static func reconcileRetention() throws {
        let root = try applicationSupport()
        try HandoverStore.reconcile(root: root)
        try RetentionStore.reconcile(root: root)
    }
    #if NG2_RUNTIME_HOST_TEST
    static func testRetentionCleanup(rootURL: URL, operationID: String, owner: String, keepRunID: String?, deadline: UInt64,
        cancelled: () -> Bool = { false }, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try RetentionStore(root: rootURL, operation: operationID, owner: owner, keep: keepRunID)
            .cleanup(deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func testRetentionStatus(rootURL: URL, operationID: String, owner: String, keepRunID: String?) throws -> [String: Any] {
        try RetentionStore(root: rootURL, operation: operationID, owner: owner, keep: keepRunID).status()
    }
    static func testRetentionResolve(rootURL: URL, operationID: String, owner: String, keepRunID: String?, deadline: UInt64,
        cancelled: () -> Bool = { false }, progress: (([String: Any]) -> Void)? = nil) throws -> [String: Any] {
        try RetentionStore(root: rootURL, operation: operationID, owner: owner, keep: keepRunID)
            .resolve(deadline: deadline, cancelled: cancelled, progress: progress)
    }
    static func testRetentionRetiredRunIDs(rootURL: URL, operationID: String, owner: String, keepRunID: String?) throws -> [String] {
        try RetentionStore(root: rootURL, operation: operationID, owner: owner, keep: keepRunID).retiredRunIDs()
    }
    static func testReconcileRetention(rootURL: URL) throws {
        try HandoverStore.reconcile(root: rootURL)
        try RetentionStore.reconcile(root: rootURL)
    }
    #endif

    private final class HandoverStore {
        static let maximumScratch = 129 * 1024 * 1024
        static let maximumDirectoryCatalog = 512 * 1024
        static let clockID = UUID().uuidString.lowercased()
        static let pair = ["NGG2Cycles", "NGG2RecoveryExports"]
        private enum Issue: Error { case unpublished(Int) }
        let root: URL, operation: String, owner: String, ownerHash: String
        init(root: URL, operation: String, owner: String) throws {
            guard NG2CycleSpool.isHex(operation, count: 32), !owner.isEmpty, owner.utf8.count <= 4096 else {
                throw Failure.invalid("handover-identity")
            }
            self.root = root; self.operation = operation; self.owner = owner
            ownerHash = NG2CycleSpool.sha(Data(owner.utf8))
        }
        static func now() -> UInt64 {
            #if NG2_RUNTIME_HOST_TEST
            if let value = NG2CycleSpoolTestHooks.handoverClock { return value() }
            #endif
            return DispatchTime.now().uptimeNanoseconds
        }
        static func point(_ name: String) throws {
            #if NG2_RUNTIME_HOST_TEST
            if NG2CycleSpoolTestHooks.beforeBoundary?(name) == false { throw Failure.io("injected-" + name) }
            #endif
        }
        static func support(_ root: URL) throws -> Int32 {
            let fd = open(root.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard fd >= 0 else { throw Failure.io("handover-support") }
            do { try NG2CycleSpool.validateSupport(fd); return fd }
            catch { close(fd); throw error }
        }
        static func directory(_ parent: Int32, _ name: String, create: Bool = false) throws -> Int32? {
            var existing = false
            if create {
                let result = mkdirat(parent, name, 0o700)
                if result != 0 && errno != EEXIST { throw Failure.io("handover-mkdir") }
                existing = result != 0
                if result == 0 && name == "NGG2Retired" { try point("handover_after_retired_mkdir_before_parent_sync") }
            }
            let fd = openat(parent, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            if fd < 0 && errno == ENOENT && !create { return nil }
            guard fd >= 0 else { throw Failure.io("handover-directory") }
            do {
                try NG2CycleSpool.validateDirectory(fd)
                // EEXIST can be the retry of mkdir whose parent sync failed.
                // Repair both inode and directory-entry durability as well.
                if create && (fsync(fd) != 0 || fsync(parent) != 0) { throw Failure.io("handover-parent-sync") }
                if create && existing && name == "NGG2Retired" { try point("handover_existing_retired_directory_sync") }
                return fd
            }
            catch { close(fd); throw error }
        }
        static func entries(_ fd: Int32, maximum: Int) throws -> [String] {
            let copy = dup(fd)
            guard copy >= 0, let stream = fdopendir(copy) else {
                if copy >= 0 { close(copy) }; throw Failure.io("handover-enumerate")
            }
            defer { closedir(stream) }
            // dup shares the directory offset. Every bounded enumeration must
            // begin at the first entry, including a second check after unlink.
            rewinddir(stream)
            var names: [String] = []
            while true {
                errno = 0
                guard let entry = readdir(stream) else {
                    if errno != 0 { throw Failure.io("handover-enumerate") }; break
                }
                let name = withUnsafePointer(to: &entry.pointee.d_name) {
                    $0.withMemoryRebound(to: CChar.self, capacity: 1) { String(cString: $0) }
                }
                if name == "." || name == ".." { continue }
                guard names.count < maximum else { throw Failure.limit("handover-entries") }
                names.append(name)
            }
            return names.sorted()
        }
        static func object(_ fd: Int32, _ name: String, maximum: Int = 1024 * 1024) throws -> [String: Any]? {
            var info = stat()
            if fstatat(fd, name, &info, AT_SYMLINK_NOFOLLOW) != 0 && errno == ENOENT { return nil }
            let bytes = try NG2CycleSpool.read(name, from: fd, maximum: maximum)
            guard let object = try JSONSerialization.jsonObject(with: bytes) as? [String: Any],
                  try NG2CycleSpool.canonical(object) == bytes else { throw Failure.invalid("handover-metadata") }
            return object
        }
        static func write(_ bytes: Data, fd: Int32) throws {
            try bytes.withUnsafeBytes { raw in
                var offset = 0
                while offset < raw.count {
                    let amount = DarwinOrGlibcWrite(fd, raw.baseAddress!.advanced(by: offset), raw.count - offset)
                    if amount < 0 && errno == EINTR { continue }
                    guard amount > 0 else { throw Failure.io("handover-write") }; offset += amount
                }
            }
        }
        static func DarwinOrGlibcWrite(_ fd: Int32, _ bytes: UnsafeRawPointer, _ count: Int) -> Int {
            #if canImport(Darwin)
            return Darwin.write(fd, bytes, count)
            #else
            return Glibc.write(fd, bytes, count)
            #endif
        }
        static func atomic(_ object: [String: Any], at fd: Int32, name: String,
                           afterRename: String? = nil) throws {
            let bytes = try NG2CycleSpool.canonical(object)
            guard bytes.count <= 1024 * 1024 else { throw Failure.limit("handover-metadata") }
            var prior = stat()
            if fstatat(fd, name, &prior, AT_SYMLINK_NOFOLLOW) == 0 {
                guard NG2CycleSpool.regular(prior), prior.st_uid == getuid(), prior.st_nlink == 1,
                      prior.st_mode & 0o077 == 0 else { throw Failure.invalid("handover-metadata-file") }
            } else if errno != ENOENT { throw Failure.io("handover-metadata-stat") }
            let temporary = ".tmp-" + UUID().uuidString.lowercased()
            let file = openat(fd, temporary, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard file >= 0 else { throw Failure.io("handover-metadata-create") }
            defer { close(file) }
            try write(bytes, fd: file)
            guard fsync(file) == 0, renameat(fd, temporary, fd, name) == 0 else {
                throw Failure.io("handover-metadata-sync")
            }
            if let afterRename { try point(afterRename) }
            guard fsync(fd) == 0 else { throw Failure.io("handover-metadata-sync") }
        }
        static func numeric(_ value: Any?) -> UInt64? { NG2CycleSpool.unsigned(value) }
        static func integer(_ value: Any?, maximum: UInt64 = UInt64(Int64.max)) -> Int? {
            guard let number = numeric(value), number <= maximum else { return nil }; return Int(number)
        }
        static func validStatus(_ value: [String: Any], operation: String) -> Bool {
            guard Set(value.keys) == ["schema", "operation_id", "state", "phase", "reason", "inventory_sha256",
                "inventory_bytes", "cycles_count", "recovery_count", "source_count", "file_count", "byte_count", "pending_count",
                "bundle_index_sha256", "bundle_bytes", "volume_count", "expires_at_ns"],
                value["schema"] as? String == "ngg2-storage-handover-v1", value["operation_id"] as? String == operation,
                let state = value["state"] as? String, ["queued", "ready", "retiring", "completed", "blocked", "failed", "unavailable"].contains(state),
                let phase = value["phase"] as? String, ["preview", "transfer", "verify", "commit", "reclaim", "done", "none"].contains(phase),
                let reason = value["reason"] as? String, ["none", "busy", "owner_inactive", "unpublished", "changed", "expired",
                    "quota", "integrity", "storage", "conflict", "not_found", "not_accepted"].contains(reason) else { return false }
            for key in ["inventory_sha256", "bundle_index_sha256"] {
                guard value[key] is NSNull || ((value[key] as? String).map { NG2CycleSpool.isHex($0, count: 64) } ?? false) else { return false }
            }
            let limits: [String: UInt64] = ["inventory_bytes": UInt64(maximumScratch), "cycles_count": 128, "recovery_count": 128,
                "source_count": 256, "file_count": 262144, "byte_count": UInt64(256 * CampaignQuota.slotBytes),
                "pending_count": 128, "bundle_bytes": UInt64(Int64.max), "volume_count": 262144, "expires_at_ns": UInt64(Int64.max)]
            for (key, limit) in limits {
                guard value[key] is NSNull || integer(value[key], maximum: limit) != nil else { return false }
            }
            if reason == "not_accepted" {
                guard state == "failed", phase == "none", value["expires_at_ns"] is NSNull,
                      value["bundle_index_sha256"] is NSNull, value["bundle_bytes"] is NSNull, value["volume_count"] is NSNull,
                      value["inventory_sha256"] is String, (integer(value["inventory_bytes"]) ?? 0) > 0,
                      ["cycles_count", "recovery_count", "source_count", "file_count", "byte_count", "pending_count"]
                        .allSatisfy({ integer(value[$0]) != nil }), numeric(value["pending_count"]) == 0,
                      numeric(value["source_count"]) == (numeric(value["cycles_count"]) ?? 0) + (numeric(value["recovery_count"]) ?? 0) else { return false }
            }
            return true
        }
        static func validAttributes(_ value: [String: Any]) -> Bool {
            guard Set(value.keys) == ["dev", "ino", "mode", "bytes", "ctime_s", "ctime_ns"],
                  integer(value["dev"]) != nil, integer(value["ino"]) != nil,
                  let mode = integer(value["mode"], maximum: 0o7777), mode & 0o077 == 0,
                  integer(value["bytes"]) != nil, integer(value["ctime_s"]) != nil,
                  integer(value["ctime_ns"], maximum: 999_999_999) != nil else { return false }
            return true
        }
        static func validDirectoryName(_ value: String, root: String) -> Bool {
            if root == "NGG2Cycles" { return NG2CycleSpool.isHex(value, count: 32) }
            return root == "NGG2RecoveryExports" && value.count == 65
                && value[value.index(value.startIndex, offsetBy: 32)] == "-"
                && NG2CycleSpool.isHex(String(value.prefix(32)), count: 32)
                && NG2CycleSpool.isHex(String(value.suffix(32)), count: 32)
        }
        static func validPublication(_ value: Any?) -> Bool {
            if value is NSNull { return true }
            guard let publication = value as? [String: Any], Set(publication.keys) == ["profile", "payload"],
                  let profile = publication["profile"] as? String,
                  ["normal-1-1-cycle-v1", "normal-1-1-irregular-v1"].contains(profile),
                  let payload = publication["payload"] as? [String: Any],
                  Set(payload.keys) == ["accepted", "export_id", "manifest_sha256", "archive_sha256", "receipt_sha256"],
                  NG2CycleSpool.strictBool(payload["accepted"]) == true,
                  let export = payload["export_id"] as? String, NG2CycleSpool.isHex(export, count: 32) else { return false }
            return ["manifest_sha256", "archive_sha256", "receipt_sha256"].allSatisfy {
                (payload[$0] as? String).map { NG2CycleSpool.isHex($0, count: 64) } ?? false
            }
        }
        static func validateSummary(_ value: [String: Any]) throws {
            guard Set(value.keys) == ["roots", "directories", "identities", "reservation_bytes", "cycles_count",
                "recovery_count", "source_count", "file_count", "byte_count", "pending_count"],
                let roots = value["roots"] as? [[String: Any]], roots.count == 2,
                let directories = value["directories"] as? [[String: Any]], directories.count <= 256,
                let identities = value["identities"] as? [[String: Any]], identities.count <= 256,
                integer(value["reservation_bytes"]) != nil,
                let cycles = integer(value["cycles_count"], maximum: 128), let recovery = integer(value["recovery_count"], maximum: 128),
                integer(value["source_count"], maximum: 256) == directories.count, directories.count == cycles + recovery,
                let files = integer(value["file_count"], maximum: 262144),
                let bytes = integer(value["byte_count"], maximum: UInt64(256 * CampaignQuota.slotBytes)),
                integer(value["pending_count"], maximum: 128) == 0 else { throw Failure.invalid("handover-catalog") }
            for (index, row) in roots.enumerated() {
                guard row["root"] as? String == pair[index], let present = NG2CycleSpool.strictBool(row["present"]) else {
                    throw Failure.invalid("handover-catalog")
                }
                if present {
                    guard Set(row.keys) == ["root", "present", "mode", "dev", "ino"],
                          let mode = integer(row["mode"], maximum: 0o7777), mode & 0o077 == 0,
                          integer(row["dev"]) != nil, integer(row["ino"]) != nil else { throw Failure.invalid("handover-catalog") }
                } else {
                    guard Set(row.keys) == ["root", "present", "mode"], row["mode"] is NSNull else { throw Failure.invalid("handover-catalog") }
                }
            }
            var seen: Set<String> = [], actualFiles = 0, actualBytes = 0, actualCycles = 0, actualRecovery = 0
            var previousDirectory = ""
            for row in directories {
                guard Set(row.keys) == ["source_id", "root", "directory", "file_count", "byte_count", "descriptor_sha256"],
                      let kind = row["root"] as? String, let name = row["directory"] as? String,
                      validDirectoryName(name, root: kind), let id = row["source_id"] as? String,
                      id == NG2CycleSpool.sha(Data((kind + "/" + name).utf8)), seen.insert(id).inserted,
                      let descriptorHash = row["descriptor_sha256"] as? String, NG2CycleSpool.isHex(descriptorHash, count: 64),
                      let count = integer(row["file_count"], maximum: 1024),
                      let size = integer(row["byte_count"], maximum: UInt64(CampaignQuota.slotBytes)) else {
                    throw Failure.invalid("handover-catalog")
                }
                let order = (kind == pair[0] ? "0/" : "1/") + name
                guard order > previousDirectory else { throw Failure.invalid("handover-catalog") }
                previousDirectory = order
                if kind == pair[0] { actualCycles += 1 } else { actualRecovery += 1 }
                actualFiles += count; actualBytes += size
            }
            guard actualFiles == files, actualBytes == bytes, actualCycles == cycles, actualRecovery == recovery,
                  (cycles == 0 || NG2CycleSpool.strictBool(roots[0]["present"]) == true),
                  (recovery == 0 || NG2CycleSpool.strictBool(roots[1]["present"]) == true) else { throw Failure.invalid("handover-catalog") }
            seen.removeAll()
            for identity in identities {
                guard Set(identity.keys) == ["run_id", "publication"], let id = identity["run_id"] as? String,
                      NG2CycleSpool.isHex(id, count: 32), seen.insert(id).inserted else { throw Failure.invalid("handover-catalog") }
                guard validPublication(identity["publication"]) else { throw Failure.invalid("handover-publication") }
            }
        }
        static func validateSnapshot(_ summary: [String: Any], status: [String: Any], operation: String) throws {
            try validateSummary(summary)
            guard validStatus(status, operation: operation), let hash = status["inventory_sha256"] as? String,
                  NG2CycleSpool.isHex(hash, count: 64), let bytes = integer(status["inventory_bytes"], maximum: UInt64(maximumScratch)),
                  bytes > 0 else { throw Failure.invalid("handover-catalog") }
            for key in ["cycles_count", "recovery_count", "source_count", "file_count", "byte_count", "pending_count"] {
                guard numeric(summary[key]) == numeric(status[key]) else { throw Failure.invalid("handover-catalog") }
            }
        }
        static func descriptor(_ scratch: Int32, sourceID: String, summary: [String: Any]? = nil) throws -> [String: Any] {
            guard NG2CycleSpool.isHex(sourceID, count: 64),
                  let value = try object(scratch, "w-" + sourceID + ".json", maximum: maximumDirectoryCatalog),
                  Set(value.keys) == ["row", "attributes", "files"],
                  let directory = value["row"] as? [String: Any], let attributes = value["attributes"] as? [String: Any],
                  Set(directory.keys) == ["kind", "source_id", "root", "directory", "mode", "snapshot_sha256", "file_count", "byte_count"],
                  directory["kind"] as? String == "directory", directory["source_id"] as? String == sourceID,
                  let kind = directory["root"] as? String, let name = directory["directory"] as? String, validDirectoryName(name, root: kind),
                  NG2CycleSpool.sha(Data((kind + "/" + name).utf8)) == sourceID,
                  let snapshot = directory["snapshot_sha256"] as? String, NG2CycleSpool.isHex(snapshot, count: 64),
                  validAttributes(attributes), numeric(directory["mode"]) == numeric(attributes["mode"]),
                  let files = value["files"] as? [[String: Any]], files.count <= 1024,
                  integer(directory["file_count"], maximum: 1024) == files.count else { throw Failure.invalid("handover-catalog") }
            var previous = "", bytes = 0
            for item in files {
                guard Set(item.keys) == ["row", "attributes"], let row = item["row"] as? [String: Any],
                      let attributes = item["attributes"] as? [String: Any], validAttributes(attributes),
                      Set(row.keys) == ["kind", "source_id", "artifact_id", "name", "artifact_kind", "mode", "bytes", "sha256"],
                      row["kind"] as? String == "file", row["source_id"] as? String == sourceID,
                      let name = row["name"] as? String, NG2CycleSpool.validArtifactName(name), name > previous,
                      row["artifact_id"] as? String == NG2CycleSpool.sha(Data(name.utf8)),
                      let role = row["artifact_kind"] as? String, ["raw", "png", "metadata", "uncommitted", "trace"].contains(role),
                      let size = integer(row["bytes"], maximum: UInt64(NG2CycleSpool.maximumExportTemporaryBytes)),
                      numeric(row["mode"]) == numeric(attributes["mode"]), numeric(row["bytes"]) == numeric(attributes["bytes"]),
                      let hash = row["sha256"] as? String, NG2CycleSpool.isHex(hash, count: 64) else { throw Failure.invalid("handover-catalog") }
                previous = name; bytes += size
            }
            guard integer(directory["byte_count"], maximum: UInt64(CampaignQuota.slotBytes)) == bytes else {
                throw Failure.invalid("handover-catalog")
            }
            if let summary {
                guard summary["source_id"] as? String == sourceID,
                      summary["root"] as? String == kind, summary["directory"] as? String == name,
                      numeric(summary["file_count"]) == numeric(directory["file_count"]),
                      numeric(summary["byte_count"]) == numeric(directory["byte_count"]),
                      summary["descriptor_sha256"] as? String == NG2CycleSpool.sha(try NG2CycleSpool.canonical(value)) else {
                    throw Failure.invalid("handover-catalog")
                }
            }
            return value
        }
        static func changeTime(_ value: stat) -> (Int, Int) {
            #if canImport(Darwin)
            return (value.st_ctimespec.tv_sec, value.st_ctimespec.tv_nsec)
            #else
            return (value.st_ctim.tv_sec, value.st_ctim.tv_nsec)
            #endif
        }
        static func witness(_ fd: Int32) throws -> [String: Any] {
            var value = stat()
            guard fstat(fd, &value) == 0 else { throw Failure.io("handover-stat") }
            let (seconds, nanos) = changeTime(value)
            guard value.st_dev >= 0, value.st_ino <= UInt64(Int64.max), value.st_size >= 0, seconds >= 0 else { throw Failure.invalid("handover-stat-range") }
            return ["dev": UInt64(value.st_dev), "ino": UInt64(value.st_ino), "mode": Int(value.st_mode & 0o7777),
                "bytes": UInt64(value.st_size), "ctime_s": Int64(seconds), "ctime_ns": Int64(nanos)]
        }
        static func equal(_ lhs: [String: Any], _ rhs: [String: Any]) -> Bool {
            (try? NG2CycleSpool.canonical(lhs)) == (try? NG2CycleSpool.canonical(rhs))
        }
        static func checkNoJournal(root: URL) throws {
            let base = try support(root); defer { close(base) }
            guard let maintenance = try directory(base, "NGG2Handover") else { return }
            defer { close(maintenance) }
            var info = stat()
            if fstatat(maintenance, "journal.json", &info, AT_SYMLINK_NOFOLLOW) == 0 {
                throw Failure.invalid("handover-pending")
            }
            guard errno == ENOENT else { throw Failure.io("handover-journal-stat") }
        }
        static func lookup(root: URL, container: String, id: String) throws -> [String: Any]? {
            guard NG2CycleSpool.isHex(id, count: 32) else { throw Failure.invalid("handover-identity") }
            let base = try support(root); defer { close(base) }
            guard let top = try directory(base, container) else { return nil }; defer { close(top) }
            guard let shard = try directory(top, String(id.prefix(2))) else { return nil }; defer { close(shard) }
            return try object(shard, id + ".json", maximum: 64 * 1024)
        }
        static func retired(root: URL, id: String) throws -> [String: Any]? {
            guard let value = try lookup(root: root, container: "NGG2Retired", id: id) else { return nil }
            if value["schema"] as? String == "ngg2-retired-identity-v2" {
                guard Set(value.keys) == ["schema", "run_id", "operation_id", "owner_sha256", "disposition", "publication", "publication_history"],
                      let history = value["publication_history"] as? [[String: Any]], history.count <= 129,
                      history.allSatisfy({ validPublication($0) }),
                      (value["publication"] is NSNull ? history.isEmpty : history.first.map { equal($0, value["publication"] as? [String: Any] ?? [:]) } == true),
                      value["run_id"] as? String == id, value["disposition"] as? String == "published-log-retention",
                      let operation = value["operation_id"] as? String, NG2CycleSpool.isHex(operation, count: 32),
                      let owner = value["owner_sha256"] as? String, NG2CycleSpool.isHex(owner, count: 64),
                      validPublication(value["publication"]) else { throw Failure.invalid("retention-tombstone") }
                return value
            }
            guard Set(value.keys) == ["schema", "run_id", "operation_id", "owner_sha256", "inventory_sha256",
                    "bundle_index_sha256", "bundle_bytes", "volume_count", "publication"],
                  value["schema"] as? String == "ngg2-retired-identity-v1", value["run_id"] as? String == id,
                  let operation = value["operation_id"] as? String, NG2CycleSpool.isHex(operation, count: 32),
                  let hash = value["inventory_sha256"] as? String, NG2CycleSpool.isHex(hash, count: 64),
                  let bundle = value["bundle_index_sha256"] as? String, NG2CycleSpool.isHex(bundle, count: 64),
                  let owner = value["owner_sha256"] as? String, NG2CycleSpool.isHex(owner, count: 64),
                  integer(value["bundle_bytes"]) != nil, integer(value["volume_count"], maximum: 262144) != nil,
                  validPublication(value["publication"]) else {
                throw Failure.invalid("handover-tombstone")
            }
            return value
        }
        static func saveLookup(root: URL, container: String, id: String, value: [String: Any]) throws {
            let base = try support(root); defer { close(base) }
            let top = try directory(base, container, create: true)!; defer { close(top) }
            let shard = try directory(top, String(id.prefix(2)), create: true)!; defer { close(shard) }
            if let prior = try object(shard, id + ".json", maximum: 64 * 1024) {
                if equal(prior, value) {
                    let (file, _) = try NG2CycleSpool.checkedFile(id + ".json", from: shard,
                        maximum: 64 * 1024, allowEmpty: false)
                    defer { close(file) }
                    guard fsync(file) == 0, fsync(shard) == 0, fsync(top) == 0, fsync(base) == 0 else {
                        throw Failure.io("handover-lookup-sync")
                    }
                    try point(container == "NGG2Retired"
                        ? "handover_existing_retired_file_sync" : "handover_existing_receipt_file_sync")
                    return
                }
                guard container == "NGG2RetiredOps",
                      prior["owner_sha256"] as? String == value["owner_sha256"] as? String,
                      let old = prior["status"] as? [String: Any], old["state"] as? String != "completed",
                      old["reason"] as? String != "not_accepted",
                      let fresh = value["status"] as? [String: Any] else { throw Failure.invalid("handover-receipt-conflict") }
                if let hash = old["inventory_sha256"] as? String {
                    guard fresh["inventory_sha256"] as? String == hash else { throw Failure.invalid("handover-receipt-conflict") }
                }
            }
            let boundary = container == "NGG2Retired"
                ? "handover_after_retired_rename_before_parent_sync" : "handover_after_receipt_rename_before_parent_sync"
            try atomic(value, at: shard, name: id + ".json", afterRename: boundary)
        }
        func maintenance(create: Bool = false) throws -> Int32? {
            let base = try Self.support(root); defer { close(base) }
            return try Self.directory(base, "NGG2Handover", create: create)
        }
        func scratch(create: Bool = false) throws -> Int32? {
            guard let maintenance = try maintenance(create: create) else { return nil }; defer { close(maintenance) }
            guard let top = try Self.directory(maintenance, "scratch", create: create) else { return nil }; defer { close(top) }
            return try Self.directory(top, operation, create: create)
        }
        func emptyStatus(_ state: String = "unavailable", phase: String = "none", reason: String = "not_found") -> [String: Any] {
            ["schema": "ngg2-storage-handover-v1", "operation_id": operation, "state": state, "phase": phase, "reason": reason,
                "inventory_sha256": NSNull(), "inventory_bytes": NSNull(), "cycles_count": NSNull(), "recovery_count": NSNull(),
                "source_count": NSNull(), "file_count": NSNull(), "byte_count": NSNull(), "pending_count": NSNull(),
                "bundle_index_sha256": NSNull(), "bundle_bytes": NSNull(), "volume_count": NSNull(), "expires_at_ns": NSNull()]
        }
        func state() throws -> [String: Any]? {
            guard let scratch = try scratch() else { return nil }; defer { close(scratch) }
            guard let value = try Self.object(scratch, "state.json") else { return nil }
            guard value["owner_sha256"] as? String == ownerHash else { return nil }
            guard Set(value.keys) == ["operation_id", "owner_sha256", "clock_id", "status", "reservation_bytes",
                    "inventory_highwater", "file_ordinal", "file_offset", "expected_inventory_sha256"],
                  value["operation_id"] as? String == operation,
                  let clock = value["clock_id"] as? String, UUID(uuidString: clock) != nil,
                  let result = value["status"] as? [String: Any], Self.validStatus(result, operation: operation),
                  Self.integer(value["reservation_bytes"]) != nil,
                  Self.integer(value["inventory_highwater"], maximum: UInt64(Self.maximumScratch)) != nil,
                  Self.integer(value["file_ordinal"], maximum: 262144) != nil,
                  Self.integer(value["file_offset"], maximum: UInt64(NG2CycleSpool.maximumExportTemporaryBytes)) != nil,
                  value["expected_inventory_sha256"] is NSNull || ((value["expected_inventory_sha256"] as? String)
                    .map { NG2CycleSpool.isHex($0, count: 64) } ?? false) else {
                throw Failure.invalid("handover-state")
            }
            return value
        }
        func saveState(_ value: [String: Any]) throws {
            let scratch = try self.scratch(create: true)!; defer { close(scratch) }
            try checkScratch(scratch, additional: 4096, reservation: Self.numeric(value["reservation_bytes"]) ?? 0)
            try Self.atomic(value, at: scratch, name: "state.json")
        }
        func checkScratch(_ scratch: Int32, additional: Int, reservation: UInt64) throws {
            var used = 0
            for name in try Self.entries(scratch, maximum: 520) {
                var info = stat()
                guard fstatat(scratch, name, &info, AT_SYMLINK_NOFOLLOW) == 0,
                      NG2CycleSpool.regular(info), info.st_uid == getuid(), info.st_nlink == 1,
                      info.st_mode & 0o077 == 0, info.st_size >= 0,
                      info.st_size <= Self.maximumScratch, used <= Self.maximumScratch - Int(info.st_size) else {
                    throw Failure.invalid("handover-scratch-file")
                }
                used += Int(info.st_size)
            }
            guard additional >= 0, used <= Self.maximumScratch - additional else { throw Failure.limit("handover-scratch") }
            let base = try Self.support(root); defer { close(base) }
            guard try NG2CycleSpool.availableBytes(base) >= reservation + UInt64(additional) else { throw Failure.limit("handover-space") }
        }
        func status() throws -> [String: Any] {
            if let maintenance = try self.maintenance() {
                defer { close(maintenance) }
                if let journal = try Self.object(maintenance, "journal.json") {
                    guard Set(journal.keys) == ["schema", "operation_id", "owner_sha256", "phase", "summary", "status", "proof"],
                          journal["schema"] as? String == "ngg2-handover-journal-v1",
                          let phase = journal["phase"] as? String, ["intent", "reclaim"].contains(phase),
                          let id = journal["operation_id"] as? String, NG2CycleSpool.isHex(id, count: 32),
                          let owner = journal["owner_sha256"] as? String, NG2CycleSpool.isHex(owner, count: 64) else {
                        throw Failure.invalid("handover-journal")
                    }
                    if id == operation {
                        guard owner == ownerHash else { return emptyStatus() }
                        guard let summary = journal["summary"] as? [String: Any],
                              let proof = journal["proof"] as? [String: Any],
                              var value = journal["status"] as? [String: Any], proofValid(proof, status: value) else {
                            throw Failure.invalid("handover-journal")
                        }
                        try Self.validateSnapshot(summary, status: value, operation: operation)
                        value["state"] = "retiring"; value["phase"] = phase == "reclaim" ? "reclaim" : "commit"
                        value["expires_at_ns"] = NSNull()
                        for key in ["bundle_index_sha256", "bundle_bytes", "volume_count"] { value[key] = proof[key]! }
                        return value
                    }
                }
            }
            var remembered: [String: Any]?
            if let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation) {
                guard receipt["owner_sha256"] as? String == ownerHash, let result = receipt["status"] as? [String: Any] else { return emptyStatus() }
                guard Self.validStatus(result, operation: operation) else { throw Failure.invalid("handover-operation-receipt") }
                if result["state"] as? String == "completed" { return result }
                if result["reason"] as? String == "not_accepted" {
                    guard Set(receipt.keys) == ["schema", "operation_id", "owner_sha256", "status", "proof"],
                          receipt["schema"] as? String == "ngg2-handover-operation-v1", receipt["operation_id"] as? String == operation,
                          let proof = receipt["proof"] as? [String: Any], proofValid(proof, status: result) else {
                        throw Failure.invalid("handover-operation-receipt")
                    }
                    return result
                }
                remembered = result
            }
            guard let value = try state(), var result = value["status"] as? [String: Any] else { return remembered ?? emptyStatus() }
            if ["ready", "queued"].contains(result["state"] as? String ?? ""),
               (value["clock_id"] as? String != Self.clockID || (Self.numeric(result["expires_at_ns"]) ?? 0) <= Self.now()) {
                result["state"] = "blocked"; result["reason"] = "expired"
            }
            return result
        }
        func check(_ deadline: UInt64, _ cancelled: () -> Bool) throws {
            guard !cancelled() else { throw Failure.invalid("handover-owner-inactive") }
            guard Self.now() < deadline else { throw Failure.limit("handover-expired") }
        }
        func reason(_ error: Error) -> String {
            switch error {
            case Issue.unpublished: return "unpublished"
            case Failure.limit(let code): return code == "handover-expired" ? "expired" : "quota"
            case Failure.invalid(let code):
                if code == "handover-owner-inactive" { return "owner_inactive" }
                if code == "handover-changed" { return "changed" }
                if code == "handover-conflict" { return "conflict" }
                if code == "handover-unpublished" { return "unpublished" }
                if code == "handover-busy" || code == "handover-pending" { return "busy" }
                return "integrity"
            default: return "storage"
            }
        }
        func saveReceipt(_ result: [String: Any]) throws {
            let value: [String: Any] = ["schema": "ngg2-handover-operation-v1", "operation_id": operation,
                "owner_sha256": ownerHash, "status": result]
            let base = try Self.support(root); defer { close(base) }
            let top = try Self.directory(base, "NGG2RetiredOps", create: true)!; defer { close(top) }
            let shard = try Self.directory(top, String(operation.prefix(2)), create: true)!; defer { close(shard) }
            if let prior = try Self.object(shard, operation + ".json", maximum: 64 * 1024) {
                guard prior["owner_sha256"] as? String == ownerHash else { throw Failure.invalid("handover-conflict") }
                if let old = prior["status"] as? [String: Any],
                   old["state"] as? String == "completed" || old["reason"] as? String == "not_accepted" {
                    guard Self.equal(old, result) else { throw Failure.invalid("handover-conflict") }; return
                }
            }
            try Self.atomic(value, at: shard, name: operation + ".json")
        }
        func cleanupClosed() throws {
            guard let maintenance = try self.maintenance() else { return }; defer { close(maintenance) }
            // An accepted transaction is never cancelled, including one for
            // another operation. Deferred native-metadata cleanup is harmless.
            if try Self.object(maintenance, "journal.json") != nil { return }
            try removeScratch(operation)
            if let active = try Self.object(maintenance, "active.json") {
                guard Set(active.keys) == ["schema", "operation_id"], active["schema"] as? String == "ngg2-handover-active-v1",
                      let id = active["operation_id"] as? String, NG2CycleSpool.isHex(id, count: 32) else {
                    throw Failure.invalid("handover-active")
                }
                if id == operation {
                    guard unlinkat(maintenance, "active.json", 0) == 0, fsync(maintenance) == 0 else {
                        throw Failure.io("handover-closed-cleanup")
                    }
                }
            }
        }
        func requireAcceptedProof(_ proof: [String: Any]) throws {
            if let maintenance = try self.maintenance() {
                defer { close(maintenance) }
                if let journal = try Self.object(maintenance, "journal.json"), journal["operation_id"] as? String == operation {
                    guard journal["owner_sha256"] as? String == ownerHash,
                          let stored = journal["proof"] as? [String: Any], Self.equal(stored, proof) else {
                        throw Failure.invalid("handover-conflict")
                    }
                    return
                }
            }
            guard let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation),
                  receipt["owner_sha256"] as? String == ownerHash,
                  let stored = receipt["proof"] as? [String: Any], Self.equal(stored, proof) else {
                throw Failure.invalid("handover-conflict")
            }
        }
        func resolve(_ proof: [String: Any], deadline: UInt64, cancelled: () -> Bool,
                     progress: (([String: Any]) -> Void)?) throws -> [String: Any] {
            let old = try status()
            if ["retiring", "completed"].contains(old["state"] as? String ?? "") {
                try requireAcceptedProof(proof); return old
            }
            if old["reason"] as? String == "not_accepted" {
                guard let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation),
                      let stored = receipt["proof"] as? [String: Any], Self.equal(stored, proof) else {
                    throw Failure.invalid("handover-conflict")
                }
                try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: operation, value: receipt)
                try cleanupClosed()
                return old
            }
            try check(deadline, cancelled)
            try Self.checkNoJournal(root: root)
            guard proofValid(proof, status: old), let cycles = Self.numeric(old["cycles_count"]),
                  let recovery = Self.numeric(old["recovery_count"]), Self.numeric(old["source_count"]) == cycles + recovery,
                  Self.numeric(old["pending_count"]) == 0, (Self.numeric(old["inventory_bytes"]) ?? 0) > 0 else {
                throw Failure.invalid("handover-conflict")
            }
            var closed = old
            closed["state"] = "failed"; closed["phase"] = "none"; closed["reason"] = "not_accepted"
            closed["expires_at_ns"] = NSNull()
            for key in ["bundle_index_sha256", "bundle_bytes", "volume_count"] { closed[key] = NSNull() }
            let receipt: [String: Any] = ["schema": "ngg2-handover-operation-v1", "operation_id": operation,
                "owner_sha256": ownerHash, "status": closed, "proof": proof]
            try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: operation, value: receipt)
            try Self.point("handover_after_closed_receipt_sync")
            try cleanupClosed()
            progress?(closed); return closed
        }
        func removeScratch(_ operation: String, unapproved: Bool = false) throws {
            guard NG2CycleSpool.isHex(operation, count: 32), let maintenance = try maintenance() else { return }
            defer { close(maintenance) }
            guard let top = try Self.directory(maintenance, "scratch") else { return }; defer { close(top) }
            guard let directory = try Self.directory(top, operation) else { return }; defer { close(directory) }
            for name in try Self.entries(directory, maximum: 520) {
                let witness = name.hasPrefix("w-") && name.hasSuffix(".json") && NG2CycleSpool.isHex(String(name.dropFirst(2).dropLast(5)), count: 64)
                let temporary = name.hasPrefix(".tmp-") && UUID(uuidString: String(name.dropFirst(5))) != nil
                guard ["state.json", "summary.json", "catalog.ndjson"].contains(name) || witness || temporary else {
                    throw Failure.invalid("handover-scratch-entry")
                }
                var value = stat()
                guard fstatat(directory, name, &value, AT_SYMLINK_NOFOLLOW) == 0,
                      NG2CycleSpool.regular(value), value.st_uid == getuid(), value.st_nlink == 1,
                      value.st_mode & 0o077 == 0, unlinkat(directory, name, 0) == 0 else {
                    throw Failure.invalid("handover-scratch-cleanup")
                }
                if unapproved && name == "state.json" { try Self.point("handover_during_expired_scratch_cleanup") }
            }
            guard fsync(directory) == 0, unlinkat(top, operation, AT_REMOVEDIR) == 0, fsync(top) == 0 else {
                throw Failure.io("handover-scratch-cleanup")
            }
        }
        func sweepUnreferencedQueued(_ maintenance: Int32, active: String?) throws {
            guard let top = try Self.directory(maintenance, "scratch") else { return }; defer { close(top) }
            // Under the exclusive lease each crash can leave at most the
            // current active directory and one pre-active queued directory.
            // There is no scan of historical receipts or original evidence.
            for id in try Self.entries(top, maximum: 2) where id != active {
                guard NG2CycleSpool.isHex(id, count: 32), let directory = try Self.directory(top, id) else {
                    throw Failure.invalid("handover-scratch-entry")
                }
                defer { close(directory) }
                let names = try Self.entries(directory, maximum: 520)
                if let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: id),
                   let status = receipt["status"] as? [String: Any], Self.validStatus(status, operation: id),
                   status["state"] as? String == "completed" || status["reason"] as? String == "not_accepted" {
                    guard receipt["schema"] as? String == "ngg2-handover-operation-v1", receipt["operation_id"] as? String == id,
                          let owner = receipt["owner_sha256"] as? String, NG2CycleSpool.isHex(owner, count: 64),
                          let proof = receipt["proof"] as? [String: Any], proofValid(proof, status: status) else {
                        throw Failure.invalid("handover-operation-receipt")
                    }
                    try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: id, value: receipt)
                    try removeScratch(id); continue
                }
                guard names.isEmpty || names == ["state.json"] else { throw Failure.invalid("handover-orphan-scratch") }
                if !names.isEmpty {
                    guard let state = try Self.object(directory, "state.json"),
                          Set(state.keys) == ["operation_id", "owner_sha256", "clock_id", "status", "reservation_bytes",
                            "inventory_highwater", "file_ordinal", "file_offset", "expected_inventory_sha256"],
                          state["operation_id"] as? String == id,
                          let owner = state["owner_sha256"] as? String, NG2CycleSpool.isHex(owner, count: 64),
                          let clock = state["clock_id"] as? String, UUID(uuidString: clock) != nil,
                          Self.numeric(state["reservation_bytes"]) == 0, Self.numeric(state["inventory_highwater"]) == 0,
                          Self.numeric(state["file_ordinal"]) == 0, Self.numeric(state["file_offset"]) == 0,
                          state["expected_inventory_sha256"] is NSNull || ((state["expected_inventory_sha256"] as? String)
                            .map { NG2CycleSpool.isHex($0, count: 64) } ?? false),
                          let status = state["status"] as? [String: Any], Self.validStatus(status, operation: id),
                          status["state"] as? String == "queued", status["phase"] as? String == "preview",
                          status["inventory_sha256"] is NSNull,
                          ["inventory_bytes", "cycles_count", "recovery_count", "source_count", "file_count", "byte_count",
                           "pending_count", "bundle_index_sha256", "bundle_bytes", "volume_count"].allSatisfy({ status[$0] is NSNull }) else {
                        throw Failure.invalid("handover-orphan-scratch")
                    }
                    if let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: id) {
                        guard receipt["owner_sha256"] as? String == owner,
                              let old = receipt["status"] as? [String: Any], Self.validStatus(old, operation: id) else {
                            throw Failure.invalid("handover-operation-receipt")
                        }
                    } else {
                        var expired = status; expired["state"] = "blocked"; expired["reason"] = "expired"; expired["expires_at_ns"] = NSNull()
                        if let expected = state["expected_inventory_sha256"] as? String { expired["inventory_sha256"] = expected }
                        try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: id,
                            value: ["schema": "ngg2-handover-operation-v1", "operation_id": id,
                                "owner_sha256": owner, "status": expired])
                    }
                }
                try removeScratch(id)
            }
        }
        func claim(deadline: UInt64, expectedHash: String?) throws {
            try Self.checkNoJournal(root: root)
            let maintenance = try self.maintenance(create: true)!; defer { close(maintenance) }
            var activeMetadata = try Self.object(maintenance, "active.json")
            if let id = activeMetadata?["operation_id"] as? String, NG2CycleSpool.isHex(id, count: 32),
               let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: id),
               let status = receipt["status"] as? [String: Any], status["reason"] as? String == "not_accepted" {
                guard Self.validStatus(status, operation: id), receipt["schema"] as? String == "ngg2-handover-operation-v1",
                      receipt["operation_id"] as? String == id,
                      let owner = receipt["owner_sha256"] as? String,
                      let proof = receipt["proof"] as? [String: Any], proofValid(proof, status: status) else {
                    throw Failure.invalid("handover-operation-receipt")
                }
                try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: id, value: receipt)
                try HandoverStore(root: root, operation: id, recoveredOwnerHash: owner).cleanupClosed()
                activeMetadata = try Self.object(maintenance, "active.json")
            }
            if let active = activeMetadata {
                guard Set(active.keys) == ["schema", "operation_id"], active["schema"] as? String == "ngg2-handover-active-v1",
                      let id = active["operation_id"] as? String, NG2CycleSpool.isHex(id, count: 32) else {
                    throw Failure.invalid("handover-active")
                }
            }
            try sweepUnreferencedQueued(maintenance, active: activeMetadata?["operation_id"] as? String)
            if let active = activeMetadata {
                let previous = active["operation_id"] as! String
                if previous != operation {
                    func expiredReceiptExists() throws -> Bool {
                        guard let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: previous),
                              receipt["schema"] as? String == "ngg2-handover-operation-v1",
                              receipt["operation_id"] as? String == previous,
                              let owner = receipt["owner_sha256"] as? String, NG2CycleSpool.isHex(owner, count: 64),
                              let old = receipt["status"] as? [String: Any], Self.validStatus(old, operation: previous) else { return false }
                        return old["state"] as? String == "blocked" && old["reason"] as? String == "expired"
                    }
                    let top = try Self.directory(maintenance, "scratch")
                    defer { if let top { close(top) } }
                    let prior = try top.flatMap { try Self.directory($0, previous) }
                    defer { if let prior { close(prior) } }
                    if let prior {
                        if let state = try Self.object(prior, "state.json") {
                            guard
                              let oldStatus = state["status"] as? [String: Any],
                              Self.validStatus(oldStatus, operation: previous), state["operation_id"] as? String == previous,
                              let oldOwner = state["owner_sha256"] as? String, NG2CycleSpool.isHex(oldOwner, count: 64),
                              state["clock_id"] as? String != Self.clockID
                                || (Self.numeric(oldStatus["expires_at_ns"]) ?? 0) <= Self.now() else {
                                throw Failure.invalid("handover-busy")
                            }
                            var expired = oldStatus; expired["state"] = "blocked"; expired["reason"] = "expired"
                            let receipt: [String: Any] = ["schema": "ngg2-handover-operation-v1", "operation_id": previous,
                                "owner_sha256": oldOwner, "status": expired]
                            try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: previous, value: receipt)
                        } else {
                            guard try expiredReceiptExists() else { throw Failure.invalid("handover-active") }
                        }
                        try removeScratch(previous, unapproved: true)
                        try Self.point("handover_after_expired_scratch_cleanup")
                    } else {
                        // The terminal receipt precedes cleanup. A process may
                        // die after rmdir but before replacing active.json.
                        guard try expiredReceiptExists() else {
                            throw Failure.invalid("handover-active")
                        }
                    }
                }
            }
            // Persist recoverable ownership before publishing this active slot.
            // Otherwise death after active.json rename would leave neither a
            // state nor a terminal receipt from which the next claim can heal.
            if try state() == nil {
                var queued = emptyStatus("queued", phase: "preview", reason: "none")
                queued["expires_at_ns"] = deadline
                try saveState(["operation_id": operation, "owner_sha256": ownerHash, "clock_id": Self.clockID,
                    "status": queued, "reservation_bytes": 0, "inventory_highwater": 0, "file_ordinal": 0,
                    "file_offset": 0, "expected_inventory_sha256": expectedHash as Any? ?? NSNull()])
                try Self.point("handover_after_queued_state_sync_before_active")
            }
            try Self.atomic(["schema": "ngg2-handover-active-v1", "operation_id": operation], at: maintenance, name: "active.json")
            try Self.point("handover_after_active_claim_sync")
        }
        func publication(_ spool: NG2CycleSpool) throws -> [String: Any]? {
            func result(_ receipt: RecordRef, manifest: Data? = nil) -> [String: Any] {
                let saved = manifest.flatMap { (try? JSONSerialization.jsonObject(with: $0)) as? [String: Any] }?["profile"] as? String
                let profile = spool.nativeProfile ?? saved ?? "normal-1-1-cycle-v1"
                return ["profile": profile, "payload": [
                    "accepted": true, "export_id": receipt.payload["export_id"]!,
                    "manifest_sha256": receipt.payload["manifest_sha256"]!,
                    "archive_sha256": receipt.payload["archive_sha256"]!, "receipt_sha256": receipt.sha256]]
            }
            if try spool.verifiedOwnPublication(), let receipt = spool.recordList.last, let manifest = spool.manifestRef {
                return result(receipt, manifest: try spool.readExportManifest(manifest))
            }
            // Matching recovery ledgers bind the immutable source snapshot.
            // Legacy recovery constructors do not build it eagerly.
            _ = try spool.artifacts()
            var receipts: [RecordRef] = [], manifests: [(String, ManifestRef)] = []
            try spool.visitMatchingRecoveryExports(owner: "handover-publication") { ledger in
                guard !ledger.diagnosticInterrupted, let first = ledger.recordList.first,
                      first.kind == "recovery_source", NG2CycleSpool.strictBool(first.payload["input_authority"]) == false,
                      Self.equal(["owner": first.payload["original_owner_sha256"] ?? NSNull()],
                                 ["owner": spool.originalOwnerSHA256 as Any? ?? NSNull()]) else { return }
                if let manifest = ledger.manifestRef { manifests.append((ledger.directoryName, manifest)) }
                if let receipt = ledger.recordList.last, receipt.kind == "published", NG2CycleSpool.validReceipt(receipt.payload) {
                    receipts.append(receipt)
                }
            }
            for receipt in receipts {
                let export = receipt.payload["export_id"] as! String
                let hash = receipt.payload["manifest_sha256"] as! String
                if try spool.manifestMatches(exportID: export, sha256: hash, ledgers: []), let manifest = spool.manifestRef {
                    return result(receipt, manifest: try spool.readExportManifest(manifest))
                }
                for candidate in manifests where candidate.1.exportID == export && candidate.1.sha256 == hash {
                    let bytes = try spool.readRecoveryManifest(candidate.1, directory: candidate.0)
                    if bytes.count == candidate.1.bytes && NG2CycleSpool.sha(bytes) == hash { return result(receipt, manifest: bytes) }
                }
            }
            return nil
        }
        func build(deadline: UInt64, cancelled: () -> Bool, output: Int32?) throws -> [String: Any] {
            let base = try Self.support(root); defer { close(base) }
            let cycles = try NG2CycleSpool.namespaceIDs(rootURL: root)
            let recovery = try NG2CycleSpool.namespaceIDs(rootURL: root, rootName: "NGG2RecoveryExports")
            let scan = try NG2CycleSpool.recoveryScan(rootURL: root, ids: cycles.sorted())
            var identities: [[String: Any]] = [], roots: [[String: Any]] = [], directories: [[String: Any]] = []
            var consumed = cycles
            var reservation: UInt64 = 0, quotaRoots: Set<String> = [], pending = 0
            for id in cycles.sorted() {
                try check(deadline, cancelled)
                try NG2CycleSpool.releasingTemporaries {
                    let source = try NG2CycleSpool(rootURL: root, runID: id, owner: owner, recover: true,
                        verifyRasters: false, recoveryScan: scan)
                    if source.campaignAccountingBlocked { throw Failure.invalid("handover-publication") }
                    let receipt = try publication(source)
                    if receipt == nil { pending += 1 }
                    identities.append(["run_id": id, "publication": receipt as Any? ?? NSNull()])
                    // Runtime consumes a reserved UUID immediately after its
                    // durable record, even when Stop later seals next=nil.
                    // Recovery's selected-successor graph intentionally omits
                    // that token (and a crash may precede any final seal).
                    // The closed, verified record chain and parent identity
                    // suffice for this negative reuse marker, never input.
                    var verifiedReservations: Set<String> = []
                    for record in source.recordList where record.kind == "continuation_reservation" {
                        verifiedReservations.insert(source.recordName(record.sequence, record.kind))
                        guard let parent = scan.identities[id],
                              let token = NG2CycleSpool.reservationValue(record.payload),
                              token.rootID == parent.root, token.index == parent.index + 1,
                              token.predecessorID == id, token.runID != id else {
                            throw Failure.invalid("handover-consumed-reservation")
                        }
                        if let actual = scan.identities[token.runID] {
                            guard actual.root == token.rootID, actual.index == token.index,
                                  actual.predecessor == id else { throw Failure.invalid("handover-consumed-reservation") }
                        } else if cycles.contains(token.runID) { throw Failure.invalid("handover-consumed-reservation") }
                        if consumed.insert(token.runID).inserted {
                            guard consumed.count <= 256 else { throw Failure.limit("handover-identities") }
                            identities.append(["run_id": token.runID, "publication": NSNull()])
                        }
                    }
                    for name in try source.entryNames() where name.hasSuffix("-continuation_reservation.json") {
                        // A later recovery publication may preserve a damaged
                        // original chain. It cannot make an unreadable prior
                        // consumed token safe to forget during reclamation.
                        guard verifiedReservations.contains(name) else { throw Failure.invalid("handover-consumed-reservation") }
                    }
                    if let identity = scan.identities[id], let quota = source.campaignQuota, quotaRoots.insert(identity.root).inserted {
                        reservation += UInt64(quota.handoverReservationBytes())
                    }
                }
            }
            guard pending == 0 else { throw Issue.unpublished(pending) }
            for id in scan.identities.keys.sorted() where consumed.insert(id).inserted {
                identities.append(["run_id": id, "publication": NSNull()])
            }
            guard identities.count <= 256 else { throw Failure.limit("handover-identities") }
            var files = 0, bytes = 0
            for kind in Self.pair {
                guard let pairFD = try Self.directory(base, kind) else {
                    roots.append(["root": kind, "present": false, "mode": NSNull()]); continue
                }
                defer { close(pairFD) }
                let rootWitness = try Self.witness(pairFD)
                roots.append(["root": kind, "present": true, "mode": rootWitness["mode"]!,
                    "dev": rootWitness["dev"]!, "ino": rootWitness["ino"]!])
                let names = kind == "NGG2Cycles" ? cycles.sorted() : recovery.sorted()
                for directory in names {
                    try check(deadline, cancelled)
                    try NG2CycleSpool.releasingTemporaries {
                        let id = kind == "NGG2Cycles" ? directory : String(directory.prefix(32))
                        guard cycles.contains(id) else { throw Failure.invalid("handover-orphan-ledger") }
                        let source = try NG2CycleSpool(rootURL: root, runID: id, owner: owner, recover: true,
                            verifyRasters: false, rootName: kind, directoryName: directory, attachCampaignRecovery: false)
                        let sourceID = NG2CycleSpool.sha(Data((kind + "/" + directory).utf8))
                        let artifacts = try source.artifacts()
                        let witness = try Self.witness(source.directoryFD)
                        var fileWitnesses: [[String: Any]] = [], total = 0
                        for artifact in artifacts {
                            try check(deadline, cancelled)
                            let (fd, _) = try NG2CycleSpool.checkedFile(artifact.name, from: source.directoryFD,
                                maximum: NG2CycleSpool.maximumExportTemporaryBytes, allowEmpty: true)
                            defer { close(fd) }
                            let attributes = try Self.witness(fd)
                            let row: [String: Any] = ["kind": "file", "source_id": sourceID, "artifact_id": artifact.id,
                                "name": artifact.name, "artifact_kind": artifact.kind, "mode": attributes["mode"]!,
                                "bytes": artifact.bytes, "sha256": artifact.sha256]
                            fileWitnesses.append(["row": row, "attributes": attributes])
                            total += artifact.bytes
                        }
                        let row: [String: Any] = ["kind": "directory", "source_id": sourceID, "root": kind,
                            "directory": directory, "mode": witness["mode"]!, "snapshot_sha256": source.snapshotSHA256!,
                            "file_count": artifacts.count, "byte_count": total]
                        let descriptor: [String: Any] = ["row": row, "attributes": witness, "files": fileWitnesses]
                        let encoded = try NG2CycleSpool.canonical(descriptor)
                        guard encoded.count <= Self.maximumDirectoryCatalog else { throw Failure.limit("handover-directory-catalog") }
                        if let output {
                            try checkScratch(output, additional: encoded.count + 4096, reservation: reservation)
                            try Self.atomic(descriptor, at: output, name: "w-" + sourceID + ".json")
                        } else {
                            guard let scratch = try self.scratch() else { throw Failure.invalid("handover-catalog-missing") }
                            defer { close(scratch) }
                            let previous = try Self.descriptor(scratch, sourceID: sourceID)
                            guard Self.equal(previous, descriptor) else { throw Failure.invalid("handover-changed") }
                        }
                        directories.append(["source_id": sourceID, "root": kind, "directory": directory,
                            "file_count": artifacts.count, "byte_count": total, "descriptor_sha256": NG2CycleSpool.sha(encoded)])
                        files += artifacts.count; bytes += total
                    }
                }
            }
            guard directories.count <= 256, files <= 262144, bytes <= 256 * CampaignQuota.slotBytes else {
                throw Failure.limit("handover-total")
            }
            return ["roots": roots, "directories": directories, "identities": identities, "reservation_bytes": reservation,
                "cycles_count": cycles.count, "recovery_count": recovery.count, "source_count": directories.count,
                "file_count": files, "byte_count": bytes, "pending_count": pending]
        }
        func writeCatalog(_ summary: [String: Any], at scratch: Int32, deadline: UInt64,
                          cancelled: () -> Bool) throws -> (Int, String) {
            let temporary = ".tmp-" + UUID().uuidString.lowercased()
            let fd = openat(scratch, temporary, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard fd >= 0 else { throw Failure.io("handover-catalog-create") }; defer { close(fd) }
            var digest = SHA256(), total = 0, buffer = Data()
            let reserve = Self.numeric(summary["reservation_bytes"]) ?? 0
            func flush() throws {
                guard !buffer.isEmpty else { return }
                try check(deadline, cancelled)
                try checkScratch(scratch, additional: buffer.count, reservation: reserve)
                try Self.write(buffer, fd: fd); digest.update(data: buffer); total += buffer.count; buffer.removeAll(keepingCapacity: true)
            }
            func line(_ object: [String: Any]) throws {
                try check(deadline, cancelled)
                var data = try NG2CycleSpool.canonical(object); data.append(10)
                guard data.count <= 4096 else { throw Failure.limit("handover-catalog-line") }
                if buffer.count + data.count > 65536 { try flush() }; buffer.append(data)
            }
            let roots = (summary["roots"] as! [[String: Any]]).map { row -> [String: Any] in
                ["root": row["root"]!, "present": row["present"]!, "mode": row["mode"]!]
            }
            try line(["kind": "header", "schema": "ngg2-originals-catalog-v1", "operation_id": operation,
                "cycles_count": summary["cycles_count"]!, "recovery_count": summary["recovery_count"]!,
                "source_count": summary["source_count"]!, "file_count": summary["file_count"]!,
                "byte_count": summary["byte_count"]!, "roots": roots])
            for entry in summary["directories"] as! [[String: Any]] {
                let id = entry["source_id"] as! String
                let value = try Self.descriptor(scratch, sourceID: id, summary: entry)
                let row = value["row"] as! [String: Any], files = value["files"] as! [[String: Any]]
                try line(row)
                for file in files { try line(file["row"] as! [String: Any]) }
            }
            try flush()
            guard fsync(fd) == 0, renameat(scratch, temporary, scratch, "catalog.ndjson") == 0, fsync(scratch) == 0 else {
                throw Failure.io("handover-catalog-sync")
            }
            return (total, digest.finalize().map { String(format: "%02x", $0) }.joined())
        }
        func preview(deadline: UInt64, cancelled: () -> Bool, progress: (([String: Any]) -> Void)?) throws -> [String: Any] {
            let remembered = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation)
            if let remembered, remembered["owner_sha256"] as? String != ownerHash { return emptyStatus() }
            if let directory = try scratch() {
                defer { close(directory) }
                if let raw = try Self.object(directory, "state.json"),
                   raw["owner_sha256"] as? String != ownerHash { return emptyStatus() }
            }
            let old = try status()
            if old["reason"] as? String == "not_accepted" {
                guard let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation) else {
                    throw Failure.invalid("handover-operation-receipt")
                }
                try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: operation, value: receipt)
                try cleanupClosed(); return old
            }
            if ["completed", "retiring"].contains(old["state"] as? String ?? "") { return old }
            let previousState = try state()
            let previousHash = old["inventory_sha256"] as? String
                ?? previousState?["expected_inventory_sha256"] as? String
                ?? (remembered?["status"] as? [String: Any])?["inventory_sha256"] as? String
            var claimed = false
            do {
                try check(deadline, cancelled)
                try RetentionStore.assertLegacyAllowed(root: root)
                try claim(deadline: deadline, expectedHash: previousHash)
                claimed = true
                if let previous = try state() {
                    if var result = previous["status"] as? [String: Any] {
                        result["state"] = "blocked"; result["reason"] = "expired"
                        try saveReceipt(result)
                    }
                    try removeScratch(operation)
                }
                let directory = try scratch(create: true)!; defer { close(directory) }
                var initial = emptyStatus("queued", phase: "preview", reason: "none"); initial["expires_at_ns"] = deadline
                try saveState(["operation_id": operation, "owner_sha256": ownerHash, "clock_id": Self.clockID,
                    "status": initial, "reservation_bytes": 0, "inventory_highwater": 0, "file_ordinal": 0, "file_offset": 0,
                    "expected_inventory_sha256": previousHash as Any? ?? NSNull()])
                progress?(initial)
                let summary = try build(deadline: deadline, cancelled: cancelled, output: directory)
                try Self.validateSummary(summary)
                let summaryBytes = try NG2CycleSpool.canonical(summary)
                try checkScratch(directory, additional: summaryBytes.count + 4096, reservation: Self.numeric(summary["reservation_bytes"]) ?? 0)
                try Self.atomic(summary, at: directory, name: "summary.json")
                let (count, hash) = try writeCatalog(summary, at: directory, deadline: deadline, cancelled: cancelled)
                if let previousHash, previousHash != hash { throw Failure.invalid("handover-changed") }
                try check(deadline, cancelled)
                var result = initial; result["state"] = "ready"; result["phase"] = "transfer"
                result["inventory_sha256"] = hash; result["inventory_bytes"] = count
                for key in ["cycles_count", "recovery_count", "source_count", "file_count", "byte_count", "pending_count"] {
                    result[key] = summary[key]!
                }
                result["expires_at_ns"] = Self.now() + 300_000_000_000
                try saveState(["operation_id": operation, "owner_sha256": ownerHash, "clock_id": Self.clockID,
                    "status": result, "reservation_bytes": summary["reservation_bytes"]!,
                    "inventory_highwater": previousHash == hash ? previousState?["inventory_highwater"] ?? 0 : 0,
                    "file_ordinal": previousHash == hash ? previousState?["file_ordinal"] ?? 0 : 0,
                    "file_offset": previousHash == hash ? previousState?["file_offset"] ?? 0 : 0,
                    "expected_inventory_sha256": hash])
                progress?(result); return result
            } catch {
                #if NG2_RUNTIME_HOST_TEST
                print("EVIDENCE HANDOVER128 preview_failure=\(error)")
                #endif
                var result = old["inventory_sha256"] is String ? old : emptyStatus()
                result["state"] = "blocked"; result["phase"] = "preview"; result["reason"] = reason(error)
                if case Issue.unpublished(let pending) = error { result["pending_count"] = pending }
                if reason(error) == "integrity" || reason(error) == "storage" { result["state"] = "failed" }
                if claimed {
                    try? saveState(["operation_id": operation, "owner_sha256": ownerHash, "clock_id": Self.clockID,
                        "status": result, "reservation_bytes": 0, "inventory_highwater": 0, "file_ordinal": 0, "file_offset": 0,
                        "expected_inventory_sha256": previousHash as Any? ?? NSNull()])
                }
                return result
            }
        }
        func ready(_ hash: String) throws -> ([String: Any], [String: Any]) {
            try Self.checkNoJournal(root: root)
            if let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation),
               let result = receipt["status"] as? [String: Any], result["reason"] as? String == "not_accepted" {
                throw Failure.invalid("handover-conflict")
            }
            guard NG2CycleSpool.isHex(hash, count: 64), let state = try state(),
                  let result = state["status"] as? [String: Any], result["state"] as? String == "ready",
                  result["inventory_sha256"] as? String == hash else { throw Failure.invalid("handover-conflict") }
            guard state["clock_id"] as? String == Self.clockID,
                  (Self.numeric(result["expires_at_ns"]) ?? 0) > Self.now() else { throw Failure.limit("handover-expired") }
            guard let scratch = try self.scratch() else { throw Failure.invalid("handover-catalog-missing") }; defer { close(scratch) }
            guard let summary = try Self.object(scratch, "summary.json") else { throw Failure.invalid("handover-catalog-missing") }
            try Self.validateSnapshot(summary, status: result, operation: operation)
            try structure(summary)
            return (state, summary)
        }
        func structure(_ summary: [String: Any]) throws {
            guard let roots = summary["roots"] as? [[String: Any]], roots.count == 2,
                  let directories = summary["directories"] as? [[String: Any]], directories.count <= 256 else {
                throw Failure.invalid("handover-catalog")
            }
            let base = try Self.support(root); defer { close(base) }
            for (index, item) in roots.enumerated() {
                guard item["root"] as? String == Self.pair[index], let present = NG2CycleSpool.strictBool(item["present"]) else {
                    throw Failure.invalid("handover-catalog")
                }
                let pair = try Self.directory(base, Self.pair[index])
                guard (pair != nil) == present else { if let pair { close(pair) }; throw Failure.invalid("handover-changed") }
                if let pair {
                    defer { close(pair) }
                    let actual = try Self.witness(pair)
                    guard actual["dev"] as? NSNumber == item["dev"] as? NSNumber,
                          actual["ino"] as? NSNumber == item["ino"] as? NSNumber,
                          actual["mode"] as? NSNumber == item["mode"] as? NSNumber else { throw Failure.invalid("handover-changed") }
                    let expected = directories.filter { $0["root"] as? String == Self.pair[index] }.map { $0["directory"] as! String }
                    guard try Self.entries(pair, maximum: 128) == expected else { throw Failure.invalid("handover-changed") }
                }
            }
        }
        @discardableResult func advance(_ state: [String: Any], inventoryEnd: Int? = nil, ordinal: Int? = nil,
                     offset: Int = 0, end: Int = 0, fileBytes: Int = 0, summary: [String: Any]) throws -> UInt64 {
            var value = state, changed = false
            var result = state["status"] as! [String: Any]
            if let inventoryEnd {
                let previous = Self.numeric(state["inventory_highwater"]) ?? 0
                if UInt64(inventoryEnd) > previous {
                    value["inventory_highwater"] = inventoryEnd; changed = true
                }
            } else if let ordinal,
                      Self.numeric(state["inventory_highwater"]) == Self.numeric(result["inventory_bytes"]) {
                let expected = Int(Self.numeric(state["file_ordinal"]) ?? 0)
                let previousOffset = Int(Self.numeric(state["file_offset"]) ?? 0)
                // A verified host resume may skip files already in durable ZIP
                // volumes. Only a strictly increasing catalog position renews
                // this read-only idle TTL; repeats and older ranges do not.
                if end > offset && (ordinal > expected || (ordinal == expected && end > previousOffset)) {
                    value["file_ordinal"] = end == fileBytes ? ordinal + 1 : ordinal
                    value["file_offset"] = end == fileBytes ? 0 : end
                    changed = true
                }
            }
            if changed {
                result["expires_at_ns"] = Self.now() + 300_000_000_000
                value["status"] = result; try saveState(value)
            }
            // Remaining duration is measured after the durable advance. A
            // replay returns the existing declining lease without renewing it.
            let expires = Self.numeric(result["expires_at_ns"]) ?? 0, now = Self.now()
            return expires > now ? min(expires-now, 300_000_000_000) : 0
        }
        func inventory(_ hash: String, offset: Int) throws -> [String: Any] {
            guard offset >= 0, offset % 65536 == 0 else { throw Failure.invalid("handover-offset") }
            let (state, summary) = try ready(hash)
            let result = state["status"] as! [String: Any]
            let total = Int(Self.numeric(result["inventory_bytes"]) ?? 0)
            guard offset < total else { throw Failure.invalid("handover-offset") }
            let scratch = try self.scratch()!; defer { close(scratch) }
            let (fd, length) = try NG2CycleSpool.checkedFile("catalog.ndjson", from: scratch,
                maximum: Self.maximumScratch, allowEmpty: false); defer { close(fd) }
            guard length == total, lseek(fd, off_t(offset), SEEK_SET) == off_t(offset) else { throw Failure.invalid("handover-catalog") }
            var bytes = Data(count: min(65536, total - offset))
            try bytes.withUnsafeMutableBytes { raw in
                var count = 0
                while count < raw.count {
                    let got = NG2CycleSpool.readBytes(fd, raw.baseAddress!.advanced(by: count), raw.count - count)
                    if got < 0 && errno == EINTR { continue }
                    guard got > 0 else { throw Failure.io("handover-catalog-short") }; count += got
                }
            }
            try advance(state, inventoryEnd: offset + bytes.count, offset: offset, summary: summary)
            return ["schema": "ngg2-storage-inventory-page-v1", "operation_id": operation, "inventory_sha256": hash,
                "offset": offset, "total_bytes": total, "data_base64": bytes.base64EncodedString(),
                "next_offset": offset + bytes.count, "eof": offset + bytes.count == total]
        }
        private static func namedIdentity(_ parent: Int32, _ name: String, expected: [String: Any], directory: Bool) -> Bool {
            var info = stat()
            guard fstatat(parent, name, &info, AT_SYMLINK_NOFOLLOW) == 0, info.st_dev >= 0,
                  UInt64(info.st_dev) == numeric(expected["dev"]), UInt64(info.st_ino) == numeric(expected["ino"]),
                  UInt64(info.st_mode & 0o7777) == numeric(expected["mode"]), info.st_uid == getuid() else { return false }
            return directory ? NG2CycleSpool.directory(info) : (NG2CycleSpool.regular(info) && info.st_nlink == 1)
        }
        private static func verifiedChunk(_ fd: Int32, bytes: Int, sha256: String, offset: Int,
                                          maximum: Int = 65536) throws -> Data {
            guard maximum == 65536 || maximum == 1024*1024,
                  offset >= 0, offset < bytes || (bytes == 0 && offset == 0) else { throw Failure.invalid("artifact-range") }
            // The catalogue already binds this exact file. Hash its complete
            // current contents on EVERY call, keeping only the requested slice.
            // No sibling contents or recovered Spool is needed for this read.
            var buffer = Data(count: 65536), result = Data()
            var digest = SHA256(), position = 0
            try buffer.withUnsafeMutableBytes { raw in
                while position < bytes {
                    let count = NG2CycleSpool.readBytes(fd, raw.baseAddress!, min(raw.count, bytes-position))
                    if count < 0 && errno == EINTR { continue }
                    guard count > 0 else { throw Failure.io("read-short") }
                    digest.update(bufferPointer: UnsafeRawBufferPointer(start: raw.baseAddress, count: count))
                    let lower = max(position, offset), upper = min(position+count, offset+maximum)
                    if lower < upper {
                        result.append(raw.bindMemory(to: UInt8.self).baseAddress!.advanced(by: lower-position), count: upper-lower)
                    }
                    position += count
                }
            }
            var tail: UInt8 = 0
            guard NG2CycleSpool.readBytes(fd, &tail, 1) == 0 else { throw Failure.invalid("read-growth") }
            guard digest.finalize().map({ String(format: "%02x", $0) }).joined() == sha256,
                  result.count == min(maximum, bytes-offset) else { throw Failure.invalid("artifact-sha") }
            return result
        }
        private static func encodedChunk(_ candidate: Data) -> (encoding: String, data: Data, plain: Int) {
            if !candidate.isEmpty {
                // One fixed candidate and one bounded output allocation. If
                // it cannot fit, send a bounded identity slice instead.
                var encoded = Data(count: 256*1024)
                let count = encoded.withUnsafeMutableBytes { destination in
                    candidate.withUnsafeBytes { source in
                        compression_encode_buffer(destination.bindMemory(to: UInt8.self).baseAddress!, destination.count,
                            source.bindMemory(to: UInt8.self).baseAddress!, source.count, nil, COMPRESSION_ZLIB)
                    }
                }
                if count > 0 && count <= 256*1024 && count < candidate.count {
                    encoded.count = count
                    return ("deflate-raw", encoded, candidate.count)
                }
            }
            let identity = candidate.prefix(256*1024)
            return ("identity", identity, identity.count)
        }
        func chunk(_ hash: String, sourceID: String, artifactID: String, offset: Int,
                   compressed: Bool = false) throws -> [String: Any] {
            guard NG2CycleSpool.isHex(sourceID, count: 64), NG2CycleSpool.isHex(artifactID, count: 64),
                  offset >= 0, offset % 65536 == 0 else { throw Failure.invalid("handover-artifact-identity") }
            let (state, summary) = try ready(hash)
            let sources = summary["directories"] as! [[String: Any]]
            guard let source = sources.first(where: { $0["source_id"] as? String == sourceID }) else { throw Failure.invalid("handover-source") }
            let scratch = try self.scratch()!; defer { close(scratch) }
            let descriptor = try Self.descriptor(scratch, sourceID: sourceID, summary: source)
            guard let files = descriptor["files"] as? [[String: Any]],
                  let index = files.firstIndex(where: { ($0["row"] as? [String: Any])?["artifact_id"] as? String == artifactID }),
                  let row = files[index]["row"] as? [String: Any],
                  let directoryWitness = descriptor["attributes"] as? [String: Any],
                  let expected = files[index]["attributes"] as? [String: Any],
                  let name = row["name"] as? String, let digest = row["sha256"] as? String,
                  let expectedBytes = Self.integer(row["bytes"], maximum: UInt64(NG2CycleSpool.maximumExportTemporaryBytes)) else {
                throw Failure.invalid("handover-artifact")
            }
            let kind = source["root"] as! String, directory = source["directory"] as! String
            guard let rootWitness = (summary["roots"] as! [[String: Any]]).first(where: { $0["root"] as? String == kind }) else {
                throw Failure.invalid("handover-catalog")
            }
            let base = try Self.support(root); defer { close(base) }
            guard let pair = try Self.directory(base, kind) else { throw Failure.invalid("handover-changed") }; defer { close(pair) }
            guard try Self.sameDirectory(pair, rootWitness),
                  Self.namedIdentity(base, kind, expected: rootWitness, directory: true),
                  let original = try Self.directory(pair, directory) else { throw Failure.invalid("handover-changed") }
            defer { close(original) }
            guard Self.equal(try Self.witness(original), directoryWitness),
                  Self.namedIdentity(pair, directory, expected: directoryWitness, directory: true) else { throw Failure.invalid("handover-changed") }
            let (file, size) = try NG2CycleSpool.checkedFile(name, from: original,
                maximum: NG2CycleSpool.maximumExportTemporaryBytes, allowEmpty: true)
            defer { close(file) }
            guard size == expectedBytes, Self.equal(try Self.witness(file), expected),
                  Self.namedIdentity(original, name, expected: expected, directory: false) else { throw Failure.invalid("handover-changed") }
            let bytes = try Self.verifiedChunk(file, bytes: size, sha256: digest, offset: offset,
                maximum: compressed ? 1024*1024 : 65536)
            let selected = compressed ? Self.encodedChunk(bytes) : (encoding: "identity", data: bytes, plain: bytes.count)
            guard Self.equal(try Self.witness(file), expected), Self.equal(try Self.witness(original), directoryWitness),
                  Self.namedIdentity(original, name, expected: expected, directory: false),
                  Self.namedIdentity(pair, directory, expected: directoryWitness, directory: true),
                  try Self.sameDirectory(pair, rootWitness), Self.namedIdentity(base, kind, expected: rootWitness, directory: true) else {
                throw Failure.invalid("handover-changed")
            }
            var ordinal = index
            for previous in sources {
                if previous["source_id"] as? String == sourceID { break }
                ordinal += Int(Self.numeric(previous["file_count"]) ?? 0)
            }
            let remaining = try advance(state, ordinal: ordinal, offset: offset, end: offset + selected.plain, fileBytes: size, summary: summary)
            var result: [String: Any] = ["schema": "ngg2-storage-artifact-chunk-v1", "operation_id": operation, "inventory_sha256": hash,
                "source_id": sourceID, "artifact_id": artifactID, "offset": offset, "total_bytes": size,
                "sha256": digest, "data_base64": selected.data.base64EncodedString(), "next_offset": offset + selected.plain,
                "eof": offset + selected.plain == size]
            if compressed {
                result["schema"] = "ngg2-storage-compressed-chunk-v1"
                result["encoding"] = selected.encoding; result["plain_bytes"] = selected.plain
                result["lease_remaining_ns"] = remaining
            }
            return result
        }
        func proofValid(_ proof: [String: Any], status: [String: Any]) -> Bool {
            guard Set(proof.keys) == ["schema", "inventory_sha256", "bundle_index_sha256", "bundle_bytes", "volume_count",
                "source_count", "file_count", "byte_count", "verification"],
                proof["schema"] as? String == "ngg2-full-handover-proof-v1",
                proof["verification"] as? String == "sha256-crc-fsync-v1",
                proof["inventory_sha256"] as? String == status["inventory_sha256"] as? String,
                let hash = proof["bundle_index_sha256"] as? String, NG2CycleSpool.isHex(hash, count: 64),
                let bytes = Self.numeric(proof["bundle_bytes"]), bytes <= UInt64(Int64.max),
                let volumes = Self.numeric(proof["volume_count"]), let files = Self.numeric(status["file_count"]),
                Self.numeric(proof["source_count"]) == Self.numeric(status["source_count"]),
                Self.numeric(proof["file_count"]) == files,
                Self.numeric(proof["byte_count"]) == Self.numeric(status["byte_count"]) else { return false }
            if files == 0 { return volumes == 0 && bytes == 0 }
            guard volumes > 0, volumes <= files, bytes > 0,
                bytes <= (Self.numeric(status["byte_count"]) ?? 0) + files * 4096 + 1_048_576 else { return false }
            return true
        }
        func retire(_ proof: [String: Any], deadline: UInt64, cancelled: () -> Bool,
                    progress: (([String: Any]) -> Void)?) throws -> [String: Any] {
            let old = try status()
            if old["state"] as? String == "retiring" { try requireAcceptedProof(proof); return old }
            if old["reason"] as? String == "not_accepted" {
                guard let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation),
                      let stored = receipt["proof"] as? [String: Any], Self.equal(stored, proof) else {
                    throw Failure.invalid("handover-conflict")
                }
                try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: operation, value: receipt)
                try cleanupClosed()
                return old
            }
            if old["state"] as? String == "completed" {
                guard let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation),
                      let stored = receipt["proof"] as? [String: Any], Self.equal(stored, proof) else {
                    throw Failure.invalid("handover-conflict")
                }
                return old
            }
            do {
                try check(deadline, cancelled)
                try RetentionStore.assertLegacyAllowed(root: root)
                guard let hash = proof["inventory_sha256"] as? String else { throw Failure.invalid("handover-conflict") }
                let (state, summary) = try ready(hash)
                let originalStatus = state["status"] as! [String: Any]
                guard proofValid(proof, status: originalStatus) else { throw Failure.invalid("handover-conflict") }
                var verifying = originalStatus; verifying["state"] = "retiring"; verifying["phase"] = "verify"
                progress?(verifying)
                let fresh = try build(deadline: deadline, cancelled: cancelled, output: nil)
                guard Self.equal(fresh, summary) else { throw Failure.invalid("handover-changed") }
                let scratch = try self.scratch()!; defer { close(scratch) }
                let (catalogFD, size) = try NG2CycleSpool.checkedFile("catalog.ndjson", from: scratch,
                    maximum: Self.maximumScratch, allowEmpty: false); defer { close(catalogFD) }
                var catalogHash = SHA256(), buffer = Data(count: 65536), read = 0
                try buffer.withUnsafeMutableBytes { memory in
                    while read < size {
                        try check(deadline, cancelled)
                        let count = NG2CycleSpool.readBytes(catalogFD, memory.baseAddress!, min(memory.count, size - read))
                        if count < 0 && errno == EINTR { continue }
                        guard count > 0 else { throw Failure.io("handover-catalog-short") }
                        catalogHash.update(bufferPointer: UnsafeRawBufferPointer(start: memory.baseAddress, count: count)); read += count
                    }
                }
                guard catalogHash.finalize().map({ String(format: "%02x", $0) }).joined() == hash else {
                    throw Failure.invalid("handover-changed")
                }
                try check(deadline, cancelled)
                let maintenance = try self.maintenance(create: true)!; defer { close(maintenance) }
                guard try Self.object(maintenance, "journal.json") == nil else { throw Failure.invalid("handover-busy") }
                let journal: [String: Any] = ["schema": "ngg2-handover-journal-v1", "operation_id": operation,
                    "owner_sha256": ownerHash, "phase": "intent", "summary": summary, "status": originalStatus, "proof": proof]
                try Self.atomic(journal, at: maintenance, name: "journal.json")
                try Self.point("handover_after_intent_sync")
                return try execute(journal, progress: progress)
            } catch {
                if let maintenance = try self.maintenance() {
                    defer { close(maintenance) }
                    var info = stat()
                    if fstatat(maintenance, "journal.json", &info, AT_SYMLINK_NOFOLLOW) == 0 { throw error }
                }
                var result = old
                result["state"] = "blocked"; result["phase"] = "verify"; result["reason"] = reason(error)
                return result
            }
        }
        static func renameExclusive(_ source: Int32, _ name: String, _ destination: Int32, _ target: String) throws {
            #if canImport(Darwin)
            guard renameatx_np(source, name, destination, target, UInt32(RENAME_EXCL)) == 0 else {
                throw Failure.io("handover-rename")
            }
            guard fsync(source) == 0, fsync(destination) == 0 else { throw Failure.io("handover-rename-sync") }
            #else
            throw Failure.io("handover-platform")
            #endif
        }
        static func sameDirectory(_ fd: Int32, _ expected: [String: Any]) throws -> Bool {
            let value = try witness(fd)
            return numeric(value["dev"]) == numeric(expected["dev"]) && numeric(value["ino"]) == numeric(expected["ino"])
                && numeric(value["mode"]) == numeric(expected["mode"])
        }
        func execute(_ input: [String: Any], progress: (([String: Any]) -> Void)?) throws -> [String: Any] {
            var journal = input
            guard Set(journal.keys) == ["schema", "operation_id", "owner_sha256", "phase", "summary", "status", "proof"],
                  journal["schema"] as? String == "ngg2-handover-journal-v1",
                  journal["operation_id"] as? String == operation, journal["owner_sha256"] as? String == ownerHash,
                  let summary = journal["summary"] as? [String: Any], let proof = journal["proof"] as? [String: Any],
                  let originalStatus = journal["status"] as? [String: Any], proofValid(proof, status: originalStatus),
                  let phase = journal["phase"] as? String, ["intent", "reclaim"].contains(phase) else {
                throw Failure.invalid("handover-journal")
            }
            try Self.validateSnapshot(summary, status: originalStatus, operation: operation)
            let base = try Self.support(root); defer { close(base) }
            let maintenance = try self.maintenance(create: true)!; defer { close(maintenance) }
            var result = originalStatus
            result["state"] = "retiring"; result["phase"] = "commit"; result["expires_at_ns"] = NSNull()
            for key in ["bundle_index_sha256", "bundle_bytes", "volume_count"] { result[key] = proof[key]! }
            if phase == "intent" {
                for identity in summary["identities"] as! [[String: Any]] {
                    guard let id = identity["run_id"] as? String, NG2CycleSpool.isHex(id, count: 32) else {
                        throw Failure.invalid("handover-consumed-identity")
                    }
                    let marker: [String: Any] = ["schema": "ngg2-retired-identity-v1", "run_id": id, "operation_id": operation,
                        "owner_sha256": ownerHash, "inventory_sha256": proof["inventory_sha256"]!,
                        "bundle_index_sha256": proof["bundle_index_sha256"]!, "bundle_bytes": proof["bundle_bytes"]!,
                        "volume_count": proof["volume_count"]!, "publication": identity["publication"] ?? NSNull()]
                    try Self.saveLookup(root: root, container: "NGG2Retired", id: id, value: marker)
                }
                try Self.point("handover_after_tombstones_sync")
                try Self.atomic(["schema": "ngg2-handover-authorization-v1", "operation_id": operation,
                    "owner_sha256": ownerHash, "proof": proof], at: maintenance, name: "authorization.json")
                try Self.point("handover_after_authorization_sync")
                let payload = try Self.directory(maintenance, "payload", create: true)!; defer { close(payload) }
                let operationDirectory = try Self.directory(payload, operation, create: true)!; defer { close(operationDirectory) }
                for rootWitness in summary["roots"] as! [[String: Any]] {
                    let kind = rootWitness["root"] as! String
                    guard Self.pair.contains(kind), let present = NG2CycleSpool.strictBool(rootWitness["present"]) else {
                        throw Failure.invalid("handover-root")
                    }
                    let source = try Self.directory(base, kind)
                    let destination = try Self.directory(operationDirectory, kind)
                    defer { if let source { close(source) }; if let destination { close(destination) } }
                    if !present {
                        guard source == nil, destination == nil else { throw Failure.invalid("handover-changed") }; continue
                    }
                    guard (source != nil) != (destination != nil) else { throw Failure.invalid("handover-root-conflict") }
                    if let source {
                        guard try Self.sameDirectory(source, rootWitness) else { throw Failure.invalid("handover-changed") }
                        try Self.renameExclusive(base, kind, operationDirectory, kind)
                    } else if let destination {
                        guard try Self.sameDirectory(destination, rootWitness) else { throw Failure.invalid("handover-changed") }
                    }
                    try Self.point(kind == "NGG2Cycles" ? "handover_after_cycles_rename" : "handover_after_recovery_rename")
                }
                journal["phase"] = "reclaim"
                try Self.atomic(journal, at: maintenance, name: "journal.json")
            }
            result["phase"] = "reclaim"; progress?(result)
            let payload = try Self.directory(maintenance, "payload", create: true)!; defer { close(payload) }
            let operationDirectory = try Self.directory(payload, operation, create: true)!; defer { close(operationDirectory) }
            if let receipt = try Self.lookup(root: root, container: "NGG2RetiredOps", id: operation),
               let completed = receipt["status"] as? [String: Any], completed["state"] as? String == "completed" {
                guard let priorProof = receipt["proof"] as? [String: Any], Self.equal(priorProof, proof) else {
                    throw Failure.invalid("handover-conflict")
                }
                try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: operation, value: receipt)
                try finishMetadata(maintenance, payload: payload, operationDirectory: operationDirectory)
                return completed
            }
            guard let scratch = try self.scratch() else { throw Failure.invalid("handover-catalog-missing") }; defer { close(scratch) }
            for kind in Self.pair {
                if let active = try Self.directory(base, kind) { close(active); throw Failure.invalid("handover-root-conflict") }
                guard let pair = try Self.directory(operationDirectory, kind) else { continue }; defer { close(pair) }
                let known = (summary["directories"] as! [[String: Any]]).filter { $0["root"] as? String == kind }
                let knownNames = Set(known.map { $0["directory"] as! String })
                guard Set(try Self.entries(pair, maximum: 128)).isSubset(of: knownNames) else {
                    throw Failure.invalid("handover-extra-directory")
                }
                for source in known {
                    let name = source["directory"] as! String, id = source["source_id"] as! String
                    guard let directory = try Self.directory(pair, name) else { continue }; defer { close(directory) }
                    let descriptor = try Self.descriptor(scratch, sourceID: id, summary: source)
                    guard let directoryWitness = descriptor["attributes"] as? [String: Any],
                          try Self.sameDirectory(directory, directoryWitness),
                          let files = descriptor["files"] as? [[String: Any]] else { throw Failure.invalid("handover-catalog") }
                    let knownFiles = Set(files.compactMap { ($0["row"] as? [String: Any])?["name"] as? String })
                    guard Set(try Self.entries(directory, maximum: 1024)).isSubset(of: knownFiles) else {
                        throw Failure.invalid("handover-extra-file")
                    }
                    for file in files {
                        let row = file["row"] as! [String: Any], fileName = row["name"] as! String
                        var pathInfo = stat()
                        if fstatat(directory, fileName, &pathInfo, AT_SYMLINK_NOFOLLOW) != 0 && errno == ENOENT { continue }
                        let (fd, size) = try NG2CycleSpool.checkedFile(fileName, from: directory,
                            maximum: NG2CycleSpool.maximumExportTemporaryBytes, allowEmpty: true)
                        defer { close(fd) }
                        guard let expected = file["attributes"] as? [String: Any],
                              Self.equal(try Self.witness(fd), expected) else { throw Failure.invalid("handover-changed") }
                        let bytes = try NG2CycleSpool.read(fileName, from: directory,
                            maximum: NG2CycleSpool.maximumExportTemporaryBytes, allowEmpty: true)
                        guard size == Self.integer(row["bytes"], maximum: UInt64(NG2CycleSpool.maximumExportTemporaryBytes)),
                              NG2CycleSpool.sha(bytes) == row["sha256"] as? String,
                              Self.equal(try Self.witness(fd), expected),
                              fstatat(directory, fileName, &pathInfo, AT_SYMLINK_NOFOLLOW) == 0,
                              pathInfo.st_dev >= 0,
                              UInt64(pathInfo.st_ino) == Self.numeric(expected["ino"]),
                              UInt64(pathInfo.st_dev) == Self.numeric(expected["dev"]) else {
                            throw Failure.invalid("handover-changed")
                        }
                        try Self.point("handover_before_unlink")
                        guard unlinkat(directory, fileName, 0) == 0 else { throw Failure.io("handover-unlink") }
                        try Self.point("handover_after_unlink")
                    }
                    guard fsync(directory) == 0, unlinkat(pair, name, AT_REMOVEDIR) == 0, fsync(pair) == 0 else {
                        throw Failure.io("handover-directory-unlink")
                    }
                }
                guard try Self.entries(pair, maximum: 128).isEmpty, fsync(pair) == 0,
                      unlinkat(operationDirectory, kind, AT_REMOVEDIR) == 0, fsync(operationDirectory) == 0 else {
                    throw Failure.io("handover-root-unlink")
                }
            }
            result["state"] = "completed"; result["phase"] = "done"; result["reason"] = "none"
            let receipt: [String: Any] = ["schema": "ngg2-handover-operation-v1", "operation_id": operation,
                "owner_sha256": ownerHash, "status": result, "proof": proof]
            try Self.saveLookup(root: root, container: "NGG2RetiredOps", id: operation, value: receipt)
            try Self.point("handover_after_completion_sync")
            try finishMetadata(maintenance, payload: payload, operationDirectory: operationDirectory)
            progress?(result); return result
        }
        func finishMetadata(_ maintenance: Int32, payload: Int32, operationDirectory: Int32) throws {
            guard try Self.entries(operationDirectory, maximum: 2).isEmpty else { throw Failure.invalid("handover-payload-not-empty") }
            guard unlinkat(payload, operation, AT_REMOVEDIR) == 0, fsync(payload) == 0 else { throw Failure.io("handover-payload-unlink") }
            try removeScratch(operation)
            for name in ["authorization.json", "active.json", "journal.json"] {
                if let metadata = try Self.object(maintenance, name) {
                    guard metadata["operation_id"] as? String == operation else { throw Failure.invalid("handover-metadata-conflict") }
                    if name != "active.json" {
                        guard metadata["owner_sha256"] as? String == ownerHash else { throw Failure.invalid("handover-metadata-conflict") }
                    }
                }
                if unlinkat(maintenance, name, 0) != 0 && errno != ENOENT { throw Failure.io("handover-metadata-unlink") }
                guard fsync(maintenance) == 0 else { throw Failure.io("handover-metadata-sync") }
            }
        }
        private init(root: URL, operation: String, recoveredOwnerHash: String) throws {
            guard NG2CycleSpool.isHex(operation, count: 32), NG2CycleSpool.isHex(recoveredOwnerHash, count: 64) else {
                throw Failure.invalid("handover-journal")
            }
            self.root = root; self.operation = operation; owner = "storage-only-reconcile"; ownerHash = recoveredOwnerHash
        }
        static func reconcile(root: URL) throws {
            let base = try support(root); defer { close(base) }
            guard let maintenance = try directory(base, "NGG2Handover") else { return }; defer { close(maintenance) }
            guard let journal = try object(maintenance, "journal.json") else { return }
            guard let operation = journal["operation_id"] as? String,
                  let owner = journal["owner_sha256"] as? String else { throw Failure.invalid("handover-journal") }
            let store = try HandoverStore(root: root, operation: operation, recoveredOwnerHash: owner)
            _ = try store.execute(journal, progress: nil)
        }
    }

    // The retention disposition records that a result ZIP was durably published;
    // it never represents full-original custody or grants new input authority.
    private final class RetentionStore {
        static let maximumPlan = 129 * 1024 * 1024
        static let maximumDirectoryPlan = 512 * 1024
        static let schema = "ngg2-storage-retention-v1"
        let root: URL, operation: String, ownerHash: String, keep: String?
        init(root: URL, operation: String, owner: String, keep: String?) throws {
            guard NG2CycleSpool.isHex(operation, count: 32), !owner.isEmpty, owner.utf8.count <= 4096,
                  keep == nil || NG2CycleSpool.isHex(keep!, count: 32) else { throw Failure.invalid("retention-identity") }
            self.root = root; self.operation = operation; self.keep = keep
            ownerHash = NG2CycleSpool.sha(Data(owner.utf8))
        }
        private init(root: URL, operation: String, ownerHash: String, keep: String?) throws {
            guard NG2CycleSpool.isHex(operation, count: 32), NG2CycleSpool.isHex(ownerHash, count: 64),
                  keep == nil || NG2CycleSpool.isHex(keep!, count: 32) else { throw Failure.invalid("retention-journal") }
            self.root = root; self.operation = operation; self.ownerHash = ownerHash; self.keep = keep
        }
        static func keepEqual(_ value: Any?, _ keep: String?) -> Bool {
            keep.map { value as? String == $0 } ?? (value is NSNull)
        }
        func base(create: Bool = false) throws -> Int32? {
            let support = try HandoverStore.support(root); defer { close(support) }
            return try HandoverStore.directory(support, "NGG2Retention", create: create)
        }
        static func checkNoJournal(root: URL) throws {
            let support = try HandoverStore.support(root); defer { close(support) }
            guard let base = try HandoverStore.directory(support, "NGG2Retention") else { return }; defer { close(base) }
            var value = stat()
            if fstatat(base, "journal.json", &value, AT_SYMLINK_NOFOLLOW) == 0 { throw Failure.invalid("retention-pending") }
            guard errno == ENOENT else { throw Failure.io("retention-journal-stat") }
        }
        static func assertLegacyAllowed(root: URL) throws {
            let support = try HandoverStore.support(root); defer { close(support) }
            guard let base = try HandoverStore.directory(support, "NGG2Retention") else { return }; defer { close(base) }
            if let policy = try HandoverStore.object(base, "policy.json") {
                guard HandoverStore.equal(policy, ["schema": "ngg2-retention-policy-v1", "disarm_unaccepted_full_handover": true]) else {
                    throw Failure.invalid("retention-policy")
                }
                throw Failure.invalid("handover-conflict")
            }
        }
        func sweepBaseTemporary(_ base: Int32) throws {
            // One active plan and one atomic replacement can exist. Never
            // enumerate historical receipts or erase an unknown entry.
            let activeID = try HandoverStore.object(base, "active.json")?["operation_id"] as? String
            for name in try HandoverStore.entries(base, maximum: 16) {
                if name.hasPrefix(".tmp-"), UUID(uuidString: String(name.dropFirst(5))) != nil {
                    _ = try Self.namedAttributes(base, name: name, directory: false)
                    guard unlinkat(base, name, 0) == 0, fsync(base) == 0 else { throw Failure.io("retention-temporary-cleanup") }
                } else {
                    guard ["policy.json", "active.json", "journal.json", "quarantine"].contains(name)
                        || (NG2CycleSpool.isHex(name, count: 32) && name == activeID) else { throw Failure.invalid("retention-base-entry") }
                }
            }
        }
        func disarmLegacy() throws {
            try HandoverStore.checkNoJournal(root: root)
            let base = try self.base(create: true)!; defer { close(base) }
            try sweepBaseTemporary(base)
            let policy: [String: Any] = ["schema": "ngg2-retention-policy-v1", "disarm_unaccepted_full_handover": true]
            if let prior = try HandoverStore.object(base, "policy.json"), !HandoverStore.equal(prior, policy) {
                throw Failure.invalid("retention-policy")
            }
            try HandoverStore.atomic(policy, at: base, name: "policy.json")
            try HandoverStore.point("retention_after_policy_sync")
        }
        func empty(_ state: String = "unavailable", phase: String = "none", reason: String = "not_found") -> [String: Any] {
            ["schema": Self.schema, "operation_id": operation, "keep_run_id": keep as Any? ?? NSNull(),
             "state": state, "phase": phase, "reason": reason, "retired_runs": 0, "retired_directories": 0,
             "retired_bytes": 0, "preserved_runs": 0, "preserved_unpublished": 0, "preserved_unknown": 0]
        }
        static func validStatus(_ value: [String: Any], operation: String, keep: String?) -> Bool {
            guard Set(value.keys) == ["schema", "operation_id", "keep_run_id", "state", "phase", "reason", "retired_runs",
                    "retired_directories", "retired_bytes", "preserved_runs", "preserved_unpublished", "preserved_unknown"],
                  value["schema"] as? String == schema, value["operation_id"] as? String == operation, keepEqual(value["keep_run_id"], keep),
                  let state = value["state"] as? String, ["queued", "running", "completed", "blocked", "failed", "unavailable", "closed"].contains(state),
                  let phase = value["phase"] as? String, ["scan", "commit", "reclaim", "done", "none"].contains(phase),
                  let reason = value["reason"] as? String, ["none", "busy", "owner_inactive", "changed", "integrity", "storage", "conflict", "not_found", "not_accepted"].contains(reason) else { return false }
            for (key, maximum) in [("retired_runs", UInt64(256)), ("retired_directories", UInt64(256)),
                ("retired_bytes", UInt64(256 * CampaignQuota.slotBytes)), ("preserved_runs", UInt64(256)),
                ("preserved_unpublished", UInt64(256)), ("preserved_unknown", UInt64(256))] {
                guard HandoverStore.integer(value[key], maximum: maximum) != nil else { return false }
            }
            return HandoverStore.numeric(value["retired_runs"])! + HandoverStore.numeric(value["preserved_runs"])! <= 256
                && (state != "completed" || (phase == "done" && reason == "none"))
                && (state != "closed" || (phase == "none" && reason == "not_accepted"))
        }
        func receipt() throws -> [String: Any]? {
            guard let value = try HandoverStore.lookup(root: root, container: "NGG2RetentionOps", id: operation) else { return nil }
            guard value["owner_sha256"] as? String == ownerHash else { return nil }
            guard Set(value.keys) == ["schema", "operation_id", "owner_sha256", "keep_run_id", "status", "retired_run_ids"],
                  value["schema"] as? String == "ngg2-retention-operation-v1", value["operation_id"] as? String == operation,
                  Self.keepEqual(value["keep_run_id"], keep), let status = value["status"] as? [String: Any],
                  Self.validStatus(status, operation: operation, keep: keep),
                  ["completed", "closed"].contains(status["state"] as? String ?? ""),
                  let ids = value["retired_run_ids"] as? [String], ids.count <= 128, Set(ids).count == ids.count,
                  ids.allSatisfy({ NG2CycleSpool.isHex($0, count: 32) }),
                  HandoverStore.integer(status["retired_runs"], maximum: 128) == ids.count else { throw Failure.invalid("retention-conflict") }
            return value
        }
        func journal() throws -> [String: Any]? {
            guard let base = try self.base() else { return nil }; defer { close(base) }
            guard let value = try HandoverStore.object(base, "journal.json") else { return nil }
            guard value["operation_id"] as? String == operation, value["owner_sha256"] as? String == ownerHash else { return nil }
            guard Self.keepEqual(value["keep_run_id"], keep) else { throw Failure.invalid("retention-conflict") }
            return value
        }
        func status() throws -> [String: Any] {
            if let receipt = try receipt() { return receipt["status"] as! [String: Any] }
            if let journal = try journal(), let status = journal["status"] as? [String: Any],
               Self.validStatus(status, operation: operation, keep: keep) { return status }
            return empty()
        }
        func retiredRunIDs() throws -> [String] { try receipt()?["retired_run_ids"] as? [String] ?? [] }
        func saveReceipt(_ status: [String: Any], ids: [String]) throws {
            guard Self.validStatus(status, operation: operation, keep: keep), ids.count <= 128,
                  HandoverStore.integer(status["retired_runs"], maximum: 128) == ids.count else { throw Failure.invalid("retention-receipt") }
            try HandoverStore.saveLookup(root: root, container: "NGG2RetentionOps", id: operation,
                value: ["schema": "ngg2-retention-operation-v1", "operation_id": operation, "owner_sha256": ownerHash,
                        "keep_run_id": keep as Any? ?? NSNull(), "status": status, "retired_run_ids": ids])
        }
        func check(_ deadline: UInt64, _ cancelled: () -> Bool) throws {
            guard !cancelled() else { throw Failure.invalid("retention-owner-inactive") }
            guard HandoverStore.now() < deadline else { throw Failure.invalid("retention-expired") }
        }
        func assertOperationUnused() throws {
            if try HandoverStore.lookup(root: root, container: "NGG2RetiredOps", id: operation) != nil { throw Failure.invalid("retention-conflict") }
            let support = try HandoverStore.support(root); defer { close(support) }
            if let legacy = try HandoverStore.directory(support, "NGG2Handover") {
                defer { close(legacy) }
                if let scratch = try HandoverStore.directory(legacy, "scratch") {
                    defer { close(scratch) }
                    if let entry = try HandoverStore.directory(scratch, operation) { close(entry); throw Failure.invalid("retention-conflict") }
                }
            }
            if let value = try HandoverStore.lookup(root: root, container: "NGG2RetentionOps", id: operation) {
                guard value["owner_sha256"] as? String == ownerHash, Self.keepEqual(value["keep_run_id"], keep) else { throw Failure.invalid("retention-conflict") }
            }
        }
        private enum DirectoryLocation: String { case active, quarantine }
        // Diagnostic bits only. This does not change the existing decision or
        // authorize a replacement identity, changed file, or expanded cleanup.
        static func attributeDifferenceCode(_ actual: [String: Any], _ expected: [String: Any], file: Bool) -> String {
            let names = ["dev", "ino", "mode", "bytes", "ctime_s", "ctime_ns", "uid", "nlink"]
            var mask: UInt8 = 0
            for (index, name) in names.prefix(file ? 8 : 3).enumerated() {
                if HandoverStore.numeric(actual[name]) != HandoverStore.numeric(expected[name]) {
                    mask |= UInt8(1 << index)
                }
            }
            return String(format: "%02x", Int(mask))
        }
        private struct DeviceBinding {
            let previous: UInt64
            let current: UInt64
            var remounted: Bool { previous != current }
        }
        private static func deviceBinding(_ fd: Int32, expected: [String: Any], parent: Int32, support: Int32,
                                          location: DirectoryLocation) throws -> DeviceBinding {
            let actual = try HandoverStore.witness(fd)
            let difference = attributeDifferenceCode(actual, expected, file: false)
            guard difference == "00" || difference == "01", let old = HandoverStore.numeric(expected["dev"]),
                  let now = HandoverStore.numeric(actual["dev"]),
                  HandoverStore.numeric(try HandoverStore.witness(parent)["dev"]) == now,
                  HandoverStore.numeric(try HandoverStore.witness(support)["dev"]) == now else {
                throw Failure.invalid("retention_" + location.rawValue + "_diff_" + difference)
            }
            return DeviceBinding(previous: old, current: now)
        }
        // Cheap preflight before any names (including the publication manifest) are
        // removed. A changed timestamp requests content verification. The subsequent
        // no-follow FD checks still establish identity immediately before each unlink.
        private static func hasChangedFileTime(_ directory: Int32, files: [[String: Any]]) throws -> Bool {
            for file in files {
                let name = file["name"] as! String, expected = file["attributes"] as! [String: Any]
                var value = stat()
                if fstatat(directory, name, &value, AT_SYMLINK_NOFOLLOW) != 0 {
                    if errno == ENOENT { continue } // an earlier accepted unlink
                    throw Failure.io("retention-entry-stat")
                }
                let (seconds, nanos) = HandoverStore.changeTime(value)
                if seconds != HandoverStore.integer(expected["ctime_s"]) || nanos != HandoverStore.integer(expected["ctime_ns"]) { return true }
            }
            return false
        }
        // Return the live witness only when ctime is the sole remaining difference.
        // This permits a content check or preservation, never deletion by timestamp.
        private static func changedFile(_ parent: Int32, name: String, expected: [String: Any],
                                        binding: DeviceBinding) throws -> [String: Any]? {
            let actual = try namedAttributes(parent, name: name, directory: false)
            guard HandoverStore.numeric(expected["dev"]) == binding.previous,
                  HandoverStore.numeric(actual["dev"]) == binding.current else { throw Failure.invalid("retention-remount-source") }
            var compared = actual
            compared["dev"] = expected["dev"]
            if HandoverStore.equal(compared, expected) { return nil }
            compared["ctime_s"] = expected["ctime_s"]
            compared["ctime_ns"] = expected["ctime_ns"]
            if HandoverStore.equal(compared, expected) { return actual }
            throw Failure.invalid("retention_file_diff_" + attributeDifferenceCode(actual, expected, file: true))
        }
        private struct PublicationAssessment {
            var anchor: String?
            var verified = [String: [String: Any]]()
            var held = Set<String>()
            var heldBytes = 0
        }
        // Locate an unchanged, authenticated publication witness for this specific run.
        // Only the small manifest, publication record or original session is opened.
        private static func publishedManifest(_ directory: Int32, name: String, run: String,
                                              publications: [[String: Any]], expected: [String: Any]? = nil,
                                              allowTimeChange: Bool = false) throws -> [String: Any] {
            let bytes = try NG2CycleSpool.read(name, from: directory, maximum: NG2CycleSpool.maximumMetadataBytes,
                                               expected: expected, allowTimeChange: allowTimeChange)
            let digest = NG2CycleSpool.sha(bytes)
            for publication in publications {
                let payload = publication["payload"] as! [String: Any]
                let export = payload["export_id"] as! String
                if name == "export-" + export + ".json", digest == payload["manifest_sha256"] as? String,
                   manifestValid(bytes, runID: run, exportID: export, profile: publication["profile"] as! String),
                   let manifest = try JSONSerialization.jsonObject(with: bytes) as? [String: Any] { return manifest }
            }
            throw Failure.invalid("retention-publication-witness")
        }
        private struct PublicationEvidence {
            var anchor: String?
            var manifestName: String?
            var manifest: [String: Any]?
            var damaged = false
        }
        private static func checkReceipt(_ directory: Int32, name: String, run: String,
                                         publications: [[String: Any]], expected: [String: Any]?, allowTimeChange: Bool) throws {
            let bytes = try NG2CycleSpool.read(name, from: directory, maximum: NG2CycleSpool.maximumMetadataBytes,
                                               expected: expected, allowTimeChange: allowTimeChange)
            let digest = NG2CycleSpool.sha(bytes)
            guard let record = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
                  let sequence = HandoverStore.integer(record["sequence"], maximum: 557),
                  name == String(format: "record-%04d-published.json", sequence),
                  record["schema"] as? String == "ngg2-cycle-record-v1", record["kind"] as? String == "published",
                  record["run_id"] as? String == run, let receipt = record["payload"] as? [String: Any],
                  NG2CycleSpool.validReceipt(receipt),
                  publications.contains(where: { publication in
                      let payload = publication["payload"] as! [String: Any]
                      return digest == payload["receipt_sha256"] as? String &&
                          ["export_id", "manifest_sha256", "archive_sha256"].allSatisfy {
                              receipt[$0] as? String == payload[$0] as? String
                          }
                  }) else { throw Failure.invalid("retention-publication-witness") }
        }
        private static func directAnchor(_ directory: Int32, names: Set<String>, run: String,
                                         publications: [[String: Any]], witnesses: [String: [String: Any]], active: Bool,
                                         changed: (String) throws -> Bool) throws -> PublicationEvidence {
            let receipts = names.filter { $0.hasPrefix("record-") && $0.hasSuffix("-published.json") }
            let manifests = names.filter { $0.hasPrefix("export-") && $0.hasSuffix(".json") }
            guard receipts.count <= 1, manifests.count <= 1 else { throw Failure.invalid("retention-publication-witness") }
            var evidence = PublicationEvidence()
            if let name = manifests.first {
                do {
                    evidence.manifest = try publishedManifest(directory, name: name, run: run, publications: publications,
                                                              expected: witnesses[name], allowTimeChange: active)
                    evidence.manifestName = name
                    evidence.anchor = name
                } catch Failure.invalid("retention-publication-witness") {
                    guard try changed(name) else { throw Failure.invalid("retention-publication-witness") }
                    evidence.damaged = true
                }
            }
            if let name = receipts.first {
                do {
                    try checkReceipt(directory, name: name, run: run, publications: publications,
                                     expected: witnesses[name], allowTimeChange: active)
                    evidence.anchor = name
                } catch Failure.invalid("retention-publication-witness") {
                    guard try changed(name) else { throw Failure.invalid("retention-publication-witness") }
                    evidence.damaged = true
                }
            }
            return evidence
        }
        // When a recovery export published the original run, the authenticated
        // sibling manifest carries the original session's hash and length at record zero.
        private static func sessionManifest(_ directory: Int32, run: String, support: Int32,
                                          siblings: [[String: Any]], publications: [[String: Any]], expected: [String: Any]?,
                                          allowTimeChange: Bool) throws -> [String: Any]? {
            guard !siblings.isEmpty, let parent = try HandoverStore.directory(support, "NGG2RecoveryExports") else { return nil }
            defer { close(parent) }
            let session = try NG2CycleSpool.read("session.json", from: directory, maximum: NG2CycleSpool.maximumMetadataBytes,
                                                 expected: expected, allowTimeChange: allowTimeChange)
            guard NG2CycleSpool.validSessionHeader(session, runID: run) != nil else { throw Failure.invalid("retention-session-witness") }
            let digest = NG2CycleSpool.sha(session)
            for row in siblings {
                guard let sibling = try HandoverStore.directory(parent, row["directory"] as! String) else { continue }
                defer { close(sibling) }
                for publication in publications {
                    let payload = publication["payload"] as! [String: Any]
                    let name = "export-" + (payload["export_id"] as! String) + ".json"
                    var value = stat()
                    if fstatat(sibling, name, &value, AT_SYMLINK_NOFOLLOW) != 0 && errno == ENOENT { continue }
                    let manifest = try publishedManifest(sibling, name: name, run: run, publications: [publication])
                    guard let records = manifest["records"] as? [[String: Any]],
                          let first = records.first(where: { HandoverStore.numeric($0["sequence"]) == 0 }),
                          first["kind"] as? String == "session" else { throw Failure.invalid("retention-publication-witness") }
                    guard first["sha256"] as? String == digest, HandoverStore.integer(first["bytes"]) == session.count else {
                        throw Failure.invalid("retention-session-witness")
                    }
                    return manifest
                }
            }
            return nil
        }
        // Keys are native spool filenames, not the ZIP's capture-*.png names.
        // A frame envelope is exported as a record; its capture ID is in its body.
        // It names the digest of its raw picture, so the raw file of a picture
        // that was not converted (TEST166) is known by it as well.
        private struct PublishedContents {
            var digests = [String: String]()
            var frameDocuments = Set<String>()
            init(_ manifest: [String: Any]) {
                for row in manifest["records"] as! [[String: Any]] {
                    let sequence = HandoverStore.integer(row["sequence"])!, kind = row["kind"] as! String
                    let digest = row["sha256"] as! String
                    if sequence == 0, kind == "session" { digests["session.json"] = digest }
                    if (1...512).contains(sequence) { digests[String(format: "record-%04d-", sequence) + kind + ".json"] = digest }
                    if sequence >= 513, kind == "frame" { frameDocuments.insert(digest) }
                }
                for row in manifest["images"] as! [[String: Any]] {
                    let id = HandoverStore.numeric(row["capture_id"])!
                    digests[String(format: "frame-%016llx.rgba", id)] = row["raw_sha256"] as? String
                    digests[String(format: "png-%016llx.png", id)] = row["sha256"] as? String
                }
            }
            func matches(_ directory: Int32, name: String, actual: [String: Any], run: String) throws -> Bool {
                if let digest = digests[name] {
                    return try NG2CycleSpool.artifactSHA256(name, from: directory, expected: actual) == digest
                }
                guard !frameDocuments.isEmpty, name.hasPrefix("frame-") else { return false }
                if name.hasSuffix(".rgba") {
                    let document = String(name.dropLast(5)) + ".json"
                    var value = stat()
                    guard fstatat(directory, document, &value, AT_SYMLINK_NOFOLLOW) == 0,
                          let digest = try frame(directory, document, expected: nil, run: run)?["raw_sha256"] as? String,
                          NG2CycleSpool.isHex(digest, count: 64) else { return false }
                    return try NG2CycleSpool.artifactSHA256(name, from: directory, expected: actual) == digest
                }
                guard name.hasSuffix(".json") else { return false }
                return try frame(directory, name, expected: actual, run: run) != nil
            }
            private func frame(_ directory: Int32, _ name: String, expected: [String: Any]?, run: String) throws -> [String: Any]? {
                let bytes = try NG2CycleSpool.read(name, from: directory, maximum: NG2CycleSpool.maximumMetadataBytes, expected: expected)
                guard frameDocuments.contains(NG2CycleSpool.sha(bytes)),
                      let frame = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
                      frame["schema"] as? String == "ngg2-cycle-frame-v1", frame["run_id"] as? String == run,
                      let id = HandoverStore.numeric(frame["capture_id"]),
                      name == String(format: "frame-%016llx.json", id) else { return nil }
                return frame
            }
        }
        // Preflight the entire live set before mutating the active namespace.
        // Large contents are read only in quarantine when a changed timestamp
        // and an independently authenticated per-file digest both exist.
        private static func assessPublication(_ directory: Int32, files: [[String: Any]], binding: DeviceBinding,
                                          active: Bool, kind: String, run: String, support: Int32,
                                          siblings: [[String: Any]], publications: [[String: Any]]) throws -> PublicationAssessment {
            let names = Set(try HandoverStore.entries(directory, maximum: 1024))
            let planned = Set(files.map { $0["name"] as! String })
            guard names.isSubset(of: planned), !active || names == planned else { throw Failure.invalid("retention-remount-names") }
            var changed = [String: [String: Any]](), sizes = [String: Int]()
            var witnesses = [String: [String: Any]](), anchorPlans = [String: [String: Any]]()
            for file in files {
                let attributes = file["attributes"] as! [String: Any], name = file["name"] as! String
                guard HandoverStore.numeric(attributes["dev"]) == binding.previous else { throw Failure.invalid("retention-remount-source") }
                if names.contains(name) {
                    changed[name] = try changedFile(directory, name: name, expected: attributes, binding: binding)
                    sizes[name] = HandoverStore.integer(attributes["bytes"])!
                    if name == "session.json" || name.hasPrefix("export-") || name.hasSuffix("-published.json") {
                        var live = changed[name] ?? attributes
                        live["dev"] = binding.current
                        witnesses[name] = live
                        anchorPlans[name] = attributes
                    }
                }
            }
            func anchorChanged(_ name: String) throws -> Bool {
                if changed[name] != nil { return true }
                guard let plan = anchorPlans[name] else { throw Failure.invalid("retention-publication-witness") }
                return try changedFile(directory, name: name, expected: plan, binding: binding) != nil
            }
            let direct = try directAnchor(directory, names: names, run: run, publications: publications,
                                          witnesses: witnesses, active: active, changed: anchorChanged)
            var result = PublicationAssessment(anchor: direct.anchor)
            var manifest = direct.manifest
            if result.anchor == nil, kind == "NGG2Cycles", names.contains("session.json") {
                do {
                    manifest = try sessionManifest(directory, run: run, support: support, siblings: siblings, publications: publications,
                                                   expected: witnesses["session.json"], allowTimeChange: active)
                } catch Failure.invalid("retention-session-witness") {
                    guard !active, try anchorChanged("session.json") else { throw Failure.invalid("retention-publication-witness") }
                }
                if manifest != nil { result.anchor = "session.json" }
            }
            guard let anchor = result.anchor else {
                guard !active else { throw Failure.invalid("retention-publication-anchor-missing") }
                result.held = names
                result.heldBytes = sizes.values.reduce(0, +)
                return result
            }
            if direct.damaged {
                // A mismatched changed publication is never deletion authority.
                // The active side still required its own independent anchor above.
                result.held = names
                result.heldBytes = sizes.values.reduce(0, +)
                return result
            }
            if active || changed.isEmpty { return result }
            let contents = manifest.map(PublishedContents.init)
            for (name, witness) in changed {
                var authenticated = name == anchor || name == direct.manifestName
                if !authenticated, let contents { authenticated = try contents.matches(directory, name: name, actual: witness, run: run) }
                if authenticated {
                    guard HandoverStore.equal(try namedAttributes(directory, name: name, directory: false), witness) else {
                        throw Failure.invalid("retention-remount-file-changed")
                    }
                    result.verified[name] = witness
                } else {
                    result.held.insert(name)
                }
            }
            if !result.held.isEmpty {
                // Preserve the evidence across an interruption between selective
                // unlinks and the durable move into the retained namespace.
                result.held.insert(anchor)
                if let name = direct.manifestName { result.held.insert(name) }
                result.heldBytes = result.held.reduce(0) { $0 + sizes[$1]! }
            } else if let name = direct.manifestName {
                result.anchor = name
            }
            return result
        }
        private static func checkDirectoryName(_ parent: Int32, name: String, expected: [String: Any], binding: DeviceBinding) throws {
            let actual = try namedAttributes(parent, name: name, directory: true)
            var live = expected
            live["dev"] = binding.current
            guard attributeDifferenceCode(actual, live, file: false) == "00" else { throw Failure.invalid("retention-remount-directory") }
        }
        // An accepted legacy transaction can have already unlinked its last
        // publication witness. Keep those quarantined survivors intact. An
        // empty directory acts as an atomic intent marker: its name binds the
        // plan, owner, exact surviving names and byte count without a temp file.
        private func preserveResidual(support: Int32, quarantine: Int32, id: String, planHash: String,
                                      expected: [String: Any], files: [[String: Any]], activePresent: Bool,
                                      create: Bool, requestedBytes: Int? = nil) throws -> Int? {
            guard let held = try HandoverStore.directory(support, "NGG2RetentionHeld", create: create) else { return nil }
            defer { close(held) }
            guard let op = try HandoverStore.directory(held, operation, create: create) else { return nil }
            defer { close(op) }
            guard let slot = try HandoverStore.directory(op, id, create: create) else { return nil }
            defer { close(slot) }
            let entries = Set(try HandoverStore.entries(slot, maximum: 2))
            if entries.isEmpty && !create { return nil } // cut between mkdir and intent
            guard !activePresent else { throw Failure.invalid("retention-held-conflict") }
            let pending = try HandoverStore.directory(quarantine, id)
            defer { if let pending { close(pending) } }
            let saved = try HandoverStore.directory(slot, "payload")
            defer { if let saved { close(saved) } }
            guard (pending == nil) != (saved == nil), let directory = pending ?? saved,
                  let oldDevice = HandoverStore.numeric(expected["dev"]),
                  let device = HandoverStore.numeric(try HandoverStore.witness(support)["dev"]) else {
                throw Failure.invalid("retention-held-conflict")
            }
            for parent in [held, op, slot, quarantine] {
                guard HandoverStore.numeric(try HandoverStore.witness(parent)["dev"]) == device else {
                    throw Failure.invalid("retention-held-device")
                }
            }
            let witness = try HandoverStore.witness(directory)
            guard HandoverStore.numeric(witness["dev"]) == device,
                  HandoverStore.numeric(witness["ino"]) == HandoverStore.numeric(expected["ino"]),
                  HandoverStore.numeric(witness["mode"]) == HandoverStore.numeric(expected["mode"]) else {
                throw Failure.invalid("retention-held-directory")
            }
            let planned = Dictionary(uniqueKeysWithValues: files.map { ($0["name"] as! String, $0["attributes"] as! [String: Any]) })
            let binding = DeviceBinding(previous: oldDevice, current: device)
            func survivingFiles() throws -> (names: [String], bytes: Int, timeChanged: Bool) {
                let names = try HandoverStore.entries(directory, maximum: 1024)
                guard !names.isEmpty else { throw Failure.invalid("retention-held-empty") }
                var bytes = 0, timeChanged = false
                for name in names {
                    guard let recorded = planned[name],
                          let size = HandoverStore.integer(recorded["bytes"], maximum: UInt64(CampaignQuota.slotBytes)) else {
                        throw Failure.invalid("retention-held-entry")
                    }
                    if try Self.changedFile(directory, name: name, expected: recorded, binding: binding) != nil { timeChanged = true }
                    bytes += size
                }
                return (names, bytes, timeChanged)
            }
            let observed = try survivingFiles(), names = observed.names, bytes = observed.bytes
            let claim: [String: Any] = ["schema": "ngg2-retention-held-v1", "operation_id": operation,
                "owner_sha256": ownerHash, "source_id": id, "plan_sha256": planHash,
                "surviving_names": names, "retained_bytes": bytes]
            let markerName = "hold-" + String(bytes) + "-" + NG2CycleSpool.sha(try NG2CycleSpool.canonical(claim))
            let existing: Set<String> = saved == nil ? [markerName] : [markerName, "payload"]
            let newIntent = entries.isEmpty && create && pending != nil && (binding.remounted || observed.timeChanged)
            guard (entries == existing || newIntent), requestedBytes.map({ $0 == bytes }) ?? true,
                  let marker = try HandoverStore.directory(slot, markerName, create: newIntent) else {
                throw Failure.invalid("retention-held-marker")
            }
            defer { close(marker) }
            guard try HandoverStore.entries(marker, maximum: 0).isEmpty,
                  HandoverStore.numeric(try HandoverStore.witness(marker)["dev"]) == device,
                  fsync(marker) == 0, fsync(slot) == 0, fsync(op) == 0, fsync(held) == 0, fsync(support) == 0 else {
                throw Failure.invalid("retention-held-marker")
            }
            if pending != nil {
                try HandoverStore.point("retention_after_hold_intent_sync")
                let source = try Self.namedAttributes(quarantine, name: id, directory: true)
                guard HandoverStore.numeric(source["dev"]) == device, HandoverStore.numeric(source["ino"]) == HandoverStore.numeric(witness["ino"]),
                      HandoverStore.numeric(source["mode"]) == HandoverStore.numeric(witness["mode"]) else {
                    throw Failure.invalid("retention-held-directory")
                }
                try HandoverStore.renameExclusive(quarantine, id, slot, "payload")
                try HandoverStore.point("retention_after_hold_rename")
                // A concurrent change to the directory contents must not produce a
                // completed receipt for an outdated set or byte count.
                let moved = try survivingFiles()
                guard moved.names == names, moved.bytes == bytes else { throw Failure.invalid("retention-held-marker") }
            }
            let destination = try Self.namedAttributes(slot, name: "payload", directory: true)
            guard HandoverStore.numeric(destination["dev"]) == device,
                  HandoverStore.numeric(destination["ino"]) == HandoverStore.numeric(witness["ino"]),
                  HandoverStore.numeric(destination["mode"]) == HandoverStore.numeric(witness["mode"]),
                  fsync(quarantine) == 0, fsync(slot) == 0 else { throw Failure.invalid("retention-held-sync") }
            return bytes
        }
        func heldBytes(support: Int32, quarantine: Int32, id: String, planHash: String, expected: [String: Any],
                       files: [[String: Any]], activePresent: Bool) throws -> Int? {
            try preserveResidual(support: support, quarantine: quarantine, id: id, planHash: planHash,
                expected: expected, files: files, activePresent: activePresent, create: false)
        }
        func holdResidual(support: Int32, quarantine: Int32, id: String, planHash: String, expected: [String: Any],
                          files: [[String: Any]], bytes: Int?) throws -> Int {
            guard let saved = try preserveResidual(support: support, quarantine: quarantine, id: id, planHash: planHash,
                expected: expected, files: files, activePresent: false, create: true, requestedBytes: bytes) else {
                throw Failure.invalid("retention-held-missing")
            }
            return saved
        }
        static func attributes(_ fd: Int32) throws -> [String: Any] {
            var result = try HandoverStore.witness(fd), value = stat()
            guard fstat(fd, &value) == 0, value.st_uid == getuid(), value.st_nlink >= 1 else { throw Failure.invalid("retention-attributes") }
            result["uid"] = UInt64(value.st_uid); result["nlink"] = UInt64(value.st_nlink)
            return result
        }
        static func validAttributes(_ value: [String: Any], file: Bool) -> Bool {
            var original = value; original.removeValue(forKey: "uid"); original.removeValue(forKey: "nlink")
            return Set(value.keys) == ["dev", "ino", "mode", "bytes", "ctime_s", "ctime_ns", "uid", "nlink"]
                && HandoverStore.validAttributes(original) && HandoverStore.numeric(value["uid"]) == UInt64(getuid())
                && (file ? HandoverStore.numeric(value["nlink"]) == 1 : (HandoverStore.numeric(value["nlink"]) ?? 0) >= 1)
        }
        static func namedAttributes(_ parent: Int32, name: String, directory: Bool) throws -> [String: Any] {
            var value = stat()
            guard fstatat(parent, name, &value, AT_SYMLINK_NOFOLLOW) == 0, value.st_uid == getuid(),
                  value.st_mode & 0o077 == 0, value.st_size >= 0,
                  (directory ? NG2CycleSpool.directory(value) : (NG2CycleSpool.regular(value) && value.st_nlink == 1)) else {
                throw Failure.invalid("retention-entry")
            }
            let fd = openat(parent, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC | (directory ? O_DIRECTORY : 0))
            guard fd >= 0 else { throw Failure.io("retention-entry-open") }; defer { close(fd) }
            let result = try attributes(fd)
            guard HandoverStore.numeric(result["dev"]) == UInt64(value.st_dev), HandoverStore.numeric(result["ino"]) == UInt64(value.st_ino),
                  validAttributes(result, file: !directory) else { throw Failure.invalid("retention-entry-race") }
            return result
        }
        func descriptor(kind: String, name: String) throws -> [String: Any] {
            let support = try HandoverStore.support(root); defer { close(support) }
            guard HandoverStore.validDirectoryName(name, root: kind), let pair = try HandoverStore.directory(support, kind) else { throw Failure.invalid("retention-directory") }
            defer { close(pair) }
            let attributes = try Self.namedAttributes(pair, name: name, directory: true)
            let directory = try HandoverStore.directory(pair, name)!; defer { close(directory) }
            var files: [[String: Any]] = [], total = 0, raw = 0, png = 0, metadata = 0, trace = 0
            for name in try HandoverStore.entries(directory, maximum: 1024) {
                guard NG2CycleSpool.validArtifactName(name), !name.hasPrefix(".part-"), name != ".publication-pending" else { throw Failure.invalid("retention-unknown") }
                let attributes = try Self.namedAttributes(directory, name: name, directory: false)
                guard let count = HandoverStore.integer(attributes["bytes"], maximum: UInt64(NG2CycleSpool.maximumExportTemporaryBytes)) else { throw Failure.invalid("retention-file-size") }
                total += count
                if name.hasSuffix(".rgba") { raw += count } else if name.hasSuffix(".png") { png += count }
                else if NG2CycleSpool.traceRecordName(name) { trace += count } else { metadata += count }
                files.append(["name": name, "attributes": attributes])
            }
            guard raw <= NG2CycleSpool.maximumRawBytes, png <= NG2CycleSpool.maximumPNGBytes, metadata <= NG2CycleSpool.maximumMetadataBytes,
                  trace <= NG2CycleSpool.maximumTraceBytes,
                  total <= CampaignQuota.slotBytes else { throw Failure.limit("retention-directory-bytes") }
            return ["schema": "ngg2-retention-directory-v1", "root": kind, "directory": name, "attributes": attributes,
                    "files": files, "byte_count": total]
        }
        static func validateDescriptor(_ value: [String: Any], kind: String, name: String) throws {
            guard Set(value.keys) == ["schema", "root", "directory", "attributes", "files", "byte_count"],
                  value["schema"] as? String == "ngg2-retention-directory-v1", value["root"] as? String == kind,
                  value["directory"] as? String == name, HandoverStore.validDirectoryName(name, root: kind),
                  let attributes = value["attributes"] as? [String: Any], validAttributes(attributes, file: false),
                  let files = value["files"] as? [[String: Any]], files.count <= 1024 else { throw Failure.invalid("retention-plan") }
            var names = Set<String>(), total = 0
            for row in files {
                guard Set(row.keys) == ["name", "attributes"], let name = row["name"] as? String,
                      NG2CycleSpool.validArtifactName(name), !name.hasPrefix(".part-"), name != ".publication-pending", names.insert(name).inserted,
                      let attributes = row["attributes"] as? [String: Any], validAttributes(attributes, file: true),
                      let bytes = HandoverStore.integer(attributes["bytes"], maximum: UInt64(NG2CycleSpool.maximumExportTemporaryBytes)) else { throw Failure.invalid("retention-plan") }
                total += bytes
            }
            guard HandoverStore.integer(value["byte_count"], maximum: UInt64(CampaignQuota.slotBytes)) == total else { throw Failure.invalid("retention-plan") }
        }
        func metadataSpool(id: String, kind: String = "NGG2Cycles", name: String? = nil) throws -> NG2CycleSpool {
            let value = try NG2CycleSpool(rootURL: root, runID: id, owner: "retention-metadata", recover: true,
                verifyRasters: false, rootName: kind, directoryName: name, attachCampaignRecovery: false)
            guard !value.diagnosticInterrupted, !value.incompleteEntries,
                  let bytes = try value.sessionBytes(), let header = NG2CycleSpool.validSessionHeader(bytes, runID: id),
                  header["owner_sha256"] as? String == value.originalOwnerSHA256 else { throw Failure.invalid("retention-unknown") }
            return value
        }
        static func manifestValid(_ bytes: Data, runID: String, exportID: String, profile: String) -> Bool {
            guard let value = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
                  Set(value.keys) == ["schema", "run_id", "profile", "export_id", "complete", "interrupted", "terminal", "workers_drained",
                    "input_state", "native_inflight", "ui_frozen", "images", "records", "diagnostics", "total_bytes", "chunk_bytes"],
                  (try? NG2CycleSpool.canonical(value)) == bytes,
                  value["schema"] as? String == "ngg2-cycle-manifest-v1", value["run_id"] as? String == runID,
                  value["export_id"] as? String == exportID, value["profile"] as? String == profile,
                  NG2CycleSpool.strictBool(value["complete"]) != nil, NG2CycleSpool.strictBool(value["interrupted"]) != nil,
                  NG2CycleSpool.strictBool(value["terminal"]) == true, NG2CycleSpool.strictBool(value["workers_drained"]) == true,
                  NG2CycleSpool.strictBool(value["native_inflight"]) == false, NG2CycleSpool.strictBool(value["ui_frozen"]) != nil,
                  HandoverStore.integer(value["input_state"], maximum: 4) != nil,
                  HandoverStore.integer(value["total_bytes"], maximum: UInt64(CampaignQuota.slotBytes)) != nil,
                  HandoverStore.integer(value["chunk_bytes"], maximum: 65536) == 65536,
                  let images = value["images"] as? [[String: Any]], images.count <= NG2CycleSpool.maximumFrames,
                  let records = value["records"] as? [[String: Any]], records.count <= 558,
                  let diagnostics = value["diagnostics"] as? [[String: Any]], diagnostics.count <= 1024 else { return false }
            var captureIDs = Set<UInt64>(), sequences = Set<UInt64>(), total = 0
            for image in images {
                guard Set(image.keys) == ["name", "capture_id", "bytes", "sha256", "raw_sha256", "width", "height"],
                      let id = HandoverStore.numeric(image["capture_id"]), id > 0, id < UInt64(Int64.max), captureIDs.insert(id).inserted,
                      image["name"] as? String == String(format: "capture-%06llu.png", id),
                      let count = HandoverStore.integer(image["bytes"], maximum: UInt64(NG2CycleSpool.maximumExportTemporaryBytes)), count > 0,
                      ["sha256", "raw_sha256"].allSatisfy({ (image[$0] as? String).map { NG2CycleSpool.isHex($0, count: 64) } ?? false }),
                      HandoverStore.integer(image["width"], maximum: 896) == 896, HandoverStore.integer(image["height"], maximum: 414) == 414 else { return false }
                total += count
            }
            for record in records {
                guard Set(record.keys) == ["sequence", "kind", "cycle", "bytes", "sha256"],
                      let sequence = HandoverStore.numeric(record["sequence"]), sequence <= 557, sequences.insert(sequence).inserted,
                      let kind = record["kind"] as? String, NG2CycleSpool.validKind(kind), HandoverStore.numeric(record["cycle"]) != nil,
                      let count = HandoverStore.integer(record["bytes"], maximum: UInt64(NG2CycleSpool.maximumMetadataBytes)), count > 0,
                      let hash = record["sha256"] as? String, NG2CycleSpool.isHex(hash, count: 64) else { return false }
                total += count
            }
            return HandoverStore.integer(value["total_bytes"], maximum: UInt64(CampaignQuota.slotBytes)) == total
        }
        func metadataSnapshot(_ source: NG2CycleSpool) throws -> (String, [[String: Any]]) {
            var rows: [[String: Any]] = []
            for artifact in try source.artifactEntries(hashes: false) {
                let digest: String
                if artifact.name.hasSuffix(".rgba") {
                    guard let frame = source.registered.values.first(where: { source.frameName($0.captureID, suffix: "rgba") == artifact.name }) else { throw Failure.invalid("retention-snapshot") }
                    digest = frame.rawSHA256
                } else if artifact.name.hasSuffix(".png") {
                    guard let png = source.registeredPNGs.values.first(where: { source.pngName($0.captureID, suffix: "png") == artifact.name }) else { throw Failure.invalid("retention-snapshot") }
                    digest = png.sha256
                } else {
                    guard !artifact.name.hasPrefix(".part-"), artifact.name != ".publication-pending" else { throw Failure.invalid("retention-unknown") }
                    digest = NG2CycleSpool.sha(try source.read(artifact.name, maximum: NG2CycleSpool.maximumMetadataBytes))
                }
                rows.append(NG2CycleSpool.artifactValue(ArtifactRef(id: artifact.id, name: artifact.name, role: artifact.kind, bytes: artifact.bytes, sha256: digest)))
            }
            let value: [String: Any] = ["run_id": source.runID, "original_owner_sha256": source.originalOwnerSHA256 as Any? ?? NSNull(), "artifacts": rows]
            return (NG2CycleSpool.sha(try NG2CycleSpool.canonical(value)), rows)
        }
        func publications(_ source: NG2CycleSpool, siblings: [String], descriptors: inout [String: String]) throws -> [[String: Any]] {
            let profile = source.nativeProfile ?? "normal-1-1-cycle-v1"
            guard ["normal-1-1-cycle-v1", "normal-1-1-irregular-v1"].contains(profile) else { throw Failure.invalid("retention-profile") }
            func validManifest(_ spool: NG2CycleSpool, _ manifest: ManifestRef) throws -> Bool {
                let bytes = try spool.readExportManifest(manifest)
                // Export.build always places the immutable original session at
                // record zero, including when the manifest lives in a sibling.
                guard let session = try source.sessionBytes(),
                      let object = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
                      let records = object["records"] as? [[String: Any]],
                      let row = records.first(where: { NG2CycleSpool.unsigned($0["sequence"]) == 0 }),
                      row["kind"] as? String == "session",
                      HandoverStore.integer(row["bytes"], maximum: UInt64(NG2CycleSpool.maximumMetadataBytes)) == session.count,
                      row["sha256"] as? String == NG2CycleSpool.sha(session) else { return false }
                return Self.manifestValid(bytes, runID: source.runID, exportID: manifest.exportID, profile: profile)
            }
            var receipts: [RecordRef] = [], manifests: [(String, ManifestRef)] = []
            if let manifest = source.manifestRef {
                guard try validManifest(source, manifest) else { throw Failure.invalid("retention-manifest") }
                manifests.append((source.directoryName, manifest))
            }
            if let receipt = source.recordList.last, receipt.kind == "published" {
                guard NG2CycleSpool.validReceipt(receipt.payload) else { throw Failure.invalid("retention-publication") }
                receipts.append(receipt)
            }
            if !siblings.isEmpty {
                let (snapshot, artifacts) = try metadataSnapshot(source)
                for name in siblings {
                    let collected = try NG2CycleSpool.releasingTemporaries { () throws -> Bool in
                    let before = NG2CycleSpool.sha(try NG2CycleSpool.canonical(descriptor(kind: "NGG2RecoveryExports", name: name)))
                    let ledger = try metadataSpool(id: source.runID, kind: "NGG2RecoveryExports", name: name)
                    guard let first = ledger.recordList.first, first.kind == "recovery_source",
                          Set(first.payload.keys) == ["snapshot_sha256", "original_owner_sha256", "interrupted", "input_authority", "artifacts"],
                          first.payload["snapshot_sha256"] as? String == snapshot,
                          NG2CycleSpool.strictBool(first.payload["input_authority"]) == false,
                          NG2CycleSpool.strictBool(first.payload["interrupted"]) != nil,
                          HandoverStore.equal(["owner": first.payload["original_owner_sha256"] ?? NSNull()], ["owner": source.originalOwnerSHA256 as Any? ?? NSNull()]),
                          let listed = first.payload["artifacts"] as? [[String: Any]],
                          HandoverStore.equal(["rows": listed], ["rows": artifacts]) else { throw Failure.invalid("retention-recovery-binding") }
                    let after = NG2CycleSpool.sha(try NG2CycleSpool.canonical(descriptor(kind: "NGG2RecoveryExports", name: name)))
                    guard before == after else { throw Failure.invalid("retention-changed") }
                    descriptors["NGG2RecoveryExports/" + name] = before
                    if let manifest = ledger.manifestRef {
                        guard try validManifest(ledger, manifest) else { throw Failure.invalid("retention-manifest") }
                        manifests.append((name, manifest))
                    }
                    if let receipt = ledger.recordList.last, receipt.kind == "published" {
                        guard NG2CycleSpool.validReceipt(receipt.payload) else { throw Failure.invalid("retention-publication") }
                        receipts.append(receipt)
                    } else if ledger.manifestRef == nil { return false }
                    return true
                    }
                    if !collected { return [] }
                }
            }
            // A manifest-only recovery sibling is collected only when a checked
            // receipt in the same immutable-source scope binds its exact bytes.
            for (_, manifest) in manifests {
                guard receipts.contains(where: { $0.payload["export_id"] as? String == manifest.exportID && $0.payload["manifest_sha256"] as? String == manifest.sha256 }) else { return [] }
            }
            for receipt in receipts {
                try NG2CycleSpool.releasingTemporaries {
                guard let manifest = manifests.first(where: { $0.1.exportID == receipt.payload["export_id"] as? String && $0.1.sha256 == receipt.payload["manifest_sha256"] as? String }) else { throw Failure.invalid("retention-publication") }
                let bytes: Data
                if manifest.0 == source.directoryName { bytes = try source.readExportManifest(manifest.1) }
                else { bytes = try source.readRecoveryManifest(manifest.1, directory: manifest.0) }
                guard Self.manifestValid(bytes, runID: source.runID, exportID: manifest.1.exportID, profile: profile) else { throw Failure.invalid("retention-manifest") }
                }
            }
            guard receipts.count <= 129 else { throw Failure.limit("retention-publications") }
            var result: [[String: Any]] = []
            for receipt in receipts {
                let value: [String: Any] = ["profile": profile, "payload": ["accepted": true, "export_id": receipt.payload["export_id"]!,
                    "manifest_sha256": receipt.payload["manifest_sha256"]!, "archive_sha256": receipt.payload["archive_sha256"]!, "receipt_sha256": receipt.sha256]]
                if !result.contains(where: { HandoverStore.equal($0, value) }) { result.append(value) }
            }
            return result
        }
        struct Source {
            let id: String
            var scope: String
            var predecessor: String?
            var reserved: [String] = []
            var publication: [String: Any]?
            var history: [[String: Any]] = []
            var descriptors: [String: String] = [:]
            var unknown = false
        }
        func scan(deadline: UInt64, cancelled: () -> Bool, stage: Int32) throws -> ([String: Any], [[String: Any]], [[String: Any]], [String: [String]]) {
            let cycles = try NG2CycleSpool.namespaceIDs(rootURL: root).sorted()
            let recoveries = try NG2CycleSpool.namespaceIDs(rootURL: root, rootName: "NGG2RecoveryExports").sorted()
            var sources: [String: Source] = [:]
            for id in cycles {
                try check(deadline, cancelled)
                var summary = Source(id: id, scope: id)
                do {
                    let initial = summary
                    summary = try NG2CycleSpool.releasingTemporaries { () throws -> Source in
                    var summary = initial
                    let before = NG2CycleSpool.sha(try NG2CycleSpool.canonical(descriptor(kind: "NGG2Cycles", name: id)))
                    let spool = try metadataSpool(id: id)
                    if let provenance = spool.continuousProvenance, let identity = NG2CycleSpool.continuousIdentity(provenance) {
                        summary.scope = identity.root; summary.predecessor = identity.predecessor
                    }
                    for record in spool.recordList where record.kind == "continuation_reservation" {
                        guard let token = NG2CycleSpool.reservationValue(record.payload), token.rootID == summary.scope,
                              token.predecessorID == id else { throw Failure.invalid("retention-reservation") }
                        summary.reserved.append(token.runID)
                    }
                    let siblings = recoveries.filter { $0.hasPrefix(id + "-") }
                    summary.history = try publications(spool, siblings: siblings, descriptors: &summary.descriptors)
                    summary.publication = summary.history.first
                    let after = NG2CycleSpool.sha(try NG2CycleSpool.canonical(descriptor(kind: "NGG2Cycles", name: id)))
                    guard before == after else { throw Failure.invalid("retention-changed") }
                    summary.descriptors["NGG2Cycles/" + id] = before
                    return summary
                    }
                } catch { summary.unknown = true }
                sources[id] = summary
            }
            if let keep {
                guard sources.values.contains(where: { !$0.unknown && ($0.id == keep || $0.scope == keep || $0.reserved.contains(keep)) }) else {
                    throw Failure.invalid("retention-conflict")
                }
            }
            var protectedScopes = Set<String>(), unknownScopes = Set<String>()
            for source in sources.values {
                if source.unknown { unknownScopes.insert(source.scope) }
                if source.publication == nil { protectedScopes.insert(source.scope) }
                if source.id == keep || source.scope == keep || keep.map({ source.reserved.contains($0) }) == true { protectedScopes.insert(source.scope) }
                for related in ([source.scope] + [source.predecessor].compactMap { $0 } + source.reserved) {
                    if let other = sources[related], other.scope != source.scope || other.unknown { unknownScopes.insert(source.scope) }
                    if sources[related] == nil, recoveries.contains(where: { $0.hasPrefix(related + "-") }) { unknownScopes.insert(source.scope) }
                }
            }
            // If keep names a child, its validated root protects every peer.
            if let keep, let source = sources[keep] { protectedScopes.insert(source.scope) }
            protectedScopes.formUnion(unknownScopes)
            var status = empty("running", phase: "commit", reason: "none")
            let orphans = Set(recoveries.map { String($0.prefix(32)) }).subtracting(Set(cycles))
            status["preserved_runs"] = orphans.count; status["preserved_unknown"] = orphans.count
            var directories: [[String: Any]] = [], identities: [[String: Any]] = [], consumed = Set<String>(), planBytes = 0
            let candidates = cycles.filter { sources[$0]!.publication != nil && !protectedScopes.contains(sources[$0]!.scope) }
            let candidateSet = Set(candidates)
            for id in cycles where !candidateSet.contains(id) {
                status["preserved_runs"] = (status["preserved_runs"] as! Int) + 1
                if sources[id]!.unknown { status["preserved_unknown"] = (status["preserved_unknown"] as! Int) + 1 }
                else if sources[id]!.publication == nil { status["preserved_unpublished"] = (status["preserved_unpublished"] as! Int) + 1 }
            }
            for id in candidates {
                try check(deadline, cancelled)
                let source = sources[id]!
                if consumed.insert(id).inserted { identities.append(["run_id": id, "publication": source.publication!, "publication_history": source.history]) }
                for reserved in source.reserved where sources[reserved] == nil && consumed.insert(reserved).inserted {
                    identities.append(["run_id": reserved, "publication": NSNull(), "publication_history": []])
                }
                let pairs = [("NGG2Cycles", id)] + recoveries.filter { $0.hasPrefix(id + "-") }.map { ("NGG2RecoveryExports", $0) }
                for (kind, name) in pairs {
                    try NG2CycleSpool.releasingTemporaries {
                    let descriptor = try self.descriptor(kind: kind, name: name)
                    let bytes = try NG2CycleSpool.canonical(descriptor)
                    guard NG2CycleSpool.sha(bytes) == source.descriptors[kind + "/" + name] else { throw Failure.invalid("retention-changed") }
                    guard bytes.count <= Self.maximumDirectoryPlan, planBytes <= Self.maximumPlan - bytes.count else { throw Failure.limit("retention-plan") }
                    planBytes += bytes.count
                    let sourceID = NG2CycleSpool.sha(Data((kind + "/" + name).utf8))
                    try HandoverStore.atomic(descriptor, at: stage, name: sourceID + ".json")
                    try HandoverStore.point("retention_after_plan_sync")
                    directories.append(["root": kind, "directory": name, "source_id": sourceID, "plan_sha256": NG2CycleSpool.sha(bytes)])
                    status["retired_directories"] = (status["retired_directories"] as! Int) + 1
                    status["retired_bytes"] = (status["retired_bytes"] as! Int) + (descriptor["byte_count"] as! Int)
                    }
                }
            }
            guard identities.count <= 256, directories.count <= 256 else { throw Failure.limit("retention-plan") }
            status["retired_runs"] = candidates.count
            return (status, directories, identities, ["NGG2Cycles": cycles, "NGG2RecoveryExports": recoveries])
        }
        func removeStage(_ base: Int32, operationID: String? = nil) throws {
            let operation = operationID ?? self.operation
            guard NG2CycleSpool.isHex(operation, count: 32) else { throw Failure.invalid("retention-stage") }
            guard let stage = try HandoverStore.directory(base, operation) else { return }; defer { close(stage) }
            for name in try HandoverStore.entries(stage, maximum: 514) {
                let temporary = name.hasPrefix(".tmp-") && UUID(uuidString: String(name.dropFirst(5))) != nil
                let identity = name.hasPrefix("done-") ? String(name.dropFirst(5).dropLast(5)) : String(name.dropLast(5))
                guard temporary || (name.hasSuffix(".json") && NG2CycleSpool.isHex(identity, count: 64)) else { throw Failure.invalid("retention-stage") }
                _ = try Self.namedAttributes(stage, name: name, directory: false)
                guard unlinkat(stage, name, 0) == 0 else { throw Failure.io("retention-stage-unlink") }
            }
            guard fsync(stage) == 0, unlinkat(base, operation, AT_REMOVEDIR) == 0, fsync(base) == 0 else { throw Failure.io("retention-stage-sync") }
        }
        func clearActive(_ base: Int32, operationID: String) throws {
            guard let active = try HandoverStore.object(base, "active.json") else { return }
            guard Set(active.keys) == ["schema", "operation_id"], active["schema"] as? String == "ngg2-retention-active-v1",
                  let prior = active["operation_id"] as? String, NG2CycleSpool.isHex(prior, count: 32) else { throw Failure.invalid("retention-active") }
            guard prior == operationID else { return }
            try removeStage(base, operationID: prior)
            guard unlinkat(base, "active.json", 0) == 0, fsync(base) == 0 else { throw Failure.io("retention-active-sync") }
        }
        func claimStage(_ base: Int32) throws {
            try Self.checkNoJournal(root: root)
            if let active = try HandoverStore.object(base, "active.json") {
                guard Set(active.keys) == ["schema", "operation_id"], active["schema"] as? String == "ngg2-retention-active-v1",
                      let prior = active["operation_id"] as? String, NG2CycleSpool.isHex(prior, count: 32) else { throw Failure.invalid("retention-active") }
                try clearActive(base, operationID: prior)
            }
            try HandoverStore.atomic(["schema": "ngg2-retention-active-v1", "operation_id": operation], at: base, name: "active.json")
            try HandoverStore.point("retention_after_active_sync")
        }
        func cleanupClosedStage() throws {
            // Accepted work, including another operation, is never cancelled.
            if let base = try self.base() {
                defer { close(base) }
                if try HandoverStore.object(base, "journal.json") != nil { return }
                try clearActive(base, operationID: operation)
            }
        }
        func cleanup(deadline: UInt64, cancelled: () -> Bool, progress: (([String: Any]) -> Void)?) throws -> [String: Any] {
            if let receipt = try receipt() {
                if let journal = try journal() { return try execute(journal, progress: progress) }
                try cleanupClosedStage()
                return receipt["status"] as! [String: Any]
            }
            if let journal = try journal() { return try execute(journal, progress: progress) }
            try Self.checkNoJournal(root: root)
            try assertOperationUnused()
            var status = empty("running", phase: "scan", reason: "none")
            do {
                try check(deadline, cancelled)
                try disarmLegacy()
                let base = try self.base(create: true)!; defer { close(base) }
                try claimStage(base)
                let stage = try HandoverStore.directory(base, operation, create: true)!; defer { close(stage) }
                progress?(status)
                let (planned, directories, identities, namespaces) = try scan(deadline: deadline, cancelled: cancelled, stage: stage)
                status = planned
                // Re-stat all planned entries at the acceptance boundary. No
                // raw file contents are read or hashed by this verification.
                for row in directories {
                    try NG2CycleSpool.releasingTemporaries {
                    try check(deadline, cancelled)
                    let id = row["source_id"] as! String
                    let old = try HandoverStore.object(stage, id + ".json", maximum: Self.maximumDirectoryPlan)!
                    guard HandoverStore.equal(old, try descriptor(kind: row["root"] as! String, name: row["directory"] as! String)) else { throw Failure.invalid("retention-changed") }
                    }
                }
                try check(deadline, cancelled)
                for kind in HandoverStore.pair {
                    guard try NG2CycleSpool.namespaceIDs(rootURL: root, rootName: kind).sorted() == namespaces[kind] else { throw Failure.invalid("retention-changed") }
                }
                try check(deadline, cancelled)
                let journal: [String: Any] = ["schema": "ngg2-retention-journal-v1", "operation_id": operation,
                    "owner_sha256": ownerHash, "keep_run_id": keep as Any? ?? NSNull(), "status": status,
                    "directories": directories, "identities": identities]
                try HandoverStore.atomic(journal, at: base, name: "journal.json")
                try HandoverStore.point("retention_after_intent_sync")
                return try execute(journal, progress: progress)
            } catch {
                if try journal() != nil { throw error }
                if case Failure.invalid(let code) = error, ["retention-owner-inactive", "retention-expired"].contains(code) {
                    let closed = empty("closed", phase: "none", reason: "not_accepted")
                    try saveReceipt(closed, ids: [])
                    try HandoverStore.point("retention_after_closed_sync")
                    try cleanupClosedStage()
                    return closed
                }
                status["state"] = "blocked"; status["phase"] = "none"
                switch error {
                case Failure.invalid(let code) where code == "retention-changed": status["reason"] = "changed"
                case Failure.invalid(let code) where code == "retention-owner-inactive" || code == "retention-expired": status["reason"] = "owner_inactive"
                case Failure.invalid(let code) where code == "retention-conflict" || code == "handover-conflict": status["reason"] = "conflict"
                default: status["state"] = "failed"; status["reason"] = "storage"
                }
                status["retired_runs"] = 0; status["retired_directories"] = 0; status["retired_bytes"] = 0
                try cleanupClosedStage()
                return status
            }
        }
        func resolve(deadline: UInt64, cancelled: () -> Bool, progress: (([String: Any]) -> Void)?) throws -> [String: Any] {
            if let receipt = try receipt() {
                if let journal = try journal() { return try execute(journal, progress: progress) }
                try cleanupClosedStage()
                return receipt["status"] as! [String: Any]
            }
            if let journal = try journal() { return try execute(journal, progress: progress) }
            try check(deadline, cancelled)
            try HandoverStore.checkNoJournal(root: root); try Self.checkNoJournal(root: root); try assertOperationUnused()
            let closed = empty("closed", phase: "none", reason: "not_accepted")
            try saveReceipt(closed, ids: [])
            try HandoverStore.point("retention_after_closed_sync")
            try cleanupClosedStage()
            return closed
        }
        private static func unlinkProvenFiles(_ directory: Int32, files: [[String: Any]],
                                              binding: DeviceBinding, proof: PublicationAssessment) throws {
            let anchor = proof.anchor
            let names = Set(files.map { $0["name"] as! String })
            guard Set(try HandoverStore.entries(directory, maximum: 1024)).isSubset(of: names) else { throw Failure.invalid("retention-extra-file") }
            var orderedFiles = files
            if let anchor, let index = orderedFiles.firstIndex(where: { $0["name"] as? String == anchor }) {
                let last = orderedFiles.remove(at: index)
                orderedFiles.append(last)
            }
            for file in orderedFiles {
                let fileName = file["name"] as! String
                if proof.held.contains(fileName) { continue }
                var info = stat()
                if fstatat(directory, fileName, &info, AT_SYMLINK_NOFOLLOW) != 0 && errno == ENOENT { continue }
                if fileName == anchor {
                    guard fsync(directory) == 0, try HandoverStore.entries(directory, maximum: 1024) == [fileName] else {
                        throw Failure.invalid("retention-remount-anchor-last")
                    }
                }
                try HandoverStore.point("retention_before_unlink")
                let observed = try Self.changedFile(directory, name: fileName, expected: file["attributes"] as! [String: Any], binding: binding)
                if let verified = proof.verified[fileName] {
                    guard let observed, HandoverStore.equal(verified, observed) else { throw Failure.invalid("retention-remount-file-changed") }
                } else if observed != nil { throw Failure.invalid("retention-remount-file-changed") }
                guard unlinkat(directory, fileName, 0) == 0 else { throw Failure.io("retention-unlink") }
                try HandoverStore.point("retention_after_unlink")
                if fileName == anchor { try HandoverStore.point("retention_after_remount_anchor_unlink") }
            }
        }
        func execute(_ journal: [String: Any], progress: (([String: Any]) -> Void)?) throws -> [String: Any] {
            guard Set(journal.keys) == ["schema", "operation_id", "owner_sha256", "keep_run_id", "status", "directories", "identities"],
                  journal["schema"] as? String == "ngg2-retention-journal-v1", journal["operation_id"] as? String == operation,
                  journal["owner_sha256"] as? String == ownerHash, Self.keepEqual(journal["keep_run_id"], keep),
                  var status = journal["status"] as? [String: Any], Self.validStatus(status, operation: operation, keep: keep),
                  status["state"] as? String == "running", status["phase"] as? String == "commit", status["reason"] as? String == "none",
                  let directories = journal["directories"] as? [[String: Any]], directories.count <= 256,
                  let identities = journal["identities"] as? [[String: Any]], identities.count <= 256 else { throw Failure.invalid("retention-journal") }
            let support = try HandoverStore.support(root); defer { close(support) }
            let base = try self.base(create: true)!; defer { close(base) }
            var actualIDs = Set<String>(), sourceIDs = Set<String>(), directoryNames = Set<String>()
            for row in directories {
                guard Set(row.keys) == ["root", "directory", "source_id", "plan_sha256"], let kind = row["root"] as? String,
                      let name = row["directory"] as? String, HandoverStore.validDirectoryName(name, root: kind),
                      let id = row["source_id"] as? String, id == NG2CycleSpool.sha(Data((kind + "/" + name).utf8)), sourceIDs.insert(id).inserted,
                      let hash = row["plan_sha256"] as? String, NG2CycleSpool.isHex(hash, count: 64), directoryNames.insert(kind + "/" + name).inserted else { throw Failure.invalid("retention-journal") }
                if kind == "NGG2Cycles" { actualIDs.insert(name) }
            }
            guard HandoverStore.integer(status["retired_runs"], maximum: 128) == actualIDs.count,
                  HandoverStore.integer(status["retired_directories"], maximum: 256) == directories.count else { throw Failure.invalid("retention-journal") }
            if let receipt = try self.receipt(), let completed = receipt["status"] as? [String: Any], completed["state"] as? String == "completed" {
                guard Set(receipt["retired_run_ids"] as! [String]) == actualIDs else { throw Failure.invalid("retention-receipt") }
                if let quarantine = try HandoverStore.directory(base, "quarantine") {
                    defer { close(quarantine) }
                    if let directory = try HandoverStore.directory(quarantine, operation) {
                        defer { close(directory) }
                        guard try HandoverStore.entries(directory, maximum: 256).isEmpty,
                              unlinkat(quarantine, operation, AT_REMOVEDIR) == 0, fsync(quarantine) == 0 else { throw Failure.invalid("retention-quarantine-not-empty") }
                    }
                }
                try clearActive(base, operationID: operation)
                guard unlinkat(base, "journal.json", 0) == 0, fsync(base) == 0 else { throw Failure.io("retention-journal-unlink") }
                return completed
            }
            guard let stage = try HandoverStore.directory(base, operation) else { throw Failure.invalid("retention-plan") }
            defer { close(stage) }
            var publicationsByRun = [String: [[String: Any]]]()
            var consumed = Set<String>()
            for identity in identities {
                guard Set(identity.keys) == ["run_id", "publication", "publication_history"], let id = identity["run_id"] as? String,
                      NG2CycleSpool.isHex(id, count: 32), consumed.insert(id).inserted,
                      let history = identity["publication_history"] as? [[String: Any]], history.count <= 129,
                      history.allSatisfy({ HandoverStore.validPublication($0) }),
                      (identity["publication"] is NSNull ? history.isEmpty : history.first.map { HandoverStore.equal($0, identity["publication"] as? [String: Any] ?? [:]) } == true),
                      HandoverStore.validPublication(identity["publication"]), !actualIDs.contains(id) || identity["publication"] is [String: Any] else { throw Failure.invalid("retention-identities") }
                publicationsByRun[id] = history
                let marker: [String: Any] = ["schema": "ngg2-retired-identity-v2", "run_id": id, "operation_id": operation,
                    "owner_sha256": ownerHash, "disposition": "published-log-retention", "publication": identity["publication"]!, "publication_history": identity["publication_history"]!]
                try HandoverStore.saveLookup(root: root, container: "NGG2Retired", id: id, value: marker)
            }
            guard actualIDs.isSubset(of: consumed) else { throw Failure.invalid("retention-identities") }
            try HandoverStore.point("retention_after_tombstones_sync")
            let quarantine = try HandoverStore.directory(base, "quarantine", create: true)!; defer { close(quarantine) }
            let operationDirectory = try HandoverStore.directory(quarantine, operation, create: true)!; defer { close(operationDirectory) }
            status["phase"] = "reclaim"; progress?(status)
            for row in directories {
                try NG2CycleSpool.releasingTemporaries {
                let kind = row["root"] as! String, name = row["directory"] as! String, id = row["source_id"] as! String
                let original = try HandoverStore.directory(support, kind)
                defer { if let original { close(original) } }
                let active = try original.flatMap { try HandoverStore.directory($0, name) }
                let retired = try HandoverStore.directory(operationDirectory, id)
                defer { if let active { close(active) }; if let retired { close(retired) } }
                guard active == nil || retired == nil else { throw Failure.invalid("retention-directory-conflict") }
                let plan: [String: Any]?
                plan = try HandoverStore.object(stage, id + ".json", maximum: Self.maximumDirectoryPlan)
                guard let plan, NG2CycleSpool.sha(try NG2CycleSpool.canonical(plan)) == row["plan_sha256"] as? String else { throw Failure.invalid("retention-plan") }
                try Self.validateDescriptor(plan, kind: kind, name: name)
                let expected = plan["attributes"] as! [String: Any], files = plan["files"] as! [[String: Any]]
                let planHash = row["plan_sha256"] as! String
                let run = String(name.prefix(32))
                guard let publications = publicationsByRun[run], !publications.isEmpty else { throw Failure.invalid("retention-identities") }
                let siblings = directories.filter { $0["root"] as? String == "NGG2RecoveryExports" && ($0["directory"] as! String).hasPrefix(run + "-") }
                let reclaimed: [String: Any] = ["schema": "ngg2-retention-reclaimed-v1", "source_id": id, "plan_sha256": planHash]
                func accountForHeld(_ bytes: Int) throws {
                    guard let previousBytes = HandoverStore.integer(status["retired_bytes"]), previousBytes >= bytes,
                          let previousDirs = HandoverStore.integer(status["retired_directories"]), previousDirs > 0 else {
                        throw Failure.invalid("retention-held-count")
                    }
                    status["retired_bytes"] = previousBytes - bytes
                    status["retired_directories"] = previousDirs - 1
                }
                // Retained remnants do not consume an active namespace slot. The
                // receipt includes only bytes reclaimed and directories removed.
                if let held = try heldBytes(support: support, quarantine: operationDirectory, id: id, planHash: planHash,
                                            expected: expected, files: files, activePresent: active != nil) {
                    try accountForHeld(held)
                    return
                }
                if let active, let original {
                    let binding = try Self.deviceBinding(active, expected: expected, parent: original, support: support, location: .active)
                    if binding.remounted {
                        _ = try Self.assessPublication(active, files: files, binding: binding, active: true, kind: kind,
                                                       run: run, support: support, siblings: siblings, publications: publications)
                    }
                    try Self.checkDirectoryName(original, name: name, expected: expected, binding: binding)
                    try HandoverStore.renameExclusive(original, name, operationDirectory, id)
                    try HandoverStore.point("retention_after_directory_rename")
                }
                guard let directory = try HandoverStore.directory(operationDirectory, id) else {
                    guard active == nil, let done = try HandoverStore.object(stage, "done-" + id + ".json"),
                          HandoverStore.equal(done, reclaimed) else { throw Failure.invalid("retention-directory-missing") }; return
                }
                defer { close(directory) }
                let binding = try Self.deviceBinding(directory, expected: expected, parent: operationDirectory, support: support, location: .quarantine)
                var proof = PublicationAssessment()
                var holdAllRemaining = false
                do {
                    if try binding.remounted || Self.hasChangedFileTime(directory, files: files) {
                        proof = try Self.assessPublication(directory, files: files, binding: binding, active: false, kind: kind,
                                                           run: run, support: support, siblings: siblings, publications: publications)
                    }
                    try Self.unlinkProvenFiles(directory, files: files, binding: binding, proof: proof)
                } catch Failure.invalid("retention-remount-file-changed") {
                    // Authority for a pending unlink expired. Stop here, including if a
                    // preceding unlink succeeded. The hold checks every surviving entry
                    // against the accepted plan and durably records its actual byte count.
                    holdAllRemaining = true
                }
                guard fsync(directory) == 0 else { throw Failure.io("retention-directory-sync") }
                if holdAllRemaining || !proof.held.isEmpty {
                    if !holdAllRemaining {
                        guard Set(try HandoverStore.entries(directory, maximum: 1024)) == proof.held else {
                            throw Failure.invalid("retention-remount-hold-set")
                        }
                    }
                    try Self.checkDirectoryName(operationDirectory, name: id, expected: expected, binding: binding)
                    let held = try holdResidual(support: support, quarantine: operationDirectory, id: id, planHash: planHash,
                                                expected: expected, files: files, bytes: holdAllRemaining ? nil : proof.heldBytes)
                    try accountForHeld(held)
                    return
                }
                try HandoverStore.atomic(reclaimed, at: stage, name: "done-" + id + ".json")
                try HandoverStore.point("retention_before_directory_unlink")
                try Self.checkDirectoryName(operationDirectory, name: id, expected: expected, binding: binding)
                guard unlinkat(operationDirectory, id, AT_REMOVEDIR) == 0, fsync(operationDirectory) == 0 else { throw Failure.io("retention-directory-unlink") }
                try HandoverStore.point("retention_after_directory_unlink")
                }
            }
            guard try HandoverStore.entries(operationDirectory, maximum: 256).isEmpty else { throw Failure.invalid("retention-quarantine-not-empty") }
            status["state"] = "completed"; status["phase"] = "done"
            try saveReceipt(status, ids: actualIDs.sorted())
            try HandoverStore.point("retention_after_completion_sync")
            guard unlinkat(quarantine, operation, AT_REMOVEDIR) == 0, fsync(quarantine) == 0 else { throw Failure.io("retention-quarantine-unlink") }
            try clearActive(base, operationID: operation)
            guard unlinkat(base, "journal.json", 0) == 0, fsync(base) == 0 else { throw Failure.io("retention-journal-unlink") }
            progress?(status); return status
        }
        static func reconcile(root: URL) throws {
            let support = try HandoverStore.support(root); defer { close(support) }
            guard let base = try HandoverStore.directory(support, "NGG2Retention") else { return }; defer { close(base) }
            guard let journal = try HandoverStore.object(base, "journal.json") else { return }
            guard let operation = journal["operation_id"] as? String, let owner = journal["owner_sha256"] as? String else { throw Failure.invalid("retention-journal") }
            let keep = journal["keep_run_id"] as? String
            guard keep != nil || journal["keep_run_id"] is NSNull else { throw Failure.invalid("retention-journal") }
            let store = try RetentionStore(root: root, operation: operation, ownerHash: owner, keep: keep)
            _ = try store.execute(journal, progress: nil)
        }
    }

    // A run-local reservation is never reconstructed from a recovery journal.
    struct IrregularReservation: Equatable {
        let id: String
        let episode, prefix, generation: UInt64
    }
    private struct IrregularBudget {
        let token: IrregularReservation
        var knownCaptureIDs: Set<UInt64>
        var futureRoles: Int
        var records: Set<String>
        let pinSlots: Int
        var rawSlots: Int { knownCaptureIDs.count + futureRoles }
        var metadata: Int { rawSlots * 4096 + records.count * 32768 }
    }
    private struct FinalBudget {
        var terminal = true, manifest = true, receipt = true
        var pngSlots: Int
        var metadata: Int {
            (terminal ? 512 * 1024 : 0) + pngSlots * 4096
                + (manifest ? 384 * 1024 : 0) + (receipt ? 8 * 1024 : 0)
        }
        var records: Int { (terminal ? 1 : 0) + (receipt ? 1 : 0) }
    }
    private static let irregularKinds: Set<String> = ["irregular_checkpoint", "irregular_continue_intent",
        "irregular_continue_outcome", "irregular_restart_intent", "irregular_restart_outcome"]
    struct FrameRef {
        let captureID: UInt64
        let rawSHA256: String
        let bytes: Int
        let metadataSHA256: String
    }
    struct RecordRef {
        let sequence: Int
        let kind: String
        let cycle: UInt64
        let sha256: String
        let previous: String?
        let payload: [String: Any]
    }
    struct PNGRef {
        let captureID: UInt64
        let sha256: String
        let bytes: Int
        let metadataSHA256: String
        let metadata: [String: Any]
    }
    struct ArtifactRef {
        let id: String
        let name: String
        let role: String
        let bytes: Int
        let sha256: String
        var kind: String { role }
        var authority: Bool { false }
    }
    struct ManifestRef {
        let exportID: String
        let sha256: String
        let bytes: Int
    }
    let runID: String
    private let supportURL: URL
    private let rootName: String
    private let directoryName: String
    private var ownerSHA256: String
    var storedOwnerSHA256: String { ownerSHA256 }
    var originalOwnerSHA256: String? { ownerSHA256.isEmpty ? nil : ownerSHA256 }
    private(set) var diagnosticInterrupted = false
    private(set) var snapshotSHA256: String?
    private var directoryFD: Int32 = -1
    private let gate = NSLock()
    private var writable: Bool
    private var damaged = false
    private var registered: [UInt64: FrameRef] = [:]
    private var recordList: [RecordRef] = []
    private var registeredPNGs: [UInt64: PNGRef] = [:]
    private var pngBytes = 0
    private var artifactList: [ArtifactRef] = []
    private var artifactMap: [String: ArtifactRef] = [:]
    private var manifestRef: ManifestRef?
    private var metadataBytes = 0
    private var traceBytes = 0
    private var incompleteEntries = false
    private var nativeProfile: String?
    private var irregularBudget: IrregularBudget?
    private var finalBudget: FinalBudget?
    private var lastReservedEpisode: UInt64 = 0
    private var campaignQuota: CampaignQuota?
    private var campaignReservation: Reservation?
    private var campaignAccountingBlocked = false
    private var continuousProvenance: [String: Any]?
    private var committedSessionSHA256: String?
    private var inheritedPNGSource:NG2CycleSpool?
    private var inheritedPNGs:[UInt64:PNGRef]=[:]
    private var inheritedRawSHA256:[UInt64:String]=[:]
    private var contentSealed = false
    private var continuationSealCredit = false
    var controlContentSealed: Bool { gate.lock(); defer { gate.unlock() }; return contentSealed }
    private var campaignWriter: String { rootName + "/" + directoryName }
    private var campaignUsage: CampaignUsage {
        CampaignUsage(raw: registered.count * Self.rasterBytes, metadata: metadataBytes, png: pngBytes, trace: traceBytes)
    }
    private var reservedRawSlots: Int { irregularBudget?.rawSlots ?? 0 }
    private var reservedMetadata: Int { (irregularBudget?.metadata ?? 0) + (finalBudget?.metadata ?? 0) + (continuationSealCredit ? 8 * 1024 : 0) }
    private var reservedRecords: Int { (irregularBudget?.records.count ?? 0) + (finalBudget?.records ?? 0) + (continuationSealCredit ? 1 : 0) }
    var readOnly: Bool { gate.lock(); defer { gate.unlock() }; return !writable || damaged }

    private init(rootURL: URL, runID: String, owner: String, recover: Bool, verifyRasters: Bool = true,
                 rootName: String = "NGG2Cycles", directoryName: String? = nil,
                 provenance: [String: Any] = [:], quota: CampaignQuota? = nil, reservation: Reservation? = nil,
                 exportQuota:CampaignQuota? = nil, attachCampaignRecovery:Bool = true,
                 recoveryScan:RecoveryScan? = nil) throws {
        guard Self.isHex(runID, count: 32), !owner.isEmpty, owner.utf8.count <= 4096 else {
            throw Failure.invalid("identity")
        }
        try Self.assertHandoverAdmission(rootURL: rootURL, id: runID)
        let checkedName = directoryName ?? runID
        guard rootName == "NGG2Cycles" || rootName == "NGG2RecoveryExports",
              checkedName == runID || (checkedName.hasPrefix(runID + "-")
                && checkedName.count == 65 && Self.isHex(String(checkedName.suffix(32)), count: 32)) else {
            throw Failure.invalid("directory-identity")
        }
        self.runID = runID
        supportURL = rootURL
        self.rootName = rootName
        self.directoryName = checkedName
        ownerSHA256 = Self.sha(Data(owner.utf8))
        writable = !recover
        nativeProfile = provenance["native_profile"] as? String
        campaignQuota = exportQuota
        if !recover && (quota != nil || reservation != nil || provenance["continuous_campaign"] != nil) {
            guard let quota, let reservation, reservation.runID == runID,
                  quota.rootURL.standardizedFileURL == rootURL.standardizedFileURL else { throw Failure.invalid("campaign-create") }
            try quota.begin(reservation, owner: owner, provenance: provenance)
            campaignQuota = quota; campaignReservation = reservation
            continuousProvenance = provenance; continuationSealCredit = true
        }
        let support = open(rootURL.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard support >= 0 else { throw Failure.io("support") }
        defer { close(support) }
        var supportStat = stat()
        guard fstat(support, &supportStat) == 0, Self.directory(supportStat), supportStat.st_uid == getuid() else {
            throw Failure.invalid("support")
        }
        if !recover {
            let created = mkdirat(support, rootName, 0o700)
            if created != 0 && errno != EEXIST { throw Failure.io("root-create") }
            if created == 0 && fsync(support) != 0 { throw Failure.io("support-sync") }
        }
        let root = openat(support, rootName, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard root >= 0 else { throw Failure.io("root") }
        defer { close(root) }
        try Self.validateDirectory(root)
        if !recover {
            guard mkdirat(root, self.directoryName, 0o700) == 0 else {
                if errno == EEXIST { throw Failure.collision }
                throw Failure.io("session-create")
            }
            guard fsync(root) == 0 else { throw Failure.io("root-sync") }
        }
        directoryFD = openat(root, self.directoryName, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard directoryFD >= 0 else { throw Failure.io("session") }
        do {
            try Self.validateDirectory(directoryFD)
            if recover {
                do { try loadRegistered(verifyRasters: verifyRasters) }
                catch {
                    diagnosticInterrupted = true; incompleteEntries = true
                    registered.removeAll(); registeredPNGs.removeAll(); recordList.removeAll()
                    pngBytes = 0; metadataBytes = 0; traceBytes = 0; ownerSHA256 = ""; manifestRef = nil
                    try loadInterrupted(verifyRasters: verifyRasters)
                }
                if incompleteEntries { diagnosticInterrupted = true }
                if verifyRasters { try buildSnapshot() }
            }
            else {
                let header: [String: Any] = ["schema": "ngg2-cycle-spool-v1", "run_id": runID,
                    "owner_sha256": ownerSHA256, "raster_bytes": Self.rasterBytes,
                    "maximum_frames": Self.maximumFrames, "provenance": provenance]
                let bytes = try Self.canonical(header)
                if campaignQuota != nil { try checkSpace(raw: 0, metadata: bytes.count) }
                try atomic(bytes, name: "session.json")
                metadataBytes = bytes.count
                committedSessionSHA256 = Self.sha(bytes)
                if let quota = campaignQuota, let reservation = campaignReservation {
                    try quota.created(reservation, writer: campaignWriter, usage: campaignUsage)
                } else if let quota=campaignQuota {
                    try quota.charge(runID:runID,writer:campaignWriter,usage:campaignUsage)
                }
            }
            if recover && attachCampaignRecovery && rootName == "NGG2Cycles" {
                do {
                    try restoreCampaignAccounting(scan:recoveryScan)
                    if campaignQuota != nil && continuousProvenance == nil && diagnosticInterrupted {
                        // Membership was proven from a saved peer link; keep
                        // the missing/damaged original header untouched.
                        try salvageInterruptedPNGs(names:Set(try entryNames()),verifyRasters:verifyRasters)
                    }
                }
                catch {
                    // Ambiguous/unreadable accounting never reverts to the
                    // standalone writer. Original artifacts remain readable.
                    campaignAccountingBlocked=true;diagnosticInterrupted=true
                }
            } else if recover,let quota=campaignQuota {
                try quota.charge(runID:runID,writer:campaignWriter,usage:try storedUsage())
            }
        } catch {
            if let quota = campaignQuota, let token = campaignReservation { quota.failed(token) }
            close(directoryFD)
            directoryFD = -1
            throw error
        }
    }
    deinit { if directoryFD >= 0 { close(directoryFD) } }

    static func createCampaignQuota(rootID: String, owner: String) throws -> CampaignQuota {
        try CampaignQuota(rootURL: applicationSupport(), rootID: rootID, owner: owner)
    }
    static func create(runID: String, owner: String, provenance: [String: Any] = [:],
                       quota: CampaignQuota? = nil, reservation: Reservation? = nil) throws -> NG2CycleSpool {
        try NG2CycleSpool(rootURL: applicationSupport(), runID: runID, owner: owner, recover: false,
                         provenance: provenance, quota: quota, reservation: reservation)
    }
    static func recover(runID: String, owner: String) throws -> NG2CycleSpool {
        try NG2CycleSpool(rootURL: applicationSupport(), runID: runID, owner: owner, recover: true)
    }
    static func unpublishedRunIDs() throws -> [String] {
        try unpublished(rootURL: applicationSupport())
    }
    private static func unpublished(rootURL: URL) throws -> [String] {
        let support = open(rootURL.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard support >= 0 else { throw Failure.io("support") }
        defer { close(support) }
        let root = openat(support, "NGG2Cycles", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        if root < 0 && errno == ENOENT { return [] }
        guard root >= 0 else { throw Failure.io("root") }
        defer { close(root) }
        try validateDirectory(root)
        let duplicate = dup(root)
        guard duplicate >= 0, let directory = fdopendir(duplicate) else {
            if duplicate >= 0 { close(duplicate) }; throw Failure.io("enumerate")
        }
        defer { closedir(directory) }
        rewinddir(directory)
        var ids: [String] = []
        while true {
            errno = 0
            guard let entry = readdir(directory) else {
                if errno != 0 { throw Failure.io("enumerate-read") }
                break
            }
            let name = withUnsafePointer(to: &entry.pointee.d_name) { pointer in
                pointer.withMemoryRebound(to: CChar.self, capacity: 256) { String(cString: $0) }
            }
            if name == "." || name == ".." { continue }
            guard isHex(name, count: 32), ids.count < 128 else { throw Failure.invalid("session-entry") }
            let descriptor = openat(root, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard descriptor >= 0 else { throw Failure.invalid("session-entry") }
            do { try validateDirectory(descriptor); close(descriptor) } catch { close(descriptor); throw error }
            ids.append(name)
        }
        let scan=try recoveryScan(rootURL:rootURL,ids:ids.sorted())
        var pending: [String] = []
        for id in ids.sorted() {
            let unpublished=try releasingTemporaries { () throws -> Bool in
                let spool = try NG2CycleSpool(rootURL: rootURL, runID: id, owner: "read-only-scan", recover: true,
                    verifyRasters: false,recoveryScan:scan)
                if !spool.diagnosticInterrupted && spool.recordList.last?.kind == "published" {
                    if spool.campaignQuota == nil && spool.continuousProvenance == nil { return false }
                    if try spool.verifiedOwnPublication() { return false }
                }
                return try !spool.hasRecoveryPublication()
            }
            if unpublished { pending.append(id) }
        }
        return pending
    }
    static func startupUnpublishedRunIDs() throws -> [String] {
        try startupUnpublished(rootURL: applicationSupport())
    }
    private static func startupUnpublished(rootURL: URL) throws -> [String] {
        // Startup needs publication disposition only. Retention's initializer is
        // side-effect free: this metadata reader never creates an operation,
        // attaches a campaign quota, rebuilds a full snapshot, or writes files.
        let metadata = try RetentionStore(root: rootURL, operation: String(repeating: "0", count: 32),
            owner: "read-only-startup-disposition", keep: nil)
        // Namespace failures remain global scan failures. A damaged/unknown
        // individual source or matching sibling is conservatively pending.
        let ids = try namespaceIDs(rootURL: rootURL).sorted()
        let recoveries = try namespaceIDs(rootURL: rootURL, rootName: "NGG2RecoveryExports").sorted()
        var pending: [String] = []
        for id in ids {
            let published = releasingTemporaries { () -> Bool in
                do {
                    let before = sha(try canonical(metadata.descriptor(kind: "NGG2Cycles", name: id)))
                    let source = try metadata.metadataSpool(id: id)
                    var descriptors: [String: String] = [:]
                    let receipts = try metadata.publications(source,
                        siblings: recoveries.filter { $0.hasPrefix(id + "-") }, descriptors: &descriptors)
                    let after = sha(try canonical(metadata.descriptor(kind: "NGG2Cycles", name: id)))
                    return before == after && !receipts.isEmpty
                } catch { return false }
            }
            if !published { pending.append(id) }
        }
        // A newly appearing recovery sibling must not race an empty/ready
        // result. This recheck reads directory metadata only.
        guard ids == (try namespaceIDs(rootURL: rootURL).sorted()),
              recoveries == (try namespaceIDs(rootURL: rootURL, rootName: "NGG2RecoveryExports").sorted()) else {
            throw Failure.invalid("startup-namespace-changed")
        }
        return pending
    }
    private static func applicationSupport() throws -> URL {
        guard let url = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first else {
            throw Failure.io("support-unavailable")
        }
        // This fixed, OS-provided container path is never accepted from RPC.
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: true,
                                               attributes: [.posixPermissions: NSNumber(value: 0o700)])
        return url.resolvingSymlinksInPath()
    }
    #if NG2_RUNTIME_HOST_TEST
    static func testCreateCampaignQuota(rootURL: URL, rootID: String, owner: String) throws -> CampaignQuota {
        try CampaignQuota(rootURL: rootURL, rootID: rootID, owner: owner)
    }
    static func testCreate(rootURL: URL, runID: String, owner: String, provenance: [String: Any] = [:],
                           quota: CampaignQuota? = nil, reservation: Reservation? = nil) throws -> NG2CycleSpool {
        try NG2CycleSpool(rootURL: rootURL, runID: runID, owner: owner, recover: false,
                         provenance: provenance, quota: quota, reservation: reservation)
    }
    static func testRecover(rootURL: URL, runID: String, owner: String) throws -> NG2CycleSpool {
        try NG2CycleSpool(rootURL: rootURL, runID: runID, owner: owner, recover: true)
    }
    static func testUnpublishedRunIDs(rootURL: URL) throws -> [String] {
        try unpublished(rootURL: rootURL)
    }
    static func testStartupUnpublishedRunIDs(rootURL: URL) throws -> [String] {
        try startupUnpublished(rootURL: rootURL)
    }
    static func testReservationValue(_ value: [String: Any]) -> Reservation? { reservationValue(value) }
    func testRoomBytes() -> [String: Int] {
        gate.lock(); defer { gate.unlock() }
        return ["metadata": metadataBytes, "trace": traceBytes, "records": recordList.count]
    }
    func testIrregularCredits() -> [String: Int] {
        gate.lock(); defer { gate.unlock() }
        return ["episode_raw_slots": reservedRawSlots, "episode_metadata_bytes": irregularBudget?.metadata ?? 0,
            "final_metadata_bytes": finalBudget?.metadata ?? 0, "record_slots": reservedRecords]
    }
    #endif

    // The single writer calls this before a checkpoint. Finalization may
    // count its own terminal-record credit; no other writer can spend it.
    func reserveCheckpoint(frames: Int, metadataBytes requested: Int, finalization: Bool = false) throws {
        try writing {
            let terminalCredit = finalization && finalBudget?.terminal == true ? 512 * 1024 : 0
            guard frames >= 0, frames <= Self.maximumFrames - registered.count - reservedRawSlots,
                  requested >= 0, requested <= Self.maximumMetadataBytes - metadataBytes - reservedMetadata + terminalCredit,
                  (registered.count + frames + reservedRawSlots) * Self.rasterBytes <= Self.maximumRawBytes else {
                throw Failure.limit("checkpoint")
            }
            try checkSpace(raw: frames * Self.rasterBytes, metadata: requested)
        }
    }
    // TEST142 diagnostic room, read only: the largest terminal record the
    // runtime may write without spending a credit any other record of this
    // run can need. With the irregular final budget it is that budget's own
    // terminal share. Without one, every other part of a whole final budget
    // (PNG metadata, manifest, receipt) stays set aside first, as an
    // irregular run would have reserved it. Only the replay trace sizes to it.
    var terminalRecordLimit: Int {
        gate.lock(); defer { gate.unlock() }
        guard writable, !damaged, !contentSealed, manifestRef == nil,
              !recordList.contains(where: { $0.kind == "terminal" }) else { return 0 }
        if let final = finalBudget { return final.terminal && irregularBudget == nil ? 512 * 1024 : 0 }
        var rest = FinalBudget(pngSlots: max(0, Self.maximumFrames - registeredPNGs.count))
        rest.terminal = false
        let free = Self.maximumMetadataBytes - metadataBytes - reservedMetadata - rest.metadata
        return max(0, min(512 * 1024, free))
    }
    func reserveIrregular(episode: UInt64, prefix: UInt64, generation: UInt64,
                          knownCaptureIDs: Set<UInt64>, futureRoles: Int,
                          pinnedCaptureIDs: Set<UInt64>) throws -> IrregularReservation {
        try writing {
            guard nativeProfile == "normal-1-1-irregular-v1", irregularBudget == nil, manifestRef == nil,
                  episode > lastReservedEpisode, episode < UInt64(Int64.max), generation > 0,
                  generation < UInt64(Int64.max), prefix < UInt64(Int64.max),
                  futureRoles >= 0, knownCaptureIDs.count <= 16,
                  futureRoles <= 16 - knownCaptureIDs.count, pinnedCaptureIDs.count <= 24,
                  (knownCaptureIDs.union(pinnedCaptureIDs)).allSatisfy({ $0 > 0 && $0 < UInt64(Int64.max) }),
                  !recordList.contains(where: { $0.kind == "terminal" || $0.kind == "published" }) else {
                throw Failure.invalid("irregular-reservation")
            }
            let missing = knownCaptureIDs.subtracting(registered.keys)
            let pins = knownCaptureIDs.subtracting(pinnedCaptureIDs).count + futureRoles
            let token = IrregularReservation(id: UUID().uuidString.lowercased(), episode: episode,
                prefix: prefix, generation: generation)
            let budget = IrregularBudget(token: token, knownCaptureIDs: missing, futureRoles: futureRoles,
                records: Self.irregularKinds, pinSlots: pins)
            let final = finalBudget ?? FinalBudget(pngSlots: Self.maximumFrames - registeredPNGs.count)
            guard registered.count + budget.rawSlots <= Self.maximumFrames,
                  (registered.count + budget.rawSlots) * Self.rasterBytes <= Self.maximumRawBytes,
                  pinnedCaptureIDs.count + pins <= 24,
                  metadataBytes + budget.metadata + final.metadata <= Self.maximumMetadataBytes,
                  recordList.count + budget.records.count + final.records <= 512 else {
                throw Failure.limit("irregular-reservation")
            }
            let previousFinal = finalBudget
            irregularBudget = budget; finalBudget = final
            do { try checkSpace(raw: 0, metadata: 0) }
            catch {
                // No token escaped: roll back only this attempted reservation.
                // The enclosing writer still freezes after the space failure.
                irregularBudget = nil; finalBudget = previousFinal
                throw error
            }
            lastReservedEpisode = episode
            return token
        }
    }
    func irregularResources(_ token: IrregularReservation) throws -> [String: Any] {
        gate.lock(); defer { gate.unlock() }
        guard let budget = irregularBudget, budget.token == token else { throw Failure.invalid("irregular-token") }
        return ["raw_slots": budget.rawSlots, "raw_bytes": budget.rawSlots * Self.rasterBytes,
            "pin_slots": budget.pinSlots, "episode_metadata_bytes": budget.metadata,
            "final_metadata_bytes": finalBudget?.metadata ?? 0]
    }
    // Runtime calls this only after its actual persistence callback drains.
    // Written bytes stay charged; only unused episode credit is released.
    func releaseIrregular(_ token: IrregularReservation) throws {
        gate.lock(); defer { gate.unlock() }
        guard irregularBudget?.token == token else { throw Failure.invalid("irregular-token") }
        irregularBudget = nil
    }
    func commitFrame(captureID: UInt64, rgba: Data, metadata: [String: Any],
                     reservation: IrregularReservation? = nil) throws -> FrameRef {
        try writing {
            guard manifestRef == nil, captureID > 0, captureID < UInt64(Int64.max), registered[captureID] == nil else {
                throw Failure.collision
            }
            try Self.validateRGBA(rgba)
            let rawHash = Self.sha(rgba)
            let envelope: [String: Any] = ["schema": "ngg2-cycle-frame-v1", "run_id": runID,
                "capture_id": captureID, "raw_sha256": rawHash, "raw_bytes": rgba.count,
                "metadata": metadata]
            let encoded = try Self.canonical(envelope)
            if let reservation {
                guard Self.unsigned(metadata["generation"]) == reservation.generation else {
                    throw Failure.invalid("irregular-frame-generation")
                }
            }
            try consumeFrameCredit(captureID, bytes: encoded.count, reservation: reservation)
            guard registered.count + 1 + reservedRawSlots <= Self.maximumFrames,
                  (registered.count + 1 + reservedRawSlots) * Self.rasterBytes <= Self.maximumRawBytes else {
                throw Failure.limit("rasters")
            }
            try checkMetadata(encoded.count)
            try checkSpace(raw: rgba.count, metadata: encoded.count)
            // Raw may survive an interrupted metadata commit. It is never in
            // the registered set until its matching metadata is durable.
            try atomic(rgba, name: frameName(captureID, suffix: "rgba"))
            try atomic(encoded, name: frameName(captureID, suffix: "json"))
            let ref = FrameRef(captureID: captureID, rawSHA256: rawHash, bytes: rgba.count,
                               metadataSHA256: Self.sha(encoded))
            registered[captureID] = ref; metadataBytes += encoded.count
            return ref
        }
    }
    func commitRecord(kind: String, cycle: UInt64, payload: [String: Any], previous: String? = nil,
                      reservation: IrregularReservation? = nil) throws -> RecordRef {
        try writing(export: kind == "published") {
            guard kind != "continuation_seal" || campaignQuota == nil else { throw Failure.invalid("seal-method-required") }
            if kind == "continuation_reservation", continuousProvenance != nil {
                guard let quota = campaignQuota, let token = Self.reservationValue(payload), quota.contains(token),
                      let provenance = continuousProvenance, let current = Self.continuousIdentity(provenance),
                      token.rootID == current.root, token.index == current.index+1,
                      token.predecessorID == runID else { throw Failure.invalid("continuation-reservation") }
            }
            return try appendRecord(kind: kind, cycle: cycle, payload: payload, previous: previous, reservation: reservation)
        }
    }
    // Called only while the single writer gate is held, including the terminal
    // content seal, so its exact prior chain and raster set cannot race a write.
    private func appendRecord(kind: String, cycle: UInt64, payload: [String: Any], previous: String? = nil,
                              reservation: IrregularReservation? = nil) throws -> RecordRef {
        guard Self.validKind(kind), cycle < UInt64(Int64.max), recordList.count < 512,
              recordList.last?.kind != "published", manifestRef == nil || kind == "published" else {
            throw Failure.invalid("record")
        }
        if kind == "published" && !Self.validReceipt(payload) { throw Failure.invalid("publication-receipt") }
        let prior = recordList.last?.sha256
        guard previous == nil || previous == prior else { throw Failure.invalid("record-chain") }
        let envelope: [String: Any] = ["schema": "ngg2-cycle-record-v1", "run_id": runID,
            "sequence": recordList.count + 1, "kind": kind, "cycle": cycle,
            "previous": prior as Any? ?? NSNull(), "payload": payload]
        let encoded = try Self.canonical(envelope)
        let trace = kind == Self.traceKind
        try consumeRecordCredit(kind, bytes: encoded.count, payload: payload, reservation: reservation)
        guard recordList.count + 1 + reservedRecords <= 512 else { throw Failure.limit("records") }
        if trace {
            guard reservation == nil, recordList.last?.kind != "terminal",
                  encoded.count <= Self.maximumExportTemporaryBytes else { throw Failure.invalid("trace-record") }
            try checkTrace(encoded.count)
            try checkSpace(raw: 0, metadata: 0, trace: encoded.count)
        } else {
            try checkMetadata(encoded.count)
            try checkSpace(raw: 0, metadata: encoded.count)
        }
        let sequence = recordList.count + 1
        if kind == "published" {
            // A failed directory sync after the receipt rename must not
            // turn a failed publication into new-session authority.
            try atomic(Data("pending".utf8), name: ".publication-pending")
        }
        try atomic(encoded, name: recordName(sequence, kind))
        if kind == "published" {
            guard unlinkat(directoryFD, ".publication-pending", 0) == 0, fsync(directoryFD) == 0 else {
                throw Failure.io("publication-sync")
            }
        }
        let record = RecordRef(sequence: sequence, kind: kind, cycle: cycle,
            sha256: Self.sha(encoded), previous: prior,
            payload: Self.retainedPayload(kind, (try JSONSerialization.jsonObject(with: encoded) as! [String: Any])["payload"] as! [String: Any]))
        recordList.append(record)
        if trace { traceBytes += encoded.count } else { metadataBytes += encoded.count }
        return record
    }
    // Runtime calls only after terminal plus the actual capture/producer/main
    // and persistence callback return drains. This seals evidence, not input.
    func sealContinuation(rootID: String, index: Int, predecessorID: String?, clockID: String,
                          terminal: RecordRef, continuation: [String: Any], successor: Reservation?) throws -> RecordRef {
        try writing {
            guard let quota = campaignQuota, let provenance = continuousProvenance,
                  let identity = Self.continuousIdentity(provenance), !contentSealed,
                  continuationSealCredit, irregularBudget == nil, manifestRef == nil,
                  identity.root == rootID, identity.index == index, identity.predecessor == predecessorID,
                  provenance["clock_id"] as? String == clockID,
                  terminal.kind == "terminal", let savedTerminal=recordList.last,
                  savedTerminal.sequence == terminal.sequence,savedTerminal.cycle == terminal.cycle,
                  savedTerminal.kind == terminal.kind,savedTerminal.sha256 == terminal.sha256,
                  savedTerminal.previous == terminal.previous,
                  (try Self.canonical(savedTerminal.payload)) == (try Self.canonical(terminal.payload)),
                  Self.validControllerSeal(continuation, identity: identity),
                  let status = savedTerminal.payload["controller"] as? [String: Any],
                  Self.validTerminalSeal(status,continuation:continuation),
                  let savedContinuation=status["continuous_campaign"] as? [String:Any],
                  (try Self.canonical(savedContinuation)) == (try Self.canonical(continuation)) else {
                throw Failure.invalid("continuation-seal-state")
            }
            if let next = successor {
                guard Self.strictBool(continuation["qualified"]) == true, quota.contains(next),
                      next.rootID == rootID, next.index == index+1, next.predecessorID == runID,
                      recordList.contains(where: { $0.kind == "continuation_reservation"
                        && Self.reservationValue($0.payload) == next }) else {
                    throw Failure.invalid("continuation-successor")
                }
            }
            let session = try read("session.json", maximum: Self.maximumMetadataBytes)
            guard let header=Self.validSessionHeader(session,runID:runID),
                  Self.sha(session) == committedSessionSHA256,
                  header["owner_sha256"] as? String == ownerSHA256,
                  let savedProvenance=header["provenance"] as? [String:Any],
                  (try Self.canonical(savedProvenance)) == (try Self.canonical(provenance)),
                  Self.sha(try read(recordName(terminal.sequence,terminal.kind),maximum:Self.maximumMetadataBytes)) == terminal.sha256 else {
                throw Failure.invalid("continuation-terminal-hash")
            }
            try validateRecordsForSeal()
            // Each atomic commit already fsynced its file and directory. Check
            // its exact bytes again under the writer gate before joining all
            // references into the final durable chain. One raster at a time.
            for id in registered.keys.sorted() {
                let ref = registered[id]!
                let raw = try read(frameName(id,suffix:"rgba"),maximum:Self.rasterBytes)
                try Self.validateRGBA(raw)
                guard Self.sha(raw) == ref.rawSHA256,
                      Self.sha(try read(frameName(id,suffix:"json"),maximum:Self.maximumMetadataBytes)) == ref.metadataSHA256 else {
                    throw Failure.invalid("continuation-frame-hash")
                }
            }
            let payload: [String: Any] = ["schema":"ngg2-continuation-seal-v1", "root_id":rootID,
                "run_id":runID, "index":index, "predecessor_id":predecessorID as Any? ?? NSNull(),
                "next_run_id":successor?.runID as Any? ?? NSNull(), "clock_id":clockID,
                "session_sha256":Self.sha(session), "terminal_sha256":terminal.sha256,
                "frames_sha256":try frameReferencesSHA(), "controller":continuation]
            guard try validContinuationSeal(payload, prior:terminal),
                  (try Self.canonical(payload)).count <= 7 * 1024 else { throw Failure.invalid("continuation-seal-payload") }
            continuationSealCredit = false
            let seal = try appendRecord(kind:"continuation_seal",cycle:terminal.cycle,payload:payload)
            try quota.seal(runID:runID)
            contentSealed = true
            return seal
        }
    }
    private func validateRecordsForSeal() throws {
        var previous:String?
        for ref in recordList {
            let bytes=try read(recordName(ref.sequence,ref.kind),maximum:Self.maximumMetadataBytes)
            guard Self.sha(bytes) == ref.sha256,ref.previous == previous,
                  let value=try JSONSerialization.jsonObject(with:bytes) as? [String:Any],
                  Set(value.keys) == ["schema","run_id","sequence","kind","cycle","previous","payload"],
                  value["schema"] as? String == "ngg2-cycle-record-v1",value["run_id"] as? String == runID,
                  Self.unsigned(value["sequence"]) == UInt64(ref.sequence),value["kind"] as? String == ref.kind,
                  Self.unsigned(value["cycle"]) == ref.cycle,
                  (value["previous"] as? String) == previous,
                  (previous == nil ? value["previous"] is NSNull : value["previous"] is String),
                  let payload=value["payload"] as? [String:Any],
                  (try Self.canonical(Self.retainedPayload(ref.kind,payload))) == (try Self.canonical(ref.payload)),
                  (try Self.canonical(value)) == bytes else { throw Failure.invalid("continuation-record-chain") }
            previous=ref.sha256
        }
    }
    private func frameReferencesSHA() throws -> String {
        let values: [[String: Any]] = registered.keys.sorted().map { id in
            let ref = registered[id]!
            return ["capture_id":ref.captureID, "raw_sha256":ref.rawSHA256,
                "metadata_sha256":ref.metadataSHA256, "bytes":ref.bytes]
        }
        return Self.sha(try JSONSerialization.data(withJSONObject:values,options:[.sortedKeys,.withoutEscapingSlashes]))
    }
    private static func strictBool(_ value: Any?) -> Bool? {
        guard let number = value as? NSNumber, String(cString:number.objCType) == "c",
              number.intValue == 0 || number.intValue == 1 else { return nil }
        return number.boolValue
    }
    private static func validTerminalSeal(_ status:[String:Any],continuation:[String:Any]) -> Bool {
        guard unsigned(status["terminal"]) == 1,let input=unsigned(status["input_state"]),
              let command=unsigned(status["current_command_id"]),command < UInt64(Int64.max) else { return false }
        if strictBool(continuation["qualified"]) == true { return input == 0 && command == 0 }
        // Evidence-only final seals preserve a known ACK waiting for visual
        // proof or an UNKNOWN synth. Real return-drain is Runtime's fence;
        // neither logical state3/4 nor its command is erased to mimic it.
        return (input == 0 && command == 0) || input == 3 || input == 4
    }
    private static func validControllerSeal(_ value:[String:Any],
        identity:(root:String,index:Int,predecessor:String?,started:UInt64,deadline:UInt64)) -> Bool {
        let numbers:Set<String> = ["abi_version","root_deadline_ns","qualified_ns","parent_deadline_ns",
            "old_job_id","restart_command_id","new_floor_capture_id","source_capture_id","source_start_ns","source_prefix"]
        guard Set(value.keys) == numbers.union(["enabled","successor_floor","qualified"]),
              numbers.allSatisfy({ unsigned(value[$0]).map({ $0 < UInt64(Int64.max) }) == true }),
              unsigned(value["abi_version"]) == 1, strictBool(value["enabled"]) == true,
              strictBool(value["successor_floor"]) == (identity.index > 0),
              let qualified = strictBool(value["qualified"]), unsigned(value["root_deadline_ns"]) == identity.deadline else { return false }
        if qualified {
            guard let at=unsigned(value["qualified_ns"]), let parent=unsigned(value["parent_deadline_ns"]),
                  let start=unsigned(value["source_start_ns"]), at >= identity.started, parent >= at,
                  parent <= identity.deadline, start > 0, start <= at,
                  ["old_job_id","restart_command_id","new_floor_capture_id","source_capture_id","source_prefix"]
                    .allSatisfy({ (unsigned(value[$0]) ?? 0) > 0 }),
                  unsigned(value["source_prefix"]) == unsigned(value["restart_command_id"]) else { return false }
        }
        return true
    }
    private func validContinuationSeal(_ value:[String:Any], prior:RecordRef?) throws -> Bool {
        guard Set(value.keys) == ["schema","root_id","run_id","index","predecessor_id","next_run_id",
                "clock_id","session_sha256","terminal_sha256","frames_sha256","controller"],
              value["schema"] as? String == "ngg2-continuation-seal-v1",value["run_id"] as? String == runID,
              let provenance=continuousProvenance,let identity=Self.continuousIdentity(provenance),
              value["root_id"] as? String == identity.root,Self.unsigned(value["index"]) == UInt64(identity.index),
              (identity.index == 0 ? value["predecessor_id"] is NSNull : value["predecessor_id"] as? String == identity.predecessor),
              let clock=value["clock_id"] as? String,Self.isHex(clock,count:32),provenance["clock_id"] as? String == clock,
              let controller=value["controller"] as? [String:Any],Self.validControllerSeal(controller,identity:identity),
              prior?.kind == "terminal",value["terminal_sha256"] as? String == prior?.sha256,
              let priorController=prior?.payload["controller"] as? [String:Any],
              Self.validTerminalSeal(priorController,continuation:controller),
              let priorContinuation=priorController["continuous_campaign"] as? [String:Any],
              (try Self.canonical(priorContinuation)) == (try Self.canonical(controller)),
              value["session_sha256"] as? String == Self.sha(try read("session.json",maximum:Self.maximumMetadataBytes)),
              value["frames_sha256"] as? String == (try frameReferencesSHA()) else { return false }
        if !(value["next_run_id"] is NSNull) {
            guard let next=value["next_run_id"] as? String,Self.isHex(next,count:32),next != runID,
                  Self.strictBool(controller["qualified"]) == true,
                  recordList.contains(where:{ ref in
                    guard ref.kind == "continuation_reservation",let token=Self.reservationValue(ref.payload) else { return false }
                    return token.rootID == identity.root && token.runID == next && token.index == identity.index+1
                        && token.predecessorID == runID
                  }) else { return false }
        }
        if Self.strictBool(controller["qualified"]) == true {
            guard let source=Self.unsigned(controller["source_capture_id"]),let ref=registered[source],
                  let floor=Self.unsigned(controller["new_floor_capture_id"]),registered[floor] != nil,
                  let envelope=try JSONSerialization.jsonObject(with:read(frameName(source,suffix:"json"),maximum:Self.maximumMetadataBytes)) as? [String:Any],
                  Self.sha(try read(frameName(source,suffix:"json"),maximum:Self.maximumMetadataBytes)) == ref.metadataSHA256,
                  let metadata=envelope["metadata"] as? [String:Any],Self.strictBool(metadata["stable_prefix"]) == true,
                  Self.strictBool(metadata["inflight_start"]) == false,Self.strictBool(metadata["inflight_end"]) == false,
                  let captureStart=Self.unsigned(metadata["capture_start_ns"]),
                  let captureEnd=Self.unsigned(metadata["capture_end_ns"]),captureEnd >= captureStart,
                  let qualifiedAt=Self.unsigned(controller["qualified_ns"]),captureEnd <= qualifiedAt,
                  Self.unsigned(metadata["capture_start_ns"]) == Self.unsigned(controller["source_start_ns"]),
                  Self.unsigned(metadata["completed_prefix_start"]) == Self.unsigned(controller["source_prefix"]),
                  Self.unsigned(metadata["completed_prefix_end"]) == Self.unsigned(controller["source_prefix"]) else { return false }
        }
        return true
    }
    func frames() throws -> [FrameRef] {
        gate.lock(); defer { gate.unlock() }
        return registered.keys.sorted().compactMap { registered[$0] }
    }
    func records() throws -> [RecordRef] {
        gate.lock(); defer { gate.unlock() }; return recordList
    }
    func sessionBytes() throws -> Data? {
        gate.lock(); defer { gate.unlock() }
        var value = stat()
        if fstatat(directoryFD, "session.json", &value, AT_SYMLINK_NOFOLLOW) != 0 && errno == ENOENT { return nil }
        let bytes = try read("session.json", maximum: Self.maximumMetadataBytes)
        // Invalid header bytes remain in the diagnostic artifact inventory;
        // they must not be promoted to a certified session record.
        guard Self.validSessionHeader(bytes, runID: runID) != nil else { return nil }
        return bytes
    }
    func frameEnvelopeBytes(_ ref: FrameRef) throws -> Data {
        gate.lock(); defer { gate.unlock() }
        guard registered[ref.captureID]?.metadataSHA256 == ref.metadataSHA256 else { throw Failure.invalid("frame-reference") }
        let bytes = try read(frameName(ref.captureID, suffix: "json"), maximum: Self.maximumMetadataBytes)
        guard Self.sha(bytes) == ref.metadataSHA256 else { throw Failure.invalid("frame-metadata-sha") }
        return bytes
    }
    func recordBytes(_ ref: RecordRef) throws -> Data {
        gate.lock(); defer { gate.unlock() }
        guard recordList.contains(where: { $0.sequence == ref.sequence && $0.sha256 == ref.sha256 }) else {
            throw Failure.invalid("record-reference")
        }
        let bytes = try read(recordName(ref.sequence, ref.kind), maximum: Self.maximumMetadataBytes)
        guard Self.sha(bytes) == ref.sha256 else { throw Failure.invalid("record-sha") }
        return bytes
    }
    func readRecord(sequence: Int, offset: Int, length: Int) throws -> Data {
        let rows = try records()
        guard let ref = rows.first(where: { $0.sequence == sequence }), offset >= 0,
              length > 0, length <= 64 * 1024 else { throw Failure.invalid("record-range") }
        let bytes = try recordBytes(ref)
        guard offset < bytes.count else { throw Failure.invalid("record-range") }
        return Data(bytes[offset..<min(bytes.count, offset + length)])
    }
    func commitExportManifest(exportID: String, bytes: Data) throws -> ManifestRef {
        try writing(export: true) {
            guard Self.isHex(exportID, count: 32), manifestRef == nil, !bytes.isEmpty,
                  bytes.count <= Self.maximumMetadataBytes - metadataBytes,
                  (try? JSONSerialization.jsonObject(with: bytes)) is [String: Any] else {
                throw Failure.invalid("export-manifest")
            }
            if var final = finalBudget {
                guard final.manifest, bytes.count <= 384 * 1024, irregularBudget == nil else {
                    throw Failure.limit("irregular-manifest")
                }
                final.manifest = false; final.pngSlots = 0; finalBudget = final
            }
            try checkMetadata(bytes.count)
            try checkSpace(raw: 0, metadata: bytes.count)
            try atomic(bytes, name: "export-" + exportID + ".json")
            let ref = ManifestRef(exportID: exportID, sha256: Self.sha(bytes), bytes: bytes.count)
            manifestRef = ref; metadataBytes += bytes.count
            return ref
        }
    }
    func commitExportManifest(bytes: Data) throws -> ManifestRef {
        guard let value = try JSONSerialization.jsonObject(with: bytes) as? [String: Any],
              let exportID = value["export_id"] as? String else { throw Failure.invalid("export-manifest") }
        return try commitExportManifest(exportID: exportID, bytes: bytes)
    }
    func exportManifest() throws -> ManifestRef? {
        gate.lock(); defer { gate.unlock() }; return manifestRef
    }
    func readExportManifest(_ ref: ManifestRef) throws -> Data {
        gate.lock(); defer { gate.unlock() }
        guard manifestRef?.exportID == ref.exportID, manifestRef?.sha256 == ref.sha256 else {
            throw Failure.invalid("manifest-reference")
        }
        let bytes = try read("export-" + ref.exportID + ".json", maximum: Self.maximumMetadataBytes)
        guard bytes.count == ref.bytes, Self.sha(bytes) == ref.sha256 else { throw Failure.invalid("manifest-sha") }
        return bytes
    }
    func exportManifestBytes() throws -> Data? {
        guard let ref = try exportManifest() else { return nil }
        return try readExportManifest(ref)
    }
    @discardableResult
    func commitPublication(exportID: String, manifestSHA256: String, archiveSHA256: String) throws -> RecordRef {
        if let last = try records().last, last.kind == "published" {
            guard last.payload["export_id"] as? String == exportID,
                  last.payload["manifest_sha256"] as? String == manifestSHA256,
                  last.payload["archive_sha256"] as? String == archiveSHA256 else { throw Failure.invalid("publication-conflict") }
            return last
        }
        return try commitRecord(kind: "published", cycle: 0, payload: ["export_id": exportID,
            "manifest_sha256": manifestSHA256, "archive_sha256": archiveSHA256])
    }
    func frameMetadata(_ ref: FrameRef) throws -> [String: Any] {
        gate.lock(); defer { gate.unlock() }
        guard registered[ref.captureID]?.metadataSHA256 == ref.metadataSHA256 else { throw Failure.invalid("frame-reference") }
        let bytes = try read(frameName(ref.captureID, suffix: "json"), maximum: Self.maximumMetadataBytes)
        guard Self.sha(bytes) == ref.metadataSHA256,
              let value = try JSONSerialization.jsonObject(with: bytes) as? [String: Any],
              let metadata = value["metadata"] as? [String: Any] else { throw Failure.invalid("frame-metadata") }
        return metadata
    }
    func readRGBA(_ ref: FrameRef) throws -> Data {
        gate.lock(); defer { gate.unlock() }
        guard registered[ref.captureID]?.rawSHA256 == ref.rawSHA256, ref.bytes == Self.rasterBytes else {
            throw Failure.invalid("frame-reference")
        }
        let bytes = try read(frameName(ref.captureID, suffix: "rgba"), maximum: Self.rasterBytes)
        try Self.validateRGBA(bytes)
        guard Self.sha(bytes) == ref.rawSHA256 else { throw Failure.invalid("raster-sha") }
        return bytes
    }

    func commitPNG(captureID: UInt64, bytes: Data, metadata: [String: Any]) throws -> PNGRef {
        try writing(export: true) {
            guard manifestRef == nil, captureID > 0, captureID < UInt64(Int64.max), registeredPNGs[captureID] == nil,
                  inheritedPNGs[captureID] == nil,
                  registered[captureID] != nil || rootName == "NGG2RecoveryExports",
                  registeredPNGs.count + inheritedPNGs.keys.filter({registeredPNGs[$0] == nil}).count < Self.maximumFrames else { throw Failure.invalid("png-identity") }
            try Self.validatePNG(bytes)
            guard bytes.count <= Self.maximumPNGBytes - pngBytes else { throw Failure.limit("png-total") }
            let digest = Self.sha(bytes)
            let value: [String: Any] = ["schema": "ngg2-cycle-png-v1", "run_id": runID,
                "capture_id": captureID, "png_sha256": digest, "png_bytes": bytes.count, "metadata": metadata]
            let encoded = try Self.canonical(value)
            if var final = finalBudget {
                guard final.pngSlots > 0, encoded.count <= 4096, irregularBudget == nil else {
                    throw Failure.limit("irregular-png-metadata")
                }
                final.pngSlots -= 1; finalBudget = final
            }
            try checkMetadata(encoded.count)
            if campaignQuota != nil { try checkSpace(raw: 0, metadata: encoded.count, png: bytes.count) }
            else { try checkSpace(raw: finalBudget == nil ? bytes.count : 0, metadata: encoded.count) }
            try atomic(bytes, name: pngName(captureID, suffix: "png"))
            try atomic(encoded, name: pngName(captureID, suffix: "json"))
            let committed = try JSONSerialization.jsonObject(with: encoded) as! [String: Any]
            let ref = PNGRef(captureID: captureID, sha256: digest, bytes: bytes.count,
                             metadataSHA256: Self.sha(encoded), metadata: committed["metadata"] as! [String: Any])
            registeredPNGs[captureID] = ref; pngBytes += bytes.count; metadataBytes += encoded.count
            return ref
        }
    }
    func pngs() throws -> [PNGRef] {
        gate.lock(); defer { gate.unlock() }
        var refs=inheritedPNGs
        for (id,ref) in registeredPNGs { refs[id]=ref }
        return refs.keys.sorted().compactMap { refs[$0] }
    }
    func readPNG(_ ref: PNGRef, offset: Int = 0, length: Int? = nil) throws -> Data {
        gate.lock()
        if registeredPNGs[ref.captureID] == nil,let source=inheritedPNGSource,let alias=inheritedPNGs[ref.captureID] {
            let valid=alias.sha256 == ref.sha256 && alias.metadataSHA256 == ref.metadataSHA256 && alias.bytes == ref.bytes
            gate.unlock()
            guard valid else { throw Failure.invalid("inherited-png-reference") }
            // Never hold a ledger gate while entering its immutable source;
            // publication uses the opposite ownership direction.
            return try source.readPNG(alias,offset:offset,length:length)
        }
        defer { gate.unlock() }
        guard let owned=registeredPNGs[ref.captureID],owned.sha256 == ref.sha256 else { throw Failure.invalid("png-reference") }
        if campaignQuota != nil || continuousProvenance != nil {
            guard owned.metadataSHA256 == ref.metadataSHA256,owned.bytes == ref.bytes,
                  (try Self.canonical(owned.metadata)) == (try Self.canonical(ref.metadata)) else { throw Failure.invalid("png-reference") }
            try validateCampaignPNG(owned)
        }
        let bytes = try read(pngName(ref.captureID, suffix: "png"), maximum: Self.maximumExportTemporaryBytes)
        try Self.validatePNG(bytes)
        guard bytes.count == ref.bytes, Self.sha(bytes) == ref.sha256 else { throw Failure.invalid("png-sha") }
        if length == nil { return bytes }
        guard offset >= 0, offset < bytes.count, let count = length, count > 0, count <= 64 * 1024 else {
            throw Failure.invalid("png-range")
        }
        return Data(bytes[offset..<min(bytes.count, offset + count)])
    }
    private func validateCampaignPNG(_ ref:PNGRef) throws {
        let envelope=try read(pngName(ref.captureID,suffix:"json"),maximum:Self.maximumMetadataBytes)
        guard Self.sha(envelope) == ref.metadataSHA256,
              let value=try JSONSerialization.jsonObject(with:envelope) as? [String:Any],
              (try Self.canonical(value)) == envelope,
              let metadata=value["metadata"] as? [String:Any],
              metadata["raw_sha256"] as? String == (registered[ref.captureID]?.rawSHA256 ?? inheritedRawSHA256[ref.captureID]),
              let expected=metadata["raw_sha256"] as? String,Self.isHex(expected,count:64),
              value["png_sha256"] as? String == ref.sha256,Self.unsigned(value["png_bytes"]) == UInt64(ref.bytes) else {
            throw Failure.invalid("png-source-binding")
        }
    }
    // Caller owns this original source gate. A new or read-only recovered
    // sibling may use these fixed references; no pathname is supplied by RPC.
    private func attachInheritedPNGs(to ledger:NG2CycleSpool) throws {
        guard campaignQuota != nil else { return }
        ledger.inheritedPNGSource=self
        ledger.inheritedRawSHA256=Dictionary(uniqueKeysWithValues:registered.values.map {($0.captureID,$0.rawSHA256)})
        var inherited:[UInt64:PNGRef]=[:]
        for id in registeredPNGs.keys.sorted() {
            let ref=registeredPNGs[id]!
            do {
                try validateCampaignPNG(ref)
                let bytes=try read(pngName(id,suffix:"png"),maximum:Self.maximumExportTemporaryBytes)
                try Self.validatePNG(bytes)
                guard bytes.count == ref.bytes,Self.sha(bytes) == ref.sha256 else { throw Failure.invalid("png-sha") }
                inherited[id]=ref
            } catch {
                // Original bytes stay untouched; the diagnostic inventory
                // exposes the bad metadata/PNG. A new valid conversion may
                // use remaining quota, but this file is never called valid.
                diagnosticInterrupted=true
            }
        }
        ledger.inheritedPNGs=inherited
    }
    func artifacts() throws -> [ArtifactRef] {
        gate.lock(); defer { gate.unlock() }
        guard !writable else { throw Failure.invalid("live-snapshot") }
        if snapshotSHA256 == nil { try buildSnapshot() }
        return artifactList
    }
    func readArtifact(id: String, offset: Int, length: Int) throws -> Data {
        gate.lock(); defer { gate.unlock() }
        guard !writable, let ref = artifactMap[id], offset >= 0, length > 0, length <= 64 * 1024,
              offset < ref.bytes || (ref.bytes == 0 && offset == 0) else { throw Failure.invalid("artifact-range") }
        let bytes = try read(ref.name, maximum: Self.maximumExportTemporaryBytes, allowEmpty: true)
        guard bytes.count == ref.bytes, Self.sha(bytes) == ref.sha256 else { throw Failure.invalid("artifact-sha") }
        return Data(bytes[offset..<min(bytes.count, offset + length)])
    }
    // Runtime must first prove terminal + every writer/capture/main drain.
    // This one-way seal grants diagnostic read authority, never game input.
    func sealForRecovery() throws {
        gate.lock(); defer { gate.unlock() }
        writable = false; diagnosticInterrupted = true
        try refreshCampaignUsage()
        if snapshotSHA256 == nil { try buildSnapshot() }
    }
    // A new sibling ledger is used for every explicit recovery export. Failed
    // attempts remain untouched; they cannot strand the original session.
    func createRecoveryExport(owner: String, forceFresh: Bool = false) throws -> NG2CycleSpool {
        gate.lock(); defer { gate.unlock() }
        guard !writable else { throw Failure.invalid("live-recovery") }
        guard !campaignAccountingBlocked else { throw Failure.invalid("campaign-accounting-blocked") }
        if snapshotSHA256 == nil { try buildSnapshot() }
        if !forceFresh, let existing = try matchingRecoveryExports(owner: owner).last(where: {
            !$0.diagnosticInterrupted && $0.manifestRef != nil
        }) { return existing }
        return try newRecoveryExport(owner: owner)
    }
    private func newRecoveryExport(owner: String) throws -> NG2CycleSpool {
        guard !campaignAccountingBlocked else { throw Failure.invalid("campaign-accounting-blocked") }
        try refreshCampaignUsage()
        if campaignQuota != nil || continuousProvenance != nil {
            guard try Self.namespaceIDs(rootURL:supportURL,rootName:"NGG2RecoveryExports").count < 128 else {
                throw Failure.limit("recovery-namespace")
            }
        }
        let exportID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
        let ledger = try NG2CycleSpool(rootURL: supportURL, runID: runID, owner: owner, recover: false,
            rootName: "NGG2RecoveryExports", directoryName: runID + "-" + exportID,exportQuota:campaignQuota)
        try attachInheritedPNGs(to:ledger)
        let provenance: [String: Any] = ["snapshot_sha256": snapshotSHA256!,
            "original_owner_sha256": originalOwnerSHA256 as Any? ?? NSNull(),
            "interrupted": diagnosticInterrupted, "input_authority": false,
            "artifacts": artifactList.map { Self.artifactValue($0) }]
        _ = try ledger.commitRecord(kind: "recovery_source", cycle: 0, payload: provenance)
        return ledger
    }
    func recoveryExports(owner: String) throws -> [NG2CycleSpool] {
        gate.lock(); defer { gate.unlock() }
        guard !writable else { throw Failure.invalid("live-recovery") }
        if snapshotSHA256 == nil { try buildSnapshot() }
        return try matchingRecoveryExports(owner: owner)
    }
    func recoveryReceipt(exportID: String, manifestSHA256: String, archiveSHA256: String? = nil) throws -> RecordRef? {
        gate.lock(); defer { gate.unlock() }
        guard !writable else { throw Failure.invalid("live-recovery") }
        if snapshotSHA256 == nil { try buildSnapshot() }
        for ledger in try matchingRecoveryExports(owner: "read-only-receipt") {
            if let receipt = ledger.recordList.last, receipt.kind == "published",
               receipt.payload["export_id"] as? String == exportID,
               receipt.payload["manifest_sha256"] as? String == manifestSHA256,
               archiveSHA256 == nil || receipt.payload["archive_sha256"] as? String == archiveSHA256 { return receipt }
        }
        return nil
    }
    @discardableResult
    func commitRecoveredPublication(owner: String, exportID: String, manifestSHA256: String, archiveSHA256: String) throws -> RecordRef {
        gate.lock(); defer { gate.unlock() }
        guard !writable else { throw Failure.invalid("live-recovery") }
        if snapshotSHA256 == nil { try buildSnapshot() }
        let ledgers=try matchingRecoveryExports(owner:owner)
        if campaignQuota != nil || continuousProvenance != nil || campaignAccountingBlocked {
            guard !campaignAccountingBlocked,
                  try manifestMatches(exportID:exportID,sha256:manifestSHA256,ledgers:ledgers) else {
                throw Failure.invalid("recovery-publication-manifest")
            }
        }
        for ledger in ledgers {
            if let receipt = ledger.recordList.last, receipt.kind == "published",
               receipt.payload["export_id"] as? String == exportID,
               receipt.payload["manifest_sha256"] as? String == manifestSHA256 {
                guard receipt.payload["archive_sha256"] as? String == archiveSHA256 else { throw Failure.invalid("publication-conflict") }
                return receipt
            }
        }
        let ledger = try newRecoveryExport(owner: owner)
        let receipt=try ledger.commitPublication(exportID: exportID, manifestSHA256: manifestSHA256, archiveSHA256: archiveSHA256)
        campaignQuota?.published(runID:runID)
        return receipt
    }
    private func hasRecoveryPublication() throws -> Bool {
        gate.lock(); defer { gate.unlock() }
        if campaignQuota != nil || continuousProvenance != nil || campaignAccountingBlocked {
            return try verifiedRecoveryPublicationLocked()
        }
        // Preserve the legacy publication boundary outside continuous mode.
        let path = supportURL.appendingPathComponent("NGG2RecoveryExports").path
        var value = stat()
        if lstat(path, &value) != 0 && errno == ENOENT { return false }
        if snapshotSHA256 == nil { try buildSnapshot() }
        var published=false
        try visitMatchingRecoveryExports(owner:"read-only-scan") { ledger in
            if !ledger.diagnosticInterrupted && ledger.recordList.last?.kind == "published" { published=true }
        }
        return published
    }
    // Caller owns this source gate. Candidates already belong to this exact
    // immutable source snapshot; a receipt may live in a different sibling.
    private func manifestMatches(exportID:String,sha256:String,ledgers:[NG2CycleSpool]) throws -> Bool {
        if let ref=manifestRef,ref.exportID == exportID,ref.sha256 == sha256 {
            let bytes=try read("export-"+exportID+".json",maximum:Self.maximumMetadataBytes)
            if bytes.count == ref.bytes && Self.sha(bytes) == sha256 { return true }
        }
        for ledger in ledgers {
            guard let ref=ledger.manifestRef,ref.exportID == exportID,ref.sha256 == sha256 else { continue }
            let bytes=try ledger.readExportManifest(ref)
            if bytes.count == ref.bytes && Self.sha(bytes) == sha256 { return true }
        }
        return false
    }
    private func verifiedOwnPublication() throws -> Bool {
        gate.lock();defer { gate.unlock() }
        guard !diagnosticInterrupted,let receipt=recordList.last,receipt.kind == "published",
              let manifest=manifestRef,Self.validReceipt(receipt.payload),
              receipt.payload["export_id"] as? String == manifest.exportID,
              receipt.payload["manifest_sha256"] as? String == manifest.sha256 else { return false }
        // The archive itself lives on the host. This validates the durable
        // manifest/receipt binding, not a native re-hash of that host ZIP.
        let bytes=try read("export-"+manifest.exportID+".json",maximum:Self.maximumMetadataBytes)
        return bytes.count == manifest.bytes && Self.sha(bytes) == manifest.sha256
    }
    private func verifiedRecoveryPublication() throws -> Bool {
        gate.lock();defer { gate.unlock() }
        return try verifiedRecoveryPublicationLocked()
    }
    private func verifiedRecoveryPublicationLocked() throws -> Bool {
        let path=supportURL.appendingPathComponent("NGG2RecoveryExports").path
        var value=stat()
        if lstat(path,&value) != 0 && errno == ENOENT { return false }
        if snapshotSHA256 == nil { try buildSnapshot() }
        var receipts:[(exportID:String,sha256:String)]=[]
        var manifests:[(directory:String,ref:ManifestRef)]=[]
        try visitMatchingRecoveryExports(owner:"storage-only-publication") { ledger in
            if let ref=ledger.manifestRef { manifests.append((ledger.directoryName,ref)) }
            if !ledger.diagnosticInterrupted,let receipt=ledger.recordList.last,receipt.kind == "published",
               Self.validReceipt(receipt.payload),let exportID=receipt.payload["export_id"] as? String,
               let sha256=receipt.payload["manifest_sha256"] as? String { receipts.append((exportID,sha256)) }
        }
        // Receipt-only siblings may bind a manifest in another matching
        // ledger or the immutable original. Re-read that exact manifest at the
        // same decision boundary without retaining all ledger JSON graphs.
        for receipt in receipts {
            if try manifestMatches(exportID:receipt.exportID,sha256:receipt.sha256,ledgers:[]) { return true }
            for candidate in manifests where candidate.ref.exportID == receipt.exportID && candidate.ref.sha256 == receipt.sha256 {
                let bytes=try readRecoveryManifest(candidate.ref,directory:candidate.directory)
                if bytes.count == candidate.ref.bytes && Self.sha(bytes) == receipt.sha256 { return true }
            }
        }
        return false
    }
    private func matchingRecoveryExports(owner: String) throws -> [NG2CycleSpool] {
        var ledgers:[NG2CycleSpool]=[]
        try visitMatchingRecoveryExports(owner:owner) { ledgers.append($0) }
        return ledgers
    }
    private func readRecoveryManifest(_ ref:ManifestRef,directory:String) throws -> Data {
        let support=open(supportURL.path,O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard support >= 0 else { throw Failure.io("support") };defer { close(support) }
        try Self.validateSupport(support)
        let root=openat(support,"NGG2RecoveryExports",O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard root >= 0 else { throw Failure.io("recovery-root") };defer { close(root) }
        try Self.validateDirectory(root)
        let ledger=openat(root,directory,O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard ledger >= 0 else { throw Failure.io("session") };defer { close(ledger) }
        try Self.validateDirectory(ledger)
        let bytes=try Self.read("export-"+ref.exportID+".json",from:ledger,maximum:Self.maximumMetadataBytes)
        guard bytes.count == ref.bytes,Self.sha(bytes) == ref.sha256 else { throw Failure.invalid("manifest-sha") }
        return bytes
    }
    private func visitMatchingRecoveryExports(owner:String,_ body:(NG2CycleSpool) throws -> Void) throws {
        let support = open(supportURL.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard support >= 0 else { throw Failure.io("support") }; defer { close(support) }
        let root = openat(support, "NGG2RecoveryExports", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        if root < 0 && errno == ENOENT { return }
        guard root >= 0 else { throw Failure.io("recovery-root") }; defer { close(root) }
        try Self.validateDirectory(root)
        let duplicate = dup(root)
        guard duplicate >= 0, let directory = fdopendir(duplicate) else {
            if duplicate >= 0 { close(duplicate) }; throw Failure.io("recovery-enumerate")
        }
        defer { closedir(directory) }; rewinddir(directory)
        var names: [String] = []
        while true {
            errno = 0
            guard let entry = readdir(directory) else {
                if errno != 0 { throw Failure.io("recovery-enumerate") }; break
            }
            let name = withUnsafePointer(to: &entry.pointee.d_name) { pointer in
                pointer.withMemoryRebound(to: CChar.self, capacity: 256) { String(cString: $0) }
            }
            if name == "." || name == ".." { continue }
            guard name.count == 65, name[name.index(name.startIndex, offsetBy: 32)] == "-",
                  Self.isHex(String(name.prefix(32)), count: 32), Self.isHex(String(name.suffix(32)), count: 32),
                  names.count < 128 else { throw Failure.invalid("recovery-entry") }
            let descriptor = openat(root, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard descriptor >= 0 else { throw Failure.invalid("recovery-entry") }
            do { try Self.validateDirectory(descriptor); close(descriptor) } catch { close(descriptor); throw error }
            names.append(name)
        }
        for name in names.sorted() where name.hasPrefix(runID + "-") {
            try Self.releasingTemporaries {
                let ledger = try NG2CycleSpool(rootURL: supportURL, runID: runID, owner: owner, recover: true,
                    verifyRasters: true, rootName: "NGG2RecoveryExports", directoryName: name,exportQuota:campaignQuota)
                try attachInheritedPNGs(to:ledger)
                if !ledger.diagnosticInterrupted,
                   ledger.recordList.first?.kind == "recovery_source",
                   let payload=ledger.recordList.first?.payload,
                   payload["snapshot_sha256"] as? String == snapshotSHA256 {
                    if campaignQuota != nil || continuousProvenance != nil || campaignAccountingBlocked {
                        let expected:Any=originalOwnerSHA256 as Any? ?? NSNull()
                        let actual:Any=payload["original_owner_sha256"] as Any? ?? NSNull()
                        guard (try Self.canonical(["owner":expected])) == (try Self.canonical(["owner":actual])),
                              Self.strictBool(payload["input_authority"]) == false else { return }
                    }
                    try body(ledger)
                }
            }
        }
    }
    var recoveryExportID: String? {
        rootName == "NGG2RecoveryExports" ? String(directoryName.suffix(32)) : nil
    }

    private func writing<T>(export: Bool = false, _ body: () throws -> T) throws -> T {
        gate.lock(); defer { gate.unlock() }
        guard writable && !damaged && (!contentSealed || export) else { throw Failure.readOnly }
        do {
            let result = try body()
            if let quota = campaignQuota {
                try quota.charge(runID: runID, writer: campaignWriter, usage: campaignUsage)
                if let receipt=recordList.last,receipt.kind == "published",let manifest=manifestRef,
                   receipt.payload["export_id"] as? String == manifest.exportID,
                   receipt.payload["manifest_sha256"] as? String == manifest.sha256,
                   try manifestMatches(exportID:manifest.exportID,sha256:manifest.sha256,ledgers:[]) {
                    quota.published(runID:runID)
                }
            }
            return result
        } catch { damaged = true; writable = false; diagnosticInterrupted = true; incompleteEntries = true; throw error }
    }
    private func checkMetadata(_ bytes: Int) throws {
        guard bytes >= 0, bytes <= Self.maximumMetadataBytes - metadataBytes - reservedMetadata else {
            throw Failure.limit("metadata")
        }
    }
    private func checkTrace(_ bytes: Int) throws {
        guard bytes >= 0, bytes <= Self.maximumTraceBytes - traceBytes else { throw Failure.limit("trace") }
    }
    // TEST146, read only: whether `records` trace records of `bytes` in all
    // (each at most 2 MiB) can be written now, with room left for the
    // terminal and the records after it (seal, receipt). A write that would
    // fail marks the Spool damaged, so the runtime asks first and writes
    // only what fits; what does not is named in the terminal record.
    func traceRoom(records: Int, bytes: Int) -> Bool {
        gate.lock(); defer { gate.unlock() }
        guard writable, !damaged, !contentSealed, manifestRef == nil, records >= 0, bytes >= 0,
              !recordList.contains(where: { $0.kind == "terminal" || $0.kind == "published" }),
              recordList.count + records + reservedRecords + 8 <= 512,
              bytes <= Self.maximumTraceBytes - traceBytes else { return false }
        return (try? checkSpace(raw: 0, metadata: 0, trace: bytes)) != nil
    }
    /// TEST166: the condition that refused the next run, in the records of
    /// the run it would have followed.  Best effort: a write that fails marks
    /// the Spool damaged, so without room for it nothing is written.
    func noteStorageAdmission(_ payload: [String: Any], cycle: UInt64) {
        gate.lock()
        let bytes = ((try? Self.canonical(payload))?.count ?? Self.maximumMetadataBytes) + 1024
        let fits = writable && !damaged && !contentSealed && manifestRef == nil
            && !recordList.contains(where: { ["terminal", "published", "storage_admission"].contains($0.kind) })
            && recordList.count + 1 + reservedRecords + 8 <= 512
            && (try? checkMetadata(bytes)) != nil && (try? checkSpace(raw: 0, metadata: bytes)) != nil
        gate.unlock()
        if fits { _ = try? commitRecord(kind: "storage_admission", cycle: cycle, payload: payload) }
    }
    private func consumeFrameCredit(_ captureID: UInt64, bytes: Int,
                                    reservation: IrregularReservation?) throws {
        guard let reservation else {
            guard irregularBudget?.knownCaptureIDs.contains(captureID) != true else {
                throw Failure.invalid("irregular-frame-token")
            }
            return
        }
        guard var budget = irregularBudget, budget.token == reservation, bytes <= 4096 else {
            throw Failure.invalid("irregular-frame-token")
        }
        if budget.knownCaptureIDs.remove(captureID) == nil {
            guard budget.futureRoles > 0 else { throw Failure.limit("irregular-frame-credit") }
            budget.futureRoles -= 1
        }
        irregularBudget = budget
    }
    private func consumeRecordCredit(_ kind: String, bytes: Int, payload: [String: Any],
                                     reservation: IrregularReservation?) throws {
        if let reservation {
            guard var budget = irregularBudget, budget.token == reservation,
                  Self.irregularKinds.contains(kind), budget.records.contains(kind), bytes <= 32768,
                  Self.unsigned(payload["generation"]) == reservation.generation,
                  let status = payload["irregular"] as? [String: Any],
                  Self.unsigned(status["episode_id"]) == reservation.episode else {
                throw Failure.invalid("irregular-record-token")
            }
            budget.records.remove(kind); irregularBudget = budget
        } else if kind.hasPrefix("irregular_") {
            throw Failure.invalid("irregular-record-token")
        } else if var final = finalBudget {
            if kind == "terminal" {
                guard final.terminal, bytes <= 512 * 1024, irregularBudget == nil else {
                    throw Failure.limit("irregular-terminal")
                }
                final.terminal = false
            } else if kind == "published" {
                guard final.receipt, !final.terminal, !final.manifest, manifestRef != nil,
                      bytes <= 8 * 1024, irregularBudget == nil else {
                    throw Failure.limit("irregular-receipt")
                }
                final.receipt = false
            }
            finalBudget = final
        }
    }
    private static func availableBytes(_ descriptor: Int32) throws -> UInt64 {
        #if canImport(Darwin)
        var value = statfs()
        guard fstatfs(descriptor, &value) == 0 else { throw Failure.io("space") }
        let measured = UInt64(value.f_bavail) * UInt64(value.f_bsize)
        #else
        var value = statvfs()
        guard fstatvfs(descriptor, &value) == 0 else { throw Failure.io("space") }
        let measured = UInt64(value.f_bavail) * UInt64(value.f_frsize)
        #endif
        #if NG2_RUNTIME_HOST_TEST
        return NG2CycleSpoolTestHooks.availableBytes ?? measured
        #else
        return measured
        #endif
    }
    private static func namespaceIDs(rootURL: URL,rootName:String = "NGG2Cycles") throws -> Set<String> {
        let support = open(rootURL.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard support >= 0 else { throw Failure.io("support") }; defer { close(support) }
        try validateSupport(support)
        guard rootName == "NGG2Cycles" || rootName == "NGG2RecoveryExports" else { throw Failure.invalid("namespace") }
        let fd = openat(support, rootName, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        if fd < 0 && errno == ENOENT { return [] }
        guard fd >= 0 else { throw Failure.io("root") }; defer { close(fd) }
        try validateDirectory(fd)
        let duplicate = dup(fd)
        guard duplicate >= 0, let directory = fdopendir(duplicate) else {
            if duplicate >= 0 { close(duplicate) }; throw Failure.io("enumerate")
        }
        defer { closedir(directory) }; rewinddir(directory)
        var names: Set<String> = []
        while true {
            errno = 0
            guard let entry = readdir(directory) else {
                if errno != 0 { throw Failure.io("enumerate-read") }; break
            }
            let name = withUnsafePointer(to: &entry.pointee.d_name) { pointer in
                pointer.withMemoryRebound(to: CChar.self, capacity: 256) { String(cString: $0) }
            }
            if name == "." || name == ".." { continue }
            let valid=rootName == "NGG2Cycles" ? isHex(name,count:32) :
                (name.count == 65 && name[name.index(name.startIndex,offsetBy:32)] == "-"
                    && isHex(String(name.prefix(32)),count:32) && isHex(String(name.suffix(32)),count:32))
            guard valid,names.count < 128 else { throw Failure.invalid("session-entry") }
            let child = openat(fd, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard child >= 0 else { throw Failure.invalid("session-entry") }
            do { try validateDirectory(child); close(child) } catch { close(child); throw error }
            names.insert(name)
        }
        return names
    }
    private static func continuousIdentity(_ provenance: [String: Any]) ->
        (root: String, index: Int, predecessor: String?, started: UInt64, deadline: UInt64)? {
        #if NG2_RUNTIME_HOST_TEST
        let duration=min(NG2CycleSpoolTestHooks.campaignDurationNS ?? 2_880_000_000_000,2_880_000_000_000)
        #else
        let duration:UInt64 = 2_880_000_000_000
        #endif
        guard duration > 0,let value = provenance["continuous_campaign"] as? [String: Any],
              Set(value.keys) == ["schema", "root_id", "index", "predecessor_id", "root_started_ns", "root_deadline_ns"],
              value["schema"] as? String == "ngg2-continuous-child-v1",
              let root = value["root_id"] as? String, isHex(root, count: 32),
              let index = unsigned(value["index"]), index < 128,
              let started = unsigned(value["root_started_ns"]), started > 0,
              started < UInt64(Int64.max) - duration,
              let deadline = unsigned(value["root_deadline_ns"]), deadline == started + duration else { return nil }
        let predecessor = value["predecessor_id"] as? String
        guard (index == 0 ? value["predecessor_id"] is NSNull : predecessor.map({ isHex($0,count:32) }) == true) else { return nil }
        return (root, Int(index), predecessor, started, deadline)
    }
    private static func reservationValue(_ value: [String: Any]) -> Reservation? {
        guard Set(value.keys) == ["schema", "root_id", "run_id", "index", "predecessor_id", "token_id", "slot_bytes"],
              value["schema"] as? String == "ngg2-continuation-reservation-v1",
              let root = value["root_id"] as? String, isHex(root,count:32),
              let run = value["run_id"] as? String, isHex(run,count:32),
              let token = value["token_id"] as? String, isHex(token,count:32),
              let index = unsigned(value["index"]), index < 128,
              let slot = unsigned(value["slot_bytes"]),
              slot == UInt64(CampaignQuota.slotBytes) || slot == UInt64(CampaignQuota.previousSlotBytes) else { return nil }
        let predecessor = value["predecessor_id"] as? String
        guard (index == 0 ? value["predecessor_id"] is NSNull : predecessor.map({ isHex($0,count:32) }) == true) else { return nil }
        return Reservation(tokenID:token,rootID:root,runID:run,index:Int(index),predecessorID:predecessor)
    }
    private func refreshCampaignUsage() throws {
        guard let quota=campaignQuota else { return }
        try quota.charge(runID:runID,writer:campaignWriter,usage:try storedUsage())
        if rootName == "NGG2Cycles" {
            for name in try Self.namespaceIDs(rootURL:supportURL,rootName:"NGG2RecoveryExports").sorted()
                where name.hasPrefix(runID+"-") {
                let ledger=try NG2CycleSpool(rootURL:supportURL,runID:runID,owner:"storage-only-failed-ledger",
                    recover:true,verifyRasters:false,rootName:"NGG2RecoveryExports",directoryName:name,
                    attachCampaignRecovery:false)
                try quota.charge(runID:runID,writer:ledger.campaignWriter,usage:try ledger.storedUsage())
            }
        }
    }
    private func storedUsage() throws -> CampaignUsage {
        try artifactEntries(hashes:false).reduce(CampaignUsage()) { current,ref in
            var value=current
            switch ref.role {
            case "raw":value.raw += ref.bytes
            case "png":value.png += ref.bytes
            case "uncommitted":value.temporary += ref.bytes
            case "trace":value.trace += ref.bytes
            default:value.metadata += ref.bytes
            }
            return value
        }
    }
    private func recoveryFacts() -> RecoveryFacts {
        let identity=continuousProvenance.flatMap { Self.continuousIdentity($0) }
        let next=recordList.first(where:{$0.kind == "continuation_seal"})?.payload["next_run_id"] as? String
        let successors=recordList.compactMap { ref -> Reservation? in
            guard ref.kind == "continuation_reservation" else { return nil }
            return Self.reservationValue(ref.payload)
        }.filter { $0.runID == next }
        let header=(try? read("session.json",maximum:Self.maximumMetadataBytes)).flatMap {
            Self.validSessionHeader($0,runID:runID)
        }
        let provenance=header?["provenance"] as? [String:Any]
        return RecoveryFacts(identity:identity,sealed:contentSealed,nextRunID:next,successors:successors,
            hasMarkers:recordList.contains(where:{$0.kind == "continuation_reservation" || $0.kind == "continuation_seal"}),
            continuousHeader:provenance?["continuous_campaign"] != nil,
            usage:Result { try storedUsage() },ownPublication:Result { try verifiedOwnPublication() })
    }
    private static func recoveryScan(rootURL:URL,ids:[String],current:NG2CycleSpool? = nil) throws -> RecoveryScan {
        var facts:[String:RecoveryFacts]=[:]
        for id in ids {
            facts[id]=try releasingTemporaries {
                if let current,id == current.runID { return current.recoveryFacts() }
                let source=try NG2CycleSpool(rootURL:rootURL,runID:id,owner:"storage-only-scan",recover:true,
                    verifyRasters:false,attachCampaignRecovery:false)
                return source.recoveryFacts()
            }
        }
        return RecoveryScan(facts)
    }
    private func restoreCampaignAccounting(scan supplied:RecoveryScan? = nil) throws {
        if continuousProvenance == nil,
           let bytes=try? read("session.json",maximum:Self.maximumMetadataBytes),
           let header=Self.validSessionHeader(bytes,runID:runID),
           let provenance=header["provenance"] as? [String:Any],provenance["continuous_campaign"] == nil {
            return // The legacy intact-session accounting path is unchanged.
        }
        let scan:RecoveryScan
        if let supplied { scan=supplied }
        else { scan=try Self.recoveryScan(rootURL:supportURL,
            ids:Self.namespaceIDs(rootURL:supportURL).sorted(),current:self) }
        // A saved seal/link proves storage membership only, including a child
        // whose session write failed. No header, token or clock is repaired.
        guard let identity=scan.identities[runID] else {
            if continuousProvenance != nil || scan.facts[runID]?.hasMarkers == true
                || scan.facts[runID]?.continuousHeader == true {
                throw Failure.invalid("campaign-recovery-unresolved")
            }
            return
        }
        guard !scan.conflictedRoots.contains(identity.root) else { throw Failure.invalid("campaign-recovery-link-conflict") }
        if let cached=scan.quotas[identity.root] { campaignQuota=try cached.get();return }
        let result=Result<CampaignQuota,Error> { try restoreCampaignQuota(identity:identity,scan:scan) }
        scan.quotas[identity.root]=result
        campaignQuota=try result.get()
    }
    private func restoreCampaignQuota(identity:RecoveryIdentity,scan:RecoveryScan) throws -> CampaignQuota {
        let key=supportURL.standardizedFileURL.path + "/" + identity.root
        Self.recoveredQuotaGate.lock();defer { Self.recoveredQuotaGate.unlock() }
        if let cached=Self.recoveredQuotas[key]?.value { return cached }
        let quota=try CampaignQuota(rootURL:supportURL,rootID:identity.root,owner:"storage-only-recovery",storageOnly:true)
        for (id,child) in scan.identities where child.root == identity.root {
            guard child.started == identity.started && child.deadline == identity.deadline else {
                throw Failure.invalid("campaign-recovery-time")
            }
            let source=scan.facts[id]
            let published=try source?.ownPublication.get() ?? false
            try quota.restore(runID:id,identity:child,writer:"NGG2Cycles/"+id,
                usage:try source?.usage.get() ?? CampaignUsage(),published:published)
        }
        for name in try Self.namespaceIDs(rootURL:supportURL,rootName:"NGG2RecoveryExports").sorted() {
            let id=String(name.prefix(32))
            guard scan.identities[id]?.root == identity.root else { continue }
            try Self.releasingTemporaries {
                let ledger=try NG2CycleSpool(rootURL:supportURL,runID:id,owner:"storage-only-ledger-scan",recover:true,
                    verifyRasters:false,rootName:"NGG2RecoveryExports",directoryName:name,attachCampaignRecovery:false)
                try quota.charge(runID:id,writer:ledger.campaignWriter,usage:try ledger.storedUsage())
            }
        }
        for (id,child) in scan.identities where child.root == identity.root && scan.facts[id] != nil {
            // Preserve the original proof phase before assigning this quota to
            // the source. The outer publication check still runs after attach.
            let published=try Self.releasingTemporaries { () throws -> Bool in
                if id == runID { return try verifiedRecoveryPublication() }
                let source=try NG2CycleSpool(rootURL:supportURL,runID:id,owner:"storage-only-publication-scan",recover:true,
                    verifyRasters:false,attachCampaignRecovery:false)
                return try source.verifiedRecoveryPublication()
            }
            if published { quota.published(runID:id) }
        }
        Self.recoveredQuotas[key]=WeakCampaignQuota(quota)
        return quota
    }
    private func checkSpace(raw: Int, metadata requested: Int, png: Int = 0, trace: Int = 0) throws {
        if let quota = campaignQuota {
            try quota.check(runID: runID, writer: campaignWriter,
                usage: CampaignUsage(raw: registered.count * Self.rasterBytes + raw,
                    metadata: metadataBytes + requested, png: pngBytes + png, trace: traceBytes + trace))
            return
        }

        #if canImport(Darwin)
        var value = statfs()
        guard fstatfs(directoryFD, &value) == 0 else { throw Failure.io("space") }
        let measuredAvailable = UInt64(value.f_bavail) * UInt64(value.f_bsize)
        #else
        var value = statvfs()
        guard fstatvfs(directoryFD, &value) == 0 else { throw Failure.io("space") }
        let measuredAvailable = UInt64(value.f_bavail) * UInt64(value.f_frsize)
        #endif
        #if NG2_RUNTIME_HOST_TEST
        let available = NG2CycleSpoolTestHooks.availableBytes ?? measuredAvailable
        #else
        let available = measuredAvailable
        #endif
        let futureRaw = reservedRawSlots * Self.rasterBytes
        let futurePNG = finalBudget?.manifest == true ? Self.maximumPNGBytes - pngBytes : 0
        let reserve = UInt64(raw + futureRaw + futurePNG + trace
                             + max(requested, Self.maximumMetadataBytes - metadataBytes)
                             + Self.maximumExportTemporaryBytes)
        guard available >= reserve else { throw Failure.limit("space") }
    }
    private func boundary(_ name: String) throws {
        #if NG2_RUNTIME_HOST_TEST
        if NG2CycleSpoolTestHooks.beforeBoundary?(name) == false { throw Failure.io("injected-" + name) }
        #endif
    }
    private func atomic(_ bytes: Data, name: String) throws {
        guard let quota=campaignQuota else { try atomicBytes(bytes,name:name);return }
        // Re-stat this writer between atomics too: publication-pending and a
        // prior failed part may have changed inside the same writing body.
        try quota.reserveAtomic(runID:runID,writer:campaignWriter,usage:try storedUsage(),bytes:bytes.count)
        do {
            try atomicBytes(bytes,name:name)
            try quota.completeAtomic(runID:runID,writer:campaignWriter,usage:try storedUsage())
        } catch {
            // A failed part stays on disk as evidence. Preserve its physical
            // charge before the caller seals this writer for recovery.
            if let usage=try? storedUsage() { try? quota.completeAtomic(runID:runID,writer:campaignWriter,usage:usage) }
            throw error
        }
    }
    private func atomicBytes(_ bytes: Data, name: String) throws {
        let part = ".part-" + UUID().uuidString.lowercased()
        try boundary("part_open")
        let descriptor = openat(directoryFD, part, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
        guard descriptor >= 0 else { throw Failure.io("part-open") }
        defer { close(descriptor) }
        var value = stat()
        guard fstat(descriptor, &value) == 0, Self.regular(value), value.st_nlink == 1,
              value.st_uid == getuid(), value.st_mode & 0o077 == 0 else { throw Failure.invalid("part") }
        try bytes.withUnsafeBytes { raw in
            guard let base = raw.baseAddress else { throw Failure.invalid("empty-write") }
            var offset = 0
            while offset < raw.count {
                try boundary("write")
                var length = raw.count - offset
                #if NG2_RUNTIME_HOST_TEST
                if let limit = NG2CycleSpoolTestHooks.writeLimit { length = min(length, max(0, limit)) }
                #endif
                let written = write(descriptor, base.advanced(by: offset), length)
                if written < 0 && errno == EINTR { continue }
                guard written > 0 else { throw Failure.io("write") }
                offset += written
            }
        }
        try boundary("file_sync")
        guard fsync(descriptor) == 0 else { throw Failure.io("file-sync") }
        try boundary("rename")
        #if canImport(Darwin)
        guard renameatx_np(directoryFD, part, directoryFD, name, UInt32(RENAME_EXCL)) == 0 else {
            if errno == EEXIST { throw Failure.collision }
            throw Failure.io("rename")
        }
        #else
        // Host portability: link creates an exclusive final name, then retire
        // the part. iOS uses the atomic no-replace rename above.
        guard linkat(directoryFD, part, directoryFD, name, 0) == 0 else { throw Failure.io("rename") }
        guard unlinkat(directoryFD, part, 0) == 0 else { throw Failure.io("part-unlink") }
        #endif
        try boundary("directory_sync")
        guard fsync(directoryFD) == 0 else { throw Failure.io("directory-sync") }
    }
    private func read(_ name: String, maximum: Int, allowEmpty: Bool = false) throws -> Data {
        try Self.read(name,from:directoryFD,maximum:maximum,allowEmpty:allowEmpty)
    }
    private static func checkedFile(_ name:String,from directoryFD:Int32,maximum:Int,allowEmpty:Bool) throws -> (Int32,Int) {
        let descriptor = openat(directoryFD, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
        guard descriptor >= 0 else { throw Failure.io("read-open") }
        var value = stat()
        guard fstat(descriptor, &value) == 0, Self.regular(value), value.st_nlink == 1,
              value.st_uid == getuid(), value.st_mode & 0o077 == 0,
              (value.st_size > 0 || (allowEmpty && value.st_size == 0)), value.st_size <= maximum else {
            close(descriptor);throw Failure.invalid("read-file")
        }
        return (descriptor,Int(value.st_size))
    }
    private static func verifyReadIdentity(_ fd: Int32, expected: [String: Any]?, allowTimeChange: Bool = false) throws {
        guard let expected else { return }
        var actual = try RetentionStore.attributes(fd)
        if allowTimeChange {
            // The active publication read authorizes only a no-replace rename and
            // must authenticate its bytes independently. Quarantine pins full stat
            // before and after reads and rechecks the name immediately before unlink.
            actual["ctime_s"] = expected["ctime_s"]
            actual["ctime_ns"] = expected["ctime_ns"]
        }
        if !HandoverStore.equal(actual, expected) {
            throw Failure.invalid("retention-remount-file-changed")
        }
    }
    private static func read(_ name:String,from directoryFD:Int32,maximum:Int,allowEmpty:Bool = false,
                             expected: [String: Any]? = nil, allowTimeChange: Bool = false) throws -> Data {
        #if NG2_RUNTIME_HOST_TEST
        if NG2CycleSpoolTestHooks.beforeContentRead?(name) == false { throw Failure.io("injected-content-read") }
        #endif
        let (descriptor,size)=try checkedFile(name,from:directoryFD,maximum:maximum,allowEmpty:allowEmpty)
        defer { close(descriptor) }
        try verifyReadIdentity(descriptor, expected: expected, allowTimeChange: allowTimeChange)
        var bytes = Data(count: size)
        try bytes.withUnsafeMutableBytes { raw in
            var offset = 0
            while offset < raw.count {
                let count = Self.readBytes(descriptor, raw.baseAddress!.advanced(by: offset), raw.count - offset)
                if count < 0 && errno == EINTR { continue }
                guard count > 0 else { throw Failure.io("read-short") }
                offset += count
            }
        }
        var tail: UInt8 = 0
        guard Self.readBytes(descriptor, &tail, 1) == 0 else { throw Failure.invalid("read-growth") }
        try verifyReadIdentity(descriptor, expected: expected, allowTimeChange: allowTimeChange)
        return bytes
    }
    private func artifactSHA256(_ name:String) throws -> String {
        try Self.artifactSHA256(name, from: directoryFD, expected: nil)
    }
    private static func artifactSHA256(_ name:String, from directoryFD: Int32, expected: [String: Any]?) throws -> String {
        #if NG2_RUNTIME_HOST_TEST
        if NG2CycleSpoolTestHooks.beforeContentRead?(name) == false { throw Failure.io("injected-content-read") }
        #endif
        let (descriptor,size)=try Self.checkedFile(name,from:directoryFD,
            maximum:Self.maximumExportTemporaryBytes,allowEmpty:true)
        defer { close(descriptor) }
        try verifyReadIdentity(descriptor, expected: expected)
        var buffer = Data(count: 64 * 1024)
        var digest=SHA256(),offset=0
        try buffer.withUnsafeMutableBytes { raw in
            while offset < size {
                let count=Self.readBytes(descriptor,raw.baseAddress!,min(raw.count,size-offset))
                if count < 0 && errno == EINTR { continue }
                guard count > 0 else { throw Failure.io("read-short") }
                digest.update(bufferPointer:UnsafeRawBufferPointer(start:raw.baseAddress,count:count))
                offset += count
            }
        }
        var tail:UInt8=0
        guard Self.readBytes(descriptor,&tail,1) == 0 else { throw Failure.invalid("read-growth") }
        try verifyReadIdentity(descriptor, expected: expected)
        return digest.finalize().map { String(format:"%02x",$0) }.joined()
    }
    private func loadRegistered(verifyRasters: Bool) throws {
        let headerBytes = try read("session.json", maximum: Self.maximumMetadataBytes)
        guard let header = try JSONSerialization.jsonObject(with: headerBytes) as? [String: Any],
              Set(header.keys) == ["schema", "run_id", "owner_sha256", "raster_bytes", "maximum_frames", "provenance"],
              header["schema"] as? String == "ngg2-cycle-spool-v1", header["run_id"] as? String == runID,
              Self.unsigned(header["raster_bytes"]) == UInt64(Self.rasterBytes),
              Self.unsigned(header["maximum_frames"]) == UInt64(Self.maximumFrames),
              header["provenance"] is [String: Any],
              let originalOwner = header["owner_sha256"] as? String, Self.isHex(originalOwner, count: 64),
              try Self.canonical(header) == headerBytes else { throw Failure.invalid("session-header") }
        // Recovery is read only. Runtime authenticates the current same-device
        // owner; the original owner digest remains evidence provenance.
        ownerSHA256 = originalOwner
        committedSessionSHA256 = Self.sha(headerBytes)
        nativeProfile = (header["provenance"] as? [String: Any])?["native_profile"] as? String
        if let provenance=header["provenance"] as? [String:Any],provenance["continuous_campaign"] != nil {
            guard Self.continuousIdentity(provenance) != nil else { throw Failure.invalid("continuous-provenance") }
            continuousProvenance = provenance
        }
        metadataBytes = headerBytes.count
        let names = try entryNames()
        for name in names.sorted() {
            var entry = stat()
            guard fstatat(directoryFD, name, &entry, AT_SYMLINK_NOFOLLOW) == 0,
                  Self.regular(entry), entry.st_uid == getuid(), entry.st_nlink == 1,
                  entry.st_mode & 0o077 == 0 else { throw Failure.invalid("directory-file") }
            if name == "session.json" { continue }
            if name.hasPrefix(".part-") || name == ".publication-pending" { incompleteEntries = true; continue }
            if name.hasSuffix(".rgba") {
                guard name.hasPrefix("frame-"), name.count == 27,
                      Self.isHex(String(name.dropFirst(6).prefix(16)), count: 16),
                      entry.st_size == Self.rasterBytes else { throw Failure.invalid("orphan-raster") }
                if !names.contains(String(name.dropLast(4)) + "json") { incompleteEntries = true }
                continue
            }
            if name.hasPrefix("png-"), name.hasSuffix(".png") {
                guard name.count == 24, Self.isHex(String(name.dropFirst(4).prefix(16)), count: 16),
                      entry.st_size > 0, entry.st_size <= Self.maximumExportTemporaryBytes else { throw Failure.invalid("png-file") }
                if !names.contains(String(name.dropLast(3)) + "json") { incompleteEntries = true }
                continue
            }
            if name.hasPrefix("frame-"), name.hasSuffix(".json") {
                let bytes = try read(name, maximum: Self.maximumMetadataBytes)
                guard let value = try JSONSerialization.jsonObject(with: bytes) as? [String: Any],
                      Set(value.keys) == ["schema", "run_id", "capture_id", "raw_sha256", "raw_bytes", "metadata"],
                      value["schema"] as? String == "ngg2-cycle-frame-v1", value["run_id"] as? String == runID,
                      let id = Self.unsigned(value["capture_id"]),
                      let rawHash = value["raw_sha256"] as? String, Self.isHex(rawHash, count: 64),
                      Self.unsigned(value["raw_bytes"]) == UInt64(Self.rasterBytes),
                      value["metadata"] is [String: Any], try Self.canonical(value) == bytes else { throw Failure.invalid("frame-metadata") }
                guard id > 0, id < UInt64(Int64.max), name == frameName(id, suffix: "json"),
                      names.contains(frameName(id, suffix: "rgba")),
                      registered[id] == nil, registered.count < Self.maximumFrames else { throw Failure.invalid("frame-identity") }
                if verifyRasters {
                    let raw = try read(frameName(id, suffix: "rgba"), maximum: Self.rasterBytes)
                    try Self.validateRGBA(raw)
                    guard Self.sha(raw) == rawHash else { throw Failure.invalid("raster-sha") }
                }
                registered[id] = FrameRef(captureID: id, rawSHA256: rawHash, bytes: Self.rasterBytes,
                                           metadataSHA256: Self.sha(bytes))
                metadataBytes += bytes.count
            } else if name.hasPrefix("png-"), name.hasSuffix(".json") {
                let bytes = try read(name, maximum: Self.maximumMetadataBytes)
                guard let value = try JSONSerialization.jsonObject(with: bytes) as? [String: Any],
                      Set(value.keys) == ["schema", "run_id", "capture_id", "png_sha256", "png_bytes", "metadata"],
                      value["schema"] as? String == "ngg2-cycle-png-v1", value["run_id"] as? String == runID,
                      let id = Self.unsigned(value["capture_id"]), id > 0, id < UInt64(Int64.max),
                      let digest = value["png_sha256"] as? String, Self.isHex(digest, count: 64),
                      let size = Self.unsigned(value["png_bytes"]), size > 0, size <= UInt64(Self.maximumExportTemporaryBytes),
                      let metadata = value["metadata"] as? [String: Any], try Self.canonical(value) == bytes,
                      name == pngName(id, suffix: "json"), names.contains(pngName(id, suffix: "png")),
                      registeredPNGs[id] == nil, registeredPNGs.count < Self.maximumFrames,
                      Int(size) <= Self.maximumPNGBytes - pngBytes else { throw Failure.invalid("png-metadata") }
                if verifyRasters {
                    let png = try read(pngName(id, suffix: "png"), maximum: Self.maximumExportTemporaryBytes)
                    try Self.validatePNG(png)
                    guard png.count == Int(size), Self.sha(png) == digest else { throw Failure.invalid("png-sha") }
                }
                registeredPNGs[id] = PNGRef(captureID: id, sha256: digest, bytes: Int(size),
                                           metadataSHA256: Self.sha(bytes), metadata: metadata)
                pngBytes += Int(size); metadataBytes += bytes.count
            } else if name.hasPrefix("export-"), name.hasSuffix(".json") {
                let id = String(name.dropFirst(7).dropLast(5))
                let bytes = try read(name, maximum: Self.maximumMetadataBytes)
                guard Self.isHex(id, count: 32), manifestRef == nil,
                      (try? JSONSerialization.jsonObject(with: bytes)) is [String: Any] else { throw Failure.invalid("export-manifest") }
                manifestRef = ManifestRef(exportID: id, sha256: Self.sha(bytes), bytes: bytes.count)
                metadataBytes += bytes.count
            } else if name.hasPrefix("record-"), name.hasSuffix(".json") {
                let bytes = try read(name, maximum: Self.maximumMetadataBytes)
                guard let value = try JSONSerialization.jsonObject(with: bytes) as? [String: Any],
                      Set(value.keys) == ["schema", "run_id", "sequence", "kind", "cycle", "previous", "payload"],
                      value["schema"] as? String == "ngg2-cycle-record-v1", value["run_id"] as? String == runID,
                      let encodedSequence = Self.unsigned(value["sequence"]), encodedSequence == UInt64(recordList.count + 1),
                      let kind = value["kind"] as? String, Self.validKind(kind),
                      let cycle = Self.unsigned(value["cycle"]), cycle < UInt64(Int64.max),
                      let payload = value["payload"] as? [String: Any],
                      (value["previous"] as? String) == recordList.last?.sha256,
                      (recordList.isEmpty ? value["previous"] is NSNull : value["previous"] is String),
                      name == recordName(Int(encodedSequence), kind), try Self.canonical(value) == bytes,
                      recordList.last?.kind != "published",
                      kind != "published" || Self.validReceipt(payload) else { throw Failure.invalid("record-chain") }
                if contentSealed && kind != "published" { throw Failure.invalid("sealed-control-record") }
                if kind == "continuation_reservation", continuousProvenance != nil {
                    guard let token=Self.reservationValue(payload),let provenance=continuousProvenance,
                          let identity=Self.continuousIdentity(provenance),token.rootID == identity.root,
                          token.index == identity.index+1,token.predecessorID == runID else {
                        throw Failure.invalid("continuation-reservation")
                    }
                }
                if kind == "continuation_seal", continuousProvenance != nil {
                    guard try validContinuationSeal(payload,prior:recordList.last) else { throw Failure.invalid("continuation-seal") }
                    contentSealed = true
                }
                if kind == Self.traceKind {
                    // Trace parts come before the terminal; the terminal names them.
                    guard recordList.last?.kind != "terminal" else { throw Failure.invalid("trace-record") }
                }
                recordList.append(RecordRef(sequence: Int(encodedSequence), kind: kind, cycle: cycle,
                    sha256: Self.sha(bytes), previous: value["previous"] as? String,
                    payload: Self.retainedPayload(kind, payload)))
                if kind == Self.traceKind { traceBytes += bytes.count } else { metadataBytes += bytes.count }
            } else { throw Failure.invalid("directory-entry") }
            guard metadataBytes <= Self.maximumMetadataBytes else { throw Failure.limit("metadata") }
            guard traceBytes <= Self.maximumTraceBytes else { throw Failure.limit("trace") }
        }
    }
    private func frameName(_ id: UInt64, suffix: String) -> String {
        String(format: "frame-%016llx.", id) + suffix
    }
    private func pngName(_ id: UInt64, suffix: String) -> String {
        String(format: "png-%016llx.", id) + suffix
    }
    private func recordName(_ sequence: Int, _ kind: String) -> String {
        String(format: "record-%04d-", sequence) + kind + ".json"
    }
    private static func sha(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
    private static func readBytes(_ descriptor: Int32, _ buffer: UnsafeMutableRawPointer, _ count: Int) -> Int {
        #if canImport(Darwin)
        return Darwin.read(descriptor, buffer, count)
        #else
        return Glibc.read(descriptor, buffer, count)
        #endif
    }
    private static func canonical(_ value: [String: Any]) throws -> Data {
        guard JSONSerialization.isValidJSONObject(value) else { throw Failure.invalid("json") }
        return try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .withoutEscapingSlashes])
    }
    private static func isHex(_ value: String, count: Int) -> Bool {
        value.utf8.count == count && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
    private static func unsigned(_ value: Any?) -> UInt64? {
        guard let number = value as? NSNumber,
              ["s", "i", "l", "q", "S", "I", "L", "Q"].contains(String(cString: number.objCType)),
              number.int64Value >= 0 else { return nil }
        return number.uint64Value
    }
    // A trace record keeps only its small fields in memory; its parts stay
    // on disk (the record SHA binds them) until the export reads the file.
    static func retainedPayload(_ kind: String, _ payload: [String: Any]) -> [String: Any] {
        kind == traceKind ? payload.filter { $0.key != "parts" } : payload
    }
    static func traceRecordName(_ name: String) -> Bool {
        let suffix = "-" + traceKind + ".json"
        guard name.hasPrefix("record-"), name.hasSuffix(suffix),
              name.count == 7 + 4 + suffix.count else { return false }
        return name.dropFirst(7).prefix(4).allSatisfy { $0.isASCII && $0.isNumber }
    }
    private static func validKind(_ value: String) -> Bool {
        !value.isEmpty && value.utf8.count <= 32 && value.utf8.allSatisfy { (97...122).contains($0) || $0 == 45 || $0 == 95 }
    }
    private static func validReceipt(_ payload: [String: Any]) -> Bool {
        guard Set(payload.keys) == ["export_id", "manifest_sha256", "archive_sha256"],
              let exportID = payload["export_id"] as? String, isHex(exportID, count: 32),
              let manifest = payload["manifest_sha256"] as? String, isHex(manifest, count: 64),
              let archive = payload["archive_sha256"] as? String, isHex(archive, count: 64) else { return false }
        return true
    }
    private static func validSessionHeader(_ bytes: Data, runID: String) -> [String: Any]? {
        guard let value = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
              Set(value.keys) == ["schema", "run_id", "owner_sha256", "raster_bytes", "maximum_frames", "provenance"],
              value["schema"] as? String == "ngg2-cycle-spool-v1", value["run_id"] as? String == runID,
              let owner = value["owner_sha256"] as? String, isHex(owner, count: 64),
              unsigned(value["raster_bytes"]) == UInt64(rasterBytes),
              unsigned(value["maximum_frames"]) == UInt64(maximumFrames),
              value["provenance"] is [String: Any], (try? canonical(value)) == bytes else { return nil }
        if let provenance=value["provenance"] as? [String:Any],provenance["continuous_campaign"] != nil,
            continuousIdentity(provenance) == nil { return nil }
        if let provenance=value["provenance"] as? [String:Any],let identity=continuousIdentity(provenance),
            (identity.index == 0 ? identity.root != runID : identity.predecessor == runID) { return nil }
        return value
    }
    private static func regular(_ value: stat) -> Bool { value.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG) }
    private static func directory(_ value: stat) -> Bool { value.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR) }
    // Match the original OS-provided Application Support boundary. Its
    // enclosing app container is private; only our own child namespaces must
    // have mode0700. Do not reject an existing system-created support mode.
    private static func validateSupport(_ descriptor: Int32) throws {
        var value = stat()
        guard fstat(descriptor,&value) == 0,directory(value),value.st_uid == getuid() else {
            throw Failure.invalid("support")
        }
    }
    private static func validateDirectory(_ descriptor: Int32) throws {
        var value = stat()
        guard fstat(descriptor, &value) == 0, directory(value), value.st_uid == getuid(),
              value.st_mode & 0o077 == 0 else { throw Failure.invalid("directory") }
    }
    private static func validateRGBA(_ rgba: Data) throws {
        guard rgba.count == rasterBytes else { throw Failure.invalid("raster-size") }
        // Two pixels at a time: the alpha of both is in one mask.
        let opaque = rgba.withUnsafeBytes { raw -> Bool in
            let mask = UInt64(littleEndian: 0xff00_0000_ff00_0000)
            var all = mask
            for offset in stride(from: 0, to: raw.count, by: 8) { all &= raw.loadUnaligned(fromByteOffset: offset, as: UInt64.self) }
            return all == mask
        }
        guard opaque else { throw Failure.invalid("raster-alpha") }
    }
    private static func validatePNG(_ png: Data) throws {
        guard png.count >= 45, png.count <= maximumExportTemporaryBytes,
              Array(png.prefix(8)) == [137, 80, 78, 71, 13, 10, 26, 10] else { throw Failure.invalid("png-header") }
        let valid = png.withUnsafeBytes { raw -> Bool in
            let p = raw.bindMemory(to: UInt8.self)
            func u32(_ i: Int) -> UInt32 {
                UInt32(p[i]) << 24 | UInt32(p[i+1]) << 16 | UInt32(p[i+2]) << 8 | UInt32(p[i+3])
            }
            return u32(8) == 13 && p[12] == 73 && p[13] == 72 && p[14] == 68 && p[15] == 82
                && u32(16) == UInt32(width) && u32(20) == UInt32(height) && p[24] == 8
                && (p[25] == 2 || p[25] == 6) && p[26] == 0 && p[27] == 0 && p[28] == 0
        }
        guard valid else { throw Failure.invalid("png-geometry") }
    }

    private func entryNames() throws -> [String] {
        let duplicate = dup(directoryFD)
        guard duplicate >= 0, let directory = fdopendir(duplicate) else {
            if duplicate >= 0 { close(duplicate) }; throw Failure.io("enumerate")
        }
        defer { closedir(directory) }; rewinddir(directory)
        var names: [String] = []
        while true {
            errno = 0
            guard let entry = readdir(directory) else {
                if errno != 0 { throw Failure.io("enumerate-read") }; break
            }
            let name = withUnsafePointer(to: &entry.pointee.d_name) { pointer in
                pointer.withMemoryRebound(to: CChar.self, capacity: 256) { String(cString: $0) }
            }
            if name != "." && name != ".." { names.append(name) }
            guard names.count <= 1024 else { throw Failure.limit("directory-entries") }
        }
        return names.sorted()
    }
    private static func validArtifactName(_ name: String) -> Bool {
        if name == "session.json" || name == ".publication-pending" { return true }
        if name.hasPrefix(".part-") {
            let token = String(name.dropFirst(6))
            return token.count == 36 && token == token.lowercased() && UUID(uuidString: token) != nil
        }
        if name.hasPrefix("frame-") {
            return ["json", "rgba"].contains(String(name.suffix(4))) && name.count == 27
                && name[name.index(name.startIndex, offsetBy: 22)] == "."
                && isHex(String(name.dropFirst(6).prefix(16)), count: 16)
        }
        if name.hasPrefix("png-") {
            let suffix = name.hasSuffix(".png") ? 4 : (name.hasSuffix(".json") ? 5 : 0)
            return suffix > 0 && name.count == 20 + suffix && isHex(String(name.dropFirst(4).prefix(16)), count: 16)
        }
        if name.hasPrefix("export-") {
            return name.count == 44 && name.hasSuffix(".json") && isHex(String(name.dropFirst(7).prefix(32)), count: 32)
        }
        if name.hasPrefix("record-"), name.hasSuffix(".json"), name.count >= 18 {
            let body = String(name.dropFirst(7).dropLast(5))
            let fields = body.split(separator: "-", maxSplits: 1)
            return fields.count == 2 && fields[0].count == 4 && Int(fields[0]) != nil && validKind(String(fields[1]))
        }
        return false
    }
    private func artifactEntries(hashes: Bool) throws -> [ArtifactRef] {
        var result: [ArtifactRef] = []
        var rawTotal = 0, pngTotal = 0, metadataTotal = 0, pendingTotal = 0, traceTotal = 0
        for name in try entryNames() {
            var value = stat()
            guard Self.validArtifactName(name), fstatat(directoryFD, name, &value, AT_SYMLINK_NOFOLLOW) == 0,
                  Self.regular(value), value.st_uid == getuid(), value.st_nlink == 1,
                  value.st_mode & 0o077 == 0, value.st_size >= 0,
                  value.st_size <= Self.maximumExportTemporaryBytes else { throw Failure.invalid("diagnostic-artifact") }
            let count = Int(value.st_size)
            let role: String
            if name.hasSuffix(".rgba") { rawTotal += count; role = "raw" }
            else if name.hasSuffix(".png") { pngTotal += count; role = "png" }
            else if name.hasPrefix(".part-") || name == ".publication-pending" { pendingTotal += count; role = "uncommitted" }
            else if Self.traceRecordName(name) { traceTotal += count; role = "trace" }
            else { metadataTotal += count; role = "metadata" }
            guard rawTotal <= Self.maximumRawBytes, pngTotal <= Self.maximumPNGBytes,
                  metadataTotal <= Self.maximumMetadataBytes, pendingTotal <= Self.maximumExportTemporaryBytes,
                  traceTotal <= Self.maximumTraceBytes else {
                throw Failure.limit("diagnostic-total")
            }
            let digest: String
            if hashes { digest = try artifactSHA256(name) }
            else { digest = "" }
            result.append(ArtifactRef(id: Self.sha(Data(name.utf8)), name: name, role: role, bytes: count, sha256: digest))
        }
        return result
    }
    private static func artifactValue(_ ref: ArtifactRef) -> [String: Any] {
        ["id": ref.id, "name": ref.name, "kind": ref.kind, "byte_length": ref.bytes,
         "sha256": ref.sha256, "input_authority": false]
    }
    private func buildSnapshot() throws {
        artifactList = try artifactEntries(hashes: true)
        artifactMap = Dictionary(uniqueKeysWithValues: artifactList.map { ($0.id, $0) })
        let value: [String: Any] = ["run_id": runID, "original_owner_sha256": originalOwnerSHA256 as Any? ?? NSNull(),
                                  "artifacts": artifactList.map { Self.artifactValue($0) }]
        snapshotSHA256 = Self.sha(try Self.canonical(value))
    }
    private func salvageInterruptedPNGs(names:Set<String>,verifyRasters:Bool) throws {
        for name in names.sorted() where name.hasPrefix("png-") && name.hasSuffix(".json") {
            guard let bytes=try? read(name,maximum:Self.maximumMetadataBytes),
                  let value=(try? JSONSerialization.jsonObject(with:bytes)) as? [String:Any],
                  Set(value.keys) == ["schema","run_id","capture_id","png_sha256","png_bytes","metadata"],
                  value["schema"] as? String == "ngg2-cycle-png-v1",value["run_id"] as? String == runID,
                  let id=Self.unsigned(value["capture_id"]),let raw=registered[id],
                  let digest=value["png_sha256"] as? String,Self.isHex(digest,count:64),
                  let size=Self.unsigned(value["png_bytes"]),size > 0,size <= UInt64(Self.maximumExportTemporaryBytes),
                  let metadata=value["metadata"] as? [String:Any],metadata["raw_sha256"] as? String == raw.rawSHA256,
                  (try? Self.canonical(value)) == bytes,name == pngName(id,suffix:"json"),
                  names.contains(pngName(id,suffix:"png")),registeredPNGs.count < Self.maximumFrames,
                  Int(size) <= Self.maximumPNGBytes-pngBytes else { continue }
            if verifyRasters {
                guard let png=try? read(pngName(id,suffix:"png"),maximum:Self.maximumExportTemporaryBytes),
                      (try? Self.validatePNG(png)) != nil,png.count == Int(size),Self.sha(png) == digest else { continue }
            }
            registeredPNGs[id]=PNGRef(captureID:id,sha256:digest,bytes:Int(size),
                metadataSHA256:Self.sha(bytes),metadata:metadata)
            pngBytes += Int(size)
        }
    }
    private func loadInterrupted(verifyRasters: Bool) throws {
        let entries = try artifactEntries(hashes: false)
        let names = Set(entries.map { $0.name })
        if names.contains("session.json"), let bytes = try? read("session.json", maximum: Self.maximumMetadataBytes),
           let header = Self.validSessionHeader(bytes, runID: runID),
           let owner = header["owner_sha256"] as? String {
            ownerSHA256 = owner
            committedSessionSHA256=Self.sha(bytes)
            if let provenance=header["provenance"] as? [String:Any],Self.continuousIdentity(provenance) != nil {
                continuousProvenance=provenance
            }
        }
        for name in names.sorted() where name.hasPrefix("frame-") && name.hasSuffix(".json") {
            guard let bytes = try? read(name, maximum: Self.maximumMetadataBytes),
                  let value = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
                  Set(value.keys) == ["schema", "run_id", "capture_id", "raw_sha256", "raw_bytes", "metadata"],
                  value["schema"] as? String == "ngg2-cycle-frame-v1", value["run_id"] as? String == runID,
                  let id = Self.unsigned(value["capture_id"]), id > 0, id < UInt64(Int64.max),
                  let digest = value["raw_sha256"] as? String, Self.isHex(digest, count: 64),
                  Self.unsigned(value["raw_bytes"]) == UInt64(Self.rasterBytes), (try? Self.canonical(value)) == bytes,
                  value["metadata"] is [String: Any],
                  name == frameName(id, suffix: "json"), names.contains(frameName(id, suffix: "rgba")),
                  registered.count < Self.maximumFrames else { continue }
            if verifyRasters {
                guard let raw = try? read(frameName(id, suffix: "rgba"), maximum: Self.rasterBytes),
                      (try? Self.validateRGBA(raw)) != nil, Self.sha(raw) == digest else { continue }
            }
            registered[id] = FrameRef(captureID: id, rawSHA256: digest, bytes: Self.rasterBytes,
                                       metadataSHA256: Self.sha(bytes))
        }
        if continuousProvenance != nil { try salvageInterruptedPNGs(names:names,verifyRasters:verifyRasters) }
        for name in names.sorted() where name.hasPrefix("record-") && name.hasSuffix(".json") {
            guard let bytes = try? read(name, maximum: Self.maximumMetadataBytes),
                  let value = (try? JSONSerialization.jsonObject(with: bytes)) as? [String: Any],
                  Set(value.keys) == ["schema", "run_id", "sequence", "kind", "cycle", "previous", "payload"],
                  value["schema"] as? String == "ngg2-cycle-record-v1", value["run_id"] as? String == runID,
                  let sequence = Self.unsigned(value["sequence"]), sequence == UInt64(recordList.count + 1),
                  let kind = value["kind"] as? String, Self.validKind(kind),
                  let cycle = Self.unsigned(value["cycle"]), cycle < UInt64(Int64.max),
                  let payload = value["payload"] as? [String: Any],
                  (value["previous"] as? String) == recordList.last?.sha256,
                  (recordList.isEmpty ? value["previous"] is NSNull : value["previous"] is String),
                  name == recordName(Int(sequence), kind), (try? Self.canonical(value)) == bytes else { break }
            if kind == "continuation_seal",continuousProvenance != nil,
                (try? validContinuationSeal(payload,prior:recordList.last)) == true { contentSealed=true }
            recordList.append(RecordRef(sequence: Int(sequence), kind: kind, cycle: cycle,
                sha256: Self.sha(bytes), previous: value["previous"] as? String,
                payload: Self.retainedPayload(kind, payload)))
        }
        if verifyRasters { try buildSnapshot() }
    }

    static func storedPNG(rgba: Data) throws -> Data {
        try validateRGBA(rgba)
        var png = Data([137, 80, 78, 71, 13, 10, 26, 10])
        png.reserveCapacity(storedPNGBytes)
        var header = Data(); append32(UInt32(width), to: &header); append32(UInt32(height), to: &header)
        header.append(contentsOf: [8, 6, 0, 0, 0])
        chunk("IHDR", payload: header, to: &png)
        let filteredBytes = (width * 4 + 1) * height
        let blockCount = (filteredBytes + 65_534) / 65_535
        append32(UInt32(filteredBytes + blockCount * 5 + 6), to: &png)
        let checksumStart = png.count
        png.append(contentsOf: [73, 68, 65, 84, 0x78, 0x01])
        var offset = 0
        var a: UInt32 = 1, b: UInt32 = 0
        // Stream directly into the one PNG allocation. No second filtered or
        // DEFLATE raster is retained beside the immutable caller-owned RGBA.
        rgba.withUnsafeBytes { raw in
            let pixels = raw.bindMemory(to: UInt8.self)
            while offset < filteredBytes {
                let length = min(65_535, filteredBytes - offset)
                png.append(offset + length == filteredBytes ? 1 : 0)
                png.append(UInt8(truncatingIfNeeded: length))
                png.append(UInt8(truncatingIfNeeded: length >> 8))
                png.append(UInt8(truncatingIfNeeded: ~length))
                png.append(UInt8(truncatingIfNeeded: (~length) >> 8))
                var remaining = length
                while remaining > 0 {
                    let position = offset % (width * 4 + 1)
                    if position == 0 {
                        png.append(0); b += a
                        if b >= 65_521 { b -= 65_521 }
                        offset += 1; remaining -= 1
                    } else {
                        let count = min(remaining, width * 4 + 1 - position)
                        let start = (offset / (width * 4 + 1)) * width * 4 + position - 1
                        png.append(pixels.baseAddress!.advanced(by: start), count: count)
                        // A run is at most3584 bytes, below Adler's5552-byte
                        // uint32 overflow bound. Reduce once per bounded run.
                        for index in start..<(start + count) {
                            a += UInt32(pixels[index]); b += a
                        }
                        a %= 65_521; b %= 65_521
                        offset += count; remaining -= count
                    }
                }
            }
        }
        append32((b << 16) | a, to: &png)
        let checksumEnd = png.count
        let checksum = crc32(png, start: checksumStart, end: checksumEnd)
        append32(checksum, to: &png)
        chunk("IEND", payload: Data(), to: &png)
        guard png.count == storedPNGBytes, png.count <= maximumExportTemporaryBytes else {
            throw Failure.limit("stored-png")
        }
        return png
    }
    private static func append32(_ value: UInt32, to bytes: inout Data) {
        bytes.append(contentsOf: [UInt8(truncatingIfNeeded: value >> 24), UInt8(truncatingIfNeeded: value >> 16),
                                  UInt8(truncatingIfNeeded: value >> 8), UInt8(truncatingIfNeeded: value)])
    }
    private static func chunk(_ name: String, payload: Data, to png: inout Data) {
        append32(UInt32(payload.count), to: &png)
        let start = png.count
        let type = Data(name.utf8); png.append(type); png.append(payload)
        let checksum = crc32(png, start: start, end: png.count)
        append32(checksum, to: &png)
    }
    private static func crc32(_ bytes: Data, start: Int, end: Int) -> UInt32 {
        var crc: UInt32 = 0xffff_ffff
        bytes.withUnsafeBytes { raw in
            let buffer = raw.bindMemory(to: UInt8.self)
            for index in start..<end {
                crc = (crc >> 8) ^ crcTable[Int((crc ^ UInt32(buffer[index])) & 255)]
            }
        }
        return crc ^ 0xffff_ffff
    }
    private static let crcTable: [UInt32] = (0..<256).map { value in
        var crc = UInt32(value)
        for _ in 0..<8 { crc = (crc >> 1) ^ ((crc & 1) == 1 ? 0xedb8_8320 : 0) }
        return crc
    }
}

// TEST142: the controller replay trace in a run's terminal record. Diagnostic
// only; nothing on the device reads it. The most detailed export whose whole
// terminal payload, encoded as the Spool writes it, plus a margin for the
// record envelope, stays within the Spool's terminal room (terminalRecordLimit)
// is kept. A trace that does not fit is dropped, never the record: when not
// even the short omission note fits, the controller gets no trace key at all.
// Foundation only, like the rest of this file: several checkers compile the
// Spool without NG2CycleWire or JSONValue.
enum NG2ReplayTrace {
    static let schema = "ngg2-replay-trace-v1"
    static let envelope = 1024
    // The level an export holds, as its header names it (u32 LE at 16).
    static func level(_ export: Data) -> Int? {
        guard export.count >= 128, export.prefix(8) == Data("NG2TRACE".utf8) else { return nil }
        let bytes = [UInt8](export[export.startIndex+16..<export.startIndex+20])
        let value = Int(bytes[0]) | Int(bytes[1]) << 8 | Int(bytes[2]) << 16 | Int(bytes[3]) << 24
        return (0...2).contains(value) ? value : nil
    }
    // The payload's bytes as the Spool encodes them (sorted keys, unescaped
    // slashes), with `trace` in its controller.
    static func size(_ trace: [String: Any], payload: [String: Any]) -> Int? {
        guard var controller = payload["controller"] as? [String: Any] else { return nil }
        var candidate = payload
        controller["trace"] = trace; candidate["controller"] = controller
        guard JSONSerialization.isValidJSONObject(candidate) else { return nil }
        return try? JSONSerialization.data(withJSONObject: candidate, options: [.sortedKeys, .withoutEscapingSlashes]).count
    }
    // The payload with the phone's state (`environment`) in its controller
    // when the whole payload, encoded as the Spool writes it, plus the
    // envelope margin stays within `limit`; the payload unchanged otherwise.
    // The record is never dropped or cut for this diagnostic addition.
    static func described(payload: [String: Any], environment: [String: Any], limit: Int) -> [String: Any] {
        guard var controller = payload["controller"] as? [String: Any] else { return payload }
        var candidate = payload
        controller["environment"] = environment; candidate["controller"] = controller
        guard JSONSerialization.isValidJSONObject(candidate),
              let bytes = try? JSONSerialization.data(withJSONObject: candidate, options: [.sortedKeys, .withoutEscapingSlashes]),
              bytes.count + envelope <= limit else { return payload }
        return candidate
    }
    static func entry(exports: [Data], limit: Int, payload: [String: Any]) -> [String: Any]? {
        func fits(_ trace: [String: Any]) -> Bool {
            guard let size = size(trace, payload: payload) else { return false }
            return size + envelope <= limit
        }
        var tried: [[String: Any]] = [], seen = Set<Int>()
        for export in exports {
            guard let level = level(export), seen.insert(level).inserted else { continue }
            // Base64 is four bytes per three; a larger deflate cannot fit.
            let capacity = min(export.count, max(0, limit / 4 * 3))
            var packed = Data(count: max(capacity, 1))
            let count = capacity == 0 ? 0 : packed.withUnsafeMutableBytes { destination -> Int in
                export.withUnsafeBytes { source -> Int in
                    guard let output = destination.bindMemory(to: UInt8.self).baseAddress,
                          let input = source.bindMemory(to: UInt8.self).baseAddress else { return 0 }
                    return compression_encode_buffer(output, capacity, input, export.count, nil, COMPRESSION_ZLIB)
                }
            }
            tried.append(["level": level, "raw_bytes": export.count, "compressed_bytes": count])
            guard count > 0 else { continue }
            packed.count = count
            let trace: [String: Any] = ["schema": schema, "level": level, "encoding": "deflate-raw",
                "raw_bytes": export.count,
                "raw_sha256": SHA256.hash(data: export).map { String(format: "%02x", $0) }.joined(),
                "compressed_bytes": count, "limit_bytes": limit, "data_base64": packed.base64EncodedString()]
            if fits(trace) { return trace }
        }
        let omitted: [String: Any] = ["schema": schema, "level": 3, "omitted": tried.isEmpty ? "no-trace" : "no-room",
            "limit_bytes": limit, "candidates": tried]
        return fits(omitted) ? omitted : nil
    }
    // TEST146: the whole run from the creation call, in the controller's
    // numbered parts (NG2Controller.h). Each part is compressed alone; the
    // terminal writer stores them in order as `trace_part` records of about
    // 1 MiB compressed each and names them in the terminal record.
    static let partsSchema = "ngg2-trace-parts-v1"
    static let partRecordSchema = "ngg2-trace-part-v1"
    // The compressed bytes a run may keep (the user's limit, 2026-12-13).
    static let maximumPackedBytes = 64 * 1024 * 1024
    // Kept below that limit when the run is told to stop: the parts it may
    // still close (each at most 1 MiB plus one call, incompressible) fit.
    static let stopMarginBytes = 6 * 1024 * 1024
    static let recordPackedBytes = 1024 * 1024
    static let maximumPartBytes = 2 * 1024 * 1024
    struct Part {
        let number: Int
        let final: Bool
        let rawBytes: Int
        let rawSHA256: String
        let packed: Data
    }
    private static func u32(_ data: Data, _ at: Int) -> Int {
        let i = data.startIndex + at
        return Int(data[i]) | Int(data[i+1]) << 8 | Int(data[i+2]) << 16 | Int(data[i+3]) << 24
    }
    // The part compressed, or nil when it is not a whole part or does not
    // compress (the terminal record then says the trace is incomplete).
    static func pack(_ raw: Data) -> Part? {
        guard raw.count >= 96, raw.count <= maximumPartBytes,
              raw.prefix(8) == Data("NG2PART".utf8) + Data([0]),
              u32(raw, 8) == 1, u32(raw, 12) == 96, u32(raw, 88) == raw.count - 96,
              u32(raw, 20) <= 1 else { return nil }
        let capacity = raw.count + raw.count / 8 + 4096
        var packed = Data(count: capacity)
        let count = packed.withUnsafeMutableBytes { destination -> Int in
            raw.withUnsafeBytes { source -> Int in
                guard let output = destination.bindMemory(to: UInt8.self).baseAddress,
                      let input = source.bindMemory(to: UInt8.self).baseAddress else { return 0 }
                return compression_encode_buffer(output, capacity, input, raw.count, nil, COMPRESSION_ZLIB)
            }
        }
        guard count > 0 else { return nil }
        // A copy of exactly the compressed bytes: shortening the buffer would
        // keep its whole capacity for the rest of the run.
        packed = Data(packed.prefix(count))
        return Part(number: u32(raw, 16), final: u32(raw, 20) == 1, rawBytes: raw.count,
                    rawSHA256: SHA256.hash(data: raw).map { String(format: "%02x", $0) }.joined(), packed: packed)
    }
    // Consecutive parts per record: up to about 1 MiB compressed (a single
    // larger part alone), so a record stays under the 2 MiB file limit.
    static func recordGroups(_ parts: [Part]) -> [[Part]] {
        var groups: [[Part]] = [], group: [Part] = [], size = 0
        for part in parts {
            if !group.isEmpty && size + part.packed.count > recordPackedBytes { groups.append(group); group = []; size = 0 }
            group.append(part); size += part.packed.count
        }
        if !group.isEmpty { groups.append(group) }
        return groups
    }
    // An upper bound of a group's record bytes: base64, each part's fields
    // and the record envelope.
    static func recordBound(_ group: [Part]) -> Int {
        group.reduce(1024 + 4096) { $0 + ($1.packed.count + 2) / 3 * 4 + 384 }
    }
    static func recordPayload(_ group: [Part]) -> [String: Any] {
        ["schema": partRecordSchema, "encoding": "deflate-raw",
         "first_number": group.first?.number ?? 0, "count": group.count,
         "parts": group.map { part -> [String: Any] in
            ["number": part.number, "final": part.final, "raw_bytes": part.rawBytes,
             "raw_sha256": part.rawSHA256, "compressed_bytes": part.packed.count,
             "data_base64": part.packed.base64EncodedString()] }]
    }
}
