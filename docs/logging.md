# 記録の観点と読み方

実機の1回の結果から、原因の特定・修正の確認・速さの測定までを手元で行うための記録を、問いごとに整理する。追加・見送りの経緯は [TEST143基盤整理の計画 3.5](plans/test143-foundation.md) と [トレースの計画](plans/test142-replay-trace.md)。生の受領物はGit外（非公開の保管先）に置く。

## 受領物に入るもの

| 記録 | 中身 | 場所 |
| --- | --- | --- |
| 終了記録 | 停止理由・最終状態・`controller.trace`（制御のトレース）・`controller.environment`（端末状態） | `records/record-NNNN-terminal.json` |
| 開始・途中の記録 | 版と起動条件、checkpoint、継続の封印 | `records/record-NNNN-{session,checkpoint,continuation_seal}.json` |
| 画像 | 停止・商品・リスタート判断（2面目以降）・比較の基準・直近の取得（24枚前後） | `images/capture-NNNNNN.png` と `record-NNNN-frame.json` |
| 連続試運転の索引 | 各回の結果・停止理由・リスタート数・移動数・ZIPのSHA-256 | `campaign-index.json` |
| 返却フォルダ | 上の全部と、周ごとの場面の番号（人が見たこと）・版。上限の区切りで自動で次の周へ進んだ実行は `continued` に理由が入り、場面は聞かれない | `runtime/session/<id>/session.json` |

## 問いと記録

| 問い | 使う記録 | 道具 | 状態 |
| --- | --- | --- | --- |
| 何が起きたか | トレースの全呼び出し・全観測の判定と直後の状態 | `replay_trace.py timeline` | あり |
| なぜ止まったか | 停止理由・最後の64〜128観測の画面・保存状態からの再生。理由を決めた呼び出しと確定した呼び出しで実行されたC行 | `replay_trace.py replay`・`explain` | あり |
| 止まらない誤りはどの画面で決めたか | 各面の最初の操作とポーズの画面（終了まで保持） | `replay_trace.py decisions` | TEST143の配布物から |
| 画像の判定は正しかったか | PNGと全観測の判定 | `tools/real_corpus.py` | あり |
| 確認に使った画像を次の入力の参照にしても続くか | 連続する入力の前後のPNGと実機の結果 | `tools/real_corpus.py chain --core DIR [--baseline-core DIR] ZIPDIR…` | あり。誤った結果だけが失敗、見失い・未確認は報告（参照が更新されない最悪の仮定での値） |
| 直せば進むか・成功を壊さないか | 受領済み全トレースの再生 | `replay_trace.py corpus` | あり。状態の大きさが変わるコアでは再生できない（下記） |
| 速さ・到達率 | 終了記録の結果・停止理由・時刻・移動のACK時間・取得数・端末状態 | `tools/device_report.py` | あり |
| どの版・どんな端末状態か | 版はsession記録。端末状態は終了記録の `controller.environment`（iOS・機種・発熱・省電力・CPU数・メモリ・起動からの時間・ビルド番号） | 同上 | TEST143の配布物から（macOS CIと実機は未確認） |
| 人が何を見たか | 返却フォルダの場面の番号 | `run.sh` | TEST143の配布物から |

## トレース

終了記録の `payload.controller.trace` に、raw DEFLATE＋base64で入る。上限は終了記録全体で512KiB。収まるまで段階を下げる（0: 古い方の保存状態とそれ以降の全画面、1: 新しい方、2: 画面なし）。どの段階でも全呼び出し・直近512観測の判定・判断の画面は入る。診断専用で、端末上では誰も読まない。

- 第1版（build5025）: 呼び出し・観測の記録・画面の列・保存状態。
- 第2版（TEST143の配布物から）: 判断の画面を追加。面（リスタート回数が同じ間）ごとに、最初の操作を出した時点とポーズを出した時点の最新の観測を、判定・直後の状態・縮小像（224×104の濃淡）と一緒に、新しい32件まで終了時まで残す。ヘッダの116・120・124 byte目が、判断の総数・書いた件数・1件の大きさ。配置は `NG2Controller.h` の注釈が正本。

読み方（`<ZIP>` は受領した回のZIP）:

