# 最新状態

2026-12-26（日本時間）: 今はTEST174（`test174-build5059`）、実機待ち。TEST173の受領は59回中58回で商品を判定、指輪2回、読めず1回、容量不足で終了。[台帳](device-tests/README.md)

- TEST174: 掃除で消すはずの回が残る件を直し、たまった取り置き（21.8GB）を起動時に消す。[計画](plans/test174-storage-returned.md)
- TEST173: 右下の文字、容量の内訳。計画[1](plans/test173-floor-label-bright-wall.md)・[2](plans/test173-storage-breakdown.md)
- TEST172: 受領の5回を直した（扉の前後、取り直しの時間、最初の画面）。[計画](plans/test172-receipt-fixes.md)
- TEST171: タップの後も続ける、通知の帯。計画[1](plans/test171-finished-tap-goes-on.md)・[2](plans/test171-covered-pause-button.md)・[3](plans/test171-return-after-own-pause.md)
- TEST170: 残っていた6項目を閉じた。[計画](plans/test170-remaining-items.md)
- TEST169〜167: 整理、値段の行、扉の向き。計画[169](plans/test169-repository-cleanup.md)・[168](plans/test168-price-ink-rows.md)・[167](plans/test167-doorway-price-row-far-gold.md)
- TEST166〜164: 遊びながら保存、アプリの画面、割れ目の壁。計画[166](plans/test166-save-during-play.md)・[165](plans/test165-nonstop-loop-app.md)・[164](plans/test164-crack-restart-settled-goods-doorway.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、入口はアプリの「開始」（予備 `run.sh`）。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 直さないと決めたもの（理由と開く条件）: [TEST170計画](plans/test170-remaining-items.md)とTEST171の計画3つの8節。

次: TEST174の実機の記録を受け取り、空きが戻るかを見る。
