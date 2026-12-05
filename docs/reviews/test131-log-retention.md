# TEST131: 検証と独立レビュー

2026-11-30（日本時間）。[計画](../plans/test131-log-retention.md)。実機整理完了・通常開始・速度は未受入。

## 計画レビュー

独立担当retention131_reviewが要件・設計・異常系・運用を照合。P0なし、P1二件を計画へ反映した。旧campaign通常開始で全旧ZIPを再SHAする箇所を新入口のprepared ledgerで回避し、明示回復を維持する。公開済みparentと未回収childが混在するcampaignは全体を保持し、回復用linkを残す。両者の反例を新試験へ割り当てた。

未作成の消費済み予約UUIDを墓標化し、共通retired decoderの直接create/reserve・Runtime拒否と退役ID別resident解除を実装レビューで確認する。現時点は計画確認であり、実装・試験合格を先取りしない。

## 修正前の意味Red

commit `bac49c2` / CI `46427254007` の実macos-26/Swift6.3.3で公開Runtimeをcompileした。nativeは公開4003 CODE `241de5e` の同一bytes。実形manifestとdurable published ACKを持つ旧回とkeep回を作り、新cleanupがqueuedとなる期待に対し、旧版はunsupported `-32602`。唯一の失敗は `retention131_public_cleanup_admits_published_old_scope`、exit1/errors0。compile失敗ではない。

原artifact15380634006（387811B、SHA `53be65075c68b0df2fb235ca463e08c77f006a5c8c229d621d932fc7e74a2659`）の全bytes/CRC、compiler入力とfixture、baseline三sourceをrootが別途照合。qualified receipt SHA `81c9971655469fd1a4b7f624b03f8962f022e96f16d3535171d6d1b5a6487825`。これはMac実FSとfake UIKit/daemonの反例で、iPhone受入ではない。

## 実装レビュー中の境界修正

独立client/wrapperレビューは新host27＋実shell10を別途実行し、UNKNOWN同op/keep、旧128先行status-only、準備済みledgerの中断cut、全コピー無呼出しを確認した。旧ZIP未存在でも通常startへ接続する意味試験を含む。late finite pendingのselector欠落は、検証したpending_run_idを保持対象に優先し、不明ならcleanup前に拒否する追加反例で修正・限定再レビューした。client SHA `a2dd4eae7be5149248dc565531b812995913bc1b69cd8b913413b11ac710c907`、wrapper SHA `20274920271514f1ddad6da1a56b7d72e46586c56330b67108e437b55566dde9`。この範囲の残P0/P1/P2なし。実CPython3.9とMac/IPAの正式CIは後続へ分ける。

client担当の最終local実CPython3.9.25＋Pillow11.3.0で44件（新host28/実shell10/直接関連6）が成功、errors0。独立担当は追加finite反例1件を別実行して成功。初回のPillow欠落import errorを意味Redや成功に数えず、依存を整えた実行を記録した。正式CI/端末の結果とは区別する。

Spoolの独立レビューでは複数公開tupleの再ACK保持、分類からintent間のwitness結合、未accepted stageの蓄積防止、metadata autorelease境界を追加した。rootのRuntimeレビューではnonnull keepのresident currentへの結合、strict bytes上限、確定前statusの扱いを確認している。これらの最終差分・実Mac Greenは未完であり、合格を先取りしない。

独立Spool最終静的レビューはSHA `b0cfdbf1a56ae1b9d91fe8d467e579878150b67c21815563d1a973d31b13c8e2`、残P0/P1なし。上記に加え、予約-only keep保護、namespace集合の受付直前一致と最後のowner/deadline再確認、既知base temporaryの有界回収を確認した。新13case＋accepted7cutのseed/resume＋未accepted3cutのseed/resume＝33実process試験は宣言済み、実Mac実行待ち。既存の全73 Spool/17 Runtime storage関連を選び、world集合へ広げない。

