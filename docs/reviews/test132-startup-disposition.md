# TEST132 起動確認の停止

更新: 2026-12-07（日本時間）。最終CODE `afd5d62ff1d1c672c18684ca2ef950dce3432a7b` / 正式CI `47782037416/#10` / build5010。[計画](../plans/test132-startup-disposition.md)。正式結果 host11・実Python3.9の52・native148成功、実IPA・source/native37/profile3/全9Mach-O照合 原CI IPA・CODE全1373file・native37・実compiler/profile3・全9Mach-O照合済み。SOURCE `CODEの文書4件のみの直接子` と固定公開・匿名取得 固定Releaseへ配布し、公開後の照合を最新statusへ記録 は未確定。実機のaccepted128件の停止条件と改善は未確認。

## 実機で確認した事実

最初のdeadline画面は再起動前だった。その後、利用者がLoopCtrlを完全終了・再起動した16:41にも `retention_deadline` を再観測し、16:52の読取専用prepare一回照会は `rpc_error -32094`。通信不能ではなくnativeの先行storage/retired guardが照会を遮断していた。実機でcached scanがpendingかfailedか、この照会だけでは判別できなかった。

17:08の同operation statusはrunning/commit/none、restart_required true、retired_runs128、preserved_unpublished/unknown0。accepted journalの存在は確認できたが、statusは受付時の保存値で、execute中のreclaimへの遷移はjournalへ書き戻されない。実削除128件や現在の停止位置を意味しない。約5GB/12,885filesは静的な件数・サイズ上限内であり、失敗したguard/errnoは未取得。推測の破棄・上限拡張・検証緩和を対策に加えない。

## 旧5008での意味Redと二つの修正

専用driver `3107bad715aba4706b4bba9aa15e76ce832fc357`、実Mac CI `47776064221/#1`、baselineは公開CODE `f61c34d453788a9bef51db905de7935fcc596df6`、upstreamは固定6e25。製品nativeを変更せず、全37sourceと実compiler入力へ結合した。

- Spool: 実producerの公開済みcontinuousと空RecoveryExports rootで画像本文readを拒否すると、旧起動scanはRAWを読もうとして失敗。唯一のFAILは `retention131_startup_published_continuous_metadata_only`、child exit1、compile成功。修正は起動専用入口から既存RetentionStoreの厳密なACK/session/manifest/recovery_sourceのmetadata照合を呼び、quota復元・画像本文・full snapshotを要求しない。個別不明はpending、namespace異常はfailedとして保持する。
- Runtime: 既存producerのaccepted journalに実reconcile失敗を注入すると、旧版はcached failedを返さずRPC-32094。唯一のFAILは `retention131_startup_failed_prepare_returns_cached_failed`、child exit1、compile成功。修正は認証済み・正しい形の明示false prepareだけにcached scan状態を返す。新しいscan/reconcileを照会から起こさず、通常reader/start/cleanupの排他を維持する。

原artifact16040358282は1,638,257B/SHA `9dbd94e62761c98e8d2786403194237dcbce61b1190cb376d2c82609dec1e309`。全ZIP CRC・94filesのbytes/SHA、37native、Apple Swift6.3.3実compile、両fixture/checkerと固定source、precondition/唯一FAILを照合した。qualified Red receipt SHA `b7131c41e55099d92fa69e749b0d21063fb2ecde1f4d3845b507d629ab533748`。compile/環境失敗を意味Redに数えない。

scan失敗時はio/invalid/limitと固定ソース条件を、ASCII/64byte制約内で既存reasonへ保存する。例えば `recovery_scan_failed_io_retention_plan` の形式だが、この例が今回の実機原因と判明したわけではない。未知・不適合値は従来の `recovery_scan_failed` へ戻す。clientは検証済みreasonを表示して、従来の `retention_recovery_scan_failed` で停止する。理由表示の新assertは旧clientでfail1/errors0→修正後の関連protocol17件がhostでGreen。実Py3.9は正式CIで別確認する。

## 未配布CI9の回帰と入口の分離

CODE `4fe5efb` / CI `47779609269/#9` はhost11・実Py3.9の52、新Spool43/core1/gate14が成功した。旧Spool73とRuntime17は共通fixtureの `handover128_fixture_all_physical_sources_have_durable_publication` で停止し、IPA未作成・未配布。

起動用の厳密判定を旧publication API全体へ適用したため、full-custodyの診断publicationを使う旧fixture前提へ影響した。旧fixture/assertを変更せず、旧public/private blockをf61の完全一致2680bytes（SHA `e939e797461f03b42a79c9ecf319e108813f405c1e3c9ba999a0ab6d5af08d35`）へ、旧HOST wrapperも完全一致へ戻した。metadata判定は新startup入口だけへ限定し、Runtimeの実起動scanと新HOST bridgeが呼ぶ。明示recover/export・旧publication・削除前検証は旧境界を保持する。

