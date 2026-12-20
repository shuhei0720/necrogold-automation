# 最新状態

2026-12-20（日本時間）のTEST158（build5043、`test158-build5043`）。TEST157の11回目（横の扉から入る上の経路が1歩目の前後で止まる）を直した: 取り直しの後の待ちも同じ見え方の規則、1歩目を送る時に時間を1歩2拍で割り当て直す（[計画](plans/test158-upper-wait-and-time.md)）。iPhone上は未確認。

- TEST157（build5042）: 通路の一歩は覚えた床が土に見えても同じ押下。[計画](plans/test157-passage-ground-press.md)。TEST156: 最初の拍の推定を1.25秒で。[計画](plans/test156-competing-vote-and-first-beat.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えなければ店内へ1歩入る。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: TEST158受領（2回の `screen`、[台帳](device-tests/README.md)）の原因と対策を利用者に確認中。確認後に直す。その後に特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
