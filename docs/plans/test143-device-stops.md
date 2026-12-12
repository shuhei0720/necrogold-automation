# TEST143: 商品の扉を開けた後の停止2件を一般規則で直す

2026-12-12（日本時間）。状態: 実装・単体/関連回帰・実画像/再生の確認済み、実機未確認。build5025の実機2回分（どちらも商店の扉を開けた後に停止）を受領した。[開発フローの一般化優先の節](../development-flow.md) に従い、停止を系統に分類し、同系統の過去の対策と同じ規則で説明できる一般規則で直す。iPhone上の改善は未確認。

## 1. 実機根拠

受領ZIPの一覧とSHAは [実機台帳](../device-tests/README.md) のTEST143受領にある。今回からrunの終了記録に制御全体のトレース（[TEST142の記録の強化](test142-replay-trace.md)）が入り、2回とも開始時点から全部残っていた。`tools/replay_trace.py replay` で開発機（x86）で再生すると、iPhone（arm64）の判断と全項目一致した（1回目1226呼び出し、2回目1145呼び出し、差0）。止めた行は、再生に使うコアのコピーへ記録用の出力だけを足して特定した（製品のコードは変えていない）。

| 回 | 結果 | 直接の原因 | 系統 |
| --- | --- | --- | --- |
| 1周目1回目 e9430f70 | RS1回・6歩・扉1で `capture` | 左の扉から入り、画像125で3商品（宝箱・マイナーズキャップ・トーチ）と価格が全部見えた。商品判定（Ring、policy 19）は「全部見えた・対象なし」を作ったが、同じRingの陰性証明の検証（`coverage121_negative_certificate`）が「3つの価格の上下の幅が9pxを超える」で却下し、`NG2_RING_KERNEL` を返した。Controllerは判定の失敗として `capture` で停止した。宝箱の価格は他の2つより7px低い位置（sy+82..89）に描かれ、さらに宝箱の留め金の白い1画素（sy+74、価格と7行離れている）が価格の枠に入って、宝箱の価格の枠が高さ15px（sy+74..88）になっていた | 商品列の判定（価格の行） |
| 2周目1回目 9866e2dc | RS4回・5歩・扉1で `screen` | 上の扉の真下から扉を開けると、商品列が画面の最上端で切れて見えた（goods PARTIAL）。中へ1歩（UP）入る前の静止確認（`cycle_partial_static`）で、最上端の行（y=−5）の商品表示が1マス左にずれて（195→197）、また戻った（197→199）。下の完全な商品行（y=−4の7セル）と保護範囲は3枚とも同じ。197は「新しく見えた商品」として1回だけの再分類（新しいjob）に回り、199では戻った2セルが再び「新しい商品」に見えたが、1回だけの再分類はもう使っていたため ROUTE（validation 10）→ `screen` で停止した | 上端の切れた行の表示の揺れ |

再生で確認した止めた箇所: 1回目は `cycle_assess` の `result->status!=NG2_RING_OK`（status 5）。Ringの中は `ng2_ring_assess_rgba` の最後の `ng2_ring_negative_certificate` 失敗。2回目は `cycle_partial_static` の `cycle_partial_distant_dirt`/`cycle_partial_side_palette` がともに不成立（セル(−3,−5)のUNKNOWN↔ITEM）、続く再結合の3経路も不成立で `cycle_failure(…SCREEN)`。

## 2. 系統と過去の対策

| 系統 | 過去の同系統FR | 今回 | 過去の対策の形 |
| --- | --- | --- | --- |
| 価格の行（商品の画素が価格の枠に入る・宝箱の価格が低い） | FR-100-SIDE-SHOP（剣先1画素が価格群へ）、FR-105-CLOSED-PRICE-FLOOR、FR-106-SHARED-CLOSED-PRICE（105の適用漏れ）、FR-109（18画素未満の白断片）、FR-117-CLOSED-PRICE-BASELINE（2基線＋1下の幾何）、FR-118-POLICY17-PRICE-FRAGMENT（109の継承漏れ） | 1周目 | policyごとの価格の窓と許容の追加。同じ規則の継承漏れが3回（106・118・今回） |
| 上端の切れた行の表示の揺れ | FR-101-TOP-ALIAS（縮むだけ）、FR-106/107（投影の役割）、FR-115-CURRENT-PARTIAL-VIEW、FR-116-CURRENT-TOP-REVERSAL（元の複製ITEMが戻る）、FR-123-TOP-PROJECTION-RAIL、FR-125-PARTIAL-GOLD-CONTRACTION（大きいpotentialを保持） | 2周目 | 揺れの形ごとの許容関係・再結合経路の追加 |

## 3. 一般規則

### 3.1 価格の行（修正A）

