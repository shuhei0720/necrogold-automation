# iPhone版ネクロダンサー 金商人周回の自動化

通常オールゾーン1-1で開幕の金壁を見つけ、ビートに合わせて商品が見える位置へ進み、「のろいのゆびわ」の候補でポーズして通知するプロジェクトです。同じiPhoneだけで完結し、人の手操作より速く回すことが必須です。自動購入は行いません。

**実機での受け入れは継続中です。** 実機の失敗とソフトウェア試験の成功を分けて記録しています。[最新状態](docs/status.md)・[品質を維持する反復方針](docs/development-flow.md)を参照してください。

AIの初期入口は約177KBから16KiB以内へ整理し、旧文書を完全保存しました。実記録評価器は実機の失敗と模擬試験の成功を区別します。Macの実ゲーム本体は未導入・未実施です。

## TEST126 build3010: 引渡し読取・再開の修正版

build3009実機の `rpc_deadline` に対し、64KiBごとの全兄弟file再読を除き、対象全体のSHA検証は維持しました。引渡しのinventory/chunkだけ8秒、他のRPCは2秒。中断後の取り直しでも200秒で同じ原本のfresh確認を行い、確定済み控えを再利用します。

上限128は維持し、原本全ファイルをiSHの圧縮ZIPへ保存・照合してから、LoopCtrl側の重複分を整理します。開始前と正常停止・回収後に行い、周回途中には挟みません。未回収・未確認の元データは保持して停止します。

- [LoopCtrl.ipa](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3010/LoopCtrl.ipa) はアプリを削除せず上書きします。
- [source.zip](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3010/source.zip) の実行入口は `sh test_126_managed.sh --until-target`。旧 `test_126.sh` の既定は変えていません。
- 圧縮した全原本の控えはiSHの `~/.necroprobe/storage-handover/` に残ります。[引渡し契約](docs/contracts/storage-handover128.md)・[検証記録](docs/reviews/test128-storage-lifecycle.md) を参照してください。

実機の引渡し・速度・商品到達・周回は確認待ちです。[今回の検証](docs/reviews/test129-handover-latency.md)を参照してください。新しいIPA/完全sourceの照合: 83b7944f724234dbb7e529dea0476230321ac14a7ffc625ec235fd1ae203e958。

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
