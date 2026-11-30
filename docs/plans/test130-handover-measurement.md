# TEST130: 実機の引渡し待ち時間を読取専用で測る

2026-11-30（日本時間）。基準は公開済みapp3010 / CODE7fe3963 / SOURCE924b131、文書込みHEAD c9b28be。利用者はIPA上書き・再起動済みと確認した。Nativeや通常テストを変更する前に、実機の時間内訳を取得する。

## 観測と未確定

16:06画面は完成済み先頭巻の照合・137 files再利用後、受信65,112〜72,488/5,169,499KiB。16:25画面は173,495〜185,347KiBまで進み、原本確認中0〜62秒。旧127,604KiBの停止位置は越えたが、全体約3.6％で、引渡し完了・実用速度は未受入。rpc_deadlineの再観測とは分ける。

TEST129のhelperはfresh READYから200秒で原本全体を再previewする。正常な前進でもこの全確認が入り、観測した62秒の待ちを追加する。Nativeの前進read自体はidle期限を更新するため、この固定間隔は正常前進で不要な場合がある。一方、通信・iSHの暗号処理・圧縮保存の支配率は未計測であり、Wi-FiやCrypto fallbackへ原因を断定しない。

## 診断の範囲

- 固定SOURCE3010を全体SHA検証して使う。新IPAは不要。別のソースや資格情報を利用者に探させない。
- 元の処理をCtrl+Cで止め、既存のrestart.lockをread-only・nonblocking flockで確保する。新たな原本、journal、控えを書かず、通常ゲームも開始しない。
- GET schemaと、HOMEの選択済み同operationに対するplain status・既存chunk読取を許す。device_infoはmain/UI参照を含むため使わない。retire・status+proof・start・cancel・回収・keepaliveを呼ばない。
- 未受理のretire意図がある場合や、READY以外の通常の状態は固定文言で中止する。停止後の準備中にnative idle300秒が過ぎると、実nativeは全catalog情報を保持したblocked/transfer/expiredを返す。この認証済み状態だけは、restart不要・pending0・catalog全値あり・bundle全値なしという元READYの形を検査し、先にlocal journalの同SHAと全catalog・先頭ZIP試料を照合してから、同operationのfresh previewを1回だけ認める。またREADY取得後に最初のchunkが認証済み-32096（正しいerror shape）で拒否された場合も、同じ一回枠でfresh確認と同一readの一回再試行を認める。両経路を合計してpreviewは最大1回、同inventory SHAと全件数へ結合する。周期的には行わず、二度目の拒否、通信期限/切断/MAC/ID/不正payloadには再確認・再送を行わない。原本の変更時も停止する。既存のpreview job300秒・他RPC2秒は保持し、この例外の進捗と最終数値を表示する。
- 既存先頭巻の中央directoryから容量・圧縮率の集計を取り、先頭巻内の既知RAW一件だけを最大2MiBで照合する。名前・path・画素・base64・key/token/nonce・端末識別子は出力しない。
- 同じ既存64KiBを3回読み、実Clientのrequest/HTTP待ち/認証parse/復号/resultの時刻を出す。ZIP処理の時間と圧縮率、Cryptoの既知engine名を少数の数値行へ集約する。HTTP待ちはnative処理とlocalhost転送を含み、両者を分離したと称さない。
- 合成データで暗号単体を測る場合は実データの転送速度と分け、有限の試料数・8秒の単独予算とする。

## 検証と返却

実Python3.9で、許可するqueryだけ、原本・控え無変更、retire意図/非READYの拒否、認証済みread拒否の一回だけのfresh再確認・同hash・変更時拒否、MAC/ID/境界検証、秘密値・rawの非出力を確認する。不正argvも固定停止コードとし、標準argparseがpath等をechoしない。独立差分レビュー1回を行う。実機の測定結果は未確認と明示し、修正の速さや完了を保証しない。

診断scriptはGitへ完全保存し、固定commitのURLと全体SHAを結んだ一つのiSHコマンドで返す。表示された少数の数値行で次の処置を判断し、巨大ZIPや隠れたJSONの探索を既定にしない。

## 後続の判断

固定200秒の全確認を、認証済みのread拒否時だけ同operation・同inventoryのfresh確認へ改める案と、圧縮した既存fileを少ないRPCで送る案を検討する。どちらも測定・別の反例と計画に基づいて実装し、今回の診断へ混ぜない。Native300秒、全file SHA、耐久custody、UNKNOWN status-only、通常ゲームC/R12/Ringを保持する。
