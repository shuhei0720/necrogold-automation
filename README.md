# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

## TEST177　音量を変えた時に読めずに終わる回と、見えている通路へ歩き出さない階を直した版

[実機試験用IPA（build5062）](https://github.com/shuhei0720/necrogold-automation/releases/download/test177-build5062/LoopCtrl.ipa)・[完全ソース](https://github.com/shuhei0720/necrogold-automation/releases/download/test177-build5062/source.zip)・[SHA-256](https://github.com/shuhei0720/necrogold-automation/releases/download/test177-build5062/SHA256SUMS.txt)

TEST176（build5061）の実機テスト（24回）で見つかった2つを直した版です。使い方は同じで、LoopCtrlの「リセマラ」画面の「開始」を1回押すだけです。iSHは要りません。

- **音量を変えた時（1回）**: 音量のバーがポーズボタンの上に出ている間は、ポーズだけを待ち、消えたら押す。歩く操作は続ける。
- **通路が見えているのに歩き出さない（1回）**: 一度確かめた通路は、画面が動いていない間、暗い入口の見え方の揺れでは取り消さない。
- **変えていないもの**: 画面の読み、商品の判定、タップする場所、リスタートの判断、拍や時間の値、記録と掃除。指輪かもしれない商品は止まって知らせ、自動購入はしない。

iPhone上では未確認です。計画と根拠: [計画](docs/plans/test177-volume-bar-first-view-flicker.md)、[レビュー](docs/reviews/test177-review.md)。TEST176の内容は[計画](docs/plans/test176-motion-once-still-view-rest.md)、TEST175の内容は[計画](docs/plans/test175-edge-item-neighbour.md)、TEST174の内容は[計画](docs/plans/test174-storage-returned.md)、TEST173の内容は計画[1](docs/plans/test173-floor-label-bright-wall.md)・[2](docs/plans/test173-storage-breakdown.md)、TEST172の内容は[計画](docs/plans/test172-receipt-fixes.md)、TEST171の内容は計画[1](docs/plans/test171-finished-tap-goes-on.md)・[2](docs/plans/test171-covered-pause-button.md)・[3](docs/plans/test171-return-after-own-pause.md)。

1. SideStoreは**Nightly版**を使ってください（安定版0.6.4ではLoopCtrlのインストールが `extension ... not found` で失敗します）。LoopCtrlのサーバーが動いていれば **Stop Server** を押します。今回のReleaseの `LoopCtrl.ipa` をSideStoreで上書きし、LoopCtrlを完全終了して開き直します。「リセマラ」の画面が出ます。
2. ゲームの設定は、拍の棒を表示・心臓を非表示・商品名を非表示のままにしてください。ゲームをいつもの通常1-1のポーズ画面にします。
3. LoopCtrlに戻り、**「開始」** を1回押します。ゲームへ自動で切り替わったら、触らずに待ちます。「先に準備が必要です」と出たら、「準備の画面を開く」から今までどおりディスクイメージのマウントを行い、もう一度「開始」を押します。
4. 止めるときは、ホームへ戻るかLoopCtrlを開きます。のろいのゆびわを見つけた時は店の前でポーズして止まり、通知が出ます。
5. 終わったら **「記録を送る（調査用）」** を押し、出てきたファイルを全部送ってください（最大19個）。「あとN回分が残っています」と出たら、もう一度押して続きも送ってください（表示が消えるまで。続けて遊ぶ前に）。

### 予備: 今までのiSHの方法

アプリの画面で始められない時だけ使います。上の1・2の後、LoopCtrlの歯車から今までの画面を開いて **Start Server** を押し、iSHで次を実行します。終わったら `runtime/return/<日時>/` の中身を全部返してください。アプリの「開始」と同時には使わないでください。

```sh
python3 -B - <<'PY'
import hashlib, io, os, re, urllib.request, zipfile
from pathlib import Path
print('ソースを取得しています…', flush=True)
try:
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test177-build5062/source.zip', timeout=60) as response:
        data = response.read(16*1024*1024+1)
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test177-build5062/SHA256SUMS.txt', timeout=60) as response:
        checks = response.read(4097)
    rows = checks.decode('ascii').splitlines()
    if (len(checks) > 4096 or len(rows) != 2
            or re.fullmatch(r'[0-9a-f]{64}  LoopCtrl\.ipa', rows[0]) is None
            or re.fullmatch(r'[0-9a-f]{64}  source\.zip', rows[1]) is None):
        raise ValueError()
    source_sha = rows[1].split('  ', 1)[0]
    if len(data) > 16*1024*1024 or hashlib.sha256(data).hexdigest() != source_sha:
        raise ValueError()
    dst = Path.home()/'necro-test177-build5062'
    dst.mkdir(mode=0o700)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        archive.extractall(dst)
    scripts = list(dst.glob('*/run.sh'))
    if len(scripts) != 1:
        raise ValueError()
    os.chdir(scripts[0].parent)
    fd = os.open('/dev/tty', os.O_RDONLY)
    os.dup2(fd, 0)
    os.close(fd)
except Exception:
    raise SystemExit('取得内容または保存先を確認できません。既存の記録を変更せず、ゲームは開始していません。') from None
print('取得完了。今回と未回収の記録を保護して開始します。', flush=True)
os.execvp('sh', ['sh', 'run.sh'])
PY
```

2回目以降は次の1行で開始します。

```sh
cd "$HOME"/necro-test177-build5062/necrogold-automation && sh run.sh
```

`sh run.sh` は開始時に、受け取り済みの版の古いテストのフォルダ（`necro-test173-build5058` までの全部）を自動で消します。

以前の版の内容は[計画](docs/plans/)、配布と実機の結果は[台帳](docs/device-tests/README.md)にあります。

## 読み始める場所

- 利用者: [最新状態](docs/status.md)、[実機試験と履歴](docs/device-tests/README.md)。LoopCtrlアプリの「開始」で実行し（iSHは予備）、別試験や旧操作サイトを同時に使いません。
- 開発者/AI: [作業指示](AGENTS.md)、[作業別の索引](docs/context.md)、[要件正本](docs/requirements/necrogold.md)。過去の台帳全体を常時読込しません。
- 開発の流れ: [開発フロー](docs/development-flow.md)。
- 実装・試験: [native契約](docs/contracts/native-control.md)、[試験の実行と証明範囲](docs/testing.md)、[LoopCtrlへの変更](patches/loopctrl/README.md)。

## 守る要件

ポーズからリスタートして始め、Optionsを使いません。金壁か、金壁に続く通路へ拍に合わせて歩き、3つの商品が全部見える位置で確認します。見えていない商品を「対象なし」とせず、候補は保持し、自動で買わず、結果の分からない入力を再送しません。詳しくは[要件](docs/requirements/necrogold.md)と[制御契約](docs/contracts/native-control.md)。

## 保存資料

`legacy/r12/` の40ファイルは [元manifest](docs/r12-source-manifest.json) のまま保存しています。`analysis/` は提供動画の出典・計測・ラベル、`docs/device-tests/` は版ごとの計画・結果です。生動画・実行ZIP・秘密値はGitへ追加しません。[整理前の4文書](docs/archive/context-pre-refactor/README.md) から以前の説明を完全に確認できます。

既存の第三者ライセンスは [保存文書](legacy/r12/LICENSE-LoopCtrl.txt) を参照してください。プロジェクト全体へ新しいライセンスを付与する判断はしていません。
