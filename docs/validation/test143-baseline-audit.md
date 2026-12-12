# TEST143 基準の監査（2026-12-13 日本時間）

整理の後の基準（`tests/baseline.json`）で不合格として記録されている行の理由を調べ、[基盤整理の計画](../plans/test143-foundation.md)3.3の4つに分ける。基準に載っていることは改善完了の扱いにしない。81本の探索は全て終わった。判断が要る行（下の「最上位モデルで判断する行」）は、最上位モデルでの確認を待つ。

## 対象と方法

- 対象: 整理の後（7785ade）に不合格の68モジュール・164本（fail 103・error 9・skip 52）。
- 文面: `tools/regress.py <68モジュール> --results-only` で各試験の不合格の文面と、skipの理由を集めた。
- 履歴: 文面で説明がつかない81本（Git外の資料が要るものを除く全部）は、`tools/first_bad.py` で、その試験を書いたコミットから今までを二分探索し、最初に不合格になったコミットとその計画を出した。今の試験ファイルを古い製品に当てる問いは `--overlay` で調べた。

## 直したもの（2026-12-13）

| 区分 | 試験 | 原因 | 対応 |
| --- | --- | --- | --- |
| 製品の不具合 | `test_http_diagnostics` の時間切れの分類（1本） | 実機と同じCPython 3.9では `socket.timeout` が `TimeoutError` の仲間ではない。接続の時間切れが `io_error` になり、起動前のschema読み取りの再試行が効かなかった。追加した5a684a3（TEST044）から3.9で一度も合格していない | `necroprobe/protocol.py` で両方を時間切れとする（c33226e、[FR-143-HTTP-TIMEOUT-39](../fix-records.md)）。再試行の回数・期限は不変 |
| 試験の作りの遅れ | 古い記録の回復（`collection068`・`connect`・`export_batch` 7本・`results` 2本、計11本） | native-walk-v16（4f42d14）から、返事のprofileを毎回照合する。試験は記録の版の文字だけを古い版にし、代役のサーバーは新しいprofileで返事をしていた（古い版の電話はしない返事） | 代役も古いprofileで返事をする（`bind_legacy_api(record, server)`）。製品は不変で、v1〜v13の古い記録の回復が合格（3f0f367） |
| 試験の作りの遅れ | `paged_results` の期限（1本） | `_manifest` を包む関数が、4f42d14で増えた引数 `profile` を受け取らない | 全ての引数をそのまま渡す（3f0f367） |
| 環境の差 | `preflight` の重い読み込みの禁止（1本） | 試験がPYTHONPATHを置き換え、PYTHONPATHにあるPillow（CI・`.dev/deps`）が見えなかった。iSHではPillowが解釈系の中にあるので起きない | 呼び出し元のPYTHONPATHを後ろに残す。重いモジュールを読み込ませると今も不合格になることを確認（3f0f367） |
| ファイルの組の固定 | `stationary_texture085`（1本） | 写すファイルを当時の8個に固定。後の制御は、その後に増えたheaderを読む | 全てのC/Hを写す（3f0f367） |
| ファイル数の固定 | `hud_unit090`・`single_gold086`・`terrain_axis091`・`wait_entry087`（setUpClassで4クラス18本が未実行） | 「C/Hがちょうど8個」を要求。9個目が加わってから、4クラスとも1本も動いていなかった | 「8個以上」にした（3f0f367）。18本のうち17本が合格。残る1本は下の「後の一般規則」 |

## Git外の実機資料が必要（83本）

Git外の私有資料（TEST019〜059の受領画像・記録。`/workspace/analysis-evidence` など旧作業環境の場所）が要る試験。資料が無ければskip（52本）か、必須の資料として不合格（31本: `device_recording` 4・`native_controller` 5・`native_navigation` 12・`native_perception` 10）。非公開の保管先（`shuhei0720/necrogold-device-data`）にあるのはTEST139以降の受領ZIPで、これらの資料は無い。

## 分類の結果（81本）

| 区分 | 本数 | 内容 |
| --- | --- | --- |
| 直した | 19 | 上の「直したもの」（setUpClassの4クラスは1行ずつ数える） |
| 凍結した過去の状態の固定 | 3 | 下の表 |
| 一度も合格していない・説明済み | 1 | `native_beat` の対照計算 |
| 後の変更が置き換えた（計画の文と向きを確認） | 28 | 下の表 |
| 計画の範囲は合うが一行ずつの照合が未了 | 21 | 下の表。最上位モデルで確認する |
| 安全に関わる・説明がつかない | 9 | 下の表。最上位モデルで判断する |

