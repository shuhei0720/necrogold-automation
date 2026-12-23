# 最新状態

2026-12-24（日本時間）にTEST165（build5050、`test165-build5050`）を受領。26回中23回が商品の確認まで到達、読めなかった2回の後も自動で続いた。長いポーズ（計142秒）はまとめて保存する待ち。原因と対策の案を利用者へ確認中。[台帳](device-tests/README.md)

- TEST165（build5050、`test165-build5050`）: アプリだけで使う本番用の画面、読めなくても止まらず続ける仕組み（続けた回の原因は今までどおり直す）、`movement` 2件の修正。[計画](plans/test165-nonstop-loop-app.md)・[レビュー](reviews/test165-nonstop-loop-app-review.md)
- TEST164: 割れ目の壁（1番硬い壁/土壁）は即リスタート。[計画](plans/test164-crack-restart-settled-goods-doorway.md)
- TEST163: 待ちの揺れた1枚・遅れた判定の取り直し。[計画](plans/test163-idle-band-late-retake-crack.md)
- TEST144: 商品列の端が見えなければ店内へ1歩。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN、TEST153計画5節（保存の見積り・端末に残る記録）。

次: TEST166（遊びながら保存・`late`・`movement`・12回の区切り）。残り: 読めない行き先（TEST161計画6節）、続けてよい形の一覧の削除（TEST162計画8節）、特例の整理（TEST149計画5節）。
