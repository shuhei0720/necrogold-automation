# TEST126 保存予約の詳細診断 / build2002

2026-11-29（日本時間）。[計画](../plans/test127-storage-admission.md)。CODE `f10cb48e01be23793443731adedd57b1f8e6df38`。

## 実機で分かったこと

表示修正1後もstorage_unavailable。設定画面117.34GB/128GB使用、LoopCtrl5.43GB。既存device_infoの認証済み読取ではfree10101/available_now5820/total110464MiB。最初の156MiB予約を上回るが、予約時のf_bavailと同時刻/同APIではない。保存件数・UUID重複・内部Failureは未計測。画像はチャット添付で原画像hash未計測。以前の汎用拒否2回の内部原因まで同一とは断定しない。

今回直したのは、保存予約の複数の失敗を一つにまとめていた本体側の診断。起動拒否そのものの解消、商品到達、実RS、速度の改善とはまだ扱わない。

## 変更

- fresh quotaの既存操作で得た件数/空きだけを小さいtraceへ記録。guard/throw/順序/計測回数は維持し、例外後の再scanは0。
- 元-32095/message/outcome/retry_safeに、固定schema/enum/nullable数値の7項目だけを追加。path/owner/UUID/自由文を保持しない。新cap `necrogold_native_storage_admission127_v1` はoptional診断で、通常TEST126のrequired cap/namespaceは変更しない。
- clientはMAC/応答ID・正確な要求・元拒否shape・閉じた診断schemaと値の整合を確認。126連続実行の現在の呼出だけへ返して表示する。ledger/last_error/元8秒期限/POST1回/UNKNOWN保持・無再送は不変。
- native37のうちRuntime/Spool/RPC3変更、34保持。ゲームC/拍/商品/経路/RS、容量156MiB/件数128、旧回復/出版/原本は変更しない。archiveや削除で開始を強制しない。

## 検証

実Mac意味Red: run46213697784、元Runtime58c6de65/Spool e3c01147。合法128namespaceの元拒否/入力0/原本不変を確認後、診断欠落の唯一assertが失敗した。compile失敗ではない。artifact15290394035/SHAe68155e4、原本receipt SHA `a7f06d70396153ed89ced3d265e1ac4aad4ab026cba18eb6481797f81c1f850f`。手続き的quota反例であり、実機128件やprepare済み出版128件の再現とは称さない。

client新15は実CPython3.9でRed30assert→Green。独立レビューでunclassified/kind不整合を追加Red3→修正。旧assert/試験は削除せず保持。独立差分レビュー1回はnative/client/metadata/pipelineを確認し、P0/P1残件なし。担当は静的差分とログだけを確認し、試験を自身で再実行してはいない。

実CI `46214218793` / workflow run #2 / appbuild2002（別の識別子）: host12・実CPython3.9.25の179（旧164＋新15）・実Mac公開Runtime8・旧126 Spool14・実IPA/実compiler/profile3/全9MachOが合格。ゲームC/全Runtime/world/全故障集合の再実行は選ばない。元の保存scanメモリ対策も旧14ケースで検証した。

原本3artifactはhost15290998025（48689B/SHA10b08bcb）、package15290992765（29961941B/SHAbe7e3e74）、validation15290703439（207070B/SHA426713d6）。元GitHub digest/size/ZIP CRCを確認。IPA18,543,432B/SHA `615b76eb65379dd4bd167a2bef423f371fdde60b6c54dd0a30277362b422bc29`。

## 配布物の照合

Rootの完全CODE archiveは1307Git blob/全bytes/CRC一致、SHA `1b8ee020bcd6460a87eb14786101de7fd5c13754968de6c9dded9c2d3f2923d5`。5項目（CI/完全source・package/実Py39・Mac原本/実iOScompiler/全9MachO）をattempt2で照合、verification SHA `29e3c157bdf1b7aa65962f87cc1ec3ea128a6bbe9342e1a9f65909c1f977abc9`。

attempt1は旧readerのfilename-stem heuristicが製品Pythonのstorage_admission127をHOST印にし、正規capability内の同文字列へ誤一致した。原本は保全。正確な製品path/SHA/非宣言のstemだけを補正し、全9MachOで全出現がNULで囲まれた正規cap内にあることを追加必須とした。他のHOST禁止情報・旧helper・製品・IPAは変更0。独立Root静的確認と実際のbyte predicateへの8例（単独/接頭辞/接尾辞の偽印を拒否）後、新scopeでattempt2全5項目を確認した。native compiler/classifierはreader内では実行0。実CIを再実行して合格に見せていない。

全原本はGit外 `/workspace/analysis-evidence/test127-storage/`。公式SOURCEの文書限定差分・全Git blob/CRCと固定公開/匿名GET確認は別工程。実機起動と停止の具体条件は、更新後の通常TEST126の表示で確認する。
