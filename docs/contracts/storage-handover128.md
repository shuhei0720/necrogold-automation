# TEST128: 原本の耐久引渡しと端末側コピーの退役

設計正本。実装・実機確認は未完了。通常TEST126の入力・期限・128 active/pending・seen128・slot16/156MiB（TEST146から1枠244MiB）を維持する。物理保持上限の引上げ、世代archive、通常ゲームの自動開始は行わない。

TEST129追補（2026-11-30日本時間）: [速度・再開の限定計画](../plans/test129-handover-latency.md)により、chunkは固定SHAへ結合したdescriptorから対象fileを開き、同じFDでその全bytesのSHAを毎回検証して最大64KiBを返す。全兄弟fileのbytes再読を除く一方、root/source/fileのnamed inodeと前後witness・uid/mode/nlink・O_NOFOLLOWとfresh全原本retireを保持する。原本・Spoolの全キャッシュを作らない。

引渡しhelperのinventory/chunkだけ、暗号・応答検証込みRPC8秒と512KiB wire上限を用いる。他の引渡しRPC・schemaは2秒、通常ゲームの期限は不変。各rangeの前に最後のfresh READY完了から200秒経過なら、同operation・同inventoryのfresh全原本previewを完了してから続ける。再読成功ではこのhost基準時刻を更新せず、旧highwater以下の再取得中・巻途中も同じ。nativeの300秒idleや前進条件は変更しない。retire intent後は再previewせず、UNKNOWNは同proof statusだけを使う。実機の所要時間・引渡し完了は別途受入する。

## 1. 境界と資源

optional capは `necrogold_native_storage_handover128_v1`。既存 `necro_native_irregular` の新mode `storage_handover` のみ。通常TEST126の必須capは変更しない。操作UUIDは既存 `run_id`（小文字hex32）、ownerは認証層の `_necro_owner`。入力/C/core/bootstrap/取得/main/UI/通知準備を呼ばない。

対象は固定 `NGG2Cycles` と `NGG2RecoveryExports` の全原本。各root最大128 directory、計256 directory。1 directoryは既存上限に加えて最大1024 artifact行。single active catalogの全scratchを129MiB以下、RAMはdirectory summary256件＋一directoryの最大1024行＋64KiB読取に制限する。全Spool/JSON/rasterを保持しない。上限超過は切捨てず拒否する。

preview/retireの排他処理はそれぞれ受理から300秒の協調停止期限を持つ。ready catalogは最終成功inventory/chunkの前進から300秒のidle期限とし、native catalog順の新しいbyte範囲へ進む読取だけ更新する。同じ範囲の再読は延長しない。statusは期限を延長しない。転送全体に300秒完了を要求せず、転送中にUI排他を保持しない。通常startの8秒は独立したまま。期限前に開始した実IO/workerのreturnを待たずleaseを解放しない。

catalogは固定maintenance領域で容量予約後に作成する。元quotaの残予約を食い潰さず、各writeでも空きを検査する。未承認catalogの内部metadataにはprocess clock identityを保存し、別processでは旧monotonic期限を再利用せずexpired扱いとする。同SHAの全再検証だけで更新できる。expired/権限喪失した未commit catalogは、新しい排他で既知のscratchだけを片付けられる。元原本とdurable operation receiptは削除しない。commit journalがある場合は先にreconcileし、slotを横取りしない。

## 2. 閉じた要求と応答

全要求の共通keyは `run_id, mode, action, _necro_owner`。actionごとの追加keyは次だけ。余剰key、型違い、標準cycle経路は拒否する。

| action | 追加key |
| --- | --- |
| `preview` / plain `status` | なし |
| `status`（retire UNKNOWNの解決） | `proof`（下記の同じ9key、任意ではなくhostの耐久intentに結合） |
| `inventory` | `inventory_sha256, offset` |
| `chunk` | `inventory_sha256, source_id, artifact_id, offset` |
| `retire` | `proof` |

SHA/opaque source/artifact IDは小文字hex64。offsetは非bool・非負int、65536の倍数。callerのpath/nameや長さは受理しない。

全応答は既存 `NG2CycleWire` irregular envelopeの正確な5key：`schema="ngg2-irregular-cycle-v1", run_id=<operationUUID>, profile="normal-1-1-irregular-v1", mode="storage_handover", payload=<下記>`。JSON-RPC MAC/ID検証は既存どおり。

