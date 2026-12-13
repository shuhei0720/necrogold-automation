# 最新状態

2026-12-13（日本時間）のTEST143。build5028（固定Release `test143-build5028`）が、次に実機試験を依頼する版（[実機手順](../README.md)）。全試験・Swift・macOSビルドが緑の実行から公開し、取得とSHA-256を照合済み。iPhone上の改善は未確認。

- 修正: build5025の実機2回の停止（どちらも商店の扉を開けた後）を一般規則で直した。値段の行は生成と検証で同じ規則（系統「価格の行」）、同じ位置で分類済みの上端の切れた行への戻りは静止（系統「上端の切れた行の揺れ」）。受領した全画像と全トレースの再生で確認。[計画と停止理由](plans/test143-device-stops.md)
- 基盤: リポジトリの整理（幹は `main`）、全試験を毎回基準と比べるCI、配布の一本化（prepare→試し運転→approve）、記録の第2版（判断の画面・端末状態）と読む道具、実機の入口 `sh run.sh` と返却フォルダ。[計画](plans/test143-foundation.md)・[開発フロー](development-flow.md)・[記録の観点](logging.md)
- 基準の監査: 不合格の全行を分類し、後退は0本。未解決は1系統（[FR-143-RESIDUAL-REFERENCE](fix-records.md)。合成の世界だけで、実機の停止は未観測）。[監査](validation/test143-baseline-audit.md)

次: 返却フォルダを受領したら `tools/device_data.py add`→`device_report.py`→止まった回は `replay_trace.py explain`。商品列の暗い端・ビートスキップ文字（[FR-142-SHOP-ENDCAP・FR-142-BEAT-SKIP-TEXT](fix-families.md)）とcampaignの継続は契約変更のため相談待ち。前回TEST142は[こちら](plans/test142-generalization.md)。
