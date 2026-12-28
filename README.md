# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

## TEST178　商品の見落としと扉の前の足踏みを直し、決まりを1つずつにまとめた版

[実機試験用IPA（build5063）](https://github.com/shuhei0720/necrogold-automation/releases/download/test178-build5063/LoopCtrl.ipa)・[完全ソース](https://github.com/shuhei0720/necrogold-automation/releases/download/test178-build5063/source.zip)・[SHA-256](https://github.com/shuhei0720/necrogold-automation/releases/download/test178-build5063/SHA256SUMS.txt)

TEST177（build5062）の実機テストで見つかった2つを直し、積み重なっていた「この場合だけ」の条件と古い検査を消した版です。使い方は同じで、LoopCtrlの「リセマラ」画面の「開始」を1回押すだけです。iSHは要りません。

- **3品とも見えているのに「無い」と言えず止まる**: 値段は「商品の列のいちばん下の白い行」という1つの読み方で読む。
- **扉の前で一歩を取り消して時間切れになる**: 画面が動いていなければ、1つのマスの読みの違いでは取り消さない。
- **まとめた決まり**: 読めない画面は何も決めない。商品が一部だけなら全部見える所まで歩く。ポーズとリスタートは前のボタンから0.2秒たった画面で押す。何かが重なっている間は何も押さない。
- **変えていないもの**: タップする場所、拍や時間の値、記録と送り方、画面の作り。指輪かもしれない商品は止まって知らせ、自動購入はしない。

iPhone上では未確認です。計画と根拠: [計画](docs/plans/test178-general-rules.md)、[レビュー](docs/reviews/test178-review.md)。以前の版の内容は[計画](docs/plans/)にあります。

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
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test178-build5063/source.zip', timeout=60) as response:
        data = response.read(16*1024*1024+1)
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test178-build5063/SHA256SUMS.txt', timeout=60) as response:
        checks = response.read(4097)
    rows = checks.decode('ascii').splitlines()
    if (len(checks) > 4096 or len(rows) != 2
            or re.fullmatch(r'[0-9a-f]{64}  LoopCtrl\.ipa', rows[0]) is None
            or re.fullmatch(r'[0-9a-f]{64}  source\.zip', rows[1]) is None):
        raise ValueError()
    source_sha = rows[1].split('  ', 1)[0]
    if len(data) > 16*1024*1024 or hashlib.sha256(data).hexdigest() != source_sha:
        raise ValueError()
    dst = Path.home()/'necro-test178-build5063'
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
cd "$HOME"/necro-test178-build5063/necrogold-automation && sh run.sh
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
