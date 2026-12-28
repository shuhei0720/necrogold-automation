# NG-G1 取得元修正の実装レビュー

2026-11-05（日本時間）。実機TEST-009の版情報を受け、[8項目計画](../plans/p1-source-geometry.md)に沿って実装。対象は公式LoopCtrl v0.3.4の3ファイルのみ。P1.4／R12の変更なし。

## 実装前の失敗と修正後の検証

- 元の実寸法式をSwiftで実行し、横長の期待896×414に対して414×896となる失敗を観測。[baseline記録](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/ngg1-baseline.json)。最初のCoreGraphics import不足のコンパイル失敗はRedに数えない。
- パッチ適用器をno-opにした状態で必要な変更が行われず失敗するRedを観測。その後、実ファイルの欠落・不一致・壊れた差分・二重適用・symlink・置換失敗時復元を含む12試験Green。
- IPA構成検査は実装前5件エラー、実装後5件Green。既存診断コードの115試験もGreen（26.646秒）。
- CIは固定元のRed、パッチ適用、修正後のSwift契約と寸法式の退行を検出する変異Redを通過し、iOSビルドへ到達。CI最終結果はsuccess（run42022602975）。IPA build、既存LoopCtrlKit tests、構成検査も成功。
- Swift試験は本番ヘルパー・ActionCommand・実際のJSON RPC型を使用するが、UIKit描画や実機を実行していない。

## 独立レビュー

| 観点 | 担当 | 結果・処置 |
| --- | --- | --- |
| 設計 | ngg1_source_design_review | 第1回P0/P1なし、P2二件。schema共通案内の新モード例外と、取得後の追加sample抑制を修正。第2回で残P0/P1/P2なし |
| 試験・異常系 | ngg1_source_test_review | 第1回P0/P1なし。17ホスト試験と実固定元パッチ適用を独立確認。P2一件を下記の未検証事項へ記録 |
| 安全・運用 | ngg1_build_security_review | 第1回P0/P1なし。17ホスト試験も確認。依存来歴のP2一件を下記へ記録 |

### 残るP2と検証限界

1. 符号化試験はclosureの1回呼出し・nil/空拒否を確認する。試験名のjpeg/pngは実codecを動かした意味ではなく、本番の形式選択分岐とデコード後寸法はUIKit／実機試験が必要。現実装の分岐は静的レビューで確認した。
2. 固定公式ビルド内のidevice依存はtag `v0.1.68`をcloneし、cargoは`--locked`未指定。配布manifestにはこの依存commit／Cargo.lock hashが入らない。上流／driver／patch／IPAのSHAとtoolchainを記録するが、完全再現ビルドとはしない。依存commitとlockfileの記録・固定は次回ビルド改善で対応する。
3. 「出力用の描画1回」は取得画像の縮尺調整を指す。既存の内部観測用36×78画像生成は残る。新たな受信後の変換は追加していない。速度合格は未測定。
4. パッチ適用は全事前検証と通常のファイル置換エラー時の復元を保証する。OS停止・電源断に対する3ファイル全体のトランザクションではない。CIの使い捨てcheckoutで使用する。

## 8工程の位置

①計画、②③独立計画・網羅レビュー、④⑤実装とRed→Green、⑥独立実装レビューまで進行。iOSビルドと配布物確認も完了し、⑦として完成IPAと端末試験手順を提示する。実機で横長画像・速度・入力座標を確認したことにはならず、P1全体および自動周回は未完了。⑧人間レビュー後のリファクタリングは未実施。
