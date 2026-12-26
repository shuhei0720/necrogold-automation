# 最新状態

2026-12-26（日本時間）: 今はTEST173（`test173-build5058`、実機未確認）。TEST172の受領は47回中46回で商品を判定、読めず1回、容量不足で終了。[台帳](device-tests/README.md)

- TEST173: 右下の文字を明るい壁の前でも読む。容量の内訳を記録。計画[1](plans/test173-floor-label-bright-wall.md)・[2](plans/test173-storage-breakdown.md)
- TEST172: 受領の5回を直した（引き継いだ扉の一歩、何も読めなければ進む、取り直しの時間、最初の画面の待ち）。[計画](plans/test172-receipt-fixes.md)
- TEST171: タップの後に画面を確かめられなくても次の回へ。通知の帯の下は押さない。計画[1](plans/test171-finished-tap-goes-on.md)・[2](plans/test171-covered-pause-button.md)・[3](plans/test171-return-after-own-pause.md)
- TEST170: 残っていた6項目を閉じた。[計画](plans/test170-remaining-items.md)
- TEST169〜167: 整理、値段の行、扉の向き。計画[169](plans/test169-repository-cleanup.md)・[168](plans/test168-price-ink-rows.md)・[167](plans/test167-doorway-price-row-far-gold.md)
- TEST166〜164: 遊びながら保存、アプリの画面、割れ目の壁。計画[166](plans/test166-save-during-play.md)・[165](plans/test165-nonstop-loop-app.md)・[164](plans/test164-crack-restart-settled-goods-doorway.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口はアプリの「開始」（予備 `run.sh`）。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 直さないと決めたもの（理由と開く条件）: [TEST170計画](plans/test170-remaining-items.md)とTEST171の計画3つの8節。

次: TEST173の受領→容量が戻らない原因と対策を利用者に確認。
