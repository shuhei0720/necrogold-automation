# 最新状態

2026-12-20（日本時間）のTEST159（build5044、`test159-build5044`）。TEST158の2回の `screen` と道中の拍の飛ばしを直した: 送る間際の同じ画像は予約のまま、拍を逃した後のビートスキップの文字の6マスは証拠にしない、見直しの途中も同じ見え方の規則（[計画](plans/test159-late-reissue-beat-skip-relook.md)）。iPhone上は未確認。

- TEST158（build5043、`test158-build5043`）: 上の経路の待ちも同じ見え方、時間は1歩目から。[計画](plans/test158-upper-wait-and-time.md)。TEST157: 通路の一歩は覚えた床が土に見えても同じ押下。[計画](plans/test157-passage-ground-press.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えなければ店内へ1歩入る。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: TEST159受領（18回のうち14回が商品の確認まで到達、3回の `screen`、[台帳](device-tests/README.md)）の原因と対策を利用者に確認中。確認後に直す。その後に特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