正式compile前の凍結はSpool `7d9232bd`（最後はcommentのみ補正）、通常16＋cut20＝36。未公開recovery保持と分類後・namespace変化の反例3件を足した。Runtime `6c6fb097`、10case。nonnull current keepを拒否した未accepted操作でもresolve→closedを妨げないよう、現在回の検査を新規cleanupのworkerへ限定した。rootが変更箇所を再読し、実例は既存current二caseでclosed/遅延cleanupまで検査する。実Mac/実IPAはこれから実行する。

初回正式CODE `ab210a3` / CI `46430740962/#2` はhostのrepository inventoryで停止し、Mac/IPAは未実行。承認したREADMEの新入口説明を旧doc除外が扱わないscope不整合だった。READMEだけの明示除外を追加し、既存selector内の新assertion Red1/errors0→5case Greenを確認した。その他pathの拒否と全Git bytes/modesの照合は維持。native/manifest変更なしで正式CIを再実行する。この失敗をnativeの意味RedやGreenに数えない。

CODE `1069536` / CI `46431132831/#3` はhost11・実Py3.9の44が成功。Macの新Spool checkerでWireに必要なC headerが未導入のcompile失敗になり、assertion/IPA未実行。実BridgeとRing4 C、全19 headerの保存・照合を追加した。次の独立Red branch `9236c8d` / CI `46432368587` では実Swift/Clang compileが成功し、canonical sessionが公開ACK時の内容から変わっているのに旧整理が受理する別反例を確認。唯一のFAILは `retention131_canonical_changed_session_is_unknown_and_preserved`、exit1/errors0。先行 `42106f1` はKernel repo path不足の準備失敗でRedに数えない。

metadata Red原artifact15386035279（1138996B、SHA `8df75b837077a336b25fb16fbb835b756cc5a7f297240f95cced9f5fb6e0ac20`）の全bytes/CRC、全C4/header19/Swift4/Bridgeとmain合成を、rootが固定1069536/Git/upstreamへ照合。qualified receipt SHA `02f1580c815e6fb10d6f9f0a69fd7bac5d9f17f0d6eb16289cd95df5432a755f`。その後、session自己整合と元manifestのsession row SHA/bytesへの結合だけ13行を追加した。回復manifestも実producerどおり元sourceのsessionへ結ぶ。新Spool SHA `bdf56ed7`、通常17＋cut20＝37。RAW再読・gameplay変更なし。正式Green/IPAは後続で確認する。

CODE `28d75fe` / CI `46433301130/#4` はcompile成功、新Spoolのpublished_keep/full_namespace/unknown_preservedが成功。次のcampaign fixtureはparentを先にpublishedへ移してからchildを作り、既存のsealed predecessor必須guardが正しく拒否した。fixtureのparent公開をchild作成後へ移し、製品/guard/assertは変更しない。metadata Redの選択caseと共有helperは不変。Red全fixtureは元Git/原compiled bytesへ、Green全fixtureは新CODEへそれぞれ照合し、両者は未使用s131Campaign関数以外の全bytes一致を要求する。

検証工程は、37sourceの適用・照合・保存が成功した後の直接関連4群を独立実行へ変更した。個別fixture失敗でも残りのRuntime/旧storageの結果を得るが、IPA作成は全成功が前提。キャンセル時は実行しない。selector内の期待を追加してRed→5 Greenを確認。試験を削除・skipして成功に変える変更はしていない。

## 2026-12-05 再開: Runtime保存検査のパス表記

CODE `c60f36a` / CI `46434100089/#5` はhost11/実Py3.9の44、新Spool37、旧Spool73/Runtime17が成功。新Runtime coreとgate最初のcaseだけが保持後のpath prefix検査に失敗し、IPA未作成。続く9 gateは未実行として扱う。

製品不変の診断branch `cd4f5c0` / CI `47486353106` で、before16→after8・old不存在/keep存在・全remaining SHA一致・changed_keys空を確認。相対名の先頭だけがUUID末尾7文字になり、macOSの`/var`/`/private/var`差を単純dropしていたと確定。原artifact15918392355（402516B/SHA `20606d75297cc2a7a17d73eddd15b08360222237012c595b04e347928f3d8e66`）を全bytes/CRC照合した。TMPDIRだけの試行 `0fcb626` / CI `47486554671` はFoundationの保存先を変えず、未改善として保存する。

