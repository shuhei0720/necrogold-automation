# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

## TEST181　iPhoneの向きが変わっても続ける版

[実機試験用IPA（build5066）](https://github.com/shuhei0720/necrogold-automation/releases/download/test181-build5066/LoopCtrl.ipa)・[完全ソース](https://github.com/shuhei0720/necrogold-automation/releases/download/test181-build5066/source.zip)・[SHA-256](https://github.com/shuhei0720/necrogold-automation/releases/download/test181-build5066/SHA256SUMS.txt)

TEST180（build5065）の記録10回のうち、商品の判定まで行かなかった5回の、2つの原因を直した版です。

- **途中でiPhoneの上下が逆になった時**: 今の画面の向きを見て、ボタンが今ある場所をタップして続ける。今までは反対の端を押して、3回続けて進めずに止まっていた。
- **「開始」の直後の1回目**: LoopCtrl自身の「稼働中」の通知がポーズボタンに重なっていた。通知の一覧にだけ載せて、画面の上には出さない。
- **変えていないもの**: 画面の読み方、商品の見分け方、歩き方、左側を下にして持つ時のタップする場所、記録の送り方。指輪かもしれない商品は止まって知らせ、自動購入はしない。

iPhone上では未確認です。計画と根拠: [計画](docs/plans/test181-phone-turned-own-notice.md)。以前の版の内容は[計画](docs/plans/)にあります。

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
