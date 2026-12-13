# 最新状態

2026-12-13（日本時間）のTEST145。build5030（固定Release `test145-build5030`）が、次に実機試験を依頼する版（[実機手順](../README.md)）。配布の確認は[実機台帳](device-tests/README.md)。iPhone上の改善は未確認。

- TEST145の修正: build5029の実機で止まった3回（上の扉の手前2回、暗い床の読みの揺れによる往復1回）を一般規則で直した。[計画](plans/test145-upper-view.md)・[レビュー](reviews/test145-upper-view.md)
- TEST144の修正（ユーザー指示2件）: 商店の商品列の端が扉の位置から見えないときは、横の扉のマスから店内へ1歩入って判定し直す（既存の観測の1歩の発動条件を上の扉と同じ形に）。上限の区切りだけで終わった周は `sh run.sh` が質問なしで次の周を始める。[計画](plans/test144-entry-observation.md)・[レビュー](reviews/test144-entry-observation.md)
- 基盤: リポジトリの整理（幹は `main`）、全試験を毎回基準と比べるCI、配布の一本化（prepare→試し運転→approve）、記録の第2版（判断の画面・端末状態）と読む道具、実機の入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 基準の監査: 不合格の全行を分類し、後退は0本。未解決は1系統（[FR-143-RESIDUAL-REFERENCE](fix-records.md)。合成の世界だけで、実機の停止は未観測）。[監査](validation/test143-baseline-audit.md)

次: 返却フォルダを受領したら `tools/device_data.py add`→`device_report.py`→止まった回は `replay_trace.py explain`。TEST144受領（4回）: 商品確認まで1回。止まった3回（2系統）を次の版で修正（[計画](plans/test145-upper-view.md)）。前回TEST142は[こちら](plans/test142-generalization.md)。
