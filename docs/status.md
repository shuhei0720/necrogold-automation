# 最新状態

2026-12-19（日本時間）のTEST156（build5041、`test156-build5041`）。TEST155の周1（暗い画面の移動不明）を直した: 地図が1つのずれで合えば別の整数マスのずれの票は不明の理由にしない。最初の一歩を約0.75秒早めた: 最初の拍の推定は1.25秒の標本で、追跡の範囲外の周期は窓の長さによらずprofileの範囲に留める（[計画](plans/test156-competing-vote-and-first-beat.md)）。iPhone上は未確認。

- TEST155（build5040）: 静止した画面だけで商品を判定・心臓と商品名の前提を削除。[計画](plans/test155-still-frame-and-visible-row.md)。TEST154: [計画](plans/test154-dark-view-and-doorway.md)
- TEST144（ユーザー指示2件）: 商品列の端が見えなければ店内へ1歩入る。区切りの周は次の周を自動で始める。[計画](plans/test144-entry-observation.md)
- 基盤: 幹は `main`、全試験を基準と比べるCI、配布（prepare→試し運転→approve）、記録と読む道具、入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 未解決: [FR-143-RESIDUAL-REFERENCE](fix-records.md)（合成の世界だけ。[監査](validation/test143-baseline-audit.md)）、FR-150-UPPER-RETRY-UNKNOWN（上の経路の取り直しが不明で止める作り）、TEST153計画5節（保存の予約の見積り・端末に残る記録）。

次: 受領したら[開発フロー](development-flow.md)の受領の手順（保管→報告→再生→店内の画像に正解→原因と対策の確認）。その後に特例の整理（ユーザー判断2026-12-14、TEST149計画5節）。
