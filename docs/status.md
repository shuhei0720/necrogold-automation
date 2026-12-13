# 最新状態

2026-12-13（日本時間）のTEST148。build5033（固定Release `test148-build5033`）が、次に実機試験を依頼する版（[実機手順](../README.md)）。TEST147の実機で止まった4回（待つ間の読み揺れ・上端の店でポーズの印が隠れる・対象なしの後の画面・暗い端のマス）を一般の規則で直した（[計画](plans/test148-still-hold.md)）。配布の確認は[実機台帳](device-tests/README.md)。iPhone上は未確認。

- TEST147: 商品の行の重なり（拍のハート・商品名、方式24）。[計画](plans/test147-overlay-occlusion.md)。TEST146: 全部を再生できる記録。[計画](plans/test146-full-replay.md)
- TEST144の修正（ユーザー指示2件）: 商品列の端が見えないときは店内へ1歩入って判定し直す。上限の区切りだけで終わった周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: リポジトリの整理（幹は `main`）、全試験を毎回基準と比べるCI、配布の一本化（prepare→試し運転→approve）、記録の第2版（判断の画面・端末状態）と読む道具、実機の入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 基準の監査: 不合格の全行を分類し、後退は0本。未解決は1系統（[FR-143-RESIDUAL-REFERENCE](fix-records.md)。合成の世界だけで、実機の停止は未観測）。[監査](validation/test143-baseline-audit.md)

次: 受領したら[開発フロー](development-flow.md)の受領の手順（保管→報告→再生→新しい店内の画像に正解）。揺れの規則の統一（前提と1マスの規則を分ける）は計画3節の別作業。
