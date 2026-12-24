# 最新状態

2026-12-24（日本時間）にTEST166（build5051）を受領: 61回中58回で商品を判定、のろいのゆびわの候補で停止。読めなかった3回と古い1店を直し、整理してTEST169を配布（実機未確認）。[台帳](device-tests/README.md)

- TEST169（`test169-build5054`）: 動きを変えない整理。[計画](plans/test169-repository-cleanup.md)
- TEST168・167（実機未使用）: 宝箱の値段、扉へ入る向き、値段の行、端の金壁。計画[168](plans/test168-price-ink-rows.md)・[167](plans/test167-doorway-price-row-far-gold.md)
- TEST166: 遊んでいる間の保存、扉のマスへ先に入る、リスタート48回。[計画](plans/test166-save-during-play.md)
- TEST165: アプリだけで使う画面、読めなくても続ける仕組み（原因は直す）。[計画](plans/test165-nonstop-loop-app.md)
- TEST164: 割れ目の壁（1番硬い壁/土壁）は即リスタート。[計画](plans/test164-crack-restart-settled-goods-doorway.md)
- TEST144: 商品列の端が見えなければ店内へ1歩。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口はアプリの「開始」（予備 `run.sh`）。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN、TEST153計画5節（保存の見積り・端末に残る記録）。

次: TEST169の実機の記録。残り: 読めない行き先（TEST161計画6節）、続けてよい形の一覧の削除（TEST162計画8節）、特例の整理（TEST149計画5節）。
