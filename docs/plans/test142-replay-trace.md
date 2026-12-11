# TEST142: 停止を手元で再現できる記録（再生トレース）

2026-12-11〜12（日本時間）。状態: 実装と独立レビュー3周の指摘対応まで完了（§9、3周目はP0・P1なし）。手元のCIホスト全7ステップ合格。CI・IPA・iPhone上での記録は未確認。大きな契約・構造変更として [開発フローの8工程](../development-flow.md) に従う。

## 1. 概要

2026-12-10にユーザーへ「停止したときの記録を増やす」「配布前に制御全体を手元で再生する」と約束したが、build5021まで入れていなかった。今回の版（TEST142の配布物）から、各runの最終記録（terminal record）の `controller.trace` に、制御（NG2Controller）への全入力と、停止直前を同じ入力から正確に再生するための材料を入れる。

- 呼び出しの全記録: 制御の状態を変える公開関数28種の呼び出し（引数・時刻・戻り値）を、最大8192件の輪で残す。毎拍のtickも含む。
- 画面判定の全記録: 観測（observe系・restart_yield_goods）ごとに、Sceneから署名を除いた全項目（状態・金壁・商品・全230マスの種類と保護・指紋・拍）と、署名のハッシュ、観測直後の制御状態を最大512件残す。
- 停止直前の再生材料: 64観測ごとに制御の内部状態（約726KB、ポインタなし）を2つまで保存し、直近128観測の署名（1枚23296B）を残す。保存した状態から後の全呼び出しを同じ順で与えると、停止までを手元で再生できる。
- 容量: 端末ではzlibで圧縮し、spoolの残り容量に収まる最も詳しい段階を選ぶ。収まらなければトレースなしで従来どおり保存する。保存失敗の経路は増やさない。

この記録は診断専用で、入力・移動の功績・回復・商品判定・停止判断のどの権限にもならない。制御はトレースを読まない。

## 2. 背景

TEST139〜142の停止解析では、保存画像24枚（約22キャプチャおき＋末尾約12枚）と停止理由・コマンド履歴だけが手元にあった。次の情報がなく、原因を画像からの推定で補った。

- 保存画像がないキャプチャで、各マスがどう判定され、制御がどの状態だったか（例: TEST142の1周目は取り消しの経路が未特定のまま）。
- 停止の数秒前からの拍・観測・判定の時系列。
- 修正候補を同じ入力で検証する手段。実画像コーパスは画像単位の判定しか確かめられず、制御全体の流れは合成worldだけで試験していた。

署名の大きさは受領画像312枚で計測した。zlib圧縮で中央値5.8KB（最大8.7KB）、連続する2枚の差分なら中央値2.0KBだった。Sceneの署名以外（マス・保護）は1枚あたり約50Bになる。1runはおよそ150〜220キャプチャ、10〜16秒。

## 3. 詳細設計

### 3.1 C（NG2Controller.c / .h）

