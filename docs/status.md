# 最新状態

2026-12-15（日本時間）のTEST153。build5038（固定Release `test153-build5038`）が、次に実機試験を依頼する版（[実機手順](../README.md)）。TEST152の実機（3周・6回、商品まで4回）の止まりを直した: 出し直した通路の一歩も送れなければ選び直す・区切りで止まったら自動で続くと表示（[計画](plans/test153-unsent-reissue.md)）。配布の確認は[実機台帳](device-tests/README.md)。iPhone上は未確認。

- TEST152: 不定の金の画面・通路の一歩の押下・移動の判定は1回・商品の行の証拠。[計画](plans/test152-general-rules.md)。TEST151: 経路の一歩は1回のキー入力。[計画](plans/test151-one-press.md)
- TEST150: 階の始めの静止・送れなかった一歩の回復。[計画](plans/test150-floor-start-text.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えないときは店内へ1歩入る。上限の区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を毎回基準と比べるCI、配布の一本化（prepare→試し運転→approve）、記録の第2版と読む道具、実機の入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: 受領したら[開発フロー](development-flow.md)の受領の手順（保管→報告→再生→新しい店内の画像に正解）。その後に特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
