build5021のリセマラ（2026-12-11）では、RSまで進んだのは4周目1回目だけで、4回止まりました。今回は停止ごとに特例を足すのをやめ、停止を系統に分けて一般的な規則で直しました。

- 移動の判定（1周目・2周目・4周目2回目）：実際に1マス動いたのに、暗い場所（模様のある画素が少ない）や、扉に入って店内が一気に明るくなった画像で「不明」になり止まっていました。画面をマスの大きさの区画に分け、区画ごとに前後の画像を合わせ、多数の区画が同じずれで一致したときだけ、そのずれを動いた量とします。照明の変化や暗がりは画面の一部しか変えないため、多数の一致は崩れません。指示した方向にちょうど1マスなら移動、0なら静止、それ以外は従来どおり不明です。主人公と行き先が保護されていない床のときだけ判断し、壁・扉・金・アイテムへの移動とは読みません。1周目は、最初の票の取消のきっかけになった画像も静止と判断できます（ビートスキップの文字は判定を変えません）。
- 通路の候補（3周目）：リスタート判断の画像で、左上の通路の入口が暗かったため候補にならず、12回で終わっていました。部屋の上または左の壁の列に、両側を壁に挟まれた欠け（床または暗いマス）があり、その外側に通路の壁が見えていれば、入口が暗くても通路の候補にします。行うのは見えている床を歩いて近づくことだけです。

- 停止時の記録（12月10日に約束していたもの）：各回の最終記録に、制御への全入力（毎拍の判断を含む）、画面判定ごとの結果と直後の状態、停止直前の制御の内部状態を入れました。手元で同じ入力から停止までを再生できるので、原因を画像からの推定でなく確かめられます。記録は診断専用で、操作の判断には使いません。保存容量に収まらない回は記録を省き、従来どおり保存します。

受け取った全19回分の実画像（ラベル308件）で、確認済みの判定が逆になったものは0件、新しく正しく判断できたものは18件でした。床が見えている受領画像335枚で通路の候補が変わったのは2枚だけで、どちらも次の画像で通路だと確かめました。この値は受け取った画像を見て決めたため、今回の実機の画像が初めての独立した確認になります。過去の修正の試験は変えずに合格しており、新しい規則を加えたコアでも、変わるのは旧規則の較正上の否定だけであることを一覧で確かめています。対象の候補を優先して保持すること、未観測の商品を対象なしとしないこと、自動購入しないことは変えていません。

まだ直していないこと（相談中）：
- 4周目2回目の商品列で、3つ目の右隣が暗く「4つ目がない」と証明できずに保留する件（店内へ1マス入って見直す案）。
- 候補なしでリスタート12回に達したときに、リセマラ全体を終えずに次の回へ続ける件。

TEST142の配布物です（build 5025）。

1. LoopCtrlのサーバーが動いていれば **Stop Server** を押します。今回の `LoopCtrl.ipa` をSideStoreで上書きし、LoopCtrlを完全終了して開き直し、**Start Server** を押します。
2. ゲームを通常1-1のポーズ画面にし、iSHで次のコマンドを貼り付けて実行してください。このReleaseからソースを取得し、SHA-256を確認して新しいフォルダ `~/necro-test142-build5025/` に展開し、そのまま開始します。

```sh
python3 -B - <<'PY'
import hashlib, io, os, re, urllib.request, zipfile
from pathlib import Path
print('ソースを取得しています…', flush=True)
try:
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test142-build5025/source.zip', timeout=60) as response:
        data = response.read(16*1024*1024+1)
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test142-build5025/SHA256SUMS.txt', timeout=60) as response:
        checks = response.read(4097)
    rows = checks.decode('ascii').splitlines()
    if (len(checks) > 4096 or len(rows) != 2
            or re.fullmatch(r'[0-9a-f]{64}  LoopCtrl\.ipa', rows[0]) is None
            or re.fullmatch(r'[0-9a-f]{64}  source\.zip', rows[1]) is None):
        raise ValueError()
    source_sha = rows[1].split('  ', 1)[0]
    if len(data) > 16*1024*1024 or hashlib.sha256(data).hexdigest() != source_sha:
        raise ValueError()
    dst = Path.home()/'necro-test142-build5025'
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
cd "$HOME"/necro-test142-build5025/necrogold-automation && sh test_126_retained.sh --until-target
```

候補の配置までのリスタート→金壁/通路→商店→全商品の確認→対象なしなら次のリスタート、まで進むかを確認してください。特に、暗い場所や店に入る1歩で止まらないか、入口の暗い上/左通路を候補にして近づくかを見てください。終了時は表示された今回のZIP（`test-126-*.zip` と `test-126-campaign-*.zip`）を全て返してください。ZIPは新しいフォルダの `runtime` に保存されます。
