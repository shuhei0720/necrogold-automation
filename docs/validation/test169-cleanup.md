# TEST169 整理の記録（2026-12-24 日本時間）

[計画](../plans/test169-repository-cleanup.md)に従って行った、挙動を変えない整理の記録。指摘と採否は[レビュー](../reviews/test169-repository-cleanup-review.md)。比べた相手は、配布済みのTEST168（commit `4ed78ae`、タグ `test168-build5053`）。

変えたのは4つ: (A) どこからも呼ばれない古い入口を消す、(B) 同じ内容の写しになっていた関数を1つにまとめる、(C) 手作業だった配布の確認を道具にする、(D) 文書の古い記述を直す。判定の決まり・値・入力の契約・公開している関数の名前と番号は変えていない。

## 1. 消したもの（15ファイル）

`necroprobe/test090.py`・`test091.py`・`test092.py`・`test093.py`・`test096.py`・`test097.py`・`test098.py`・`test102.py`〜`test109.py`。

- 残っているファイル（`necroprobe/`・`tests/`・`tools/`・`patches/`・直下のスクリプト・`.github/`）のどこからも、取り込み（import・`-m`・文字で組み立てた名前）が無いことを確かめた。名前が残るのは履歴の文書（計画・レビュー）だけ。
- 消したファイルは `4ed78ae` から取り出せる。`necroprobe/testNNN.py` は27本が残る（今も取り込まれているもの）。
- `legacy/r12/` の40ファイルと `AGENTS.md` は変えていない。

## 2. 消さなかったもの（workflowが実行しない検査）

`patches/loopctrl/` の170ファイルについて、workflow・試験・配布の道具・READMEから名前をたどった。届くのは98、届かないのは72（検査スクリプト30・生成の道具4・Swiftの試験26・Cの試験台12）。

届かない72は消していない。Swiftの試験には、製品の動き（Runtimeの起動の拒否・保存の許可・対象のみの判定など）を確かめているものがあり、「試験を消さない」に反するため（計画8節）。扱いを決める時のために、届かない検査スクリプト30本の名前を残す。

`check_continuous_admission.py`・`check_crossbind116.py`・`check_cycle_api094.py`・`check_cycle_export094.py`・`check_cycle_spool094.py`・`check_cycle_spool110.py`・`check_cycle_spool116.py`・`check_cycle_spool126.py`・`check_handover_runtime130.py`・`check_handover_runtime_gates130.py`・`check_handover_spool130.py`・`check_initial_evidence081.py`・`check_initial_rejection091.py`・`check_legacy_dispatch128.py`・`check_next_slot.py`・`check_runtime099.py`・`check_runtime113.py`・`check_runtime114.py`・`check_runtime117.py`・`check_runtime118.py`・`check_runtime119.py`・`check_runtime120.py`・`check_runtime_observation101.py`・`check_runtime_partial100.py`・`check_runtime_pause096.py`・`check_runtime_target_only095.py`・`check_startup092.py`・`check_storage_admission127.py`・`check_storage_handover128.py`・`check_storage_handover128_green.py`

2026-12-25 追記: このうち `check_runtime114.py` はTEST170で消した。残りは全部、macOSの検査で動かすようにした。1本ずつの結果と理由は[TEST170の測定の記録](test170-special-cases.md) 8節。

READMEだけが指しているG1の確認（`check_baseline.py`・`check_geometry.py`・`geometry_tests.swift`）は「届く」に入れ、変えていない。

## 3. まとめた関数

