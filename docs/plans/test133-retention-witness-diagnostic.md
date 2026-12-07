# TEST133: 回復時の属性差異を特定する診断

更新: 2026-12-07（日本時間）。基準は公開TEST126/build5010、CODE `afd5d62ff1d1c672c18684ca2ef950dce3432a7b`。

## 実機の事実と目的

19:42の実機画面で `recovery_scan_failed_invalid_retention_changed` を受領した。取得・展開は成功し、ゲームは未開始。TEST132の失敗理由表示は動いたが、accepted128件の整理完了は未達である。今回のエラーはaccepted処理の元directory、隔離directory、残存fileの三つの比較に絞れる。どの対象・属性が変わったかは未確定。

通常のrename/unlink後のdirectory ctimeは既に比較対象外で、旧fresh-process試験も通っている。fileの読取はO_RDONLYでatimeを比較しない。コンテナ移送・inode/ctime変化は候補に留め、実機原因と断定しない。

## 限定変更

既存の拒否判断を保持し、三箇所の失敗理由だけを対象と属性差分へ分ける。field順はdev/ino/mode/bytes/ctime_s/ctime_ns/uid/nlink、差分を二桁hexのbitmaskへ写し、`retention_active_diff_XX` / `retention_quarantine_diff_XX` / `retention_file_diff_XX` とする。directoryは従来どおり最初の三fieldだけを比較し、fileは従来のcanonical全属性比較を維持する。fileのmask0でも元の比較が失敗していれば拒否する。

Runtimeの既存64byte以下ASCII reasonとread-only prepareを利用し、入力・削除権限やAPI/payloadを増やさない。値、path、UUIDは表示しない。inode/ctimeの無視、現在値でのplan再作成、強制削除、期限延長は行わない。HandoverStore、C/Core、Ring、R12、ゲーム処理は保持する。

## 期待値と検証

実producerによるaccepted journalを使い、元directoryのmodeだけ、隔離後directoryのmodeだけ、残存fileのctimeだけを実FSで変更する。変更をOSのstatと全bytesで確認し、別processのreconcileが対象・差分を正しく報告し、記録を保持してstartを拒否することを確認する。固定5010のgeneric理由で各一つの意味assertion Redを先に取得し、compile/準備失敗をRedに数えない。

新3件を既存43件へ追加し、既存case/assertを保持する。関連storage scopeはnative151、host11、実Python3.9の52を検証し、独立差分レビューを一回行う。native変更のため実IPA・完全source・実compiler/profile3・全9Mach-O・固定配布を照合する。無関係な合成world/全ゲーム故障集合は追加しない。

## 実機の次工程と未確認

これは診断改善であり、整理の修復成功とは扱わない。新IPAへ更新し、既存5010の同一bytesのclientでread-only prepareを照会して、対象と差分項目を受け取る。新ゲーム・新しい整理要求・全画像の追加退避をこの診断から開始しない。実機のfieldを特定した後、publicationに結び付く証拠を基に必要な回復策を別に決める。現在の資料だけで古いplanを無条件に更新しない。