- `struct NG2Controller` の最後に `NG2Trace *trace` を追加する。create時に別にcallocし（約5.5MB）、失敗したら記録なしで制御は従来どおり動く。destroyで解放する。既存のメンバーの位置は変えない。
- 内部状態の保存は `offsetof(struct NG2Controller, trace)` までのバイト列とする（trace自体とそのポインタは含まない）。NG2Controllerはポインタを持たないPODで、可変のグローバル状態もない（確認済み）。
- 状態を変える公開関数28種（create/create_cycle、observe/observe_at/observe_irregular_at、tick/begin/complete/cancel、cycle_* 7種、irregular_* 5種、enable_* 4種、restart_yield_goods/permit、continuous_finish）は、本体を `static impl_...` に移し、同名の公開関数が本体を呼んでから記録する。公開関数の中から別の公開関数を呼んだ場合（observe→observe_at、tick→cancel など）は深さで判定し、外側の1回だけを記録する。const関数（status、*_status、restart_yield_ready、preparation_epoch、events など）は記録しない。
- 呼び出し記録（80B）: 通し番号、種類、戻り値、観測番号・構造体番号、引数7個（宣言順。時刻を含む）。tickが入力を出したときは、その入力のid・種類・向きと、入力（`NG2Command` 80B）全体のFNV-1a 32ビット照合値も残す。
- 観測記録: 呼び出し番号、種類、署名のFNV-1a 64ビットハッシュ、署名を除くNG2Sceneのバイト列、直後の `NG2ControllerStatus`、不規則観測（`NG2IrregularObservation` 288B。observe_irregular_at以外は0）。毎コマの入力は観測と同じ寿命で残す。
- 構造体入力: 分類ジョブごとに1件の `NG2RingResult`（cycle_assess、irregular_ring_settled）を最大16件の輪に残す。
- 内部状態の保存: 観測の通し番号が64の倍数のとき、その観測を処理する前の状態を保存する（2つまで）。署名の輪は128件で、古い方の保存状態から最新までの観測を必ず覆う。
- 書き出し `size_t ng2_controller_trace_export(const NG2Controller*, int32_t level, uint8_t *out, size_t capacity)`: 必要なバイト数を返し、`out` と容量が足りるときだけ書く。段階0は古い保存状態＋以後の全署名、段階1は新しい保存状態＋以後の全署名、段階2は保存状態と署名なし。呼び出し・観測・構造体入力の輪は全段階で全件入れる。保存状態の後の呼び出し・観測・署名・構造体入力が1つでも輪から消えていれば、その状態は使わず次の段階に下がる。先頭の段階欄には実際に書いた段階を入れる。
- 書式（リトルエンディアン）: 128Bの先頭（`NG2TRACE`、版1、段階、各構造体の大きさと署名の位置、総数と書き出し数、保存状態の呼び出し番号）→呼び出し→観測→署名（直前の観測の署名との差分。差分かどうかの印付き）→構造体入力→保存状態。

### 3.2 Swift

- `NG2CycleSpool.terminalRecordLimit`（読み取りだけ）: terminal recordが他のrecordの取り分を使わずに使える上限。irregularのfinal budgetがあるときは、そのbudgetのterminal分（512KiB）。ないときは、final budget全体のterminal以外（PNGのmetadata・manifest・受領）を先に取り置いた残りで、512KiBを上限とする。terminal record保存後・内容封印後・凍結後は0。
- `persistCycleTerminal`: admission（controlQueue。制御への全呼び出しと同じqueue）で段階0〜2を書き出す（`ng2_controller_trace_export`）。persistenceQueueでは、このrunのframeを保存した後に `terminalRecordLimit` を読み、`NG2ReplayTrace.entry`（NG2CycleSpool.swift。spoolの試験から直接呼べる。spoolを単独でコンパイルする試験があるため、Foundationと `[String: Any]` だけで書き、大きさはspoolが書くのと同じ符号化（キー順・スラッシュ非エスケープ）で実際の保存内容を測る）が、書き出しの先頭が示す段階ごとに1回だけ、詳しい段階から順にraw deflate（`compression_encode_buffer`、`COMPRESSION_ZLIB`）で圧縮してbase64にし、本文全体の正規JSONの大きさ＋封筒分1KiBが上限に収まる最初の段階を `controller.trace` に入れる（`schema: ngg2-replay-trace-v1`、`level`、`encoding: deflate-raw`、`raw_bytes`、`raw_sha256`、`compressed_bytes`、`limit_bytes`、`data_base64`）。どれも収まらなければ `{schema, level: 3, omitted: no-room|no-trace, limit_bytes, candidates}` を入れ、その短い記録も収まらなければ `trace` キー自体を入れない。
- 予約（`reserveCheckpoint`）は変えない。計画時の「候補つき予約」はやめた。容量の判定を、他のrecordの取り分を使わない上限（上記）と本文の実測だけで行えば、保存の失敗の経路が増えないため。トレースはterminal record 1件の中だけに入り、record数・frame・PNG・manifest・受領・continuation sealの容量は変わらない。ディスクの予約（`checkSpace`）はmetadataの上限全体で既に取っているため、recordの大きさで変わらない。
- checkpoint record・HTTP report・continuation sealには入れない。