```sh
python3 tools/replay_trace.py timeline <ZIP>
python3 tools/replay_trace.py decisions <ZIP> --out <フォルダ>
python3 tools/replay_trace.py replay <ZIP>
python3 tools/replay_trace.py explain <ZIP> [--call N]
python3 tools/replay_trace.py corpus <ZIPかフォルダ>...
python3 tools/device_report.py <ZIPかフォルダ>... [--json]
```

`decisions` の取得番号は `images/capture-NNNNNN.png` の番号と同じ。PNGが残っていればそれが原寸の画面で、無ければ `--out` に書いた縮小像を使う。`replay` は今のコアで再生する。記録した版のコアで再生する場合は、その版のsourceの `patches/loopctrl/ngg2` を `--core` に渡す（状態の大きさが違うコアは拒否される）。

`explain` は、停止理由を決めた呼び出しと、制御が終了状態になった最初の呼び出しについて（同じなら1つ）、実行された `NG2Controller.c` の行と関数を出す。理由が先の呼び出しで記録され、後の呼び出し（ポーズ画面など）で `terminal(p,now,p->s.reason)` により確定することがあるため、2つを分けて出す。`--call N` で任意の呼び出しを指定できる。作り方: コアを `gcc --coverage` で作り、別プロセスで「その呼び出しの前まで」と「その呼び出しまで」を再生し、`gcov` の行の回数の差を取る。行の回数なので、`if(条件)finish(p,now,NG2_REASON_BEAT);` のような1行は条件が偽でも数えられる。そのため停止理由の名前（呼び出し後の状態の `reason`）を含む行を「この理由を名指す行」として先に出し、他の理由の行は「条件が偽だった可能性がある行」として分ける。gccとgcovが要る（Linuxのgcc 13で確認。macOSは未確認）。TEST143の実機2件では、記録した版のコアで、理由を決めた呼び出し（`cycle_failure(…SCREEN)` と `cycle_failure(…CAPTURE)`）と確定した呼び出し（`terminal(p,now,p->s.reason)`）を示した。

`corpus` は、渡したZIP・フォルダ（`test-126-*.zip` と `record-*-terminal.json` を探す）の全トレースを1つのコアで再生し、回ごとに `same`（全呼び出しの結果・命令・状態が記録と一致）か、最初に違った呼び出しを出す。トレースの無い回は `no trace`。記録した版のコアで全回が `same` になることを確かめてから、変更後のコアで再生し、最初の違いが意図した変更の場所かを見る。違い・再生不能・読めない回があれば終了コード1。

制約: 保存状態は制御の構造体そのものなので、構造体の大きさが変わったコアでは旧トレースは `not replayable`（`controller layout differs`）になる。TEST143の修正後のコアは保存状態が40 byte大きく、TEST143の実機トレース2件は今のコアでは再生できない。この場合、画像の判定の変化は [実画像コーパス](../tools/real_corpus.py) で、制御の変化は合成世界の試験で確かめる。

`device_report` は終了記録から、回ごとに結果（商品確認まで到達したか）・停止理由・リスタート数・移動数・入力数・開始から終了まで・最初の移動まで・1移動あたりの時間・ACK時間（平均・最大）・取得と破棄の数・ビルド番号・トレースの有無を出し、最後に到達率と停止理由の内訳をまとめる。版・記録の形式・profileが混ざっている、または端末状態の有無が回で違うときは警告する。終了記録が無い・読めないZIPがあれば終了コード1。

## 見送ったもの

- checkpointへのトレース保存: 1回約0.36MBが保存の予算（native契約の対象）に乗る。終了記録が無い回は直近5受領の21回で0件。発生したら再検討する。
- PNGの保存規則の変更: 保存の枠と手放す順をSwiftの複数の仕組みが共有しており、変更の影響が広い。1面目の却下と、採用した面の歩き始めの画面はPNGに残らないことがあるため、トレースの判断の画面で補う。縮小像で判定の正否を決められない例が出たら再検討する。
- 色つきの縮小像: 制御へ渡す画面の形式（ABI）の変更が要る。濃淡の縮小像で壁の配置と明るい壁は読める。
- 停止しても次の周へ進む試験専用モード: ユーザー判断で入れない（2026-12-12）。
