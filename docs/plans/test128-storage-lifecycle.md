# TEST128: 全原本の引渡しと保存枠の継続的な整理

更新: 2026-11-29（UTC）。基準CODE2c6830a/build2002に対する全原本引渡し案を実装し、CODE `42dfb839153e21f326fb4cb311fc52c873aae61f` / CI46285467774/#9 / app3009でソフトウェア検証と五項目照合を完了した。実機受入はこれから。256件への拡張案は利用者の「また満杯になる」という指摘で中止し、未配布。前案を今回の改善として数えない。以下は採用した設計と境界。

2026-11-30日本時間追補: build3009実機引渡しは約125MiBでrpc_deadlineとなり未完了。[TEST129](test129-handover-latency.md)で全兄弟の再hashを除き、対象全SHAは維持し、引渡しreadだけ8秒・巻途中も同inventoryのfresh再確認へ修正する。以下のRPC2秒・各chunk全file再読の記述はTEST128当初案として残し、この三点にはTEST129と[限定契約の追補](https://github.com/shuhei0720/necrogold-automation/blob/test178-build5063/docs/contracts/storage-handover128.md)を適用する。

## 1. 概要

実機23:15画面は `quota_namespace_count` / `limit/campaign-namespace` / 保存128件、available未計測。公開済みも全件残すため新規予約を拒否している。上限128は維持する。原本全filebytes/modeをiSHの耐久控えへ保存・照合し、現在ownerの明示引渡しが済んだ場合だけLoopCtrl内の重複分を整理する。原本の唯一のcopyを消さず、周回中の転送/PAUSEを増やさない。

## 2. 背景・対象単位

既存ゲームZIP/ACKは元session/PNG metadata/publication/.part/failed ledger等の全filebytesを網羅するとは限らない。旧ACKだけで削除しない。既存Spool.artifacts/snapshotSHA256/readArtifact（64KiB）を限定storage-only RPCへ接続する。対象は固定NGG2Cycles＋NGG2RecoveryExports pair全体。単run削除によるcampaign peer/quota/receipt-only sibling破壊を避ける。

全sourceのstrict ownまたはrecovery publication、pendingなし、全writer/capture/main/recovery/export実drainを要求する。legacyのlast.kindだけのshortcutを整理の証明にしない。failed/unmatched/receipt-only ledgerも全bytesを控えへ含める。未公開source・不正directory/owner/mode/pathは保持して拒否する。過去全session ownerと現在ownerの一律一致は課さず、従来正当に回復されたpublicationと元owner情報を保つ。

## 3. 詳細設計

正確なwire/byte列/状態は[限定契約](https://github.com/shuhei0720/necrogold-automation/blob/test178-build5063/docs/contracts/storage-handover128.md)へ固定してから実装する。optional cap `necrogold_native_storage_handover128_v1`、irregular query mode `storage_handover`、action preview/status/inventory/chunk/retire。ゲーム入力・launch・cancel・keepalive・C実行はしない。通常TEST126の必須cap/ledger/start8秒/RPC2秒は変えない。

### 読取・資源

previewは短い専用排他と全実return fence後に固定pairの全directory/file一覧、mode、bytes、SHA、native inode/ctime witnessを作り、排他を解放する。転送全体を長時間leaseにしない。source128＋recovery128、各dir≤1024file、各file≤既存2MiB、chunk≤64KiB。RAMはsummary≤256と一dir分だけ。native catalog scratchは**同時1operation、129MiB以下**（各dir≤512KiB×256＋header/journal≤1MiB）を独立予約し、不足時は原本無変更で拒否する。

catalogはdirectory単位で耐久保存し、wireは正確なcanonical NDJSON bytesの≤64KiBページとhashに結ぶ。hostは元bytesをhashし、言語間のUnicode再serializeへ依存しない。新file/run/receipt追加や変更は最後のfresh照合で全拒否する。未認可かつ失効したscratchだけを既知内部名の検証後に整理でき、compact expired operation receiptを残す。認可済み/pending journalのscratchを消して新opを許さず回復する。完成時はscratchを解放し、小receiptはhex shard直接lookupで保持する。未完catalogを無制限に蓄積しない。

固定root/openat/O_NOFOLLOW/uid/mode/nlink/型/長さを検査する。readArtifactの全SHA検査を省かない。chunkごとの全file再read/hashで時間がかかり得るため進捗・再開を示し、速度未測定を約束しない。

### host耐久控えと引渡し

HOME `~/.necroprobe/storage-handover/<op>/` へ、全raw stagingなしでsource≤64MiB・member≤1024のZIP volumesを直接streamする。全memberは固定relative path・元mode・bytesを保持する。hostは以下全てを厳密に完了してからretireを送る。

1. `.necroprobe` / `storage-handover` / `<op>` を含む**新規directory各階層の作成とその親のfsync**、全祖先の型/uid/mode/非symlink検証。既存のEINVAL許容syncを引渡しの証明に使わない。
2. member全SHA→ZIP close/file fsync→再open完全一覧・CRC・長さ・SHA・mode→volume全SHA→atomic rename・親fsync→journal耐久更新。
3. native inventory原bytes、manifest、bundle-index、journalの各atomic file fsync→rename→親fsync。全volumeを再照合し、上記新規directory入口も耐久化済みと確認する。
4. 正確なcanonical bundle-index SHA、全volume ZIPbytes合計、件数を証明にする。旧gameZIP archive_sha256とは別field。外側の二重ZIPを作らない。

旧clientが既知のproject専用 `HOME/.necroprobe` を0755で作った場合だけ、固定path・O_NOFOLLOW directory FD・current uid・path inode一致を確認して0700へ狭め、directoryとその親をfsyncする。任意path/HOME自体・foreign owner・symlink・0777をchmodして通さない。元native原本のmode保存とは別の、可逆なhost private cache互換処理とする。利用者へ追加の一時的chmod操作を要求しない。

完成volumeは再検査して再開、未完成partだけ再取得する。既存原本/gameZIP/完成控えを上書き・削除しない。preview既定は削除なし。明示flag＋durable operation intent後に一度だけretire。UNKNOWN後は同op statusだけで確認し、推測再送しない。Ctrl-Cはhost終了、native_cancelなし。転送は有限catalog/file/chunk数、RPC2秒、volume検証300秒、native preview/retire独立300秒と協調取消を持つ。start8秒を延長しない。

nativeはhostのZIP/fsyncを直接検証したとは称さない。認証済み現在ownerのspecific inventoryに対するcustody ACKと、native側fresh全原本検査を別々に証明する。

最終の全volume再検証がready catalogのidle300秒を超えても再転送させない。retire intent前に限り、同op/same ownerのpreviewで原本全体を再検証できる。旧inventory hashと同一ならready完了時から新しい300秒を取得し、既に厳密検証・耐久化したhost控えを用いて一度だけretireする。変化はchangedとして旧proofを拒否し、黙って新しい削除集合へ再bindしない。未知retire後はこのpreviewを呼ばずstatusのみ。6volume各60秒の最終検証、同hash再preview、変更時retire0を試験する。device/process clockが変わった未認可catalogもfresh再preview前に期限数値を再利用しない。

### 整理・クラッシュ・UUID

retireは専用排他を再取得し、全通常RPC count、全writer/worker、全live exporter実returnをfenceする。cacheから外れたexporterも弱参照registryと小afterDrain APIで捕捉する。短いmetadata lock中にFS/queue waitをしない。diskはpersistenceQueue。fresh全pair bytes/mode/inode/publicationとinventory hashが一致した場合だけdurable custody intentを保存する。

固定journalへop/現在owner hash/snapshot/proof/各root presence・dev/inoをfsyncし、全消費UUID tombstoneと引渡しreceiptをfsyncした後だけpairを専用隔離先へRENAME_EXCLで移す。両親fsync後にDELETINGを耐久化する。削除はcatalogの既知名だけ、**隔離後・各unlink直前の全SHAと前後fstat(mode/ctime/uid/nlink/dev/ino/size)・path inode一致**を要求し、変更/未知entryは残してblocked。任意tree再帰削除や原本file書込みをしない。

全cooperative native writerが排他と実drainで停止していることがhash→unlink間の前提。API外で能動的に同UID filesystemを書き換える攻撃者への絶対的な原子的read-delete保証は主張しない。途中同inode/同size改変の注入は再SHA/ctimeで拒否する。

rootごとの回復表: intent前は削除不可。intent後・DELETING前は同inodeがsource xor隔離先にある場合だけrenameを完了。両方/別inode/両方欠落は拒否。durable DELETING後だけ既知file/dirの欠落を既削除として扱い、残存がcatalogのsubsetであることを確認する。両root消失後はtombstone/receipt completeをfsyncしてjournal/scratchを解放する。認可後の再起動は同じintentのstorage整合だけ再開し入力を復活させない。pending journal中は新start/createを拒否する。

`NGG2Retired/<2hex shard>/<UUID>.json` を直接lookupし、全fresh native profile/Spool予約/createで旧IDを拒否する。対象は物理runと、既存検証済みseal/reservationが消費を示す未作成next UUID。任意JSON文字列を権限にしない。新しいraw archive世代上限や過去全件startup scanを導入しない。旧publication tuple/receiptと新bundle custody proofは別に保持する。旧published retryは同proof、raw exportは引渡し済みを明示する。

### 継続運用

drain済みSpool/cacheだけを解放し、seen128/history64/poisoned/UNKNOWNはresetしない。seen128消費やpoisonedで次startできない時は **restart_required** を返し、managed entryは新入力を送らずLoopCtrlの完全再起動を案内する。これを保存枠不足と混同しない。

helper自身はゲームを始めない。明示managed shellだけが通常テスト前・全run公開停止後に整理し、通常test_126.shをそのまま使う。未公開は旧回収経路へ、maintenance失敗は新start禁止。周回中に整理を割り込ませない。旧コマンドの既定は保持する。

managed前処理がpendingを返した場合、通常引数へ戻して新規開始する競合を避け、旧entryの明示 `--recovery` だけを実行する。成功時のみ後処理のhandoverを行ってその回は終了し、自動で新しいゲームを始めない。旧local proof不足なら原本を残して回復不足を表示する。完了済み引渡しの旧控えを利用者が後で移動・整理したことを、無関係な将来の新規ゲームを永久に拒否する条件にしない。未完了retire/再開に使う控えは必ずfresh再検証する。

## 4. 影響範囲

既存37native中Spool/Runtime/Exporter/RPC/**ActionHandlerの5変更・32保持**、新nativefileなし。実装レビューで、既存protected ActionHandlerのrunWithTimeoutは呼出元timeout後もglobal async workが続き、keep-awake timerもdispatch外で動くことを確認した。さらにgeneric dispatchがlease検査を通った後でmainへ遅れて投入する競合があり、native handleのreaderだけでは閉じない。G2 patchの限定seamで同期dispatch全体と非同期childのDispatchWorkItem実completionを登録・追跡し、timerにはmaintenanceだけのguardを加える。登録はmaintenance排他と同じlock下で判定しrevisionを進める。同期wrapperは既存ObjC例外のRPC変換を維持し、例外をlibdispatchへ漏らさない設計・実試験を必要とする。元G1 patch/scriptと通常gameplayのF13挙動を変えない。正常main callbackはFIFOで終了確認する。保護資産のこの差分を計画なしに混ぜず、callsite結合・実行中仕事の実装前assertion Redと実SDK compileを確認する。

cap seal、限定helper/client/managed shellと試験・workflowを追加する。ゲームC/認識/Ring/R12/旧ledger/初回RS/入力authority・prefix・owner/取消/実drain/UNKNOWN無再送/slot16・156MiB・128各上限/全凍結期限を保持する。前256案の試験を本案の成功に流用しない。resident cancel/cached statusを新しい保存I/O障害で止めず、全対象profileのcapture Thread実returnを確認する。

旧leaseErrorが許していた純診断 `logs/recent_logs/is_locked` の三つだけは、元のbodyへ直接渡してmaintenance中も保持する。manualActionのこれら三methodは入力せず、元のrouteはlog読取/lock状態読取だけである。他のmethodを推測で除外しない。WorkItem completionはentryごとのgateとsticky成功値で追跡し、同じblockへの同時waitや二回目の成功waitを行わない。登録済みitemを試験側が成功waitで先に消費することも避ける。

## 5. 新規試験・期待値

actualMac既存public Runtime.handleへnewpreviewを送る。公開済み128source・旧scan pending空・旧予約count128拒否・原本不変・入力0を先に確認し、旧unsupportedがsnapshot ready期待だけでassertion Redになる。compile/環境失敗はRedではない。Pythonも既存公開clientのnewmode拒否からmeaningful Red、missing module/import失敗は不可。

正常: 全原本files/mode（RGBA/session/metadata/publication/.part/failed・receipt-only ledger）控え同一→fresh retire→native枠0→元128予約可、旧UUID拒否、旧published/retire retry、再起動status。故障: member余剰/欠落/CRC/SHA/mode、全ancestor/index/journal/fsync順と各cut、snapshot/op/owner違い、fresh検査後改変・新file/run、未公開、全RPC/worker/孤立export callback実drain前拒否、symlink/hardlink/path/容量、journal/rename/fsync/unlink各cut、UNKNOWN無再送、期限、1active catalog/expired scratch budgetを確認する。

同process128消費→handover後もpublic start拒否・restart_required・入力0を試験する。別process A→Bで、物理旧runと未作成消費next UUIDを全fresh profile/public start/direct reserve/createが拒否し、fresh UUIDは元資格で可、corrupt tombstone/pending journal/旧UNKNOWN opがfail-closedになることを確認する。singleton seenで耐久証明を隠さない。

旧memory126全14、storage127全8、旧実Py39 179と新helper/wire/entry試験を影響に合わせて実行し、無関係な全Runtime/worldを増やさない。実機受入は別欄。

## 6. 実装順

本8項目＋wire固定→fresh設計/網羅/安全3レビューのP0解消→actualMac/Python assertion Red→最小実装→単体/対象FS・queue結合→独立実装レビュー（最大3周）→実IPA/5項目照合→文書だけのSOURCE/fixed Release→実機。具体previewと全控えを作る前に削除確認だけを求めない。

## 7. 配布前検証

standard macos-26/ubuntu-latest、app3000+run_number。37native/全R12 40/canonical Ring15とbinary保持、seal・来歴・実compiler・profile3/Onone・全9MachO HOST除外・完全CODE/文書だけのSOURCE全Gitblob/CRCを照合する。旧結果の再利用は旧と明記する。固定tag test126-buildNNNN、旧asset/tag上書きなし。

## 8. 対象外・実機受入

商品/扉後移動/実RSの既存TEST125修正は保持し今回改善完了としない。PNG再構成/圧縮最適化/任意directory削除/無制限RAM/iSH mount修理は対象外。容量不足では原本・控えを保持し拒否する。

アプリ削除なしで新IPA更新、LoopCtrl再起動/Running、通常1-1 PAUSE、既に動いたSHA照合付き直接source取得からmanaged commandを案内する。原本控えを検証して128件拒否を解消し、商品確認→実RS→次周回を実機で評価する。全gameZIP返却を依頼し、巨大控えの全uploadは既定にしない。