| まとめる前（配布済み） | まとめた後 | 違いを表す引数 |
| --- | --- | --- |
| 店の形ごとの5つ `structural_coverage`・`side_coverage`・`lower_side_coverage`・`bottom_door_coverage`・`bottom_entry_coverage` | `pair_coverage` と5行の表 `PairCoverageRule` | 番号（3・4・5・6・8）、看板2枚だけか、行の条件の関数、看板を下端でそろえるか、横の値段の読み方か |
| 指輪を探す3つ `binary_primary`・`binary_primary121`・`binary_primary123` | `binary_primary_search`（4引数の `binary_primary` は残る） | 上界の控えを使うか、位置を順に調べるか表で絞るか |
| 行を順に調べる3つ `offer_alias_sweep`・`alias_sweep_cached121`・`alias_sweep_cached123` | `alias_sweep_rows` | 同上 |
| 控えを用意して調べる3つ `alias_sweep121`・`alias_sweep123`・`visible_sweep147` | `alias_sweep_cached` | 行の数の上限（4・4・2）、枠の確認（`box_valid`・`box_valid`・`visible_frame147`）、探し方 |
| 動いていないことの証明5つ `ng2_clear_singleton_stationary_zero`・`ng2_clear_plural_stationary_zero`・`ng2_clear_singleton_phase_stationary_zero`・`ng2_clear_plural_palette_stationary_zero`・`ng2_unlocalized_passage_stationary_zero` | 5つの名前は残り、中身は `stationary_zero_proof` | どちらの数の証明を使うか（1つ・複数・どちらか） |

`NG2Ring.c` は4,651行から4,269行、`NG2Navigation.c` は3,145行から3,097行。公開している関数の名前・引数・結果の番号、試験用の切り替え13個、封印の確認が探す2つの文字列は同じ。

## 4. 同じ結果であることの確認

| 確認 | 結果 |
| --- | --- |
| 保存している全部の画像で、商品の判定の結果（`NG2RingResult` の全バイトと戻り値）を新旧で比べる。製品と同じ呼び出し（対象のみ・fast=1・その画像のScene）と fast=0、時計は固定 | 401回・2,618枚・3,141回の呼び出しで差0。gcc 13.3 と clang 18.1、積和の縮約なし・ありの4通りとも差0。画面の読み（Scene）の差も0 |
| 同じ呼び出しを、時計の確認のk回目で取り消す（k = 1・2・全体の1/4・1/2・最後の1つ前） | 2,615回。新旧とも同じ所で止まり、結果のバイトも同じ（差0）。4通りとも |
| 動いていないことの証明5つの戻り値を、画像の組（同じ画像どうし・次の画像と両向き・4方向）で比べる | 7,628組・152,560回で差0。1を返したのは singleton 10回・plural_palette 40回。ほかの3つは実画像では1を返さない（下の「並べて実行」で試験の入力を使って確かめた） |
| まとめる前の関数と後の関数を、同じ入力で並べて実行して比べる（呼び出しの所ごと。時計と取消の返事は、新しい方の実行を記録して古い方へ同じ順に返す）。実画像 | 比べた呼び出し16,761回で差0。内訳: 5つの店の形 3,285・3,260・3,230・3,230・3,215回、4引数の探索181回、調べる所4つ 18・9・29・304回（`offer_alias_sweep` だった所は実画像では通らない） |
| 同じ「並べて実行」を、関連する試験209本の入力で | 比べた呼び出し14,930回で差0。5つの店の形 2,292・2,274・2,209・2,139・1,866回、4引数の探索870回、調べる所5つ 37・38・74・84・335回、証明5つ 1,067・795・525・241・84回（1を返したのは 244・299・252・53・8回）。どの形・どの所・どの証明も通っている |
| わざと壊した43通り（表の値を1つずつ変える25通り・調べる所の上限と枠を変える8通り・証明の種類を変える10通り）が検出されるか | 文面の機械的な確認（下の行）は43通りすべてを検出。「並べて実行」は試験の入力で30通りを検出。残る13通りは、今ある試験の入力では結果が変わらない（下の注） |
| まとめた後の表と引数を、配布済みのソースの文面から機械的に導いて比べる（どの関数を呼んでいたか・どの数字を使っていたか・呼ぶ順） | 違い0。5つの店の形の表、調べる所5つの引数、証明5つの種類が、配布済みの文面どおり |
| 店の写真346枚（確認済みのラベル345件） | 違反0・変化0 |
| 受領した実機の記録377回の再生 | 4つの組とも、結果のファイルがTEST168の時と1バイトも違わない（判断の変化0） |
| 関連する試験209本（基準と比較） | 新旧を並べた組み立ての上で実行した（試験が受け取るのは新しい関数の結果）。新しく落ちたのは1本だけで、仕事の量（画面の写しと候補を作った数）を数える試験が、新旧の両方を実行した分だけ多く数えたもの。その試験は素の作業ツリーでは合格する（まとめた後も仕事の量は同じ）。ほかに合格しないのは、基準に記録済みの19本だけ。新しい試験3本は基準に足した（449本・4,820件）。全試験はpushごとのCIが基準と比べる |
| 警告 | gcc 13.3 と clang 18.1 の `-Wall -Wextra -Werror` で0（`NG2Navigation.c` は `-pedantic` も） |
| 封印 | 核43・補助の核15・R12の40ファイルが封印どおり |
| アプリの組み立てとループ | この機械で製品のRuntimeを組み立て、4つの場面とループの試験30件が合格 |
| 時間 | 全受領画像の判定の合計は、まとめる前43.9秒・後43.5秒（同じ機械・同じ負荷で続けて測定）。位置ごとに分岐が1つ増えるが、差は測れない |

