# TEST143 基盤整理: リポジトリ・開発フロー・記録・実機手順

2026-12-12（日本時間）。ユーザー指示は次の3件と、その後の追加1件。

1. リポジトリの整理と最適化（`main` へのプッシュ可）
2. 今後の開発フローの最適化
3. 実機テストの結果を最大限に活かせるよう、ログの強化の観点の再確認と最適化
4. 追加: 実機試験の依頼は全部終わってから。実機試験・ログ・開発フローの見直しを取り込んだ状態で次の実機試験をする

大きな構造変更なので8項目で書き、設計・網羅・安全の独立レビューを受ける。

## 1. 概要

制御と画像判定の挙動は変えない。TEST143の停止2件の修正（[計画](test143-device-stops.md)、CODE 1accf53）は実装・レビュー済みで、旧CIのrun #26（ビルド確認だけ、公開しない）で合格している。今回はその上に次を載せ、1つの版として配布する。

- 過去の版ごとの足場（旧起動スクリプト・旧workflow・旧CI照合・到達しない入口）を消し、`main` を幹にする。
- 全試験を1コマンドで基準と比べる。CIは全試験を分割して走らせ、ホスト試験・ビルド・公開を1つのworkflowで行う。手書きの一覧と使い捨ての公開workflowをなくす。
- 記録の観点を表にして不足を埋める。端末側は「どのビルドで動いたか」と端末の状態を各runの最初の記録に入れる。開発側は受領ZIPの要約・全トレースの再生・停止した呼び出しの実行行の表示を道具にする。
- iSHは1コマンドで周を重ね、周・回の番号と人が見た場面を記録し、返すファイルを1フォルダにまとめる。中の試験プログラムは変えない。

## 2. 背景（2026-12-12時点の実測）

| 項目 | 現状 |
| --- | --- |
| 幹 | `main` は2026-11-05で止まり現在の先頭の570コミット前（祖先）。開発は `work/test131-log-retention`。`main` で動くworkflowはない |
| ブランチ | リモート58本。先頭に含まれるもの11本、含まれないもの47本（使い捨ての公開workflow 17本、macOSでの再現・確認用の試験台28本、2026-11-09のMac計測1本、別セッションの試験の修正1本） |
| ファイル | 追跡1409。直下に `test_010.sh`〜`test_126*.sh` など約120、`patches/loopctrl/` に版ごとの `run_testNNN_host.py` 71・`test_device_ciNNN.py` 49、workflow 11 |
| 配布の手作業 | `run_test131_host.py` の一覧7種（変更ファイル・新規ファイル・前版との差・選ぶ試験メソッド・Macのcase名）とworkflowの `paths:` を毎回手で更新。公開は版ごとに使い捨てのworkflowを生成して別ブランチへpush（生成スクリプトはリポジトリの外） |
| 試験 | モジュール410。CIは約70を手で選んで実行。全体を走らせると約80モジュールに不合格があり、意図した置き換えか退行かは未確認。`tests.test_native_goods113` は実際のPython 3.9で異常終了する（修正は未取り込みのブランチにある） |
| 所要時間 | 旧CIはホスト16分→ビルド20分の直列（合計約36分）。全試験は4コアで約14分 |
| 記録 | トレースは実機2回とも全部残り再生が一致。時刻は全呼び出しにあり速度は後から計算できる。無いもの: どのIPAビルドで動いたか、端末の状態（発熱・省電力・iOS・機種）、人が見た場面（文章で受領）、成功した回のトレース（返却は最後の回だけ） |
| 返却 | TEST139〜143で21回分に31個のZIP。周ごとに回のZIPとまとめZIPの2個で、まとめZIPは回のZIPを重複して含む |

## 3. 詳細設計

### 3.1 幹とブランチ

- `main` を現在の先頭へfast-forwardし、以後の幹にする。作業は短命のブランチか `main` で行う。保存先の記述（AGENTSの `work/p1-capture-probe`）を `main` に改める。
- 整理の直前のコミットにタグ `archive/before-cleanup-2026-12-12` を付ける。消したファイルはここから取り出せる。（2026-12-13: この作業環境からはタグのpushが拒否されたため、整理の直前のコミット `132889d` で代えた。ブランチの履歴から取り出せる。詳細は[整理の記録](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/test143-cleanup.md)）
- 先頭に含まれるブランチ11本（`main` と作業中の1本を除く9本）は消す。含まれない47本は、先端のコミットと要旨を 整理の記録（`docs/validation/test143-cleanup.md`、整理のコミットで作成）に書いてから消す。消す前に、47本それぞれの先端へタグ `archive/<ブランチ名>` を付けてpushする（ブランチを消してもコミットを取り出せるようにする。タグを作れない場合は、そのブランチは消さずに報告する）。うち `claude/tender-wozniak-gxl3mj` の試験の修正（`tests/test_native_goods113.py` の5行、assertの変更なし）は取り込む。他は公開済みReleaseを作り終えたworkflowと、結果を文書に記録済みの試験台で、製品へ未取り込みの変更はない。
- タグと公開済みReleaseには触れない。

### 3.2 過去の版の足場を消す

消すのは「過去の版を出すための足場」で、今の製品・今の試験から到達しないもの。対象は2026-12-13（日本時間）に確定した。

