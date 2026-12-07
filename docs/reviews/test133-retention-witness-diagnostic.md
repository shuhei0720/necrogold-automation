# TEST133: accepted回復の差異診断

更新: 2026-12-07（日本時間）。[計画](../plans/test133-retention-witness-diagnostic.md)。

## 受領と変更範囲

19:42の実機画面はsource取得成功後、`recovery_scan_failed_invalid_retention_changed` / `retention_recovery_scan_failed` で停止した。ゲーム未開始。旧版のgeneric理由表示を、元directory・隔離directory・残存fileと属性差分へ分ける。これを整理完了の修復や実機成功とは扱わない。

Spoolだけを公開5010から変更し、native残36とRuntimeを保持する。directoryの1回のwitnessとdev/ino/modeのnumeric比較、fileのcanonical全属性比較は同じ。差分maskは表示だけに利用し、mask00でも元のfile比較が失敗すれば拒否する。HandoverStore107099bytes（SHA `821e2f68395f49cb04da88e08fcac4b5514bc8f28cb48553ae7c9798e535acec`）を完全保持し、新helper除去と三guard復元で元Spool全bytesへ戻ることを確認した。C/Core・Ring・R12・ゲーム処理を変更しない。

固定理由は `retention_active_diff_XX` / `retention_quarantine_diff_XX` / `retention_file_diff_XX`。bit0〜7はdev/ino/mode/bytes/ctime_s/ctime_ns/uid/nlink、directoryはbit0〜2だけ。Runtime接頭辞込み53/57/51 ASCII bytesで、既存64byte上限内。値・path・UUIDは返さない。

## immutable5010の意味Red

driver `a6322271d179550d4da35cfe53f46be33284c217` / 実Mac CI `47805606713/#1`、baseline CODE `afd5d62ff1d1c672c18684ca2ef950dce3432a7b`、upstream6e25。all37 nativeを固定5010へ結合したまま、実producerによるaccepted journalを三つ作った。

- active: accepted後、元directoryのmodeだけを0700→0500へ変更。実測mask04。
- quarantine: directory rename後に中断し、隔離directoryのmodeだけを変更。実測mask04。
- file_ctime: rename後に中断し、最初の残存fileのmodeを戻しつつctimeだけを変更。実測mask30（秒とns）。

各seedは別processで成功し、resumeも新process。元bytes・journal保持・新規source拒否を確認してから固定理由だけをassertした。旧版は三つとも `retention-changed` で、各一つの `fixed_condition` FAIL・exit1を確認。compile/準備失敗をRedへ数えない。三ケースは各seed/resumeを含む論理caseとしてreceiptへ明示する。

原artifact16052967312は1190820B/SHA `f45cb2ebc47e7f698aff40ac9cbccebf5b73963a5dc5ae3c545d02b5584ad261`。全CRC/inventory、frozen checker/fixture/generatedmain、C4/header19/RPCTypes、native37と三つのsoleFAIL/preconditionを独立照合した。qualified Red SHA `7d821b2c6e108885d6767fb8cacbe4ca677f08819a35e93aad15bbf7ccbc9773`。

## レビュー・後続検証

独立した限定差分レビューでP0/P1/P2指摘なし。比較判断の保持、単一witness、mask00拒否、reason上限、秘密値/権限を確認した。local host/source11件成功。既存43に新3を加えSpool46、全storage native151、実Python3.9の52は正式CIで後続確認する。assert/caseを削除せず、無関係なゲームworld試験を追加しない。

実IPA/完全source/実compiler/profile3/全9Mach-Oと固定配布の照合は後続。次の実機はread-only prepareで対象とfieldを取得し、整理要求・ゲーム・全画像追加退避を開始しない。元の整理失敗のfield、変更の起因、回復策、整理完了とゲーム到達は未確認である。