「向きを確認」は、不合格の文面の差（例: 停止の理由17が0になった）が、最初に不合格になったコミットの計画に書かれた変更の向き（例: 停止せずに再観測する）と一致することを確かめた、という意味である。試験の全assertを新しい挙動へ書き直したわけではない。

### 凍結した過去の状態の固定（3本）

| 試験 | 最初の不合格 | 内容 |
| --- | --- | --- |
| `test_check_ngg2` `Test061PublicSelectionTests` の2本 | 6f44b40・ec823f9 | Runtimeの本文にある特定の文字列の出現回数（1回）を固定する。後の版で同じ文字列が増えた・消えた。TEST061の公開選択の状態を固定する試験で、今の製品の性質は調べていない |
| `test_native_proof_scheduling085`（setUpClass） | d9d5889 | TEST084のファイルのhashを固定する。ファイルが変われば必ず不合格になるので、クラスの試験は1本も動いていない（保護の役に立っていない） |

### 一度も合格していない・説明済み（1本）

`test_native_beat` `test_ties_even_positive_modulo_circle_and_candidate_math`: Cの `candidate()` は補正つきの和（`sum_add`）を使い、試験側の対照計算（Python `beat_sync._candidate`）は素朴な和を使う。周期がちょうど800msのとき、Pythonの頻度は1.2499999999999998で1.25に1ulp足りず、Pythonは棄却し、Cは受理する。製品が扱う周期は515〜530msで、この境界に当たらない。製品の後退ではない。

### 後の変更が置き換えた（28本）

| 最初の不合格（計画） | 試験 | 文面の差 | 計画の文 |
| --- | --- | --- | --- |
| afcb339（[TEST062](../plans/test062-device-cycle.md)） | `native_controller` 10本、`native_recovery` 1本 | 評価回数が1でなく2、移動の確定が来ない、3回UNKNOWNでの停止（10）に届かない | 「UNKNOWN/TWEEN後の確認は…2回目は元command periodの1/4以降、3回目は1period以降に取得開始した画像だけを評価する」。試験は短い間隔で画像を与える。TEST070で上限は8回へ変わった |
| d7b42b6（[TEST063](../plans/test063-unsent-deadline.md)） | `native_controller` の期限の等号と+1ns、`native_goal_world` の遅い準備 | 期限+1nsで停止（9）せず0。世界の試験は一つの準備中に新しい予約が来る形を表せない（`assert not self.blocked`） | 「元Dを超えた時だけ旧IDをLATE/not_sentで撤回し、新将来拍を既存post_move回復で選ぶ」 |
| 7e6b9ba（[TEST093](../plans/test093-opened-entry.md)） | `native_clipped_entry081` | 期限切れで停止（17）せず0 | 「開通確認済みの同じreason5/FLOOR…PARTIALだけを既存有限回復へ追加する」 |
| f1ddc78（[TEST077](../plans/test077-shop-visibility.md)） | `native_gate064`・`native_shop066` | 遠方の金壁の増加で停止（17）せず0 | 「既に開いた店で、遠方の金壁の可視増加を同IDへ」 |
| f9bcc3b（[TEST070](../plans/test070-cadence-lighting.md)） | `native_results` v13の能力での新規開始 | 開始しない | 「fresh新規だけv15へ移行」 |
| bf6aaed（[TEST117](../plans/test117-device-failures.md)） | `native_stationary_wait076`、`native_wait_diagnostics082` 2本 | 画面の変化（17）で停止せず0 | 「CLEAR READY後の一時不成立は未送信資格の撤回と再観測だけ」 |
| a565681（[TEST113](../plans/test113-device-failures.md)） | `native_full_footprint102` 1本、`native_open_edge109` 3本、`native_open_full108` 2本、`native_shop_controller102` 1本 | UNKNOWNのFULLで保持（HELD 7）・ポーズの予約でなく、追加観測（OBSERVE_MORE 3） | 「正常UNKNOWNのFULLを元の親期限・既再判定回数内の新しい独立sourceへDATA-only再取得する」 |
| e8c4bb8（[TEST108](../plans/test108-real-failures.md)） | `native_full_footprint102` 1本 | UNKNOWNで保持・画面の変化（7,5,17）でなく追加観測（3,0,1） | 「FULL追加観測は…直接Motion UNKNOWN/BLOCKED零を元D内の無入力待機へ渡す」 |

