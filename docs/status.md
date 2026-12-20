# 最新状態

2026-12-20（日本時間）のTEST160（build5045、`test160-build5045`）。TEST159の3回の `screen` を直した: 商品の隣のマスの読みの揺れと、通った扉のマスの「扉⇔床」を同じ見え方とする（[計画](plans/test160-item-neighbour-passed-door.md)）。iPhone上は未確認。

- TEST159（build5044、`test159-build5044`）: 送る間際の同じ画像は予約のまま、ビートスキップの文字は証拠にしない、見直しの途中も同じ見え方。[計画](plans/test159-late-reissue-beat-skip-relook.md)。TEST158: 上の経路の待ちも同じ見え方。[計画](plans/test158-upper-wait-and-time.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えなければ店内へ1歩入る。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: TEST160の受領（27回のうち25回が商品の確認まで到達、1回は対象の指輪で正しく停止、[台帳](device-tests/README.md)）の2回の `screen` をTEST161で直す（作業中）。その後に特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
