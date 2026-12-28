# P1.5 取得元geometryを要求する診断クライアント

2026-11-05（日本時間）。[NG-G1計画](../plans/p1-source-geometry.md)で予定した「取得元ビルド成功後」のクライアント段階。API版1.98.14-ngg1のIPAは実ビルド・検査成功。新クライアントは端末未実施。

## 実装

`--source-geometry`を親→worker→collectへ渡す。最初のdevice_infoの新capabilityを必須にし、失敗・欠落時はlaunch/screenshot前に停止。元の3形式条件にgeometry指定を追加し、旧版での無視、形式・実寸・出力EXIF・取得元メタデータの不一致を失敗として残す。

原画像のデコードは従来の1回。既存の整合性verifyと画素検査は保持し、新モード用にもう一度デコードしない。回転、縦横リサイズ、再符号化を追加しない。入力側point寸法は画像側image_point寸法と区別し、入力未承認/P1未合格の状態を維持する。指定なしの既定取得経路を保持。R12は変更しない。

## TDDと結果

- 実装前はcapability不成立でもゲーム起動/取得へ進み、旧応答を受理する失敗を観測。
- 追加の出力EXIF制約は2/6/8を受理するRed→拒否Green。
- sourceから40.5になる値を申告側40.499999999に変えた場合、誤った幅40を受理するRed→拒否Green。期待幅は申告値ではなくsource再計算から求める。
- 画像検査を故意に二重実行した変異で、実decode入口の呼出回数が3→6となる失敗を観測。変異除去後Green。
- **全131ホスト試験成功、25.025秒**。[全ログ](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/validation/p15-client-full-final.txt)。追加16試験と既存115試験。複数の不正metadata・向き・境界をsubTestで確認。
- ホスト試験は模擬画像/応答を含む。iSHでの実行、UIKitからの画像、速度は未確認。

## 独立レビュー

| 観点 | 担当 | 結果 |
| --- | --- | --- |
| 設計 | p15_geometry_design_review | 第1回P0/P1なし、丸め境界のP2を再現。修正後第2回で元sourceからの再計算・EXIF検査を確認し残指摘なし |
| 異常系・網羅 | p15_geometry_test_review | 第1回P0/P1なし、decode回数監視のP2。実decode入口監視へ強化し、第2回で独立した二重decode注入が3!=6として失敗することを再現。残指摘なし |
| 安全・運用 | p15_geometry_safety_review | 第1回P0/P1/P2の修正必須指摘なし。新geometry/取得元情報の試験とsh構文確認。readerは停止要求のみ、実機の停止完了未確認という説明を維持 |

試験追加で実際のJPEG/PNGファイルの形式・寸法と原バイト保存を確認したが、取得元UIKitのcodec選択/実描画は端末確認が必要。元IPAレビューの依存commit/Cargo.lock記録不足P2は[別記録](ngg1-implementation.md)に残る。

## 現在の8工程

①既存8項目計画のクライアント段階、②③同計画の独立設計/網羅レビュー、④⑤Red→実装→Green、⑥独立実装レビューと修正確認まで完了。⑦としてIPA・P1.5全文・[TEST-010](../device-tests/010-source-landscape.md)を提示する。⑧人間レビュー後のリファクタリングとP1実機合格は未完了。