preview/status/retireのpayloadは**次の18keyだけ**。

| key | 型・意味 |
| --- | --- |
| `schema` | `ngg2-storage-handover-v1` |
| `operation_id` | envelopeのrun_idと同じhex32 |
| `state` | `queued / ready / retiring / completed / blocked / failed / unavailable` |
| `phase` | `preview / transfer / verify / commit / reclaim / done / none` |
| `reason` | `none / busy / owner_inactive / unpublished / changed / expired / quota / integrity / storage / conflict / not_found / not_accepted` |
| `inventory_sha256` | catalog全raw bytesのSHA、未確定null |
| `inventory_bytes` | catalog長さ、未確定null、上限129MiB |
| `cycles_count` / `recovery_count` | 各0..128、未計測null |
| `source_count` | 両件数の和0..256、未計測null |
| `file_count` | 0..262144、未計測null |
| `byte_count` | 全artifact bytesの合計、未計測null |
| `pending_count` | 元の未公開run件数0..128、未計測null |
| `bundle_index_sha256` | 受理したbundle index SHA、retire受理前null |
| `bundle_bytes` | 全ZIP volumeの実bytes合計、受理前null |
| `volume_count` | 同indexが結ぶZIP数、受理前null |
| `restart_required` | bool。現在のseen128/poisoned等が新入力を阻む場合true。これらをresetしない |
| `expires_at_ns` | native monotonic ns。queued/ready/pre-intentの期限、適用なしnull |

数値は非bool・非負intか明記したnullだけ。byte_countは元のdirectory別raw64/metadata2/PNG88/temp2MiBと全体容量検査で制限する。readyはphase=transfer/reason=none、catalog/counts確定、pending_count=0。未公開があればblocked/preview/unpublishedとなり、managed helperは既存の回収へ戻す。completedはdone/none、受理proofのindex情報を保持する。not_foundはunavailable/none、存在・owner情報を漏らさず返す。failed/blockedは新しいゲームの開始資格ではない。

inventory payloadは正確に `schema="ngg2-storage-inventory-page-v1", operation_id, inventory_sha256, offset, total_bytes, data_base64, next_offset, eof`。catalogの最大64KiBのraw byte sliceを返す。next_offset=offset+decoded length、eofは長さとの一致で検証する。

chunk payloadは正確に `schema="ngg2-storage-artifact-chunk-v1", operation_id, inventory_sha256, source_id, artifact_id, offset, total_bytes, sha256, data_base64, next_offset, eof`。sha256はcatalog内の**全file** SHA。最大64KiB、末尾だけ短くなる。file bytes=0はhostが空member/SHAを検証して保存し、chunk要求は不要。

## 3. Catalogのbytesと行schema

catalogはUTF-8 NDJSON、BOMなし、各行LF終端、最終行もLF。行は4096 bytes以下。nativeが生成した**そのままのbytes**を全体SHAへ結合し、hostは再encode/Unicode正規化/並べ替えでSHAを作り直さない。streamで全行を検証し、全catalogをRAMへ載せない。

行typeは `kind` による次の3種類だけ。余剰keyは拒否する。

- header：`kind="header", schema="ngg2-originals-catalog-v1", operation_id, cycles_count, recovery_count, source_count, file_count, byte_count, roots`。rootsは下記2rootの順で、各要素は `root,present,mode` の3key。absent時だけmode=null、present時は実directory mode。
- directory：`kind="directory", source_id, root, directory, mode, snapshot_sha256, file_count, byte_count`。
- file：`kind="file", source_id, artifact_id, name, artifact_kind, mode, bytes, sha256`。

rootは `NGG2Cycles` または `NGG2RecoveryExports` の固定enum。directoryは前者がhex32、後者がhex32-hyphen-hex32。source_idはUTF-8の `root + "/" + directory` のSHA256。artifact_idは既存のUTF-8 basenameのSHA256。nameは既存 `validArtifactName` のASCII basename文法だけ。artifact_kindは `raw / png / metadata / uncommitted`。modeは `st_mode & 0o7777` の元permission/special bits（0..0o7777、`mode & 0o077 == 0`、file type除外）を保存し、directory/root modeも省略しない。元owner hash等はsession等の原本bytesに残る。