共有helperの末尾` t131Originals`だけをPOSIX realpathによる同一表記と明示領域内検査へ変更。既存lstat/SHA/read/assertは保持し、新helper先頭4126bytes、core fixture/checker/製品は不変。SHA `49fff714b1b09a5f1db7d72f6dc4e8f5afab461e9071155ea22ea8a3742a7c02`。元のdefault一時領域・同case・同assertの診断 `969632b` / CI `47487043171` でPASSと全8SHA一致/prefix正常を確認。artifact15917804953（405176B/SHA `8231edfc5fd59c4f0dafa0cde2e3478e7ffa8e1afb77f417b9db3c2ac91c42f0`）。正式138件/IPAは次工程。

独立delivery差分レビューは、元Redの全helper/mainを元Gitへ、新Green全helper/mainを新CODEへ結び、c479→49fffの厳密な末尾関数literal置換と先頭完全一致だけを許すことを確認した。両Redの意味assertや他source照合を弱めていない。元readerは別保存し、CODE/CI差替え前のartifact gateは未実行。

再開時の起動経路監査で別P1を確認。実upstream `/schema`は静的registryだけでRuntimeを初期化せず、初回cleanupのlease checkでRuntime生成→非同期scan→即handleとなり得る。現helperを一時directoryで実行し、scan中はcleanup→resolveがbusyでunconfirmed、旧handover/retention保存がある場合は起動中のrestart flagを返す2経路を再現。既存Runtime試験はscan readyを先に待つため対象外だった。読取専用prepareによる有界scan待機をclientの新規/UNKNOWN保守前と旧accepted128 status前へ追加する。製品native変更は不要。新反例のRed/Green・実Py3.9と正式SOURCE/IPAの確認は進行中。

CODE `8984d78` / CI `47487497248/#6` はhost11/実Py3.9の44、新Spool37＋Runtime1/10＋旧73/17＝138とIPA build5006が成功。cold起動P1が残るため、この版は公開しない。後続のclient差分は厳密なprepare falseのみの追加許可、真正認証済み-32094の待機、ready待ちと保守で300秒を共有する変更に限定した。cleanup再送・通知許可要求・native変更はない。

startup新反例を含む36methodは旧製品でfailures24/errors0の意味Red→修正後host/実CPython3.9で36 Green。旧44＋追加8＝52の関連一式も実3.9で成功し、追加のsleep非負clampは関連3件で確認した。旧method/assert削除0。独立差分・selectorレビューの残P0/P1なし。client SHA `08e793939a8566af5b02f049456dde92c8e4694e76c950d476ddd14462d22e9d`、tests SHA `188cc65ed2d10e2227aee5096434119360c151409938c2f5954dbc93fbdf99ab`、閉selector52/SOURCE65は保持。最終CODEの正式CI/全artifact照合/実機は後続へ分ける。

CODE `8de233f` / CI #7は実Py3.9のstartup fixtureで停止。手動作成した2個所のbase directoryが既定umaskに依存し、runnerの022では0755となって製品の0700必須guardに拒否された。umask022・実Py3.9で36methodのfailures4/errors1を再現し、fixtureのmkdirへmode0700を明示した。製品・private guard・既存assert・selectorは不変で、この失敗を製品の意味Redに数えない。修正後は同umask022の実Py3.9で関連52件が全成功、独立差分レビューP0/P1なし。新tests SHA `bb3146d4a51ac24867463e52217057736ff735fd8c67d09bd9bdc51c5f3c0516`、client SHAは上記から不変。正式CI再実行と実機受入は後続で確認する。


## 最終正式CIと配布照合（2026-12-05）

