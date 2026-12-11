build5020のリセマラ（2026-12-10）では、2周目の1〜3回目はリスタートできましたが、3件で止まりました。画像と記録を確かめた原因と、今回の変更は次のとおりです。

- 1周目1回目（一歩歩いて停止 `screen`）：上への通路の票を出し直す途中で、画面の照明だけが揺らぎ、地形のラベル（床・石・土）は1つも変わっていない画像が来ました。従来は、票を出し直すには遠方の土→床と土→石の両方の変化を求めていたため、止まりました。ラベルが1つも変わらず、その場で静止していると直接確かめられる場合に限り、票を出し直します。材質が変わる場合は、これまでどおり両方の変化を求めます。
- 2周目4回目（商品が見えているのに停止 `screen`）：店の右の扉の中に立ち、3商品が見えていましたが、看板の右側が暗く、判定は不明でした。この場合は店内へ横に一歩だけ観測する権利がありますが、店内の暗い床を土と読んでいたため、一歩を出しませんでした。扉の枠（上下が金壁）の中にいて、同じ行が床・土だけで反対側の金壁まで続き、全商品がその間にあり、保護されたマスでない場合に限り、その土を床とみなして観測の一歩を出します。石・不明・扉・開いた行・壁の外の商品があれば、これまでどおり止まります。
- 3周目1回目（上の扉から入って下へ見に行かずに停止 `goods`）：扉から横に2歩・下に3歩で商品を見に行く経路の1歩目は出ましたが、iPhoneでは画像の取得と判定に1歩あたり約380msかかり、2歩目以降は1歩に2拍かかります。従来の期限は毎拍歩く前提で、2歩目の前に間に合わないと判断して保留していました。連続リセマラの構成でだけ、この経路の期限を最初の目標から10拍にします。期限は1回だけ決めて延長しません。1歩目の猶予は従来のままです。

過去の修正（TEST101・118・124・125・139・140など）の試験は変えず、合格しています。公開前に、受け取った全14回分（TEST139〜141、337枚）の実画像で新しい判定を確かめ、働くのは止まった店の画像と、TEST139の同じ店の2枚だけで、その2枚では実際の動きが変わらないことを確かめました。対象の候補を優先して保持すること、未観測の商品を対象なしとしないこと、自動購入しないことは変えていません。

TEST141の配布物です。

1. LoopCtrlのサーバーが動いていれば **Stop Server** を押します。今回の `LoopCtrl.ipa` をSideStoreで上書きし、LoopCtrlを完全終了して開き直し、**Start Server** を押します。
2. ゲームを通常1-1のポーズ画面にし、iSHで次のコマンドを貼り付けて実行してください。このReleaseからソースを取得し、SHA-256を確認して新しいフォルダ `~/necro-test141-build5021/` に展開し、そのまま開始します。

```sh
python3 -B - <<'PY'
import hashlib, io, os, re, urllib.request, zipfile
from pathlib import Path
print('ソースを取得しています…', flush=True)
try:
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test141-build5021/source.zip', timeout=60) as response:
        data = response.read(16*1024*1024+1)
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test141-build5021/SHA256SUMS.txt', timeout=60) as response:
        checks = response.read(4097)
    rows = checks.decode('ascii').splitlines()
    if (len(checks) > 4096 or len(rows) != 2
            or re.fullmatch(r'[0-9a-f]{64}  LoopCtrl\.ipa', rows[0]) is None
            or re.fullmatch(r'[0-9a-f]{64}  source\.zip', rows[1]) is None):
        raise ValueError()
    source_sha = rows[1].split('  ', 1)[0]
    if len(data) > 16*1024*1024 or hashlib.sha256(data).hexdigest() != source_sha:
        raise ValueError()
    dst = Path.home()/'necro-test141-build5021'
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
cd "$HOME"/necro-test141-build5021/necrogold-automation && sh test_126_retained.sh --until-target
```

候補の配置までのリスタート→金壁/通路→商店→全商品の確認→対象なしなら次のリスタート、まで進むかを確認してください。終了時は表示された今回のZIP（`test-126-*.zip` と `test-126-campaign-*.zip`）を全て返してください。ZIPは新しいフォルダの `runtime` に保存されます。
