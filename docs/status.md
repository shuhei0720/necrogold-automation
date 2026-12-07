# 最新状態

2026-12-07（日本時間）のTEST136。23:24のbuild5013実機は過去ログを照合中に停止。修正版build5015を固定公開した。照合中に状態が変わったフォルダの残りは保管し、次の起動準備へ進める。[実機手順とダウンロード](../README.md)・[修正内容](plans/test136-retention-read-changes.md)

Macでは旧版と同じ2つの停止条件で、変更したファイルの内容・保護対象8件と、新しい初回リスタート要求の受付・記録を確認。iPhone上の初回リスタート・商品確認・次周回は未受入。[再現と修正の検証](https://github.com/shuhei0720/necrogold-automation/actions/runs/47843439202)・[配布ビルドと関連試験](https://github.com/shuhei0720/necrogold-automation/actions/runs/47843406240)
