# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

AIの初期入口は約177KBから16KiB以内へ整理し、旧文書を完全保存しました。実記録評価器は実機の失敗と模擬試験の成功を区別します。Macの実ゲーム本体は未導入・未実施です。

## TEST171　指が当たっても、通知が来ても、止まらずに続ける版

[実機試験用IPA（build5056）](https://github.com/shuhei0720/necrogold-automation/releases/download/test171-build5056/LoopCtrl.ipa)・[完全ソース](https://github.com/shuhei0720/necrogold-automation/releases/download/test171-build5056/source.zip)・[SHA-256](https://github.com/shuhei0720/necrogold-automation/releases/download/test171-build5056/SHA256SUMS.txt)

TEST170（build5055）の実機テストで、指が画面に当たった後に全体が止まった形を直し、スマホに通知が来た時の対策を3つ入れた版です。使い方は同じで、LoopCtrlの「リセマラ」画面の「開始」を1回押すだけです。iSHは要りません。

- **送ったタップの後に、期待した画面を確かめられなかった時**: 止めずに、記録を残して次の回を始める。次の回は、何かを送る前に必ず画面を読み直す（ポーズ画面ならリスタート。床ならポーズしてからリスタート。床に商品が見えていれば判定が先。どちらの画面でもなければ何も送らない）。これまでは「操作の結果を確かめられず止めました」で全体を止め、LoopCtrlの開き直しを求めていた。
- **その時にゲームから離れていた・画面をロックした・リモート操作で一時停止した場合**: それぞれの理由の文で止まる（LoopCtrlの開き直しを求める文になっていた）。
- **通知の帯がポーズボタンに重なっている時**: 帯の下のポーズボタンは押さない。その回は何もタップせずに終わり、帯が消えたら次の回が自動で始まる。これまでは半透明の帯ごしに棒が見えると帯を押していた（タップのうち通知の帯の下に入るのはポーズだけ）。
- **それでもポーズのタップが通知を押して、別のアプリが開いた時**: 1回だけゲームへ戻って次の回を始める（その回で最後に送ったのが自分のポーズで、ポーズ画面を1度も受け取らず、前にあるのが別のアプリの時だけ。続けて2回は戻らない）。自分でホーム画面へ戻った時・LoopCtrlを開いた時・ポーズ画面が出た後に別のアプリへ移った時は、今までどおり止まる。
- **変えていないもの**: タップを送り終えたかどうか自体が分からない時は、今までどおり止まって開き直しを求める。1回もリスタートできないまとまりが3つ続いたら「ゲームを進められませんでした」で止まる。指輪かもしれない商品は止まって知らせ、自動購入はしない。歩き方・リスタート・商品の判定は変えていない。

iPhone上では未確認です。次の回が床から始まる道と、通知が来た時の動きは、実機ではまだ1度も通っていません（ダークモードの通知の帯は記録が無い）。計画と根拠: [指が当たった時](docs/plans/test171-finished-tap-goes-on.md)・[隠れているポーズボタン](docs/plans/test171-covered-pause-button.md)・[ゲームへ戻る決まり](docs/plans/test171-return-after-own-pause.md)。レビュー: [1](docs/reviews/test171-finished-tap-goes-on-review.md)・[2](docs/reviews/test171-notification-review.md)。TEST170の内容は[計画](docs/plans/test170-remaining-items.md)・[レビュー](docs/reviews/test170-remaining-items-review.md)・[測定の記録](docs/validation/test170-special-cases.md)。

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
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test171-build5056/source.zip', timeout=60) as response:
        data = response.read(16*1024*1024+1)
    with urllib.request.urlopen('https://github.com/shuhei0720/necrogold-automation/releases/download/test171-build5056/SHA256SUMS.txt', timeout=60) as response:
        checks = response.read(4097)
    rows = checks.decode('ascii').splitlines()
    if (len(checks) > 4096 or len(rows) != 2
            or re.fullmatch(r'[0-9a-f]{64}  LoopCtrl\.ipa', rows[0]) is None
            or re.fullmatch(r'[0-9a-f]{64}  source\.zip', rows[1]) is None):
        raise ValueError()
    source_sha = rows[1].split('  ', 1)[0]
    if len(data) > 16*1024*1024 or hashlib.sha256(data).hexdigest() != source_sha:
        raise ValueError()
    dst = Path.home()/'necro-test171-build5056'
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
cd "$HOME"/necro-test171-build5056/necrogold-automation && sh run.sh
```

`sh run.sh` は開始時に、受け取り済みの版の古いテストのフォルダ（`necro-test170-build5055` までの全部）を自動で消します。

TEST166（build5051、終わった回を遊んでいる間に保存する・読めなかった2回の修正）は[計画](docs/plans/test166-save-during-play.md)、TEST165（build5050、アプリだけで使う本番用の画面・読めなくても止まらない）は[計画](docs/plans/test165-nonstop-loop-app.md)、TEST164（build5049、割れ目の壁は即リスタート・宝箱のある店・扉の前後）は[計画](docs/plans/test164-crack-restart-settled-goods-doorway.md)、TEST163（build5048、待ちの1枚・遅れた判定の取り直し・割れ目の壁の判定）は[計画](docs/plans/test163-idle-band-late-retake-crack.md)、TEST162（build5047、止めずに計画し直す・入口の奥の床・壁のすぐ下の床）は[計画](docs/plans/test162-unsent-replan-mouth-wall-face.md)、TEST161（build5046、最初の一歩の前の遠い揺れ・行き先が読めない1枚）は[計画](docs/plans/test161-initial-still-view-unreadable-dest.md)、TEST160（build5045、商品の隣のマスの揺れ・通った扉のマス）は[計画](docs/plans/test160-item-neighbour-passed-door.md)、TEST159（build5044、送る間際の一歩・拍を逃した後の文字・見直しの途中）は[計画](docs/plans/test159-late-reissue-beat-skip-relook.md)、TEST158（build5043、上の経路の待ちも同じ見え方・時間は1歩目から）は[計画](docs/plans/test158-upper-wait-and-time.md)、TEST157（build5042、覚えた床が土に見えても通路への一歩は同じ押下）は[計画](docs/plans/test157-passage-ground-press.md)、TEST156（build5041、暗い画面の別のずれの票・最初の拍の推定を1.25秒で）は[計画](docs/plans/test156-competing-vote-and-first-beat.md)、TEST155（build5040、静止した画面で商品を判定・行の画素で対象なし）は[計画](docs/plans/test155-still-frame-and-visible-row.md)、TEST154（build5039、暗い画面の移動・開けた扉に入る）は[計画](docs/plans/test154-dark-view-and-doorway.md)、TEST153（build5038、送れなかった通路の一歩・区切りの表示）は[計画](docs/plans/test153-unsent-reissue.md)、TEST152（build5037、松明のちらつき・通路の押下・商品の行）は[計画](docs/plans/test152-general-rules.md)、TEST151（build5036、経路の一歩は1回のキー入力）は[計画](docs/plans/test151-one-press.md)にあります。

## 旧TEST126 build4003: 圧縮まとめ読み

実機の診断で64KiB受信に約0.30秒、RAWは約17.1％へ圧縮できること、原本の再確認に46秒かかることを確認しました。最大1MiBを圧縮してまとめて送り、圧縮できないデータも最大256KiBずつ返します。画像転送はnativeの残り期限を使い、正常前進中の固定200秒全再確認を省きます。新しい控えの圧縮処理もlevel1へ軽くしました。

確定済みの控えはそのまま再利用します。元画像の全SHA、控えのCRC/SHA・mode・fsync、全巻照合、削除前のfresh原本確認、UNKNOWNの同proof status-onlyは維持します。通常のゲーム操作・商品判定・初回リスタートと上限128も保持します。

以下はbuild4003を配布した当時の記録で、今の始め方ではありません（今はLoopCtrlアプリの「開始」）。

- [LoopCtrl.ipa](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/LoopCtrl.ipa) を上書きし、完全終了して再起動する手順でした。
- [完全source.zip](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/source.zip) の当時の入口は `sh test_126_managed.sh --until-target`（このファイルは今のリポジトリにはありません）。
- 控えはiSHの `~/.necroprobe/storage-handover/` に保持する仕組みです。[追加契約](docs/contracts/storage-handover130.md)・[検証記録](docs/reviews/test130-compressed-handover.md)。

CODE241de5e / 実CI46401080664/#3、host11・実Python3.9の99・新native10＋旧90が合格。実IPA・全1352 Git blob・native37の3変更34保持・実compiler/profile3・全9MachOを五項目照合しました。照合SHA `2a7252cebae91d1c19673ddc90d9b41127491471a0d4b0fdbb0fd13daa913550`。実機の所要時間・引渡し完了・商品到達・周回は更新後に確認します。

## 読み始める場所

- 利用者: [最新状態](docs/status.md)、[実機試験と履歴](docs/device-tests/README.md)。LoopCtrlアプリの「開始」で実行し（iSHは予備）、別試験や旧操作サイトを同時に使いません。
- 開発者/AI: [作業指示](AGENTS.md)、[作業別の索引](docs/context.md)、[要件正本](docs/requirements/necrogold.md)。過去の台帳全体を常時読込しません。
- 開発工程: [ユーザー指定の8工程](docs/development-flow.md)、[文脈の整理計画（2026-11-09）](docs/plans/context-refactor.md)。
- 実装・試験: [native契約](docs/contracts/native-control.md)、[試験の実行と証明範囲](docs/testing.md)、[取得元パッチ](patches/loopctrl/README.md)、[軽量iSHクライアント](necroprobe/native_walk.py)。

## 守る要件

初回もポーズからリスタートして開始し、起動時のOptions操作を避けます。初版は開幕に部分金壁を含めて見える回を対象とし、見えない回は「開幕対象外」と記録します。未観測の商品を対象なしと判断せず、木/鉄扉や各方向の入口を通って確認します。候補を保持し、入力や通信の結果が不明なまま再送しません。

毎拍歩行、人より速い処理、指輪の未知評価・通知、自動周回、長時間耐久は、実機の証拠を伴って受け入れます。詳細の正本は [要件](docs/requirements/necrogold.md) です。

## 保存資料

`legacy/r12/` の40ファイルは [元manifest](docs/r12-source-manifest.json) のまま保存しています。`analysis/` は提供動画の出典・計測・ラベル、`docs/device-tests/` は版ごとの計画・結果です。生動画・実行ZIP・秘密値はGitへ追加しません。[整理前の4文書](docs/archive/context-pre-refactor/README.md) から以前の説明を完全に確認できます。

既存の第三者ライセンスは [保存文書](legacy/r12/LICENSE-LoopCtrl.txt) を参照してください。プロジェクト全体へ新しいライセンスを付与する判断はしていません。

TEST132公開記録: SOURCE `5ed9f5b43fb22e49762f95c59fbea4a4805ca3b6`、release472047128。IPA・完全source・SHA表の固定3assetを全取得し、原本全bytes/SHA/CRCを照合しました。実機受入は未確認です。

TEST133公開記録: SOURCE `9e61245ebcc970f5e26cf978131fe185d4f1a5a5`、release472202158。固定3assetを全取得し原本全bytes/SHA/CRCと照合済み。診断の実機fieldと整理修復は未確認です。
