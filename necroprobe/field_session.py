"""実機試験のセッション: 周を数え、結果を表示し、返却フォルダを作る。

``sh run.sh`` の中身。試験本体（``test_126_retained.sh --until-target``）を
1周ごとに子プロセスとして呼ぶ外側の層で、試験・保存・照合・回収には手を
入れない。この層が行うのは次のことだけ:

* 子の表示をそのまま画面へ流し、同じbytesを ``console-NN.txt`` に写す。
* 子の前後で、iSH側の周回の台帳（``continuous-campaign.json`` の開始の意思）
  と ``runtime/`` のまとめZIPを見比べる。子が新しくゲームを始めた実行だけを
  周に数え、まとめZIPの索引から回（その中の各run）を表示する。回収だけの
  実行、開始できなかった実行は周に数えない。終了コードだけでは判断しない。
* 止まった場面を番号で聞く（Enterで省略、文章も可）。
* 次の実行は、人がゲームを通常1-1のポーズへ戻してEnterを押したときに始める。
  子が0以外で終わっても同じで、再実行すると試験本体が未回収の記録を先に回収
  する（新しいゲームは始めない）。Ctrl-Cで止めたときはセッションを終える。
* 例外は1つ: 周が上限の区切りだけで終わったとき（リスタートの上限など）は、
  場面を聞かず、Enterも待たずに次の周を始める（``boundary``。ユーザー指示
  2026-12-13「上限いらん」）。人が見るべきものが1つでもあれば止まって聞く。
* 終了時に ``runtime/return/<session>/`` を作る。返すのはこのフォルダの中身
  だけ: 各周の最後の回のZIP（そのまま）と ``session-<id>.zip``（周と回の表、
  選んだ場面、画面の写し、各周の索引、最後以外の回の記録＝画像なし）。

``runtime/`` の既存のファイルは読むだけで、変更・削除しない。作業用の記録は
``runtime/session/<session>/`` に周ごとに保存し、途中で終了した場合は次の
起動時に返却フォルダを作る。標準ライブラリだけで動く（iSHのPython 3.9）。
"""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import subprocess
import sys
import time
import unicodedata
import zipfile
import zlib

SCHEMA = 'necrogold-field-session-v1'
COMMAND = ['sh', 'test_126_retained.sh', '--until-target']
OPTIONS = ('--python-crypto',)
RUN = re.compile(r'^test-126-([0-9a-f]{32})\.zip$')
BUNDLE = re.compile(r'^test-126-campaign-([0-9a-f]{32})-r([0-9]{1,9})\.zip$')
SESSION = re.compile(r'^[0-9]{8}T[0-9]{6}Z(-[0-9]{1,3})?$')
REACHED = ('negative', 'target', 'candidate')
# 周回の終わり方のうち、予算の区切りであって故障や発見ではないもの（campaign116.py の停止理由）
BOUNDARIES = ('native_limit', 'run_limit', 'escrow_quota', 'session')
# LoopCtrlは1回の起動で128回分までしか回の名前を作れない。そこへ達した後の周は始まらない。
RUN_LIMIT_HINT = ('次の周が始まらずに止まったら、LoopCtrlを完全終了して開き直し、'
                  'Start Serverを押してからEnterで続けてください。')
# campaign116が、端末に残っていた記録の回収だけを行うときに表示する文。この実行は
# ゲームを開始していない。文を変えるときは両方を変える（試験が照合する）。
RECOVERY_ONLY_NOTICE = '端末の未回収記録を確認しました。新しいゲームは開始しません。'
RETURN_FAILED = 74  # 返却フォルダを作れなかった（試験本体の終了コードと重ならない値）
MAX_INDEX = 4 * 1024 * 1024
MAX_ARCHIVE = 192 * 1024 * 1024  # native_cycle.MAX_ARCHIVE_BYTES
# patches/loopctrl/ngg2/NG2Controller.c ng2_reason_name（試験が同一を確かめる）
REASONS = ('none', 'goods', 'cancelled', 'foreground', 'locked', 'owner_paused', 'capture',
           'stale', 'beat', 'late', 'movement', 'unknown_input', 'no_path', 'partial_goods',
           'limit', 'session', 'restart', 'screen', 'generation', 'heartbeat', 'geometry', 'crack')
SCENES = (
    ('start', '開幕から動かない・リスタートを繰り返す'),
    ('approach', '金壁・通路の候補へ歩いている途中で止まった'),
    ('door', '商店の扉の前・扉を開けた後で止まった'),
    ('goods', '商品が見えているのにリスタートしない'),
    ('missed', '金壁（候補）が見えていたのにリスタートした'),
    ('crash', 'ゲームが落ちた・画面が固まった'),
    ('found', '指輪（候補）の通知で止まった'),
    ('manual', '自分で止めた'),
)
EXITS = {
    1: '試験の準備を確認できませんでした（上の表示を確認してください）。',
    2: '完了していません（開始できなかった、または記録の回収が未完了です）。',
    3: '未回収の記録があります。',
    4: 'LoopCtrlの再起動が必要です。LoopCtrlを完全終了して開き直し、Start Serverを押してください。',
    130: '停止しました。',
}