注: 「並べて実行」で検出されなかった13通りと、その理由。

- 横の店・下横の店の表で「看板を下端でそろえる」を逆にしたもの（2通り）: 下端でそろえるかどうかで結果が変わるのは、2枚の看板の高さが違う時だけで、その形の横の店を描く試験が無い。
- 調べる所の上限を4から2へ、2から4へ変えたもの（3通り）: その所へ3行以上が来る入力が無い。
- 枠の確認を入れ替えたもの（4通り）: 2つの確認の答えが分かれる位置（画面の端の帯）に行がある入力が、その所には無い。
- 証明の種類を足した・減らしたもの（4通り）: 一方の証明だけが成り立つ入力が、その場面の形には無い。

この13通りは、表の値と引数を配布済みの文面から導く機械的な確認と、計画・差分の2回の独立した読み合わせで確かめた。実画像と試験の入力では、まとめる前と後の結果は1つも違わない。

## 5. 道具にした確認

| 道具 | すること | 確かめたこと |
| --- | --- | --- |
| `python3 tools/release.py published`（`--from <フォルダ>` で取得済みのファイル） | 宣言したタグの3ファイルを認証なしで取得し、SHA256SUMSの行、IPAのbuild番号（アプリと試験の2か所）、完全ソースがタグのcommitと同じか（ファイルの集合・中身・ファイルの種類。フォルダの項目は中身の無い親フォルダだけ）、タグのcommitの宣言が同じ版で公開を指定しているかを確かめる。合わないものは全部まとめて出す | 試験18件。配布済みの `test168-build5053` に対して実行し、合格（完全ソース1,344ファイルがcommitと一致、3ファイルの大きさとSHA-256は台帳どおり） |
| `python3 tools/real_corpus.py scenes --core <新> --baseline-core <旧> <フォルダ…>` | 保存している全部の画像を2つの核で読み、Sceneが違う画像を、違いの種類（マス・守る所・商品・状態・その他）つきで並べる。読めた画像が1枚も無いフォルダは失敗 | 試験9件。保管している110回・2,615枚で、配布済みの核と今の核の差0 |
| `tools/regress.py` | 裏で起動された時に無視になっているSIGINTを、既定へ戻す | 試験1件。SIGINTを無視にした状態から `tests.test_field_session` 58件が合格 |

## 6. 文書の直し（前と後）

見出しは1つも変えていない。直した文は次の30か所。リンクは `[文字]（行き先）` の形で写した。