| 種類 | 消す | 残す |
| --- | --- | --- |
| 直下の起動スクリプト（120） | `test_010.sh`〜`test_125.sh`（116本）、`test_126_managed.sh`、`start_probe.sh`、`recover_087.sh`、`evidence_088.sh` | `run.sh`、`test_126.sh`、`test_126_retained.sh`（iSHの入口）、`diagnose_startup125.py`（iSHで使う診断。試験14本の対象） |
| workflow（11） | `ci.yml`・`docs.yml`・`release.yml` 以外の全部 | 新しい3本（3.4） |
| 旧CIのランナー（72）とそのデータ（4） | `patches/loopctrl/run_test*_host.py`（50）、`run_test*_python39.py`（21）、`tools/ci_host_local.py`、`patches/loopctrl/test111-fixture-exceptions.json`・`test112-…`・`test113-…`、`test116-spool-proof.json` | ビルドと検証の道具（`apply_patch.py`・`apply_ngg2.py`・`verify_package.py`・`check_*.py` 46本）とそのSwift試験・fixture |
| 到達しない入口（16） | `necroprobe/test070.py`〜`test085.py` | iSHの入口が読む37モジュールと、残る試験が読むモジュール |

旧Python制御（`shop_walk`・`gold_scan`・`native_scan` など）はiSHの入口からは読まれないが、nativeの試験110〜157本が比較の基準や画像の生成に使っているので残す。`legacy/r12/` 40ファイル・G1・native 37ファイルは変えない。workflowが実行しない `check_*.py` 40本（TEST131以降の旧CIも実行していなかった）は今回は触らない。

#### 試験の扱い

規則は1つ。**消える足場だけを対象にする試験は足場と一緒に消し、製品や残る道具も確かめている試験は、その部分を残す。** 旧CIの試験50モジュール（416本）は1本ずつ実行して開いたファイルを記録し（audit hook）、消えるファイルを開くか・残るファイルを開くかで分けた。`tests/` 側は消えるファイルを名指しする試験メソッドを読んで分けた。

モジュールごと消す（40）:

- `patches/loopctrl/test_device_ci.py`、`test_device_ci081.py`〜`087.py`、`090.py`〜`117.py`（36モジュール・202本。旧ランナーの選択・旧workflowの文面）。
- `patches/loopctrl/test_focused_ci.py`（10本。`loopctrl-geometry.yml` と `run_test061_host.py`）。
- `tests/test_log_retention131_source_ci.py`（6本）、`tests/test_handover130_source_ci.py`（5本）: 旧ランナーの範囲の照合。役割は `tools/release.py` の製品のdigestとsealの照合が持つ。
- `tests/test_managed_handover128.py`（9本）: 対象は `test_126_managed.sh` だけ（python3は代役）。

クラスを消して残りを残す（11モジュール。残すクラスの本文は変えない）:

- `test_device_ci118.py`〜`126.py`: `DeviceHostSelectionNNNTests` を消す（113本）。`DeviceImplementationCapabilityNNNTests`（53本）は `apply_ngg2.py`・`verify_package.py`・実物の `ngg2.patch` の試験なので残す。
- `test_device_ci127.py`: `StorageAdmissionSelection127Tests`（6本）を消し、`StorageAdmissionCapability127Tests`（6本）を残す。
- `test_device_ci128.py`: `StorageHandoverSelection128Tests`（6本）を消し、`StorageHandoverCapability128Tests`（6本）と `LegacyStorageCoupling128Tests`（2本）を残す。
- 消すクラスだけが使うモジュール直下の補助（`host_runner`・`python39_runner`・`job_source` など）と、使われなくなったimportも消す。`test_device_ci130.py`・`131.py`（各6本）は128・130を補助として読むだけで、変えない。

消える試験に入っていた製品の検査を移す（移した後に元を消す）:

| 検査 | 今ある場所 | 移す先 | 移し方 |
| --- | --- | --- | --- |
| legacy保存の保護（登録してからdispatch、保守中だけのtimer guard、読み取り専用の例外3つ） | `run_test128_host.py` の `legacy_storage_coupling`（関数。TEST130以降のランナーは呼んでいない） | `patches/loopctrl/source_checks.py`（新規。関数を1文字も変えずに置く） | `LegacyStorageCoupling128Tests` の `host_runner()` 2箇所を `module('source_checks')` に替える。assertは変えない |
| 生成した数値の塊がnativeの定数と同じ（`generate_closed105.py` × `closed_container_features105.json` × `NG2Ring.c`、開始と終了の印が各1回） | `test_device_ci105.py`〜`109.py` の `test_native_delta_baseline_and_preserved_source_helpers_are_closed` の途中 | `patches/loopctrl/test_generated_constants.py`（新規） | 109の該当行（生成器の読み込みから `assertIn(block,source,…)` まで）をそのまま1試験にする。移した後、`NG2Ring.c` の塊の数字を一時的に1つ変えて不合格になることを確かめ、戻す |
| iSHの入口113〜115の継承・要求capability・`--check` の版・`--recovery` の振り分け・読み取り専用の診断の範囲（`tap` を拒否） | `test_device_ci113.py`・`114.py`・`115.py` の入口の試験（各1本） | `tests/test_entry_inheritance113.py`（新規、iSH側の解釈系で走る） | 3本をそのまま写し、起動スクリプト（`test_113.sh` など）を読む文だけを外す。3.9で通らない場合は止めて報告する（弱めない） |

メソッドを消す（対象が直下の起動スクリプトだけ。24本）:

- `tests/test_client101.py`: `test_shell101_checks_own_module_and_rejects_conflicting_modes_before_start`
- `tests/test_continuous_client118.py`〜`125.py`（8本）: `test_shell_has_NNN_identity_and_rejects_conflicting_modes_before_device_use`
- `tests/test_native_connect.py`: `test_script_044_uses_current_revision_and_output`
- `tests/test_native_paged_results.py`: `test_052_script_keeps_its_original_version_and_output`、`test_053_script_…`
- `tests/test_native_publication069.py`: `test_launcher_delegates_completion_to_the_verified_local_publication_wrapper`
- `tests/test_native_results.py`: `test_045_script_requires_v3_and_uses_045_output`、`test_046_script_…`〜`test_050_script_keeps_its_original_version_and_output`（6本）
- `tests/test_native_walk.py`: `test_script_uses_native_entry_without_pillow_preflight`
- `tests/test_preflight.py`: `test_script_bad_version_stops_before_location_keeper_or_probe`、`test_script_argument_validation_still_happens_before_preflight`
- `tests/test_rpc_diagnostics.py`: `test_wrapper_rejects_overrides_before_python_keeper_or_network`、`test_wrapper_accepts_only_no_args_or_sole_python_crypto_at_preflight`

