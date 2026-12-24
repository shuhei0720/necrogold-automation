# TEST169: リポジトリの整理（使われていないファイル・同じ関数のコピー・配布前の確認の道具・文書）

2026-12-24（日本時間）。ユーザー指示「一回リポジトリを綺麗にリファクタリングしてその後に実機テスト依頼して」。整理の中身は任されている（2026-12-23「リファクタリングは考えでいいから」）。リポジトリ全体に及ぶ構造の変更なので、8項目の計画と独立レビューで進める。**判定と制御の結果は1つも変えない。** 変わるのはファイルの数、コードの形、道具、文書だけ。

## 1. 概要

1. **A 使われていないファイルを消す。** 今の製品・試験・workflow・道具のどこからも到達しないファイル（旧い入口15本、workflowが実行しない旧い検査スクリプトとその試験台）。
2. **B 同じ関数のコピーを1つにまとめる。** 商品判定（`NG2Ring.c`）の4組と移動判定（`NG2Navigation.c`）の1組。違いは表にして引数で渡す。式・評価の順・番号・公開している関数は変えない。
3. **C 配布前の確認を道具にする。** 版を出すたびに作業用フォルダの使い捨てスクリプトで行ってきた確認（公開物の照合・全画像でのSceneの比較）を `tools/` へ入れ、試験を付ける。
4. **D 文書を今に合わせる。** アプリの「開始」が入口になった後も残っている旧い記述、消えたファイルへの言及、古い見出し。

製品（native 2ファイルとファイルの削除）が変わるので、TEST169（build5054）として配布し、実機試験を依頼する。

## 2. 背景

### 事実（2026-12-24の調査、`4ed78ae`）

- 追跡ファイル1,344（tests 453、docs 450、patches 197、necroprobe 99、legacy 40、tools 32）。
- 前回の整理（TEST143、[記録](../validation/test143-cleanup.md)）は旧起動スクリプト・旧workflow・旧ランナー263ファイルを消した。そのとき「workflowが実行しない `check_*.py` 40本は今回は触らない」と残した（[計画](test143-foundation.md) 3.1）。
- `necroprobe/test090`〜`093`・`096`〜`098`・`102`〜`109`（15本）は、取り込み・スクリプト・workflow・試験・文書のどこにも名前が無い。入口が読むのは `test069`・`099`・`111`〜`126` の連鎖、試験が読むのは `086`・`088`・`089`・`095`・`100`・`101`・`110`。
- `patches/loopctrl/` は197ファイルが1つのフォルダに並ぶ。workflowと `mac-cases.json` が実行する検査は7本（＋それらが取り込む組み立ての連鎖）。どこからも参照されない `check_*.py` は21本（調査の一覧）。
- nativeのコアに使われていない関数・マクロは無い（gccの警告と名前の走査。生成物の1行だけ）。重複はある。
  - `NG2Ring.c`: 商品の行の証明5本（`structural_coverage`・`side_coverage`・`lower_side_coverage`・`bottom_door_coverage`・`bottom_entry_coverage`、46〜63行）は、行の条件・看板の合わせ方・番号・値段の読み方だけが違う。`binary_primary`・`binary_primary121` は1行、`binary_primary123` はその前計算だけが違う。`offer_alias_sweep`・`alias_sweep_cached121`・`alias_sweep_cached123` は呼ぶ関数だけ、`alias_sweep121`・`alias_sweep123`・`visible_sweep147` は呼ぶ関数・件数の上限・枠の検査だけが違う。
  - `NG2Navigation.c`: `ng2_*_stationary_zero` 5本（各17行）は、画面の条件と数値の条件の選び方だけが違う。
- 配布前の確認のうち、公開物の照合（認証なしの取得・SHA-256・タグ・完全ソースとcommitの一致）と、全受領画像でのSceneの新旧比較は、作業用フォルダのスクリプトで行ってきた（リポジトリに無い）。裏で回帰を起動すると Ctrl-C の試験が落ちる罠も、作業用の3行のスクリプトで避けてきた（[開発フロー](../development-flow.md) 手順3）。
- 文書: アプリの「開始」が入口（TEST165〜）になった後も、開発フロー・README・索引・試験資料に `sh run.sh` を入口とする記述、無いファイル（`test_126_managed.sh`）、古い件数（Swiftの5 checker。今は7）が残る。

### 過去の対策

- TEST143の整理（上）。規則「消える足場だけを対象にする試験は足場と一緒に消し、製品や残る道具も確かめている試験は残す」。今回もこの規則。
- 特例の整理（[TEST149計画](test149-shop-interior-and-flicker.md) 5節、[TEST162計画](test162-unsent-replan-mouth-wall-face.md) 8節）は、どの証拠で判断するかを変える作業で、試験の書き換えを1件ずつ判断する。今回の整理（結果を変えない）には入れない（8節）。