### 計画の範囲は合うが一行ずつの照合が未了（21本）

最初に不合格になったコミットの計画は、その試験が見る場面を変えると書いている。ただし文面の差がその変更の意図した結果かどうかは、試験と計画を一行ずつ照らしていない。最上位モデルで確認するまで、改善完了とも後退とも扱わない。

| 最初の不合格（計画） | 試験 | 文面の差 |
| --- | --- | --- |
| 8a54beb（[TEST072](../plans/test072-approach.md)） | `native_controller` の連続予約2本 | 新しい予約が出ない（(0,0)、(10,0)） |
| 47e695e（[TEST104](../plans/test104-shop-continuation.md)） | `native_partial_continuation095` 1本、`native_partial_reacquire098` 2本 | 保持（HELD 7）でなくHOLD（1） |
| 5db3148（[TEST118](../plans/test118-device-failures.md)） | `native_goal_world` 160回の固定目標、`native_unissued111` 2本、`native_unlocalized_passage092` 1本 | 6拍連続でなく9拍、旧IDの退役が起きない、予約が出る |
| 02d811e（[TEST119](../plans/test119-device-failures.md)） | `native_goods111` 2本 | 証明の方策の番号（policy）と被覆の値が違う |
| 97a8cbe（[TEST085](../plans/test085-verified-scheduling.md)） | `native_goal_world` 遅い取得 | 最後の値が0でなく1（遅れた確認からの回復と見られる） |
| bf6aaed（[TEST117](../plans/test117-device-failures.md)） | `native_clear_stationary095` 1本、`native_continuous_shop116`・`native_early_full116` 各1本 | 既知の移動・復号失敗でも開始が許される、MOVEの予約が出ない |
| a565681（[TEST113](../plans/test113-device-failures.md)） | `native_observation072` 5本 | 床の再観測の予約が出ない |
| 7974482（[TEST111](../plans/test111-device-failures.md)） | `native_closed_price_controller106` 1本 | 候補（1）でなく対象（2）。リスタートしない点は同じ方向 |

### 安全に関わる・説明がつかない（9本、最上位モデルで判断する）

| 最初の不合格（計画） | 試験 | 内容 |
| --- | --- | --- |
| 578a9ef（[TEST123 二つの看板](../plans/test123-two-sign-goods.md)） | `native_observed_shop_controller104`、`native_offer_controller105`、`native_offer_coverage104`、`native_offer_witness109` 3本、`native_ring114` | 価格の欠けた合成の店が陰性（3）になる。計画は二つの看板の新しい方策で「商品名・価格・登録種類は必須にしない」と書く。合成の店がこの方策に当たり、欠けた価格が「未観測の商品」に当たらないかを確かめる必要がある（未観測商品を陰性にしない規則） |
| b7dea6f（TEST142 移動判定の一般規則、2026-12-11） | `native_recovery_world` 2本（遅いカメラの東・鉄扉、左→上の曲がり） | 合成の世界で商品まで届かない。当時の計画・記録に記載がない。TEST142の規則（区画の一致による移動判定と、通路の壁の切れ目）を切った芯（`earlier_rules_core`）では2本とも合格する（2026-12-13確認）。b7dea6fが加えたのは区画の一致による移動判定。合成画像が新しい規則の前提を満たさないだけか、実機でも起きる後退かを切り分ける |

同じb7dea6fで、`native_single_gold086` のクレジットの試験1本（数の固定を直した後に動いた18本のうちの1本）も不合格。TEST142より前の規則の芯（`tests/native_layers.py` の `earlier_rules_core`）では6本とも合格する。これらを前の規則の芯へ移すか（[試験の規則](../rules/testing.md)の移し方）は、上の2本と合わせて判断する。

## 最上位モデルで判断する事項

1. 二つの看板の店で価格の欠けた例が陰性になること（7本）が、未観測商品を陰性にしない規則に反しないか。
2. TEST142の移動判定の一般規則で、合成の世界の2本が商品へ届かないことの原因と、`single_gold086` を含む3本の扱い。
3. 一行ずつの照合が未了の21本。
4. 数の固定を「ちょうど8個」から「8個以上」へ緩めたこと（4モジュール）の妥当性。
5. `native_beat` の対照計算の1ulpの差を、試験側の補正つきの和へ揃えるか、境界の例から外すか。
