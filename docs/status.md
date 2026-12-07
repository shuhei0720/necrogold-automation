# 最新状態

2026-12-07（日本時間）。TEST136。23:24のbuild5013実機で、過去ログの照合中に `retention_remount_file_changed` で停止し、ゲーム開始前に終了した。[修正と試験条件](plans/test136-retention-read-changes.md)・[実機手順](../README.md)

同じAPFSボリュームを再マウントし、回収記録の読取り中または削除の途中で同一ファイルの内容を変更すると、旧版で実機と同じ理由が返った。修正版は残存分を端末に保管する。iPhoneでの通常起動・商店での商品確認・次周回は未受入。[旧版の再現](https://github.com/shuhei0720/necrogold-automation/actions/runs/47842275507)
