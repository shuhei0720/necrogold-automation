"""Retire published past native logs; retain result ZIPs and pending evidence."""
import argparse
from contextlib import nullcontext
from pathlib import Path
import signal
import time
import uuid

from . import evidence_handover as legacy
from . import native_cycle as cycle
from .crypto import Crypto
from .deadlines import OwnedRpcTimer
from .protocol import HttpTransport, load_pairing
from .validation import ProbeError, json_object


CAPABILITY = 'necrogold_native_storage_retention131_v1'
MODE = 'storage_retention'
MAX_BYTES = 256*cycle.SLOT_BYTES
STATUS_KEYS = frozenset(('schema', 'operation_id', 'keep_run_id', 'state', 'phase', 'reason',
    'retired_runs', 'retired_directories', 'retired_bytes', 'preserved_runs',
    'preserved_unpublished', 'preserved_unknown', 'restart_required'))
STATES = frozenset(('queued', 'running', 'completed', 'blocked', 'failed', 'unavailable', 'closed'))
PHASES = frozenset(('scan', 'commit', 'reclaim', 'done', 'none'))
REASONS = frozenset(('none', 'busy', 'owner_inactive', 'changed', 'integrity', 'storage',
    'conflict', 'not_found', 'not_accepted'))


def require(condition, code):
    if not condition:
        raise ProbeError(code)


def _keep(value):
    return value is None or cycle.identifier(value)


class RetentionClient(cycle.CycleClient):
    """Only new retention actions and old same-proof status are authorized."""
    protocol_spec = cycle.IRREGULAR_PROTOCOL
    required_capabilities = frozenset((CAPABILITY,))

    def _validate(self, method, params):
        code = 'method_not_allowed'
        require(method == self.protocol_spec.query and type(params) is dict
            and cycle.identifier(params.get('run_id')), code)
        if params.get('mode') == 'prepare':
            require(set(params) == {'run_id', 'mode', 'request_authorization'}
                and params['request_authorization'] is False, code)
            return
        if params.get('mode') == MODE:
            require(set(params) == {'run_id', 'mode', 'action', 'keep_run_id'}
                and params['action'] in ('cleanup', 'status', 'resolve') and _keep(params['keep_run_id']), code)
            return
        require(set(params) == {'run_id', 'mode', 'action', 'proof'}
            and params.get('mode') == legacy.MODE and params.get('action') == 'status'
            and legacy._proof(params.get('proof')), code)

    def _check_schema(self, required):
        require(isinstance(self.transport, HttpTransport), 'cycle_schema_unavailable')
        require(self.deadline_owner is not None, 'timer_owner_required')
        with self.deadline_owner.deadline(min(2, self.timeout)):
            value = json_object(self.transport.schema(min(2, self.timeout)), cycle.MAX_WIRE)
        capabilities = value.get('capability_tags')
        require(value.get('server_version') == cycle.API_VERSION
            and type(value.get('protocol_version')) is int and value['protocol_version'] == 1
            and type(capabilities) is list and len(capabilities) <= 256
            and all(type(item) is str and len(item) <= 128 for item in capabilities)
            and {cycle.CAPABILITY, self.protocol_spec.capability} | set(required) <= set(capabilities),
            'native_capability_missing')
        return {'api_version': cycle.API_VERSION, 'capability': self.protocol_spec.capability}

    def check_schema(self):
        return self._check_schema(self.required_capabilities)

    def check_legacy_schema(self):
        return self._check_schema((legacy.CAPABILITY,))


def read_status(value, operation, keep_run_id):
    code = 'retention_status_invalid'
    try:
        result = cycle.envelope(value, operation, MODE, protocol_spec=cycle.IRREGULAR_PROTOCOL)
    except ProbeError:
        raise ProbeError(code) from None
    require(set(result) == STATUS_KEYS and result['schema'] == 'ngg2-storage-retention-v1'
        and result['operation_id'] == operation and _keep(result['keep_run_id'])
        and result['keep_run_id'] == keep_run_id and type(result['state']) is str and result['state'] in STATES
        and type(result['phase']) is str and result['phase'] in PHASES
        and type(result['reason']) is str and result['reason'] in REASONS
        and type(result['restart_required']) is bool, code)
    for key, maximum in (('retired_runs', 256), ('retired_directories', 256), ('retired_bytes', MAX_BYTES),
            ('preserved_runs', 256), ('preserved_unpublished', 256), ('preserved_unknown', 256)):
        require(type(result[key]) is int and 0 <= result[key] <= maximum, code)
    if result['state'] == 'completed':
        require(result['phase'] == 'done' and result['reason'] == 'none', code)
    elif result['state'] == 'closed':
        require(result['phase'] == 'none' and result['reason'] == 'not_accepted', code)
    elif result['state'] == 'unavailable':
        require(result['phase'] == 'none' and result['reason'] == 'not_found', code)
    return dict(result)