起動スクリプトを読む文だけを外す（残るモジュールへのassertは変えない。5本）:

- `tests/test_client100.py` `test_test100_entry_routes_own_spool_and_preserves_closed_test_number`: 末尾の `root=…` から `test_100.sh`/`test_099.sh` を実行して確かめる6行。
- `tests/test_native_motion_references.py` `test_client_055_revision_capability_and_output`: `test_055.sh` を読む末尾4行。
- `tests/test_native_recovery_results.py` `test_current_revision_requires_new_api_capability_and_test061_output`: `test_061.sh` を読む末尾4行。
- `tests/test_continuous_client126.py` `test_shell_has_126_identity_…`: `test_126.sh` が無いとき `test_125.sh` を使う2行（`test_126.sh` は残るので到達しない）。
- `tests/test_preflight.py` `test_script_preflight_never_imports_walking_rpc_or_native_modules`: `first_guard_command()` の代わりに `test_042.sh` の9行目と同じ命令 `[sys.executable, '-m', 'necroprobe.preflight', 'P1.5', 'shop-walk-v27']` を直接書き、`SCRIPT` と `first_guard_command` を消す。この試験は今の基準で不合格の行なので、外した後も同じ結果であること（FIXEDが出たら理由を記録してから基準を更新する）。

消える先へのMarkdownのリンクは7本（`docs/testing.md` 3、`docs/context.md` 1、`docs/rules/testing.md` 1、`docs/fix-records.md` 1、`patches/loopctrl/README.md` 1）。今の流れを説明している文は新しいworkflowへ書き直し、履歴の文はタグ `archive/before-cleanup-2026-12-12` のGitHub上のURLへ向ける。READMEの `test_126_managed.sh` は過去のReleaseの入口の説明なので文として残してよい。

#### 手順と確かめ方

1. 条件: 新しいCIの試し運転（`release.yml`、`publish: false`）で全試験とmacOSのビルドが成功していること。旧workflowが実行していたSwiftのcase 185件は `patches/loopctrl/mac-cases.json` の185件と集合として同じ（照合済み）。
2. 整理の直前のコミットにタグ `archive/before-cleanup-2026-12-12` を付けてpushする。（2026-12-13: この作業環境からはタグのpushが拒否されたため、整理の直前のコミット `132889d` で代えた。ブランチの履歴から取り出せる。詳細は[整理の記録](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/test143-cleanup.md)）
3. 検査を移す（上の表の3件）。この時点で全て合格のまま（元の試験も移した先も通る）。コミットする。
4. 一覧のとおりに消す・外す。コミットは種類ごとに分ける（直下のスクリプトとその試験／旧CIのランナー・データ・試験／workflow／入口16本）。
5. 変えた・足した試験モジュールを `python3 tools/regress.py <モジュール…>` で走らせる。出てよい行は、メソッドを消したモジュールの INVENTORY、消したモジュールの MISSING、新しい3モジュールの UNLISTED だけ。NEW・FIXEDが1行でも出たら、消したものを戻して原因を見る。問題が無ければ `--update-baseline` で記録する。
6. 残す試験の結果が同じこと: 残したクラス（capability 77本・legacy保護2本）と外しただけの5本が整理の前と同じく合格。
7. 製品のbytesが変わっていないこと: `git diff --stat archive/before-cleanup-2026-12-12 HEAD -- patches/loopctrl/ngg2 patches/loopctrl/ngg2.patch patches/loopctrl/ngg1.patch patches/loopctrl/source-manifest.json patches/loopctrl/ngg2-manifest.json legacy necroprobe run.sh test_126.sh test_126_retained.sh diagnose_startup125.py` に出るのが入口16本の削除だけ。`python3 tools/release.py product --since archive/before-cleanup-2026-12-12` に出るのが、上の表の削除222件と `patches/loopctrl/source_checks.py` の追加だけ。
8. `python3 tools/check_docs.py` が合格（切れたリンク0）。pushしてCIの `verdict` が成功。
9. 消した一覧・移した検査・残した理由・確かめた結果を整理の記録（`docs/validation/test143-cleanup.md`）に書く。

### 3.3 全試験の基準

- `tools/regress.py`（実装済み）: 全モジュールを別プロセスで並列実行し、`tests/baseline.json` と比べる。`tests/` はiSHと同じCPython 3.9.25、`patches/loopctrl/` は道具を動かすPythonで実行。基準は「飛ばす一覧」ではなく、全試験を毎回実行して、基準で合格のものが不合格（NEW）・不合格が合格（FIXED）・試験の増減（INVENTORY）・ファイルの増減（MISSING/UNLISTED）を報告する。試験を消す・skipするとINVENTORYに出る。
- 分割実行を足す: `--shard i/N`（名前順の巡回で分ける）と `--results-only DIR`、`--compare DIR…`（保存した結果をまとめて基準と比べる）。
- 基準で不合格の試験は、最初に不合格になったコミットを機械的に探して分類する（`tools/first_bad.py`）。分類は「凍結した過去の状態を固定する試験」「Git外の実機資料が必要」「後の一般規則が置き換えた（コミットと計画を示す）」「説明がつかない」。説明がつかないものは退行の疑いとして個別に調べ、結果を 監査の記録（`docs/validation/test143-baseline-audit.md`、監査の完了時に作成）と基準の `kind`・`note` に残す。基準に載せることを改善完了の扱いにしない。
- 手元の準備は `tools/dev_setup.sh`（実装済み）。版の固定（CPython 3.9.25・Pillow 11.3.0のSHA-256）はこの1ファイルだけに書き、CIも同じファイルを実行する。