### 3.3 iSH・手元の道具

- iSHの検証（`validate_controller`）は `controller` の未知キーを許すため変更しない。record 1件2MiB・合計4MiBの上限内で、分割取得（64KiB単位）もそのまま使える。
- `tools/replay_trace.py`（新規）: 受領ZIPのterminal recordからトレースを取り出し、ハッシュを照合して展開する。
  - `timeline`: 呼び出しと観測の時系列（時刻、観測ごとのマスの変化、制御の状態・理由・位置、入力と結果）を表示する。
  - `replay`: 製品と同じCをこの機械でコンパイルし、保存状態を読み込んで以後の呼び出しを同じ引数で与える。各観測の直後の制御状態を記録と比べ、最初の不一致を報告する。

## 4. テスト影響範囲

- 製品C: 全公開関数の入口が変わるため、制御の全単体試験（tests/test_native_*.py）を製品のcoreで回す。挙動は変えないので、結果は変更前と同じでなければならない。
- 速度: 観測1回あたり約24KBのコピーとハッシュ、64観測ごとに約726KBのコピーが増える。controlQueueの処理時間への影響を合成の計測で確かめる。
- Swift: spoolの予約とterminal recordの保存経路が変わる。macOSのCIでだけコンパイル・試験できる。
- 記録の大きさ: 通常のrunでterminal recordが12KB程度から数百KBに増える。spoolのmetadata上限2MiB、irregularのterminal上限512KiB、iSHのrecord上限2MiB/合計4MiBの範囲内に収める。
- CIのsource同一性（build5021との差分）、host jobの対象ファイル一覧、native manifestを更新する。

## 5. 新規テストケース

- C（`tests/test_native_replay_trace142.py`）
  - 公開関数28種がそれぞれ1件ずつ記録され、入れ子の呼び出しは記録されない。
  - 観測記録のSceneバイト列・署名ハッシュ・直後の状態が、渡したScene・実際の状態と一致する。
  - 輪の上限（呼び出し8192、観測512、署名128、構造体16）を超えても古いものから捨て、総数は正しい。
  - 64観測ごとの保存状態が、その観測の直前の状態と一致する。段階0/1/2で必要な要素が欠けた状態は使わない。
  - 書き出しの必要量と実際の書き出し量が一致し、容量不足では何も書かない。
  - 再生: 合成world（既存の結合試験の道具）で制御を動かしたあと、書き出したトレースから保存状態を読み込んで再生し、各観測直後の状態が記録と全件一致する。
  - トレースがcalloc失敗で無効でも、制御の結果が有効時と同じ。
- Python（`tests/test_replay_trace_tool142.py`、Cコンパイラなし）: 書式の解析、差分署名の復元、ハッシュ・長さ・符号化・切れ・余分なバイトの拒否、省略理由の表示、受領ZIPの構成からの読み出し。
- 端末の形（raw deflate・base64・terminal record・run ZIP）にした合成worldのトレースを、CLIの `replay` で再生して不一致0件。
- Swift（macOS CI）: 実際のcycle run（`current_published`/`current_unpublished`）のterminal recordに `controller.trace` があり、512KiB以内で、展開した長さ・SHA-256・先頭（`NG2TRACE`、版1、段階、最初の呼び出しがCREATE_CYCLE）が記録と一致すること。spoolの `terminalRecordLimit` が、final budgetなしで512KiB、terminal保存後と封印後は0であること。
- Swift spool（`terminal_trace_room`）: 段階の降格、上限ちょうどで入り1バイト超で下がること、同じ段階は1回だけ試すこと、省略記録（no-room/no-trace）と記録も入らないときのキーなし。残りが512KiB未満のspoolとirregularのfinal budget（episode中は0、解放後512KiB）で、上限いっぱいのトレース入りterminalが保存でき、その後のPNG・384KiBのmanifest・受領も保存でき、spoolが凍結しないこと。
- Swiftの型検査（手元）: Swift 6.0（Linux）で変更前後の同じ代替型を使い、型検査の誤りの一覧が変更前後で同じであること（macOSのCIの代わりではない）。