def _request(client, operation, keep_run_id, action):
    return cycle._call(client, cycle.IRREGULAR_PROTOCOL.query,
        dict(run_id=operation, mode=MODE, action=action, keep_run_id=keep_run_id))


def _check(cancelled, clock, deadline):
    require(not cancelled(), 'retention_cancelled')
    require(clock() < deadline, 'retention_deadline')


def _save(path, operation, keep_run_id, phase, status=None):
    legacy.save_atomic(path, cycle.canonical(dict(schema='necroprobe-retention-journal-v1',
        operation_id=operation, keep_run_id=keep_run_id, phase=phase, status=status)))


def _load(path):
    value = json_object(legacy._read(path, 4096), 4096)
    require(set(value) == {'schema', 'operation_id', 'keep_run_id', 'phase', 'status'}
        and value['schema'] == 'necroprobe-retention-journal-v1'
        and cycle.identifier(value['operation_id']) and _keep(value['keep_run_id'])
        and value['phase'] in ('unknown', 'completed', 'closed'), 'retention_journal_invalid')
    if value['phase'] == 'unknown':
        require(value['status'] is None, 'retention_journal_invalid')
    else:
        wrapped = dict(schema=cycle.IRREGULAR_PROTOCOL.schema, run_id=value['operation_id'],
            profile=cycle.IRREGULAR_PROTOCOL.profile, mode=MODE, payload=value['status'])
        status = read_status(wrapped, value['operation_id'], value['keep_run_id'])
        require(status['state'] == value['phase'], 'retention_journal_invalid')
    return value


def _wait_scan(client, *, cancelled, clock, sleep, notice, deadline):
    """Wait for startup metadata recovery without requesting permission or input."""
    request_id = uuid.uuid4().hex
    announced = False
    while True:
        _check(cancelled, clock, deadline)
        try:
            value = cycle._call(client, cycle.IRREGULAR_PROTOCOL.query,
                dict(run_id=request_id, mode='prepare', request_authorization=False))
        except cycle.RemoteRpcError as error:
            # Only the authenticated storage-not-ready response can wait.
            # No maintenance intent has been sent or replayed here.
            if error.rpc_code != -32094 or error.error_shape_valid is not True:
                raise
        else:
            _check(cancelled, clock, deadline)
            current = cycle.prepare(value, request_id, protocol_spec=cycle.IRREGULAR_PROTOCOL)
            if current['recovery_scan'] == 'failed':
                notice('保存記録の確認に失敗しました: '+current['reason'])
                raise ProbeError('retention_recovery_scan_failed')
            if current['recovery_scan'] == 'ready':
                return
        _check(cancelled, clock, deadline)
        if not announced:
            notice('保存記録の確認が完了するのを待っています。')
            announced = True
        sleep(max(0, min(.25, (deadline-clock())/1_000_000_000)))


def resolve_legacy(client, base, *, cancelled, clock, sleep, notice, deadline):
    """Resolve an already-sent128 intent without opening any custody volume."""
    base = Path(base)
    selector = base/'active-operation.json'
    if not selector.exists() and not selector.is_symlink():
        return None
    legacy.ensure_directory(base)
    selected = json_object(legacy._read(selector, 4096), 4096)
    require(set(selected) == {'schema', 'operation_id'}
        and selected['schema'] == 'necroprobe-handover-selector-v1'
        and cycle.identifier(selected['operation_id']), 'handover_journal_invalid')
    operation = selected['operation_id']
    directory = legacy.ensure_directory(base/operation, private_root=base)
    journal = legacy._load_journal(directory, operation)
    if not journal['retire_intent'] or journal['phase'] in ('completed', 'closed'):
        return None
    _check(cancelled, clock, deadline)
    client.check_legacy_schema()
    _wait_scan(client, cancelled=cancelled, clock=clock, sleep=sleep, notice=notice, deadline=deadline)
    notice('前の整理要求の結果だけを確認しています。追加コピーは行いません。')
    proof = journal['proof']
    while True:
        _check(cancelled, clock, deadline)
        current = legacy.read_status(cycle._call(client, cycle.IRREGULAR_PROTOCOL.query,
            dict(run_id=operation, mode=legacy.MODE, action='status', proof=proof)), operation)
        _check(cancelled, clock, deadline)
        require(all(current[key] == proof[key] for key in
            ('inventory_sha256', 'source_count', 'file_count', 'byte_count')), 'handover_receipt_changed')
        if current['restart_required']:
            return current
        if current['state'] == 'completed':
            require(all(current[key] == proof[key] for key in
                ('bundle_index_sha256', 'bundle_bytes', 'volume_count')), 'handover_receipt_changed')
            legacy._journal(directory, current, 'completed', proof['volume_count'], proof, True)
            return None
        if current['reason'] == 'not_accepted':
            legacy._journal(directory, current, 'closed', proof['volume_count'], proof, True, 'not_accepted')
            return None
        require(current['state'] in ('queued', 'retiring'), 'handover_retire_unconfirmed')
        sleep(.25)