## 3. 詳細設計

### 3.1 A 使われていないファイルを消す

規則は1つ。**今の製品・試験・workflow・道具のどれからも到達しないファイルだけを消す。** 到達とは、次のどれかに当たること。

- workflow（`ci.yml`・`native.yml`・`release.yml`・`screens.yml`・`docs.yml`）・`mac-cases.json`・`run.sh` からの連鎖・`tools/`・`tests/`・`patches/loopctrl/test_*.py`・`apply_*.py`・`verify_package.py` が、ファイル名かモジュール名で参照する。実行時に組み立てる名前（`importlib.import_module('necroprobe.test%d')` など）と、globや一覧（`NG2*`・`*.h`・`check_*` の列挙）も参照に数える。
- 到達するファイルが参照するファイル（閉包）。
- 封印された一覧（`ngg2-manifest.json`・`ring_native_manifest.json`・`docs/r12-source-manifest.json`）に載っている。

対象:

| 種類 | 消す | 残す |
| --- | --- | --- |
| A1 旧い入口 | `necroprobe/test090.py`〜`093`・`096`〜`098`・`102`〜`109`（15本） | 入口の連鎖と試験が読む `testNNN.py` 27本、他の全モジュール |
| A2 実行されない検査 | 上の閉包の外にある `patches/loopctrl/check_*.py`（調査では21本）と、そこからしか使われないSwiftの試験・Cの試験台・画素の生成スクリプト | workflowの7 checkerとその連鎖、`check_ngg2.py`・`check_ngg2_rpc.py`（Pythonの試験が読む）、`apply_*`・`verify_package.py`・`source_checks.py`・`test_*.py`、製品（`ngg2/`・patch・manifest） |

消す一覧は、実装のときに閉包を機械で計算して確定し、[整理の記録](../validation/test169-cleanup.md)へ全部書く（消す直前のコミット `4ed78ae` から取り出せることも書く）。1本でも参照が見つかったファイルは残す。

変えないもの: `legacy/r12/` 40ファイル、G1（`ngg1.patch`・`source-manifest.json`）、`ngg2.patch`、直下の入口（`run.sh`・`test_126.sh`・`test_126_retained.sh`・`diagnose_startup125.py`）、`evidence/`・`analysis/`（試験と文書が読む）、試験（`tests/`・`patches/loopctrl/test_*.py`）は1本も消さない。フォルダの移動と名前の変更はしない（8節）。

### 3.2 B 同じ関数のコピーをまとめる

| 組 | 今 | まとめた形 | 引数で渡す違い |
| --- | --- | --- | --- |
| B1 商品の行の証明（`NG2Ring.c`） | `structural_coverage`（番号3）・`side_coverage`（4）・`lower_side_coverage`（5）・`bottom_door_coverage`（6）・`bottom_entry_coverage`（8） | `pair_coverage(rule, …)` と規則の表5行 | 行の条件の関数、看板の合わせ方（72px／下揃え）、番号、看板がちょうど2枚のときだけか、値段の読み方（横の入口だけ別） |
| B2 対象の探索 | `binary_primary`・`binary_primary121`・`binary_primary123` | 1つの本体と、同じ名前・同じ引数の薄い3関数 | 上界の求め方（キャッシュの有無）、候補の絞り込みの前計算の有無 |
| B3 別の行の掃引 | `offer_alias_sweep`・`alias_sweep_cached121`・`alias_sweep_cached123` | 1つの本体 | 上のどの探索を呼ぶか |
| B4 掃引の準備 | `alias_sweep121`・`alias_sweep123`・`visible_sweep147` | 1つの本体 | 上のどの掃引か、件数の上限（4／2）、枠の検査の関数 |
| B5 静止の証明（`NG2Navigation.c`） | `ng2_clear_singleton_stationary_zero` など公開5関数 | 共通の `stationary_zero_proof` と、公開5関数（名前・引数は同じ） | 数値の条件（単独／複数／どちらか） |

守ること:

- 式・比較・評価の順（`&&`・`||` の短絡を含む）・戻り値・書き込む項目と順をそのまま移す。浮動小数の式は1文字も変えない。
- 公開している関数の名前・引数・構造体の並び・番号（policy・board mode）・失敗の印・試験用の切り替え（`NG2_TEST_*` 13個）を変えない。`apply_ngg2.py` が探すバイト列（`exposed_cursering_image_price_v3`・`lower_entry=w->policy_version==17`）と、試験が文字で読む箇所（`binary_primary(rgba,NULL,out,&out->rows[0])` の4引数、`NG2_TEST_WITHOUT_RING_PRICE_ROW` の `#ifdef`）を残す。
- B1の `bottom_entry_coverage` は「余分な看板」を数えないが、看板がちょうど2枚で2枚とも選ばれるので数えても0。共通の本体で数える形にして同じ結果になることを、差の表に書いて確かめる。
- B2は探索の内側のループ。本体は `static inline` にし、違いは定数の引数で渡す（呼び出しごとの分岐を増やさない）。処理時間を合成画像と実画像で前後を測り、遅くなっていないことを確かめる。
- 似ているが同じでないものはまとめない（8節）。

結果が同じことの確かめ方（どれも変更前のコア `4ed78ae` と比べる）:

1. **全受領画像での差分。** 受領した全ラン（作業用377ランと非公開リポジトリ110ラン）の保存画像のうち商品が写る全画像で、商品判定の結果の構造体（`NG2RingResult`）の全バイトを新旧で比べる。差0件。
2. **まとめた関数を通ったことの確認。** 上の画像と関連の試験で、まとめた本体の各行が実行されたかを計測する（gcov）。実画像が通らない枝（例: 番号8）は、その番号の出力を固定している既存の試験が通ることを示す。どちらも通らない枝があれば、まとめる前後のコアを同じ合成の入力で比べる確認を足す。
3. **商品の実画像コーパス**（346枚・345ラベル）: 違反0・逆転0・変化0。
4. **受領トレースの再生**（377ラン）: TEST168の結果とバイト単位で同じ。
5. **関連の回帰**（Ring・Navigation・制御・層の試験）を基準と比べ、新しい不合格0。全試験はCI。
6. **2つのコンパイラ**（gcc・clang）で1を行う。
7. 製品Runtimeの手元のビルドと4場面、アプリの周回の試験30件。

### 3.3 C 配布前の確認を道具にする

| 道具 | 内容 | 今まで |
| --- | --- | --- |
| C1 `python3 tools/release.py published` | 宣言したタグの3ファイルを認証なしで取得し、SHA256SUMS・IPAのbuild番号・完全ソースと宣言のcommitの全ファイルの一致・タグの指すcommitを確かめる。`--from <フォルダ>` で取得済みのファイルを確かめる（試験用） | 作業用の `after.sh`・`verify163.py` |
| C2 `python3 tools/real_corpus.py scenes --core <新> --baseline-core <旧> <フォルダ…>` | 受領ランの全保存画像を2つのコアで判定し、Sceneの全バイトが違う画像を挙げる（マス・保護・商品・状態の違いの数） | 作業用の `sd.py`・`sd2.py` |
| C3 `tools/regress.py` | 起動時にSIGINTの扱いを既定へ戻す（裏で起動しても Ctrl-C の試験が落ちない） | 作業用の `fg.py` で包む |

商品のコーパスとトレースの再生は既に道具がある（`goods_corpus.py --baseline-core`、`replay_trace.py corpus`）。開発フローの手順に、配布前に使う命令をまとめて書く。手元のSwiftでの代替の確認（Runtimeのビルド・周回の試験）は、作業環境のSwiftに依存するので道具にしない（判定はmacOSのCI）。

### 3.4 D 文書を今に合わせる

- 開発フロー: 受領・依頼・入口の記述をアプリの「開始」と「記録を送る」に合わせる（iSHは予備）。古い節（2026-11-10の「最新の運用方針」、TEST116専用の節）は、今も効く決まりだけを残して見出しを直す。配布前の確認の命令（C）を手順に入れる。
- README: TEST126・132・133の残り、無いファイル（`test_126_managed.sh`）、「iSHのCLIで実行」など今と違う記述を直す。
- 索引（`docs/context.md`）: アプリの周回（`NG2Loop*`・`check_loop165.py`・`screens.yml`）の行、整理後の道具。初期読込は16,384バイト以下のまま。
- 試験資料・規則・台帳の頭: 「Swiftの5 checker」→7、statusに無いものを指す記述、`docs/device-tests/README.md` の冒頭の「最新: TEST-033」。
- AGENTS.md はユーザーの指示の写しなので変えない。台帳・過去の計画・レビュー・`docs/archive/` は変えない（消したファイルへのリンクだけ、整理前のコミットのURLへ直す）。

## 4. テスト影響範囲

