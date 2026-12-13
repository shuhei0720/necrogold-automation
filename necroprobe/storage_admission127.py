"""Closed, optional storage refusal observations; never input authority."""

SCHEMA = 'ngg2-storage-admission-v1'
REQUIRED_BYTES = 244*1024*1024  # native_cycle.SLOT_BYTES
_KEYS = frozenset(('schema', 'stage', 'failure_kind', 'failure_code', 'condition',
    'namespace_count', 'available_bytes'))
_KINDS = frozenset(('invalid', 'io', 'limit', 'other'))
_CODES = {
    'quota_create': frozenset(('support-unavailable', 'campaign-identity', 'campaign-support', 'support', 'unclassified')),
    'reservation_identity': frozenset(('campaign-reservation-identity',)),
    'quota_slot_count': frozenset(('escrow-quota',)),
    'namespace_inspection': frozenset(('support', 'namespace', 'root', 'directory', 'enumerate', 'enumerate-read', 'session-entry')),
    'quota_namespace_collision': frozenset(('campaign-namespace',)),
    'quota_namespace_count': frozenset(('campaign-namespace',)),
    'quota_required_bytes': frozenset(('escrow-quota',)),
    'space_inspection': frozenset(('campaign-support', 'support', 'space')),
    'quota_available_bytes': frozenset(('escrow-quota',)),
}
_CODE_KINDS = {
    'support-unavailable': 'io', 'campaign-identity': 'invalid', 'campaign-support': 'io',
    'support': 'invalid', 'campaign-reservation-identity': 'invalid', 'escrow-quota': 'limit',
    'namespace': 'invalid', 'root': 'io', 'directory': 'invalid', 'enumerate': 'io',
    'enumerate-read': 'io', 'session-entry': 'invalid', 'campaign-namespace': 'limit', 'space': 'io',
}


def validate(value):
    """Return an independent bounded snapshot, or discard all optional detail."""
    if type(value) is not dict or set(value) != _KEYS or value['schema'] != SCHEMA:
        return None
    if any(type(value[key]) is not str for key in ('schema', 'stage', 'failure_kind', 'failure_code', 'condition')):
        return None
    condition, code, kind = value['condition'], value['failure_code'], value['failure_kind']
    if (condition not in _CODES or code not in _CODES[condition] or kind not in _KINDS
            or value['stage'] != ('quota_create' if condition == 'quota_create' else 'reservation')):
        return None
    if code == 'unclassified' and kind != 'other':
        return None
    if code != 'unclassified' and kind != _CODE_KINDS[code]:
        if not (condition == 'namespace_inspection' and code == 'support' and kind == 'io'):
            return None
    count, available = value['namespace_count'], value['available_bytes']
    if count is not None and (type(count) is not int or not 0 <= count <= 128):
        return None
    if available is not None and (type(available) is not int or not 0 <= available < 2**63):
        return None
    if condition in ('quota_create', 'reservation_identity', 'quota_slot_count', 'namespace_inspection'):
        measured = count is None and available is None
    elif condition == 'quota_namespace_collision':
        measured = count is not None and count >= 1 and available is None
    elif condition == 'quota_namespace_count':
        measured = count == 128 and available is None
    elif condition == 'quota_available_bytes':
        measured = count is not None and count < 128 and available is not None and available < REQUIRED_BYTES
    else:
        measured = count is not None and count < 128 and available is None
    return dict(value) if measured else None


def parse(data):
    if (type(data) is not dict or set(data) != {'outcome', 'retry_safe', 'storage_admission'}
            or data['outcome'] != 'definitive_not_started' or data['retry_safe'] is not True):
        return None
    return validate(data['storage_admission'])


def lines(value):
    value = validate(value)
    if value is None:
        return ()
    condition, code, kind = value['condition'], value['failure_code'], value['failure_kind']
    reasons = {
        'quota_create': '保存予約の初期化に失敗しました。',
        'reservation_identity': '初回runの予約条件を確認できませんでした。',
        'quota_slot_count': '周回の保存予約数が上限に達しました。',
        'namespace_inspection': '保存記録の一覧を検証できませんでした。',
        'quota_namespace_collision': '同じ実行IDの保存先が既に存在します。',
        'quota_namespace_count': '保存件数が上限128件に達しました。',
        'quota_required_bytes': '予約容量の検査に失敗しました。',
        'space_inspection': '保存先の空き容量を確認できませんでした。',
        'quota_available_bytes': '初回予約244 MiBに必要な空き容量がありません。',
    }
    reason = reasons[condition]
    if code == 'support' and kind == 'invalid':
        reason = '保存先の種類・所有者の検証に失敗しました。'
    elif code == 'directory':
        reason = '保存記録のディレクトリ・所有者・アクセス権の検証に失敗しました。'
    stage = '保存予約の初期化' if value['stage'] == 'quota_create' else '初回runの予約'
    count = '未計測' if value['namespace_count'] is None else str(value['namespace_count'])
    available = '未計測' if value['available_bytes'] is None else str(value['available_bytes'])+' B'
    return ('保存予約の詳細: '+stage+' / '+reason+' ['+kind+'/'+code+']',
        '保存件数: '+count+' / 上限128。空き容量: '+available+'。初回予約: 244 MiB。')
