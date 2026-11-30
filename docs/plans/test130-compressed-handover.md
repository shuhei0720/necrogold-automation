# TEST130: 実測に基づく圧縮引渡し

2026-11-30（日本時間）。基準は公開済みCODE `7fe396316c195d8a45130a770e97f7be33f85ff9` / app3010、診断を含むHEAD `500f4bcd67a75479e0665129e0783b43dacd4d78`。通常ゲームを変更せず、大量原本の引渡しを改善する。

## 1. 概要と受入

同じiPhoneの原本を圧縮してまとめて読み、iSHで元bytesを照合して既存ZIPへ耐久保存する。確定済み巻を再利用し、全bytes・mode・SHA・CRC・fsync・proof一致を確認してからの重複整理を維持する。速度・原本引渡し完了と、その後の商品到達・実RSは実機で受入する。単体・CIや予測倍率を実機達成としない。

## 2. 実測と原因

利用者の19:06画面でDIAG130 complete。engineはnative_i386、合成128KiBは約134ms。既存64KiBの3回の合計は350.629/293.898/301.786ms、中央値301.786ms。内訳中央値は要求4.782/HTTP98.793/認証66.406/復号100.590/parse31.476ms。HTTPにはnative処理とlocalhost転送を含む。通信・復号・JSONを64KiBごとに繰り返す費用が大きく、fallback Pythonへ原因を帰さない。

先頭完成巻のRAWは60,834,816→10,423,622B（約17.1％）、PNGは5,711,961→5,654,014B。試料64KiBのlevel6は比率0.096/17.384ms、level1は0.106/6.968ms。新しい巻だけlevel1とし既存巻はそのまま検証する。試料を全5GiBの圧縮率や時間へ外挿しない。一度だけのfresh確認でも46秒で、通常前進中の固定200秒再確認は負担となる。

## 3. 閉じた設計

新optional cap `necrogold_native_storage_handover130_v1` は正しいcap128に依存する。新action `compressed_chunk` の要求は旧chunkと同じ追加keyだけ。応答は新schema `ngg2-storage-compressed-chunk-v1`、旧chunkの11keyにencoding/plain_bytes/lease_remaining_nsを加える。旧chunk/inventory/status/proofと通常TEST126の必須capは維持する。

候補はoffsetから最大1MiB。Apple Compressionのraw-DEFLATEを一度だけ最大256KiBへ試み、収まり、候補より小さければ圧縮して返す。それ以外は最大256KiBのidentity。非終端は64KiB整列、EOF/next_offset/全file SHA/同operationとinventoryとsource/artifactへ結合する。iSHは最大64KiBずつinflateし、1MiB上限・厳密なEOF・余剰/連結/未完stream・長さ・SHAを拒否する。各readで対象FDの全bytes SHA・前後witness・named inode・O_NOFOLLOW・uid/mode/nlinkを保つ。兄弟bytesの再読や全Spoolのキャッシュを作らない。

新actionだけ既存bulk相当のwire1MiB・RPC8秒。旧action512KiB・他RPC2秒を維持する。inner base64の最大slash escapeを含め、K=262144、B=4ceil(K/3)=349528、wire上界4ceil((2B+4096)/3)+256=937792B<1MiB。outer SecureEnvelopeはwithoutEscapingSlashes、upstream transportは変更しない。native追加保持は候補1MiB＋出力256KiB＋stream64KiBと固定codec状態の有界量とする。

nativeは従来どおり厳密に前進した場合だけ300秒idleを更新し、永続化後の残時間0..300秒を返す。hostは要求送信時刻＋残時間を保守的な期限とし、次の8秒RPC＋1秒余裕がない時だけ同operation・同inventoryのfresh確認を行う。端末間の絶対monotonic値は比較しない。再読は期限を延長しない。小さなcatalogは旧128の200秒確認を保持し、大量artifact段階だけ新leaseへ移る。耐久retire intentのUNKNOWNは旧cap128で同proof statusだけを解決し、cap130不足で妨げない。新しい実転送はcap130必須とする。

## 4. 影響範囲

native37のうち3010比でRPCMethod/Runtime/Spoolの3変更・34保持を新130専用binderで照合する。旧128の固定5変更assertやselectorを緩めない。C/core・R12原本40・Ring15/binary・初回RS・通常入力/通知/回収・上限128・予約量・owner/prefix/取消/全drain・UNKNOWN無再送を保持する。旧公開3010のasset/tagを置換しない。新branchはwork/test130-handover-compressed、新buildは4000+当該CI run番号。

## 5. 新規反例と回帰

- 旧実nativeのpublic Runtime queryに同じ新actionを要求し、拒否される意味assertion Redを実Macで確認してからnative実装する。compile失敗はRedにしない。
- 実Python3.9で旧validator/request拒否の意味Red→新圧縮・identity・非終端/EOF・最大wire・private出力なしのGreen。
- raw-DEFLATEは実Mac生成bytesをPythonでinflateし、Apple形式の思い込みを排除する。新actionの正しいroot/source/fileを変えた時の拒否、範囲外、取消/busy/排他解放、全対象file SHAと兄弟bytes0を確認する。
- forward残期限更新・replay非延長・送信時刻起算・9秒余裕・正常前進中200秒超でもpreviewなし・期限接近fresh同SHA・変更時拒否・unsafe error無再送を確認する。
- 旧完成巻/新level1巻混在のcustody、途中cut、SHA/CRC/mode、UNKNOWN status-only・旧cap復旧、削除前fresh全検証を保持する。旧128/129の関連試験は削除/skipしない。

## 6. 実装順

計画と独立設計レビュー→新しい実native Red fixture/限定workflowを先に保存・実Mac Red→新native/host→関連Green・独立差分レビュー→seal/全source/native/実compiler/全MachO照合→IPA作成→固定Release全取得確認→実機。native Redとcap/clientの独立したlocal TDDは並行できる。旧workflowを誤発火させず、新130の標準macos-26/ubuntu-latestの限定jobを使う。

## 7. 保存前・配布前の確認

変更した通信/lease/codec境界と旧関連に検査を絞り、無関係な合成商店worldや全Runtime故障を増やさない。秘密値・生画素・ZIP・端末logはGit外。計測画面の数値の転記は私的証拠へ保存し、画像file hash未取得を明記する。未実施・基準比較・実機結果は区別する。固定IPA/完全sourceとSHAを提示し、上書き・再起動と一つのiSHコマンドを返す。

## 8. スコープ外と未確認

入力・認識・ゲーム成功率の変更、保存件数拡張、未検証原本の削除、独自ZIP形式、transportの認証/暗号/JSONの変更、全巻の最終照合回数の削減は混ぜない。既存巻の全照合にも費用は残る。新速度・iPhone memory peak・全5GiBの所要時間・引渡し完了・通常試運転再開は未確認で、次の実機結果で評価する。

### ソフトウェア検証結果

CODE241de5e / 実CI46401080664/#3 / app4003はhost11・実Py3.9の99・新native10＋旧90・実IPAが合格。元3artifact・完全1352 Git blob/mode・37nativeの3変更34保持・実compiler/profile3・全9MachOの五項目もPASS（SHA `2a7252cebae91d1c19673ddc90d9b41127491471a0d4b0fdbb0fd13daa913550`）。[検証](../reviews/test130-compressed-handover.md)へ根拠を保存した。実機速度と引渡し完了は次の受入で確認する。
