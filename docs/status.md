# 最新状態

2026-12-22（日本時間）にTEST161（build5046、`test161-build5046`）を受領。39回中34回が商品の確認まで到達（対象なし）。停止は `screen` 4・`capture` 1（1回は準備の画面で対象外）。4回とも未送信の一歩を待つ間の読みの変化。周6の3回目は床の入口を土と読み見送り（FR-156再観測）。[台帳](device-tests/README.md)。製品は未変更。

- TEST161: 最初の一歩の確認も1つのマスの規則、行き先が読めない1枚は送らず最大2拍待つ。[計画](plans/test161-initial-still-view-unreadable-dest.md)。TEST160: 商品の隣のマス・通った扉のマスは同じ見え方。[計画](plans/test160-item-neighbour-passed-door.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えなければ店内へ1歩入る。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: 未送信の一歩は止めず計画し直す規則と通路の入口の対策を利用者へ説明済み。了承の後に直す。残り: 読めない行き先を続きの一歩の外へ（TEST161計画6節）、特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
