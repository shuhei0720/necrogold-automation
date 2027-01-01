# 最新状態

2027-01-02（日本時間）: 今はTEST181（`test181-build5066`）、実機待ち。TEST180の受領は10回中5回で商品を判定（指輪なし）。残りの5回は、iPhoneの向きが途中で180度変わった4回と、自分の通知がポーズボタンに重なった1回。[台帳](device-tests/README.md)

- TEST181: タップの位置を画面の向きに合わせる、自分の「稼働中」の通知をゲームの上に出さない。[計画](plans/test181-phone-turned-own-notice.md)
- TEST180: 「無い」の証明（暗い商品・白い商品・2桁の値段）、判定の時間は階の期限まで、読めなかった画面を記録に残す。[計画](plans/test180-goods-proof-judgement-time.md)
- TEST179: iSHの予備と受け口を消し、始め方をアプリの「開始」だけにした。画面の読みと動きはTEST178と同じ。[計画](plans/ish-client-removal.md)
- TEST178: 決まりを1つずつにまとめ、例外・古い決まり・古い検査を消した。値段の読み、扉の前の揺れ。[計画](plans/test178-general-rules.md)
- TEST177: 音量のバーの間のポーズ、入口の揺れ。[計画](plans/test177-volume-bar-first-view-flicker.md)
- TEST176: 送る直前の計算、遠くの1マスの揺れ。[計画](plans/test176-motion-once-still-view-rest.md)
- TEST175: 扉のマスで待って時間切れになる件。[計画](plans/test175-edge-item-neighbour.md)
- TEST174: 掃除で回が残る件、たまった取り置きの掃除。[計画](plans/test174-storage-returned.md)
- TEST173: 右下の文字、容量の内訳。[1](plans/test173-floor-label-bright-wall.md)・[2](plans/test173-storage-breakdown.md)
- TEST172: 扉の前後、取り直しの時間、最初の画面。[計画](plans/test172-receipt-fixes.md)
- TEST171: タップの後も続ける、通知の帯。計画[1](plans/test171-finished-tap-goes-on.md)・[2](plans/test171-covered-pause-button.md)・[3](plans/test171-return-after-own-pause.md)
- TEST166〜164: 遊びながら保存、アプリの画面、割れ目の壁。計画[166](plans/test166-save-during-play.md)・[165](plans/test165-nonstop-loop-app.md)・[164](plans/test164-crack-restart-settled-goods-doorway.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、入口はアプリの「開始」だけ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 直さないと決めたもの（理由と開く条件）: [TEST170計画](plans/test170-remaining-items.md)とTEST171の計画3つの8節。

次: TEST181の実機の記録を受け取る。
