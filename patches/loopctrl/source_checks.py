"""Checks of the patched sources that the release keeps making.

legacy_storage_coupling is the TEST128 inspection of the protected
ActionHandler seam (native storage work is registered before dispatch, the
timer guard runs only during maintenance, three read-only methods keep their
old path).  It moved here unchanged from patches/loopctrl/run_test128_host.py,
removed in the TEST143 cleanup; LegacyStorageCoupling128Tests tests it.
"""
from collections import Counter
import re


def legacy_storage_coupling(current_patch, runtime_source, baseline_patch):
    """Bound the protected seam without removing any previous work body."""
    def component(raw):
        start = b'--- a/LoopCtrlUITests/ActionHandler.swift\n'
        if raw.count(start) != 1:
            raise ValueError('TEST128 protected ActionHandler patch target differs')
        body = raw.split(start, 1)[1].split(b'\n--- a/', 1)[0]
        added, removed, projected = [], [], []
        for line in body.decode().splitlines():
            if line.startswith(('+++ ', '--- ', '@@')):
                continue
            if line.startswith(('+', '-', ' ')):
                text = line[1:].split('//', 1)[0].strip()
                if text:
                    if line[0] == '+': added.append(text)
                    if line[0] == '-': removed.append(text)
                    if line[0] != '-': projected.append(text)
        return Counter(added), Counter(removed), '\n'.join(projected)
    before_added, before_removed, _ = component(baseline_patch)
    added, removed, code = component(current_patch)
    new_lines = Counter((
        'if method == "logs" || method == "recent_logs" || method == "is_locked" {',
        'return dispatchLegacyStorageBody(method: method, params: params)', '}',
        'var nativeStorageResult: ([String: JSONValue]?, JSONRPCError?) = (nil, .internalError)',
        'var nativeStorageException: String? = nil',
        'let nativeStorageDispatch = DispatchWorkItem {',
        'nativeStorageException = ObjCException.catching {',
        'nativeStorageResult = self.dispatchLegacyStorageBody(method: method, params: params)',
        '}', '}', '}', '}', '}',
        'guard NG2Runtime.shared.registerLegacyStorageWork(nativeStorageDispatch) else {',
        'return (nil, NG2Runtime.shared.leaseError(method) ?? JSONRPCError(code: -32004,',
        'message: "Native storage maintenance owns legacy dispatch.",',
        'data: ["outcome": .string("not_sent"), "retry_safe": .bool(false)]))',
        'nativeStorageDispatch.perform()',
        'if let reason = nativeStorageException {',
        'NSException(name: .internalInconsistencyException, reason: reason, userInfo: nil).raise()',
        'return nativeStorageResult',
        'private func dispatchLegacyStorageBody(method: String, params: [String: JSONValue]?) -> ([String: JSONValue]?, JSONRPCError?) {',
        'let nativeStorageWork = DispatchWorkItem {',
        'guard NG2Runtime.shared.registerLegacyStorageWork(nativeStorageWork) else { return false }',
        'DispatchQueue.global(qos: .userInitiated).async(execute: nativeStorageWork)',
        'if NG2Runtime.shared.storageMaintenanceBlocksLegacy {',
        'keepAwakeSkippedLocked += 1', 'return', '}',
    ))
    old_async = 'DispatchQueue.global(qos: .userInitiated).async {'
    if added != before_added+new_lines or removed != before_removed+Counter((old_async,)):
        raise ValueError('TEST128 protected seam is missing or changes unrelated existing work')
    required = (
        'let nativeStorageWork = DispatchWorkItem {',
        'guard NG2Runtime.shared.registerLegacyStorageWork(nativeStorageWork) else { return false }',
        'DispatchQueue.global(qos: .userInitiated).async(execute: nativeStorageWork)',
        'if sem.wait(timeout: .now() + seconds) == .success { return true }',
    )
    positions = [code.find(text) for text in required]
    if any(code.count(text) != 1 for text in required) or positions != sorted(positions):
        raise ValueError('TEST128 timed work must register before dispatch and before the original wait')
    synchronous = ('let nativeStorageDispatch = DispatchWorkItem {',
        'nativeStorageException = ObjCException.catching {',
        'guard NG2Runtime.shared.registerLegacyStorageWork(nativeStorageDispatch) else {',
        'nativeStorageDispatch.perform()',
        'NSException(name: .internalInconsistencyException, reason: reason, userInfo: nil).raise()')
    if any(code.count(text) != 1 for text in synchronous) or [code.index(text) for text in synchronous] != sorted(code.index(text) for text in synchronous):
        raise ValueError('TEST128 synchronous body must be owned and finish its inner exception catch before outer re-raise')
    timer_guard = 'if NG2Runtime.shared.storageMaintenanceBlocksLegacy {'
    lock_guard = 'if LockStateMonitor.shared().isLocked {'
    if code.count(timer_guard) != 1 or code.count(lock_guard) != 1 or code.index(timer_guard) >= code.index(lock_guard):
        raise ValueError('TEST128 timer maintenance guard must precede its original key path')
    runtime = runtime_source.decode()
    gate = re.search(r'var storageMaintenanceBlocksLegacy:\s*Bool\s*\{(.*?)\n    \}', runtime, re.S)
    if (not gate or not all(name in gate.group(1) for name in ('handoverWork', 'handoverRecoveryBlocked'))
            or any(name in gate.group(1) for name in ('hasLease', 'poisoned', 'current'))
            or 'func registerLegacyStorageWork(_ item: DispatchWorkItem) -> Bool' not in runtime
            or 'wait(timeout: .now())' not in runtime):
        raise ValueError('TEST128 registry must observe actual work return and preserve normal keep-awake')
    return dict(timeout_work_registered_before_dispatch=True,existing_body_preserved=True,
        retained_read_only_exceptions=['logs','recent_logs','is_locked'],
        maintenance_only_timer_guard=True)
