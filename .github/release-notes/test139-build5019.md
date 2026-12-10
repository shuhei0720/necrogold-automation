build5017のリセマラ（2026-12-10）では、1周目・2周目とも全3商品が見えた後にリスタートせず止まりました（停止理由 `screen`）。2件とも、店に入った直後の画面がまだ揺れている間の処理が原因でした。

- 1周目：店の入口で一歩分の移動を確認する途中、揺れている画像を待つ処理が拍の推定を破棄していました。そのため、元の一歩を移動と確認した直後の判定し直しが拒否されていました。この場合に限り、判定し直しを受け付けます。以後の入力には、これまでどおり新しい静止の確認と拍の推定が必要です。
- 2周目：上の扉から入った最初の画像では、中央の商品の下の価格欄だけが判定できず、次の画像でその欄が揃いました。連続リセマラでは、この1か所だけが揃った組に限り、後の画像で商品を判定し直します。商品・金壁・他の価格欄・周囲の変化があるときは、これまでどおり判定し直しません。

対象の候補を優先して保持すること、未観測の商品を対象なしとしないこと、自動購入しないことは変えていません。build5017の起動準備の修正も含みます。

TEST139の配布物です（`test126-build5019` と同じIPA・ソース、SHA-256も同じ）。

1. LoopCtrlのサーバーが動いていれば **Stop Server** を押します。今回の `LoopCtrl.ipa` をSideStoreで上書きし、LoopCtrlを完全終了して開き直し、**Start Server** を押します。
2. ゲームを通常1-1のポーズ画面にし、iSHで次のコマンドを貼り付けて実行してください。このReleaseからソースを取得し、SHA-256を確認して新しいフォルダ `~/necro-test139-build5019/` に展開し、そのまま開始します。

```sh
python3 -B - <<'PY'
import hashlib, io, os, re, urllib.request, zipfile
from pathlib import Path
print('ソースを取得しています…', flush=True)
try:
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test139-build5019/source.zip', timeout=60) as response:
        data = response.read(16*1024*1024+1)
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test139-build5019/SHA256SUMS.txt', timeout=60) as response:
        checks = response.read(4097)
    rows = checks.decode('ascii').splitlines()
    if (len(checks) > 4096 or len(rows) != 2
            or re.fullmatch(r'[0-9a-f]{64}  LoopCtrl\.ipa', rows[0]) is None
            or re.fullmatch(r'[0-9a-f]{64}  source\.zip', rows[1]) is None):
        raise ValueError()
    source_sha = rows[1].split('  ', 1)[0]
    if len(data) > 16*1024*1024 or hashlib.sha256(data).hexdigest() != source_sha:
        raise ValueError()
    dst = Path.home()/'necro-test139-build5019'
    dst.mkdir(mode=0o700)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        archive.extractall(dst)
    scripts = list(dst.glob('*/test_126_retained.sh'))
    if len(scripts) != 1:
        raise ValueError()
    os.chdir(scripts[0].parent)
    fd = os.open('/dev/tty', os.O_RDONLY)
    os.dup2(fd, 0)
    os.close(fd)
except Exception:
    raise SystemExit('取得内容または保存先を確認できません。既存の記録を変更せず、ゲームは開始していません。') from None
print('取得完了。今回と未回収の記録を保護して開始します。', flush=True)
os.execvp('sh', ['sh', 'test_126_retained.sh', '--until-target'])
PY
```

2回目以降は、次の1行で同じフォルダから開始します。

```sh
cd "$HOME"/necro-test139-build5019/necrogold-automation && sh test_126_retained.sh --until-target
```

候補の配置までのリスタート→金壁/通路→商店→全商品の確認→対象なしなら次のリスタート、まで進むかを確認してください。終了時は表示された今回のZIP（`test-126-*.zip` と `test-126-campaign-*.zip`）を全て返してください。ZIPは新しいフォルダの `runtime` に保存されます。