順序はheader1行、root順（Cycles→RecoveryExports）・directory ASCII昇順のdirectory行、その直後に当該directoryのname ASCII昇順の全file行。source_idは全体で一意、artifact_id/nameはsource内で一意とし、(source_id, artifact_id)の組を照合する。別sourceのsession.json等のartifact_id一致は正常。sourceとの結合、件数/bytes/SHAを照合する。snapshot_sha256は既存Spoolの原本snapshotで、modeを含むcatalog全体SHAと併用する。unmatched recovery ledgerも全bytesを含め、出版証明としては流用しない。

## 4. Hostの保存と確定proof

hostは全原本を、1 volumeあたりsource bytes64MiB・member1024以下のZIP64対応volumeへstream保存する。全fileの長さ/SHAとZIP CRCを検証し、root/directory/fileの全modeと対応を正確なcatalog bytesで保持する。PNG再decodeを原本保持の条件にしない。通常run ZIPのpublication hashと新full-original bundle hashは別物。

bundle indexは全volumeの名前/長さ/SHA、正確なcatalog長さ/SHA、全件数を結ぶ。具体的なhost index/journal schemaもhelperの閉schemaで検証する。成功表示・retire送信より前に、volumeをclose→全entry照合/CRC→全file fsync→rename/dir fsyncし、indexとjournalもatomic保存する。新規mkdirの全祖先もfsyncしてから耐久引渡しと呼ぶ。容量不足・未検証suffix・fsync失敗ではretire=0。index/journal不一致時も同じ。

proofは正確な9key：`schema="ngg2-full-handover-proof-v1", inventory_sha256, bundle_index_sha256, bundle_bytes, volume_count, source_count, file_count, byte_count, verification="sha256-crc-fsync-v1"`。countはnative catalogと一致、bundle_bytesは全ZIP volumeの実bytes合計で非負int。file_count=0ならvolume_count=bundle_bytes=0、それ以外volume_countは1..file_count、bundle_bytesは正。SHAはhex64。nativeはiSHの実diskを独立検査できないため、これは認証済みownerの**耐久保管完了ACK**であり、host diskの存在を暗号的に証明するものではない。

## 5. Runtimeの排他・実return

通常handleのquota/回復/exportより前に短いstorage RPC reader countを取り、同期呼出の実returnまで保持する。preview/retireはcount0を線形化点にexclusive tokenを取る。scan ready、pending recovery0、全current/recovered/campaignのterminal・実worker drain・IO token0、stream/capture0を検査する。metadata/run lockを持ってFS/queue待機しない。

exclusive取得後はMain→control/classification/persistenceのFIFO fenceと、全live Exporterの `afterDrain` fenceを通す。Runtimeはpruned weak exporter registryを持ち、published直後にrun参照から外れた私有queueも漏らさない。原画/大JSONの強参照registryを作らない。tokenはhasLease/beginStreamCaptureにも反映し、新しいnative/legacy writerを拒否する。statusのcached metadata読取だけはtoken中も可能。residentの取消/純cached statusはpersistent tombstone lookupを迂回し、遅い/壊れたdiskで取消を阻まない。全profileのcapture Thread handleを保持し、done flagだけでなくisFinishedまで待つ。

保護済みActionHandlerのdispatch本体は同じ呼出thread上の同期DispatchWorkItemに包み、perform前にRuntimeへ原子的に登録する。例外は元から許された純診断 `logs/recent_logs/is_locked` の正確な3methodだけで、元のbodyを直接呼び、maintenance中も利用できる。off-mainで既に受理された処理が、maintenanceのMain fenceより後からmainへ入る競合もこのitemで防ぐ。元のObjC例外はitem内部でcatchし、item実完了後に元caller stack上で同じreasonを再raiseして、既存top-level/runStepsの別々のエラーmappingを保持する。runWithTimeoutは元の全callback bodyを別のDispatchWorkItemに包み、global queueへ入れる前に同様に登録する。親dispatchの待機timeout後も子itemを追跡する。

