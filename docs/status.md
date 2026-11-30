# 最新状態

TEST130圧縮引渡し: [計画](plans/test130-compressed-handover.md)・[検証](reviews/test130-compressed-handover.md)。実Macの公開3010で新queryの意味Redを確認後に実装。client20/実Py3.9の99件preflightと独立差分レビューは合格。新optional read、native残期限、未確定巻level1を追加し、原本・確定巻と全custody検査を保持した。sealは3010比でnative37の3変更/34保持。実Mac Green・IPA・最終CODE照合・実機速度はこれから確認する。

2026-11-30（日本時間）19:06画面でDIAG130 complete。native_i386、64KiB受信の中央値301.786ms、RAW圧縮率約17.1％、一回のfresh確認46秒を実測した。[圧縮引渡し130](plans/test130-compressed-handover.md)で通信反復と正常前進中の全再確認を限定修正する。実nativeの意味Redを先に確認中。原本・確定済み控え・ゲームを保持し、引渡し完了と速度は未受入。

2026-11-30（日本時間）実機追記: 利用者がIPA3010の上書き・再起動済みを確認。受信185,347/5,169,499KiBで旧停止位置を越えたが約3.6％で、原本全確認が62秒続く。引渡し完了と速度は未受入。正常前進にも200秒ごとの全確認が入る負担を認め、[TEST130の読取専用計測](plans/test130-handover-measurement.md)を用意。新しい読取専用計測15件は実CPython3.9でも合格し、19:06画面で測定値を受領（上記）。以下のソフトウェア合格を実機速度達成としない。

更新: 2026-11-30（日本時間）。TEST126/build3010の固定公開・匿名全取得照合が完了。CODE `7fe396316c195d8a45130a770e97f7be33f85ff9`、実CI46342491715/#10は成功。host14/実CPython3.9.25の243/Spool73/Runtime17＋bridge/旧native14・8/public preview1/実ObjC4/実IPAを確認。元3artifact・完全1332 Git blob・実compiler/profile3・全9MachOの五項目照合PASS（SHA `83b7944f724234dbb7e529dea0476230321ac14a7ffc625ec235fd1ae203e958`）。追加の実read probeも7回PASS、兄弟bytes0・対象全file検証を維持。実機受入はこれから。

[TEST129計画](plans/test129-handover-latency.md)・[検証](reviews/test129-handover-latency.md)。各64KiBでの全兄弟再hashを除き、引渡しreadだけ8秒、再開・巻途中も同一原本のfresh READY完了から200秒で再確認する。原本・確定済み控えと上限128を維持。通常ゲームC/R12/Ring/初回RSは不変。固定[IPA](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3010/LoopCtrl.ipa)・[source](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3010/source.zip)は固定公開し、全取得のsize/SHA/digest/ZIP CRCを照合した。SOURCE924b131、release462873650、publisher run46345927984。[公開証拠](reviews/test129-build3010-release.md)。実行入口は `sh test_126_managed.sh --until-target`。以下は前版の観測・公開履歴。

2026-11-30（日本時間）実機追記: build3009の原本引渡しは127,604/5,169,499KiBで `rpc_deadline` により未完了。通常ゲームは未開始、原本と確定済み控えを保持。64KiBごとの全兄弟再hash、読取2秒、旧範囲再読時のfresh preview不足を[TEST129](plans/test129-handover-latency.md)で限定修正中。下記のソフトウェア合格・公開を実機引渡し成功にしない。

更新: 2026-11-29（UTC）。TEST126/build3009の固定公開・匿名全取得照合が完了。CODE `42dfb839153e21f326fb4cb311fc52c873aae61f`、実CI46285467774/#9、host14/実Py3.9.25の233、関連Mac試験・実IPAが成功。元3artifact/完全1329Git blob/実compiler/profile3/全9MachOの五項目照合PASS（`d7f61fc255b019967bb2caa47fecfc06cbf5d97839f60ce4093a475707338cbc`）。native37は5変更・32保持、ゲームC/R12原本40/canonical Ring15とbinary/初回RS/UNKNOWN無再送/各上限を維持。実機の原本引渡し・商品到達・周回は未確認。

128件で止まる原因に対し、上限128は維持し、全原本をiSHの圧縮ZIPへ耐久保存・照合後にLoopCtrlの重複分を整理する。[計画](plans/test128-storage-lifecycle.md)・[契約](contracts/storage-handover128.md)・[検証](reviews/test128-storage-lifecycle.md)。実行入口は `sh test_126_managed.sh --until-target`。固定[IPA](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3009/LoopCtrl.ipa)・[完全source](https://github.com/shuhei0720/necrogold-automation/releases/download/test126-build3009/source.zip)は固定公開・匿名全GETのsize/SHA/digest/ZIP CRC照合を完了。[公開証拠](reviews/test128-build3009-release.md)。SOURCE9fabe119、publisher run46290281655、release462533193。以下は前配布と実機受領の記録。

CODEf10cb48、実CI46214218793/#2/appbuild2002。host12/実Py39179/実Mac8＋旧Spool14/実IPA成功。元3artifact・1307CODE blob/実compiler/profile3/全9MachOの5項目照合PASS（29e3c157）。native37は3変更34保持、ゲームC/元予算・初回RS/UNKNOWN無再送/保存原本を維持。[build2002](https://github.com/shuhei0720/necrogold-automation/releases/tag/test126-build2002)固定公開・匿名全GET照合済み。SOURCE5295389。

旧[build1001](https://github.com/shuhei0720/necrogold-automation/releases/tag/test126-build1001)のメモリ修正を保持。新機能は診断のみ。実機起動/商品到達/実RS/速度は未受入。
