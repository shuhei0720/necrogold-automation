# 作業ごとのコンテキスト

最初は [AGENTS](../AGENTS.md)・[状態](status.md)・本索引を読む。合計16KiB以内を維持する。現行版・配布物・結果の正本はstatus。

機能を変える前に [要件正本](requirements/necrogold.md)、[開発フロー](development-flow.md)、[制御契約](contracts/native-control.md) の該当節を読む。TEST072の探索/level切替は[限定契約](contracts/passage-approach.md)も参照。下の表で関数と試験を選び、`rg -n` で周辺を読む。大きいファイルの一括読みを影響確認の代わりにしない。

| 作業 | コード・入口 | 試験・資料 |
| --- | --- | --- |
| 一般化優先の開発・特例の整理 | [開発フロー](development-flow.md) の一般化優先の節、[修正記録表](fix-records.md) の同系統 | `tools/real_corpus.py`・`goods_corpus.py`（全受領実画像の回帰。生画像はGit外）・`tests/data/real_corpus_labels.json` |
| 過去の実機修正（TEST093〜141） | 各 `docs/plans/test*.md`、[実機台帳](device-tests/README.md) の該当見出し | 同じ系統の対策を修正記録表で集めてから読む |
| 現在の不具合・今回の計画 | statusの結果と計画リンク | [検証の区分](testing.md)、該当する受領記録 |
| 受領した記録の保管・読み方 | `tools/device_data.py add`（非公開の保管先）、[記録の観点と読み方](logging.md) | `tools/device_report.py`、`tools/replay_trace.py explain`・`corpus`・`decisions`・`timeline` |
| 修正前の過去対策・再発照合 | [系統別索引](fix-families.md)で同じ系統を集め、[修正記録表](fix-records.md)で読む | 過去の対策を改善完了と扱わない |
| 入力予約・初歩・再予約・motion | `patches/loopctrl/ngg2/NG2Controller.c` の `reserve`、`ng2_controller_observe_at/tick/begin/complete`、`resolve_move`、`reference_*` | 版ごとの `tests/test_native_*NNN.py`（`rg -l 'ng2_controller_(observe_at|tick|begin|complete)' tests` で選ぶ）、旧回帰は`test_native_controller.py`・`test_native_recovery.py`、[制御契約](contracts/native-control.md) |
| 拍の取得・追跡 | `patches/loopctrl/ngg2/NG2Beat.c` のfit/track、Controllerのmodel検査 | `tests/test_native_beat.py`、`testInitialSlotPreparationPublic` |
| 地形・移動・入口・商品 | `patches/loopctrl/ngg2/NG2Navigation.c`、`NG2Perception.c`、`NG2Core.h` | 版ごとの `tests/test_native_*NNN.py`（`rg -l '<変える関数>' tests` で選ぶ）、`test_native_navigation.py`・`test_native_perception.py`、必要時だけ[動画観察](video-2-analysis.md) |
| 取得・画像変換 | `patches/loopctrl/ngg2/NG2Raster.swift`、`NG2CaptureBridge.m`、Perceptionのorientation処理 | `tests/test_native_raster.py`、`patches/loopctrl/ngg2_raster_tests.swift` |
| 並行処理・前面・取消・drain | `patches/loopctrl/ngg2/NG2Runtime.swift`、`NG2Ticket.swift` | `patches/loopctrl/ngg2_runtime_tests.swift` の対応する公開fixture、`check_ngg2.py` の該当mutation |
| 診断・旧journal・結果回収 | `necroprobe/native_walk.py` の `_report`、`_load`、`_collect_paged`、`run_session`、Runtimeのcache/priorityCaptureIDs/selectedExportFrames/results | `tests/test_native_compat070.py`・`tests/test_native_release070.py`・`tests/test_native_collection069.py`・`tests/test_native_publication069.py`（`necroprobe/test069.py`のlocal spool/ZIP公開）・`tests/test_native_collection068.py`、`tests/test_native_results.py`、`test_native_motion_references.py`、`test_native_recovery_results.py`、`test_native_paged_results.py`、`test_native_export_batch.py` |
| 接続・起動・暗号HTTP | `necroprobe/native_walk.py` のpreflightとstart、`protocol.py` | `tests/test_json075.py`・`tests/test_native_connect.py`、`test_http_diagnostics.py`、`test_protocol.py`、`test_http_and_cli.py` |
| 対象指輪の個別判定 | `necroprobe/target_assessment.py`・`ring_native.py`・`ring_early.py`・feature/engine manifest・TEST089 entry、test069の出版hook | [対象判定契約](contracts/target-assessment.md)、`tests/test_ring_*089.py`・`tests/test_target_assessment087.py`・[今回計画](plans/test089-native-ring.md) |
| 実機試験の手順・返却 | アプリの「開始」: `patches/loopctrl/ngg2/NG2Loop*`。予備: `run.sh`→`necroprobe/field_session.py`（周ごとに `test_126_retained.sh`） | `patches/loopctrl/check_loop165.py`・[Screens](../.github/workflows/screens.yml)、`tests/test_field_session.py`、[README](../README.md) |
| 実記録の評価 | `tools/evaluate_device_recording.py` のarchive/lineage/partial/milestone | `tests/test_device_recording.py`、[証明範囲](testing.md) |
| 全試験の基準・CI・配布 | `tools/regress.py`・`tests/baseline.json`、`tools/release.py`、`patches/loopctrl/check_perception_build.py`・`apply_ngg2.py`・`verify_package.py` | [開発フロー](development-flow.md)の毎回の流れ、[基準の監査](validation/test143-baseline-audit.md)・`tools/first_bad.py`、[CI](../.github/workflows/ci.yml)・[native](../.github/workflows/native.yml)・[配布](../.github/workflows/release.yml) |

Swiftの公開fixtureは `testContinuousRevalidationCallbacksPublic`、`testPagedResultsPublic`、`testTargetDriftRevalidationCallbacksPublic`、`testInitialSlotPreparationPublic`、`testOriginalMotionReferencePixelProof` / `testOriginalMotionReferenceCallbacksPublic` が手掛かり。fixtureを選ぶhelperの文字列置換・対象範囲も確認する。

[実機台帳](device-tests/README.md)は履歴。全文は通常の初期コンテキストに含めない。必要なTESTの該当節だけ読む。[整理前の原文](archive/context-pre-refactor/README.md)は過去の事実の照会用で、現在の指示にしない。旧Python制御は `necroprobe/shop_walk.py` と旧TESTを別途選ぶ。
