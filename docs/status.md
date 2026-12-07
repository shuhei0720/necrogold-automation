# 最新状態

2026-12-07（日本時間）。TEST135。22:51にbuild5012の実機が `retention_file_diff_31` で停止した。残存ファイルで保存先番号とctimeが異なり、通常のゲーム開始は未到達。[修正条件と検証](plans/test135-retention-file-time.md)・[実機手順](../README.md)。

旧版で同じAPFSボリュームを再マウントして再現した。内容が同じRAWと、同じサイズで1バイト変更したRAWの両方が同じ理由で拒否された。修正版では公開済みの記録と内容を照合し、不明分を保管する。iPhoneでの初回リスタート、商店到達は未受入。

修正版build5013を固定公開。Macで旧版の記録から整理を再開し、保管したデータの内容と、通常起動要求の受付を確認した。[実機手順](../README.md)・[ビルドと回帰試験](https://github.com/shuhei0720/necrogold-automation/actions/runs/47836554199)・[同一APFSの再マウント試験](https://github.com/shuhei0720/necrogold-automation/actions/runs/47836847786)
