# 保存予約を拒否した条件の限定診断

2026-11-29（日本時間）。TEST126の起動拒否の継続調査。通常TEST126・初回RS・ゲーム制御は変更しない。

## 実機の根拠と未確定

表示修正1でstorage_unavailableを確認。設定画面は117.34GB/128GB使用、LoopCtrl5.43GB。既存device_infoの認証済み読取は `disk_free_mb=10101`、`disk_available_now_mb=5820`、`disk_total_mb=110464`（各MiB）。初回予約156MiBを上回る補助証拠だが、予約時のf_bavail測定と同一時刻/同一APIではない。namespace総数、同UUID既存、内部Failureは未取得。

[前対策](test126-start-admission.md)は固定11出口の縮約を直したが、このstorage出口はquota作成/予約の複数例外をまとめる。128件はscan成功/start拒否になる反例。原本削除・上限引上げ・archiveによるrouting変更を、原因未確定のまま混ぜない。

## 最小変更

既存quota作成/最初の予約にだけ、小さな診断traceを渡す。既存操作が成功して取得したnamespace件数・空き容量だけを残し、元のthrow条件/順序・例外を維持する。catch後の再scanや追加disk読取は行わない。quota/current/campaign/seen・保存namespaceを追加する手順も元のまま。

error.code=-32095、message=`Campaign storage quota is unavailable.`、既存outcome/retry_safeは維持。error.dataへ固定schema `ngg2-storage-admission-v1` と、stage/failure_kind/failure_code/condition/namespace_count/available_bytesの閉じた7keyを追加する。stage/分類は固定enum、未到達の数値はnull。path/owner/UUID/自由文/NSErrorを出さない。新capは `necrogold_native_storage_admission127_v1`、APIと元cap群/37native inventoryは維持。

clientはMAC/応答ID・元拒否shape・正確なstart要求を照合してからoptional metadataを検証する。126連続opt-inだけで当該呼出の結果と終了表示へ渡し、ledger schema/last_errorは変更しない。欠落/未知/不正な診断は元のstorage_unavailableへfallbackし、開始拒否の判断や入力権限を変えない。

## 検証・実装順

1. nativeの既存公開handle経路で128個の合法namespaceによる元拒否と入力0/原本不変を確認してから、診断欠落のassertion Redを実Macで実測。旧APIだけでcompileし、compile失敗をRedに数えない。このfixtureは手続き的な保存上限反例であり、実機の128件やprepare済み出版128件の再現とは称さない。
2. clientも実装前に実CPython3.9のassertion Red。閉schema/enum/数値/null/不整合・MAC/ID・旧fallback・POST1/取消0/UNKNOWN保持・日本語表示を確認する。
3. 元guard不変の最小native Green。namespace衝突/上限、空き不足、support/列挙の失敗と未計測を区別。旧126の保存/メモリ14ケースと、旧client直接関連164を保持する。全Runtime/world/故障集合を既定にしない。
4. 独立差分レビュー1回。native変更の実IPA、seal・来歴・実compiler/profile3・全9MachO・完全sourceを照合する。旧126専用の凍結selectorを新source用と偽らず、新しい限定runner/receiptを用意する。標準macos-26/ubuntu、appbuildは2000+当該workflow run番号。
5. 固定Releaseで検証済みIPAと完全sourceを返す。SideStore更新/本体再起動後、通常TEST126コマンドを一度実行。拒否した条件/実件数を確認して原因修正へ進み、未確定なまま改善完了と書かない。

## 変更しない範囲

商品・拍・経路・RS、入力権限/owner/prefix/取消、元8秒期限、sole POST、UNKNOWN無再送、quota/namespace128/156MiB・原本の出版/回収/破損検証は不変。archiveと記録削除は対象外。今回も実機起動/商品到達/実RS/速度は未受入。