### 3.4 CIと配布

**`ci.yml`**（`main`・`claude/**` へのpushとPR。文書だけの変更では動かない）

- `host`（ubuntu-latest、4分割）: `tools/dev_setup.sh` → `tools/regress.py --shard i/4 --results-only`。
- `verdict`: 4つの結果を集めて `tools/regress.py --compare --strict`。上流の固定コミットへG1・G2を当て、native 37ファイルがmanifestと一致することを確かめる（`tools/release.py verify-sources`）。文書のリンクと初期読込量を確かめる（`tools/check_docs.py`）。

**`release.yml`**（`release/request.json` を変えたpush、または手動）

- `ci.yml` を呼ぶ（`host`＋`verdict`）。並行して `build`（macos-26）: 現行のビルドjobの手順をそのまま移す（staged 37ファイルの照合、Swiftの保存・回収の試験5種、xcodegen、`make ipa UNSIGNED=1`、compiler profile 3の照合、`verify_package.py`、全Mach-Oの目録、`git archive` の完全ソース）。
- `publish`: `verdict` と `build` の両方が成功し、`main` で、宣言が公開を求めている（`publish: true`）ときだけ動く。同じrunの成果物を取り出して目録のSHA-256と照合し、タグ `testNNN-buildNNNN` を作り、下書きのprereleaseへ `LoopCtrl.ipa`・`source.zip`・`SHA256SUMS.txt` を上げ、digestを確かめてから公開する（現行の公開workflowの照合を移す）。`main` 以外では公開せず成果物だけ残す（試し運転）。

**`release/request.json`**（版の宣言。これを変えるコミットがビルドの合図）

```json
{"schema": "necrogold-release-request-v1", "test": 143, "build": 5027,
 "previous": {"tag": "test142-build5025", "commit": "f3935cc7…"},
 "product": "<製品のGit treeから計算したSHA-256>", "notes": "release/notes/test143.md"}
```

- 公開の意思は宣言の `publish` で分ける（レビューP0-2への対応、2026-12-13実装）。`prepare` は必ず `"publish": false` を書き、この宣言はどのブランチでも（`main` でも）ビルドと照合だけを行う試し運転になる。公開するのは `tools/release.py approve`（宣言と今の製品の一致を確かめて `true` にする）のコミットを `main` へpushしたときだけ。製品を変えて `prepare` し直すと `false` に戻る。`release.py publish` 自身も `publish` が真でなければ、どの遠隔呼び出しよりも前に拒否する。前版のReleaseが公開済みでなければ公開しない。READMEと `docs/status.md` を新しい版へ向ける検査（`check_docs.py`）は、公開を求める宣言にだけ適用する（試し運転の間、最初に読む文書は公開済みの版を指したままにする）。
- ビルド番号は宣言で決める（旧: 5000＋run番号）。5026は旧CIの未公開runが使ったので次は5027。完全ソースに宣言が入るので、iSH側が自分の版を知り、返却物に版を書ける。
- `product` は製品のパス（`patches/loopctrl/` の試験以外、`necroprobe/`、iSHの入口スクリプト、`legacy/`）のGit treeから計算する。`tools/release.py prepare` が計算して前版との差の一覧を表示し、宣言へ書く。CIは先頭のコミットから計算し直して一致を確かめる。宣言の後に製品を変えるとCIが止まる。
- `tools/release.py check` は、宣言の形式、前版のタグとコミットの一致、ビルド番号が前版より大きいこと、同じタグが別のコミットに無いことを確かめる。

**旧 `run_test131_host.py` の検査の行き先**

| 旧検査 | 新しい置き場 |
| --- | --- |
| 作業ツリーがCODEと一致・未追跡の製品ファイルなし | `release.yml` の各jobの最初（`tools/release.py verify-checkout`） |
| manifestとstaged 37ファイルのSHA-256・symlink拒否・追加ファイルの対応 | `tools/release.py verify-sources`（同じ処理を移す。`host` と `build` の両方） |
| `api_version` 1.98.16-ngg2・compiler profile 3・capability 131/128 | 同上（期待値は `release/product-identity.json` に1か所） |
| Ring 15・R12 40の目録 | 同上 |
| TEST130基線・build5025との変更ファイルの一覧（手書き） | 前版との差は `product` のSHA-256で固定し、一覧は道具が出してRelease本文とjobの要約へ載せる。基線をTEST130に固定する比較はやめる（理由: 一覧は差分の写しで、手で更新するたびにCIの失敗を生んだ。意図しない変更は、宣言の一覧とレビューで見つける） |
| 試験の環境変数による差し替えの拒否 | `tools/regress.py` が取り除く（実装済み）。`verify-sources` でも拒否 |
| 選ぶ試験メソッドの完全一致（12件） | 基準が全モジュールの試験名の集合を固定する（より広い） |
| Macのcase名の一覧 | `patches/loopctrl/mac-cases.json` へ移し、`build` で各checkerが実行したcase名と照合する |

### 3.5 記録の観点と追加

受領した記録で答えたい問いと、今の答えの在りか:

| 問い | 今ある記録 | 不足と対応 |
| --- | --- | --- |
| 何が起きたか（時系列） | トレースの全呼び出し・全画面判定と直後の状態 | 読むのに手作業。`tools/device_report.py` で要約 |
| なぜ止まったか | 停止理由・`stop_detail`・トレースの再生 | どの分岐で止めたかは698KBのCを読んで探している。再生の停止した呼び出しだけ実行行を出す（`replay_trace.py explain`） |
| 画像の判定は正しかったか | 保存画像24枚前後（停止・商品・リスタート判断・比較の基準）と全画面判定 | 方針は現状維持。判定の回帰は `tools/real_corpus.py` |
| 直せば進むか | 手元の再生 | 修正前後のコアで全トレースを再生し最初の相違を出す（`replay_trace.py corpus`） |
| 成功を壊さないか | 成功した回は端末に残し返却は最後の回だけ | 成功した回も記録（画像なし、約0.5MB）を返却物に入れ、全トレースの再生の対象にする |
| 速さ | 全呼び出しの時刻・取得の開始/終了 | `device_report` がリスタート1回・1歩・商品確認までの時間と取得の遅れを集計 |
| どの版・どんな端末状態か | 無い | 終了記録の `controller.environment`（IPAのビルド番号・iOS・機種・発熱・省電力・CPU数・メモリ・起動からの時間）を入れる |
| 人が何を見たか | チャットの文章 | iSHで番号を選んで記録（3.6） |
| 異常終了 | 開始時の記録とcheckpoint。トレースは終了記録だけ | checkpointへのトレース保存は見送り（下） |
| 止まらない誤り（見逃し・無駄なリスタート）はどの画面で決めたか | リスタートを決めた画面のPNG（2面目以降）。トレースの画面は直近64〜128観測だけ | 各面で最初に操作を出した画面と、ポーズを出した画面を、トレースに終了まで残す（下の「判断の画面」） |

端末側の追加（native、2026-12-13実装）: 終了記録の `controller.environment`。当初案の開始記録の `provenance` はやめた。`provenance` は保存した内容と記憶の内容の一致をSpoolが照合しており（継続の封印）、開始の経路に値の変わる項目を足すと影響が読み切れないため。終了記録の `controller` は、TEST142で `trace` を足して実機（TEST143）で通った場所で、iSH側は必要なキーだけ読む。入れるのは終了記録の空き（トレースと同じ `terminalRecordLimit`）に収まる場合だけで、収まらなければ入れずに従来どおり保存する（先に環境、残りにトレース）。診断専用で、制御・保存の予算・期限の判断には使わない。位置・端末名・持ち主の識別子は扱わない。Swiftは手元でcompileできないため、Redは観測していない。macOSの `terminal_trace` のcaseに形式の確認を足し、`build` で確かめる（未確認）。

判断の画面（トレース第2版、2026-12-13実装）:

- 実測した不足（TEST143の2回）: 4回リスタートした回では、トレースの画面は64観測目以降だけで、最初の3面を却下した時の画面はトレースに無い。PNGは2〜4面目の却下の画面（ポーズを出した取得）が残るが、1面目を却下した画面と、採用した面で歩き始める前の画面は2回とも無い（歩行中の古い取得から先に手放すため）。
- 規則: 面（リスタート回数が同じ間）ごとに、最初の操作を出した時点の最新の観測と、ポーズを出した時点の最新の観測を残す。最初の操作は「この面で動く／やり直す」の判断、ポーズは面を見ながら出す「この面を離れる」の判断にあたる。ポーズ画面で出すリスタートと2歩目以降は残さない。面の区切りは制御のリスタート回数だけで決まり、phaseの名前や起動方式に依存しない。
- 残すもの: 観測番号・取得番号・操作（番号・種類・方向・根拠の取得番号）・その観測の判定と直後の状態（Scene記録）・画面の縮小像（224×104の濃淡、制御が比較に使うもの）。新しい32件まで（リスタート上限12回で最大26件）。
- 大きさ: 1件24,408 bytes（縮小像23,296）。書き出しでは、同じ画面が直近の画面の列に含まれる場合は縮小像を重ねて書かない。圧縮後は1件約6KB（TEST143の縮小像の実測は中央値5.8〜6.1KB、最大7.8KB）。TEST143の4回リスタートの回（上限524,288に対し363,856 bytes）なら約24KB増で、段階0のまま収まる見込み。収まらない場合は従来どおり段階を下げる。記憶域は約0.8MB増。
- 安全: 診断専用。制御が読む領域（保存状態の範囲）は変わらない（試験で確認）。保存の上限・予算・契約の値は変えない。トレースを確保できなかった制御でも同じ操作を出す。
- 確かめたこと: C単体（規則・輪・輪より古い判断の保持・重ねて書かない・トレース無し）と合成world、ツールの読み取り（第1版はそのまま読める）。実機TEST143の2件を、記録した版（build5025）の制御へこの変更だけを当てて再生し（結果の相違0）、残る判断が e943…: リスタート（取得4）→最初の移動（取得62）→ポーズ（取得125）、9866…（64観測目以降）: リスタート→最初の移動（取得144）→ポーズ（取得199）と、呼び出し列から数えた予想と一致した。縮小像で面の配置が読めることを目視した。実機の記録は未確認。
- 読み方: `python3 tools/replay_trace.py decisions <ZIP> --out <フォルダ>`。取得番号は `images/capture-NNNNNN.png` の番号と同じ。
- 変更した保護対象: `NG2Controller.c`・`NG2Controller.h`（記録の部分だけ）、`ngg2-manifest.json`、macOSの試験の照合（版2と判断の件数）。Swiftの製品コードは変えていない（書き出しの段階選択は版を読まない）。

見送るもの（理由を記録の資料 `docs/logging.md` に残す。道具の追加と同じコミットで作成）:

- checkpointへのトレース保存: 1回約0.36MBが保存の予算（native契約の対象）に乗る。終了記録が無い回は直近5受領の21回で0件。発生したら再検討する。
- PNGの保存規則の変更: 停止・商品・2面目以降のリスタート判断の画像は既に優先保存される。保存の枠と手放す順はSwiftの複数の仕組みが共有しており、変更の影響が広い。不足分（1面目の却下・採用した面の歩き始め）はトレースの判断の画面（縮小像）で補う。縮小像で判定の正否を決められない例が出たら再検討する。
- 停止しても次の周へ進む試験専用モード: ユーザー判断で入れない（2026-12-12）。

