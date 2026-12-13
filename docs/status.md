# 最新状態

2026-12-13（日本時間）のTEST144。build5029（固定Release `test144-build5029`）が、次に実機試験を依頼する版（[実機手順](../README.md)）。配布の確認は[実機台帳](device-tests/README.md)。iPhone上の改善は未確認。実機未実施のbuild5028（TEST143）の内容を全部含む。

- TEST144の修正（ユーザー指示2件）: 商店の商品列の端が扉の位置から見えないときは、横の扉のマスから店内へ1歩入って判定し直す（既存の観測の1歩の発動条件を上の扉と同じ形に）。上限の区切りだけで終わった周は `sh run.sh` が質問なしで次の周を始める。[計画](plans/test144-entry-observation.md)・[レビュー](reviews/test144-entry-observation.md)
- TEST143の修正（実機未確認）: 値段の行の規則の共通化、上端の切れた行への戻りは静止。[計画と停止理由](plans/test143-device-stops.md)
- 基盤: リポジトリの整理（幹は `main`）、全試験を毎回基準と比べるCI、配布の一本化（prepare→試し運転→approve）、記録の第2版（判断の画面・端末状態）と読む道具、実機の入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 基準の監査: 不合格の全行を分類し、後退は0本。未解決は1系統（[FR-143-RESIDUAL-REFERENCE](fix-records.md)。合成の世界だけで、実機の停止は未観測）。[監査](validation/test143-baseline-audit.md)

次: 返却フォルダを受領したら `tools/device_data.py add`→`device_report.py`→止まった回は `replay_trace.py explain`。TEST144受領（3周・4回）: 商品の確認まで1回。止まった3回は2系統で未修正（[FR-144-UPPER-TOP-VIEW・FR-144-ROUTE-OSCILLATION](fix-families.md)）。観測の1歩と区切りの続行は未確認。前回TEST142は[こちら](plans/test142-generalization.md)。