| 番号 | ファイル | 前 | 後 | 理由（確かめた根拠） |
| --- | --- | --- | --- | --- |
| 1 | `README.md` | - [LoopCtrl.ipa]（https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/LoopCtrl.ipa） を上書きし、完全終了して再起動します。 | 以下はbuild4003を配布した当時の記録で、今の始め方ではありません（今はLoopCtrlアプリの「開始」）。<br><br>- [LoopCtrl.ipa]（https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build4003/LoopCtrl.ipa） を上書きし、完全終了して再起動する手順でした。 | AGENTS.md の末尾「TEST165以降の入口はLoopCtrlアプリの「開始」」、docs/development-flow.md の「アプリの画面で回す試験とiSHの予備」 |
| 2 | `README.md` | の入口は `sh test_126_managed.sh --until-target`。 | の当時の入口は `sh test_126_managed.sh --until-target`（このファイルは今のリポジトリにはありません）。 | `ls test_126_managed.sh` は無し。`git ls-tree test126-build4003 test_126_managed.sh` ではタグに有り |
| 3 | `README.md` | - 控えはiSHの `~/.necroprobe/storage-handover/` に保持します。 | - 控えはiSHの `~/.necroprobe/storage-handover/` に保持する仕組みです。 | 上の当時の記録の一部（文末だけ合わせた） |
| 4 | `README.md` | iSHのCLIで実行し、別試験や旧操作サイトを同時に使いません。 | LoopCtrlアプリの「開始」で実行し（iSHは予備）、別試験や旧操作サイトを同時に使いません。 | AGENTS.md の末尾「TEST165以降の入口はLoopCtrlアプリの「開始」」、docs/development-flow.md の「アプリの画面で回す試験とiSHの予備」 |
| 5 | `README.md` | [今回の整理計画]（docs/plans/context-refactor.md） | [文脈の整理計画（2026-11-09）]（docs/plans/context-refactor.md） | docs/plans/context-refactor.md の冒頭は2026-11-09の計画。今回の整理はTEST169（docs/plans/test169-repository-cleanup.md） |
| 6 | `docs/development-flow.md` | 受領したZIP（`sh run.sh` の返却フォルダごと）を `python3 tools/device_data.py add <フォルダ>` で | 受領したZIP（アプリの「記録を送る」の全ファイル。予備の `sh run.sh` を使った回は返却フォルダごと）を `python3 tools/device_data.py add <フォルダ>` で | 同じ文書の「アプリの画面で回す試験とiSHの予備」1（受け取りは tools/device_data.py add）、AGENTS.md末尾 |
| 7 | `docs/development-flow.md` | 商品の判定は `python3 tools/goods_corpus.py` で違反0件（対象や見えていない商品を「対象なし」にしない）。 | 商品の判定は `python3 tools/goods_corpus.py` で違反0件（対象や見えていない商品を「対象なし」にしない）。画像の読み取りを変えたら、配布前に `python3 tools/real_corpus.py scenes --core <新> --baseline-core <旧> <受領ランのフォルダ…>` で全保存画像を2つのコアで読み、Sceneが違う画像の一覧も確かめる。 | 同じ変更で追加する道具（docs/plans/test169-repository-cleanup.md 3.3 C2）。`python3 tools/real_corpus.py scenes --help` の形と同じ |
| 8 | `docs/development-flow.md` | 回帰を裏で（`nohup … &`）起動すると、SIGINT が「無視」のまま子へ引き継がれて Ctrl-C を試す試験（`tests.test_field_session`）が必ず落ちる。その不合格は表で走らせ直して確かめ、裏の結果を基準へ記録しない（2026-12-23、TEST163で2回これを負荷の揺れと誤って読んだ反省）。 | 裏で（`nohup … &`）起動すると SIGINT が「無視」のまま子へ引き継がれるが、`tools/regress.py` は起動時に扱いを既定へ戻すので、そのまま裏で起動できる（以前は Ctrl-C を試す試験 `tests.test_field_session` が必ず落ちた。2026-12-23、TEST163で2回これを負荷の揺れと誤って読んだ反省）。`tools/regress.py` を通さず裏で起動して落ちた不合格は表で走らせ直して確かめ、裏の結果を基準へ記録しない。 | 同じ変更で直す道具（計画3.3 C3）。`tools/regress.py` の先頭でSIGINTを既定へ戻す。`tests/test_regress_sigint169.py` |
| 9 | `docs/development-flow.md` | 公開物を、READMEに書いたリンク（宣言したタグのURL）から認証なしで取得してSHA-256を照合し、記録する。 | 公開物を、READMEに書いたリンク（宣言したタグのURL）から認証なしで取得してSHA-256を照合し、記録する。照合は `python3 tools/release.py published`（宣言したタグの3ファイルを認証なしで取得し、SHA256SUMS・IPAのbuild番号・完全ソースとタグのcommitの一致・そのcommitの宣言を確かめる。取得済みのファイルは `--from <フォルダ>`）で行う。 | 同じ変更で追加する道具（計画3.3 C1）。`python3 tools/release.py published --help` の形と同じ |
| 10 | `docs/development-flow.md` | LoopCtrlの更新と再起動、iSHのコマンドの全文（新しいフォルダ）と2回目以降の `sh run.sh` の1行、止まったとき・続けるとき・終えるときの操作、返却フォルダとその場所、開始前の注意 | LoopCtrlの更新と再起動、アプリの「開始」での始め方、予備のiSHのコマンドの全文（新しいフォルダ）と2回目以降の `sh run.sh` の1行、止まったとき・続けるとき・終えるときの操作、返却するもの（アプリは「記録を送る」の全ファイル、予備のiSHは返却フォルダとその場所）、開始前の注意 | AGENTS.md の末尾「TEST165以降の入口はLoopCtrlアプリの「開始」」、docs/development-flow.md の「アプリの画面で回す試験とiSHの予備」。README の現在の版の節もアプリの手順と予備のiSHの両方を載せている。要求する項目は減らしていない |
| 11 | `docs/development-flow.md` | 2026-12-13以降の入口は `sh run.sh` で、 | 2026-12-13以降のiSHの入口は `sh run.sh` で、 | AGENTS.md の末尾「TEST165以降の入口はLoopCtrlアプリの「開始」」、docs/development-flow.md の「アプリの画面で回す試験とiSHの予備」（`sh run.sh` は予備の入口） |
| 12 | `docs/testing.md` | 件数/commit/配布/実機結果は[status]（status.md）、 | 配布版と実機結果の要点は[status]（status.md）、件数/commitは[台帳]（device-tests/README.md）と版ごとのreview、 | docs/status.md の本文に件数・commitの記載が無い |
| 13 | `docs/testing.md` | UIKit/XCTest/daemonとゲーム応答はfake \| | UIKit/XCTest/daemonとゲーム応答はfake。今のworkflowは `check_ngg2.py` を実行しない（実行するSwiftの検査は `patches/loopctrl/mac-cases.json` の7本） \| | .github/workflows/native.yml の7 step、release.yml に check_ngg2.py の呼び出し無し、mac-cases.json の checkers 7件 |
| 14 | `docs/testing.md` | 最新statusのTEST手順 | [README]（../README.md）の現在の版の手順 | docs/status.md に実機の手順は無い。README.md の現在の版の節に手順がある |
| 15 | `docs/testing.md` | Swiftの5 checkerとmac-cases | Swiftの7 checkerとmac-cases | patches/loopctrl/mac-cases.json の checkers 7件、native.yml の7 step |
| 16 | `docs/testing.md` | ・Runtime既存59故障はfullに残す。 | はCIの全試験に含まれ、Runtime既存59故障（`check_ngg2.py`）は削除せず残す（今のworkflowは実行しない）。 | full を持つ旧workflow loopctrl-geometry.yml は削除済み（同じ節の本文）。ci.yml は tools/regress.py で tests/ を全部実行。native.yml/release.yml は check_ngg2.py を呼ばない |
| 17 | `docs/device-tests/README.md` | 最新: **TEST-033は方向入力2回に対し実移動0。TEST-034は最初の1歩を確認して入力の先行量を選ぶ。** [最新手順]（#test-034実行手順）。下の旧一覧は当時の履歴。 | 最新の状態は [最新状態]（../status.md）、各版の受領はこの台帳の末尾を参照。下の旧一覧は当時の履歴。 | 台帳の末尾にはTEST168の記録があり、TEST-033は最新ではない |
| 18 | `docs/context.md` | \| 実機試験の手順・返却 \| `run.sh`→ | \| 実機試験の手順・返却 \| アプリの「開始」: `patches/loopctrl/ngg2/NG2Loop*`。予備: `run.sh`→ | AGENTS.md の末尾「TEST165以降の入口はLoopCtrlアプリの「開始」」、docs/development-flow.md の「アプリの画面で回す試験とiSHの予備」。ls patches/loopctrl/ngg2/NG2Loop* |
| 19 | `docs/context.md` | \| `tests/test_field_session.py`、[README]（../README.md） \| | \| `patches/loopctrl/check_loop165.py`・[Screens]（../.github/workflows/screens.yml）、`tests/test_field_session.py`、[README]（../README.md） \| | 両ファイルの存在、native.yml が check_loop165.py を実行、screens.yml が画面の写真を作る |
| 20 | `docs/context.md` | 以下の表から対象の関数と試験を選び、`rg -n` で位置を探して周辺を読む。 | 下の表で関数と試験を選び、`rg -n` で周辺を読む。 | 初期読込量を増やさないための言い換え（内容は同じ） |
| 21 | `docs/context.md` | 大きいファイルを一括で読んだことを、影響範囲の確認の代わりにしない。 | 大きいファイルの一括読みを影響確認の代わりにしない。 | 同上 |
| 22 | `docs/context.md` | \| 作業 \| 対象コード・入口 \| 対応する試験・資料 \| | \| 作業 \| コード・入口 \| 試験・資料 \| | 同上 |
| 23 | `docs/context.md` | は履歴であり、全文を通常の初期コンテキストに含めない。 | は履歴。全文は通常の初期コンテキストに含めない。 | 同上 |
| 24 | `docs/context.md` | も参照する。下の表 | も参照。下の表 | 初期読込量を増やさないための言い換え（内容は同じ） |
| 25 | `docs/context.md` | 必要なTESTの見出し・該当節だけ読む。 | 必要なTESTの該当節だけ読む。 | 初期読込量を増やさないための言い換え（内容は同じ） |
| 26 | `docs/context.md` | は過去の事実の照会用で、現在の指示として適用しない。 | は過去の事実の照会用で、現在の指示にしない。 | 初期読込量を増やさないための言い換え（内容は同じ） |
| 27 | `docs/context.md` | 旧Python制御の調査では `necroprobe/shop_walk.py` と対応する旧TESTを別途選ぶ。 | 旧Python制御は `necroprobe/shop_walk.py` と旧TESTを別途選ぶ。 | 初期読込量を増やさないための言い換え（内容は同じ） |
| 28 | `docs/context.md` | （周ごとに `test_126_retained.sh` を呼ぶ） | （周ごとに `test_126_retained.sh`） | 初期読込量を増やさないための言い換え（内容は同じ） |
| 29 | `docs/context.md` | ` を手掛かりにする。 | ` が手掛かり。 | 初期読込量を増やさないための言い換え（内容は同じ） |
| 30 | `docs/logging.md` | 返却フォルダの場面の番号 | 返却フォルダの場面の番号（予備のiSHの時だけ。アプリの「開始」の周回では聞かない） | docs/development-flow.md の「アプリの画面で回す試験とiSHの予備」（アプリの周回では場面の番号を聞かない）。`run.sh` の場面の番号はiSHの入口だけにある |

直さなかった所（確信が無い・決まりを変えることになる）:

- `docs/rules/architecture.md` と `docs/requirements.md` が `plans/rebuild.md` を設計の正本と呼んでいる所。ファイルはあり、リンクも通る。呼び方を変えると決まりを変えることになる。
- `README.md` のTEST132・133の「未確認です」、7行目、`docs/testing.md` のTEST058の節と「59」という数。当時の記録か今の事実か、文面だけでは決められない。
- `docs/contracts/*.md` のiSHの記述。契約の文書なので、この整理では変えない。
- `docs/status.md` の「入口 `sh run.sh`」は、配布の時の書き換えで直す。
