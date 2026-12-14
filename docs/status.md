# 最新状態

2026-12-14（日本時間）のTEST150。build5035（固定Release `test150-build5035`）が、次に実機試験を依頼する版（[実機手順](../README.md)）。TEST149の実機で止まった4回（階の始めの説明文の間の静止・送れなかった一歩の回復）を一般の規則で直し、拍の表示は棒だけ（心臓は非表示）に対応した（[計画](plans/test150-floor-start-text.md)）。配布の確認は[実機台帳](device-tests/README.md)。iPhone上は未確認。

- TEST149: 店内の土壁・待つ間の読み・店の壁・看板の文字。[計画](plans/test149-shop-interior-and-flicker.md)。TEST148: 待つ間の読み揺れ・暗い端のマス。[計画](plans/test148-still-hold.md)
- TEST144の修正（ユーザー指示2件）: 商品列の端が見えないときは店内へ1歩入って判定し直す。上限の区切りだけで終わった周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: リポジトリの整理（幹は `main`）、全試験を毎回基準と比べるCI、配布の一本化（prepare→試し運転→approve）、記録の第2版（判断の画面・端末状態）と読む道具、実機の入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）。

次: 受領したら[開発フロー](development-flow.md)の受領の手順（保管→報告→再生→新しい店内の画像に正解）。その後に特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
