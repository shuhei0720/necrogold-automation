# 最新状態

2026-12-13（日本時間）のTEST147。build5032（固定Release `test147-build5032`）が、次に実機試験を依頼する版（[実機手順](../README.md)）。TEST146の実機で止まった3回（扉の前・拍のハートの横・商品名が看板に重なる店）を一般の規則で直した（[計画](plans/test147-overlay-occlusion.md)）。商品の判定は正解付き画像と `tools/goods_corpus.py` で確かめる。配布の確認は[実機台帳](device-tests/README.md)。iPhone上は未確認。

- TEST146: 全部を再生できる記録。[計画](plans/test146-full-replay.md)。TEST145: 上の扉の手前・暗い床の往復。[計画](plans/test145-upper-view.md)
- TEST144の修正（ユーザー指示2件）: 商品列の端が見えないときは店内へ1歩入って判定し直す。上限の区切りだけで終わった周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: リポジトリの整理（幹は `main`）、全試験を毎回基準と比べるCI、配布の一本化（prepare→試し運転→approve）、記録の第2版（判断の画面・端末状態）と読む道具、実機の入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 基準の監査: 不合格の全行を分類し、後退は0本。未解決は1系統（[FR-143-RESIDUAL-REFERENCE](fix-records.md)。合成の世界だけで、実機の停止は未観測）。[監査](validation/test143-baseline-audit.md)

次: 返却フォルダを受領したら `tools/device_data.py add`→`device_report.py`→`replay_trace.py corpus`→止まった回は `explain`→新しい店内の画像に正解を足して `goods_corpus.py`。TEST146受領（6回）: 商品確認まで3回。
