# TEST129: 原本引渡しの読取量と再開時の期限

2026-11-30（日本時間）。基準はCODE42dfb839 / app3009、文書込みHEAD debfc49f03dd626c30e4b8f32a5e9bc9f7576f62。通常TEST126の修正ではなく、開始前・停止後の原本引渡しだけを対象とする。

実装・ソフトウェア検証完了: CODE7fe396316c195d8a45130a770e97f7be33f85ff9、実CI46342491715/#10/app3010。五項目照合と追加実read probeはPASS。固定公開準備中、実機受入は未実施。以下は設計・期待値の記録。

## 実機観測と原因の区分

利用者画面は全5,169,499KiB / 12,885 files、受信127,604KiBで `rpc_deadline` と表示して終了した。引渡し未完了、通常ゲームは未開始。確定済み控えと原本を保持する。約600KiBずつ増える5秒間隔の表示から速度不足を認めるが、確定した完了所要時間や失敗したRPC内部stageは画面だけでは分からない。

実装から確認した独立原因は、(a)64KiBの各chunkでSpoolを再構築して全兄弟fileを再hashし、さらに対象fileも全読込すること、(b)引渡しのRPC全体が暗号処理込み2秒であること、(c)中断した巻の旧highwater以前を再取得するとnative idle期限が延びない一方、hostが成功chunk時刻を使うため必要なfresh previewを呼ばないこと。(c)はコード上の再開不具合であり、今回の画面がnative TTL失効を示したとは扱わない。

## 最小変更と保持する条件

1. nativeのhandover chunkだけ、既にowner/op/inventoryとdescriptor SHAへ結合した対象行を使い、固定support→root→sourceを既存O_NOFOLLOW/uid/mode条件で開く。directory/fileの前後witness・named path inode一致を確認し、対象file**全体**のSHA検証を維持した上で最大64KiBを返す。全兄弟bytesの読込だけを除く。Spoolの通常readArtifact、previewとretireのfresh全原本検査は維持する。全Spoolや全rawをキャッシュしない。
2. helperのinventory/chunk読取だけRPC上限を8秒にする。既存512KiB wire上限・認証・MAC・ID検証を維持する。preview/status/retireは2秒、native preview/retire受理処理とidle300秒、通常ゲームの全期限は保持する。継承元のmode制限を迂回する対象もこの二つの読取だけに閉じる。
3. hostの最後のfresh READY確認時刻を読取成功時刻と分ける。各inventory/chunk RPC前に200秒経過なら、同opでfresh previewを完了し、旧inventory SHAと全件数の同一性を確認する。巻途中・再取得中も対象とする。古い範囲の反復read自体にはlease更新資格を与えない。retire intent後・UNKNOWN後は再previewもretire再送も行わず、同proof statusだけを使う。
4. 全raw保持、作成したZIPの全member SHA/CRC/modeと耐久化、最後の全控え照合、fresh retire・UUID保護・元上限128を維持する。hostの複数回照合の削減や圧縮方式変更は今回混ぜない。通常周回中には実行しない。

## 反例・検証・レビュー

nativeはfixtureだけのread syscall observerで実際の読取bytesを数える。旧コードの正しいchunk返却を確認してから「兄弟file読取0」のassertion Redを実Macで確認する。raw/PNG/metadata全ての兄弟を対象とし、小さい選択metadataと大きな兄弟PNGの組も確認する。新コードでは複数chunk・新Storeでも兄弟0かつ対象全fileを照合すること、対象改変・同size/ctime・置換・directory/symlink/hardlinkの拒否と既存65ケースを確認する。compile不足をRedにしない。HOST observerをIPAへ導入しない。

Pythonは変更前に読取8秒・他操作2秒の反例と、旧highwater以下の成功readでTTLが延びない時計モデルの反例を実行する。引数だけでなく実HandoverClientのOwnedRpcTimer・暗号/MAC/ID検証経路で8秒が使われること、不正MAC/ID・512KiB超過が拒否されることを確認する。200秒境界、巻途中/再開、変更時retire0、正常時同proof/retire1、UNKNOWN status-only、元54ケースと実Python3.9互換を確認する。時間のかかる実データ速度の再現と、合成時計の機能検証を区別する。

局所修正として独立した設計・網羅・安全の差分レビュー1回を基本とし、P0/P1は解消する。新しい入力権限・並行registry・wire schemaを導入しない。native変更のため実Mac compile/IPA・seal/37source・実compiler/profile3・全MachO・完全CODE/SOURCE・固定公開物の照合を行う。既存の関連handover workflowを使い、無関係な全ゲームworldは追加しない。

## 次の実機と範囲外

新IPA上書き後に固定sourceから管理付きTEST126を実行し、旧HOMEのoperation・確定済みZIPを再利用する。原本引渡しの完了と実転送速度、再開、通常1-1初回RS→商品観測→実RS→次周回を別々に記録する。巨大原本ZIPの全uploadは既定にしない。ソフトウェア合格だけで実機改善・短時間完了を宣言しない。ゲームC/R12/Ring/認識/進路/上限拡張は対象外。
