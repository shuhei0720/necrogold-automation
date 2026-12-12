# TEST143 基準の監査（作成中、2026-12-13 日本時間）

整理の後の基準（`tests/baseline.json`）で不合格として記録されている行の理由を調べ、[基盤整理の計画](../plans/test143-foundation.md)3.3の4つに分ける。基準に載っていることは改善完了の扱いにしない。この記録は監査の途中版で、最初に不合格になったコミットの探索が終わり次第、残りの分類を書き足す。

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

## 分類（探索の結果を待って書き足す）

- 凍結した過去の状態を固定する試験
- 後の一般規則・後の版の変更が置き換えた（コミットと計画）
- 説明がつかない（最上位モデルで切り分ける）