### 3.6 実機試験の手順

新しい入口 `sh run.sh`（中身は `python3 -m necroprobe.field_session`）。既存の `test_126_retained.sh --until-target` を1周ごとに子プロセスで呼ぶ外側の層で、試験プログラム・保存・照合には手を入れない。従来のコマンドはそのまま使える。

1. 周の番号を自動で数え、子の表示をそのまま画面へ流しながら `console.txt` に写す。
2. 周が終わったら、`runtime/` に増えたZIPとまとめZIPの索引から、各回の結果（商品確認→リスタート／停止と理由・歩数・リスタート数）を表示する。
3. 止まった場面を番号で選べる（Enterで省略、その他は1行入力）。
4. 「ゲームを通常1-1のポーズに戻してEnter、終わるならq」で次の周へ。人が戻して確かめてから進むので、3.5で見送った自動継続とは違う。子が未回収で終わった場合は次の周へ進まず、次回の起動で既存の回収が動くことを表示する。
5. 終了時に返却フォルダ `runtime/return/<session>/` を作る。中身は、各周の最後の回のZIP（従来どおり）と、`session-<id>.zip`（周・回の番号、選んだ場面、画面の写し、各周の索引、全回の記録＝画像なし、iSH側の版）。まとめZIPの重複は入れない。成功した回の画像は従来どおり端末に残し、必要なときだけ追加で依頼する。
6. 到達率（商品確認まで進んだ回／全回）と、返すフォルダの場所を表示する。

受領側は `tools/device_data.py add` が返却フォルダの形も受け取り、非公開の保管先へ入れる。

### 3.7 文書

- README: 何をするものか・今の版・実機試験の手順だけにする。過去の版の節は台帳へのリンクにする。
- AGENTS・`docs/context.md`・`docs/development-flow.md`: 幹・道具・新しい流れに合わせて書き直す。今も有効なユーザー指示は1つも落とさない（落としていないことを旧版との対応表で確かめる）。初期読込16KiB以内を `tools/check_docs.py` が確かめる。
- `docs/logging.md`（新規）: 3.5の表と道具の使い方、見送りの理由。
- `docs/fix-families.md`（新規）: 修正記録表389件を停止の系統ごとにまとめた索引。`tools/check_docs.py` が、修正記録表のIDが索引に1回ずつ載っていることを確かめる（新しい修正は系統に入れないとCIが止まる）。分類に確信が持てない過去分は「未分類」に置き、件数を示す。
- `docs/plans/`・`docs/reviews/`・`docs/validation/` は版ごとの履歴として場所を変えない（リンクを保つ）。索引に「現在の指示ではない」と書く。

## 4. テスト影響範囲

| 変更 | 影響する試験 | 選ぶ検査 |
| --- | --- | --- |
| 足場の削除 | 版ごとのCI照合の試験（消す）。ほかは不変のはず | 全試験を基準と比較（削除の前後）、製品bytesの同一、参照の残存 |
| `regress.py` の分割 | なし（道具） | 道具の単体試験、分割の和＝全体 |
| 新CI | なし（製品不変） | `claude/**` での試し運転（公開なし）で3 jobが成功し、成果物のIPAが旧CI run #26のIPAと、ビルド番号に由来する部分を除いて同じ内容であること |
| `environment` の追加 | Runtime・Spoolの保存と回収、iSHの照合 | Swiftの既存5 checker全case＋新しいcase、iSH側の既存の照合試験（新しい記録を読ませる） |
| `field_session` | 新規モジュールだけ。既存の入口は不変 | 新規の単体試験、`test_126*.sh` と入口37モジュールのbytes不変 |
| 道具（report・corpus・explain） | 既存の `replay` の試験 | 既存の試験＋新規の単体試験、受領済み2トレースでの実行 |

## 5. 新規テストケース

- `tests/test_regress_tool.py`: 分割の和が全体に等しい／結果のまとめで NEW・FIXED・INVENTORY・MISSING・UNLISTED が出る／`--strict` の終了コード／基準の更新で `kind`・`note` が残る。
- `tests/test_release_tool.py`: 宣言の形式違反・前版のコミット違い・ビルド番号が前版以下・既存タグとの衝突・製品を1バイト変えたときの `product` 不一致を拒否する／文書や試験だけの変更では `product` が変わらない／staged sourceの1バイト違い・symlink・37件でない場合を拒否する。
- `tests/test_field_session.py`: 周の番号と回の対応／子の終了コードが0以外なら次の周へ進まない／場面の番号の記録と省略／索引のSHA-256と回のZIPが違えば返却物に印を付ける／返却フォルダに重複が無い／成功した回は記録だけ入り画像が入らない／SIGINTで子を待ってから返却フォルダを作る／既存の `runtime/` のファイルを変更・削除しない。
- `tests/test_device_data_tool.py`（追加）: 返却フォルダの取り込み、同じrunの重複受領の同一性。
- Swift（`build` で実行）: `terminal_trace` のcaseで、Runtimeが書いた終了記録の `controller.environment` の形式が正しい（schema・iOS・機種・CPU数・メモリ・起動からの時間）。既存のcaseが通る。
- `tests/test_native_replay_trace142.py`（追加、実装済み）: 各面の最初の操作とポーズの画面が残り他の操作は残らない／輪の32件と総数／Scene・画面の輪より古い判断が残る／直近の画面の列にある画面は重ねて書かない／観測前の操作／トレース無しの制御／制御が読む領域が変わらない／実機形式のZIPから一覧とPNG。
- `tests/test_replay_trace_tool142.py`（追加、実装済み）: 第1版は判断なしで読める／第2版の各判断の操作・記録・画面／改変・欠落・途中で切れた画面の拒否／濃淡PNGの書き出し。
- `tests/test_replay_trace_tool142.py`（追加）: `corpus` が同じコアで相違0、変異コアで最初の相違の呼び出し番号を報告する／`explain` が停止した呼び出しで実行された関数に停止理由を設定する関数を含む。
- `tests/test_device_report_tool.py`: 合成の記録から、結果・停止理由・時間の集計・`environment` の有無・版の食い違いの警告を出す。
- `tests/test_docs_tool.py`: 切れたリンク・読込量の超過・索引に無い修正記録IDを報告する。

