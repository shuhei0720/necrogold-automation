# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

## TEST180　店の判定が付かなかった回を直した版

[実機試験用IPA（build5065）](https://github.com/shuhei0720/necrogold-automation/releases/download/test180-build5065/LoopCtrl.ipa)・[完全ソース](https://github.com/shuhei0720/necrogold-automation/releases/download/test180-build5065/source.zip)・[SHA-256](https://github.com/shuhei0720/necrogold-automation/releases/download/test180-build5065/SHA256SUMS.txt)

TEST179（build5064）の記録243回のうち、設定が正しかった159回で店の判定が付かなかった8回を直した版です。

- **3品とも見えているのに判定が付かない店**: 暗い色の商品・白い商品がある店で「指輪は無い」と言えなかった件。決めきれない時は、もう一度見るか近づく。
- **本体が熱い時の時間切れ**: 判定の計算を0.1秒で打ち切らず、その階の時間の中で最後まで計算する。計算の間は一歩もポーズも出さない。
- **画面が読めずに次の回へ進んだ回**: 原因はiPhoneの通知の帯（配布の後に記録の数値で特定）。帯を押さずにその回を終えて次へ続く、今までの通知の対策が働いた回。この版から、読めなかった画面の画像も記録に残す。
- **変えていないもの**: 歩き方、タップする場所、拍の値、記録と送り方、画面の作り。指輪かもしれない商品は止まって知らせ、自動購入はしない。

iPhone上では未確認です。計画と根拠: [計画](docs/plans/test180-goods-proof-judgement-time.md)、[レビュー](docs/reviews/test180-review.md)。以前の版の内容は[計画](docs/plans/)にあります。

1. SideStoreは**Nightly版**を使ってください（安定版0.6.4ではLoopCtrlのインストールが `extension ... not found` で失敗します）。LoopCtrlのサーバーが動いていれば **Stop Server** を押します。今回のReleaseの `LoopCtrl.ipa` をSideStoreで上書きし、LoopCtrlを完全終了して開き直します。「リセマラ」の画面が出ます。
2. ゲームの設定は、拍の棒を表示・心臓を非表示・商品名を非表示のままにしてください。ゲームをいつもの通常1-1のポーズ画面にします。
3. LoopCtrlに戻り、**「開始」** を1回押します。ゲームへ自動で切り替わったら、触らずに待ちます。「先に準備が必要です」と出たら、「準備の画面を開く」から今までどおりディスクイメージのマウントを行い、もう一度「開始」を押します。
4. 止めるときは、ホームへ戻るかLoopCtrlを開きます。のろいのゆびわを見つけた時は店の前でポーズして止まり、通知が出ます。
5. 終わったら **「記録を送る（調査用）」** を押し、出てきたファイルを全部送ってください（最大19個）。「あとN回分が残っています」と出たら、もう一度押して続きも送ってください（表示が消えるまで。続けて遊ぶ前に）。

以前の版の内容は[計画](docs/plans/)、配布と実機の結果は[台帳](docs/device-tests/README.md)にあります。

## 読み始める場所

- 利用者: [最新状態](docs/status.md)、[実機試験と履歴](docs/device-tests/README.md)。LoopCtrlアプリの「開始」で実行し、別試験や旧操作サイトを同時に使いません。
- 開発者/AI: [作業指示](AGENTS.md)、[作業別の索引](docs/context.md)、[要件正本](docs/requirements/necrogold.md)。過去の台帳全体を常時読込しません。
- 開発の流れ: [開発フロー](docs/development-flow.md)。
- 実装・試験: [native契約](docs/contracts/native-control.md)、[試験の実行と証明範囲](docs/testing.md)、[LoopCtrlへの変更](patches/loopctrl/README.md)。

## 守る要件

ポーズからリスタートして始め、Optionsを使いません。金壁か、金壁に続く通路へ拍に合わせて歩き、3つの商品が全部見える位置で確認します。見えていない商品を「対象なし」とせず、候補は保持し、自動で買わず、結果の分からない入力を再送しません。詳しくは[要件](docs/requirements/necrogold.md)と[制御契約](docs/contracts/native-control.md)。

## 保存資料

`legacy/r12/` の40ファイルは [元manifest](docs/r12-source-manifest.json) のまま保存しています。`analysis/` は提供動画の出典・計測・ラベル、`docs/device-tests/` は版ごとの計画・結果です。生動画・実行ZIP・秘密値はGitへ追加しません。[整理前の4文書](docs/archive/context-pre-refactor/README.md) から以前の説明を完全に確認できます。

既存の第三者ライセンスは [保存文書](legacy/r12/LICENSE-LoopCtrl.txt) を参照してください。プロジェクト全体へ新しいライセンスを付与する判断はしていません。
