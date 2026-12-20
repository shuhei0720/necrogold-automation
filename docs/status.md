# 最新状態

2026-12-20（日本時間）のTEST161（build5046、`test161-build5046`）。TEST160の2回の `screen` を直した: 最初の一歩の確認も1つのマスの規則、行き先が読めない1枚は送らず最大2拍待つ（[計画](plans/test161-initial-still-view-unreadable-dest.md)）。iPhone上は未確認。

- TEST160（build5045、`test160-build5045`）: 商品の隣のマスの揺れ・通った扉のマスの扉⇔床は同じ見え方。[計画](plans/test160-item-neighbour-passed-door.md)。TEST159: 送る間際の同じ画像・ビートスキップの文字・見直しの途中。[計画](plans/test159-late-reissue-beat-skip-relook.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えなければ店内へ1歩入る。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: TEST161の受領（TEST160は27回中25回が商品の確認まで到達、1回は対象の指輪で停止、[台帳](device-tests/README.md)）。残り: 読めない行き先を続きの一歩の外へ（計画6節）。その後に特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
