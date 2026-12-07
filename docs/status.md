# 最新状態

2026-12-07（日本時間）。TEST134。build5011の実機で、整理中の隔離フォルダのデバイス番号だけが保存計画の値と異なり起動前に止まった。番号が変わった契機は未確定。[計画](plans/test134-retention-device-number.md)・[実機手順](../README.md)。

同一APFSボリュームの再マウントで旧版の停止を再現。修正版は各回の公開記録と残存ファイルの属性を照合する。既に隔離されて照合材料が消えている残りは保管する。実機での整理完了、初回リスタート、商品確認は未受入。

修正版build5012を固定公開。旧版が作成した整理記録を使い、Macで保存先番号が変わった後の整理完了・保護対象の保存・次の記録作成を確認した。 [IPA・完全ソースと実機手順](../README.md)・[ビルドと関連試験](https://github.com/shuhei0720/necrogold-automation/actions/runs/47814196373)・[APFSでの再現試験](https://github.com/shuhei0720/necrogold-automation/actions/runs/47814255305)
