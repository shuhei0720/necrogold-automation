# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

AIの初期入口は約177KBから16KiB以内へ整理し、旧文書を完全保存しました。実記録評価器は実機の失敗と模擬試験の成功を区別します。Macの実ゲーム本体は未導入・未実施です。

## TEST141　照明の揺らぎ、店内の暗い床、扉から入った後の経路で止まる問題の修正

[実機試験用IPA（build5021）](https://github.com/shuhei0720/necrogold-automation/releases/download/test141-build5021/LoopCtrl.ipa)・[完全ソース](https://github.com/shuhei0720/necrogold-automation/releases/download/test141-build5021/source.zip)・[SHA-256](https://github.com/shuhei0720/necrogold-automation/releases/download/test141-build5021/SHA256SUMS.txt)

build5020のリセマラでは、2周目の1〜3回目はリスタートできましたが、3件で止まりました。1周目1回目は、照明の揺らぎだけで地形が変わっていない画像で、上への通路の票を出し直せませんでした。2周目4回目は、店の扉の中で商品が見えていたのに、店内の暗い床を土と読んで、横に一歩だけ観測する一歩を出しませんでした。3周目1回目は、上の扉から入って下の商品を見に行く経路で、iPhoneでは1歩に2拍かかるのに、毎拍歩く前提の期限で2歩目の前に保留しました。過去の修正の試験を変えずに、それぞれに限った条件を追加しました。[停止理由と検証](docs/plans/test141-device-stops.md)

1. LoopCtrlのサーバーが動いていれば **Stop Server** を押します。今回のReleaseの `LoopCtrl.ipa` をSideStoreで上書きし、LoopCtrlを完全終了して開き直し、**Start Server** を押します。
2. ゲームをいつもの通常1-1のポーズ画面にし、iSHで次のコマンドを貼り付けて実行します。今回のReleaseからソースを取得してSHA-256を確認し、新しいフォルダ `~/necro-test141-build5021/` に展開してそのまま開始します。同じ名前のフォルダがすでにある場合は何も変更せずに止まります。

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

2回目以降は次の1行で開始します。

```sh
cd "$HOME"/necro-test141-build5021/necrogold-automation && sh test_126_retained.sh --until-target
```

3. 触らずに、候補の配置までのリスタート→金壁/通路→商店→全商品の確認→対象なしなら次のリスタート、の流れを見てください。商品が見えた後にリスタートせず止まった場合は、何周目の何回目かを控えてください。終了時に表示された今回のZIP（`test-126-*.zip` と `test-126-campaign-*.zip`）を全て返してください。ZIPの場所は「ファイル」→「ブラウズ」→「iSH」→「root」→「necro-test141-build5021」→「necrogold-automation」→「runtime」です。ゲームが落ちた回はその旨を添えてください。

`test_126_retained.sh` と `test-126-*.zip` の「126」は、TEST126から使っているiSH側のプログラムと記録の保存場所の名前で、試験の回の番号ではありません。変えるにはiSH側とLoopCtrl側のプログラムと、保存済みの記録の置き場所を変える必要があるため、今回は変えていません。以前の `~/necro-test140-build5020/` などのフォルダは消さずに残してかまいません（iSH側のプログラムは今回と同じです）。

## 旧TEST126 build4003: 圧縮まとめ読み

実機の診断で64KiB受信に約0.30秒、RAWは約17.1％へ圧縮できること、原本の再確認に46秒かかることを確認しました。最大1MiBを圧縮してまとめて送り、圧縮できないデータも最大256KiBずつ返します。画像転送はnativeの残り期限を使い、正常前進中の固定200秒全再確認を省きます。新しい控えの圧縮処理もlevel1へ軽くしました。

確定済みの控えはそのまま再利用します。元画像の全SHA、控えのCRC/SHA・mode・fsync、全巻照合、削除前のfresh原本確認、UNKNOWNの同proof status-onlyは維持します。通常のゲーム操作・商品判定・初回リスタートと上限128も保持します。

- [LoopCtrl.ipa](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/LoopCtrl.ipa) を上書きし、完全終了して再起動します。
- [完全source.zip](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/source.zip) の入口は `sh test_126_managed.sh --until-target`。
- 控えはiSHの `~/.necroprobe/storage-handover/` に保持します。[追加契約](docs/contracts/storage-handover130.md)・[検証記録](docs/reviews/test130-compressed-handover.md)。

CODE241de5e / 実CI46401080664/#3、host11・実Python3.9の99・新native10＋旧90が合格。実IPA・全1352 Git blob・native37の3変更34保持・実compiler/profile3・全9MachOを五項目照合しました。照合SHA `2a7252cebae91d1c19673ddc90d9b41127491471a0d4b0fdbb0fd13daa913550`。実機の所要時間・引渡し完了・商品到達・周回は更新後に確認します。

## 読み始める場所

- 利用者: [最新状態](docs/status.md)、[実機試験と履歴](docs/device-tests/README.md)。iSHのCLIで実行し、別試験や旧操作サイトを同時に使いません。
- 開発者/AI: [作業指示](AGENTS.md)、[作業別の索引](docs/context.md)、[要件正本](docs/requirements/necrogold.md)。過去の台帳全体を常時読込しません。
- 開発工程: [ユーザー指定の8工程](docs/development-flow.md)、[今回の整理計画](docs/plans/context-refactor.md)。
- 実装・試験: [native契約](docs/contracts/native-control.md)、[試験の実行と証明範囲](docs/testing.md)、[取得元パッチ](patches/loopctrl/README.md)、[軽量iSHクライアント](necroprobe/native_walk.py)。

## 守る要件

初回もポーズからリスタートして開始し、起動時のOptions操作を避けます。初版は開幕に部分金壁を含めて見える回を対象とし、見えない回は「開幕対象外」と記録します。未観測の商品を対象なしと判断せず、木/鉄扉や各方向の入口を通って確認します。候補を保持し、入力や通信の結果が不明なまま再送しません。

毎拍歩行、人より速い処理、指輪の未知評価・通知、自動周回、長時間耐久は、実機の証拠を伴って受け入れます。詳細の正本は [要件](docs/requirements/necrogold.md) です。

## 保存資料

`legacy/r12/` の40ファイルは [元manifest](docs/r12-source-manifest.json) のまま保存しています。`analysis/` は提供動画の出典・計測・ラベル、`docs/device-tests/` は版ごとの計画・結果です。生動画・実行ZIP・秘密値はGitへ追加しません。[整理前の4文書](docs/archive/context-pre-refactor/README.md) から以前の説明を完全に確認できます。

既存の第三者ライセンスは [保存文書](legacy/r12/LICENSE-LoopCtrl.txt) を参照してください。プロジェクト全体へ新しいライセンスを付与する判断はしていません。

TEST132公開記録: SOURCE `5ed9f5b43fb22e49762f95c59fbea4a4805ca3b6`、release472047128。IPA・完全source・SHA表の固定3assetを全取得し、原本全bytes/SHA/CRCを照合しました。実機受入は未確認です。

TEST133公開記録: SOURCE `9e61245ebcc970f5e26cf978131fe185d4f1a5a5`、release472202158。固定3assetを全取得し原本全bytes/SHA/CRCと照合済み。診断の実機fieldと整理修復は未確認です。