def sha256_file(path):
    digest = hashlib.sha256()
    size = 0
    with open(str(path), 'rb') as handle:
        while True:
            block = handle.read(1024 * 1024)
            if not block:
                return size, digest.hexdigest()
            size += len(block)
            digest.update(block)


def atomic(path, raw):
    path = Path(path)
    part = path.with_name(path.name + '.part')
    with open(str(part), 'wb') as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(str(part), str(path))


def exit_status(code):
    """子の終了を、シェルと同じ数で表す（シグナルは128+番号）。"""
    return 128 - code if code < 0 else code


def parse_scene(line):
    """場面の入力1行。番号（複数可）と、それ以外の文章に分ける。"""
    if line is None:
        return {'line': None, 'choices': [], 'text': ''}
    kept = line[:1000]
    words = unicodedata.normalize('NFKC', kept).replace(',', ' ').replace('、', ' ').split()
    choices = []
    rest = 0
    for word in words:
        if word.isdigit() and 1 <= int(word) <= len(SCENES):
            if int(word) not in choices:
                choices.append(int(word))
            rest += 1
        else:
            break
    return {'line': kept, 'choices': choices, 'text': ' '.join(words[rest:])}


def read_line(prompt):
    """端末から1行。入力の終わりはNone。不正なUTF-8でも止まらない。"""
    sys.stdout.write(prompt)
    sys.stdout.flush()
    try:
        raw = sys.stdin.buffer.readline()
    except OSError:
        return None
    if not raw:
        return None
    return raw.decode('utf-8', 'replace').rstrip('\r\n')


