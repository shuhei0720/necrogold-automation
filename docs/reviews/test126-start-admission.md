# TEST126 開始拒否診断の修正

2026-11-28（日本時間）。[計画](../plans/test126-start-admission.md)。CODE `3bfc15e3444f502acfa3d30d0593f0ac7da9e22f`。

ユーザーの22:55のiSH画面で、TEST126/build1001の通常コマンド2回とも起動準備後に `cycle_start_not_admitted`。原画像はチャット添付のみでhash未計測。既存clientでこの表示になるのは認証/MAC/応答ID照合後のnative -32095。接続失敗・新たなJetsamを示す記録は今回ない。

prepare.readyの検査対象はscan・未出版記録・通知だけ。startには別にquota、pause、旧run、poison、drain、export、capture、UUID/process上限など計11出口がある。例えば出版済みでも保存namespace128件や空き容量不足でquota予約が失敗するが、これは静的反例であり実機原因とは未確定。今回確認した不具合は、全理由を汎用コードへ縮約し反復実行を促していたこと。起動拒否そのものの解消とは扱わない。

正確なirregular/continuous/initial_restart要求に対する固定11文言だけを閉じたコードへ写し、126連続clientの明示opt-inだけで既存last_errorと日本語説明に残す。自由文/data/秘密値は保存しない。未知文言は汎用コードと原因未特定の説明。元8秒期限、POST1回、拒否後intent解除、UNKNOWNの同UUID保持/無再送、旧client、有限126、ledger schema、native37/capを維持する。

## 検証と独立レビュー

- 新15試験で実装前Redを実測（25 assertion failures、errors0）。初回のPIL不足は環境エラーなのでRedに数えず、private targetへPillow11.3.0を用意して再実測した。
- 実CPython3.9.25で新15＋直接関連149＝164合格、失敗/エラー/skip0。暗号RPCのMAC/ID/shape、固定11理由、不正要求、pending→ready後の拒否、POST1/取消0、耐久journal、手動次回の同UUID/prepare、旧版、UNKNOWN回復、終了表示を検証。
- CODE固定の別client専用runnerで164件を実行し、importした全repository moduleとshellを同commitのGit blobへ照合。runner SHA `92f4e5d127f1172d2f45d78ac5b11bbf65a56a9b83f1b105ad37c3cd870239f9`、log SHA `936fde7420bbfb2136aedac6160004041a02601dd912e4a876971edd40ee1aa0`。既存native-build用selectorは元CODE75d3282専用であり、新client SOURCEの検証とは称さない。
- 独立差分レビュー1回で設計/異常系/秘密値/入力権限/運用を確認、修正必須の指摘なし。担当は静的差分とGreenログを確認し、自身で試験を再実行してはいない。

原本はGit外 `/workspace/analysis-evidence/test126-admission/`。新IPA/native CIは作らず、同一nativeの過去build1001検証だけを再利用する。完全sourceの全Git blob/CRC、保護生成入力・canonical/R12のGit mode/blob、既存IPA検証receiptとの対応を配布前に別途照合する。固定公開と匿名GETの結果は公開後に追記する。

build1001のまま新sourceから通常コマンドを一度実行する。拒否なら「停止理由」と「開始できない理由」の画面を受け取り、その条件を修正する。開始できた場合は通常1-1ポーズから初回RS→候補/通路→開扉→全3商品→対象外の実RS/次周回を確認し、終了後に全run/campaign ZIPを返してもらう。原本/pairingは保全。実機起動、メモリpeak、商品到達、実RS、速度は未受入。


固定公開確認（2026-11-28）: CODE3bfc15e→文書4件だけのSOURCE `8ec2985b81d919284e392aad1e321ea3c1b80d56`。公式source.zip11,031,444B/SHA `e40f0780569b77cf433d183c7f6cdd633814bd47d39ac80a39a103fa02244913`、完全1298Git blob/CRC/全bytes一致。build1001から保護316パスのmode/blob変更0、native37/canonical/R12を保持。source/native receipt SHA `149500eea2505540d1ce94db6ceadc1a8bae54ec812d29a8b010b9c824adf804`。新IPA0。

空draft461605829/tag test126-admission-fix1へ、transport e34e400のpublisher run46153463050（1job成功）がsource/SHA表のみを保存・公開した。固定2assetの匿名全GET200、原本全bytes/SHA/GitHub digest/size、ZIP CRC、lightweight tag→SOURCEを確認。SHA表77B/SHAf17e65ad。public receipt SHA `da34a6e28512c6bb2e47d09a3ec11b0acd5485234c5fb25d762ed6a84f7549c7`。旧asset/tagは置換しない。実機起動拒否の条件・改善は次の表示待ち。


## 2026-11-29 09:07画面: 保存予約の拒否を確認

ユーザーのチャット画像（原ファイルhash未計測）で、表示修正1が `cycle_start_storage_unavailable` と日本語説明を出した。今回の1観測は新rootのquota作成/最初の予約のcatchに絞れた。以前の汎用拒否2回の内部条件まで同じだったとは断定しない。ゲーム未開始で、接続拒否や新Jetsamの観測ではない。

fresh quotaはslots/order空なので、既存16slotや回復weak cacheの残存が初回予約を塞ぐ経路ではない。予約の全検査前にはnamespace/run/current/campaign/seenを作らず、今回の拒否試行自体がpartial保存を残すわけでもない。元125と126のfresh quota/予約/容量/件数の判定は同じ。残る条件はsupport/namespaceのI/O・検証、同UUID既存/総件数128、statfs失敗/実空き156MiB未満。128件はprepare成功・開始拒否になるが、今回の件数は未計測。通知とscanのreadyだけでは保存予約の成功を保証しない。

既存device_infoには容量3数値があるが、Settingsの空き/purgeable込みとquotaのf_bavailは同一ではない。公開済みを含むnamespace総件数の読取RPCはなく、元catchは内部Failureをログにも残さない。端末の使用済み/総容量をユーザーへ確認中。必要なら既存device_infoの固定数値だけを読んで補助確認し、lease拒否を迂回しない。原因未確定の上限引上げ・原本削除・盲目的start反復は行わない。今回は読取/受領記録のみで新コード・試験・IPAなし。


2026-11-29 10:43の設定画面受領: iPhone使用済み117.34GB/128GB、表示差約10.66GB、LoopCtrl5.43GB。原ファイルhash未計測。この値だけではSpoolのf_bavailやnamespace128件を確定できない。既存IPAのdevice_infoをbaseClient/OwnedRpcTimerで一度だけ読む手順を準備し、固定容量3数値だけを表示する。ゲーム開始/画像/ファイル書込/再送なし。private模擬実行を実CPython3.9で確認し、rootが独立静的確認した。新製品コード/試験版/IPAなし。native実空きと保存件数は未計測のまま。
