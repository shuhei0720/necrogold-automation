# 最新状態

2026-12-25（日本時間）にTEST171（build5056）を配布（実機未確認）。TEST170（build5055）の受領: 21回中20回で商品を判定、読めずに続けた回0、最後は指が当たって停止。[台帳](device-tests/README.md)

- TEST171（`test171-build5056`）: 送り終えたタップの後に画面を確かめられなくても、止めずに次の回を始める。[計画](plans/test171-finished-tap-goes-on.md)
- TEST170: 残っていた6項目を閉じた。特例17個を製品から外し、以前の検査39本をmacOSで毎回実行。[計画](plans/test170-remaining-items.md)
- TEST169〜167（実機未使用）: 整理、宝箱の値段、扉へ入る向き、値段の行、端の金壁。計画[169](plans/test169-repository-cleanup.md)・[168](plans/test168-price-ink-rows.md)・[167](plans/test167-doorway-price-row-far-gold.md)
- TEST166: 遊んでいる間の保存、扉のマスへ先に入る、リスタート48回。[計画](plans/test166-save-during-play.md)
- TEST165: アプリだけで使う画面、読めなくても続ける仕組み（原因は直す）。[計画](plans/test165-nonstop-loop-app.md)
- TEST164: 割れ目の壁（1番硬い壁/土壁）は即リスタート。[計画](plans/test164-crack-restart-settled-goods-doorway.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口はアプリの「開始」（予備 `run.sh`）。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 直さないと決めたもの（理由と開く条件）: [TEST170計画](plans/test170-remaining-items.md)8節、[TEST171計画](plans/test171-finished-tap-goes-on.md)8節。

次: TEST171の実機の記録。後回しの作業は無い。