def run_child(command, console, relay, *, cwd):
    """子を実行し、表示をrelayとconsoleへ同じbytesで流す。(終了コード, 中断されたか)。

    SIGINTは端末が前面の全プロセスへ送るので、ここでは受けて覚えるだけにして
    子の後始末を待つ（無視に設定すると子のシェルがtrapできなくなる）。SIGTERM
    はこのプロセスだけに届くので子へ渡す。
    """
    seen = []
    child = None

    def note(number, _frame):
        seen.append(number)
        if number == signal.SIGTERM and child is not None and child.poll() is None:
            try:
                child.terminate()
            except OSError:
                pass

    previous = {number: signal.signal(number, note) for number in (signal.SIGINT, signal.SIGTERM)}
    log = None
    try:
        try:
            log = open(str(console), 'ab')
        except OSError:
            log = None  # 写せなくても画面へは流す
        # TEST153: this layer continues after a boundary stop (boundary()); the
        # child says so in its stop notice (campaign116.CONTINUES_ENV).
        environment = dict(os.environ, PYTHONUNBUFFERED='1', NECROPROBE_CONTINUES_AT_BOUNDARY='1')
        child = subprocess.Popen(command, cwd=str(cwd), env=environment,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        descriptor = child.stdout.fileno()

        def copy(block):
            nonlocal log
            try:
                relay.write(block)
                relay.flush()
            except (OSError, ValueError):
                pass
            if log is not None:
                try:
                    log.write(block)
                    log.flush()
                except OSError:
                    log = None

        while True:
            try:
                ready = select.select([descriptor], [], [], 0.25)[0]
            except (OSError, ValueError):
                ready = [descriptor]
            if ready:
                block = os.read(descriptor, 65536)
                if not block:
                    break
                copy(block)
                continue
            if child.poll() is not None:
                # 子は終わった。パイプに残った分だけ読み、出力を握ったままの別プロセスは待たない。
                while True:
                    try:
                        if not select.select([descriptor], [], [], 0.2)[0]:
                            break
                    except (OSError, ValueError):
                        break
                    block = os.read(descriptor, 65536)
                    if not block:
                        break
                    copy(block)
                break
        code = child.wait()
        child.stdout.close()
    finally:
        if log is not None:
            log.close()
        for number, handler in previous.items():
            signal.signal(number, handler)
    return exit_status(code), bool(seen)


def snapshot(runtime):
    """runtime/ 直下の run ZIP とまとめZIP: 名前 → (大きさ, 更新時刻)。"""
    found = {}
    try:
        entries = list(os.scandir(str(runtime)))
    except OSError:
        return found
    for entry in entries:
        if (RUN.match(entry.name) or BUNDLE.match(entry.name)) and entry.is_file(follow_symlinks=False):
            status = entry.stat(follow_symlinks=False)
            found[entry.name] = (status.st_size, status.st_mtime_ns)
    return found


def ledger_state(spool):
    """iSH側の現在の周回の台帳から、判断に使う項目だけ。読めなければNone。"""
    try:
        path = Path(spool) / 'continuous-campaign.json'
        if path.stat().st_size > MAX_INDEX:
            return None
        value = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if type(value) is not dict or not re.fullmatch('[0-9a-f]{32}', str(value.get('campaign_id'))):
        return None
    return {'campaign_id': value['campaign_id'], 'start_intent': value.get('start_intent') is True,
            'collection_complete': value.get('collection_complete') is True,
            'recovery': bool(value.get('recovery_ids')), 'index_source': value.get('index_source'),
            'state': value.get('state'),
            'stop_reason': value.get('stop_reason'), 'last_error': value.get('last_error')}


def announced_recovery_only(console):
    """子が「回収だけで、新しいゲームは開始しない」と表示したか（表示の写しから）。"""
    try:
        with open(str(console), 'rb') as stream:
            text = stream.read(MAX_INDEX)
    except OSError:
        return False
    return RECOVERY_ONLY_NOTICE.encode('utf-8') in text


def started_now(before, after, recovery_only=False):
    """この実行が新しくゲームを始めた周回のID。始めていなければNone。

    開始は台帳の「開始の意思」で判断する。実行前から開始済みだった周回（未回収
    の続き）と、端末に残っていた記録の回収のために作られた台帳は開始ではない。
    開始を拒否されて準備のまま残った台帳は、次の実行が同じIDで開始する。
    周回の途中でLoopCtrlが再起動した台帳（-32097）も未回収のIDを持つが、
    索引を読み取り専用で回収した印（index_source）があり、開始した周回である。
    LoopCtrlは周回をメモリにだけ持つので、再起動の前に残した記録の回収も同じ
    印になる。この2つは台帳では区別できず、子が回収だけと表示したか
    （recovery_only）で分ける。表示の写しが読めない場合は周回として数える。
    """
    if after is None or not after['start_intent']:
        return None
    if after['recovery'] and (recovery_only or after.get('index_source') != 'recovered_readonly'):
        return None
    if before is not None and before['campaign_id'] == after['campaign_id'] and before['start_intent']:
        return None
    return after['campaign_id']


RECEIVED_SCHEMA = 'necrogold-received-v1'
TEST_FOLDER = re.compile(r'necro-test(\d+)(?:-build(\d+))?')


def received_list():
    """The list of received versions that ships in the source (None if unreadable)."""
    try:
        return json.loads((Path(__file__).resolve().parent / 'received.json').read_text())
    except (OSError, ValueError):
        return None


def tidy(home, current, received, say=print):
    """Remove the iSH test folders of versions whose results the developer received (user, 2026-12-13).

    A folder ``necro-test<N>-build<B>`` goes when B is at most ``through_build``;
    an older ``necro-test<N>`` without a build when N is at most
    ``through_test_without_build``. The folder this session runs from, newer
    folders, other names, files and symbolic links stay. Without a valid list
    nothing is removed. Returns the removed paths.
    """
    if (type(received) is not dict or received.get('schema') != RECEIVED_SCHEMA
            or type(received.get('through_build')) is not int
            or type(received.get('through_test_without_build')) is not int):
        return []
    home, current = Path(home), Path(current).resolve()
    chosen = []
    for path in sorted(home.iterdir()) if home.is_dir() else []:
        match = TEST_FOLDER.fullmatch(path.name)
        if not match or path.is_symlink() or not path.is_dir():
            continue
        if current == path.resolve() or path.resolve() in current.parents:
            continue
        test, build = int(match.group(1)), match.group(2)
        if (build is not None and int(build) <= received['through_build']) or (
                build is None and test <= received['through_test_without_build']):
            chosen.append(path)
    if not chosen:
        return []
    def size(path):
        total = 0
        for item in path.rglob('*'):
            if item.is_file() and not item.is_symlink():
                total += item.stat().st_size
        return total
    say('受け取り済みの版の古いフォルダを片付けます（結果は開発側で保管済み）:')
    for path in chosen:
        say('  %s（%.1f MB）' % (path.name, size(path) / 1e6))
        shutil.rmtree(path)
    return chosen


def boundary(campaign):
    """上限の区切りだけで終わった周回なら、その停止理由。それ以外はNone。

    区切りだけ、とは次の全部が索引（iSH側の試験本体が照合して書いたもの）に
    あること: 周回の停止理由が予算の区切り。回収と照合が完了。端末側は終了して
    いて、入力は確定（未確認の入力なし・送信中なし・画面の凍結なし）。全部の回
    が照合済みで、ZIPが索引と一致。対象・候補・判定できない商品は無い。最後の回
    は、端末が証明した引き継ぎ（``handoff``）か、対象なしの確認。そして周の中
    でリスタートか歩行が1回はあった（何も進まない周を繰り返さない）。
    次の周の開始そのものは試験本体が画面を確かめて行い、確かめられなければ
    開始せずに0以外で終わるので、この層は止まって人に聞く。
    """
    native = campaign.get('native')
    runs = campaign['runs']
    if (campaign['stop_reason'] not in BOUNDARIES or not campaign['readable'] or campaign.get('complete') is not True
            or not runs or type(native) is not dict or native.get('terminal') is not True
            or native.get('workers_drained') is not True or native.get('input_state') != 0
            or native.get('native_inflight') is not False or native.get('ui_frozen') is not False):
        return None
    for run in runs:
        if (run.get('verified') is not True or run.get('diagnostic_only') is not False or run.get('archive') != 'same'
                or run.get('outcome') not in ('negative', 'unassessed')):
            return None
    # 途中の回は対象なしの確認→リスタートで次へ進んだものだけ。引き継ぎで終わるのは最後の回だけ。
    if any(run.get('outcome') != 'negative' for run in runs[:-1]):
        return None
    last = runs[-1]
    if last.get('outcome') != 'negative' and last.get('stop_reason') != 'handoff':
        return None
    if not any(type(run.get(key)) is int and run[key] > 0 for run in runs for key in ('restarts', 'moves')):
        return None
    return campaign['stop_reason']


def read_index(path):
    """まとめZIPの索引（bytesと辞書）。読めなければNone。"""
    try:
        with zipfile.ZipFile(str(path)) as archive:
            item = archive.getinfo('campaign-index.json')
            if item.file_size > MAX_INDEX:
                return None
            raw = archive.read(item)
        value = json.loads(raw.decode('utf-8'))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return None
    if type(value) is not dict or type(value.get('runs')) is not list:
        return None
    return raw, value


CRACK_WALLS = {'dirt': '土壁', 'brick': '1番硬い壁'}
CRACK_SCHEMA = 'ngg2-crack-v2'
MAX_CRACKS = 48  # 1回の中のリスタートの上限と同じ（TEST166）
MAX_TERMINAL = 16 * 1024 * 1024
TERMINAL_RECORD = re.compile(r'(test-126/cycle-[0-9a-f]{32})/records/record-[0-9]+-terminal\.json')


def crack_readings(path):
    """run ZIP の終了記録にある、即リスタートの対象として受け付けた割れた壁の一覧（TEST164。受け付けた順）。

    対象が無ければ空、記録が読めない・形が違う場合は None。各辞書: kind（'dirt' / 'brick'）、x・y（自分のマス
    から見たマス。右と下が正）、score（千分率）、capture_id、image（ZIP の中の画像の名前。無ければ None）。
    """
    try:
        with zipfile.ZipFile(str(path)) as archive:
            found = [(item, TERMINAL_RECORD.fullmatch(item.filename)) for item in archive.infolist()]
            found = [(item, match.group(1)) for item, match in found if match]
            if len(found) != 1 or found[0][0].file_size > MAX_TERMINAL:
                return None
            value = json.loads(archive.read(found[0][0]).decode('utf-8'))
            names = set(archive.namelist())
    except (OSError, KeyError, ValueError, RuntimeError, EOFError, zlib.error, zipfile.BadZipFile,
            zipfile.LargeZipFile):
        # RuntimeError: 暗号化・未対応の圧縮方式・深すぎる入れ子（RecursionError）も含む。
        return None
    try:
        cracks = value['payload']['controller'].get('crack', {'schema': CRACK_SCHEMA, 'records': []})
    except (KeyError, TypeError, AttributeError):
        return None
    if (type(cracks) is not dict or cracks.get('schema') != CRACK_SCHEMA or type(cracks.get('records')) is not list
            or len(cracks['records']) > MAX_CRACKS):
        return None
    readings = []
    for crack in cracks['records']:
        if type(crack) is not dict:
            return None
        kind, x, y, score, capture = (crack.get(key) for key in ('kind', 'x', 'y', 'score', 'capture_id'))
        if (type(kind) is not str or kind not in CRACK_WALLS or any(type(n) is not int for n in (x, y, score, capture))
                or not (-11 <= x <= 11 and -5 <= y <= 4 and (x or y) and 0 <= score <= 1000 and capture > 0)):
            return None
        image = '%s/images/capture-%06d.png' % (found[0][1], capture)
        readings.append({'kind': kind, 'x': x, 'y': y, 'score': score, 'capture_id': capture,
                         'image': image if image in names else None})
    return readings


def crack_place(reading):
    """判定した壁の種類と、自分のマスから見た場所。"""
    steps = []
    if reading['x']:
        steps.append('%sへ%dマス' % ('右' if reading['x'] > 0 else '左', abs(reading['x'])))
    if reading['y']:
        steps.append('%sへ%dマス' % ('下' if reading['y'] > 0 else '上', abs(reading['y'])))
    return '%s（自分のマスから%s）' % (CRACK_WALLS[reading['kind']], '・'.join(steps))


def run_line(position, run):
    outcome = run.get('outcome')
    if run.get('diagnostic_only'):
        verdict = '診断記録のみ'
    elif outcome == 'negative':
        verdict = '商品を確認（対象なし）→ 次の回へ'
    elif outcome == 'target':
        verdict = 'のろいのゆびわを確認して停止'
    elif outcome == 'candidate':
        verdict = '指輪の候補を保持して停止'
    elif run.get('stop_reason') == 'handoff' and run.get('controller_reason') == REASONS.index('limit'):
        return '  %d回目: リスタートの上限の区切り（リスタート%s）%s' % (
            position, run.get('restarts'), '' if run.get('verified') else '［未照合］')
    else:
        reason = run.get('controller_reason')
        name = REASONS[reason] if type(reason) is int and 0 <= reason < len(REASONS) else str(run.get('stop_reason'))
        verdict = '停止（理由 %s）' % name
    line = '  %d回目: %s（歩数%s・リスタート%s）' % (position, verdict, run.get('moves'), run.get('restarts'))
    if not run.get('verified') and not run.get('diagnostic_only'):
        line += '［未照合］'
    if run.get('archive') == 'changed':
        line += '［ZIPが索引と一致しません］'
    elif run.get('archive') == 'absent':
        line += '［ZIPが見つかりません］'
    return line


class Session:
    def __init__(self, root, *, ask=read_line, say=None, relay=None, spool=None, clock=None, options=(), home=None):
        self.root = Path(root)
        self.home = Path(home) if home is not None else Path.home()
        self.runtime = self.root / 'runtime'
        self.ask = ask
        self.say = say or (lambda text: print(text, flush=True))
        self.relay = relay if relay is not None else sys.stdout.buffer
        self.spool = Path(spool) if spool is not None else Path.home() / '.necroprobe' / 'runtime' / 'test-126'
        self.clock = clock or (lambda: time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
        self.command = COMMAND + list(options)
        self.record = None
        self.work = None

    # ---- 記録 ----
    def client(self):
        try:
            request = json.loads((self.root / 'release' / 'request.json').read_text())
            return {'test': request.get('test'), 'build': request.get('build'), 'product': request.get('product')}
        except (OSError, ValueError, AttributeError):
            return {'test': None, 'build': None, 'product': None}

    def save(self):
        atomic(self.work / 'session.json', json.dumps(self.record, ensure_ascii=True, indent=1, sort_keys=True).encode())

    def open(self):
        stamp = self.clock()
        name = stamp
        for suffix in range(1, 1000):
            try:
                (self.runtime / 'session').mkdir(parents=True, exist_ok=True)
                (self.runtime / 'session' / name).mkdir()
                break
            except FileExistsError:
                name = '%s-%d' % (stamp, suffix)
        else:
            raise OSError('session folder')
        self.work = self.runtime / 'session' / name
        self.record = {'schema': SCHEMA, 'session': name, 'client': self.client(), 'started': stamp,
                       'command': self.command, 'executions': [], 'rounds': {}, 'closed': None,
                       'closed_by': None, 'returned': []}
        self.save()

    # ---- 1回の実行 ----
    def analyse(self, before, after):
        """子の前後で増えた・変わったまとめZIPから、周回と回の表を作る。"""
        newest = {}
        for name in sorted(after):
            match = BUNDLE.match(name)
            if match and before.get(name) != after[name]:
                campaign, revision = match.group(1), int(match.group(2))
                if campaign not in newest or revision > newest[campaign][0]:
                    newest[campaign] = (revision, name)
        campaigns = []
        for campaign, (revision, name) in sorted(newest.items(), key=lambda item: after[item[1][1]][1]):
            loaded = read_index(self.runtime / name)
            size, digest = sha256_file(self.runtime / name)
            entry = {'campaign_id': campaign, 'revision': revision, 'file': name, 'bytes': size, 'sha256': digest,
                     'round': None, 'readable': loaded is not None, 'stop_reason': None, 'complete': None,
                     'native': None, 'runs': []}
            if loaded is not None:
                index = loaded[1]
                entry['stop_reason'] = index.get('stop_reason')
                entry['complete'] = index.get('complete') is True and index.get('collection_complete') is True
                native = index.get('native_status')
                if type(native) is dict:
                    entry['native'] = {key: native.get(key) for key in (
                        'terminal', 'workers_drained', 'input_state', 'native_inflight', 'ui_frozen', 'stop_reason')}
                for run in index['runs']:
                    if type(run) is not dict or not re.fullmatch('[0-9a-f]{32}', str(run.get('run_id'))):
                        continue
                    row = {key: run.get(key) for key in (
                        'run_id', 'index', 'outcome', 'stop_reason', 'controller_reason', 'moves', 'restarts',
                        'verified', 'diagnostic_only', 'assessment_adopted', 'archive_sha256', 'archive_bytes')}
                    path = self.runtime / ('test-126-%s.zip' % row['run_id'])
                    if not path.is_file() or path.is_symlink():
                        row['archive'] = 'absent'
                    elif sha256_file(path) == (row['archive_bytes'], row['archive_sha256']):
                        row['archive'] = 'same'
                    else:
                        row['archive'] = 'changed'
                    entry['runs'].append(row)
            campaigns.append(entry)
        return campaigns

    def latest(self):
        """周回ごとに、このセッションで見た最も新しい版のまとめZIPの行。"""
        found = {}
        for entry in self.record['executions']:
            for campaign in entry['campaigns']:
                known = found.get(campaign['campaign_id'])
                if known is None or campaign['revision'] >= known['revision']:
                    found[campaign['campaign_id']] = campaign
        return found

    def show(self, entry):
        shown = False
        for campaign in entry['campaigns']:
            shown = True
            if campaign['campaign_id'] == entry['started_campaign']:
                pass
            elif campaign['round'] is not None:
                self.say('%d周目の記録を回収しました:' % campaign['round'])
            else:
                self.say('前回までの未回収分を回収しました（周回 %s、ゲームは新しく開始していません）:'
                         % campaign['campaign_id'][:8])
            if not campaign['readable']:
                self.say('まとめZIPの索引を読めません: %s' % campaign['file'])
            for position, run in enumerate(campaign['runs'], 1):
                self.say(run_line(position, run))
                if run['archive'] == 'same' and not run.get('diagnostic_only'):
                    self.show_cracks(run)
                if run['archive'] == 'changed':
                    self.say('    test-126-%s.zip は索引と一致しません（そのまま返却します）。' % run['run_id'])
                elif run['archive'] == 'absent':
                    self.say('    test-126-%s.zip が runtime に見つかりません。' % run['run_id'])
        if entry['started_campaign'] is not None and not any(
                campaign['campaign_id'] == entry['started_campaign'] for campaign in entry['campaigns']):
            shown = True
            self.say('%d周目の記録はまだ回収できていません。' % entry['number'])
        if not shown:
            self.say('この実行では新しい周回の記録がありません（ゲームは新しく開始していません）。')

    def show_cracks(self, run):
        """TEST164: 割れた壁を見つけてその階を離れた判定を、見つけた順に表示する（どの壁の、どのマスか）。"""
        readings = crack_readings(self.runtime / ('test-126-%s.zip' % run['run_id']))
        if readings is None:
            self.say('    割れた壁の記録を読めませんでした（ZIPはそのまま返却します）。')
            return
        for reading in readings:
            image = ('画像 %s' % reading['image'].rsplit('/', 1)[1] if reading['image'] is not None
                     else '画像はZIPにありません')
            self.say('    割れた壁を見つけました（すぐリスタートする壁）: %s、%s' % (crack_place(reading), image))

    def rate(self):
        reached = total = 0
        for campaign in self.latest().values():
            if campaign['round'] is not None:
                for run in campaign['runs']:
                    total += 1
                    reached += run.get('outcome') in REACHED
        return reached, total

    def menu(self):
        self.say('止まった場面を番号で選んでください（Enterで省略。複数は空白で区切る。番号に無ければ文章で）:')
        for number, (_key, label) in enumerate(SCENES, 1):
            self.say('  %d  %s' % (number, label))
        return parse_scene(self.ask('> '))

    def once(self, number):
        entry = {'position': len(self.record['executions']) + 1, 'number': None, 'started_campaign': None,
                 'started': self.clock(), 'ended': None, 'exit': None, 'interrupted': False,
                 'console': 'console-%02d.txt' % (len(self.record['executions']) + 1),
                 'ledger': {'before': None, 'after': None}, 'campaigns': [], 'scene': None, 'continued': None}
        self.record['executions'].append(entry)
        before = snapshot(self.runtime)
        entry['ledger']['before'] = ledger = ledger_state(self.spool)
        self.save()
        self.say('')
        if ledger is not None and ledger['start_intent'] and not ledger['collection_complete']:
            self.say('── 未回収の記録の回収から始めます（新しいゲームは開始しません）──')
        else:
            self.say('── %d周目を開始します ──' % number)
        try:
            code, interrupted = run_child(self.command, self.work / entry['console'], self.relay, cwd=self.root)
        except OSError as error:
            self.say('試験本体を起動できません: %s' % error.__class__.__name__)
            code, interrupted = 127, False
        entry['ended'] = self.clock()
        entry['exit'] = code
        entry['interrupted'] = interrupted
        entry['ledger']['after'] = after = ledger_state(self.spool)
        entry['campaigns'] = self.analyse(before, snapshot(self.runtime))
        started = started_now(ledger, after, announced_recovery_only(self.work / entry['console']))
        if started is None and ledger is None and after is None:
            # 台帳を読めない場合だけ、増えたまとめZIPをこの実行の周として扱う
            fresh = [c['campaign_id'] for c in entry['campaigns'] if c['campaign_id'] not in self.record['rounds']]
            started = fresh[-1] if fresh else None
        if started is not None and started not in self.record['rounds']:
            entry['number'] = number
            entry['started_campaign'] = started
            self.record['rounds'][started] = number
        for campaign in entry['campaigns']:
            campaign['round'] = self.record['rounds'].get(campaign['campaign_id'])
        self.save()
        self.say('')
        self.say('── %s ──' % ('%d周目の結果' % number if entry['number'] is not None else '実行の結果'))
        self.show(entry)
        reached, total = self.rate()
        if total:
            self.say('商品確認まで進んだ回: %d/%d（このセッションの合計）' % (reached, total))
        if code != 0:
            self.say(EXITS.get(code, '終了コード %d で終わりました。' % code))
        return entry

    # ---- 全体 ----
    def run(self):
        self.finish_earlier()
        self.open()
        try:
            tidy(self.home, self.root, received_list(), say=self.say)
        except OSError as error:
            self.say('古いフォルダの片付けに失敗しました（試験は続けます）: %s' % error)
        client = self.record['client']
        self.say('実機試験セッション %s（iSH側: TEST%s / build%s）' % (
            self.record['session'], client['test'], client['build']))
        self.say('ゲームは通常1-1のポーズ画面にしておいてください。止めるときは Ctrl-C です。')
        number = 1
        last = 0
        closed_by = 'user'
        first = True
        unattended = False
        try:
            while True:
                if not first and not unattended:
                    answer = self.ask('ゲームを通常1-1のポーズ画面に戻してからEnter（終わるなら q）: ')
                    if answer is None or unicodedata.normalize('NFKC', answer).strip().lower() in ('q', 'quit', 'exit'):
                        break
                first = False
                entry = self.once(number)
                last = entry['exit']
                if entry['number'] is not None:
                    number += 1
                cancelled = entry['interrupted'] or last == 130
                unattended = False
                if entry['number'] is not None and last == 0 and not cancelled:
                    started = [c for c in entry['campaigns'] if c['campaign_id'] == entry['started_campaign']]
                    entry['continued'] = boundary(started[0]) if len(started) == 1 else None
                    if entry['continued'] is not None:
                        self.save()
                        self.say('%d周目は上限の区切り（%s）で終わり、記録の回収と照合は済んでいます。'
                                 '触らずにそのままにしてください。自動で次の周を始めます（止めるときは Ctrl-C）。'
                                 % (entry['number'], entry['continued']))
                        if entry['continued'] == 'run_limit':
                            self.say(RUN_LIMIT_HINT)
                        unattended = True
                        continue
                if entry['number'] is not None or cancelled:
                    entry['scene'] = self.menu()
                    self.save()
                if cancelled:
                    closed_by = 'cancelled'
                    break
                if last != 0:
                    self.say('自動では次へ進みません。もう一度実行すると、未回収の記録があれば試験本体が先に回収します'
                             '（その実行では新しいゲームは始まりません）。')
        except KeyboardInterrupt:
            # 質問の途中のCtrl-C: セッションを終えて返却フォルダを作る
            closed_by = 'cancelled'
            self.say('')
        try:
            self.close(closed_by)
        except (OSError, ValueError, zipfile.BadZipFile) as error:
            self.say('返却フォルダを作れませんでした（%s）。記録は %s に残っています。次に sh run.sh を実行すると作り直します。'
                     % (error.__class__.__name__, self.shown(self.work)))
            return RETURN_FAILED
        return last

    def finish_earlier(self):
        """途中で終わった前回までのセッションを閉じ、返却フォルダを作る。"""
        try:
            names = sorted(name for name in os.listdir(str(self.runtime / 'session')) if SESSION.match(name))
        except OSError:
            return
        for name in names:
            work = self.runtime / 'session' / name
            if (self.runtime / 'return' / name).exists():
                continue
            try:
                record = json.loads((work / 'session.json').read_text())
            except (OSError, ValueError):
                continue
            if type(record) is not dict or record.get('schema') != SCHEMA or record.get('session') != name:
                continue
            current = (self.work, self.record)
            self.work, self.record = work, record
            try:
                self.close('next_start', quiet=True)
                self.say('前回のセッション %s を閉じました。返却フォルダ: %s' % (name, self.shown(self.runtime / 'return' / name)))
            except (OSError, ValueError, zipfile.BadZipFile):
                self.say('前回のセッション %s の返却フォルダを作れませんでした（記録は残っています）。' % name)
            finally:
                self.work, self.record = current

    def shown(self, path):
        try:
            return str(Path(path).relative_to(self.root))
        except ValueError:
            return str(path)

    def close(self, closed_by, quiet=False):
        name = self.record['session']
        target = self.runtime / 'return' / name
        part = self.runtime / 'return' / (name + '.part')
        if part.exists():
            shutil.rmtree(str(part))
        part.mkdir(parents=True)
        returned = []
        whole = set()
        indexes = []
        records = []
        for campaign in sorted(self.latest().values(), key=lambda item: item['file']):
            for run in campaign['runs']:
                run['returned'] = None  # 'whole': ZIPのまま、'records': 画像以外を session ZIP に
            path = self.runtime / campaign['file']
            loaded = read_index(path) if path.is_file() else None
            if loaded is not None:
                indexes.append(('campaigns/%s-r%d.json' % (campaign['campaign_id'], campaign['revision']), loaded[0]))
            runs = campaign['runs']
            for position, run in enumerate(runs):
                source = self.runtime / ('test-126-%s.zip' % run['run_id'])
                if not source.is_file() or source.is_symlink():
                    continue
                if position == len(runs) - 1:
                    if run['run_id'] in whole:
                        continue
                    whole.add(run['run_id'])
                    copy = part / source.name
                    shutil.copyfile(str(source), str(copy))
                    size, digest = sha256_file(copy)
                    returned.append({'name': source.name, 'bytes': size, 'sha256': digest,
                                     'campaign_id': campaign['campaign_id'], 'archive': run['archive']})
                    run['returned'] = 'whole'
                elif run['archive'] == 'same':
                    records.append((run, source))
        self.record['returned'] = returned
        self.record['closed'] = self.clock()
        self.record['closed_by'] = self.record.get('closed_by') or closed_by
        archive_name = 'session-%s.zip' % name
        with zipfile.ZipFile(str(part / archive_name), 'w', zipfile.ZIP_DEFLATED) as archive:
            for entry in self.record['executions']:
                console = self.work / entry['console']
                if console.is_file():
                    archive.write(str(console), 'console/' + entry['console'])
            for member, raw in indexes:
                if member not in archive.namelist():
                    archive.writestr(member, raw)
            done = set()
            for run, source in records:
                if run['run_id'] in done or run['run_id'] in whole:
                    continue
                done.add(run['run_id'])
                body = records_only(source)
                if body is not None:
                    archive.writestr(zipfile.ZipInfo('runs/test-126-%s.records.zip' % run['run_id'],
                                                     date_time=time.gmtime()[:6]), body, zipfile.ZIP_STORED)
                    run['returned'] = 'records'
            # 最後に書く: 回ごとの返却の印は、要約を実際に書けたかで決まる
            self.save()
            archive.writestr('session.json', (self.work / 'session.json').read_bytes())
        with zipfile.ZipFile(str(part / archive_name)) as check:
            if check.testzip() is not None:
                raise zipfile.BadZipFile(archive_name)
        os.replace(str(part), str(target))
        if quiet:
            return
        files = sorted(target.iterdir())
        total = sum(path.stat().st_size for path in files)
        reached, runs = self.rate()
        self.say('')
        self.say('── セッションを終了しました ──')
        if runs:
            self.say('商品確認まで進んだ回: %d/%d' % (reached, runs))
        self.say('返却フォルダ: %s' % self.shown(target))
        self.say('このフォルダの中身を全部送ってください（%d個、合計%.1fMB）。返すのはこのフォルダだけです。'
                 % (len(files), total / 1048576.0))
        for path in files:
            self.say('  %s' % path.name)


def records_only(source):
    """run ZIP から画像以外の全項目と、割れた壁の判定に使った画像を、同じ名前・同じbytesで写したZIP（bytes）。"""
    judged = {reading['image'] for reading in crack_readings(source) or ()}
    body = io.BytesIO()
    try:
        with zipfile.ZipFile(str(source)) as original, zipfile.ZipFile(body, 'w', zipfile.ZIP_DEFLATED) as copy:
            for item in original.infolist():
                if (item.is_dir() or item.filename not in judged
                        and ('/images/' in item.filename or item.filename.lower().endswith('.png'))):
                    continue
                if item.file_size > MAX_ARCHIVE:
                    return None
                copy.writestr(zipfile.ZipInfo(item.filename, date_time=item.date_time), original.read(item),
                              zipfile.ZIP_DEFLATED)
    except (OSError, zipfile.BadZipFile, ValueError):
        return None
    return body.getvalue()


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments == ['--check']:
        root = Path.cwd()
        client = Session(root).client()
        print('%s / TEST%s build%s' % (SCHEMA, client['test'], client['build']))
        return 0
    if len(set(arguments)) != len(arguments) or any(argument not in OPTIONS for argument in arguments):
        print('使い方: sh run.sh [--python-crypto]', file=sys.stderr)
        return 2
    session = Session(Path.cwd(), options=arguments)
    try:
        return session.run()
    except KeyboardInterrupt:
        print('中断しました。次に sh run.sh を実行すると、このセッションの返却フォルダを作ります。', flush=True)
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