登録済みitemはwait(timeout:.now())がsuccess（実callback return）になるまで排他取得を拒否し、新規登録時/排他取得時に完了itemだけをpruneする。同じitemのwaitはentry単位で直列化し、最初のsuccessを保持して以後再waitしない。成功waitは最大1回で、登録itemを外部から成功waitしない（fixtureの外部完了確認はnotifyを使う）。callback内のcounter減算で実returnを代用しない。Runtime metadata lockはperform/raise/ブロック待機を跨がず、受理した登録でadmission revisionを増やす。keepAwakeBeatはmaintenance専用guardで将来のbeatを抑止し、実行中のMain beatはFIFO fenceで待つ。通常nativeゲーム中の既存F13動作は変更しない。

previewは非同期で全catalogを作り、次のpersistence fenceで旧workerの実return後にready/token解放。inventory/chunkは各callの短い排他でsnapshot/安全な再open/stat/hashを検査し、TTL更新中に新しいゲームの保存予約を増やさない。転送中に追加/変更が起きても、その新しい原本を旧proofの削除集合へ加えない。

retireは再び全排他/fenceを取り、**全active pair**の件数・bytes・mode・hash・strict publicationを新しく照合する。legacy shortcutでown publicationを信用しない。pendingが1件でもある場合は原本を変更せず拒否し、混在campaignから公開済みの一部だけを消さない。historical owner hashとcurrent tokenの単純一致を新条件にせず、既存の正しいown/recovery publication関係を使う。

## 6. 退役transactionと再起動

Spoolはfull inventory/proof/owner/operationを結ぶdurable journal、UUID墓標、固定quarantineへのwhole-pair退役、原本コピーの回収を行う。各unlinkの直前にもquarantine内のfileのSHA/mode/ctime等を新しく検査し、相違時は止める。全APIの協調writerを排除する。API外で同UIDの攻撃者が検査直後に書換える攻撃まで防げるとは主張しない。

intent前のowner喪失/期限/取消は原本退役0。durable intent後は期限・owner喪失があってもjournalの整合回復だけを行い、game入力を一切復活させない。leaseは実worker return前に外さない。再起動時はjournal reconcile完了前に新startを許可しない。completed表示は回収処理と耐久receiptを確認した後。

同owner/operationでqueued中の同じpreviewは新jobを作らず同じ状態を返し、同じretire/proofは冪等、異なるproofはconflict。retire intentがまだない場合だけ、ready/期限切れの同operationへpreviewを明示し、全原本をもう一度read-only照合できる。queued中の同要求は同jobに合流する。初回に確定したinventory SHA/countsを置換せず、新snapshotが正確に同じ場合だけ完了時から新しい300秒のready期限を耐久更新する。相違はblocked/preview/changedとなり、旧proofの対象を拡大・差替えしない。期限切れscratchが既に片付いていても、保存した元inventory bindingから同じ検査を行う。他の未期限切れcatalogを追い出さない。

hostは全volume検証/fsyncを**先に**完了してから、この同operationのread-only preview再検証を行い、新readyを受けて直ちにretire intentを送る。helper lockで自分の検証済みfilesを安定させ、intent直前に短い属性/index再読照合をする。新ready後に全volumeの重いCRC検証を繰り返して期限を使い切らない。retiring/completedまたはretire UNKNOWNになったhostはpreviewを呼ばず、statusだけを使う。

UNKNOWN retireは同operationの **status＋同じproof** だけで照合し、自動再POST/新operationへの切替をしない。plain statusは引き続きread-only/非renewalであり、ready/null proofから「古いretireが届かなかった」と推測しない。HTTPで遅れた旧retireがRuntime admissionより前に残る反例がある。

status＋proof resolverは既存actionの限定variantで、新しいRPC/actionを増やさない。認証済みowner・operation・保存した元inventory binding・proofの全countを照合し、Runtimeのexclusive＋全実return fence下で判断する。既にaccepted work/journal/完了receiptがあれば取消せず、その実際の状態を返す。未受理である場合だけ、小さなdurable operation receiptへ不可逆なclosed状態を先に保存/fsyncし、その後の遅い旧retire、同operationのpreview/再retireを永久に拒否する。未知/別owner/壊れたbindingを推測でcloseせず、fixed unavailable/conflict/storageを返す。元rawは削除しない。