- A: 試験は消さない。消すファイルを開く試験が無いことを、閉包の計算と、消した後の全試験（CI）で確かめる。macOSの7 checkerが同じcase（`mac-cases.json` は不変）で合格することを配布の試し運転で確かめる。
- B: Ring・Navigationを読む全試験（`tests/test_native_*`、層の試験、`patches/loopctrl/test_generated_constants.py`）。試験の期待値は1つも変えない。
- C: `tests/test_release_tool.py`・`tests/test_real_corpus*.py`・`tests/test_regress_tool.py` に足す。既存の試験は変えない。
- D: `tools/check_docs.py`（リンク・初期読込量・版の名前・修正記録の索引）。
- `tests/baseline.json`: 足した試験の行だけ更新する。

## 5. 新規テストケース

A・B・Dは挙動を変えない整理なので、既存のGreenと不変の検査（3.2の1〜7、製品の差の一覧）で確かめる。Cは新しい振る舞いなので、実装前にRedを見る。

| 道具 | 試験 |
| --- | --- |
| C1 | 作り物のIPA・完全ソース・SHA256SUMSと作り物のリポジトリで、合格する組／SHAが違う／完全ソースのファイルが1つ違う・足りない・余分／IPAのbuild番号が違う／タグが別のcommit を、それぞれ理由つきで断る |
| C2 | 作り物のランと、1マスの読みだけが違う2つのコア（試験用の写し）で、違う画像だけを挙げる。同じコアなら0件 |
| C3 | SIGINTを無視にした親から起動しても、子の試験でSIGINTが届く |

## 6. 実装順

1. 変更前のコアを作業用に取り出し、3.2の1の差分の道具と基準（新旧が同じコアで0件、1か所壊した写しで差が出ること）を作る。
2. B1〜B5を1組ずつ直し、組ごとに1の差分と関連の試験を通す。
3. A: 閉包を計算して一覧を確定し、消して記録を書く。
4. C: 試験（Red）→実装。
5. D: 文書。
6. 全部が止まった状態で、3.2の3〜7と関連の回帰、封印の更新、`check_docs`。
7. 独立した差分レビュー1回（設計・網羅・安全・一般化）。指摘は1件ずつ採否を決める。
8. 配布（prepare→試し運転→approve→公開物の照合。照合はC1で行う）、実機試験の依頼。

2〜5はファイルが重ならないので並行できる。回帰と比較は、ファイルの編集が全部止まってから行う。

## 7. コミット前テスト

- 3.2の1〜7（B）。
- 関連の回帰（`tools/regress.py`、基準と比べて新しい不合格0）。足した試験は合格、変更前のコードでRed。
- 製品の差（`tools/release.py product --since test168-build5053`）が、Aの削除・`NG2Ring.c`・`NG2Navigation.c`・封印の一覧だけ。`legacy/r12/` 40ファイルと保護されたnativeの他のファイルは不変。
- 封印（`apply_ngg2.py --seal`・`verify-sources`）。`tools/ring_native` は変えないので、iSH用の補助プログラムは作り直さない。
- `tools/check_docs.py`。初期読込16,384バイト以下。

## 8. スコープ外

- **特例の整理**（TEST149計画5節・TEST162計画8節）。どの証拠で判断するかが変わり、個別の境界を固定した試験を1件ずつ書き換える判断が要る。実機の結果を見ながら別の計画で行う。今回は結果を変えない整理だけ。
- **`NG2Controller.c`（12,846行）の分割**。ファイルを分けると、コアを自分で組み立てる試験81本・Swiftの検査・Xcodeの構成を同時に変えることになり、結果を変えない確認の範囲が広がる。得るものは読みやすさだけなので見送る。
- **番号つきの名前の付け替え**（`binary_primary121`・`test_126.sh`・`necroprobe/test126.py` など）。試験が文字で読む箇所と、入口が照合する版の文字列に結びついている。
- **`patches/loopctrl/` のフォルダ分け**。workflow・`mac-cases.json`・検査の中の一覧・試験が直にパスを持つ。macOSでしか確かめられない変更が増える。
- **意図して別に持っているコピー**: 制御の側の商品の証明（Ringの証明を独立に確かめる）、`NG2ShopPriceGeometry.h` と `tools/ring_native/observe.c` と `necroprobe` の写し（補助プログラムは自分のフォルダだけで組み立てる。一致は試験が確かめている）。
- **似ているが同じでない関数**（Ringの対象なしの証明3本、`*_scene_row`、Navigationの `*_blur_motion`・`*_unit_motion`・`*_zero_scene`）。違いが判断の中身なので、まとめると読みにくくなる。
- **試験の補助の共通化**（`setUp` の重複、ctypesの写し）。試験は書かれた時点の構造体の並びを固定しているものがあり、まとめると何を固定しているかが変わる。
- **台帳の分割**（`docs/device-tests/README.md` 836KB、`docs/fix-records.md` 507KB）。文書の検査が1ファイルを前提にしている。