## 6. 実装順

1. 基準: 全試験の基準を取り、`goods113` の修正を取り込み、不合格の分類を始める（背景で実行）。
2. 道具: `regress` の分割、`release.py`、`check_docs.py`、`device_report.py`、`replay_trace.py` の `corpus`・`explain`（各Red→Green）。
3. iSH: `field_session` と `run.sh`（Red→Green）。
4. native: `environment`（Swiftのcaseを先に足す。Swiftは手元で動かせないため `build` で確かめる）とmanifestの更新。
5. 新CI: `ci.yml`・`release.yml`・`mac-cases.json`・`product-identity.json`。`claude/**` で試し運転し、旧CIのIPAと比べる。
6. 整理: `main` をfast-forward、タグ、足場の削除（3.2の手順）、ブランチの削除。
7. 文書: README・AGENTS・context・flow・logging・fix-families・各記録。
8. 独立レビュー（実装）→ 指摘の修正 → `release/request.json` を `main` へ → 公開 → 公開物を匿名で取得して照合 → 実機試験の依頼。

## 7. コミット前テスト

- 各コミット: 変更した道具の単体試験と、`tools/regress.py --since` の関連モジュールが基準と同じ。
- 整理のコミット: 全試験が基準と同じ（消した試験の行だけが減る）、製品bytesの同一。
- 配布前: `ci.yml` の全分割が基準と完全一致、`build` 成功、全受領画像のコーパスで確認済みラベルの逆転0件、受領済み全トレースの再生（記録したコアで相違0、今のコアでの最初の相違が意図した修正だけ）。

## 8. スコープ外

- 制御・画像判定の新しい修正（商品列の暗い右端・campaignの継続は契約変更のため相談待ちのまま）。
- 旧Python制御の削除と、それを使う試験の書き換え。
- native契約の値の変更、保存の予算・期限の変更、`test-126` という端末側の保存名の変更。
- 文書の場所の移動、課金サービス・大型runnerの導入。
- 停止しても次の周へ進む試験専用モード。

## 9. 引き継ぎ（2026-12-13 日本時間）

判断の要る部分（記録の第2版・端末状態・公開の安全弁・整理の対象の確定）は終わった。ここから先は決めた内容の実行で、[開発フロー](../development-flow.md)の「モデルの使い分けと使用量」により安価なモデルで進める。最上位モデルへ戻すのは下の「戻す場面」だけ。指示範囲（整理・開発フロー・記録・実機手順の全部を取り込んでから実機試験を1回で依頼）は減らさない。

### 今の状態

- 2026-12-13（日本時間）更新。`main` と作業ブランチ `claude/magical-mendel-gxjrhk` は同じ内容。公開済みは `test143-build5028`。
- 下の「残りの作業」の1〜5は終わった。READMEの手順（`sh run.sh`・返却フォルダ）も書いた。
- 「最上位モデルで行うこと」の1〜4は全部終わった。次の作業は実機の返却フォルダの受領から（[開発フロー](../development-flow.md)の毎回の流れ）。
  - 基準の監査: 判断5件を確定（[監査](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/test143-baseline-audit.md)）。後退0本。製品コアの到達の弱さ1系統を [FR-143-RESIDUAL-REFERENCE](../fix-records.md) に未解決で記録（製品は未変更）。基準の不合格55モジュールに `kind`・`note`。
  - レビューの採否: 8件を採用し、確認の中で4点を直した（[レビュー](../reviews/test143-foundation.md)の「採否の確認」）。
  - 対応表: 落ちた指示なし（[整理の記録](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/test143-cleanup.md)の最後の節）。
- 4（配布）も終わった（2026-12-13）。SwiftのcaseのP1-2はRed（87965db、そのcaseだけがassertで不合格）→Green（a12bdbe）。build5027は公開の名前が壊れ（道具の欠陥。直してbuild5028で出し直した）、build5028を固定Release `test143-build5028` で公開し、認証なしの取得とSHA-256の照合まで済ませた（[修正記録表](../fix-records.md)の最後、[レビュー](../reviews/test143-foundation.md)）。実機試験は依頼済みで、結果は未受領。

### 最上位モデルで行うこと（この順番）

1. 基準の監査の「最上位モデルで判断する事項」5つ（二つの看板の店の陰性・TEST142の規則と合成の世界・照合が未了の21本・数の固定の緩和・拍の対照計算）。
2. レビューの採否の確認（直した8件の向き、特に `field_session` の周回の数え方と公開の安全弁。残したP1/P2の理由）。
3. AGENTS・開発フローの対応表の確認（今も有効なユーザー指示が1つも落ちていないこと）。
4. 配布: SwiftのcaseのP1-2 → `prepare` → 試し運転が全部緑 → 配布前の確認 → `approve` → 実機試験を1回で依頼。

### 作業の注意

- 長い命令は裏で走らせて通知を待つ（前面の長い命令はユーザーの発言で止まる）。試験は変えた部分だけ手元で走らせ、全試験はpush後のCI（`verdict` のjobのログ）で見る。
- 手元の解釈系は `sh tools/dev_setup.sh` が作る `.dev/`。`tests/` は3.9.25、`patches/loopctrl/` は道具側。Swiftは手元で動かない（macOSの `build` jobだけ）。
- 受領ZIPは非公開の `shuhei0720/necrogold-device-data`（手元の複製 `/home/user/necrogold-device-data`）。公開リポジトリへ入れない。信頼できないZIPは `python3 -I` で読む。
- `release.py approve`・公開・`main` 以外のブランチの削除は、下の順番が来るまで実行しない。補助のエージェントは安価なモデルを名指しして起動する。

