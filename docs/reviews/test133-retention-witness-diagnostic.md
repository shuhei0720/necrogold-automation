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

## 最終CODEと配布準備

CODE `3cbb04c0c571f9709d47cfbd541b68f4d0f0932d` / CI `47807010217/#11`、app5011。正式Green host11・実Python3.9の52・native151成功。対象はhost11、実Python3.9の52、Spool46/core1/gate14/旧Spool73/旧Runtime17のnative151である。原CI IPA・完全CODE source・native37の公開5010比1変更36保持・実compiler/profile3・全9Mach-Oの照合 原IPA・全1375source/native37/profile3/全9Mach-O照合済み。固定Release `test126-build5011` の公開と匿名全取得 固定公開・匿名全GET照合済み。sourceはこのCODEから文書4件だけを更新した直接子とし、自身のID/SHAと公開後の結果は後続記録へ残す。

全clientモジュールと `test_126_retained.sh` は公開5010とのGit diffが空で、同一bytesを保持している。実機にはIPA更新を依頼し、既存 `~/necro-test132-build5010/` でread-only prepareを送る診断を返す。診断コードは通常shellを呼ばず、`request_authorization=False` のprepareだけをRPC2秒・全体30秒の範囲で照会する。準備中だけ0.5秒間隔で同じrun IDを使い、失敗対象と差異項目を表示する。新しいcleanup・権限prompt・ゲーム開始は送信しない。

受入は「理由が元/隔離folder・残存fileと差分項目へ分かれたか」の画面で確認する。元の整理停止を修復した、画像や記録の差異を無視してよい、初回RS・商品到達へ進めたとは扱わない。実機のどのfieldが変わったかと、その変更の起因・正しい回復策は未確認である。

原3 CI ZIPの全bytes/SHA/CRC、全1375 Git blob/mode、native37・公開5010比1変更36保持、実compiler/profile3/C8/Swift5・全9Mach-Oを照合した。CODE proof SHA `1b58f883ab17c2e9282546f49e36b7398a2eab72aaff20f16d486a94e70d0605`。元132二つの意味Redと新133三つの意味Redを別々の固定Git/実compiler入力へ結合した。HOST marker走査は実compiler入力と組み合わせる隔離確認で、任意コードの意味的不在証明ではない。既存のPBX独立再変換省略P2と、非固有Python名read_response/Rust共有識別子のP2を明示して維持する。

診断版固定公開（2026-12-07）: SOURCE `9e61245ebcc970f5e26cf978131fe185d4f1a5a5` はCODEの文書4件のみの直接子。全1375 Git blob/mode/CRCを照合。release472202158/test126-build5011、publisher47810850119が元artifact16055620324を再ビルドせず保存。IPA18943260B/SHA `0b1f6b8acea193ab550bd81292aa2472367ffab37f063497ca97793393b5e552`、source11456745B/SHA `31bc0a8d7389f8c0e93522e786c9a7863c2995aee9d3c7d4ba33e98debeda5d9`。固定3assetを匿名全GET200・原本全bytes/SHA/size・GitHub digest・両ZIP CRC・tag→SOURCEまで照合（public proof SHA `29d1e3da02664134ffad56d785d3b87a07e5b2040f45ba7de414a4804a10bbeb`）。公開後asset/tagを変更しない。今回の変更は差異診断だけで、実機のfield、整理修復・完了・ゲーム到達は未確認。