新Spool試験はGreen専用defineで同じ新startup入口を検査し、immutable Redは旧入口を選ぶ。期待値・caseID・assertは変更せず、両者の実main/compile defineをそれぞれのCODEへ結合する。元Runtime core fixture bytesも保持し、Green生成mainの初期要求とgateのreader要求だけ、通常readerで実scanを開始する形へ選択する。限定独立レビューはP0/P1/P2指摘なし。

## accepted処理の規模診断

別の実Mac CI `47781128729`、driver `ba99802b09e7bcfe52e9f45fda0540bac6a0156a` はimmutable5008全37sourceを使った。real producerで128件/12,885files、RAW189,923,328B・計195,299,187Bを作り、accepted cleanupの257回目unlink後にprocessを終了。新processで同じjournalと残12,628filesをreconcileし、2.818秒で全予定scopeの完了を確認した。RAW/PNG本文readは0、失敗guardは再現せず、fsync数は未計測。

artifact16043150102は1,150,699B/SHA `bf98106a9e603150d74cbbe6bbb1e299e40821b39bb1f7ec38aa8c856dc8081e`。独立照合で45artifact files、28compiler inputs、37native sourceを確認。RAWはartifactへ含めない。これは意味Redでも、iPhoneの約5GB・APFS負荷・実停止状態の再現でもない。Macの秒数を端末速度や実機改善へ置き換えない。

## 正式検証・配布・実機受入

CODE `afd5d62ff1d1c672c18684ca2ef950dce3432a7b` / CI `47782037416/#10`、build5010。対象はhost11、実Py3.9の52、Spool43/core1/gate14/旧73/17のnative148。正式結果 host11・実Python3.9の52・native148成功。実IPA・全CODE/native37の2変更35保持・実compiler/profile3/全9Mach-O・完全sourceの照合 原CI IPA・CODE全1373file・native37・実compiler/profile3・全9Mach-O照合済み。C/Core・Ring・R12・初回RS/入力/商品判定のbytesを保持する。SOURCE `CODEの文書4件のみの直接子` はこのCODEから文書4件だけを更新する直接子として配布する。固定Release `test126-build5010` と元IPA/source/SHA表の匿名全GET/全bytes/SHA/CRC/tag照合 固定Releaseへ配布し、公開後の照合を最新statusへ記録。

両方更新→LoopCtrl完全終了→再起動→Start Serverの後、READMEの固定Release直接取得コマンドで新しい `~/necro-test132-build5010/` を使う。入口は `test_126_retained.sh` のまま。通常1-1ポーズから初回RS→金壁/通路→商店→全商品→RS/次回を確認し、今回の `runtime/test-126-*.zip` をすべて返却する。開始前に停止した場合は具体的reasonを受領してaccepted128件の条件を絞る。現在・未回収・未知とZIP/控えを保持し、起動・整理・商品到達・速度・再発数は実機未受入として残す。

原CI3 ZIPの全bytes/SHA/CRCと完全CODE全1373 Git blob/mode、native37、実compiler/profile3、全9Mach-O、独立HOST marker走査、元二つの意味Redを再照合した。CODE証跡SHA `b151c43dd16b254fce2347b4fb47cab26ea9861c47137867db29fa743705070a`。HOST走査はsource由来のmarkerと実compiler入力による隔離確認で、任意コードの意味的な不在証明ではない。PBX原bytes/SHAと保存modelは結合し、独立PBX→model再変換を行わないP2を明示して維持する。 Pythonだけの一般名read_responseはRust依存の共有識別子と衝突し、全候補contextを保存して非固有として扱うP2を残す。Rust sourceの意味的な不在証明は対象外で、Swift/Cの実入力・macro隔離は別に全照合する。

固定公開確認（2026-12-07）: SOURCE `5ed9f5b43fb22e49762f95c59fbea4a4805ca3b6` はCODEの文書4件だけの直接子。全1373 Git blob/mode/ZIP CRCを照合。release472047128/tagtest126-build5010、publisher47788372158は元artifact16043832296を再ビルドせず配布した。IPA18940776B/SHA `f520e26fe798019ccfade57d5a289a3198d30582c19bc67b023787c20b856aec`、source11445507B/SHA `c45e09b07997d47d8897138cb2cdc056332a5c8a46cc7f825232f1cc8adec9a2`。固定3assetを匿名全GET200・原本全bytes/SHA/size・GitHub digest・両ZIP CRC・tag→SOURCEまで照合（public proof SHA `36db7ea9962d882e410f93849173d7d545275bee78702e5b33fc810ca688bc2d`）。公開後asset/tagを更新しない。実機の整理完了・商品到達・RS/次回・速度は未受入。