### 残りの作業（この順番）

1. **整理の実行**（3.2の手順のとおり）。先に `origin/claude/tender-wozniak-gxl3mj`（227e293）の `tests/test_native_goods113.py` の修正（FR-139-GOODS113-RESTYPE）を取り込む。終わったら `main` をfast-forwardし、3.1のとおり、含まれない47本の先端と要旨を整理の記録に書いてからブランチを消す（ユーザー承認済み）。
2. **記録の道具**（3.5。各Red→Green、試験名は5章）。
   - `tools/device_report.py`: 返却ZIP（複数可）から、結果・停止理由・リスタート1回／1歩／商品確認までの時間・取得の遅れ・`environment` の有無・版の食い違いの警告を出す。
   - `tools/replay_trace.py corpus DIR… [--core DIR]`: 受領済みの全トレースを指定のコアで再生し、トレースごとに「相違なし」か最初に相違した呼び出し番号と項目を出す。
   - `tools/replay_trace.py explain SOURCE [--call N]`: 止まった呼び出し（既定は最後）だけについて、実行された関数と行を出す。作り方: コアを `--coverage` で作り、N−1回目まで再生して `__gcov_reset()`、N回目を再生して `__gcov_dump()`、`gcov` の結果から `NG2Controller.c` の実行行を拾う。停止理由を設定した行を先頭に示す。
3. **開発フロー**。
   - 起動スクリプトの版の文字列（`test_126.sh`・`test_126_retained.sh`）が実際の `--check` の出力と一致することを確かめる試験。
   - workflowの性質の試験（`tests/test_workflows.py`）: runnerは `ubuntu-latest`／`macos-26` だけ、`continue-on-error: true` なし、`uses:` はSHA固定、`persist-credentials: false`。
   - `native.yml`: 宣言なしでSwiftの5 checkerだけを走らせる手動のworkflow（SwiftのRedを見るため）。SwiftのRedの定義（新しいcaseを足したコミットで、そのcaseだけがassertで不合格）を開発フローに書く。
   - 基準の監査: 整理の後に不合格で残る行（約68モジュール・164本。うちskip 52）について、不合格の文面を集めて系統に分ける（`docs/validation/test143-baseline-audit.md`）。分類は3.3の4つ。機械的に説明がつかない行だけ `tools/first_bad.py`（最初に不合格になったコミットを探す）にかけ、それでも説明がつかない行は一覧にして最上位モデルへ戻す。
   - `ci.yml` のpaths（文書だけの変更で走らない）、上流コミットを道具から読む、Release本文へFLAKYの行、`regress.py` の `PYTHON*` 環境変数の除去。
   - 文書（3.7）: README・AGENTS・`docs/context.md`・`docs/development-flow.md`・`docs/testing.md`・`docs/rules/testing.md` を新しいCIと配布の手順（`prepare` → 試し運転 → `approve`）に合わせる。AGENTSの保存先を `main` に、受領ZIPの保管先（非公開リポジトリ）を明記。今も有効なユーザー指示を落とさない（対応表で確かめる）。`docs/fix-families.md` と `check_docs.py` の照合。レビュー結果を `docs/reviews/test143-foundation.md` に保存（設計レビューのP0-2は対応済み。網羅・安全のレビューは完了していない＝未実施と書く）。
4. **実機試験の手順**（3.6、`necroprobe/field_session.py`）。試験が無い振る舞いに試験を足す（各試験は、対応する1箇所の書き換えで不合格になること）:
   - 索引と違うZIPの回の記録を返却物の記録に入れない（`run['archive'] == 'same'` の時だけ入れる）。
   - 子の実行中に取り消した周の後は、次の周を尋ねずに終わる（`closed_by = 'cancelled'` の後の `break`）。
   - 周の前から変わっていないまとめZIPを読み直さない（`before.get(name) != after[name]`）。
   - 書いた `session-<id>.zip` を `testzip()` で確かめる。
   - 一度決まった `closed_by` を後の `close` が上書きしない。
   - `rate()` の `and not run.get('diagnostic_only')` は結果が変わらない条件なので消す（消して全試験が同じ結果）。
   - 追加: 回ごとの `returned` の印、`session.json` を最後に書く、`close()` が失敗した時の表示と終了コード、`client` に `product`（完全ソースの宣言のdigest）。
   - READMEの手順（`sh run.sh`、返却フォルダ）、`tools/device_data.py add` が返却フォルダを受け取ること。
5. **独立した差分レビュー1回**（安価なモデル。対象: トレース第2版・`controller.environment`・公開の安全弁・整理・道具・`field_session`）。結果を `docs/reviews/test143-foundation.md` に保存する。
6. **配布**: 全部が入ったら `python3 tools/release.py prepare --test 143 --build <次の番号> --previous-tag test142-build5025` → pushして試し運転が全部緑 → `release/notes/test143.md`・README・status を仕上げる → `main` で `approve` → 公開物を匿名で取得して照合し記録 → 実機試験を1回で依頼（IPAと完全ソースの両方のリンク、iSHは新しいフォルダ、`sh run.sh`）。

### 戻す場面（最上位モデル）

- 基準の監査で説明がつかない不合格が残った時（退行の疑いの切り分け）。
- レビューの指摘の採否（P0は修正、P1/P2は理由と次工程を記録）。
- AGENTS・開発フローを書き直した後の対応表の確認（今も有効なユーザー指示が1つも落ちていないこと）。
- `approve`（公開）の直前の確認と、整理で「戻す」判断が必要になった時（NEW・FIXEDが出た、3.9で通らない、製品のbytesが変わった）。
- 制御・画像判定・native契約に触れる変更が必要になった時。