閉鎖の成功応答は同じ18keyの `state=failed, phase=none, reason=not_accepted, expires_at_ns=null`。元inventory SHA/countsは保持し、`bundle_index_sha256/bundle_bytes/volume_count` は全てnull（退役保管ACKは未受理）とする。closed receiptにはresolver proofの同一性も結び、異なるproofで上書きしない。 durable closed receiptの後はnativeの未承認scratchと一致するactive slotだけを安全に解放し、HOSTのvolume/catalog/indexは保持する。closedはcompletedと同じく不変の最優先状態とし、closed保存とscratch解放の間で再起動しても、次lookup/claimで解放を完了し、closedをexpiredへ書き換えない。これだけがUNKNOWN callerに対する権威ある未受理終端である。clientはMAC/応答ID/同operation/同inventory/countsとこの閉鎖shapeを検証して、local intentをclosedとして耐久保存し、**現在のinvocationを終了**する。次の明示した起動だけが新operationを作れる。旧volume/catalog/indexは保持し、自動新operation・retire再送へ変換しない。

受理済み/未判明/busyである限りstatus＋proofだけを続け、固定の説明で止めてもintentを勝手に解除しない。正常な転送中のplain statusで未承認catalogを閉鎖しない。空catalogは全空原本/catalog/indexを検証したvolume_count=bundle_bytes=0のproofで一度だけretireし、単一catalog slotを残し続けない。operation receiptは固定shardで直接参照し、全履歴のstartup globや全ID RAM化・世代数上限を作らない。元原本を移したfull bundleはhostで保持する。

退役ID墓標にはphysical runだけでなく検証済みseal/reservationで消費した未作成nextUUIDも含める。全fresh start profile・direct reserve/create・旧回復で直接検査し、retired IDは固定 `evidence_retired`（新code -32098）として新入力/再作成を拒否する。小さな不可逆ID metadataは履歴に比例して残るが、raw GBを端末内に蓄積し続けない。

seen128/poisonedは解除しない。status.restart_required=trueならmanaged helperは全体終了し、LoopCtrlの完全再起動を案内する。ゲームを自動開始しない。fresh process A→Bで全profile/直接Spool/未作成消費IDの拒否を検証する。

## 7. 最小APIと検証

Spoolの固定ApplicationSupport wrapperは `handoverPreview(operationID:owner:deadline:cancelled:progress:)`, `handoverStatus(operationID:owner:)`, `handoverInventory(operationID:owner:inventorySHA:offset:)`, `handoverChunk(operationID:owner:inventorySHA:sourceID:artifactID:offset:)`, `handoverRetire(operationID:owner:proof:deadline:cancelled:progress:)`, `handoverResolve(operationID:owner:proof:deadline:cancelled:progress:)`, `reconcileHandover()`, `retiredIdentity(id:)`。test rootURL指定はHOST限定。statusへのrestart_requiredはRuntimeが実際のprocess状態から設定する。Spool応答はこのkeyを除く正確な17key/型を揃える。progressは `([String: Any]) -> Void` の同じ17key scalar statusを、filesystem/Spool lockを保持せず通知する。

製品5file（Runtime/Spool/Exporter/RPC/保護済みActionHandler）に限定する計画。ActionHandlerの変更はG2 patchだけで行い、G1 scriptは変更しない。native inventory37維持。旧公開Runtime.handleへの新mode文字列でcompile可能なassertion Red→最小Green。128原本全bytes/mode・入力0を先に確認し、previewのready catalogを期待して旧unsupportedを意味Redとする。全raw保存、全ancestor fsync、UNKNOWN、writer/export実return、期限、破損/途中停止、fresh process墓標、旧回復を直接関連として検証する。hostで6 volume×60秒（計360秒）の検証後も同operation read-only refresh→同SHA→sole commitとなること、refreshでinventory変更ならcommit=0となることを追加する。resolverは未実装の旧plain-status/allowlistに対して、遅い旧retireを拒否するdurable closeの公開経路assertion Redを追加してから実装する。accepted側非取消、process再起動後のclosed保持、別owner/異proof、plain status非閉鎖、遅い旧retire/previewの拒否を確認する。旧成功や環境/compile失敗を新機能の成功・Redと呼ばない。

保護済みActionHandlerのmaintenance排他でも、既存の純粋な参照だけを行う `logs`・`recent_logs`・`is_locked` は従来どおり利用できる。この3methodだけを同じ旧dispatch bodyへ直接返し、他のlegacy dispatchは実work itemの登録とreturnを排他に結びつける。
