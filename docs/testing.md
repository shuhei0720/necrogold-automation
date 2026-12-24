# 検証の入口と証明範囲

配布版と実機結果の要点は[status](status.md)、件数/commitは[台帳](device-tests/README.md)と版ごとのreview、条件は[契約](contracts/native-control.md)、受入は[要件](requirements/necrogold.md)。

## 検証層

| 層 | 主な入口 | 確認するもの・限界 |
| --- | --- | --- |
| C/Pythonの単体・画像再生 | `tests/test_native_perception.py`、`test_native_navigation.py`、`test_native_beat.py`、`test_native_controller.py`、`test_native_raster.py` | 実Cの状態機械、画像/算術/境界/ABI。合成texture・clock・HUDは実機再生と別集計 |
| Swift公開結合・故障検出 | `patches/loopctrl/check_ngg2.py`、`ngg2_runtime_tests.swift`、`ngg2_runtime_fakes.swift` | production Runtime/C/Rasterを接続し、guardを壊すmutationが指定assertionで落ちること。UIKit/XCTest/daemonとゲーム応答はfake。今のworkflowは `check_ngg2.py` を実行しない（実行するSwiftの検査は `patches/loopctrl/mac-cases.json` の7本） |
| 暗号通信とclient回復 | `tests/test_native_*results*.py`、`test_native_connect.py`、`test_native_motion_references.py`、`test_protocol.py`、`test_http*.py` | 実暗号HTTP/認証、取消、閉schema、journal/回収。外側state/画像がfixtureならproducer接続も診断データ結合の証明に限る |
| Compiler・IPA | `patches/loopctrl/test_*.py`、`check_perception_build.py`、`check_ngg2_rpc.py`、`verify_package.py` | 実compile/profile/所有者callsite/封印/配布物の来歴。ゲームが入力を受けた証明ではない |
| 原トレースの時系列再生 | 下記の追加方針 | 実収録prefixと時刻・画像に対する退行。異なる操作への未来応答を録画から生成しない |
| 制御の再生トレース | `tools/replay_trace.py`、`tests/test_native_replay_trace142.py`、`tests/test_replay_trace_tool142.py` | TEST142以降のrunで、保存した内部状態から制御への全呼び出しを同順で与え、各観測後の状態・入力・戻り値を記録と比べる。同じ入力への同じCの応答の確認であり、ゲームの応答や別の操作列の合格は示さない |
| Macの実ゲーム | 下記の導入条件 | 正規ゲームを実際に起動して到達/開通/商品を独立確認。未導入・未実施 |
| iPhone実機E2E | [実ゲームE2E](device-tests/game-e2e.md)、[README](../README.md)の現在の版の手順 | 同じLoopCtrl/ゲーム/touch経路で実画面の移動・拍・商品・ポーズ・性能を確認。HTTP成功やACKだけを成功にしない |

## 必須実画像とCIの除外

local再生203paths。`tests/test_native_perception.py` の `required_profile_fixtures` と各manifestで件数/path/hashを検査し、未配置・不一致は失敗する。raw画像はGit外。

| Manifest | 環境変数 | path数 |
| --- | --- | --- |
| `tests/test043-fixtures.json` | `NECRO_TEST043_FIXTURE_ROOT` | 66 |
| `tests/test046-fixtures.json` | `NECRO_TEST046_FIXTURE_ROOT` | 8 |
| `tests/test047-fixtures.json` | `NECRO_TEST047_FIXTURE_ROOT` | 5 |
| `tests/test049-fixtures.json` | `NECRO_TEST049_FIXTURE_ROOT` | 8 |
| `tests/test050-fixtures.json` | `NECRO_TEST050_FIXTURE_ROOT` | 11 |
| `tests/test052-fixtures.json` | `NECRO_TEST052_FIXTURE_ROOT` | 9 |
| `tests/test053-fixtures.json` | `NECRO_TEST053_FIXTURE_ROOT` | 17 |
| `tests/test054-fixtures.json` | `NECRO_TEST054_FIXTURE_ROOT` | 17 |
| `tests/test055-fixtures.json` | `NECRO_TEST055_FIXTURE_ROOT` | 11 |
| `tests/test057-fixtures.json` | `NECRO_TEST057_FIXTURE_ROOT` | 18 |
| `tests/test058-fixtures.json` | `NECRO_TEST058_FIXTURE_ROOT` | 7 |
| `tests/test059-fixtures.json` | `NECRO_TEST059_FIXTURE_ROOT` | 12 |
| `tests/test060-fixtures.json` | `NECRO_TEST060_FIXTURE_ROOT` | 14 |

rootへ相対配置する。AI目視は暫定、商品未観測は陰性にしない。元ZIPもGit外へ置き、`NECRO_TEST055_RECORDING_ZIP=/private/test-054.zip`、`NECRO_TEST058_RECORDING_ZIP=/private/test-057.zip`、`NECRO_TEST059_RECORDING_ZIP=/private/test-058.zip`、`NECRO_TEST060_RECORDING_ZIP=/private/test-059.zip` をexportする。SHA256は対応test/manifestに固定。

[CI](../.github/workflows/ci.yml) は全試験を毎回実行し、Git外の私有資料が要る試験は基準（`tests/baseline.json`）に不合格・skipの行として記録する（2026-12-13までの旧native workflowは私有資料31methodを名前の厳密照合で除外していた）。不合格の行は基準の `kind`（私有資料が要る・凍結した過去の状態の固定・後の計画が置き換えた・混在）と `note` に理由を書く（[基準の監査](validation/test143-baseline-audit.md)）。原記録は057未完了、058商品未達、059複数runであり、整合性と到達を分ける。未収録操作の未来画像は使わない。local・CI除外・旧skipは別集計。既知調整画像/同run隣接画像は未見評価に数えない。

