# 最新状態

更新: 2026-12-05（日本時間）。TEST126/build5008（TEST131整理）、CODE `f61c34d` / CI `47489735278/#8`。[計画](plans/test131-log-retention.md)・[検証](reviews/test131-log-retention.md)。

保存・照合済みの過去内部ログを整理し、今回campaign・未回収・不明、iSHのZIP・控えを保持。約5GBの追加コピーを通常開始から外し、起動時の記録確認を待つ。初回RS・ゲーム処理は不変。

[IPA・完全source・iSH手順](../README.md)。両方更新→LoopCtrl完全終了→再起動→Start Server。入口は `sh test_126_retained.sh --until-target`。

host11／実Py3.9の52／native138、完全source/native37/profile3/全9Mach-Oを照合済み。SOURCE `d1e0ea3`、release470103367/publisher47492008262。固定3assetの匿名全GET・全bytes/SHA/CRC・tag一致を確認。実機の整理・起動・全商品確認→RS/次回・速度は未受入。今回の `runtime/test-126` 全ZIPを返却。

作業中: [TEST132](plans/test132-startup-disposition.md)。再起動後deadlineとprepare-32094を受領。旧5008で二つの意味Redを確認、起動画像再読/失敗隠蔽を修正中。