一般規則（ゲームの描画から）: 商店の各商品は、商品の絵の真下に白い数字1行で価格が描かれる。価格は高さ9px以下・白18画素以上の1行で、上下に空行がある。商品の絵には白い光沢の画素があり得るが、それは価格の上にあり、空行で価格と離れている。通常の価格は1本の基線にそろい（上下の幅9px以内、sy+69..sy+89）、背の高い商品（宝箱）の価格だけが下にずれる（sy+82..sy+91、他の価格より下）。この「2基線＋1下」はFR-117で導入した幾何（`ng2_spg_price_row`）と同じ。

- 生成（`price_witness`、全policy共通）: 計る窓（sy+69から、通常はsy+89の手前まで）は変えない。列ごとの白画素の群を空行で行に分け（sy+90まで見る）、窓の中で18画素以上の行がちょうど1つ・それが最後の行・高さ9px以下・sy+89までに終わる（次の行が空き）なら、それを価格とする（`price_line`）。その上の18画素未満の行は商品の絵の画素として価格の枠に入れない。枠は従来どおり窓の終わりで切る。これ以外の形は従来どおり群全体を枠にする（安全側。従来の結果と同じ）。基線の共通窓の検査も従来どおり。
- 共通の判定 `ng2_price_row_layout`（`NG2ShopPriceGeometry.h`）: 3つの価格の枠が「全部が1本の基線（幅9px以内、sy+69..sy+89）」か「2つが基線・1つだけ下」かを決める。下の価格はFR-117の幾何（7〜9行の1行がsy+82..sy+91に収まる）なので上端はsy+82..sy+84、下端はsy+91以下で基線より下。窓で切れた枠も上端は同じ。下の候補がちょうど1つでないと不成立。
- 検証: Ringの `coverage121_negative_certificate`（policy 19）とControllerの独立検証 `cycle_coverage121_witness` の「価格の上下の幅9px以内」を、同じ判定へ置き換える（価格ごとの範囲sy+69..sy+89は従来どおり）。policy 20（看板2枚）は複数の行を許す既存の扱いのまま。
- 生成と検証の不一致: Ringの生成が「全部見えた」を作り、同じpolicyの陰性証明がそれを却下したときは、`KERNEL`（停止）ではなく「未確定（INCOMPLETE、`NG2_RING_COV_CERTIFICATE`）」として返す。陰性は作らない。Controllerは未確定のときの既存の続き（新しい画像・観測の1歩）を使える。受領した全画像では不一致は今回の1枚だけで、修正後は0件。

初版の実装は価格の窓をsy+91まで広げ、基線の検査から下の価格を外していたが、関連回帰で別のpolicy（9、`offer_footprint`）の既存の判定が変わった（`test_native_ring114` の1件: 完全陰性→未確定）。窓と基線は変えず、行の選び方と検証の帯の判定だけに絞った。最終版の関連回帰は全件HEADと同じ（後述）。

置き換える特例: coverage121のRing/Controllerの価格の帯の検査2か所を共通の判定へ。追加する特例は0（policyの分岐を足さない）。`closed_price_observe`（宝箱の識別つき）・`separate_price_negative_certificate`（layout 3）・`ng2_spg_price_row` の下の価格の選択は同じ規則の別の実装で、統合は次の段階（各policyの較正画像を集めてから）。

### 3.2 上端の切れた行（修正B）

一般規則: 画面の最上端の行（y=−5）は商品列の上部（看板・店主・名前の文字）が切れて見える行で、アニメーションや照明で1マス単位のラベルが揺れる。同じ静止の場面（同じlevel・同じ入力の後・移動なし）で、すでに分類（Ring）を済ませた画像に写っていた商品の範囲は、新しい証拠ではない。

- 既分類の上端の列（`cycle_top_seen`）: 同じ位置での再結合（新しく見えた商品・変化した部分・上の通路・上端の壁の4経路）が、分類済み（UNKNOWN・INCOMPLETE・PARTIAL）の分類元を置き換える直前に、その分類元のy=−5のITEMの列を足す。同じ持ち主・level・入力数・移動数・リスタート数のときだけ有効。実際の移動（`credit_unit_move`）と新しいlevelで消す。MOVEの権限は与えない。
- 上端の役割（`cycle_partial_top_roles`）で、UNKNOWN/FLOOR/DIRT→ITEMの変化のうち既分類の列のものは「戻り」（`CYCLE_TOP_RETURN`）とする。`cycle_partial_top_alias` は役割が「縮み（ALIAS）」と「戻り」だけなら静止の確認を通す。既分類でない列への新しい商品の出現は従来どおりITEM（1回だけの再分類・新しいjob）。増えた分の検出（`cycle_top_projection_growth`）と上端の壁（`cycle_top_wall_data123`）は従来の役割（既分類の列を渡さない）のまま。
- 下の完全な行（y=−4）のITEMと保護、近傍、判断（同じUP）、Motionの直接零は従来どおり全部要求する。

