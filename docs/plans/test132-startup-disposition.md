# TEST132: 起動時の記録確認を保存方針へ合わせる

更新: 2026-12-07（日本時間）。基準は公開TEST126/build5008、native CODE `f61c34d453788a9bef51db905de7935fcc596df6`、資料HEAD `0fa443c`。

## 1. 事象と目的

利用者の再起動後にも「保存記録の確認」から `retention_deadline` で停止し、ゲーム未開始。期限を延ばす反復ではなく、起動確認の不要な画像再読と、失敗状態の隠蔽を修正する。実機のpending/failedの区別は旧画面だけでは未確定。

## 2. 確認済み経路

`beginCycleScan → unpublished → restoreCampaignQuota → verifiedRecoveryPublication → buildSnapshot` は、metadata constructorでも全RAWを再読する。回復rootが存在するだけでも走り、own publication済みや無関係runにも及ぶ。reconcile失敗時はfailedとblockedを保存するが、prepareが先行storage/retired guardで-32094となり、clientはfailedを見られず300秒待つ。

## 3. 起動時の判定

起動scanだけを、既存TEST131のmetadataSpool/publications/metadataSnapshotを用いた読取専用判定へ替える。耐久publication ACKと元session・manifest・回復sourceの結合を確認し、同じ回収済み判定を用いる。全namespaceは有界に検査し、個別の不明/未公開はpendingとして保持、namespace不整合はfailed。RAW/PNG本文・全quota復元・snapshotを通常起動scanで要求しない。

これは起動時matching recoveryのfresh画像検証を、既承認の回収済み過去ログの保存方針へ合わせる変更である。明示回復・exportの全画像検証、cleanupの厳密な分類/known witness/accepted intent/排他/取消/墓標/未知保持を緩めない。起動ready自体は入力や削除の権限ではない。

## 4. 読取専用prepare

認証済みの標準/irregular・正しい32hex ID・明示request_authorization=falseだけを、入力/ディスクguardより前で処理できるようにする。cached scan状態を速やかに返し、実失敗はfailedとして見せる。通知の非prompt状態照会を維持する。排他的保守中に新しいscan/reconcileを起こさず、true/省略・未知method/余分なkey/無効owner・start/cleanupの既存guardは保持する。5keyの既存prepare payloadとAPI/capは維持する。

## 5. 反例と回帰

実FSの公開済みcontinuous、matching recovery、未公開、壊れたACK/session/manifest、未知namespaceを用い、起動時画像本文read=0と正しいpending集合を確認する。明示回復の破損画像拒否は別に保持する。Runtimeは実journalのreconcile失敗と保守中のfalseprepare、認証/形/通常入力guardを確認する。

新fixtureをimmutable5008へ実Macでcompileし、各機能の意味assertion Redを先に取得する。compile/準備失敗はRedに数えない。元のassert/caseを残し、読取専用prepareへ変えたことで適用が変わる旧reader fixtureは、同じ通常ディスクreaderを選ぶ形だけを変更して根拠を記録する。

## 6. 実装順

計画・差分監査→旧5008で二つのqualified Red→最小native差分→変更部/直接関連のGreen→独立差分レビュー→実IPAとsource/seal/実compiler/profile3/全9Mach-O→固定Release/匿名全GET→通常1-1から実機。native案はRed確認までGit外へ置く。

## 7. 配布と不変項目

通常TEST126の入口とruntime namespaceを維持する。C/Core、Ring、R12、初回RS・移動・商品判定は変更しない。nativeの変更はSpool/Runtimeに限定し、manifestを結合する。原CI artifact・完全Git source/mode/CRC・公開assetを照合し、単体成功を実機成功にしない。

## 8. 未確認と受入

今回の実機でどの内部状態が停止を起こしたかは追加の状態照会で確認する。今回campaign・未回収・未知とiSH ZIPを保持し、過去の公開済み内部記録だけを整理でき、初回RS→金壁/通路→商店→全商品→RS/次回へ進むことを実機で確認する。上限拡張・全過去RAW退避・強制廃棄・期限の引延ばしは対策にしない。

17:08追加照会はsame-operationでrunning/commit、retired_runs128、preserved_unpublished/unknown0、restart_required true。commitはaccepted journalの保存初期値であり、reclaim中も途中失敗後も変わらない。実停止位置や削除数をこの値から断定しない。accepted回復の確定障害は未発見なのでjournalを変更・破棄しない。cached failedの既存reasonへ、固定Spool条件コードだけをASCII64byte以内で返し、clientが画面へ出す。不明Errorは従来の一般理由とし、path/NSError本文は返さない。これにより次の実機で実guardを特定できる。