def _settle(client, path, journal, value, *, cancelled, clock, sleep, notice, deadline):
    operation = journal['operation_id']; keep = journal['keep_run_id']
    resolved = False
    while True:
        _check(cancelled, clock, deadline)
        current = read_status(value, operation, keep)
        if current['state'] in ('completed', 'closed'):
            _save(path, operation, keep, current['state'], current)
            return current
        if current['restart_required']:
            return current
        if current['state'] in ('queued', 'running'):
            sleep(.25)
            _check(cancelled, clock, deadline)
            value = _request(client, operation, keep, 'status')
            continue
        require(not resolved, 'retention_unconfirmed')
        # Closing an unaccepted operation is durable and prevents a late
        # cleanup request from acquiring authority after this result.
        resolved = True
        notice('同じ整理要求の結果を確定しています。')
        value = _request(client, operation, keep, 'resolve')


def run(client, base, *, keep_run_id=None, legacy_base=None, cancelled=lambda: False,
        clock=time.monotonic_ns, sleep=time.sleep, notice=lambda _text: None, _lease_held=False):
    require(_keep(keep_run_id), 'retention_keep_invalid')
    base = legacy.ensure_directory(base)
    with nullcontext() if _lease_held else cycle.device_lock():
        deadline = clock()+300_000_000_000
        _check(cancelled, clock, deadline)
        if legacy_base is not None:
            old = resolve_legacy(client, legacy_base, cancelled=cancelled, clock=clock, sleep=sleep,
                notice=notice, deadline=deadline)
            if old is not None:
                return old
        _check(cancelled, clock, deadline)
        client.check_schema()
        _wait_scan(client, cancelled=cancelled, clock=clock, sleep=sleep, notice=notice, deadline=deadline)
        path = base/'active-operation.json'
        journal = _load(path) if path.exists() or path.is_symlink() else None
        if journal is not None and journal['phase'] == 'unknown':
            # The stored keep ID remains part of the original request even
            # when the invoking command now asks for another retention set.
            value = _request(client, journal['operation_id'], journal['keep_run_id'], 'status')
            current = _settle(client, path, journal, value,
                cancelled=cancelled, clock=clock, sleep=sleep, notice=notice, deadline=deadline)
            if current['restart_required'] or (current['state'] == 'completed'
                    and current['keep_run_id'] == keep_run_id):
                return current
            # Only a durable terminal result releases the previous operation.
            require(current['state'] in ('completed', 'closed'), 'retention_unconfirmed')
        _check(cancelled, clock, deadline)
        operation = uuid.uuid4().hex
        _save(path, operation, keep_run_id, 'unknown')
        journal = _load(path)
        _check(cancelled, clock, deadline)
        value = _request(client, operation, keep_run_id, 'cleanup')
        return _settle(client, path, journal, value,
            cancelled=cancelled, clock=clock, sleep=sleep, notice=notice, deadline=deadline)


def _continuous_ledger(base):
    from . import campaign116
    selector = base/'continuous-campaign.json'
    if not selector.exists():
        require(not selector.is_symlink() and not (base/'continuous-campaigns').exists(),
            'retention_campaign_selector_missing')
        return None
    selected = campaign116._validate(json_object(cycle._read(selector, 512*1024), 512*1024), test_number='126')
    history = base/'continuous-campaigns'
    require(not history.is_symlink(), 'cycle_local_symlink')
    ledger = campaign116._validate(json_object(cycle._read(history/(selected['campaign_id']+'.json'),
        512*1024), 512*1024), test_number='126')
    require(ledger['campaign_id'] == selected['campaign_id'] and ledger['revision'] >= selected['revision'],
        'campaign_ledger_invalid')
    return ledger


