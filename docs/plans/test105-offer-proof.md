# TEST105: 観測された商品列と閉じた赤色宝箱

2026-11-15（日本時間）。[要件](../requirements/necrogold.md)のGOODS-01/02・RESET-01、[対象判定契約](https://github.com/shuhei0720/necrogold-automation/blob/test177-build5062/docs/contracts/target-assessment.md)、[修正記録](../fix-records.md)を根拠にする。実機の改善は未確認。

TEST104の実1・2は通常workerのUNKNOWN/INCOMPLETEを採用しており、リスタート命令を発行していない。通信や期限切れではない。実1は商品の表示名が右看板を分断し、左看板30×29と右断片29×17の上端は同じ29だが、中心yが43/37に分かれ、旧policy9の同一中心条件を満たさない。実2は3商品・3価格・両raw capが見えるが、閉じた赤色宝箱の下の粗いセルだけUNKNOWN。既登録の灰黒/紫宝箱とは外見が違い、旧形状・色条件も不成立だった。

policy9へ、実在する隣接看板の同じ上端と完全な片側看板による別の正の幾何証明を加える。旧full/full証明は維持。各部品の18×16以上・150画素以上・ROI・横72±2を保持し、断片の上端は基準看板と完全一致、短い高さ、幅差2以内を要求する。商品行は完全側の中心へ固定し、断片の中心へずらさない。既存の下だけ残った断片・上端がずれた看板の拒否を維持する。RingとControllerで独立に検査する。

実2には独立policy10を追加する。nativeだけで閉じた赤色宝箱の派生数値featureを使い、旧bank・i386・全商品名登録を変更しない。既存と同じicon .94、gold/dark IoU .94・coverage .95と同一36×33 poseを要求する。候補保存・全商品帯の対象探索・強い対象語vetoを先行し、正に識別した1宝箱の下だけUNKNOWNを許す。他の商品の下はFLOOR、DIRT/STONE/GOLDは拒否。SceneのセルをFLOORへ書き換えない。

policy10も正確な3ITEM/11保護、両端のFLOOR、2看板、中央の全商品帯、両raw cap、3価格・余剰0を必要とする。既存slotのignored証明へ識別結果を格納し、対象探索の36×67領域は残す。Ringは既存policy9の数値証明へ正規化して二重検査し、Controllerは元Sceneと数値証明を独立に検査する。価格の認識は通常の商品列の69..89帯を使い、旧容器用価格規則を変更しない。

変更部のassertion Redから始め、看板断片の左右、対象・候補、欠けた看板、ずれた上端、壊れた蓋、色違い、未登録容器、未知床の別商品、偽造証明を確認する。通常producer→Controller→保存・intent→RESTART ACK→新floorの接続を確認する。既存policy9の床欠落・保護・候補保持のassertを変更しない。回収・Runtime・入力予算・期限・UNKNOWN無再送は範囲外。