これでFR-101（縮み）・FR-116（元の複製が戻る）・FR-125（大きいpotentialの保持）と今回（ずれて戻る）を「既分類の範囲の内側の揺れは新しい証拠ではない」1つの規則で説明できる。追加する特例は0（既存のtop_aliasの関係を広げる）。FR-116/125の個別の経路の統合は、その較正の場面を試験で再現できることを確かめてから次の段階で行う。

Controllerの状態に6項目（既分類の列と同一性）を足すため、制御の状態の大きさ（トレースの `image_bytes`）が変わる。TEST143のトレースは新しいbuildの `replay_trace.py` では「layout differs」で再生できない（従来どおりの設計）。今回の確認は、古い画像を先頭に写して足した項目を0にする作業用の写しで行った（Git外）。

## 4. 安全

- 未観測の商品を陰性にしない: 修正Aは価格の枠の読み方だけを変え、対象の全探索・名前の拒否・候補の保持は変えない。修正Bは陰性を作らない（分類済みの範囲の揺れで追加の分類を省くだけで、全部見えた後の判定は従来どおり必要）。
- 入力の権限・ACKと実変位・UNKNOWN無再送・期限・1回だけの再分類は変えない。

## 5. 試験

- 修正A（`tests/test_native_price_line143.py`、Red→Green）: policy 19の既存の手続き的な商店で、1つ目の価格を5px下へずらし、その上に白1画素を置く → 完全陰性・価格の枠はsy+83から（窓で切れて高さ6）・Ring証明1・Controllerの独立検証1。反例（未確定のまま、`KERNEL` にしない）: 価格の下に白画素、下にずれた価格が2つ、下の価格がsy+89を越える（8px下）、下の価格の上端がsy+82未満（3px下）、18画素以上の行が2つ。対象の商品を下の位置に置いても候補/対象が保たれる。証明の改ざん（上端がsy+82未満・sy+91から・sy+86から・sy+85から高さ4・高さ10・下の価格が2つ）をRing/Controllerの両方が拒否し、基線の帯の中へ戻した枠（従来も合格）は合格のまま。Redは実装前に7件失敗（主の場面は実機と同じ `(5,0,0,19)`）。
- 修正B（`tests/test_native_top_return143.py`、Red→Green）: 下の行x=−1..3、上端が右寄り{1,2,3}（job 1）→左寄り{0,1,2}（1回だけの再分類でjob 2）→右寄りに戻る → job 2のまま、SEARCHへ戻り停止理由なし、次にUPの1歩。Redは実機と同じ `HELD`・`screen`（17）。反例: 既分類でない列（x=−1）にも商品が出る → 新しいjobなし・MOVEなし（従来どおり）。既分類がないときの増加は従来どおり新しいjob。
- 関連回帰（修正A）: ring/shop/goods/coverage/closed/price系50モジュール。42合格、8つはHEADでも同じ試験が同じく失敗（CIの対象外の旧試験。goods111・closed_price_controller106・continuous_shop116・offer_coverage104・observed_shop_controller104・shop066・ring114の1件・shop_controller102）。失敗の試験名の集合がHEADと一致することを確かめた。
- 関連回帰（修正B）: partial/top/upper/cycle/motion/passage系とCIで実行する全native試験（121モジュール）。105合格。失敗16のうち11はHEADでも同じ試験が同じく失敗（clear_stationary095・continuous_shop116・full_footprint102・offer_coverage104・partial_continuation095・partial_reacquire098・ring114・stationary_texture085・stationary_wait076・recover087・target_assessment087。CIでは別の選択や実行環境）、5は手元の実行の仕方による読み込み失敗（同階層のmoduleを `tests.` なしで読む。cycle_client094/095・irregular_client110・motion_referencesなど。HEADでも同じ）。
- 実画像: 受領した14run・商品が見える/一部見える43枚で、修正Aの前後の判定を比べた。変化は今回の125だけ（KERNEL→完全陰性・policy 19）。他の陰性1枚と未確定41枚は不変。
- 再生: 1回目は画像125のRingの結果だけを新しいRingの結果に差し替えてControllerを進め、陰性の受理（`NEGATIVE_PAUSE`、独立検証の失敗なし）→PAUSE→リスタートへ進むことを確かめた。2回目は新しいControllerで再生し、199より前の全呼び出しが記録と一致（197の再分類も同じ）、199で停止せずjob 2のままSEARCH（state 0）へ戻ることを確かめた（記録はHELD・status 5）。その後の上への1歩は拍の再同期（実画像の続きがない）のため再生では出ない。単体試験で確かめた。
- 旧規則の試験の製品コアでの実行（`test_native_earlier_rules_on_product142`）とCIのホスト試験（`tools/ci_host_local.py`）を手元で合格させてからCIへ。

## 6. 未確認

- 宝箱の識別（既存の閉じた容器、gold/dark被覆0.95）は今回の画像で0.948/0.938とわずかに届かなかった。修正Aは識別に頼らないため今回は変えない。
- 修正後の実機での改善は未確認。
