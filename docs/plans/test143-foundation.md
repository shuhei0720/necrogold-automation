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
- 整理の直前のコミットにタグ `archive/before-cleanup-2026-12-12` を付ける。消したファイルはここから取り出せる。
- 先頭に含まれるブランチ11本（`main` と作業中の1本を除く9本）は消す。含まれない47本は、先端のコミットと要旨を 整理の記録（`docs/validation/test143-cleanup.md`、整理のコミットで作成）に書いてから消す。うち `claude/tender-wozniak-gxl3mj` の試験の修正（`tests/test_native_goods113.py` の5行、assertの変更なし）は取り込む。他は公開済みReleaseを作り終えたworkflowと、結果を文書に記録済みの試験台で、製品へ未取り込みの変更はない。
- タグと公開済みReleaseには触れない。

### 3.2 過去の版の足場を消す

消すのは「過去の版を出すための足場」で、今の製品・今の試験から到達しないもの。

| 種類 | 対象 | 残すもの |
| --- | --- | --- |
| 直下の起動スクリプト | `test_010.sh`〜`test_125.sh`、`test_126_managed.sh`、`start_probe.sh`、`recover_087.sh`、`evidence_088.sh`、`diagnose_startup125.py` | `test_126.sh`、`test_126_retained.sh`（iSHの入口） |
| workflow | 既存11本すべて | 新しい `ci.yml`・`release.yml`（3.4） |
| 版ごとのCI照合 | `patches/loopctrl/run_test*_host.py`、`run_test*_python39.py`、`test_device_ci*.py`、`tools/ci_host_local.py`、`tests/test_log_retention131_source_ci.py` | ビルドと検証の道具（`apply_patch.py`・`apply_ngg2.py`・`verify_package.py`・`check_*.py`）とそのSwift試験 |
| 到達しない入口 | `necroprobe/test070.py`〜`test085.py`（どのモジュール・試験からも読まれない） | iSHの入口が読む37モジュールと、残る試験が読むモジュール |

旧Python制御（`shop_walk`・`gold_scan`・`native_scan` など）はiSHの入口からは読まれないが、nativeの試験110〜157本が比較の基準や画像の生成に使っているので残す。`legacy/r12/` 40ファイル・G1・native 37ファイルは変えない。

手順と確かめ方:

1. 新しいCI（3.4）が先に合格してから消す。旧CI照合は消す対象なので、消した後の合否は新しい基準（3.3）で見る。
2. 種類ごとに消して全試験を走らせる。新しく不合格になった試験は、その試験の対象が消した足場そのもの（過去の版のworkflowの文面・照合スクリプト・起動スクリプト）なら一緒に消し、そうでなければ消したファイルを戻す。
3. 消した試験ごとに、参照していた製品ファイルを列挙し、残って合格している試験が同じ製品ファイルを参照していることを機械的に確かめる（参照が0になる製品ファイルがあれば戻す）。
4. 製品のbytesが変わっていないこと: native 37ファイル・G1・`legacy/r12/`・iSHの入口が読む37モジュール・`test_126*.sh` のGit blobが整理の前後で同一。
5. 消した一覧・戻した一覧・残した理由を整理の記録に書く。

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
- `publish`: `verdict` と `build` の両方が成功し、かつ `main` のときだけ動く。同じrunの成果物を取り出して目録のSHA-256と照合し、タグ `testNNN-buildNNNN` を作り、下書きのprereleaseへ `LoopCtrl.ipa`・`source.zip`・`SHA256SUMS.txt` を上げ、digestを確かめてから公開する（現行の公開workflowの照合を移す）。`main` 以外では公開せず成果物だけ残す（試し運転）。

**`release/request.json`**（版の宣言。これを変えるコミットがビルドの合図）

```json
{"schema": "necrogold-release-request-v1", "test": 143, "build": 5027,
 "previous": {"tag": "test142-build5025", "commit": "f3935cc7…"},
 "product": "<製品のGit treeから計算したSHA-256>", "notes": "release/notes/test143.md"}
```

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
| どの版・どんな端末状態か | 無い | 各runの最初の記録に `environment`（IPAのビルド番号・版・iOS・機種・発熱・省電力・時刻）を入れる |
| 人が何を見たか | チャットの文章 | iSHで番号を選んで記録（3.6） |
| 異常終了 | 開始時の記録とcheckpoint。トレースは終了記録だけ | checkpointへのトレース保存は見送り（下） |

端末側の追加（native）: `NG2Runtime.swift` の `initializeCycle` が作る `provenance` に `environment` を足すだけ。`provenance` は開いた辞書で、Spoolは保存した内容と記憶の内容の一致だけを見て、iSH側は必要なキーだけ読む（TEST142で `controller.trace` を足したときと同じく、iSH側の照合は変わらない）。診断専用で、制御・保存の予算・期限の判断には使わない。値が取れない項目は入れない。位置情報は扱わない。

見送るもの（理由を記録の資料 `docs/logging.md` に残す。道具の追加と同じコミットで作成）:

- checkpointへのトレース保存: 1回約0.36MBが保存の予算（native契約の対象）に乗る。終了記録が無い回は直近5受領の21回で0件。発生したら再検討する。
- 保存画像を増やす: 停止・商品・各リスタート判断の画像は既に優先保存される。TEST139〜143の21回の解析で、必要な画像が無くて原因を決められなかった例は記録に無い。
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
- Swift（`build` で実行）: Runtimeが作った開始記録に `environment` があり、形式が正しく、その記録で回収・封印・整理の既存caseが通る。取れない値は入らない。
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
