build5019のリセマラ（2026-12-10）では、3周目の1回目・2回目はリスタートできましたが、3件で止まりました。画像と記録を確かめたところ、3件とも敵の移動は直接の原因ではありませんでした。

- 1周目1回目（通路で停止 `movement`）：左へ実際に一歩進んでいましたが、開始部屋の文字が消える途中と照明の変化で、画像の比較が通常の基準をわずかに超えただけでした。既存の通路の確認は金壁か石2個以上を必要とし、この通路は石が1個でした。地形のラベル（床・石・土）が一歩分の平行移動で一致し、画像の独立した確認もすべて一致する場合に限り、移動と確認します。
- 2周目1回目（左の扉を開けて停止 `screen`）：扉を開けた直後、画面下端の行を拍のマーカーが横切り、不明だったセルが土と判定されました。左右の扉を開けた後で判定結果が安全な場合に限り、最下行のこの変化を静止と扱います。上方向と他の行は、これまでどおりです。
- 3周目3回目（上の扉を開けて停止 `goods`）：扉の先の商品の列が右寄りで、上へ一歩だけ観測する条件（商品の範囲が画面の中央部に収まること）を満たしませんでした。保護の範囲が商品だけで正確に説明できる場合に限り、左右の範囲を外して観測の一歩を出します。説明できない範囲があるときは、これまでどおり止まります。

過去の修正（TEST091・097・109・125・139など）の試験は変えず、全て合格しています。公開前に、受け取った全8回分（リスタートできた回を含む）の実画像で修正前と修正後の判定を比べました。違いは止まった3か所と、リスタートできた回の2枚だけで、その2枚は実際の動きを変えないことを確かめました。対象の候補を優先して保持すること、未観測の商品を対象なしとしないこと、自動購入しないことは変えていません。

TEST140の配布物です。

1. LoopCtrlのサーバーが動いていれば **Stop Server** を押します。今回の `LoopCtrl.ipa` をSideStoreで上書きし、LoopCtrlを完全終了して開き直し、**Start Server** を押します。
2. ゲームを通常1-1のポーズ画面にし、iSHで次のコマンドを貼り付けて実行してください。このReleaseからソースを取得し、SHA-256を確認して新しいフォルダ `~/necro-test140-build5020/` に展開し、そのまま開始します。

```sh
python3 -B - <<'PY'
import hashlib, io, os, re, urllib.request, zipfile
from pathlib import Path
print('ソースを取得しています…', flush=True)
try:
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test140-build5020/source.zip', timeout=60) as response:
        data = response.read(16*1024*1024+1)
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test140-build5020/SHA256SUMS.txt', timeout=60) as response:
        checks = response.read(4097)
    rows = checks.decode('ascii').splitlines()
    if (len(checks) > 4096 or len(rows) != 2
            or re.fullmatch(r'[0-9a-f]{64}  LoopCtrl\.ipa', rows[0]) is None
            or re.fullmatch(r'[0-9a-f]{64}  source\.zip', rows[1]) is None):
        raise ValueError()
    source_sha = rows[1].split('  ', 1)[0]
    if len(data) > 16*1024*1024 or hashlib.sha256(data).hexdigest() != source_sha:
        raise ValueError()
    dst = Path.home()/'necro-test140-build5020'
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
cd "$HOME"/necro-test140-build5020/necrogold-automation && sh test_126_retained.sh --until-target
```

候補の配置までのリスタート→金壁/通路→商店→全商品の確認→対象なしなら次のリスタート、まで進むかを確認してください。終了時は表示された今回のZIP（`test-126-*.zip` と `test-126-campaign-*.zip`）を全て返してください。ZIPは新しいフォルダの `runtime` に保存されます。