CODE `f61c34d453788a9bef51db905de7935fcc596df6` / CI `47489735278/#8` はhost11・実CPython3.9の52、新Spool37＋Runtime core1/gates10＋旧Spool73/Runtime17＝138をskipなしで通過し、IPA build5008を作成した。CI7 `47489186893/#7` は新journal fixtureのprivate directoryがumask022で0700にならず停止した。新fixture二箇所だけ0700を明示し、製品・権限guard・assert・選択scopeを維持した。先行CI6の成功build5006はcold起動P1が残るため配布しない。

独立した読取専用readerで、元CIのrun/jobs/artifact JSONと三つの原ZIP全bytes/digest/CRC、完全CODE source 1371 Git blob/mode、native37の3変更34保持、元Red二件の全compiled input、HOST source inventory216/marker818、実IPA/profile3/response file/実compiler入力、全9Mach-Oを照合した。実行scopeはhost11/Py3.9の52/全source65/native138へ固定し、world集合は追加しない。五項目証跡SHA `23ba97c7e3f4bf5015f5e1520046408fb343c5123d117c055e1f2724e083a579`。reader自身はcompiler・製品test・network・IPAを実行していない。

元Redは元Gitのhelper/main/fixtureへ、Greenは最終CODEの各全bytesへ別々に結合した。metadata Redの未使用campaign helper移動と、originals helperの末尾関数c479→49fffだけを、whole SHA・変更外全bytes・厳密literal再構成で限定許可した。元の意味assert、全compiler入力照合、native保持検査を弱めていない。

公式SOURCEの直接親・文書限定差分・完全Git blob/mode/CRC、publisherと匿名固定assetの照合は後工程とし、公開後のmainへ追記する。SOURCE内へ自身のcommit/SHAを埋め込まない。

iSHの直接取得手順は、build4003で実際にdownload/extract/引数を確認したurllib方式から作成した。固定Releaseのsource全SHAを確認して新しい専用directoryへ展開し、既存directoryがあれば変更せず停止する。pairingと原本spoolはHOMEにあり、既存runtime/ZIPを移動・削除しない。最終コマンドの実source取得と起動引数確認は配布SHA確定後に行い、実iSH/端末の起動成功とは区別する。

実機の通常1-1からの商品到達・RS/次回、今回保持と次回の過去整理、所要時間は未受入。ソフトウェア合格や固定公開を端末での改善完了として扱わない。

TEST131固定公開確認（2026-12-05）: CODEf61c34dから文書4件だけの直接子SOURCE `d1e0ea38eb59c1c310021190c32e3be029df8163`。公式完全source11,427,826B/SHA `e6e7e58ed590ca92a3f311d8349259fbacb75f5d1c1a449b9da6063eb5464098`、1371 Git blob/mode/CRC一致（source proof SHA `a2f70fcff2de874b00e7efdddc24c45c1a406e8c2e300c0dac83cc169cac2543`）。publisher47492008262のubuntu1jobが元artifact15919899213を再ビルドせずrelease470103367/tagtest126-build5008へ保存した。IPA18,933,468B/SHA `ad3b4b91230ebd16f2af6ed2aaba30f1615b57173f73b3b9cb6336b812a8b2d1`。固定3assetを匿名全GET200・原本全bytes/size/GitHub digest・両ZIP CRC・lightweight tag→SOURCEまで照合（public proof SHA `1616f33bf744e4269f52dc5a1806664eccdebf2bd498201c585b2c941e358fba`）。公開後asset/tagを更新しない。実機の商品到達・RS/次回・整理時間・再発数は未受入。

公式SOURCEの実ZIP bytesを使い、READMEの固定SHA表方式と手渡し用literalSHA方式の両方で、取得読取を差し替えた展開・entry/cwd/argv照合と既存directory衝突拒否の計4経路を確認した。tty/execは実行直前で捕捉し、外部通信・端末RPC・ゲーム開始0。実iSH/端末での起動受入ではない（bootstrap receipt SHA `a7ae32077261867dfd4526b49a2c565e6499985d057c0d0066ce620d39868ec6`）。初回は直接HTTPS取得、次回は保存したsourceで起動し、mountのフォルダ選択を必要としない。