## 6. 実装順

1. Cのトレース（輪・入口の記録・保存状態・書き出し）と単体試験（Red→Green）。
2. 手元の道具（展開・時系列・再生）と再生試験。
3. Swift（spoolの予約・上限、runtimeの段階選択）とmacOS試験。
4. CIの一覧・manifest・文書の更新。
5. 独立レビュー（設計・網羅・安全）、指摘の修正。
6. host stepsを手元で全実行（`tools/ci_host_local.py`）→CI→IPA照合→固定Release→実機依頼。

## 7. コミット前テスト

- 新規試験一式、制御の全単体試験（製品core）、TEST142の一般規則の試験、`tools/ci_host_local.py` の全step。
- spoolの試験は、手元のLinux（Swift 6.0、CryptoKit・Compression・JSONValueを動く代替に差し替え。代替と手順はまだリポジトリ外）でも実行する。今回はretention spoolの23ケース中17ケース（新ケースを含む）が合格し、Darwin専用の引き継ぎ処理を使う6ケースはLinuxでは動かない。macOSのCIの代わりではない。
- 変更前後で、既存の全単体試験の結果（合格/不合格の一覧）が同じであること。

## 8. スコープ外

- 保存画像の枚数・選び方（24枚）とspoolの上限値は変えない。
- 署名を全キャプチャ分残すこと（圧縮後もrunあたり約1MB必要で、terminal recordの上限を超える）。
- 再生結果を自動の配布条件にすること。今回の記録を受け取ってから、再生の一致を確かめたうえで配布前の確認に入れる。
- 停止そのものの修正（3周目のcampaign継続など、相談中の項目）。

## 9. 独立レビュー（1周目、2026-12-12）と対応

P0なし。指摘と対応:

- P1-1 不規則観測が16枠の構造体の輪を毎コマ使い、irregularのrun（実機のcampaignの全run）ではおよそ4回に3回、停止時に使える保存状態が残らなかった（150・700コマで段階0/1とも保存状態なし）。対応: 不規則観測を観測記録の中に移し、観測と同じ寿命にした。16枠は分類結果だけ。試験: 150コマのirregular runで両方の保存状態が残る。150・205・700コマのirregular runが段階1から差0で再生できる。
- P1-2 保存失敗を増やさないことの直接の試験がなかった。対応: 段階選択を `NG2ReplayTrace`（spool側）に移し、spoolの新ケース `terminal_trace_room` で境界と保存後の残りを試験した（§5）。Linuxで実行し合格。変異4種（取り置きなし・封筒分なし・段階の重複・episode中の上限）をすべて検出した。
- P1-3 輪が一周した後の保存状態からの再生試験がなかった。対応: 700コマ（呼び出し約1万件、分類結果17件）の通常runを段階0/1から再生し、差0・最終状態一致。
- P2-1 先頭の段階欄が要求した段階で、保存状態がないと段階0〜2が同じ中身になっていた。対応: 実際に書いた段階を書き、同じ段階は1回だけ圧縮する。
- P2-2 再生の道具が構造体の大きさを照合していなかった。対応: shimからこのbuildの大きさ10項目を出し、トレースの先頭と1つでも違えば再生しない。
- P2-3 再生で入力のid・種類・向きしか比べていなかった。対応: 入力全体の照合値を記録・比較する。
- P2-4 時系列表示で0の引数を省いて位置がずれていた。対応: 末尾の0だけ省く。
- P2-5（情報）観測1回あたり約72µs（x86 -O0）、停止時の書き出し約11ms・圧縮約12ms。iPhoneでの時間はTEST143で確認する。

