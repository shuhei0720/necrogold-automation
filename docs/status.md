# 最新状態

2026-12-17（日本時間）のTEST155（build5040、`test155-build5040`）。TEST154の実機で止まった4周を直した: 方式24は行の周りのマスの読みを求めない・拍のハートと商品名の前提を削除・一歩の後は動きが0の画面で商品を判定（[計画](plans/test155-still-frame-and-visible-row.md)）。画像の試料はTEST150以降と対象の画像（利用者）。iPhone上は未確認。

- TEST154（build5039）: 暗い画面の移動はマスの地図でも合わせる・開けた扉に入る。[計画](plans/test154-dark-view-and-doorway.md)。TEST153: [計画](plans/test153-unsent-reissue.md)。TEST152: [計画](plans/test152-general-rules.md)。TEST151: [計画](plans/test151-one-press.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えなければ店内へ1歩入る。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: 受領したら[開発フロー](development-flow.md)の受領の手順（保管→報告→再生→店内の画像に正解→原因と対策の確認）。その後に特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
