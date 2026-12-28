# 作業ごとのコンテキスト

最初は [AGENTS](../AGENTS.md)・[状態](status.md)・本索引を読む。合計16KiB以内を維持する。機能を変える前に [要件正本](requirements/necrogold.md)、[開発フロー](development-flow.md)、[制御契約](contracts/native-control.md) の該当節を読む。大きいファイルは `rg -n` で関数を探して周辺だけを読む。

| 作業 | コード・入口 | 試験・資料 |
| --- | --- | --- |
| 受領した記録の保管・読み方 | `tools/device_data.py add`、`tools/device_report.py`、`tools/replay_trace.py explain`・`corpus`・`decisions`・`timeline` | [記録の観点と読み方](logging.md) |
| 過去の対策・再発の照合 | [系統別索引](fix-families.md)→[修正記録表](fix-records.md) | 過去の対策を改善完了と扱わない |
| 入力・期限・再計画・移動の確認 | `patches/loopctrl/ngg2/NG2Controller.c` の `impl_observe_at`・`impl_tick`・`reserve`・`impl_begin`・`impl_complete`・`resolve_move` | `tests/test_rule_input.py`・`test_rule_walk.py`・`test_rule_first_view.py`・`test_rule_pause.py` |
| 拍 | `patches/loopctrl/ngg2/NG2Beat.c` | `tests/test_native_beat.py` |
| 道・動きの読み | `patches/loopctrl/ngg2/NG2Navigation.c` の `ng2_choose`・`ng2_motion`・`ng2_passage_candidates` | `tests/test_rule_route.py`・`test_rule_motion.py`、[動画観察](video-2-analysis.md) |
| 画像の読み | `patches/loopctrl/ngg2/NG2Perception.c`・`NG2ShopPriceGeometry.h` | `tests/test_native_perception.py`・`test_rule_picture.py`・`tools/real_corpus.py` |
| 商品と指輪の判定 | `patches/loopctrl/ngg2/NG2Ring.c`・`tools/ring_native/`、Controllerの `cycle_*` | `tests/test_rule_goods.py`・`test_rule_price.py`・`tools/goods_corpus.py` |
| 割れ目 | `NG2Ring.c` の `ng2_crack_scan_rgba`、Controllerの `crack_leave` | `tests/test_rule_crack.py`・`tools/crack_corpus.py` |
| 取得・画像変換 | `patches/loopctrl/ngg2/NG2Raster.swift`・`NG2CaptureBridge.m` | `tests/test_native_raster.py` |
| 並行処理・前面・取消・触る処理 | `patches/loopctrl/ngg2/NG2Runtime.swift`・`NG2Ticket.swift` | `patches/loopctrl/check_ngg2.py`・`ngg2_runtime_tests.swift` |
| 保存・受領・掃除 | `patches/loopctrl/ngg2/NG2CycleSpool.swift`・`NG2CycleExport.swift` | `patches/loopctrl/check_spool.py`・`check_stored_runs.py`・`check_retention_spool131.py`・`check_handover_spool128.py` |
| アプリの画面とループ | `patches/loopctrl/ngg2/NG2Loop*.swift` | `patches/loopctrl/check_loop165.py`・[Screens](../.github/workflows/screens.yml) |
| iSHの予備 | `run.sh`→`necroprobe/field_session.py`、`native_cycle.py`・`native_walk.py`・`protocol.py` | `tests/test_field_session.py`・`test_continuous_client*.py`、[保存128](contracts/storage-handover128.md)・[130](contracts/storage-handover130.md) |
| 基準・CI・配布 | `tools/regress.py`・`tests/baseline.json`・`tools/release.py`・`patches/loopctrl/apply_ngg2.py`・`verify_package.py` | [検証の入口](testing.md)、[CI](../.github/workflows/ci.yml)・[Swift](../.github/workflows/native.yml)・[配布](../.github/workflows/release.yml) |

[実機台帳](device-tests/README.md)・[計画](plans/)・[レビュー](reviews/)・[整理前の原文](archive/context-pre-refactor/README.md)は履歴。必要な版の節だけを読み、現在の決まりとして採用しない。
