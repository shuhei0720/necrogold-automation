# TEST130: 圧縮readと残りidle期限

2026-11-30（日本時間）。[128契約](storage-handover128.md)に追加するoptional拡張。[実測・計画](../plans/test130-compressed-handover.md)を正本とし、旧要求/応答と耐久custody/retire/UNKNOWNを維持する。

cap `necrogold_native_storage_handover130_v1` は正しい128capが前提。既存storage_handover modeのaction `compressed_chunk` だけを加える。追加要求は `inventory_sha256, source_id, artifact_id, offset`。余剰key・path・caller指定codec/長さを拒否する。

irregular envelopeは旧5keyを保持する。payloadの正確な14keyは `schema, operation_id, inventory_sha256, source_id, artifact_id, offset, total_bytes, sha256, data_base64, next_offset, eof, encoding, plain_bytes, lease_remaining_ns`。schemaは `ngg2-storage-compressed-chunk-v1`、encodingは `identity` または `deflate-raw`。各識別子と全file SHAは128と同じ。offsetは64KiB整列、0<=offset<total_bytes、next_offset=offset+plain_bytes、eofはnext_offset==total_bytes。

空fileだけはtotal_bytes=offset=next_offset=plain_bytes=0、encoding=identity、data_base64空文字、eof=trueという旧128と同じ例外を保持する。通常のZIP writerは空fileのSHAを直接確認し、read要求を送らない。

deflate-rawはplain_bytes=min(1MiB,total-offset)、encoded1..256KiBかつencoded<plain_bytes。identityはplain_bytes=encoded=min(256KiB,total-offset)。全payloadは元の対象FDの全file SHAと前後witness・named identityへ結合する。hostはbase64上限・厳密なinflate長と終端を検証し、非終端ごと最大64KiBで既存ZIPへ書く。wireは新actionのみ1MiB、RPC8秒。他のquery/schemaの2秒・旧128wire512KiBは不変。

lease_remaining_nsは非bool整数0..300000000000。nativeは従来のadvance判定・保存後に返し、再読で増やさない。host安全期限はこのRPCの送信開始monotonic時刻＋残時間。次の8秒RPC＋1秒余裕を確保できる時だけ次readを行い、足りなければ同operation・同inventory SHAと件数のfresh READY後に続ける。通信/認証/応答不正で自動再送しない。catalog段階は旧128方式を維持する。retire intentが耐久保存済みの場合、新capを要求する前に旧cap128の同proof statusのみで解決する。

新modeの未確定ZIP巻はlevel1で作成するが、既存の確定巻は変更せずCRC/SHA・全一覧・mode・fsyncとproofへ結合する。削除前のfresh全原本検証と全worker実return、UUID墓標・durable journalを省略しない。原本・控えの不明/変更/異常時は保持して停止する。