## TEST058の独立合成商店world

`ngg2_shop_world_tests.swift` は実gestureから独立地形/位置で画像を描き、report/Decisionをoracleにしない。520ms周期・150ms先行±10ms受付・同拍重複拒否は合成。

[16ケース](tests/test058-world-cases.md) は四方向×閉じた木/鉄扉の正常8例（方向入力4/変位3）、四方向の迂回掘削4例（7/5）、PF（遠いPARTIAL→VISIBLE）、PA（隣接PARTIAL保護停止）、CA（未送信取消）、UN（消費済みUNKNOWN・無再送）。開通/掘削だけでは変位せず、商品確認後は追加方向入力0・PAUSE1。CA/UNはPAUSE0で別検証する。production C/Runtimeの合成結合であり、実ゲームの受付・成功率・iPhone受入を証明しない。

## TEST061の対象選択

nativeは、`release/request.json` を変えたpushで動く[release workflow](../.github/workflows/release.yml)が確かめる。Swiftの7 checkerとmac-casesは[native workflow](../.github/workflows/native.yml)（release workflowが呼ぶ。Swiftの試験を足したときは手動でも動かせる）、実compiler・IPA・sealはmacOSの `build` のjob（`publish: false` の試し運転でも同じ手順。2026-12-13までの `loopctrl-geometry.yml` と版ごとのランナーは整理で削除）。実機ログに直結する変更は、先に手元で変更部の単体・関連回帰（`tools/regress.py`）を通す。未変更Runtime故障/worldを通常反復の前提にしない。私有画像の要る試験は基準の行として扱い、localと別集計。

`test_native_recovery_world.py` は独立地形の四方向×木鉄扉8例、LEFT→UPの曲がり、画像処理遅延だけの例を検査する。取得24/復号60/解析16ms・周期105ms・ACK295msは合成。移動途中35pxではUNKNOWN、36pxの確認後に再同期し、開扉→進入→商品/PAUSEまで通す。拍の空きも記録し毎拍成功と呼ばない。

旧`test_native_goal_world.py`の[160経路](tests/test060-world-cases.md)はCIの全試験に含まれ（160経路を通す1本は、後の版で前提が変わった行があり、`tests/baseline.json` に「合格しない・置き換え済み」と理由つきで記録している）、Runtime既存59故障（`check_ngg2.py`）は削除せず残す（今のworkflowは実行しない）。原060の未収録画像やゲーム応答の再現ではない。実施結果は版ごとのreviewへ記録する。

## 代表コマンド

Python/Pillow/C compilerとfixture rootsを準備し、[context](context.md)から対象を絞る。


Client・実HTTP・回復:

```sh
PYTHONPATH=tests python3 -m unittest test_protocol test_http_and_cli test_http_diagnostics test_native_walk test_native_connect test_native_results test_native_paged_results test_native_export_batch test_native_motion_references test_native_recovery_results -v
```

Patch・compile/package監査:

```sh
python3 -m unittest discover -s patches/loopctrl -p 'test_*.py' -v
```

Swiftの試験は[native workflow](../.github/workflows/native.yml)、実compiler/IPAは[release workflow](../.github/workflows/release.yml)のmacOSの `build` のjob、暗号clientを含むPythonの全試験は[CI](../.github/workflows/ci.yml)。単独成功は全工程完了ではない。

## 原トレース再生方針

`tools/evaluate_device_recording.py` は単一runの元ZIPから整合性・商品可視/ポーズ・実C部分評価・欠落を別に返す。複数run/余分なファイルは評価不能。CLIはpass0/fail1/不正・unknown2。TEST054の既知未到達はexit1。評価器のGreenは実機失敗を成功へ変えない。

TEST142より前のrunでは完全Controller再生はできない。原PNG/HUD・取得/処理時刻・prefix/inflight・ACK begin/endを同runで保持し、実Cの部分評価へ渡す。理想clock/合成HUDへ置換せず、途中停止も評価する。

TEST142の配布物以降は、terminal recordの `controller.trace`（[計画](plans/test142-replay-trace.md)）から `replay_trace.py timeline|replay` で時系列の表示と制御全体の再生ができる。TEST143の配布物以降は `replay_trace.py decisions` で、各面の判断の画面（[記録の観点と読み方](logging.md)）を一覧・画像にできる。再生は製品と同じCを手元でcompileして行い、最初の不一致を報告する。arm64とx86-64の浮動小数点の一致は再生そのもので確かめ、未確認のうちは不一致を原因の証明に使わない。トレースが省略された（`omitted`）runは従来の部分評価に戻る。

入力prefixが収録と異なれば先は評価不能。欠落画像・export省略・未知入力を明示し、未収録after frameを流用しない。原トレースは既知の退行検出であり、新操作列への応答や未知配置の合格を示さない。

## Mac実ゲームの導入条件

[自己窓CI42545599822](https://github.com/shuhei0720/necrogold-automation/actions/runs/42545599822) は外部取得PNGの赤→青とキー押下/解放を実測。正規ゲーム導入/認証/起動・adapterは未成立で、実ゲーム試験は未実施。

導入後は正規日本版/固定viewportでproduction CへGUI capture/inputを接続。独立の移動/商品oracleと配置別の時刻/画像/拍/全成否を保存し、fake値で成功にしない。

Mac/GUI成功をiPhone受入にしない。touch/取得/実性能はiPhoneで確認し、通常運用をPC必須へ変えない。