Cの変異5種（観測の未記録・要求段階の記載・照合値なし・照合範囲の欠け・観測を構造体の輪に戻す）はすべて試験で検出した。

2周目（2026-12-12）: P0 1件・P1なし・P2 2件。

- P0-1 `NG2ReplayTrace` が `JSONValue`・`NG2CycleWire` を使っていたため、spoolだけをコンパイルするmacOSの試験（`check_handover_spool128.py`）がコンパイルに失敗し、IPAが作られないところだった。手元のLinux検査はretention spool（Wireを含む）とRuntimeの組み合わせだけで、spool単体の組み合わせを見ていなかった。対応: `NG2ReplayTrace` をFoundationと `[String: Any]` だけで書き直し、Runtimeは `NG2CycleWire.object(body)` で作った実際のpayloadに入れる。spool単体の組み合わせ（handover128）を手元で型検査し、spool内の誤りが0件（6b6eb10・887f2e3と同じ。ec304baでは14件）であることを確かめた。規則として [アーキテクチャ](../rules/architecture.md) に追加した。
- P2-1 Sceneなしの `observe_irregular_at` を再生できなかった。対応: 再生でSceneと観測をNULLのまま渡す（制御は観測をいったん保存するが、`observe_at` がNULLのSceneを退けると直前の観測へ戻し、その間に観測を読まない。Sceneありで観測がNULLの呼び出しは0として記録され、制御はNULLと同じく退ける）。試験を追加。
- P2-2 計画の状態欄を更新した。

3周目（2026-12-12）: P0・P1なし・P2 2件。

- P0-1の確認: spool単体の組み合わせ（handover128）の型検査で、spool内の誤りは887f2e3と同じ0件（ec304baは14件）。spool単体でコンパイルする試験は `check_handover_spool128` だけで、他の4試験はWireを含む。retention spoolの組み合わせを `git archive` から独立に作り、`terminal_trace_room` と `campaign_keep` が合格した。
- Runtimeの変更: 例外時は同じ `catch` に入り同じ失敗理由。トレースなしのpayloadは以前と同じbytes。大きさはspoolと同じ符号化の設定で、書き込むのと同じ辞書を測る。
- P2-1 再生道具のNULL Sceneの説明が制御の実際の順序と違っていた（結果は同じ）。対応: 説明を直した（上の2周目P2-1も同じ）。
- P2-2 Linuxでの確認には限界がある（`handover-platform` で止まるケース、RPCTypesの代用品）。実際のコンパイルの組み合わせはmacOSのCIが最初の確認になる。

CI #24（build5024、2026-12-12）: macOSのRuntime試験 `terminal_record_carries_controller_replay_trace` が失敗し、IPAは作られなかった。原因は試験の置き場所の誤り。この確認を入れた `current_published` は開始直後に取り消すため、spoolの準備より先に取消が届き、Runtimeは制御を作らず、terminal recordも書かない（`initializeCycle` は取消済みのrunで `start` を呼ばない）。製品の動作の誤りではない。対応: 確認を専用のケース `terminal_trace` に移した。runを取り消さずに開始し、fixtureの取得が画像を返さないためRuntimeが自らrunを止め、そのterminal recordに、制御の作成から始まるトレースがあることを確かめる。失敗した条件の名前と、記録の一覧・回収の状態をEVIDENCE行に出す。gatesの組み合わせ（Runtime・fakes・TEST116/131の補助を含むmain）を手元で型検査し、誤りが変更前と同じLinux固有の一覧だけであること（`fixtureLocked` の可視性の誤りを1件見つけて修正）を確かめた。
