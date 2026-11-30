# TEST130: 引渡し待ち時間の計測確認

2026-11-30（日本時間）。公開済みapp3010を対象とする別の読取専用診断だけを追加した。[計画](../plans/test130-handover-measurement.md)。通常helper・native・ゲーム・旧テストは変更しない。実機の速度改善を達成したとは扱わない。

## 診断と範囲

`tools/diagnose_handover130.py` SHA256 `7bc1c2ed971954ce3e848ae66053024cb190250345fad611912b8bb6ec173ee8`。固定SOURCE3010の全ZIP SHA `aef8dddb2fd72a993d4d3ff04c376285f147dc497542f50eaa176dc59c2a0216` とhelper SHA `0d1f1f8a5f221969911182f43edcdea0f138359a87f72326bf5b25437801ab52` へ結合する。公開SOURCEを匿名全GETし11,256,851B・SHA・ZIP CRC・単一top directory・helper一致を再確認した。

既存read-only flockのもとで、選択済み同operationのplain status、同じ既存64KiBの3read、既存先頭ZIPの中央directoryと最大2MiBの一試料だけを使う。原本・控え・journalを変更せず、device_info・ゲーム操作・retire・status+proof・回収を呼ばない。原本確認が期限切れだった場合だけ、検証済み同inventoryへ結合したfresh previewを最大1回行う。通常の200秒周期は使わない。

実nativeはidle300秒の経過をplain statusのblocked/transfer/expiredとして返す。レビューでこの挙動を確認し、READY以外を一律停止する初稿では停止後の診断が実行不能になる点を直した。全catalog値・pending0・bundleなし・restart不要を検査し、local journalの同SHAと全catalog・ZIP試料の照合を完了してから一回だけfresh確認する。READY取得後の認証済み-32096も同じ一回枠を使い、MAC/期限/通信/不正error等では再確認しない。

## 検証

新しい診断専用15 testはhostと実CPython3.9.25で合格。許可RPC/offset0、原本・控え無変更、busy flock、retire意図、非READY、初期expiredと初read expiryの最大一回fresh、変更時拒否、二回目のexpiry、MAC/deadline/不正error、壊れたZIP/selector/base64、argv非露出を確認した。rootの初回3.9実行は試験依存のPillow検索path不足でimport失敗し、依存pathを補って15件合格。環境失敗をassertion Redに数えない。

初期expiredの追加assertionは実装後に旧scriptへ戻して意味Redを再現した基準比較であり、編集前にRedを得たとは扱わない。新規計測器の限定変更のためnative build・全CI・回収済み実機ゲームの再実行はしない。実機の計測値は未受領で、HTTP待ち内のnative処理とlocalhost転送は分離できない。

独立した最終差分レビューは同script SHAでP0/P1なし。固定commitからの公開全取得照合を済ませてから利用者へ返す。実機では表示末尾の少数行を依頼し、巨大ZIPやJSON探しを依頼しない。
