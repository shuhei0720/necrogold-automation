# TEST131: 回収済み内部ログの整理

更新: 2026-11-30（日本時間）。基準CODE `241de5e`、開始HEAD `7d2713b`。TEST126のゲーム動作を維持する。

## 1. 概要

ユーザーの最新指示に従い、結果ZIPへの保存・照合を終えた過去回のLoopCtrl内部ログを自動整理する。今回と未回収・判定不能の回は保持する。過去全原本約5GBの追加コピーを通常開始の条件から外す。iSHの既存結果ZIPと引渡し途中の控えは削除しない。

## 2. 背景

128件拒否の原因は公開済み内部ログも残すライフサイクルである。TEST128〜130は全原本の追加退避で保持方針を実現したが、利用者が必要としているのは今回の自動化と結果ZIPであり、過去のRGBAを再度退避することではない。件数上限拡張や圧縮の追加調整で置き換えない。

## 3. 詳細設計

- 新optional cap `necrogold_native_storage_retention131_v1`、irregular `mode=storage_retention`。認証owner、operation32hex、`cleanup/status/resolve`、nullable `keep_run_id`だけを受理し、任意pathや削除ID列は受理しない。
- nullable keep: 新規実行前、直前回が回収済みならnull。回収未完了ならその回を保護し、既存回復へ進む。正常終了後は今回の最後のchildを指定し、検証したcampaign root全体と回復siblingsを保護する。履歴/mtime/UUID順で古さを推定しない。
- nonnull keepをnativeの既存source/rootへ結べない時は整理しない。native resident currentと異なるcampaignを指す要求も拒否し、保存対象の取り違えを防ぐ。
- 既存publication処理は結果ZIPの全画像・member SHA/CRC・fsync・export copy一致の後に認証ACKをnativeへ耐久記録する。このACKと実manifest SHA/run/profile/exportの整合を整理条件とする。昔のZIPの再読や存在の再確認を開始条件にしない。公開済み診断exportも過去回なら整理可。未公開・曖昧・未知fileのscopeは保持する。
- 同じcampaignに未回収・壊れたchildがあれば、公開済みparentを含むcampaign全体と回復siblingsを保護する。parentの予約/封印だけに残る回復identityを失わない。未作成の消費済み予約UUIDと、現存する未回収childを区別する。
- metadataのみを小さく読む。RAW/PNG全hashやfull snapshotを新整理処理から呼ばない。旧起動scanの一度の待ちまで実測前に解消と称さない。
- Runtimeの全実worker return・owner・排他を維持する。terminalの公開済みnative currentはkeep指定がなければ整理可能。現行入力/取得中は不可。resident参照は実際に退役したIDだけ外し、全campaign一括clearは使わない。
- bounded journal/plan→消費済みUUID墓標→固定quarantineへrename/fsync→witnessを照合して既知fileだけunlink。墓標には物理runだけでなく、検証済みcontinuation_reservationで消費された未作成child UUIDも含める。accepted intent後は再起動で完遂する。未知変更は保持して新開始を拒否する。旧full-custody墓標を捏造せず、publication-dispositionの別versionを設ける。
- v2墓標は最初のpublicationに加えて有界publication_historyを持ち、同じ原本scopeの過去の公開tupleも正確な再ACKに使える。未acceptedの中断stageはclosed/failure/reconcileで既知planだけを整理し、処理回数分の一時領域を蓄積しない。
- 既にacceptedの旧128取引は同proofで先に解決する。未acceptedの旧全コピーはdurable policy markerでdisarmする。旧status/同proof resolveと控えZIPは維持し、新入口から旧fullcopy helperを呼ばない。
- 新payloadは厳密な13key: `schema,operation_id,keep_run_id,state,phase,reason,retired_runs,retired_directories,retired_bytes,preserved_runs,preserved_unpublished,preserved_unknown,restart_required`。schema `ngg2-storage-retention-v1`。state `queued/running/completed/blocked/failed/unavailable/closed`、phase `scan/commit/reclaim/done/none`、reason `none/busy/owner_inactive/changed/integrity/storage/conflict/not_found/not_accepted`。counts/bytesは非boolの有界非負整数。
- 旧campaign通常開始は前回の全ZIPを再SHAし、selectorだけの退避では履歴から復元する。新入口の通常`--until-target`だけはnative整理の確定と厳密な回収済みledgerを確認し、既存save順序で新しいprepared/start_intent=false ledgerを耐久作成して新開始へ進む。古い履歴・ZIP・未完selectorは保持し、入力権限は作らない。明示回復の旧検証を弱めず、旧ZIPの未存在/再読なしで新開始できる反例と途中保存の復旧を検査する。
- UNKNOWNは同operation status/resolveだけ。resolveの未accepted closeを耐久化し、遅延cleanupを拒否する。旧publication retry ACKを維持する。
- 2026-12-05にcold起動境界を追加確認。`/schema`はRuntimeを生成せず、初回cleanup時の非同期scan未完了でbusy/restart要求となる。clientは既存の読取専用`prepare(request_authorization=false)`だけを追加許可し、取消/保守期限と通常RPC2秒の範囲で`recovery_scan=ready`を待ってから保守RPCを行う。通知readyや未回収件数を待機条件にせず、scan失敗/他のRPCエラーは保持して終了。旧accepted128のschema確認→scan待機→同proof解決→cap131確認の順を保つ。UNKNOWN operationのcleanupを再送しない。

## 4. 試験影響範囲

新native整理、退役UUID拒否、公開ACK、campaign keep/未回収、Runtime drain/UNKNOWN、旧128 accepted解決、新client入口とPython3.9。C/Core、R12全40、Ring15/binary、初回RS、ゲーム期限/入力資格は変更しない。旧130harnessと旧managed入口を保存する。

## 5. 新規テストケース

公開済み旧回のみ整理/今回campaign全保持/未回収・壊れたmetadata・未知file保持/診断公開済み回/回復siblings/全実drain/accepted後各crash cutの復旧/UUID再利用拒否/同operation再照会と未accepted close/旧128遅延retire拒否/新入口でfullcopy無呼出し/回復後新ゲーム無開始。正常fixtureは実形manifestへ結合する。

## 6. 実装順

独立計画レビュー→新公開Runtime fixtureのimmutable4003で意味assertion Red→最小native/client実装→変更部と直接関連Green→独立差分レビュー→実IPA/profile3/全37source/全9MachOと完全CODE/SOURCE照合→固定Release公開→実機確認。compile不足はRedと呼ばない。

## 7. コミット前テスト

新host/実CPython3.9、実MacSwiftの整理/関連回帰、cap/seal、旧保護bytes、実IPA compiler/provenance/バイナリ検査。原CI artifactsの全bytes/CRC/SHAとCODE、SOURCE、匿名固定assetを照合する。無関係なworld/full suiteは実施しない。

## 8. スコープ外と受入

商品の認識・商店移動・RS品質は今回の改善済みと称さない。未回収ログの強制廃棄、host ZIP削除、上限128の拡張、旧5GB控え完了の要求はしない。実機では通常ポーズ→初回RS→商品確認→RS/次回、終了後ZIP保存と今回ログ保持、次の開始で保存済み過去分整理を確認する。ソフトウェア成功と実機受入を別記する。