def selection(spool, *, after=False, recovery_only=False):
    """Read only bounded global selectors, never old ZIPs or HOME globs."""
    base = Path(spool)
    require(not base.is_symlink(), 'cycle_local_symlink')
    record = cycle.load_journal(base, protocol_spec=cycle.IRREGULAR_PROTOCOL)
    ledger = _continuous_ledger(base)
    pending = bool(record is not None and record['start_intent'] and not record['published'])
    if ledger is not None:
        pending = pending or ledger['start_intent'] and not ledger['collection_complete']
    finite = base/'campaign.json'
    finite_keep = None
    if finite.exists() or finite.is_symlink():
        from . import campaign099
        finite_ledger = campaign099._load(base)
        finite_pending = finite_ledger['state'] == 'pending' or finite_ledger['pending_run_id'] is not None \
            or finite_ledger['pending_archive'] is not None or finite_ledger['pending_publication']
        if finite_pending:
            require(cycle.identifier(finite_ledger['pending_run_id']), 'retention_pending_identity_missing')
            finite_keep = finite_ledger['pending_run_id']; pending = True
    keep = None
    if finite_keep is not None:
        keep = finite_keep
    elif record is not None and record['start_intent'] and not record['published'] \
            and (ledger is None or ledger['collection_complete']):
        keep = record['run_id']
    elif ledger is not None and ledger['start_intent']:
        keep = (ledger['runs'][-1]['run_id'] if ledger['collection_complete'] and ledger['runs']
            else ledger['campaign_id'])
    elif record is not None and record['start_intent']:
        keep = record['run_id']
    if after:
        require(not pending and keep is not None, 'retention_collection_incomplete')
        if ledger is None:
            require(record['resolved'] and record['published'], 'retention_collection_incomplete')
    elif not pending and not recovery_only:
        keep = None
    return dict(keep_run_id=keep, recovery_required=bool(pending), ledger=ledger)


def prepare_next(spool, selected, status):
    """Start a fresh *unstarted* ledger after disposal of a closed prior run.

    Existing normal launch otherwise revalidates every prior result ZIP. The
    old history remains available to explicit recovery; this creates no input.
    """
    ledger = selected['ledger']
    if ledger is None or not ledger['collection_complete']:
        return
    require(not selected['recovery_required'] and selected['keep_run_id'] is None
        and status['schema'] == 'ngg2-storage-retention-v1'
        and status['state'] == 'completed' and status['keep_run_id'] is None
        and not status['restart_required'] and status['preserved_unpublished'] == 0
        and status['preserved_unknown'] == 0, 'retention_prepare_not_authorized')
    from . import campaign116
    current = _continuous_ledger(Path(spool))
    require(current == ledger, 'retention_campaign_changed')
    campaign116._save(Path(spool), campaign116._fresh(test_number='126'))


def main(argv=None):
    parser = argparse.ArgumentParser(description='TEST126: 回収済みの過去ログを整理し、今回と未回収を保持')
    stage = parser.add_mutually_exclusive_group()
    stage.add_argument('--before', action='store_true')
    stage.add_argument('--after', action='store_true')
    parser.add_argument('--recovery', action='store_true')
    parser.add_argument('--until-target', action='store_true')
    parser.add_argument('--python-crypto', action='store_true')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    if args.check:
        print('native-storage-retention-v131 / '+cycle.API_VERSION)
        return 0
    if not(args.before or args.after) or args.recovery and args.until_target:
        parser.error('実行段階と通常実行・回収の指定を確認してください。')
    stopped = [False]
    def stop(_signal, _frame):
        stopped[0] = True
    previous = {sig: signal.signal(sig, stop) for sig in (signal.SIGINT, signal.SIGTERM)}
    notice = lambda value: print(value, flush=True)
    try:
        spool = Path.home()/'.necroprobe'/'runtime'/'test-126'
        key, token = load_pairing(Path.home()/'.loopctrl'/'token.json')
        with OwnedRpcTimer() as timer, cycle.device_lock():
            selected = selection(spool, after=args.after, recovery_only=args.recovery)
            client = RetentionClient(HttpTransport(), key, token, timeout=8,
                crypto=Crypto(native=not args.python_crypto), deadline_owner=timer)
            current = run(client, Path.home()/'.necroprobe'/'storage-retention',
                keep_run_id=selected['keep_run_id'], legacy_base=Path.home()/'.necroprobe'/'storage-handover',
                cancelled=lambda: stopped[0], notice=notice, _lease_held=True)
            if current['restart_required']:
                notice('LoopCtrlを完全終了し、再起動してください。記録は保持しています。')
                return 4
            require(current['schema'] == 'ngg2-storage-retention-v1'
                and current['state'] == 'completed' and current['keep_run_id'] == selected['keep_run_id'],
                'retention_unconfirmed')
            notice('過去の回収済みログを整理しました: '+str(current['retired_runs'])+'回。今回と未回収の記録・保存済みZIPは保持しています。')
            require(current['preserved_unknown'] == 0, 'retention_unknown_preserved')
            if selected['recovery_required'] or current['preserved_unpublished']:
                require(args.before, 'retention_collection_incomplete')
                notice('未回収の記録を通常の回収経路へ渡します。新しいゲームは開始しません。')
                return 3
            if args.before and args.until_target and not args.recovery:
                prepare_next(spool, selected, current)
            return 0
    except (ProbeError, OSError, ValueError) as error:
        code = error.code if isinstance(error, ProbeError) else 'retention_local_storage_failed'
        notice('ログ整理は未完了 / '+code+'。記録を保持し、新しいゲームは開始しません。')
        return 2
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


if __name__ == '__main__':
    raise SystemExit(main())
