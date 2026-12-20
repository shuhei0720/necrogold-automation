# 修正記録表

2026-11-13（日本時間）からの再発防止用台帳。対策の履歴と確認できた範囲を残す。**この表への記載、単体試験の合格、保存済み画像の校正、特定の実機回の成功は、問題の恒久的な解消や全配置での改善完了を意味しない。** 過去に対策を入れた問題も、新しいエラーの原因候補から除外しない。

- 修正日は資料で確認できたコード変更・対策導入の日付で、改善完了日ではない。日付を特定できない記録は「未特定」とする。
- 改善確認方法には単体、保存画像の校正、静的照合、特定実機回の実績を区別して記す。実機での再現や改善確認を台帳への記録の前提にせず、未確認は未確認のまま残す。
- 再発数は、対策変更後に同じ原因が再観測された回数。改善が実機で確認できていたことを前提にしない。継続・真の回帰・原因未確定の再発疑いを注記して区別する。同じ「停止」「UNKNOWN」だけで同原因と決めない。
- 過去は統一集計されていないため、根拠が揃わない数値は「未集計」とする。0も改善完了の根拠にはしない。回数を更新するときは対象版と根拠への参照を残す。
- 修正前に事象・原因・関連IDを検索し、リンク先の適用条件と未確認も読む。既対策を維持できる関連試験を選び、同原因なら既行の再発数と対策を追記する。別原因なら関連IDを付けて新行にする。

後方整理の範囲はTEST061〜089の主要な停止、認識、保存、判定。全ての変更を網羅したとはしない。TEST034〜060は確認できた主要記録を追加する。新規の修正は以降この形式で継続する。

## 起動・同期・入力予約・再観測

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-061-SYNC | 2026-11-10 | 初歩前BEAT停止・0歩 | 公開前の拍追跡失効を初歩の停止へ直結 | 確実未送信の初歩だけ元12秒内でslot・modelを撤回し再取得 | [計画/限界](plans/test061-verified-progress.md)、[検証](reviews/test061.md)。公開C/合成時計で境界確認。次の061実機は0歩を含み、全体改善は未確認 | 未集計 |
| FR-061-VISUAL | 2026-11-10 | ACK後UNKNOWN/次拍期限で停止 | 入力窓と画像確認の期限が混在し、真の確認後の次位相を選べない | schedule/visual期限を分離し、真の移動確認後だけ新しい位相選択へ | [検証](reviews/test061.md)。入力成功と変位を区別した単体/Runtime補助。061実機の別UNKNOWN停止を成功へ読み替えない | 未集計 |
| FR-062-QUIET | 2026-11-10 | 初歩直前の遠方揺れで再予約枠を使い切る | 判断が変わらないDIRT/UNKNOWN差でも初歩票を撤回 | full5判断・金・保護・近傍・厳密静止が不変な揺れだけ同ID保持 | [計画](plans/test062-device-cycle.md)、[単体](../tests/test_native_device061.py)。元期限/actual commit境界を確認。適用外の揺れは未解決として残す | 未集計 |
| FR-062-SAMPLING | 2026-11-10 | visual期限が残るのにACK後3評価を使い切る | 確認が早い画像へ集中 | UNKNOWN確認を元周期の¼/1周期へ分散 | [検証](reviews/test062.md)。公開Cの評価時刻と元visual期限を確認。後続画像の実MOVEDを捏造しない | 未集計 |
| FR-063-UNSENT | 2026-11-10 | state1の未送信MOVEが純期限超過でCAPTURE停止 | 10ms窓を越えた確実未送信に回復経路がない | 同world/判断/厳密静止で旧IDを退役し、新しい将来拍へ戻す（「同world」の地形の比べ方はTEST150でTEST149の1つのマスの規則へ。FR-150-UNSENT-STILL-VIEW） | [計画](plans/test063-unsent-deadline.md)、[単体](../tests/test_native_unsent_continuous.py)。送信済/UNKNOWN拒否と旧期限・旧callback不活性を確認 | 未集計 |
| FR-064-INITIAL | 2026-11-10 | 再fit後も初歩前SCREEN停止 | 旧quiet50msの外側にある無害な遠方差を拒否 | 公開済み初歩のquietを100ms準備窓へ揃える | [検証](reviews/test064.md)、[単体](../tests/test_native_device064.py)。actual commit/旧期限・権限の境界確認。実機の0歩一般解消とはしない | 未集計 |
| FR-064-ENTRY | 2026-11-10 | 開扉後、下商品へ近づく前に未送信停止 | PARTIALを含む同入口床の再検証をsafe_floor条件が拒否 | 実移動/lead確認済み・同入口床1歩に限定し遠方palette差を保持 | [計画](plans/test064-stationary-step.md)、[検証](reviews/test064.md)。同full5/金/保護/局所/厳密静止を単体確認。下商品未観測は完了にしない | 未集計 |
| FR-065-PENDING | 2026-11-10 | 2歩後にstate0/pendingの純期限超過でLATE停止 | FR-063-UNSENTはstate1だけで、撤回済みSAME/FRESH待機を対象外 | 確実未送信pendingだけ旧proof予算内の新将来拍へ戻す | [計画](plans/test065-pending-unsent.md)、[単体](../tests/test_native_device065.py)。元event/期限/旧ID不活性と入力credit不変を確認。stateの違いを同原因再発へ即加算しない | 未集計 |
| FR-066-ACTION | 2026-11-10 | 入店後PARTIAL/reason8、または閉扉reason5で停止 | quietが入口reason5の次FLOORだけに限定 | 実進入後PARTIALの同床、または同DOORに限り遠方材質差を保持 | [計画](plans/test066-shop-action.md)、[単体](../tests/test_native_shop066.py)。元ID/全期限/保護/同判断を確認。商品未観測は保持 | 未集計 |
| FR-067-GATE | 2026-11-10 | 既知の床入口でBLOCKED後に終了 | 安全な静止入口を別IDで再評価する手段がない | 1run1回の独立静止・fresh HUD・新将来拍で入口を再取得 | [検証](reviews/test067.md)。旧event/歩数と元12/45/180秒、再送禁止を公開Cで確認。物理的未移動の原因が不明な回は不明のまま | 未集計 |
| FR-069-GATE | 2026-11-10 | 開扉前の未送信票を静止UNKNOWNで拒否 | 旧quietの静止証拠が不足する閉DOOR場面 | 旧IDを撤回後、独立静止pairとfresh HUDで1run1回の別ID再観測 | [計画](plans/test069-collection-gate.md)、[単体](../tests/test_native_gate069.py)。ACK/UNKNOWN再送と元期限延長を拒否。開扉・進入・商品を別確認 | 未集計 |
| FR-070-CADENCE | 2026-11-10 | 約2拍/3拍に一度の移動 | 最後の確認を1周期待つ評価配置と、前面/再検証の10ms窓超過 | 元visual期限内に最大8回の短間隔確認。準備証拠を保持し重い画像整理を入力後へ移す | [計画](plans/test070-cadence-lighting.md)、[単体](../tests/test_native_cadence070.py)、限定Runtime。元最終機会/全期限維持。特定実機の毎拍区間は全経路合格ではない | 未集計 |
| FR-071-SHIELD | 2026-11-10 | 開扉後2商品だけ見えて入店前停止 | 金壁背後の斜め2セルFLOOR/DIRT差で同入口票を撤回 | 開扉ACK後・未入店・両PARTIALの同入口床に限りshielded差を保持 | [検証](reviews/test071.md)、[単体](../tests/test_native_shop071.py)。同full5/全保護/厳密静止/全旧時刻を確認。2商品を全体確認にしない | 未集計 |
| FR-071-TERRAIN | 2026-11-10 | reason6/DIRT→reason7/FLOORの新判断で停止 | 旧未送信票が最新の開通判断と一致しない | 旧票を永久撤回し、独立静止/完全判断後に別ID・将来拍へ（入口の外で静止した画面では、TEST151の1回のキー入力の規則が同じ押し方として先に保つ。FR-151-ONE-PRESS） | [計画](plans/test071-observed-entry.md)、[単体](../tests/test_native_terrain071.py)。開通を歩数creditへ変換せず、元期限/入力予算を維持 | 未集計 |
| FR-072-PROTECTED-GOLD | 2026-11-11 | PARTIAL商品の保護maskが隣の金壁へ重なり入店拒否 | 不通行GOLDと進入する床の保護を一律扱い | 保護GOLDと歩行床を分け、同じ観測入口床だけ保持 | [検証](reviews/test072.md)、[単体](../tests/test_native_observation072.py)。商品床/近傍の保護を維持し、保護された商品への進入を許さない | 未集計 |
| FR-072-OBSERVE | 2026-11-11 | 経路不変のreason8でSAMEchain2に達し停止 | 遠方palette変化だけでも同一床の再予約を消費 | 元ID quietと、確実未送信の独立再観測を元予算内で追加（元ID quietはTEST151で1回のキー入力の規則へ置換し、理由7にも広げた。FR-151-ONE-PRESS） | [計画](plans/test072-approach.md)、[単体](../tests/test_native_observation072.py)。元anchor/同判断/厳密静止/元12秒・chain/run予算を確認 | 未集計（TEST148周4で理由7の同じ形を再生で確認。FR-151-ONE-PRESS） |
| FR-073-PAUSE | 2026-11-11 | 候補なし時の再開直後PAUSEが画面に反映しない | RESUME/RESTART ACK直後に、描画後の新FLOORなしで予約 | 既知ACK後200msと、その後のstable/current-prefix FLOORを要求。新候補を未送信skipより優先 | [計画](plans/test073-restart-pause.md)、[単体](../tests/test_native_ui073.py)。元入力権限/商品優先を確認。200msの端末最短受付・十分性は未受入 | 未集計 |
| FR-074-FADE | 2026-11-11 | 暗い初期候補が消えても旧口へ進む | 描画途中の初期候補を固定したまま歩行を開始 | UI後の独立新観測と初歩前の同原点2画像で候補再確認 | [計画](plans/test074-visible-evidence.md)、[単体](../tests/test_native_view074.py)。旧票/slot撤回と金・商品優先を確認。全候補見逃し率の改善とはしない | 未集計 |
| FR-076-STATIONARY | 2026-11-11 | 通路・通常床で未送信静止UNKNOWNを終了扱い | 不確実画像を待つ間の元anchor/PW保持経路がない | 無入力で独立再観測し、元anchor/PW/時刻内でだけ再判断 | [検証](reviews/test076.md)、[単体](../tests/test_native_stationary_wait076.py)。移動/UNKNOWN入力の再送を拒否。未収録未来の成功は未確認 | 未集計 |
| FR-076-PASSAGE | 2026-11-11 | 金なし通路の未送信lateがCAPTURE停止へ進む | 既回復条件が金可視床だけを想定 | 厳密CLEAR・既知床通路の確実未送信late回復を追加（地形の完全一致はTEST150で1つのマスの規則へ。FR-150-UNSENT-STILL-VIEW。出し直した一歩の除外はTEST153で外した。FR-153-PASSAGE-REISSUE-UNSENT） | [計画](plans/test076-stationary-recovery.md)、[単体](../tests/test_native_passage_unsent076.py)。元期限・旧ID・UNKNOWN無再送を確認 | 未集計 |
| FR-077-PALETTE | 2026-11-11 | 通路へ2歩後、off-step近傍palette差で停止 | 固定通路の無入力待機でも局所差を一律拒否 | 元口/外床・元anchor/PW固定の限定局所差だけ許可 | [検証](reviews/test077.md)、[単体](../tests/test_native_passage_palette077.py)。次セル/壁/保護/元期限の拒否を確認 | 未集計 |
| FR-077-NEW-GOLD | 2026-11-11 | 開扉後、新しく見えた遠方GOLDで未送信停止 | 金集合の追加を同票の変更として拒否 | 開扉後/実進入後PARTIALの同票に、元・直前金を全保持した遠方新金だけ許可 | [計画](plans/test077-shop-visibility.md)、[単体](../tests/test_native_open_entry077.py)。既金消失/保護変化/近傍変更を拒否。全種類の新金を許すものではない | 未集計 |
| FR-079-DIRT | 2026-11-11 | 遠方DIRT→FLOORで未送信の掘削票が停止 | reason6/DIRT票のquietが床票だけに限定 | 閉金扉2ahead・垂直金pairと両近傍不変の同DIRT票だけ保持（TEST151で1回のキー入力の規則へ置換。FR-151-ONE-PRESS） | [検証](reviews/test079.md)、[単体](../tests/test_native_dirt_ticket079.py)。full5/strict0/元期限・入力credit不変を確認 | 未集計 |
| FR-080-CLOSED-MOUTH | 2026-11-11 | 通路候補の口が壁と分かった後もNO_PATH停止 | 到達済みの閉口を候補から退役できない | ACK実MOVED到達と独立2観測・静止・同壁口を証明した候補だけprivate closedへ | [計画](plans/test080-sparse-gate-closed-mouth.md)、[単体](../tests/test_native_closed_mouth080.py)。未知口/壁掘削/世界全体の店なしを拒否 | 未集計 |
| FR-081-REFRESH | 2026-11-11 | 閉入口へ向かう床票が遠方STONE差で停止 | 元観測再取得が遠方STONEのpalette変化を対象外 | 入口の固定幾何・近傍・同判断を保持する限定再観測 | [検証](reviews/test081.md)、[単体](../tests/test_native_closed_refresh081.py)。元票の退役/旧ID不活性・全予算を確認 | 未集計 |
| FR-085-SCHEDULE | 2026-11-12 | 真のMOVEDを確認した直後、次票の予約資格不足で停止 | 遅い確定が次拍source200ms条件に間に合わない | 元proof/D/準備窓と未発行nextに限り既再同期へ移す | [計画](plans/test085-verified-scheduling.md)、[単体](../tests/test_native_proof_scheduling085.py)。同拍の時刻延長や未確認移動creditを拒否。金扉前の全待ち時間短縮は未確認 | 未集計 |

## 地形・候補・開扉・実変位

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-066-PAUSE-ICON | 2026-11-10 | 商品が見えるのにFLOORをUNKNOWNと判定 | pause縦棒が11/12pxに分断し元13px openingが不足 | 元13px優先を維持し11px fallbackを追加 | [検証](reviews/test066.md)、[単体](../tests/test_native_icon066.py)。受領67原画中143のみ補正・他66 Scene一致。全表示条件の認識完了ではない | 未集計 |
| FR-067-CLOSED-UNIT | 2026-11-10 | 閉入口へ実1歩進んでもUNKNOWN | 元textureの95%条件不足 | UNKNOWN限定の閉入口一意unitに、強い地形detailの独立証拠をAND | [計画](plans/test067-motion-confirmation.md)、[単体](../tests/test_native_motion067.py)。元73候補/強度/差/支持/2領域を保持。未確定の他原画はUNKNOWN維持 | 未集計 |
| FR-068-LOWER-GOLD | 2026-11-10 | 下端の金壁が見える回で0歩 | 金対がgrid外またはHUD除外内で金候補にならない | 下端の一意raw金対をhintにし、観測済みDOWN床だけ1run1入力 | [計画](plans/test068-fringe-collection.md)、[単体](../tests/test_native_fringe068.py)。119原画中該当5枚だけ補正。未観測gridや次2歩目を作らない | 未集計 |
| FR-072-NARROW-OPEN | 2026-11-11 | 狭い通路で扉が開いても8UNKNOWN | 元textureの支持不足でDOOR→FLOORの0変位を証明できない | 元開通条件に独立したdetail2帯を追加 | [計画](plans/test072-approach.md)、[単体](../tests/test_native_door072.py)。開扉0歩、進入別確認。FR-090の薄鉄型誤認とは別条件 | 未集計 |
| FR-074-OPEN-GRADIENT | 2026-11-11、追加2026-11-13 | 開扉後2商品だけで停止 | 既開通の0変位を元面だけで確認できない。090実3もDOOR型は正しいがtexture不足でUNKNOWN | 旧証明を維持し091で独立blur絶対品質とraw/detail/unique bracketの別zero証明を追加 | [検証](reviews/test074.md)、[旧単体](../tests/test_native_motion074.py)、[091受領](reviews/test091.md)。旧46画像比較の合格を今回条件の解消と扱わない。未観測商品は未確認 | 過去未集計＋今回1（090実3の継続。旧対策削除による回帰は未確定） |
| FR-074-CLEAR-UNIT | 2026-11-11、追加2026-11-13 | 金なし通路の実unitをUNKNOWNと判定 | 旧地形証明の対象外条件が継続。090実2は左raw帯runner支持不足/blur競合差不足 | 旧証明を維持し091で全旧STONE保存・非共線DIRT・raw/world/axisをANDする別unit証明を追加 | [計画](plans/test074-visible-evidence.md)、[旧単体](../tests/test_native_motion074.py)、[091受領](reviews/test091.md)。過去の実変位と未来nextの安全性を別に確認。全通路への一般化は未受入 | 過去未集計＋今回1（090実2で適用外条件が継続。旧対策削除による回帰は未確定）＋TEST140で1（dc813817、石1個で091の適用外。旧対策は維持し、FR-140-CLEAR-MATERIAL-UNITで別証明を追加） |
| FR-075-STATIC | 2026-11-11 | 静止した次床の入力前確認がUNKNOWN | texture支持283で元300に不足 | UNKNOWN限定で旧強度・競合条件と独立zero証拠を追加 | [検証](reviews/test075.md)、[単体](../tests/test_native_static075.py)。全73 cacheの1,898比較同値。別方向移動をzeroにしない | 未集計 |
| FR-075-UNIT | 2026-11-11 | UP実1歩が8UNKNOWNで停止 | 元blur/texture面だけでは実unitを確認できない | 原画の明確な移動へ限定した独立unit証拠を追加 | [計画](plans/test075-motion-rpc.md)、[単体](../tests/test_native_motion075.py)。raw/phase/地形/別面をANDし、合成時計と原画像校正を区別 | 未集計 |
| FR-078-CLOSED-UNIT | 2026-11-11 | 金扉前へ実UP1歩進んで停止 | 閉扉の狭い画面では元の独立texture帯が不足 | UNKNOWN限定で全旧金exact/unique9/raw73と固定3面・2帯をAND | [検証](reviews/test078.md)、[単体](../tests/test_native_closed_gate078.py)。受領078の資格付きreferenceでMOVED採用を当該回に確認。全配置/開通/商品成功とはしない | 未集計 |
| FR-079-GOLD-REVEAL | 2026-11-11 | 実1歩で金壁・閉扉が新露出し8UNKNOWN | singleton金からbracketへの増加を旧motion幾何が扱わない | 旧金/旧STONE非共線・新2セル旧UNKNOWNと全強面の一意unit証明 | [計画](plans/test079-gold-reveal-dirt.md)、[単体](../tests/test_native_revealed_gate079.py)。旧known/partial全STONE条件は維持。新露出一般を許可しない | 未集計 |
| FR-080-SPARSE-GATE | 2026-11-11 | 狭い閉扉前で実unitを確認できない | 元phase全73がINF、旧強面の独立帯も不足 | 固定openingmask・全依存/UI除外による別phaseと旧強面をAND | [検証](reviews/test080.md)、[単体](../tests/test_native_sparse_gate080.py)。元算術/unit/強度/差/帯/全候補比較を保持。旧各helperは変更しない | 未集計 |
| FR-081-SIDE-GATE | 2026-11-11 | 実1歩で側方の金入口が出現して停止 | 元閉扉証拠がその側方幾何を対象外 | 側方bracketと旧固定面の限定unit証明を追加 | [計画](plans/test081-batch-stops-evidence.md)、[単体](../tests/test_native_side_gate081.py)。方向/非unit/保護の拒否を確認。候補見逃し全般の改善とはしない | 未集計 |
| FR-081-CLIPPED-ENTRY | 2026-11-11 | 上端で商品が一部見えても入店できない | 部分商品の入口視認と保護を旧条件が対象外 | 観測床と部分商品の幾何を限定して入口進入を保持 | [検証](reviews/test081.md)、[単体](../tests/test_native_clipped_entry081.py)。商品保護/元期限を維持し、一部表示を商品確認完了にしない | 過去未集計＋今回2（092の同配置2runで投影端/遠方差による適用外が継続。旧対策削除ではない） |
| FR-082-MATERIAL | 2026-11-12 | 逆方向へ向かう/初回候補を見送る | DIRTの色境界で床・半可視床・石を誤認 | 旧DIRTだけに固定raw pixel・独立帯・分散等の追加証拠 | [計画](plans/test082-materials-motion.md)、[単体](../tests/test_native_materials082.py)。97原画の材質変化と下記FR-082-REGRESSIONを確認。未解明停止をこの対策で改善済みにしない | 未集計 |
| FR-082-CLEAR-UNIT | 2026-11-12 | 無金通路で実UP1を確認できない | 原rawが旧.45条件外、既地形/別面の組合せが対象外 | 既074/075証明へ旧STONE/非共線DIRT/一意性・独立面を追加AND | [検証](reviews/test082.md)、[単体](../tests/test_native_passage_motion082.py)。旧known27維持、旧UNKNOWN9中1だけ校正変化。残8を成功にしない | 未集計 |
| FR-082-REGRESSION | 2026-11-12 | 既確認LEFT1が素材補正後にUNKNOWNへ回帰 | 正しいFLOOR復元で8px競合支持が増え、旧blurの15pp差を失う | 旧helper/材質補正を維持し、別のraw gradient強条件をANDするB2を追加 | [原因と追試](reviews/test082.md)、[単体](../tests/test_native_passage_motion082.py)。source116→126の公開Redと修正後の旧known27全保持を確認。配布前に検出した回帰1件の記録であり、恒久再発なしの保証ではない | 未集計（配布前回帰1件を本行に記録） |
| FR-083-LOWER-GOODS | 2026-11-12 | 下の商品が未観測のまま左へ歩く | 商人HP下の床がDIRT、旧GOLD距離目標が左へ偏る | 独立2帯の床証拠を追加し、実入店/PARTIAL/ITEMだけ画面端overflowを減らす床目標へ | [計画](plans/test083-first-gold-goods-view.md)、[単体](../tests/test_native_outer_floor083.py)・[商品目標](../tests/test_native_shop_framing083.py)。原297/343でDOWN選択。未収録先の可視は未確認 | 未集計 |
| FR-083-FIRST-GOLD | 2026-11-12 | CLEAR金0→CANDIDATE金1の実LEFT1がUNKNOWN | 単金初露出は旧unit証拠の対象外 | 旧全STONE/非共線DIRT/unique9/raw有限unit/blur/phaseの専用AND | [検証](reviews/test083.md)、[単体](../tests/test_native_first_gold083.py)。適格原115だけ変化、旧113/INF/UNKNOWNを保持 | 未集計 |
| FR-084-MOUTH | 2026-11-12 | 黒上半/床下半や上左の口候補を見送る | 粗いtile判定では観測床・片壁/他UNKNOWNを拾わない | raw床・口/外床・壁の別証拠で限定候補を回復 | [計画](plans/test084-mouth-icon.md)、[単体](../tests/test_native_shadow_floor084.py)・[候補](../tests/test_native_supported_mouth084.py)。257原画の通常cellを保持し指定3候補だけ校正変化 | 未集計 |
| FR-084-PAUSE-ICON | 2026-11-12 | 商品可視後もポーズせず停止 | pause記号が9px断片になり旧13/11pxでも不足 | 元fullROI/IoU.8下で9px断片の追加証拠 | [検証](reviews/test084.md)、[単体](../tests/test_native_icon084.py)。原379の認識を確認。全表示圧縮条件への一般化は未受入 | 未集計 |
| FR-085-CLEAR-STATIC | 2026-11-12 | 無金通路の再観測待機が不成立 | 元2拍W内に静止を確定する独立背景証拠がない | zero-onlyの背景proofを追加し元W内の独立静止を確認 | [検証](reviews/test085.md)、[単体](../tests/test_native_stationary_texture085.py)。移動creditへ流用せず、金扉前の待ち時間とは別に扱う | 未集計 |
| FR-086-CORNER | 2026-11-12 | 角通路候補を見送りリスタート上限へ | 旧口候補が固定cornerの床/壁形状を対象外 | 観測口/外床と両壁・壁列支持、最短床3以内のvantageだけ接近 | [計画](plans/test086-vantage-gold.md)、[単体](../tests/test_native_corner_vantage086.py)。原417 Scene/旧known維持、既知誤陰性093だけ候補差。見逃しゼロではない | 未集計 |
| FR-086-SINGLE-GOLD | 2026-11-12 | 単金1→1を保持した実歩で停止 | 既unit幾何がこの金集合を対象外 | 旧15段のUNKNOWN後にraw/phase/blur/axis/geometry全ANDの専用unit | [検証](reviews/test086.md)、[単体](../tests/test_native_single_gold086.py)。原101/110を校正、他適格6画像UNKNOWN維持。旧081実5の金1→2とは別に未確認を残す | 未集計 |

## 保存・診断・対象判定

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-068-REWRITE | 2026-11-10 | 同UUIDの回収再開が長く、次ゲームが開かない | 完成画像も同bytes再write/両journal保存していた | 全source/prefix/hash検証後に完成画像の再writeを省く。native結果と回収状態を分離表示 | [検証](reviews/test068.md)、[回収単体](../tests/test_native_collection068.py)。既完成/fragmentだけ/欠損/変化を区別。初回共有保存負荷は別のFR-069-SPOOL | 未集計 |
| FR-069-SPOOL | 2026-11-10 | 12/16画像など未回収でも終了表示 | 共有mountへの細かいatomic保存が90秒枠を消費 | iSH local原本と安全terminal独立300秒回収、全画像確認後に単一ZIPを共有へ公開 | [計画](plans/test069-collection-gate.md)、[回収](../tests/test_native_collection069.py)・[出版](../tests/test_native_publication069.py)。全保存/receipt前の終了・次startを拒否。対象判定の長時間化とは別 | 未集計 |
| FR-075-JSON | 2026-11-11 | 初歩前にhost cancelされる | iSHのstatus result_json処理がRPC2秒を超える | strict schemaを保持したJSON同値高速化 | [計画](plans/test075-motion-rpc.md)、[単体](../tests/test_json075.py)。10,222差分一致・新/関連parser確認。受領075のstatus46回エラー0は当該回だけで、恒久2秒以内ではない | 未集計 |
| FR-081-DECISION-EVIDENCE | 2026-11-11 | 初期候補見逃しを調べる原画像がない | 歩行/停止画像優先で各map判断sourceがexportされない | v2で各map最新見送りsource≤12とcritical≤7を20pin内に保持 | [計画](plans/test081-batch-stops-evidence.md)、[単体](../tests/test_native_profile081.py)・限定Runtime保存6case。全取得画像保存ではなく、見逃し自体の対策完了とはしない | 未集計 |
| FR-082-WAIT-TRACE | 2026-11-12 | 未発行stationary拒否の最初の根拠を追えない | 無入力待機中の地形変化拒否が診断に残らない | 真の非zero差だけ既診断へ結合 | [計画](plans/test082-materials-motion.md)、[単体](../tests/test_native_wait_diagnostics082.py)。mask0/署名だけ/旧権限を拒否。停止改善ではなく原因確認のための対策 | 未集計 |
| FR-084-NONFLOOR-TRACE | 2026-11-12 | 最初拒否画像が省略され停止原因が不足 | 非FLOOR拒否と保持された末尾原画を直接結べない | 同ACK/元期限内のnon-FLOOR拒否を既STATE診断へ追加 | [検証](reviews/test084.md)、[単体](../tests/test_native_nonfloor_diagnostics084.py)。欠損285を後の画像で代用しない。元停止原因未確定は維持 | 未集計 |
| FR-087-WAIT-ENTRY | 2026-11-12 | 通路で非zero待機に入った最初の根拠が不足 | 旧診断が通路待機入口の真の差を残さない | 非zeroの待機入口だけ既診断へ追加 | [計画](plans/test087-target-pause.md)、[単体](../tests/test_native_wait_entry087.py)。mask0を対象外とし、旧086実4の歩行停止は未確認のまま | 未集計 |
| FR-087-PY39 | 2026-11-12 | 画像20/20保存後にAttributeErrorで通常ZIPが未完成 | `int.bit_count`はPython3.9にない | 同値のbin countへ置換し、同087保存を再開する入口を追加 | [計画](plans/test087-python39.md)、[判定](../tests/test_target_assessment087.py)・[回復](../tests/test_recover087.py)。実3.9の有効Red/9件Green、原正例維持。歩行停止は別 | 未集計 |
| FR-088-CPU | 2026-11-12 | 画像取得後の指輪判定が無表示/長時間 | Pythonのicon画素探索が開発profileの約96.5% | tuple sum/安全上界による意味不変軽量化と経過表示 | [計画](plans/test088-postprocess.md)、[性能](../tests/test_target_performance088.py)・[進捗](../tests/test_target_progress088.py)。実3.9/原309同値。fix2実機は128秒超が継続し、改善完了とは扱わない | 1（fix2後に同じ判定待ち継続。回帰とは未確定） |
| FR-088-EVIDENCE | 2026-11-12 | 判定が終わらず原画像も返せない | 通常出版が判定完了の後に直列化 | 判定を呼ばない別証拠ZIP/別receiptで全原画像だけ回収 | [計画](plans/test088-evidence.md)、[単体](../tests/test_evidence088.py)。実3.9/元bytes・mtime不変、通常pending維持。判定の性能対策完了ではない | 未集計 |
| FR-089-KERNEL | 2026-11-12 | 088軽量化後も実機判定が128秒超 | 原235 profileでPython icon70%/PNG復元27%の画素ループ | 同iSHの固定static i386へ画素処理を移し、Pythonで厳密PNG/有限集約を保持 | [計画](plans/test089-native-ring.md)、[kernel](../tests/test_ring_backend089.py)・[protocol](../tests/test_ring_native089.py)・[精度境界](../tests/test_ring_accuracy089.py)。保存packet全field同値、陰性4/不明4/未知陽性0を区別。実iSH/人超えは未受入 | 未集計 |
| FR-089-EARLY | 2026-11-12 | 商品到達後も全診断画像の回収が判定を待たせる | authorityが回収順の途中で、判定自体も全回収後 | authority優先取得/暫定表示、全certificate後にmemory cacheを再結合して正式出版 | [検証](reviews/test089.md)、[早期](../tests/test_ring_early089.py)・[出版](../tests/test_ring_publication089.py)。実3.9/i386/暗号HTTPで順序・回復・故障保持を確認。全画像回収時間や人間速度の合格とはしない | 未集計 |

## 旧経路の主要な関連記録（TEST034〜060の抜粋）

この節は旧Python制御からnativeへ移る前後の記録。現在と同じ停止表示でも、同じコード・適用条件・原因かを別に調べる。日付が明記されないものに、受領日を修正日として流用していない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-036-LUT | 2026-11-07 | 旧移動比較が約1秒 | 73候補×256値のgain表をPythonで丸めて生成 | 同じties-to-evenを保つi386 C LUTへ移す | [台帳TEST036](device-tests/README.md)、[単体](../tests/test_motion_stats.py)。全LUT byte/境界double/実035全73score同値。新090のiconとは別モジュールで、同コードを戻した証拠はない | 未集計 |
| FR-038-ANCHOR | 2026-11-07 | 照明が変わる実1歩をUNKNOWNとして停止 | 強度上限と単一金壁のため旧閉扉構造証拠が対象外 | 単一金から増加する場合にGOLD/複数STONEの一意対応を強い質感とAND。観測範囲外の旧STONEは支持外、観測済み別ラベル矛盾は拒否 | [台帳TEST038](device-tests/README.md)。原105→107と逆方向/矛盾/共線/競合の単体・校正。現在のCLEAR通路/HUD喪失と同根本とは断定しない | 未集計 |
| FR-044-PREFLIGHT | 未特定（TEST044） | ゲームを開かず接続失敗で終了 | 開始前の接続失敗の下位分類と経過が失われる | UI不要のGET版/cap確認と開始前だけ有限再照会・固定診断 | [台帳TEST044](device-tests/README.md)、[接続単体](../tests/test_native_connect.py)。認証/不正metadata/取消/総8秒とstart1回。開始後の再送は許さない | 未集計 |
| FR-045-INITIAL | 未特定（TEST045） | Scene差で初歩0入力、結果画像も未回収 | 経路外差でも全Scene比較で失効し、結果RPC枠も入力系と共通 | 確実未送信の初歩を最大2回、同拍・元期限下で最新Sceneの別IDへ。read-only回収枠を分離 | [台帳TEST045](device-tests/README.md)。旧票永久失効/prefix/厳密静止/新choose/取消の単体。未観測の先を改善済みにしない | 未集計 |
| FR-046-OBSERVE | 未特定（TEST046） | ACK後35pxの途中像で即停止 | 4px間引き署名ではUNKNOWNだが、続く36px像を観測しない | 同command/before/prefix・元絶対期限内でUNKNOWN/TWEENを合計3回まで再観測 | [台帳TEST046](device-tests/README.md)。実13→16/17・3評価/期限/商品優先を確認。ACK不明入力は無再送 | 未集計 |
| FR-047-RASTER | 未特定（TEST047） | 実機EXIF8でgeometry/stale、0歩 | Swiftの向き全画素コピーが約986ms、旧向き1 fastpathは不適用 | 向き2〜8の同じRGBA整数写像をCへ移す | [台帳TEST047](device-tests/README.md)、[単体](../tests/test_native_raster.py)。全8向き旧map全画素同値と長さ/overlap/overflowの書込前拒否。全端末速度は未受入 | 未集計 |
| FR-049-PERCEPTION-O2 | 未特定（TEST049） | 実歩が見えるのにobserve期限後 | decodeとPerception純解析が重く、Debug O0 | Perceptionだけstrict O2にし、他C/Swift・アルゴリズムを保持 | [台帳TEST049](device-tests/README.md)。原PNG全Scene同値、実compiler/RSP/PBX/IPA profile照合。最適化だけで全停止改善とはしない | 未集計 |
| FR-050-NAV-O2 | 未特定（TEST050） | MOVED後の次拍が期限超過 | Navigationの73候補処理がO0 | Navigationだけstrict O2、observe開始時刻を追加 | [台帳TEST050](device-tests/README.md)。全score/field同値と実compiler、時刻/schema/旧互換を確認。入力窓自体は緩めない | 未集計 |
| FR-051-SAME | 未特定（TEST051） | 経路外のScene差で未送信連続票まで停止 | 全Scene差を同MOVEの失効と扱う | 同direction/完全Decision・金/保護・厳密静止・元時刻下でSAME別ID更新 | [台帳TEST051](device-tests/README.md)、[公開Controller単体](../tests/test_native_controller.py)。元ticket/旧ID不活性と全権限を確認。全palette差の許可ではない | 未集計 |
| FR-052-TARGET | 2026-11-08 | reason8の遠方目標だけ変わり停止 | 次の同じ床1歩と遠方targetの違いを分けていない | 同actionを維持するtarget差だけ許し、保存beforeの完全5field検証を維持 | [台帳のTEST052計画/試験補足](device-tests/README.md)。公開C/判断変異の確認。新しいdirection/障害物を同action扱いしない | 未集計 |
| FR-052-BATCH | 2026-11-08 | iSHの逐次画像保存が90秒で打切り | 小chunkごとの保存/チェックポイント負荷 | v10の最大4chunk/256KiB batchと進捗表示、未照合suffix/旧v9互換を保持 | [台帳TEST052](device-tests/README.md)、[単体](../tests/test_native_export_batch.py)。各chunk検証/中断回復を確認。後の初回共有I/OはFR-069-SPOOLとして別追跡 | 未集計 |
| FR-053-PREP | 2026-11-08 | 初歩を早く予約して再plan枠消費、AXは遅れる | 準備開始と最新Sceneから公開する時点が未分離 | lead+50msでslot先決め、NB50〜100msで初ticket公開 | [台帳TEST053](device-tests/README.md)。固定時刻/新source/未送信/元期限の単体。実ゲームの受付幅や毎拍の全体合格ではない | 未集計 |
| FR-054-REFERENCE | 未特定（TEST054） | 新authorityと実変位の比較でUNKNOWN | 確認元の描画差が同logical MOVE比較に影響 | 元referenceから全新Sceneへ直接厳密静止を証明し、primary UNKNOWN時だけ補助 | [台帳TEST054](device-tests/README.md)、[単体](../tests/test_native_motion_references.py)。同prefix/時刻/同判断/失格後復活なしを確認 | 未集計 |
| FR-055-FRESH | 2026-11-09 | 新GOLD/DOORで変わった未送信判断を一律拒否 | SAMEでは新しい経路判断を扱えない | monotone観測と全guard下で新最新判断のFRESH別IDへ | [計画](plans/test055-latest-plan.md)。公開Cで完全Decision/時刻/旧ID/予算を確認。旧054はUP/FLOOR→LEFT/DIRT、090同一床目標とは別の条件 | 未集計 |
| FR-056-STOP-EVIDENCE | 2026-11-09 | 停止比較125/126/127などが未収録 | pin20/選択20で必要な比較sourceが落ちる | 最新2比較とlatestMOVE等を保持/選択の両側で優先 | [計画](plans/test056-stop-evidence.md)。保持上限・参照画像/SHA/旧互換確認。全取得画像保存や原因解消ではない | 未集計 |
| FR-057-FLOOR-BAND | 2026-11-09 | 明るい床のB/R境界で誤った往復 | bright bandのB下限が実床色を外す | bright bandのB下限だけ校正 | [計画](plans/test057-floor-quantization.md)。原画の材質/経路と旧境界反例を確認。後続dark bandは別条件、回帰と即加算しない | 未集計 |
| FR-058-DISPATCH | 2026-11-09 | 同MOVE再予約後、main移送で10ms窓超過 | AX/準備/JSONの直列費用が送信直前へ集中 | 資格付きprepare共有、JSONを入力後へ、dueを直接実行 | [計画](plans/test058-shop-dispatch.md)。dispatch/取消/旧source/元窓の公開結合。ACKを実変位にしない | 未集計 |
| FR-059-SLOT | 2026-11-09 | 次target補正と旧期限の間に空の入力窓 | 親motion確認と次slot更新の時刻が混在 | 親motion/次slot分離、target/窓の対更新とreserve凍結 | [計画](plans/test059-next-slot.md)。元target/ordinal/期限の境界とactual tickを確認。旧窓の延長ではない | 未集計 |
| FR-060-ADMISSION | 2026-11-09 | 次ordinalの初予約が早く1px描画差で失効 | 遅い次拍まで早過ぎるsourceを保持 | 同元拍のNB100ms/source200ms以降へ初予約を限定 | [計画](plans/test060-continuous-admission.md)。元Dをactual tickまで保持する単体。060実機は別の初歩同期/ACK後UNKNOWNで未到達だった | 未集計 |

## TEST090の対策（実機改善未確認）

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-090-HUD-STONE | 2026-11-13 | 実089-2でUP1後に8UNKNOWN停止 | 旧STONE1個が移動先の心臓HUDへ入り、全旧STONE保持条件を満たさない | 固定HUDへのexact1喪失だけを残STONE2/非共線DIRT9と独立raw/world/axisの全強条件で確認 | 新5単体（`test_native_hud_unit090`、2026-12-17にFR-155-NO-HEART-NO-NAMESで規則とともに削除）・[根拠](reviews/test090.md)。原8観測は初2UNKNOWN保持/後6UP1。FR-038-ANCHOR・FR-074-CLEAR-UNITの関連条件と照合し、既対策の適用外と同原因再発は未確定。実機改善未確認 | 0（今回記録開始後の再観測なし。実機未確認）。2026-12-17: 拍のハートは表示しない設定（利用者）のため、ハートの規則はFR-155-NO-HEART-NO-NAMESで退役 |
| FR-090-REVEALED-ROUTE | 2026-11-13 | 実089-3で同じ次LEFTを未送信拒否 | 新bracket扉/金と遠方DIRT→FLOORで元monotone不成立、reason8→7へ変化 | 同方向/同目標/FLOOR・厳密静止と元未送信票の全期限/予算下だけ既FRESHへ移す | [新3単体](../tests/test_native_revealed_route090.py)の4方向/拒否12/予算2、関連3。FR-055-FRESH・FR-081-REFRESHと照合しglobal monotoneは保持。実時計model未保存のため合成時計、実機改善未確認 | 0（今回記録開始後の再観測なし。実機未確認） |
| FR-090-THIN-IRON | 2026-11-13 | 実089-4で開扉をBLOCKEDとして入口停止 | 薄い鉄閉扉が中央値でFLOORとなり、旧DOOR→FLOOR条件へ入らない | 金bracket内の限定縦線をDOORへ回復し、既開扉0歩経路へ渡す | [新3単体](../tests/test_native_thin_gate090.py)・原108の1byte型訂正/原115不変と公開DOOR_OPENED。FR-072-NARROW-OPEN・FR-074-OPEN-GRADIENTはDOOR型を前提とする別段階。進入/下商品と実機改善は未確認 | 0（今回記録開始後の再観測なし。実機未確認） |
| FR-090-RING-COST | 2026-11-13 | 指輪先行判定までの待ちが残る | icon内の同じ浮動積/64bit累積が冗長。実5.276秒区間の全内訳は未確定 | 安全上界内のint32累積/同じ256値の積を再利用する意味不変整理 | [計画](plans/test090-device-stops.md)、原309/235/204のmode0/1全6packet同値・実3.9 backend1・異cwd再build同一。FR-088-CPU・FR-089-KERNELと照合。開発単発約18%を実iSH/人超えにしない。実機改善未確認 | 未集計（待ち全体の原因内訳は未確定） |
| FR-090-UNKNOWN-TEXT | 2026-11-13 | 実089-1の「不明」が商品判定失敗と受け取られた | のろい一致未確認と全商品名識別/対象なし確定の区別が伝わりにくい表示 | 「のろいのゆびわとの一致は未確認（対象なしとは未確定）」へ表示literalだけ訂正 | [既表示試験](../tests/test_target_publication087.py)と進捗2を実3.9で確認。2sourceを旧literalへ逆変換すると元全bytes一致。[旧対象判定契約](contracts/target-assessment.md)と照合、schema/閾値/陰性判定は不変。091実機で表示は確認したが、実施状態の区別は未解決 | 1（091で実施済み/未実施の区別がつかないとの再指摘。表示集約の継続、判定精度の再発ではない） |
| FR-090-CI-SCOPE | 2026-11-13 | 旧087 host selectorが089のclient変更を拒否する条件が残る | 旧版の不変pin/対象集合を現在版にも要求する | 新090 selectorで実patched source/22sealと変更部・関連だけを固定、旧Runtimeは不変bytesへ結合して今回未実行と明示 | [selector自己4試験](https://github.com/shuhei0720/necrogold-automation/blob/132889d/patches/loopctrl/test_device_ci090.py)で旧pin/省略/重複を拒否するRed→Green。実CI/IPAの照合は別に記録し、過去のGreenを今回実行へ流用しない | 0（今回記録開始後の再観測なし） |
| FR-090-READER-PATH | 2026-11-13 | 実物検査がR12を38件と誤集計して停止 | Git name-onlyの引用された日本語2pathを改行分割のprefix判定で落とした | 列挙を-z/NUL/UTF8へ訂正し実40pathと全bytesを照合 | [検証記録](reviews/test090.md)。過去のパス/JSON/CI行を参照し別原因と確認。Unicode単体Red→Green、retainedだけ明示再実行してPASS、既PASS2は再実行0。IPA/製品変更なしの補助検査で、実機改善を示さない | 0（今回記録開始後の再観測なし） |

今回の記録ルールは修正着手後に追加されたため、TEST090は提出前に過去対策を遡及照合した。以降は修正前の照合を必須にする。関連IDは同原因の証明ではなく、旧対策の維持と適用条件を調べるための参照である。

## TEST091の対策（実機改善未確認）

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-091-INITIAL-SCENE | 2026-11-13 | 090実1で初歩を送る前に0歩SCREEN停止 | 初歩票確定後のScene拒否を再観測へ戻せない。最初拒否175が欠け最終predicateは未確定 | 入力/移動/lead0・確実未送信だけ旧IDを撤回、既replan2回/元12秒/元walk/session内で独立2枚から新票を得る | [計画](plans/test091-device-stops.md)・[新単体](../tests/test_native_initial_scene091.py)。元時刻/prefix/取消/商品優先/無再送を維持。FR-045/061/074/076のscopeと照合。実機改善未確認 | 未確認（原因の一部未確定。旧175を後187で補わない） |
| FR-091-INITIAL-IMAGE | 2026-11-13 | 090実1の最初の拒否原画175が残らない | 初歩経路の早期拒否が既比較診断へ乗らず、末尾画像で置換される。原175のmaskは未確定 | profile2の余剰1pinに一致snapshot/prefix/拒否時刻の原点未送信拒否raw1枚、旧critical7/map12の保持は維持。診断側はlevel入力0や回復権限を証明しない | [計画](plans/test091-device-stops.md)の新公開Runtime fixture5と旧081関連6がMacでGreen、固定c9の有効Red1も確認。全20PNG/10MiB/schemaを維持し、停止解消とは区別。FR-056/082/084/087の保持scopeと照合 | 0（新対策の実機再観測なし。実機未確認） |
| FR-091-TERRAIN-AXIS | 2026-11-13 | 090実2の実UP1後に8UNKNOWN | 全旧STONEは保存されるが、旧有限左右raw帯/blur競合条件が不成立 | 旧17段を保ち、全旧STONE2/非共線DIRT9・unique9・有限raw全73/差・world95%・axis75%/旧15ppの別証明 | [091受領](reviews/test091.md)。旧FR-074-CLEAR-UNITに今回継続1を記録。HUD喪失0でFR-090-HUD-STONE適用外。新4単体/保存pair校正と現CI38件を確認。未来到達の確認ではない | 0（091新証明の実機再観測なし。旧通路問題の継続は上記に記録） |
| FR-091-OPEN-BLUR | 2026-11-13 | 090実3で開扉しても2商品だけで停止 | 型DOORは正しいが、rawzero .45546/旧detail95%/gradient支持の不足で開通0変位がUNKNOWN | 旧証明不変、有限rawzero/runner差・unique bracket・detail75%/二帯/旧競合比較・blurzero絶対品質の別AND | [091受領](reviews/test091.md)。FR-074-OPEN-GRADIENTへ継続1を記録。FR-090-THIN-IRONと異なる段階。新5単体/原pair校正と現CI38件を確認。開扉0歩、全3商品不可視を完了/対象なしにしない。実機改善未確認 | 0（091新証明の実機再観測なし。旧開通問題の継続は上記に記録） |
| FR-091-PUBLICATION-NAME | 2026-11-13 | 公開後の補助検査がasset名の集合比較で停止 | root作成の補助scriptがチェックサム名をSHA256SUMSと仮定。既publisher正本はSHA256SUMS.txtで配布物の破損ではない | 過去の配布検査/既workflow FILESを照合し実名へ訂正。3asset/全bytesの検査は維持 | [固定Release](https://github.com/shuhei0720/necrogold-automation/releases/tag/test091-build152)の実tagと全3assetの匿名GET200/全bytes/SHA一致を確認。初回は原asset読取前に失敗、実物5gate再実行0/製品・配布物変更0。公開後の文書追記のみ、固定tag/source731は維持 | 0（今回記録開始後の再観測なし。実機とは別の補助検査） |


## TEST092の対策（実機改善未確認）

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-092-STARTUP-PORTRAIT | 2026-11-13 | 091初回d503でゲーム表示前にgeometry停止 | 最初の828×1792/EXIF1の縦画像を約426msでaspect拒否。前面PIDと描画向き完了を分けない。raw未保持で画像内容未確定 | 既3秒の新取得期限/64回/50ms内だけ初期portraitを再観測、既2秒reply/drain・Raster・正常後failfastは維持 | [計画](plans/test092-startup-stationary-status.md)・[受領](reviews/test092.md)。旧FR-044接続/FR-047向き処理とは別段階。次実行で起動した実績と、恒久改善未確認を分ける。限定Mac公開fixtureで確認した CI157で基準Red1・現新9＋旧保存1が成功。最終fixture017d064aは訂正後、実機未確認。 | 0（新対策後の実機再観測なし。実機未確認） |
| FR-092-GOLD-STATIC | 2026-11-13 | 091実2で未送信静止拒否後BEAT停止 | 同位置の光/遠方材質差で旧raw/static95%証明が不成立、元anchorへ静止を証明できず再同期へ | 旧19段/旧条件不変、同GOLD2/全旧STONE/非共線DIRT・有限rawzero/world95/axis75/競合の別zero証明 | [受領](reviews/test092.md)。旧FR-076待機/FR-085静止/FR-082の競合条件を照合。旧CLR静止と異なるGOLD条件、旧対策削除による回帰は未確定。新4単体と元ticketの窓/ID/0credit単体がGreen。開通/移動creditへしない。実機改善未確認 CI157の同sourceで新4と元ticket窓を含むhost30が成功。 | 0（新GOLD証明後の実機再観測なし。旧問題の適用外条件が継続） |
| FR-092-UNLOCALIZED-GOLD | 2026-11-13 | 091実4で候補を見て0歩SCREEN停止 | 原280は上端金/CANDIDATE/peak158/GOLD tile0、通常店経路なし・通路がCLEAR専用。最初拒否279未保持で全predicate未確定 | 正の未局在候補のまま既観測mouth/床経路へ2独立画像で接近。CLEAR偽装/地図外GOLD/未知床/陰性restartへ変換しない | [計画](plans/test092-startup-stationary-status.md)。旧FR-074描画待ち/FR-091未送信初歩を照合、今回はMOVE未発行で後者scope前。新mode6＋窓1/旧関連7がGreen。原280校正/新制御単体は未収録未来の到達証明ではない CI157の同sourceで新class7を同process実行しhost30が成功。 | 0（新mode後の実機再観測なし。実機未確認） |
| FR-092-RING-STATUS | 2026-11-13 | 商品到達時と未到達停止時の判定ログが同じ | outcome unknownだけを表示し、sourcesあり/なしを区別しない | 暫定/正式の共通formatterで実施済み・一致未確認と未実施を分離。判定/authority/schema/ELF不変 | [新表示単体](../tests/test_ring_status092.py)5＋旧表示1が実3.9でGreen。有効Red先行、旧assert維持/不足mock metadata補足。関連progressのhost i386非対応は失敗と明記。旧FR-090-UNKNOWN-TEXTに継続1を記録 CI157のUI新5＋旧1も同sourceで成功。実機表示は次回確認。 | 0（092表示後の実機再観測なし。判定精度の合格ではない） |
| FR-092-HARNESS-RECOVERY-TYPE | 2026-11-13 | CI154の新class7同時実行でRecoveryStatus型エラー8件 | GOLD窓試験が共有CDLLのargtypesを別の同layout型へ設定し、後続の借用helperが他型を確保。作者6＋1の別実行では順序依存を検出できなかった | 新試験だけ、署名設定と同じ型の確保を一組にする既helperへ統一。void cast/型検査緩和/旧試験変更なし | 実runnerのimport順・同processの新7件を再現しerrors8→Green7/skips0、全8拒否assertを維持。製品/8core/manifest不変、CI154はMac/IPA作成前に停止。同source-bound CI157で全30件を確認した CI155/156/157のhost30件も成功。 | 0（試験修正後の再観測なし。製品の意味Red/実機改善とは別） |
| FR-092-DELIVERY-REFERENCES | 2026-11-13 | 新selector自己試験2件とexecutor静的確認で旧版参照を検出 | 091から092の補助コード作成時に旧entry/reader名が残存 | 092 entry/step/BASE/READER/SPEC/LEDGER/schema/hashのAST照合を追加し、全assertを維持して訂正 | selector自己4Green、executor静的レビューP0/P1なし、実artifact読取/gate試行前に訂正。製品変更なし。過去FR-090/091のreader記録と照合 | 1（selector訂正後にexecutorでも旧版参照を配布前検出。製品とは別） |
| FR-092-HARNESS-STARTUP-PHASE | 2026-11-13 | CI155の起動fixtureが正常画像解析後に失敗 | 縦画像待機中の入力禁止を、正常画像からの正規PAUSEにも要求した | 正常3caseで最初のC observe直前の無入力を確認し、その後はaccepted正常sourceだけの操作を要求。禁止系の入力0は維持 | host30合格/旧Runtimeのnamed Red/現Runtimeの正常raster解析を確認。fixture30873b95を独立静的レビュー、修正後MacはCI157で確認。製品/seal不変、初版だけ事前凍結であることを明記 CI157の新9＋旧保存1で成功、最終fixture017d064a。 | 0（修正後の再観測なし。実機停止とは別） |
| FR-092-HARNESS-WALL-BUDGET | 2026-11-13 | CI156の64portrait上限試験が57取得で終了 | 模擬時計1ms/取得とHOSTのdecode/queue/50ms待機を分けず、試験側8秒が先に切れた | HOST pumpだけ30秒へ。製品3秒/64回/50msとfixtureのexact64/最終failure64/入力0を維持 | CI156の正常回復case合格・57取得/論理57ms/無入力を確認。残りcaseの時刻更新順・取消/lease/hookを静的点検。CI157で上限試験を確認。製品不変 CI157でexact64/最終failure64/入力0を含む新9＋旧保存1が成功。 | 0（試験修正後の再観測なし。製品の意味Redではない） |

## TEST093の対策（実機改善未確認）

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-093-PROJECTED-ENTRY | 2026-11-13 | 092実1/再試行で2商品だけ見えて入店前停止、のろい判定未呼出 | 開扉は成功。上端ITEM/protected投影の端と遠方材質差が旧081条件外。最初はearly lost-GOLD guard、再試行はPARTIAL一般FRESH拒否 | 観測ITEMの中心/十字1セル投影に限定した別FRESH権限へ。旧ID保持をせず全判断/保護近傍/静止/元窓を検査 | [計画](plans/test093-opened-entry.md)・[受領](reviews/test093.md)。旧071/077/081 helper/assertは保持。現保存Cで実2pairはstrict0/同判断、未保持244/245を補わない。新6単体の477版Green、P1修正後のCI159で新6＋旧8＋selector4全18が合格。実機改善未確認 | 0（新対策後の実機再観測なし。旧081継続2は旧行へ記録） |
| FR-093-INNER-FLOOR | 2026-11-13 | 092実4で開扉後に入店票を拒否 | UNKNOWNの入口奥2セルDIRT→FLOOR/遠方STONE→DIRTが旧071対角PARTIAL条件外、一般FRESHも不適格 | 同ACK開通/次FLOOR・同完全判断・GOLD/保護保持とstrict0下で軸2セル目だけを別FRESHへ | [計画](plans/test093-opened-entry.md)。FR-071-SHIELD/077-NEW-GOLD/090-THIN-IRON/091-OPEN-BLURを照合。開通成功を再発に数えず、次の未送信段階を区別。新6単体の477版Green、P1修正後のCI159で新6＋旧8＋selector4全18が合格。実機改善未確認 | 0（新対策後の実機再観測なし。別適用条件） |
| FR-093-EXPIRED-ENTRY | 2026-11-13 | 遅い入店再判断で、元窓を保つだけでは再び停止し得る | 092実4はC commitからDまで10.719539ms。旧expired回復はUNKNOWN/完全一致のみでPARTIALを扱えない | 完全一致の同開通済みPARTIAL床だけを既確実未送信回復へ追加。元visual/12秒/45秒/180秒を上限に独立した将来権限を再取得 | 元旧ID/窓/epochを延長せず、遅い実begin/complete0・独立画像/HUD/準備50ms・全拒否を新単体で確認。段階別の意味Red→477版Green、CI159全18が合格・実機改善未確認。発生済みの別停止理由とは断定しない | 未確認（現092で期限超過停止は未観測。既知の狭い残時間に対する境界対策） |
| FR-093-QUIET-PRIORITY | 2026-11-13 | 新実装の配布前レビューで旧081の同ID保持を壊す回帰を検出 | mask非zeroの時だけquiet成功が新refreshを撤回し、元sourceへ戻るmask0では新FRESHへ進む | quiet成功をmask0でも優先する1行だけを修正。旧helper/旧assert・新fixtureは維持 | 旧081のsource-mask-return1methodが意味Red fail1/errors0、修正後C ab3fe447を独立静的確認。CI159の18件で旧assertを変更せずGreenを確認。配布済み092の停止とは別 | 1（093作成中に配布前回帰を検出、実機未配布） |

## 未整理・未確定の扱い

初期版の全件と、各対策後の同原因発生回数は未整理。複数の似た停止、未収録原画、単体だけで確認した変化を、根拠なく「同原因再発」や「改善完了」に寄せない。特に旧081実5の金1→2、旧086実4の最初の拒否、未観測商品/候補見逃しの未確定は、それぞれのレビューで追う。


## TEST094の対策（配布版・実機改善未確認）

FR-088-CPU/089-KERNEL/089-EARLY/090-RING-COST/090-UNKNOWN-TEXT、候補見逃しのFR-084/085、初期画像のFR-081/091、FRESH/UNKNOWN/開扉後の旧対策を照合した。旧canonical kernel15 source・ELF・Perception閾値・旧profileを維持し、新profileの接続不足と従来の失敗を区別する。下表の「作成中」は配布前に検出した不一致で、実機改善確認ではない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-094-NATIVE-CYCLE | 2026-11-13 | 商品確認後の判定が本番周回へ接続しない | 旧nativeはgoodsでterminal、iSH後処理はtarget/candidate/unknownだけ | 専用cap/profileで直接RGBA分類、完全な陰性証明だけ耐久保存→再開 | [計画](plans/test094-native-goods-cycle.md)、新Controller/Runtime実callbackと実機で陰性→次商店を確認。iPhone未確認 | 未集計（094実機4回で陰性次周回未到達。FR-095-PARTIAL-DIRT等の接続段階を修正中） |
| FR-094-SHADOW-MOUTH | 2026-11-13 | 093原156の上左通路候補を見送り | 長い左壁と暗い上口が旧候補の観測床支持に入らない | 元UNKNOWNを保持し、既観測床3歩へ限定した仮説bitを追加 | [別計画](plans/test094-shadow-passage.md)、新6＋旧19のO0/strictO2。未観測先の店を推定しない、実機未確認 | 0（同原因確認0。094原146の別shape見逃しはFR-095-SPLIT-SHADOW） |
| FR-094-FAST-PROBE | 2026-11-13 | native直接化だけでは分類100msを超え得る | 低い対象scoreでも旧色差探索を全実行 | 旧kernel不変、安全上界が候補閾値未満の場合だけ新probeで省略、非exact/上界を明示 | 新数値/境界・4実画像の全23上界対照。host11〜44msはiPhone速度の合格ではない | 0（新probeの実機未確認） |
| FR-094-CLOSED-CHEST | 2026-11-13 | 宝箱も中身不明として保持する設計 | 最新対象範囲が未反映 | 閉じた宝箱を独立sprite/形状で正に識別しignored_containerへ。開封/購入/中身判定0 | 黒/紫2poseと対象/別ring交差、破損形状拒否。最新ユーザー指示に対応し、宝箱の中身をnon_targetへしない | 0（新policyの実機未確認） |
| FR-094-CERT-JOIN | 2026-11-13 | 証明rowの不一致、余剰SHOPやfull iconを誤扱い | 選択row未結合、全画面外物未列挙、brightness帯とfull template extent混同 | exact row/独立余剰列挙・全候補veto。既探索pose/全footprint/非重複/stripをControllerと共通化 | 新単体の各Red→Green、原225の実RGBA完全coverageを校正。原326/151は未判定を維持 | 作成中3件（同じrow/幾何接続段階で検出、実機未配布） |
| FR-094-SEARCH-RESTART | 2026-11-13 | 最初の見送りrestartが進まず、次floorの商品可視でもACKしない | SEARCHを陰性用保存へ接続、ACKにgoods UNKNOWNを必須化 | 陰性state/commandだけintent gate、通常SEARCHを旧経路へ。変化したFLOORのPARTIAL/VISIBLEを耐久outcome後に別levelで保持 | Cの2境界Red→GreenとRuntimeの3CLEAR見送り→候補fixture。実機未確認 | 作成中2件（新profileの別接続不一致） |
| FR-094-DECISION-EVIDENCE | 2026-11-13 | cycle profileで初期見送り/未送信拒否画像を落とす | 旧evidence profileだけを保持対象にした | 新profileにも元12判断/20terminal pinの条件と上限を適用 | Runtime fixtureで初/末判断がrecent4から退役後も残ることを確認。実機未確認 | 作成中1件（配布前レビュー） |
| FR-094-READONLY-UNKNOWN | 2026-11-13 | UNKNOWN/frozenの終了を回収できず、回復時はinput0と誤表示 | clientが入力解放と診断回収を混同、danglingintentの再構成不足 | terminal/drained/no-inflight下だけstate4も回収。未解決intentはUNKNOWN/frozenで明示し入力再開0 | 新3.9回収Red→Green、Runtime別owner回復fixture。実機未確認 | 作成中2件（parserとnative証拠再構成） |
| FR-094-JOURNAL-RENAME | 2026-11-13 | 二つのjournal更新の中断で永久回復不能 | 個別atomic write二回を一体のtransactionとして全bytes一致要求 | per-run fsync済journalを正本、activeをUUID選択mirrorとして回復 | 中断注入assert Red→Green、開始POST前の耐久intent/取消guardは維持。実機未確認 | 作成中1件（配布前レビュー） |
| FR-094-EXPORT-IDENTITY | 2026-11-13 | PNG再生成によるexport変化、壊れた回復ledger再選択、不正rangeによる全回収poison | encoded bytes未固定/弱い回復再利用/要求誤りと保存破損を同じ全体故障へ | PNGを一度耐久固定、回復は別ledgerと全hash検証。不正rangeは要求単位で拒否し全体を壊さない | 実FS/全PNG・record・ZIP・receipt、同owner/別owner再回復・壊れた旧ledger保持のMac限定fixture。実行結果は[検証](reviews/test094.md)へ | 作成中3件（別境界で検出、実機未配布） |
| FR-094-RETURN-ZIP | 2026-11-13 | stored PNG回復で返却ZIPが肥大 | ZIP_STORED固定で画像を再圧縮しない | 終了後にC zlib deflate6でstream作成、全member bytes/CRC/hash照合 | 3.9の圧縮方式/全bytes assertion Red→Green、既完成ZIPは上書き0。高entropy最大量の添付サイズ保証ではない | 作成中1件（配布前レビュー） |
| FR-094-BUILD-DEPENDENCY | 2026-11-13 | shared feature header不足・patch contextの行数不整合 | canonical feature_sha.hの依存漏れ、blank contextを再集計しない補助編集 | canonical7件をpin、固定upstream+G1へ実patch check。Ring profile3/専用API・Callback checkerを追加 | installer46 Greenと実patch check。compile失敗/構文検査を製品の意味Redには数えない。IPA実検証は別 | 作成中3件（配布前、shared header/patch行数/compiler profile binding。実機問題ではない） |
| FR-094-UNSTARTED-RECOVERY | 2026-11-13 | 準備/通知拒否後の再実行でゲームを開始できない | start_intent0のjournalも回収扱いし、認証済み未受付-32095までUNKNOWNへ丸める | 未開始と通信不明を分け、次の明示実行だけ同UUID開始。malformed/未知は旧UNKNOWN保持 | 意味Red2→実Python3.9の33 Green、暗号HTTPの保存不能-32096を誤pollしないRed1も確認。実機未確認 | 作成中2件（同じ未開始の接続段階、実機未配布） |
| FR-094-FIRST-FLOOR-GOODS | 2026-11-13 | SEARCH restart直後に商品が見えるとACK待ちのまま分類/ポーズ不可 | goods latchがnormal restart baselineを失いcapture0へ | 元ACK/prefix/4秒/指紋を保存して先にUI待ちを閉じ、変化成立だけ新level credit。未証明は保持のみ | 新4methodの6assert Red→C29＋旧11の40 Green。Runtime firstPARTIAL/VISIBLEも限定Mac fixtureへ。実機未確認 | 作成中1件（先のnegative-next-floor条件とはSEARCH側の別分岐） |
| FR-094-INITIAL-SPOOL-RECOVERY | 2026-11-13 | 初期保存故障後にspool0のままpending反復、回復ACK後も開始gateが残る | 未作成spoolのcurrentとread-only cache、current.publishedの結合漏れ | 同UUIDの停止・drain確認後にread-only診断へ。保存不能は非pending32096、回復ACKは同UUIDの停止currentにも結合 | initial file_sync故障/合成入力0/同UUID診断/ACK fixtureをMacへ追加。保存不能を正常完了とはしない、実機未確認 | 作成中2件（同じ回復の接続境界、実機未配布） |
| FR-094-HARNESS-ORIENT-LINK | 2026-11-13 | CI161 Export試験のarm64 link失敗 | 実Rasterを使う新runnerにPerception objectを入れない | 専用fixtureにも実NG2Perception.cをstrict O2でlink、4検査を独立実行 | CI161のAPI/spool成功とundefined ng2_orient_rgbaを特定。compile/link失敗は意味Redに数えず次CIで実行確認 | 0（対策後の同原因再観測なし、製品変更なし） |
| FR-094-LATE-ASSESSMENT-TEXT | 2026-11-13 | terminalだけに残る遅延判定を未実施と表示し、未採用negativeを確定扱いし得る | checkpointだけを表示しassessment_adoptedを見ない | terminalも読んで同job/captureを重複排除、未採用を明示。UNKNOWN/frozenは画像保存の完了と動作成功を分ける | 表示の意味Red1→実3.9全34 Green、実機未確認 | 作成中1件（配布前。旧FR-090/092表示と別の新profile採用状態） |
| FR-094-DRAINED-UNKNOWN | 2026-11-13 | 実行済UNKNOWNの回収をinflightとして拒否、有限試験の終了が不明 | 歴史的UNKNOWNと実callback実行中を同じ値へ投影、positiveだけ通知 | 全worker/lease/capture/main/saveの実drain後だけ専用native_inflightを閉じ、input4/frozen/global poisonを維持。terminal/drain後に一度終了通知 | 失敗fastTap→state4→drain→manifest/ACK→新start拒否の実Runtime fixtureをMacへ。旧projectionのassert Redも確認予定、実機未確認 | 作成中1件（回収projectionの接続不足、UNKNOWN再送0） |
| FR-094-FIXTURE-CLOCK | 2026-11-13 | CI162のUNKNOWN mutationが別のintent待ちで失敗 | PAUSE観測だけで模擬時計220msを進め、pendingの分類を本来の100/150ms期限外へ飛ばす順序race | 採用済negative/statusOK/耐久checkpoint後だけ進め、parkした分類で元順序も検査。mutation単独選択、全Green11＋旧3維持 | CI162の実FAILを特定、製品の期限は不変。次Mac CIで修正後を確認、実機改善とは数えない | 0（試験側の配布前不整合、修正後再観測なし） |
| FR-094-FIXTURE-PAUSE | 2026-11-13 | CI162で陰性restartのintentに一度も到達しない | 専用HOST PAUSE描画がCONTINUEだけでRESTART文字を持たず、実parserはpause1/restart_label0 | 既RESTART maskも描く実UI相当の試験入力へ訂正し、実C parserで1/1を事前assert | 実Cの1/0→必要1/1 assertion Redを確認。Mac11＋旧3は次CI、製品閾値/条件は不変 | 0（新専用fixtureの入力不足、修正後未実行） |
| FR-094-FIXTURE-DRAIN-SAMPLE | 2026-11-13 | CI163のlease故障mutationが期待Redを検出しない | main/capture終了とterminal解放処理の終了を区別せず、後者より早く状態を検査し得る | HOST限定のterminal処理終了observerで同期し、park中workerと処理後leaseを検査。子returncodeも保存 | CI163の0-byteログとstatic順序を確認、旧returncodeは未確定。次Macで実行確認、製品の解放条件は不変 | 未確認（専用fixtureの同期不足。対策後CI未実行） |
| FR-094-FIXTURE-RESTART-MAP | 2026-11-13 | CI164のSEARCH restartが4秒で未確認終了 | GOLD除去後の試験地形は二小STONEとnoise平行移動だけで、新地形の指紋差条件を満たさない | 専用HOST generatorをSwift/実C probeで共通使用し、clear/partial/fullと指紋差を事前検査。製品の指紋/期限は維持 | CI164の26stable画像・UI ACK・指紋待ちのdiagnosticを確認。実C probe/次Macで確認し、実機成功と数えない | 未確認（新専用fixtureの地形不足、対策後CI未実行） |

TEST094最終確認: build165の限定host144・Mac Runtime新11＋旧3/API/spool/Exportと実物5検査は成功。上表のCI前の記録を履歴として残し、各対策の実機改善・再発率を確認済みへ変更しない。

## TEST095の対策（配布版・実機改善未確認）

094の4 ZIP/82 PNGを全照合し、FR-094-SHADOW、FR-083-LOWER-GOODS、FR-081-REFRESH、FR-085-CLEAR-STATIC、FR-090/091/092静止/移動証明、FR-094-CERT-JOINと照合した。旧対策を改善完了と扱わず、同じ症状でも適用外/別原因を区別する。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-095-SPLIT-SHADOW | 2026-11-13 | 094実1原146の上左通路候補を見送り | 旧094長壁と異なる、分断された屋根/暗い曲がり口の条件がない | 観測支持と安全床3歩を必要とするbit0の有限仮説 | 新6＋旧25のO0/strictO2、原Sceneのmaskだけ変更。店の存在/実機到達は未確認 | 初観測1（旧長壁条件の同原因再発ではない） |
| FR-095-PARTIAL-DIRT | 2026-11-13 | 094実2/4で開扉・商品一部可視後に停止 | 正常判定後の継続で遠方DIRT変化まで全地図一致を要求 | 同判断/全保護/strict0を保持し、経路3×3外のDIRT→FLOOR/UNKNOWNだけ確認 | 意味Red2→新5＋旧29 Green、保持Sceneでfalse→true。未収録先の全商品/実機改善は未確認 | 同原因2（095対策後の実機は未実施） |
| FR-095-SINGLETON-ZERO | 2026-11-13 | 094実3で2歩後の未送信UPを再取得できず終了 | 固定元129の旧STONE1個は旧2STONE/2GOLD静止証明の適用外 | 確実未送信通路待機だけ、旧STONE1＋非共線DIRT9/unique9＋全強画素条件で別zero証明 | [限定計画](plans/test095-device-stops.md)。既知Motion/UNKNOWN/保護/各期限の拒否と作者Red→Green、実機未確認 | 初観測1（旧090/091unit・092GOLDzeroの同原因再発ではない） |
| FR-095-TARGET-ONLY | 2026-11-13 | 対象外の未登録品で周回が止まり、商品辞書の追加が必要になる | のろいのゆびわだけを探す要件に対し全商品識別を陰性の前提にした | 追加catalogを撤回。有限商品帯の主画像全探索と候補保持のpolicy2へ変更 | [計画](plans/test095-target-only.md)。新判定13/Controller5・関連回帰・Mac4と意味mutationが成功、実機未確認 | 初観測1（設計の変更。実機改善済みとはしない） |
| FR-095-RETURN-LABEL | 2026-11-13 | 新試験の保存/ZIP名が094のまま | 旧専用entryとprefixの固定文字列 | 095 entryと専用spool、厳格test-数字3桁のみラベル採用。旧default/回復は保持 | 意味assert Red1→実Python3.9の新3＋旧34 Green、通信とnative入力は不変 | 0（配布前のラベル対応、実機未確認） |
| FR-095-TARGET-WORD-VETO | 2026-11-13 | 作成中の対象だけ判定で、強い対象名が別の文字候補やpartial置換に隠れ得る | IoU最大とcoverage条件の順序、旧partial内の同じ順序を保持した | mode2の完全観測文字は両閾値を満たす配置を先に選び、元row/partialの対象情報を置換前に保持 | 交差する二文字候補・旧partialを合わせたassert Red→Greenと独立レビュー。実機未確認 | 作成中の対策後に同系統の残存1件を検出し修正（対策後実機未確認） |
| FR-095-FIXTURE-SHOP-COUNT | 2026-11-13 | CI167の新しい周回fixtureが商店数で失敗 | 陰性店だけを数える期待1にしたが、既契約は次の候補店も数え2 | 旧094同等fixture/Controllerと照合して期待2へ修正。他の入力/耐久/保持条件は維持 | CI167ログと独立レビューで確認、CI168の同一source Macで成功。製品変更なし | 0（新fixtureの誤期待。実機改善とは数えない） |
| FR-095-READER-WORKER | 2026-11-13 | 私有Mach-O検査が正常なIPAを拒否 | worker専用の新2文字列をmain hostにも必須とした | 実compileの所属に合わせ、基本7は両方、新2はworkerへ限定。9バイナリ/672禁止markerは維持 | 独立レビュー後、Mach-Oだけ第2試行。製品・IPA・合格済み3検査は不変 | 0（配布検査の初回誤り。製品不具合ではない） |

TEST095最終確認: build168の選択host205・現sourceのMac接続試験・実物5検査は成功。対策後の実機改善や再発率を確認済みへ変更しない。

## TEST096の対策（配布版・実機改善未確認）

095の3ZIP/61PNGを全照合。実順は添付3→1→2。FR079-GOLD-REVEAL/FR081-SIDE-GATE、FR095-PARTIAL-DIRT/SINGLETON-ZERO、FR094-NATIVE-CYCLE/CERT-JOINと照合。branchが違うだけで別根因とせず、適用外・残存・回帰を区別する。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-096-REVEALED-TURN | 2026-11-13 | 095実1/2の5入力目は1歩移動済みなのに8比較UNKNOWN停止 | 金壁/扉の新露出を証明する旧幾何が存続STONE2個に依存 | 旧金・旧STONE1以上・非共線DIRTと、既十分な独立画素面を組み合わせる限定証明を追加。閾値/比較上限を下げず未知入力再送0 | [計画](plans/test096-walk-cycle-repair.md)。各原画像1回の校正・保持SceneでMOVED、作者Red→Greenと現CIの関連回帰が成功。実機改善未確認 | 同系列2を今回確認。旧FR079/081からの通算は未集計。旧条件削除による回帰の証拠なし |
| FR-096-PAUSE-ADOPTION | 2026-11-13 | 095実3の判定は20.6msで終わるが採用期限切れ | 同期PAUSE約275msがcontrolQueueを占有、採用が約188ms遅れる。旧模擬入力に実遅延がない | 元100/150ms内の分類待ちだけticket発行前にtick順序を調整。失効/取消/予算超過は待たない | 実275msに対応する有限時計/同期待ちのMac Red→Greenを追加。計算終了時刻へ遡及せず、実機改善未確認 | 今回1を確認。094導入の結合条件漏れ、旧対策を完了扱いしない |
| FR-096-SHOP-AUTH | 2026-11-13 | 095実3の商品が見えても対象帯探索へ進まない | SHOP固定画素例に加え商人2画素例も描画差で不成立 | 全商品登録を増やさず、完全な商品帯と観測金壁/看板/価格の構造を認証する別proof3へ変更。余剰物は有界の診断だけとし対象の全探索は不変 | 原288の既glyph結果と商人1回・Scene1回校正。旧閾値を下げる/1画像だけ追加する対策は不採用。実機未確認 | 今回1を確認。既認証の未対応描画条件が残存 |
| FR-096-EXTRA-SIGN | 2026-11-13 | 作成中の証明3が48pxの余剰看板を見落とす | 選択看板用36px ROIの制限を余剰看板にも流用 | 既canonical18〜48pxの全余剰SIGNを数える。選択2面の完全ROI要件は維持 | 作者の反例Red→Green、独立した差分確認。旧経路/主探索は不変、実機未確認 | 0（未配布で検出。製品の実機再発率とはしない） |
| FR-096-FIXTURE-CLOCK | 2026-11-13 | CI170で陰性→再開→次候補の採用後、試験終了のPAUSEを待ち続ける | 試験時計がRESTART後34msしか進まず、既存200msのUI待機を満たさない | 095の既存helper同様、次候補の採用成功後だけ一度220ms進める。製品source/期限/assertは不変 | 原diagnosticと独立レビューで確認。旧Runtimeの意味Redと現Runtime最初の候補成功は保存。修正後12callbackを次CIで確認、製品の意味Redや実機成功には数えない | 0（新fixtureの時計不足、実機不具合ではない） |

TEST096最終確認: build171の限定host134、現Mac API/spool/Export・Runtime12と旧source意味Red、実物5種類が成功。FR-096-FIXTURE-CLOCKは製品不変で訂正後、次候補PAUSEまで成功。各対策の実機改善や再発率を確認済みへ変更しない。

## TEST097の対策（配布版・実機改善未確認）

096の4ZIP/85PNGを全照合。実順bc239→e503→4b8→6f62。過去の対策を除外せず照合し、旧条件が残っていても新周回経路への接続不足を残存として扱う。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-097-MOUTH | 2026-11-13 | 実1の028/052、実4の130/254の候補を見送り | 旧094/095のUNKNOWN/壁列固定条件が、内側床の露出・暗い壁の欠落・斜め外床の口を扱わない | 2種類の有限観測口と既観測床vantageを追加。旧口/chooserと未観測セルの意味は維持 | 旧mask0を確認し、意味Red→新8＋旧31 Green。保持Sceneの最終mask1/32/1/1。未知精度・実機改善未確認 | 同系列4。旧候補対策の削除なし、通算は未集計 |
| FR-097-APPROACH-MOTION | 2026-11-13 | 実1の送信済UPをUNKNOWN8回 | 金1を保持する接近で下帯/旧world等の支持不足。096金1→2の側方入口証明は適用外 | 旧正支持/一意投影とraw・Sparse・signed-axisの独立ANDを追加。旧閾値/期限/比較回数は維持 | 原178/196各1回校正、公開Cの意味Red→新8＋旧24 Green。保持SceneでMOVED/UP1、実機改善未確認 | 移動判定系列1を今回確認。同じ096新証明の再発とは未確定 |
| FR-097-PARTIAL-RELATION | 2026-11-13 | 実3/4で部分判定後、商品可視へ進めず停止 | 実3は既開扉のshielded対角DIRT→FLOOR、実4は遠方STONE→DIRTが旧cycle095材質条件外 | 同完全判断/全保護/厳密零/元期限を保持して、旧071等の正当な材質関係をcycleへ限定接続 | 176→178/414→416の失敗predicateを分離。意味Red→新7 Green、全Controller55と保持Sceneの両relation成功。未来到達は未確認 | 遠方/開扉後の材質差拒否系列2が残存。FR095と照合、通算は未集計 |
| FR-097-CLIPPED-PARTIAL | 2026-11-13 | 実2は開扉後、商品slot0件で保持 | 上端でSHOPが切れてpartial adapterが実在商品を抽出できない。空結果は既契約どおり保持 | 空を安全/陰性へ変えず、実ACK済みUP開扉・観測床・正の上端ITEM/保護・既可視部の新規遮蔽なし・独立静止の別framing権限で1入力だけ接近 | 原167の保存Sceneと包絡を確認。意味Red8→Green8、引継ぎ反例を追加。独立した未来画像/到達は未収録、実機未確認 | 今回1を確認。前回PAUSE採用遅延の再発ではない |
| FR-097-CANDIDATE-ROOF | 2026-11-13 | 作成中の新候補Aが旧095の転置拒否を破る | 屋根2セルだけでは両方が口の近側に偏る場合を区別しない | 対岸の遠側x=1/2にも正の壁支持を必要にする。旧assertを維持 | 旧095の両profile失敗と新near-only反例Redを保存、条件強化後に新8＋旧31 Green | 作成中1（配布前検出、実機再発ではない） |
| FR-097-FRAMING-FULL | 2026-11-13 | 作成中framing待機中に新FULLが来ても旧空結果のまま保持 | OBSERVE_MOREのfull_seen guardが、新しい正常な分類jobへの引継ぎを欠く。初期案にはFLOOR条件も不足 | privateframing・入力0・独立した新FULL/FLOOR・current prefixだけ既cycle_latch/bindへ。旧移動権限は撤回し、新sourceの分類だけ開始 | 引継ぎの意味Red1→Green9。レビューで非FLOOR/FULL反例も追加。元ticket/旧jobの拒否、既予約後FULLの旧経路は維持 | 作成中2（引継ぎとFLOOR条件、実機再発ではない） |

TEST097最終確認: build173の選択137件/17scope、現Mac API/spool/Export・Runtime096の12callbackと旧source意味Red、実物5種類が成功。保持SceneのNav/Controller校正も成立。実機到達・見逃し率・未知対象精度は未確認で、各対策の実機改善や再発率を確認済みへ変更しない。

## TEST098の対策（配布版・実機改善未確認）

097の3ZIP/64PNGを全照合。実順は添付1→3→2。FR-095-PARTIAL-DIRT、FR-097-PARTIAL-RELATION/FRAMING-FULL、FR-079/081/090/093の未送信回復、FR-084/086/094/095/097候補を照合。旧条件の削除・PAUSE採用遅延の再発とは断定しない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-098-SOLID-CORNER | 2026-11-14 | 実2の候補135を見送り | 旧口は5壁で塞がる上左角の外床を扱わない | 5壁/外床/中央床/既3歩vantageを必要とするbit5仮説。壁/UNKNOWNの意味は不変 | 意味Red→新6＋旧39 Green、原Sceneでmask32/既床4歩。未来到達・未知精度は未確認 | 同系列1。旧対策削除なし、通算未集計 |
| FR-098-SIDE-OPENING | 2026-11-14 | 実3が6歩後、新しい側方床を前に停止 | 一セルDIRT→FLOORで未送信DOWNからLEFTへ完全判断変更。旧monotone/同判断refreshの適用外 | 厳密零/同GOLD/保護なし/直交reason8だけ別refresh。旧票撤回、新判断anchor固定、新IDと独立画像、元期限維持 | 意味Red→新8＋旧14 Green。保持221→223の新admission成立。最後の診断guard後の全同sourceを最終選択CIで確認、実機未確認 | 今回1。移動UNKNOWNや旧未送信回復の同原因再発と未確定 |
| FR-098-OPENED-FADE | 2026-11-14 | 実2が開扉後、下の商品へ進めず停止 | 遠方(5,4)FLOOR→UNKNOWNが旧材質関係外 | 実ACK済み同方向開扉/reason5/両3×3外・非保護だけ追加。同判断/厳密零/元期限維持 | 意味Red→部分新9と関連、原297→299で関係成立。未収録先の商品/実機は未確認 | 開扉後材質拒否系列1が残存。通算未集計 |
| FR-098-PARTIAL-REACQUIRE | 2026-11-14 | 実1が商品一部表示後に停止し次周回へ進まない | 再解析で継続許可後のrelation拒否と特定。失敗画像未保持のため内側の拒否条件は未確定 | 098のUNKNOWN待機/拒否記録は手前のOBSERVE_MOREだけで、実際の停止分岐には未接続。原不具合は未解決。原因不明のまま追加の挙動変更なし | 初回許可成功を回復count/旧Cで照合、prefix/期限を除外。原234→後242は正常で失敗再現ではない。独立した静的確認済み、実機未確認 | 同症状1、同原因再発数は不明（0にしない） |
| FR-098-DIAGNOSTIC-ZERO | 2026-11-14 | 新診断の材質差0を回収clientが拒否。レビューで非MOTIONの0行も検出 | 既schemaはmask1..15。新producerとparserの限定条件が不一致 | 現API rootの同ID/MOTION detail・全変化0・権限0だけ認める。非MOTION/mask0は記録せずfirst印を残す。legacy/再帰は厳格 | 実Python3.9の意味Red→新2＋旧3 Green。非MOTION反例Red→新9＋既C診断3 Green、独立レビューGO | 配布前2境界を検出。実機再発ではない |

TEST098最終確認: build175の現source選択116件/21scope、現Mac API/spool/Export・Runtime096の12callbackと旧source意味Red、実物5種類が成功。旧作者の側方22は訂正前C版、最終版は今回CIの新8＋旧14を根拠にする。保持Sceneの候補/側方/部分関係は成立。実1最初の停止原因は未確定。実機到達・見逃し率・速度・未知精度/各対策の再発率を確認済みへ変更しない。

## TEST098のiSH回収修正（実機回収改善未確認）

FR094の回収/出版/未開始回復、旧HTTP transport上限と照合。画像の撮影・歩行停止とは別の、回収時のエラーを扱う。IPA175/native・ゲーム挙動・指輪判定は不変。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-098-HTTP-BULK | 2026-11-14 | 前run回収0/18枚の後にhttp_body_limit終了 | batch/manifestのHTTP512KiB制限が、内側base64のJSONスラッシュescapeと暗号化base64の増大を含めない。実機で超過したmode/応答本体は未取得 | batch/manifestだけ有限1MiBへ。single256KiB/他512KiB・MAC/ID/schema/hash/同run/prefix/期限を維持 | 実3.9の正常PNG4chunk暗号応答933,627Bで同エラーをassert Red2→Green。ヘッダでの上限拒否/MAC失敗も確認。全選択46件成功、実機の同run回収は未確認 | 今回1。同原因の旧版通算未集計 |
| FR-098-RECOVERY-ONLY | 2026-11-14 | 回収を明示しても、元runが公開済み/記録なしなら通常実行が新UUIDを開始し得る | 既run()は通常試験として次runへ進む仕様で、回収専用の入力経路がない | --recoveryは既device lock内で開始済みjournalを要求。未完了は同UUID/keepalive=false、公開済みは元receipt/ZIP検証後に同ZIPだけ再保存 | 実3.9の新5でassert Red3→Green、旧3関連も成功。元記録なし/未開始/公開済み/receipt欠落を確認。実機未確認 | 配布前の安全境界追加。実機再発数ではない |
| FR-098-SOURCE-UPLOAD | 2026-11-14 | 検証済みsourceの直接asset uploadが401で失敗 | 通常GitHub APIの保存は成功するがupload先の認証は成立していない。認証不成立の詳細は未取得 | 固定source/hash/空draft/tagだけを扱うGitHub側dispatch jobのcontents:write認証で配布。新IPA/製品変更なし | 凍結source835ファイル全照合、workflow YAML/Python構文・独立静的レビューと、公開後の匿名全GET/hash/tagを確認 | 今回1（配布経路のみ、実機の製品不具合と別） |

TEST098回収修正の公開確認: 元IPA175/nativeは不変。実Python3.9の46件、固定source835ファイルの全bytes/CRC、公開run43601345465、固定tag/匿名HTTP200/両asset hash一致を確認。実機での回収改善・元の歩行停止解消は未確認。

## TEST099の対策（配布済み・実機改善未確認）

098の全回収1runを確認した。FR098のHTTP回収はこの18PNG/20recordで完了を確認し、普遍的な改善完了とはしない。原097/098の停止は内側の拒否条件が未確定で、推測による許可条件/期限の緩和は行わない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-099-STOP-EVIDENCE | 2026-11-15 | 098の通路停止、097実1の継続許可後の停止で判断条件と原画像を特定できない | 既診断は途中分岐に届かず、cleanup後の画像だけが残る。待機kind/anchor/直近比較の情報がない | 別getterの初回停止snapshot/live待機anchorとcycle限定の有限画像保持。post-creditも内側の失敗条件を残す。歩行条件/旧停止は変えない | build183の新C/Mac成功、099実機3runで初回snapshot/全参照画像を照合し100の原因分析に使用。診断の3例成立と原停止改善を区別する | 採証不足2経路を確認。停止根因の同原因再発数は不明 |
| FR-099-HANDOFF | 2026-11-15 | 本番に近い周回を望むが旧試験は4商店/12restart等で終了する | 有限runの上限だけを外すと、残存NEGATIVEや別LIMITから危険な再開を作り得る | 元予算を保ち、正常陰性/確認済み新level見送りの2分岐だけで資格を凍結。実PAUSE/全drain/全回収/公開ACK後に通常の新UUIDへ | C正常A/B・過去陰性・新候補/UNKNOWN/取消/他LIMITの拒否、該当Mac接続を確認予定。実機未確認 | 対象範囲の拡張。実機再発ではない |
| FR-099-CAMPAIGN | 2026-11-15 | 複数runを手動で開始/返却する負担、crash後の公開済みjournalから新runを飛ばす危険 | 通常publication.runは公開済みjournalなら新UUIDを作る。campaignの索引/次intentがない | publishedでも先にrecovery_onlyで照合し、原子的な索引/次intentと元UUIDを突き合わせる。各run原本を保持し、索引＋最後のrunを返却ZIPにする | 実3.9の開始/停止/採用/中断/再回収/ZIPの意味Red→Green予定。入力不明は無再送。実機未確認 | 新機能の安全境界。実機再発ではない |
| FR-099-REVIEW-PROOF | 2026-11-15 | 配布前レビューでPNG未登録のhandoff参照と回復後pending残留を検出 | frame集合とmanifest画像集合の非対称、既索引rowの早期returnでpending解除を省略 | handoff参照を登録PNG/raw SHA/3画像同世代へ限定し、既row/ZIP/証明の一致後にpending印だけ解除 | 実3.9の追加3方法/5assert Red・エラー0→同3 Green、狭い差分レビューPASS。回復専用で次start0。最終22は配布CIへ、実機未確認 | 配布前2境界。実機再発ではない |
| FR-099-FIXTURE-OBSERVATION | 2026-11-15 | CI178の新snapshot試験が停止 | 未確定stopのobserved IDを0と誤想定。getterは実PAUSE観測IDを返す | checkpoint自身のPAUSE ID/登録画像/同jobと照合し、後のoverrideとの相違を要求。製品bytes不変 | 実Mac179の1case診断で7条件中0期待だけfalse（実2/後6）。他6条件維持、訂正後7caseは最終CIへ。製品不具合や意味Redに数えない | 1（新fixture、実機とは別） |
| FR-099-FIXTURE-RESTART-CLOCK | 2026-11-15 | CI180で新連続試験の2店目がPAUSE前に待機 | 模擬時計が実RESTART ACK後13.749msしか進まず、旧200ms UI待機を満たさない。PAUSE保存後だけ進めるfixtureの循環待ち | 実ACK/新level/同prefix/採用済み陰性に結ぶ一度の220ms進行。製品の期限・assert不変 | 元diagnosticを照合。残り3caseを独立Macで先に確認し、最終7caseを次IPAへ結合。実機不具合/製品Redと別 | FR-096-FIXTURE-CLOCK同種の新fixtureで1。旧対策の削除/回帰とは別 |
| FR-099-FIXTURE-HEARTBEAT | 2026-11-15 | CI181のclear-search試験がrestart7で停止 | 模擬時計を進めるがclientの接続維持を送らず、旧5秒watchdogが正しく停止 | 既認証status keepalive:trueを模擬時計1秒ごとに成功確認。製品/watchdog/期限は不変 | 原diagnosticで経過約5秒/heartbeat19を確認。negative callbackは実PASS、残り3を限定再確認 | 1（新fixtureのclientモデル不足、実機不具合ではない） |

TEST099最終確認: build182の残り3、同codeのbuild183でhost85・現Mac API/spool/export・Runtime096の12・099の7とIPA/実物5種類が成功。fixtureの誤想定/模擬時計/keepaliveは元assertと製品を保持して訂正した。配布readerの2つのrepo保持path不一致は狭く訂正し、package既PASSを再利用、5検査6attempt。各対策の実機改善・到達率・速度・未知対象精度・原停止の原因確定には読み替えない。

## TEST100の対策（配布版・実機改善未確認）

099の3run/73PNG/81recordは全照合。実順13e3→3444→9c66、campaignと個別ZIPは同じ3実行。FR-093/095/097/098の開扉・partial関係、FR-096構造証明、FR-084/086/094/095/097/098候補を照合した。旧対策の削除・回帰と断定せず、原因が分かった境界を限定修正する。[計画](plans/test100-observed-shop-stops.md)。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-100-OPENED-GOLD | 2026-11-15 | 実1が開扉後、商品全部を見ず停止 | 232→233の遠方DOOR→GOLDが既opened-entry関係外。同Decision/静止/期限内でもFLOOR拒否 | cycle限定・実同方向開扉ACK・両3×3外・非保護・金bracketだけ正の壁再観測を追加。旧profile/旧期限保持 | 公開Cの意味Red→新7、旧拒否/元画像校正/関連回帰を最終同sourceで確認。実機未確認 | 新材質差1。旧開扉停止系列の同原因通算不明 |
| FR-100-PARTIAL-REBIND | 2026-11-15 | 実3が新商品露出後に停止 | 223→225の新ITEM/保護増加を旧partial静止関係で拒否。旧結果は新商品を覆わない | 旧証明/票を撤回し、strict零・同prefix/位置・safe床・単調remote新商品だけ最新sourceの新jobへ。元horizon/一度限り維持 | 意味Red→新6、新job/旧結果拒否・候補保持/元期限。限定Macで最新RGBAの通常worker受渡しを確認。実機未確認 | 同症状1。FR098未確定停止との同原因は断定不可 |
| FR-100-SIDE-SHOP | 2026-11-15 | 実2は3商品可視でもUNKNOWN停止 | glyph証明不成立、既policy3は下側金構造を要求し、側面入口下の7金形に非対応。剣先1pixelも旧価格群へ入る | 別policy4/board4で7位置/3ITEM/cap/faceと独立C再検証、共通価格baselineと真の4群拒否。旧1〜3/対象全探索は保持 | 原456旧/新各1回・UNKNOWN→完全陰性、host40.9ms/元100ms。新9/関連25・C偽造拒否を確認、実機の完全経路速度未確認 | 確認した新形1。過去UNKNOWN全部と同原因にはしない |
| FR-100-LOWER-FRINGE | 2026-11-15 | 実2の候補59を見送り | 左下口DIRTにより旧mouth候補から除外。外側床と短い内床経路は観測済み | 固定bit9の別fringe仮説だけ追加、DIRT/UNKNOWN維持・観測床vantageで再確認 | 意味Red→新6/関連45、保持Scene59 mask512/既床4歩。外床接続fixtureは旧bit7=128を保つ期待へ訂正、旧assert削除なし。実機未確認 | 同系列1。旧上左候補とは別の固定口 |
| FR-100-MAC-PREPARE | 2026-11-15 | Mac185が対象callback前の起動で拒否 | fixtureに通常prepare/ready待ちがない。通知準備前guardはsourceで確認、元error本体は未収録 | fixtureだけ通常prepare待ちとRPC error診断を追加。元assert/製品guard保持 | 185は対象意味Redなし。186で同じ限定caseの旧C named assertion Red/現C Greenが成功。通常workerへ最新画像Bが渡り旧job採用拒否/候補保持/input0/元horizon保持を確認 | 新fixture1。実機不具合や製品Redではない |

## TEST101の対策（配布前検証済み・実機改善未確認）

FR-083のfirst-gold、FR-093の上端投影、FR-095/097/098のpartial継続、FR-099採証、FR-100増加時再分類/側面形を修正前に照合。似た停止を同原因と決めず、100で過去成功を破壊したとの証明も未確認。単体/CIの成功で実機改善完了にしない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-101-TOP-ALIAS | 2026-11-15 | 100実2で部分判定後に商品可視のまま停止 | 546→549の上端代替ITEM投影縮退がcycle creditの同一材質条件外。下段実商品/近傍/判断/strict零は保持 | 下段と重複した上端別名の限定縮退関係。旧新商品増加/空framingは保持 | 公開C Red→Green、credit後の後続縮退から将来票までと保持済み下段商品/保護喪失反例を確認。最終同CODE選択98件に結合。実機未確認 | 確認した縮退1。旧上端系列のcycle未接続、通算未集計 |
| FR-101-FIRST-GOLD-PHASE | 2026-11-15 | 100実1が金壁露出直後、実ACK後に停止 | 528→553でraw次点が片phase帯135画素となり旧first-goldのfinite guardを拒否。他の正の一意移動証明は成立 | 旧段不変の別supported-phase証明、有限zero/単位支持/全raw/world競合を要求 | 公開LEFT/内部4方向・拒否・旧関連成功、原528→553を1回校正して旧UNKNOWN/新MOVED(-1,0)。最終同CODE選択CI成功。元欠損4枚のquiet根因は未確定、実機未確認 | 今回1。099から同motion bytesで継続した別支持条件 |
| FR-101-FULL-OBSERVE | 2026-11-15 | 100実3は商品可視でもUNKNOWN停止 | 右cap実遮蔽と2セル下の側面開口で完全陰性未成立、FULL後に追加観測する権限がない | 候補なし/新static/観測床/全potential ROI保存下だけ新しい局所MOVE1回。旧ACK17無加点、実MOVED後だけ最新job | 公開Cの一連・期限/候補/UNKNOWN/一度限り/partial後保持が成功。Mac191で通常dispatch→実MOVED→最新immutable worker→候補保持/input0。元217陰性不可/旧ACK17無加点、実機未確認 | 確認した未対応形1。旧開扉停止と同原因にはしない。TEST141で1（5bd055a0、暗い店内の床をDIRTと読み権利が付かない別形。FR-141-SHOP-DIRT） |
| FR-101-LOWER-GATE | 2026-11-15 | 同商店の開口offsetが旧3/4の形に入らない | 商品列より2セル下の側面開口。右capはまだUNKNOWN | 別policy5の12正GOLD位置と両cap/全pixelの完全証明。Controllerが独立再検証 | Ring新6＋関連34、Controllerの独立12位置/cap/数値証明・旧3/4保持が成功。最終CI成功、元217のUNKNOWN保持。実機/未知配置精度は未受入 | 確認した別形1。未知配置精度は未受入 |
| FR-101-UNSENT-SOURCE | 2026-11-15 | 100実1の最初の再取得で元436がなく空拍の内側原因を特定できない | 既coherent helperは原pairを照合するがobserved437だけ優先保持 | cycleだけ原sourceを任意1枚追加、旧priorityが満杯なら任意sourceを退役、24上限保持 | Mac191で通常保持/spool/export/hash、両pin経路の後着旧priority、24上限、旧profile20、満杯のmissing診断成功。採証を歩行改善としない | 元436不足1。後続462/488/502も欠損、個別根因未確定 |
| FR-101-MAC-CLOCK | 2026-11-15 | Mac189の現framingがACK後400captureでも先へ進まない | 試験時計をcontrol tick hookだけで進め、input3/capture待機中は呼ばれずtarget+80ms前のまま | fixtureだけcapture admission前へ時計進行を移し、最初のUNKNOWNと次のperiod/10を区別。製品の期限/待機guardは保持 | 189の失敗原本を保持。fixture時計のcapture admission前進行とUNKNOWN後period/10を訂正し、ACK telemetry訂正と合わせ191同限定scope成功。製品/実機改善の証明にしない | 新fixture1。ゲーム側の再発ではない |
| FR-101-MAC-ACK-ENUM | 2026-11-15 | Mac190も新MOVE ACK後の時計条件に入らない | fixtureがcomplete API引数のACK1とevent記録状態2を混同し、ack_prefixを更新しない。189分析ではこの条件を確認しきれていなかった | API結果1と実完了状態からtelemetryを記録、診断へack_prefixを追加。製品APIは不変 | 190の失敗原本/API値域/event ACKを照合しfixtureだけ訂正。191の限定同scope成功。190を成功へ書き換えない | 同じ試験停滞を190で継続観測。混同を新たに1箇所特定 |
| FR-101-CI-BASELINE | 2026-11-15 | 実機CIの開始前source同一性確認が失敗する条件をレビューで検出 | 新規test_device_ci101.pyを、存在しない旧b731の保存対象へ追加した | 旧test_device_ci100.pyを保存対象に戻し、新101は現fixtureとして別結合 | 全157保存pathのbaseline存在/現bytes一致、metadata6と最終同CODEの98件/19scope成功。旧assert保持 | 実行前1検出。製品や実機の再発ではない |
| FR-101-DELIVERY-PASS | 2026-11-15 | IPA照合のretained gateがMac Greenログで拒否 | readerが全体PASS1行だけを想定し個別2行を許容しない | 凍結元Swiftから個別2＋全体1の宣言を取り、正確な順序/末尾/無FAILを照合 | 独立静的確認後、passed2gateを再利用しfailed/未実施のみresume。5種類成功、試験/compile/分類の追加0 | 配布補助1。製品/実機の再発ではない |

## TEST102の修正（CI・配布前照合済み、実機不合格継続）

TEST101の2run全原本を照合し、FR-097/098/100/101を修正前に確認。旧assertや安全境界を一律に削除せず、実配置の正の観測根拠と保護対象を区別する。[受領・検証](reviews/test102.md)。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-102-CORRIDOR-FRAMING | 2026-11-15 | 101実1で鉄扉を開けた後、入店せず停止 | ITEMはrow-4だけで097空framingのrow-5必須を満たさずUNKNOWN保持 | 安全な観測床と商品候補領域の保存を証明する継続を実装。陰性化/旧assert削除なし | 原152の条件付きadmission校正、初回8＋episode12を含む最終C41成功。未来像は手続き的、実機未確認 | 開扉後停止の現象再観測1。同根因の旧版通算は未集計 |
| FR-102-NEAR-ITEM-FRAMING | 2026-11-15 | 101実2で商品可視でも次周回へ進まない | 商品UNKNOWN後の追加LEFTは非保護床だが、到着セル隣接の既保護セルを再度広げて拒否 | 観測一歩の実footprintと商品領域保存を実装。候補/未観測保持、旧18無加点/無再送を維持 | 原254と上界/履歴/保護を照合、新footprint4を含む最終C41成功。実結果の完全陰性もC採用。実機未確認 | 商品UNKNOWN保持の現象再観測1。101FULL後の別拒否境界で同原因通算未集計 |
| FR-102-BOARD-BASELINE | 2026-11-15 | 同じ101実2の商品が見えても完全陰性にならない | 下壁の正DOORが旧GOLD構造外、右看板の上側欠損で中心Y差5が旧2以内に入らない独立2条件 | 別policy6で12固定GOLD/正DOORと、完全anchor・同幅・共通底辺の有限証明を実装。旧価格/cap/全対象探索とC独立再検証は維持 | 原診断1回で原因を確認。新12＋関連27成功、原254の新通常分類1回が完全陰性（全対象探索/強語veto）。cached実Resultをpublic Cも採用。実機改善未確認 | 実2の別境界1。同じrunを追加実行数へ数えず、旧UNKNOWN通算未集計 |
| FR-102-ENTRY-EPISODE | 2026-11-15 | 配布前にAの一歩後も不明なら再度止まる設計不足を確認 | row-3の旧条件外/隣接保護/水平履歴に加え、新jobで最初の親期限を明示保存していない。候補上端13はまだpause HUD内の可能性 | 新102通路だけ最大2入力、親期限/領域/level/IDを保持し毎回最新判定/static/実MOVED。二歩後/商品不明は保持、旧一度限り経路は維持 | 追加計画/状態案GO、親期限/不明後の二歩目を意味Redで確認。新29＋関連12の最終41成功、親/二入力/候補/未知保持と正規UIまで確認。実機未確認 | 追加設計1。未来像は未収録で実機の同原因再発数は未確認 |
| FR-102-ENTRY-NEGATIVE-JOIN | 2026-11-15 | 追加episodeの通常完全陰性がHELDへ落ちる | default-denyのepisode結果処理が既存のNEGATIVE_PAUSEへ戻さない | 正常な独立証明済み陰性だけ既存の保存/intent/UIへ渡す | 普通のRing producerの実ResultでHELD7をassert Red、修正後はPAUSE/durable/intent/restart実ACK/新floor成功。最終41成功、実機未確認 | 追加実装中1。実機再発ではない |
| FR-102-ENTRY-PENDING | 2026-11-15 | 判定中FULLで旧対象結果を失う、入力親期限で正常workerも破棄する条件をレビューで検出 | 適格性検査前のjob/state更新と安全検査前のqueue再bind、MOVE親期限とworker期限の順序混同 | pendingのFIFO/旧候補優先、UNKNOWN全上界/強語検査、元worker期限保持。親失効は追加MOVE/再queueを禁止 | HOLD/ASSESS・対象/候補・不適格FULL・上界/強語・親失効の意味Red→限定修正→対象3 method成功。独立修正確認GO、最終41成功、実機未確認 | pending保全のレビュー検出1。実機再発ではない |

TEST102検証追記: DEVICE194/run43675514954、CODE0efbbf31で選択86件/16scope・IPA作成・実物5gate成功。FR-102各行の実機改善は未確認のまま。実機の再発数を0へ戻さず、単体試験成功を改善完了にしない。

## TEST103の対策（変更部確認済み・実機未確認）

FR-076/082の未送信静止、FR-066/084のicon、FR-100/101/102の完全判定/観測継続/陰性再開を修正前に照合。同症状でも今回の原因を区別する。TEST102の1店目は実陰性→次floorまで成功したが、配置全体の改善完了にはしない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-103-CLEAR-STILL | 2026-11-15 | 左2歩後、未送信待機で停止 | 141→149静止のnormal motionがUNKNOWN、旧CLEAR補助はSTONE1個だけで原配置の2個に未対応。回復期限は未失効 | 旧proofを保持し、元anchor/world/期限内の未送信待機へ別plural資格。物理zero/raw/world/axisと唯一unit blur競合の支持≥300を全積要求 | 固定原Sceneの限定診断、意味Red/変更部と関連回帰。実機未確認 | 今回1。旧静止UNKNOWNと同根因通算は未集計 |
| FR-103-ACK-OCCLUSION | 2026-11-15 | 商品表示後、判定前にscreen停止 | ACK済UP確認中のicon一時遮蔽でUNKNOWNとなり即終了。36.896ms後の原画は既floor条件成立 | 旧位相資格を撤回し同MOVE/元visualDの無入力待機を継続。次の通常FLOORだけ確認、閾値/ACK再送禁止を維持 | 状態全述語のpurepixel診断、public Cの待機/期限/取消/PAUSE/prefix/新入力0。実機未確認 | 今回1。FR066/084は同判定段階だが別遮蔽、同根因通算未確定 |
| FR-103-SAME-ROW-SHOP | 2026-11-15 | 全商品可視でもUNKNOWN停止 | 商品と同列入口の7金壁が旧offset条件外、右SIGN自体なし。旧policy1〜6では完全陰性不可 | 別有限policyに7固定GOLD/実fullSIGN1枚/旧強merchant/完全cap・3価格3商品/全対象探索を要求、C独立検査。旧policy/閾値不変 | 原494の旧通常診断1回と各阻害証明、意味Red/通常Resultから再開結合。実機未確認 | 今回1。同じ症状の別形でFR102の同原因再発とは断定しない |

| FR-103-LOWER-SHOP | 2026-11-15 | 2回目の遮蔽後、通常FLOORへ復帰しても完全判定できない | 後続281は2fullSIGN成立だがglyph不足、下入口10固定GOLD形が既構造外 | 別policy8で10固定位置/center床/実2fullSIGN/完全rawcap・価格・商品帯を証明しC独立検査、旧glyph閾値不変 | 原281の旧通常分類1回・pure幾何条件、意味Red/正常Result→保存再開結合。実機未確認 | 同じ実2に独立阻害1、実機run数へ二重計上しない |

| FR-103-NUMERIC-MAPPING | 2026-11-15 | policy7の数値証明だけがproducer外の半セルrowを受ける条件をレビューで検出 | validatorでproducer/Cと同じ両軸mapping・支持範囲を再検査していない | 同じ有限条件を追加し、全座標+55の変造を拒否。producerと旧policyは不変 | 意味Red1→限定3Green、既2Result pure検証成功。C独立拒否がありUI解放には至らないP2、独立確認で解消 | レビュー検出1、実機再発ではない |

TEST103確認追記: C最終40成功、Nav29はO0/strict O2成功。Ring59fcの53成功＋numeric7限定差分3成功を区別し、最終128件/23scopeをCIで確認する。元494/281の通常完全陰性とC公開採用は校正、元141149の新補助資格も校正で、各行の修正後実機改善は未確認のまま。再発数を0へ戻さない。

| FR-103-DELIVERY-METADATA | 2026-11-15 | host照合が表示labelと正規license資料で終了 | root作者metadataが表示labelを持たず、readerの拡張子制限が2license名を想定していない | 検証済green_scope表示fallback、2basenameだけの文書許可。canonical path/SHA/上限/specは維持 | 独立静的確認後、package成功を再利用しhost/未実施だけ再開。5種類/7attempt成功、検査の追加実行0 | 今回の配布補助2条件。FR101のGreen行照合とは別原因、実機再発ではない |

TEST103/build196確認: 最終同CODEの128件/23scope・IPA作成・実物5gate成功。修正後の実機改善は未確認のまま保持する。

## TEST104の対策（実機改善未確認）

TEST103の4runを全照合。開扉後停止は3run、完全判定不成立は1run、通路候補見逃しは実4の別levelで1件。FR-095/097/098/100/101/102/103を修正前に確認し、旧対策の削除回帰と今回の適用条件不足を分ける。[計画](plans/test104-shop-continuation.md)・[受領/検証](reviews/test104.md)。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-104-PARTIAL-REFRESH | 2026-11-15 | 上部入口で開扉直後/一歩入店後、商品が十分見える前に停止 | 正常PARTIAL UNKNOWN後、遠方材質差/新GOLDで旧anchorの全セル関係が拒否。3pair全てstrict零変位で、ITEM/保護/同選択は維持 | 旧credit/確実未送信票を撤回して最新sourceの通常判定へ。既GOLD/近傍/保護/strict零/元prefix・親期限、新判定後の独立確認を要求 | 原3pairの通常Motionと全述語、意味Red→C新14＋直接18成功。繰り返しでも親期限不変/新候補保持/未送信撤回、LEFT→DOWNを確認。実機未確認 | 今回同原因系列3。FR098未確定停止と同原因かは未確定、通算未集計 |
| FR-104-OFFER-COVERAGE | 2026-11-15 | 3商品が見えていても判定不明で次周回へ進まない | 商品帯の被覆と店外壁形状が結合。2full SIGN/両rawcap/3価格/3商品presenceは成立、旧3..8形状と固定glyph/merchantは不成立 | 別policy9で正の店観測と3商品の価格床/正確なITEM・保護/非HUD完全商品帯を分離。旧対象探索/veto/余剰検出/数値境界・C独立検査を維持 | 原205pure診断、意味Red→Ring新8＋旧53/C新14＋旧18成功。原205の通常分類1回が完全陰性約41ms、同Resultを公開Cも採用。校正であり実機未確認 | 今回1。旧完全陰性の削除とは確認されず、旧構造外の別形 |
| FR-104-OBSERVED-MOUTH | 2026-11-15 | 通路候補capture116を見送りリスタート | 既上左occludedの口UNKNOWN条件が、観測FLOORの口を除外。他の元支持条件は成立 | 両flank壁/元壁支持/外側UNKNOWN/既床3歩を必要とする別guard。未知床へ進まず旧branch/旧assertを保持 | 意味Red→新7＋旧関連16がO0/strict O2成功。原116新Navはmask0→1、Scene不変。未来の到達と実機改善は未確認 | 今回1。同系列の見逃し通算は未集計 |
| FR-104-LOWER-FRAMING | 2026-11-15 | 配布前の追加確認で、一歩DOWN後も下の商品が見切れたままUP票を発行 | Navのrow±2と全商品/価格ROIの可視境界が異なる。広い7ITEM投影では既保護の再膨張も安全な次床を拒否 | 入店実証/正確な投影/全potentialの幾何的必要DOWN数・元親期限を固定。各最新判定/独立零/実足元の既床/実MOVEDだけで進み、全商品帯へ到達後の不明は保持 | coherent公開連鎖の意味Red。3ITEM/原332相当7ITEM投影→FULL3/通常policy9→保存/intent/実RESTART ACK/次floorの開発3件成功。追加9＋直接13＝22件が最終同sourceで成功。実機未確認 | 配布前の新確認1。実機の新たな再現数へ数えず、今回3ROUTE停止とも分ける |
| FR-104-LOWER-BRIDGE | 2026-11-15 | 追加観測のレビューで、data-only FULL差替え後に位置資格を再獲得できる条件を検出 | 旧source→新FULLの零変位確認がなく、新source同士の零比較だけで元world offsetを維持 | 不明/非零bridgeで資格をsticky無効化。datajob/対象・候補/独立陰性は保持し、新UNKNOWNからMOVEへ戻さない。実MOVEDだけ進捗 | direct/queuedの意味Red 1method/2assert失敗・error0→開発3件成功。既StopDetailへ元pairを保存しUNKNOWN保持時だけ凍結。追加9＋直接13＝22件が最終同sourceで成功。実機未確認 | 配布前レビュー1。既entryと同型の資格不足で、過去対策を改善完了と扱わない |

TEST104/build198最終確認: CODE47e695eの現Cを含む140件/29scope・IPA作成・実物5gate/5attemptが成功。初期C32(d886)と追加C22(e336)の作者履歴を区別し、最終CIで旧32も現Cへ結合した。単体/校正/CI/配布物の成功を実機改善完了へ変更せず、各行の実機未確認/再発数を維持する。

## TEST105の対策（実機改善未確認）

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-105-PROTECTED-WALL | 2026-11-15 | TEST104実3で開扉後、全商品可視前に停止 | 正常PARTIAL後の178→180で、ITEM投影の保護と重なる遠方UNKNOWN/DOOR→GOLDを旧静的関係と104のdata refreshが拒否。strict零・同Decision・ITEM/全保護/既金・両3×3は維持 | 同方向開扉ACK・遠方・UNKNOWN/DOOR→GOLDだけ最新通常jobへ。旧credit/確実未送信票撤回、新結果＋別strict零・元prefix/親期限を保持 | [計画](plans/test105-partial-wall-refresh.md)。意味Red1→新4＋直接旧15の作者検証成功。原pairの通常Motion/choose校正と、公開Cの手続き的な再判定/独立零/実MOVED/最新jobを区別。次画像や実機到達は未確認 | 同材質系列の今回1。旧非保護金壁対策の削除回帰とは未確認、通算未集計 |
| FR-105-SIGN-FRAGMENT | 2026-11-15 | TEST104実1で3商品が見えるが次周回へ進まない | 表示名の重なりで右SIGNが上端だけ残り、旧両中心y一致が不成立。通常UNKNOWNのためRESTART未発行 | 正常な片側看板と同じ上端・幅差2以内の実成分で商品行を固定する別の正の証明。既寸法/画素数・全商品帯の対象探索・価格/床/保護を維持し、Cも独立検査 | [計画](plans/test105-offer-proof.md)。Ring/Cの意味Red→正常producerから保存・intent・RESTART ACK・次floorまでの手続き的試験。最終統合と原画像校正は今回レビューへ記録、実機改善は未確認 | 今回この条件1。FR104商品不明の同症状継続、同一原因の通算は未集計 |
| FR-105-CLOSED-PRICE-FLOOR | 2026-11-15 | TEST104実2で価格まで見えるが次周回へ進まない | 閉じた赤色宝箱の直下セルがUNKNOWNで旧3価格床証明が拒否。既灰黒/紫の容器featureとも不一致 | native限定の閉じた赤色容器の正の識別と別policy10を追加。識別された1容器だけ直下UNKNOWNを許し、通常商品の床/全対象探索/候補保持・既閾値を維持。元Sceneを補完せず開封/購入しない | Ring/Cの意味Red、3slotの正常producer接続、欠損/色/形状/価格/対象/候補/証明偽造の拒否。最終結果と原270の校正は今回レビューへ記録。1run校正で未知精度/実機改善は未確認 | 今回この条件1。旧床証明対策の削除回帰とは未確認、同症状の通算は未集計 |

TEST105/build200最終確認: CODE3a5042dの現C8167/Ring000961を含む選択CI104件/15scope、IPA作成、実物5gate/5attemptが成功。途中sourceのC作者19/延長4と最終CIを区別して結合。原234/270の通常判定とC採用は校正成功であり、実機改善完了へ変更せず各行の未確認/再発数を維持する。

## TEST106の対策（実機改善未確認）

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-106-PREGOODS-GROWTH | 2026-11-15 | 実1で開扉後、商品が見えていても判定前に停止 | goods UNKNOWNの235→236で遠方UNKNOWN→GOLDを旧opened-entry関係が拒否。同選択・厳密零・両移動近傍は不変 | 同開扉ACK・旧金隣接・保護/旧金保持の遠方増加を既FRESHへ。元入力窓/予算を延長しない | 原pairと実Decision、凍結Red→新4/関連旧13。全33作者検証へ結合、最終結果は106レビュー。実機未確認 | 今回条件1。同症状は継続、同根因の通算未集計 |
| FR-106-SHARED-CLOSED-PRICE | 2026-11-15 | 実2で3商品が見えてもUNKNOWN、RESTART未発行 | policy7が先に価格差で失格。105のpolicy10限定対策が先行経路へ適用されない | 既閉容器9/10/11の正の識別を共通価格処理へ。通常品の9px共通条件、実価格3群/余剰0・pose下端以後の閉容器価格を要求 | 凍結した通常producerのRed、C採用/保存/intent/RESTART ACK/次floor、原253の校正。最終結果は106レビュー、実機未確認 | 105対策の適用漏れを今回1確認。同症状通算は未集計 |
| FR-106-CLOSED-BACKGROUND | 2026-11-15 | 同じ閉容器でも背景/色境界で識別を拒否 | 原253のRGB .99898、灰色原310も .99861だが、全ROIのmask unionと硬い色境界が旧IoU/被覆を拒否 | 旧layout1を保持。layout2で既厳密証明またはRGB .995＋参照画素数95%整数下限/最大1画素余裕・到達可能比率/IoU整合を独立検査 | 同じ既featureを使用、背景差/離散境界/1画素超過/蓋・色・ずれ/対象・候補・数値偽造を検査。旧v1拒否と他assertを保持し、旧UNKNOWNの1件だけ正のv2証明へ更新。実機未確認 | 今回異なる既容器2条件。同系列の通算未集計 |
| FR-106-TOP-PROJECTION | 2026-11-15 | 実3で商品上段が見えた後、未送信UPの検査で停止 | 310/312→313で直接下段ITEMに支持された最上段投影と保護が追加。旧creditは材質だけの変化を想定 | 旧票撤回/最新通常job/別静止。元ITEM・金・保護とone-use/元親期限を維持し、投影追加を移動成功に数えない | 原2pair厳密零、凍結Red→新4/直接旧12、全33作者検証へ結合。実機未確認 | 今回条件1。FR100/104/105の全体改善は未確認 |
| FR-106-OBSERVED-LEFT | 2026-11-15 | 実2原62を候補として拾わずリスタート | 104の観測口条件が上方向専用。旧左条件は不成立 | 独立した左壁/屋根支持と既床3歩でbit5のvantageへ。未知の口へ入力しない | 原mask0→32、凍結Red→新Nav5＋旧21をO0/O2で成功。旧弱い転置拒否保持、実機未確認 | 今回1。FR104の方向適用外、通算未集計 |
| FR-106-SPLIT-LEFT | 2026-11-15 | 実3原72を候補として拾わずリスタート | 外側床がまだUNKNOWNで既fringe/側方条件が不成立 | 独立柱と上下の壁端を要求し、既床3歩でbit8のvantageへ。外床を補完しない | 原mask0→256、同Nav26成功。原Scene不変、未来の露出/到達は未確認 | 今回1。同系列の通算未集計 |

| FR-106-DELIVERY-SHADOW | 2026-11-15 | 配布前の保持source検査がTypeErrorで終了 | private helperのloop内currentがnative辞書をsource bytesで上書き | bytes変数だけsource_rawへ改名。全検査/製品/IPA/spec不変 | 独立差分確認後、成功2gateを再利用し失敗・未実施だけ再開。全5種類/6attempt成功、追加製品試験0 | 配布前helper不備1。実機再発ではない |

TEST106/build202確認: 最終CODEc18427fの選択156件/24scope、同source IPA作成、実物5gate/6attemptが成功。途中作者履歴と最終CIを区別し結合。原253の通常完全陰性50.040403msとC採用は校正で、各行の実機未確認/再発数は維持する。

## TEST107の対策（実機改善未確認）

修正前にFR104/105/106のPARTIAL/上端投影/初歩前再取得を照合した。TEST106の3停止は分類後のROUTE10であり、正常Ringを後の制御失敗がKERNEL表示へ上書きしていた。実4前半の正常完全陰性→RESTART ACK/新floor成立は、後半の停止と分ける。[今回計画](plans/test107-partial-composition.md)。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-107-PARTIAL-COMPOSITION | 2026-11-16 | 実1/2/4後半で開扉後、商品全体可視前に停止 | top ITEM投影と既許可の遠方/遮蔽材質変化を全Scene述語のORで検査し、同時変化を拒否。実4は支持された保護top材質だけで拒否 | 下段ITEM支持/旧新exactmask/安全な足元と同選択を要求し、top役割と残セルの既材質関係を分離・合成。新ITEM/保護top素材は元D内の一用data再判定、新正常結果/別静止まで入力しない | 凍結Red6/7fail→最終C新7/旧17の24成功、UP実MOVED後の通常producer→陰性/保存/実RESTART連鎖を確認。原3pairの役割・新source184/440の正常safe PARTIALも校正。実機未確認 | 今回条件3。FR106投影/関係対策の合成不足が継続、同症状通算は未集計 |
| FR-107-INITIAL-FADE | 2026-11-16 | 実3で一歩も動かず待機期限で停止 | 初歩前の暗い原40へ静止基準を固定し、同prefixでも点灯後の画像とMotion不明が続く | 旧入力/候補経路の権限を撤回し、初歩前の限定条件で最新独立2画像の観測を再取得。元D/同期epoch/予算を維持し通常の新sourceへ | 原40→107だけUNKNOWN、元D内87→88は厳密零。元D確定の正本Red7/3fail→最終C新7成功＋旧15別成功。postRESTART→新source票/実MOVEDと拒否条件を確認。実機未確認 | 今回1。旧初歩前再取得は未送信MOVE用でpassage_waitを対象外、過去改善完了とは扱わない |
| FR-107-INITIAL-MOVED | 2026-11-16 | 配布前の独立点検で、episode前の既知MOVED後にUNKNOWNから再取得し得る不足 | sticky失効をepisode開始後だけに限定していた | 初期GOLD waitの既知MOVED/非零をepisode前から失効させ、後のUNKNOWN/零で取り戻さない | 元D確定/MOVED/UNKNOWN入口を資格化したRed1/error0→最終新7/旧15へ結合。実機未確認 | 配布前レビュー1。新しい実機再発へ数えない |

TEST107/build204確認: CODEcfdb690の最終C fdbc142、選択52件/12scope、同source IPA作成、実物5gate/5attemptが成功。原3pairの役割証明・再判定原184/440の正常safe PARTIALは校正であり、実機改善完了と扱わず各行の未確認/再発数を維持する。

## TEST108の対策（実機改善未確認）

[今回計画](plans/test108-real-failures.md)。107の7添付を4固有runへ照合した。過去のFULL/PARTIAL/価格床/候補対策を照合し、同じ見た目の停止と同一根因を分ける。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-108-OPENED-FULL | 2026-11-17 | 開扉後に3商品が見えるが入店せず停止 | 原157の通常品直下が暗く、Ringは正常UNKNOWN。既FULL一歩観測は開扉後もう一度MOVEした履歴と現在位置の金壁を要求し、入口手前を扱わない | 正の開扉ACK・次FLOOR/入口金壁・正確ITEM保護/全ROIを根拠に既一度限りの入店観測へ。旧履歴との直積を拒否 | 原157の通常結果再現、正本Red1/2failと対向Red1。新7/旧9成功、最終Cで待機7/開扉7/旧9の23成功。未収録の次frameや実機改善は未確認 | 今回条件1。開扉後停止の同症状継続、同根因通算未集計 |
| FR-108-REVEALED-MOTION | 2026-11-17 | LEFT一歩が実画像で成立したのに扉に着く前に停止 | 原256→279の一意unit地形とraw planeは成立するが、独立pixel面の支持不足。FR079/096の既幾何は成立しており削除回帰とは未確認 | 既world全依存閉包の全73実支持/有限値・unit/.45/.08と旧地形投影/texture300・95%・両領域100を結合。旧閾値不変、maskを1回cache | 原通常Motion UNKNOWN→MOVED(-1,0)。cache前新10/旧33、cache後新12成功、80case全score/支持/結果不変。品質/bandだけの私有変異各1fail。実機未確認 | 今回条件1。旧Motion系列の同根因通算未集計 |
| FR-108-FULL-VIEW-CHANGE | 2026-11-17 | 入店後の商品分類がUNKNOWNとなり、追加観測で停止 | 単一看板/offset入口と未観測の右capで全被覆が不成立。続く描画材質の揺れで未予約FULL一歩観測も即失敗。近傍差向きの記録/校正差は未解明 | 新11は正の金壁/face/footprint/全B/3価格/cap/v2証明、未観測は陰性化しない。未予約stage1/2だけ固定anchor直接UNKNOWN/零を元D内で無入力待機、旧モデル権限を撤回し新fresh零とfitまでMOVE0 | 新11は13/旧13成功、原236/238はENDCAP16の正常UNKNOWNを維持。待機Red1/2fail→最終C23成功、full_static本体不変。未来frame/実機改善は未確認 | 今回条件1。FULL系列同根因通算未集計 |
| FR-108-UNSENT-ROUTE | 2026-11-17 | 追加runで歩行途中に未送信のまま停止 | 原198→199は厳密零だが、観測床vantageがRIGHTからUPへ変化。旧票の同Decision検査がROUTE10で停止 | 旧票を撤回し、新旧の正規選択/観測床/一歩近傍/厳密零と限定材質関係を満たす別refresh modeへ。独立全tile一致/同Decision/将来拍、元予算を要求 | 最終新10を旧Cへ結合して24assert失敗→新10/旧16成功。原events由来world/visitsで純述語適格、私有非active仮定をRuntime証明にしない。実機未確認 | 今回条件1。利用者の周番号との対応未確定、同根因通算未集計 |
| FR-108-SPLIT-ROOF | 2026-11-17 | 金壁候補の原70を見送り実リスタート | 観測された上左のsplit roofが旧095/097等の別形状条件に当たらずmask0。候補対策削除とは未確認 | 独立壁/屋根・暗い口・内側既床を要す新witness。既床3歩のvantageだけ許し、未知口へ進まない | 旧Nav新7で5assert失敗→新7/直接旧26成功（O0/strictO2）。原70はmask0→1/既床3歩、原Scene不変。実機未確認 | 今回1。FR106左/上観測系列の適用外、同根因通算未集計 |

TEST108/build206確認: CODEe8c4bb8の最終C8f071469/Ring0a767a0d/Nav34f1fae6、選択CI159件/22scope、同source IPA作成、実物5gate/5attemptが成功。固定Release test108-build206を公開し、IPA/完全source/hash表の匿名GET200・全hash一致まで確認。配布source595f5bbの追加は閉じ文書3件のみ。原画像校正/手続き試験と実機を区別し、各行の実機未確認・再発数を維持する。次はメインiPhone11のtest_108.sh --until-targetで入店/3商品確認/対象なし次周回を確認し、全照合後のcampaign ZIPを受領する。

配布準備の修正（製品の実機再発へ数えない）:

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-108-DELIVERY-REFERENCE | 2026-11-17 | 新私有helperが未配置の旧番号readerを参照 | underscoreを含むhelper名の置換漏れ。AST/GO拒否だけでは相互参照を確認できなかった | 新readerへの参照を修正し、意図的な旧107履歴readerと区別。単一producer Redから2Greenクラスへの対応も明示し別Redを捏造しない | 35source/445参照/34生成予定出力/7schema対の静的閉包、元Red source/hashと6作者→7classの集合一致、実物5gate初回成功 | 配布前1。実機再発ではない |

## TEST109の対策（原因確認・実機改善未確認）

[計画](plans/test109-device-failures.md)。TEST108の3固有run/73画像/82記録を照合。FR104〜108を確認し、過去の補助試験合格を実機改善完了と扱わない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-109-DARK-SIDE-MOUTH | 2026-11-17 | 観測口のある原323を候補として拾わずリスタート | 外/内側と側方壁がUNKNOWNで旧106/108の別shapeに該当せずmask0 | 独立屋根4/下側壁3・観測口/内側既床・暗い側方を要求する別witnessから既bit5へ。既床3歩の観測位置のみ | 変更前1method/1assert失敗→新7/旧12がO0/strictO2成功。原mask0→32/chooser既床3歩、他15保存PAUSE不変。実機未確認 | 今回確認1。利用者の番号との対応は未確定、同系列通算未集計 |
| FR-109-PARTIAL-REMOTE | 2026-11-17 | 開扉後2商品だけ見え、入店せず23job後に期限停止 | 元画像との通常strict零/同判断でも、遠方UNKNOWN→DIRT/FLOOR等でROUTE10となり分類/準備を反復 | 既開扉safe PARTIAL・正確ITEM/全GOLD/保護/一歩近傍/完全Decisionを保ち、遠方3材質だけ別quiet証明。各比較は固定元anchorへの直接strict零、元D/入力条件を保持 | 最終testで変更前1method/2assert失敗→新8/開扉7/直接旧45の60成功。原227固定の後続20枚は通常零/同判断/staticNONE。外側4GOLDを要求し非公開flagを仮定しない。実機未確認 | 今回条件1。FR107のPARTIAL合成とは別の遠方関係不足、同症状継続・通算未集計 |
| FR-109-OFFER-WITNESS | 2026-11-17 | 3商品可視でもUNKNOWNで保持しリスタートしない | 11白画素を第4価格と数え、有効価格の18支持条件と不整合。端のfull床は成立するが半分の同色相照明差で固定palette不成立 | 正の価格支持を統一。既full床/Scene FLOORとhalf独立可視/texture/色度/輝度関係を要する局所offer証明を追加。global閾値/候補保持/余剰品拒否は維持 | 旧Red3method/5assert失敗→新12/直接旧33成功。実採用source275は正常NEGATIVE/証明1/C独立検査1、公開C保存/RESTART連鎖も確認。後続PAUSE用276はUNKNOWN保持。実機未確認 | 今回条件1。正常UNKNOWN保持は仕様通りだが検出不足が継続、同根因通算未集計 |
| FR-109-OPEN-EDGE | 2026-11-17 | 開扉後3商品が見えても入店せず停止 | 新108の正の開扉条件は成立したが、壁付近のpartial unionのleft135が旧安全域143から外れFULL一歩を拒否 | 直後開扉のpartialだけ、中央にある実icon coreと可視unionを失わず中央へ移す横一歩の別証明。旧row/ITEM ROI・上下・HUD拒否と一用/元Dは保持 | 最終testで変更前1method/2assert失敗→新7/遠方8/直接旧45の60成功。原522の通常結果と実履歴でadmission1、後続同prefix原画像なし。候補/元D/UNKNOWN無再送維持、実機未確認 | 今回条件1。FR108開扉履歴の削除回帰ではなく後続ROI条件不足、同症状継続・通算未集計 |

配布準備の確認不備（製品の実機再発へ数えない）:

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-109-DELIVERY-COUNT | 2026-11-17 | seal/適用成功後の一時集計assertが失敗 | 36 nativeをadditionsだけの件数と誤認。正しくは既patch9＋additions27 | 元manifestと同じ和集合36を照合し、変更3/保持33と全metadataを検証 | 正しい集合で全一致。seal/適用/製品sourceを作り直さず、件数確認だけ修正。native実行0 | 私有確認1。実機再発ではない |

TEST109/build208確認: CODE270773bの選択CI130件/19scope、同source IPA、完全source977 files、実compiler/5実物gate/5attemptが成功。原275の正常対象なし/C証明と手続き的な保存/次周回連鎖を、実機の未受入と区別する。原522後の追加実画面は未収録、原276/未観測はUNKNOWNを保持。固定配布後の次の実機結果で各行の改善を確認し、過去の対策/補助試験を改善完了にしない。

固定配布確認: test109-build208のIPA/完全source/hash表を匿名GET200・全hash一致まで検証。publisher CI209成功、配布source690ee68のCODEとの差は閉じ文書3件のみ。各対策の実機改善未確認・再発数は維持。

## TEST110の対策（実機改善未確認）

[計画](plans/test110-device-failures.md)。TEST109の4固有run/98 PNG/108記録を照合し、FR108/109の各処理と比較した。最新の敵/死亡再試行を要件へ追加し、通常の4停止とは区別する。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-110-ACK-GOLD | 2026-11-17 | 最初のLEFT送信後に停止し変位比較0回 | 新規入力向けのgold UNKNOWN拒否をACK済MOVEの比較前に実行 | 同known-ACK/current-prefix/元visualD内だけ通常比較を継続。確定後も金壁不明なら新規入力は有界待機、旧clearによる見送り禁止 | 原189はvisualD内約2.418秒、実Motionは半端な変位でUNKNOWNを維持。変更前assertion Red→新10件と関連回帰Green。元8比較・期限/後続資格・無再送を確認。未来の実移動/実機改善は未確認 | 今回1。FR108 Motion証明不足とは別の比較前拒否、同系列通算未集計 |
| FR-110-FULL-DATA | 2026-11-17 | 開扉後の商品が見えても元画像待ちで期限停止 | 原210から遠方2セルの材質が戻らず、新108待機が完全一致だけを待つ | 元D内の資格付き新FULLをDATA-only再分類。開始したjobは後続paletteで破棄せず候補優先・元source/一用/予算を保持。既存観測一歩も保持。Runtime job切替では必要IDの旧cycle画素を有界移送する | 原250は未変更Ringで完全陰性/C検査1、同prefix/元Dまで795ms。251〜264はUNKNOWN。C新10件/関連回帰Green。旧Runtimeのqueued画素欠落はMac211の実callbackで指定assertion Red成立、移送修正を適用。最終Mac217の画像保持/通常再試行callbackがGreen。実機未確認 | 今回1。FR108-FULL-VIEW-CHANGEの元anchor待機に残る不足が継続、同根因通算未集計 |
| FR-110-DIAGONAL-CLOSURE | 2026-11-17 | 開扉後の未送信LEFT入店を拒否 | 次床の対角bracketed DOOR→GOLDを、3×3外だけ許す既関係が拒否 | 観測origin/next FLOORと実cross足場を不変にし、対角の正の閉鎖だけ別証明。全商品保護/完全同判断/直接strict零/元期限は保持 | 原244→245の通常零/同判断・2差を校正。変更前assertion Red→新7件/直接関連Green。閉鎖・床/商品/方向/UNKNOWN入力拒否を確認。実機未確認 | 今回1。FR109遠方床とは別の対角閉鎖条件、同症状継続・通算未集計 |
| FR-110-ICON-OCCLUSION | 2026-11-17 | 上入口PARTIALの入店credit中にSCREEN停止 | SHOP/商人が重なる原321だけpause icon matcher不成立 | 旧maskへの3×9矩形openingを追加し、細い文字strokeを除く正の証明。full reference/既0.8 IoU、footer/zone/floor/死亡拒否と他画面停止は保持 | 旧最良IoU約.7835→新矩形.8135/.8122。観測mask部分集合を維持。7px縦/無彩色案は不成立で不採用。正常原/拒否fixtureの新7件+旧11件Green。98原のうち321だけScene変化し、通常Perception→Cの次guardを通過。実機未確認 | 今回1。旧icon系列の同根因通算未集計 |
| FR-110-IRREGULAR | 2026-11-17 | 敵で進行不能/ゲームオーバーなら再試行したい | 最新ユーザー指定。現処理は死亡をUNKNOWNとして止め、再試行の正の資格がない | 敵/死亡の正の証拠と別理由を持つ有界再試行を新profileだけへ実装。対象なしへ偽装せず、各UIの新しい資格・実ACK/次状態を要求 | 今回98原画像に死亡/被害の正の証拠なし。R12死亡promptは正例、未保存の死亡後画面は仮定しない。設計/網羅/安全P1閉鎖、新profile公開prepareはMac211で指定assertion Red成立。C新30/producer11/実Python108と最終Mac29/実FSがGreen | 新要件。実機の同原因再発は未観測、検出範囲は未受入 |

### TEST110配布前の境界確認で見つけた不足

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-110-CI-PATCH-BINDING | 2026-11-17 | CI212のhostが試験開始前にsource identityを拒否 | 変更したG2 patchが継承された旧bytes保持集合にも入り、承認済変更集合への追加が漏れた | patchを承認済変更・現在product hashへ明示し、旧/新manifestのpatch SHAと実bytesをそれぞれ照合。全path組立後もshared fixtureの旧/新SHA固定を維持 | CI212はnative試験未実行。selectorの実AssertionError→7件Green。CI217で同source identity/選択180件が成功。実機未確認 | 内部CI1。実機障害ではない |
| FR-110-RUNTIME-REPORT | 2026-11-17 | Mac214で死亡後の保存完了後も公開controllerのrestartsが0 | durable callbackがCのoutcome/回数/levelを更新した後、companionだけを更新しcontrollerSnapshotを残した | 同じCの最新statusを既owner/世代gate内で取得し、lock外cacheへ直ちに公開。追加撮影に依存しない | 実Mac214でcompile成功・通常5件Green後に既存の回数/ACK/nonMOVE検査が実assertion失敗。assertを保持して最小5行を修正。215以降の同検査と最終217全29件が成功。実機未確認 | 配布前の実callback1。実機再発ではない |
| FR-110-FIXTURE-TAIL | 2026-11-17 | Mac215のlater_goodsが通常PAUSE確認で停止 | 試験がUNKNOWN tail用の撮影上限を商品再表示後も再設定。cap37/prefix3でPAUSE4はACKしたが、prefix4画像を供給しなかった | 上限固定をUNKNOWN区間だけへ限定。旧保持/terminal検査を維持し、PAUSE後の新しい同prefix画像を明示検査。独立29caseは失敗時も全結果を集め、1件でも失格なら全体不合格 | 215で214の製品修正はGreen、7case合格後の別fixture不足を確認。最終Mac217でfresh PAUSEの同検査と全29件が成功。実機未確認 | 配布前fixture1。製品/実機の再発へ算入しない |
| FR-110-FIXTURE-DAMAGED | 2026-11-17 | Mac216のoutcome保存故障で原Spoolへのterminal追記を待ち失敗 | 実write故障後は不可逆readOnlyになる契約なのに、試験が原記録の追記を要求。held/storage・未credit・terminal/drainedは成立済み | 誤oracleを資格拒否として保存し、原本全file/全bytes不変・同UUID新ownerの入力凍結・別診断領域の全原画hash/manifest/published receiptを検査する | 216は29件中28件合格。故障writerを復活させず、最終Mac217で原本不変・実PNG全chunk・診断回収が成功。既存の有効な無credit/無UI/原画保持検査は維持。実機未確認 | 配布前の期待値不足1。製品Red/実機再発へ算入しない |
| FR-110-CI-PYTHON39-PROVIDER | 2026-11-17 | CI213はhost180件合格後、実Python3.9の選択で停止 | ubuntu-latestが26.04へ更新され、setup-pythonに3.9/x64の対応配布がない | 標準ubuntu-latestを維持し、固定releaseのCPython3.9.25 portableを既知SHA検証後に展開。実装・版・標準module・実行file SHAを保存し、同じ108件を絶対pathで実行 | 公式asset311185648/SHA fe04e8b…を取得・照合。実Pythonの事前確認と次CIで実行を確認する。CI213の180件はそのCODEの結果として保持。実機未確認 | 内部CI環境1。native/Python製品のassert失敗ではない |
| FR-110-RED-FIXTURE | 2026-11-17 | Mac210の画像欠落Redが別assertionで失敗 | 12画像ではpin24へqueued原画が残る。旧PARTIAL→FULLの合法的な新source期限bindも誤認 | 32枚の実accepted/current-prefix後続と元画取得nil/pin24を前提化し、既source150ms/worker100ms/source3秒の正しい境界へ修正 | 製品Runtime未変更のMac211で指定profile/retention FAIL各1件・compile0を成立。210はRed資格拒否として保持 | 私有fixture1。実機再発ではない |
| FR-110-IRREGULAR-INVALID | 2026-11-17 | 新companion不正でも通常FLOOR/PAUSEからUI資格を作り得る | Cがvalid条件をDEATH/ENEMYだけで検査し、一般UI/baselineへ共通適用していない。Runtimeでproducer失敗をNONE成功と扱う危険 | 全newUI/baseline/newfloorをsameID/valid/fresh観測へ限定し、producer戻り値非0は解析失敗へ。旧profileは維持 | 配布前のABI/size/count/source/時刻拒否Redと現在Runtime fault callbackで検査中。実機未確認 | 配布前読取/単体1。同実機障害とは断定しない |
| FR-110-PROMPT-VETO | 2026-11-17 | heart不完/旧deathだけ正の画面から通常UIへ進み得る | 強DEATHの全条件又は新全文だけへveto保存を限定し、旧matcherの正を失う | NONEに新/旧全文をmatches1/2で分け保存し、Cの全UI/baselineへveto。actionには強証明を維持 | colored背景の実API Red→Green済。独立reviewの422/522旧partial例も実API Red→Green、新11/関連18・98 Scene不変/3RIGHT保持を確認。実機未確認 | 配布前2境界。実機再発ではない |
| FR-110-PARTIAL-FOURTH | 2026-11-17 | 不完全4個目を除いた3個barを正とする | qualified markerだけでmaximal chainを作り、外側partialを無視 | 選択chain隣接slotに未採用red支持があれば曖昧拒否。fullglyph/finite haloは維持 | review反例の端半分/partial＋noiseを実Red→Green。全componentの56以上参照支持/全bboxで拒否し、既3実positive/98 Sceneを保持。1px案は実原を拒否するため不採用 | 配布前読取1。実機再発ではない |
| FR-110-IRREGULAR-FLOOR | 2026-11-17 | irregular RS後、最初に見えた商品/初期epochを捨てる | durable後reset/searchだけで、隔離中の初回floor/最初のgoodsを通常cycleへhandoffしない | firstfloorとfirst qualified goods各1枠を固定し、durable後に同sourceで通常latch/bind | 初回/途中goods→UNKNOWN、次DEATH基準、元初期epochの各Red→Green。新30件/独立限定再読で閉鎖。実機未確認 | 配布前review1。実機再発ではない |
| FR-110-IRREGULAR-UI-TYPE | 2026-11-17 | result menuのRS座標が後続PAUSEへ流用される | 最終beginでPAUSE枝の座標検査がなく、予約時UI種類も固定しない | private予約UI種類と現在UI種類/座標をintent/finalbegin両方で再検証し、種類変化は保持 | translated290/321→PAUSE144/448と逆向き/同座標例の実Red→Green・独立限定再読で閉鎖。実機未確認 | 配布前review1。実機再発ではない |
| FR-110-RUNTIME-ENABLE | 2026-11-17 | newprofileが製品coreで有効にならない | enable_irregularがHOST Bool helperへ誤挿入され製品startにない | 初observe前の実core生成直後へ移し、HOST誤挿入を除去 | 独立読取P1。実startup enabled/DEATH callbackはMacで確認予定 | 配布前1。実機再発ではない |
| FR-110-RUNTIME-RESULT | 2026-11-17 | 不整合Ring結果でも再試行へ進み得る | 新IRG分岐がreturned/status/encode検査より前にreturn | 同検査をIRGにも適用し失格をCLASSIFICATION保持へ | 独立読取P1。戻り値不一致/encode失敗の実callbackをMacで確認予定 | 配布前1。実機再発ではない |
| FR-110-RUNTIME-DRAIN | 2026-11-17 | 未終了decode/解析中に保存/trimへ進み得る | JPEG callbackだけでcaptureOutstandingをfalseにし後段leaseがない | requestから解析/controlまで実lease、CHECKPOINT新取得停止、trim前再検査 | 独立読取P1。実decode park中UI0/保存0→解放後進行をMacで確認予定 | 配布前1。実機再発ではない |
| FR-110-RUNTIME-RAW | 2026-11-17 | OUTCOME待機中の最初PARTIAL原画が取消時失われる | cycle.framesだけのBがterminal export候補へ入らない | 必要cycle/firstgoods原画を有界保持しterminal/取消でも優先保存 | A→PARTIAL B→4枚超UNKNOWN→取消のrawhash/manifestをMacで確認予定 | 配布前1。実機再発ではない |
| FR-110-FIXTURE-CASE | 2026-11-17 | 未実装caseでも別fixtureのPASSでGreenになり得る | unknown caseのretention fallbackと任意PASS文字列による資格 | unknownを拒否し要求case exact marker/全case完了を必須化 | root読取。実driver case一覧/返却値/markerをMac artifactで照合予定 | 私有fixture1。実機再発ではない |


TEST110/build217の実物確認（2026-11-17）: CODEcdff284/run44044340448で選択180件、実Python3.9の108件、Mac Runtime29閉case、Spool production/2故障感度検査が成功。Mac214の製品snapshot不足は修正後の同assert成功、215/216は誤fixtureの資格拒否として保持した。IPA/source1000files/実compiler/全保持sourceと5実物gateを5attemptで照合済み。各行の実機改善未確認・再発数は維持し、単体・callback合格を改善完了にしない。閉じsource2424bb4の全1000files/CRCを照合し、固定test110-build217をpublisher218で公開。IPA/完全source/hash表の匿名GET200・全bytes/SHA一致を確認。実機改善未確認は維持する。

## TEST111の対策（実機改善未確認）

2026-11-17（日本時間）。[計画](plans/test111-device-failures.md)。13添付を重複照合し、4campaign/5run/115 PNG/131記録を既存client/hashchain/RGBAで検証。a4af原309/310の対象外証明と保存→RESTART22→新床337の成功を比較基準にした。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-111-COVERAGE-ORDER | 2026-11-17 | 商品が見えても対象外へ進まない | e5bbは先行policy4の不完全判定が、同じ行の成立するpolicy9を遮断 | 独立した同一source/行の完全証明を検査し、対象候補/異常/期限を優先 | 実原273/274は通常policy9/C証明1。新producerのRed→Green。275/276の床不足はUNKNOWNを維持、実機未確認 | 今回1。同症状継続・同根因通算未集計 |
| FR-111-UPPER-ROW | 2026-11-17 | 上側入口で全商品が見えても判定不完全 | ef21/17afの観測済み入口は商品行2段上で、旧形状/安全範囲に合わない | 専用policy15で固定GOLD14点・3商品/保護・床/価格・全対象探索を証明しCが独立検査 | 実原280/13の通常producer/C証明1、公開Cの採用→保存→次床のRed→Green。実機未確認 | 今回2。旧上側停止との同根因通算未集計 |
| FR-111-UNSENT-COMPOSITE | 2026-11-17 | a0f6の実3歩後に未送信停止 | 隣接DIRT→FLOORと遠方DIRT→STONEが同時に起き、既存回復条件外 | 専用静止proofで旧票を撤回。新しい固定経路を独立再証明し、既存の親期限/予算内で再取得 | 実182→183を校正。公開C新assert Red→Green、旧098/108条件維持。未来画像の実機成功は未確認 | 今回1。旧対策削除の回帰とは未実証 |
| FR-111-UNSENT-QUIET | 2026-11-17 | a4af次床の実2歩後に未送信停止 | 期限切れ回復だけが遠方FLOOR→DIRTを全tile不一致として拒否 | 通常quietの画像資格だけを共有。旧期限の票は送らず、新ID/将来拍/元予算へ | 実493→494の同判断/通常strict零を校正。公開CのRed→Green、独立差分レビュー済。実機未確認 | 今回1。FR063/076の適用条件不足、同根因通算未集計 |
| FR-111-IMAGE-PRICE | 2026-11-17 | 名称確認を必須にしたくない | 最新ユーザー指定。旧mode2は名称なしを一律candidateにする | 厳密な絵柄と同じ商品の価格表示でpositive16。曖昧なら候補、名称は補助 | 新7件Red→Green、既知陽性/最新115枚校正。旧12ファイル13メソッドの名称必須期待だけ更新。未知精度/実機速度は未確認 | 新要件。実機の誤判定再発数は未評価 |
| FR-111-SOURCE-BRIDGE | 2026-11-17 | 有効な商品画像が移動確認中に失われる | e5bbの274は完全証明可能だが実MOVEDは275で成立し、275の床材質は不適格 | 移動信用と分類sourceを分離。実275でMOVED確認後、保持274との直接静止/同商品を検査してDATA-only採用 | 原264→274はUNKNOWNを維持し、275だけMOVED。実274の通常Ring陰性をCが採用し、元150msの残71.825375ms/親期限を維持。新6件と最終関連82件Green。実機未確認 | 今回1。FR110保持対策に残る別境界 |
| FR-111-CLASS-DEADLINE | 2026-11-17 | 17afの初回判定が期限で停止 | worker開始時に元150msの約111msを使用済み | 元の親期限/回数内で最大2回、新しい静止FULLをDATA-only再取得。旧worker終了前は切替/追加入力なし | 受領原13のDEADLINE→実14の通常Ring陰性を公開Cで採用。元source150/worker100ms・親hold/D・credit0を維持。新8件Red→Green、最終関連82件Green。実機未確認 | 今回1。処理回数や期限延長を速度合格にしない |
| FR-111-CAPABILITY | 2026-11-17 | 同API版の旧IPAを新判定版と誤認し得る | API16だけでは画像・価格判定への更新を区別できない | 111 clientだけ追加capを同じschema取得で要求し、start前に検査 | 実Python3.9で新7＋旧14、assertion Red→21Green。旧entry/defaultを維持。実機未確認 | 予防。実機再発数は未評価 |
| FR-111-DELIVERY-CANONICAL | 2026-11-17 | build219の配布物照合で保持sourceを拒否 | tools/build_ring_manifest.pyは全bytes不変だが、検査helperがfixture保持一覧への所属を要求 | 全15 canonical sourceをmanifest/local/CODE/baselineのSHA一致で直接検証。manifest/ELF検査を維持 | 独立差分レビュー後に失敗したretained gateのみ再開し合格。先行package/hostは再実行せず、5gate合計6attemptで成功。製品変更なし | 内部検査1。実機障害へ算入しない |

TEST111/build219実物確認（2026-11-17）: CODE7974482/run44069884103で選択host247件、実Python3.9の21件、実Macの4callbackが成功。全36native/IPA/実compiler/保持source/全CODE source1016filesの5gateを照合。閉じsource09b853fの全1016filesを再照合し、固定test111-build219をpublisher220で公開。IPA/source/hash表の匿名GET200・全bytes/SHA一致を確認。各修正の実機改善未確認・再発数は維持する。

## TEST112の対策（実機改善未確認）

2026-11-17（日本時間）。[計画](plans/test112-device-failures.md)。TEST111の8添付=4campaign/4run、102 PNG/118記録を照合。1eab実133/328は完全陰性/policy7、保存→RESTART11/25→実新floor160/355まで成功。ほか4件の停止を成功と区別した。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-112-CLEAR-PHASE | 2026-11-17 | 4344が実2歩後に未送信停止 | 旧STONE1個のScene資格と、ぼけ競合を扱うplural数値条件が既存別経路に分かれ、両経路が適用外 | 既singleton Scene＋raw零＋plural数値の専用積を、確実未送信の固定world待機だけへ追加 | 実58→60..75の資格を校正。新10件/直接36件Green。通常MotionはUNKNOWNのまま、実機改善未確認 | 今回1。FR103の資格組合せ不足、通算未集計 |
| FR-112-FULL-ACK | 2026-11-17 | 57f3が全商品可視でも停止 | 最初のFULL446で未解決ACKを終了し、元436→450の実MOVEDを利用できない。450も右端が黒く完全陰性には不足 | 元ACK/visual期限の強い実MOVEDを限定採用。最新FULLをDATA-onlyへ結び、独立した静止証明と新ticketで追加観測。446→450のUNKNOWNを静止にしない | 実436→450だけMOVED、449→450だけ静止。元visual期限内を確認。新7＋関連50件Green、実436/446..450を公開Cで校正。既成功/床閾値は保持、実機改善未確認 | 今回1。FR111の保持とは別の初回FULL境界、同症状継続 |
| FR-112-CUMULATIVE-LIMIT | 2026-11-17 | 正常商品リスタート2回後、次フロアで実3歩停止 | 正常なlevel切替後もsessionの16入力上限が累積し途中でLIMIT | 旧16/12/45/180・診断容量を維持。対象外→実RS→新床→保存→実PAUSE/全drain→回収公開後、新UUIDで同フロアを続行する専用opt-inを追加 | 実inputs16/moves14/restarts3/reasonLIMITを確認。新16＋直接128件Green、独立差分レビューの3P1修正済み。実Mac/実機改善は未確認 | 今回1。旧試運転上限の運用不整合 |
| FR-112-UPPER-ENTRY | 2026-11-17 | ff8fで上側入口を開けたあと停止、下の商品が見えない | 空PARTIALに既UP入店・実MOVED後のlower条件が適用されずHELD。次の正の床はLEFTだけ | 内壁に沿う有限の入店→下側観測を実装。各手の新FLOOR/実MOVED、元店/商品行投影・元期限を確認して全3商品を見る | 実147の空Ring/7.56ms・開扉0歩・LEFT床を確認。新14件Green、通常RGBA/Perception/Motion/Ringの左右7段階を校正。実Mac/実機改善は未確認 | 今回1。上側停止の継続、同根因通算未集計 |
| FR-112-BOUNDARY-REVIEW | 2026-11-17 | 正常区切り実装のレビューで死亡UI・開始PAUSE鮮度・UNKNOWN後の保存を拒否/誤採用する条件を検出 | 新規待機の優先順と現在UI/履歴DATAの権限を混同 | 死亡は既異常経路へ、開始は実鮮度を検査、実新床は履歴DATAのみ保存して現在UNKNOWNを巻き戻さない | 指定assertion Red→最終新16/直接128件Green。独立レビューP0/P1なし、実機未確認 | 開発中レビュー3。実機再発には算入しない |
| FR-112-CLIENT-SHAPE | 2026-11-17 | 正常区切りparserが実outcomeの非零座標を拒否し得る | outcomeはdurable reset前の旧店座標だが試験が零に固定 | 旧座標はint32診断として許容し、terminal原点・ACK/時刻/上限は厳密保持。行/slotの候補/異常と非nullの不正assessmentも拒否へ | 実形(-1,2)・nested候補の指定Red→変更部27件Green（最新receiptはPython3.12）。最終全55件の実Python3.9再結合はCI、実機未確認 | 開発中parser3。実機再発には算入しない |
| FR-112-CI-SWIFT-LOCK | 2026-11-17 | Mac221の新112結合fixtureが2箇所でcompile error | 別ファイルのprivate NSLock補助を呼び出した | 新112 fixture内の当該読取だけを明示lock/read/unlockへ。旧資材/全assert/製品sourceを保持 | 221は制御226/実3.9 55成功、API Red正常、現8ケース未実行。独立差分確認後の新ビルドで実行確認する。compile失敗をRedに数えない | 内部試験補助1。実機再発には算入しない |
| FR-112-CI-SUPPORT-ROOT | 2026-11-17 | Mac222は旧方式成功、新7ケースが撮影0で終了 | 新fixtureの子保存先directoryが未作成でSpool openが失敗、C開始前にcancel6 | 新reset内だけmkdir0700と存在/種別/非symlink/権限assertを追加。製品と既assertは保持 | 実222の0取得/旧方式成功と初期化経路を独立照合。差分レビューP0/P1なし、次Macで確認。製品Redではない | 内部試験準備1。実機再発には算入しない |
| FR-112-RT-CANDIDATE-PAUSE | 2026-11-17 | 223の候補保持後、PAUSE ACKはあるが観測完了せずinput3が残る | 新境界のinvalid/pendingが通常停止PAUSEの観測を横取り、専用PAUSE以外を閉じない | 既知ACK/同prefix/ACK後の通常PAUSEだけ閉じる。候補/raw/期限/再送禁止・kind3禁止を維持。watchdog終了の誤合格も拒否 | 実Spool/P39診断で残存input3を検出。旧ebbでRed3/error0→C309169の新17＋関連67Green、独立レビュー0P0/P1。修正後Mac/実機は未確認 | 新境界実装の内部1。実機再発へ算入しない |
| FR-112-UPPER-NORMAL-PROBES | 2026-11-18 | 正常partialが非空probeを返す上側入店が旧一般partialへ落ちる | 空結果限定の資格が同じ元ITEM行の正常probeを扱わず、一般経路では親の更新/停止が起きる | row3の元ITEMに対応する安全probeだけ限定許可。不正reason/kindを入口で拒否し、元parent/最大4/230ms/static/候補優先を維持 | 公開通常producer全経路のRed2、enum Red8(error0)→C5b9の上側17＋関連45Green。旧14assert不変、独立レビュー0P0/P1。実Mac/実機改善は未確認 | 内部結合1、レビューenum1。実機同根因は未評価 |
| FR-112-CI-VISIBILITY-CADENCE | 2026-11-18 | 上側fixtureの初回PARTIALと完全520ms一致条件が実producerと不整合 | 価格だけのstage別消去と、量子化された推定拍を生の520msと同一視した前提 | 全域の固定可視境界＋元UIで画像を生成。実公開ticket/ACKと生成物理拍index連続を検査し、モデル値は診断へ | factory9e81の通常28例/拍280/異常10/位相pairと地形1428比較。Swift2334の独立レビュー0P0/P1。実Macは次工程 | 内部試験前提2。実機再発へ算入しない |
| FR-112-CI-CLOCK-RESOLUTION | 2026-11-18 | Mac225は上側入店の最初の入力準備を失い安全保持 | 仮想時計の82ms刻みが既存50ms準備区間を飛び越え、次の拍では元parentに4入力が収まらない | 新上側fixtureの判定後だけ20ms刻みへ。製品の時計/期限/上限と全assertを保持 | 実225のPREPARATION/元model/target/parentを3者照合。差分レビュー0P0/P1、次Macで確認。製品Redではない | 内部試験前提1。実機再発へ算入しない |
| FR-112-RT-ASSESSMENT-RAW | 2026-11-18 | Mac226で入店・正常5判定・リスタートは成立したが途中判定の原画保持assertが失敗 | 次jobのcycle.frames整理後、過去の通常sourceがpin優先集合から外れ、24枚圧力で失われる | 新flagの適格worker sourceを診断履歴として保持。既選択24枚と終了時保存へ結合し、全生存/保存済みIDを既44画像/64MiBへ計上。入力権限・旧容量は不変 | Runtime936の実Mac意味Redを保存。元5枚manifest/RGBA assertを保持し、最終Mac8ケースと実3.9回収3exportが成功。容量の集合検査は静的確認であり実Runtime極限試験ではない。実機改善は未確認 | 新112内部保持の今回1。実機再発には算入せず、FR111画像保持の過去合格を完了扱いしない |

TEST112/build228確認（2026-11-18）: CODEcf8c393/run44123540366で現sourceの選択230件、実Python3.9の55件、現Mac8ケースが成功。判定元原画保持の936実Mac Red→dc082の同assert成功と、通常/候補/上側の実Spool→実3.9 parserを確認。IPA/全36native/保持source/実compiler/完全source1036filesの5gateは5attemptで成功。上記の段階記録と作者別sourceの試験を区別し、実機改善未確認・再発数は維持する。

TEST112の固定Release公開と匿名GET200・IPA/完全source/hash表の全byte/SHA照合も完了。配布sourceはac3d0d6、追加はbuild CODEからdocs3件のみ。公開後の記録保存もdocsだけとし、固定配布物と各行の実機未確認・再発数を維持する。

## TEST113の対策（実機改善未確認）

2026-11-18（日本時間）。[計画](plans/test113-device-failures.md)・[検証記録](reviews/test113.md)。TEST112の18添付＝9campaign/9固有run、216 PNG/243記録を照合。5/9回目の正常陰性→実リスタート→新床PAUSEを比較基準にする。補助試験合格を実機改善完了とは扱わない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-113-CLIENT-DRAINING | 2026-11-18 | 正常商品リスタート後もcampaignが続かず、回収後は取消だけが残る | 実Runtimeのterminal=true/state=draining/worker未終了をclientが拒否し、取消後の回収/公開でlast_errorも消す不整合。実アーカイブの最初の例外は未保存 | 正常drainingは同runの読取待機だけ許可。収集/次startの資格は据置。取消時の既last_errorを回収/公開でも保持 | 実3.9の手続き的transportで同じ取消/r5最終形を再現。新8methodのRed9assert/error0→新8＋直接旧114Green、独立レビュー残P0/P1なし。実Mac公開statusとの結合・実機は未確認 | 今回の取消形9、最初の同根因発火数は未確定。旧sourceにも存在し過去修正削除とは未実証 |
| FR-113-FULL-NORMAL-UNKNOWN | 2026-11-18 | 1回目は3商品が見えてもUNKNOWN保持 | 元220は端床/価格の完全証明不足。実後続223は旧Ringで完全陰性だが、旧再取得はDEADLINE限定・近傍材質も不変を要求 | 元親期限/共用最大2回の新sourceで正常UNKNOWNもDATA-only再判定。直接strict零・同商品/全GOLD/保護を要求し、材質関係をUIへ流用しない | 実220→223の通常strict零と旧Ring陰性を校正。公開C新18/選択CI/独立レビューで確認。実機は未確認、未観測を陰性化しない | 今回1。同症状継続、同根因通算未集計 |
| FR-113-UPPER-HUD-VIEW | 2026-11-18 | 2/3回目は全商品可視でもUNKNOWN保持 | 上端の商品行にあるSHOP看板が固定PAUSE HUDと重なり完全証明不足。3回目には端床の照明資格不足もある | 閾値/HUDを維持。既一回の独立観測枠で、現在正のUP床へ新ticketの一歩を検証し通常producerで再判定。旧ACKの未確認変位は信用0・再送禁止 | 実365/159のHUD重なりと現在UP床、3回目の元150→159実unitを校正。次画像は未収録で、UP後の陰性や実機成功を仮定しない。公開C新18/選択CIで確認、実機は未確認 | 今回2。上側停止の継続、同根因通算未集計 |
| FR-113-UNSENT-PALETTE-ZERO | 2026-11-18 | 4回目はLEFT一歩後、確実未送信の待機で停止 | 数値的な静止証明は成立するが、原点/移動先以外の近傍FLOOR→DIRTが旧Scene資格を拒否 | 固定world待機専用のplural palette零証明。原点/次床・旧STONE/DIRT・唯一幾何・元数値条件を保持し、通常Motionは変更しない | 元157→186は通常UNKNOWNのまま専用零のみ1。指定Red→公開C Green・直接関連確認済。最終合成sourceの選択CIで確認、実機は未確認 | 今回1。FR112とは別のScene資格組合せ、同系列通算未集計 |
| FR-113-CLOSED-FLOOR | 2026-11-18 | 6回目は扉手前で未送信UP停止 | 1セル先FLOOR/2セル先の金壁で挟まれた扉が旧距離2/扉3の資格外。遠方材質変化で票を消費し、元91→97のFLOOR→STONEを拒否 | 正の同入口を持つ床だけのquietと、STONEを扱う別formal refreshを分離。旧距離2 helper・strict零・全経路・期限/再取得上限は維持（TEST151で遠い石の読みも1回のキー入力の規則が静止として保つ。拒む制限は試験用の分けたコアだけに残る。FR-151-ONE-PRESS） | 実90→91は既refresh成立、実停止91→97だけを別校正。4方向の指定Red→Green＋反例10確認。最終合成sourceの選択CIで確認、実機は未確認 | 今回1。旧079/081の適用距離不足、同系列通算未集計 |
| FR-113-PRETICKET-REACQUIRE | 2026-11-18 | 7回目は初歩の票を作る前に停止 | settled候補の遠方材質/金壁分類変化を、ticket前の既再取得が扱えない | 無ticket/無入力権限のDATA再取得。元非零候補/支持/完全判断を固定し、独立した2新画像の直接零と全く新しい拍fitを要求 | 元145→146の候補/支持・通常strict零を校正。旧sourceの指定Red→新公開C Green。未送信event/creditを作らず、候補消失/元12秒超過を拒否。未来画像/実機は未確認 | 今回1。同系列通算未集計。2026-12-14: 最初の一歩の前の再取得をFR-152-GOLD-BANDの一般の規則（不定の金の画面は証拠にしない）で置き換え |
| FR-113-ACK-DOMAIN2-UNIT | 2026-11-18 | 8回目は実UP一歩を確認できず8評価で停止 | raw domain2の旧狭域texture支持が300未満で、広い依存面と独立軸面の正の証明を使えない | 最後のUNKNOWNだけ別unit証明。全73候補の広域支持/15ppと独立軸勝者95%/両帯100、元地形/側方/有限raw/.08を要求。旧.45閾値は据置 | 原295等はUP1、資格不足の原画はUNKNOWN維持。4方向Red→新9＋直接旧23Green、実ACK/prefix/元visualDの公開C2件確認。最終合成sourceの選択CIで確認、実機は未確認 | 今回1。旧移動証明はbyte保持、削除回帰とは未実証 |
| FR-113-REVIEW-PAUSE-INVALIDATION | 2026-11-18 | 商品修正の差分レビューで、不整合後のDATA再取得を許す経路を検出 | 未送信PAUSE予約中は初回workerのhard記録を飛ばす。初修正では既DATA workerまで旧関係で監視し近傍材質の正例も拒否 | 初回admissionと実行中のhard vetoを分離し、監視は初回workerだけへ。既DATAのhard記録を維持し、一時UNKNOWNだけと区別 | 86bfの4反例Red/error0、8d7の追加対照1件Red/error0→1df5の新18全Green。独立した対象差分再確認P0/P1なし、実機改善未確認 | 配布前レビュー2境界。実機の再発へ算入しない |
| FR-113-FIXTURE-PAUSE-ORACLE | 2026-11-18 | 新DATA試験の初版が、必要なPAUSE予約まで禁止し失敗 | fresh PAUSE画像取得前の予約と、保存/RESTARTの実行権限を混同した試験 | 予約を許し、PAUSE画像ID0・durable拒否を要求。実ACK/新画像後の既保存/RESTART検査を保持 | 元17の初candidate失敗を資格不足として保存。影響2methodだけ両旧sourceでassertion Redを再確認、最終18Green。製品Redとは扱わない | 新fixture1。実機再発ではない |
| FR-113-FIXTURE-METHOD-HASH | 2026-11-18 | 旧101例外の適用前確認でmethod hashが一致しない | 提案はindent/newlineを含む行単位hash、host契約はAST source-segment hash | 元行hashを履歴に残し、AST形式を明示して正確なmethodだけ承認 | 原file491648→候補83d2・6fault/元2assert/対象外bytesと両source Greenは不変。適用前assertで検出、metadataだけ訂正し試験は反復しない | 配布準備1。製品/実機再発ではない |


TEST113/build230配布前確認（2026-11-18）: CODEa565681/run44154202349で選択host150・実Python3.9の122件・現Mac2ケースが成功。実公開status2件と実Spool2件/48合成PNGを現3.9へ結合し、旧parserのdraining拒否と現parserの読取待機を確認した。原5/9回目の正常Ring/現C受入も保持。IPA/36native/保持source/実compiler/完全CODE source1053filesの5gateは5attemptで成功し、合格済みは反復していない。固定公開と匿名取得の確認は次工程。各行の実機改善未確認・再発数は維持する。


TEST113の固定公開確認: 配布source8c96c77（CODEとの差はdocs3件のみ）・1053files/全CRCを照合し、test113-build230をpublisher231で公開。IPA/完全source/hash表を匿名GET200・全bytes/SHA一致まで確認した。固定配布物は変更せず、公開後の記録保存もdocsだけとする。実機改善未確認と各再発数は維持する。

## TEST114: TEST113実機結果の対応（2026-11-18）

11ZIP/5campaign/6固有run・144PNG/163記録を照合。添付順ではなく実started時刻で利用者の5周へ対応付けた。全journalは取消なし/last_errorなし。以下の対策は実装・検証中であり、実機の改善完了ではない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-114-SAME-SHOP-PAIR | 2026-11-18 | 1/2周は全商品が見えてもUNKNOWNで停止 | 同じ実SHOP成分対がsy差1/2の複数数値行を作りROWS拒否。2周は先行policy9のhandledで独立探索へ進まず、進んでも数値行一致条件がsy225の完全policy15を遮る | 全数値行と全aliasの対象/文字検査を維持。厳密に同じ成分対/ITEM投影だけ物理行として扱い、選択した元数値行の完全証明を独立探索 | 旧Ringの指定6assert失敗/error0→初期10Green、レビュー反例を追加した最終新15もCI232で成功。原164→policy9、250/251→15の通常完全陰性・candidate236/成功177を保持。250の初回job時刻は未保存で推定と明記。実機改善未確認 | 今回2。同症状は継続、同根因の通算は未集計。過去対策の削除回帰とは未実証 |
| FR-114-CURRENT-FULL-VIEW | 2026-11-18 | 5周は全商品可視でも停止 | 判定元98と後続99/100が直接静止でなく、100には新GOLDもあり旧画像を正しく無効化。現在100も固定HUDに看板が重なりUNKNOWNで、独立した現在画像の観測資格へ進めない | 旧hard無効/元親期限を保持した別current DATA epoch。実drain保証のあるyield有効profileだけへ限定し、通常再判定・直接静止2枚・新fitで既一回のUP観測。UNKNOWNを陰性にしない | 原98..100の通常結果/直接Motion/元残時間約2.536秒を照合。公開Cの意味あるRed→新12Green、独立差分残0。CI232の旧C指定Red1/現Mac2が成功。未来の実機画像は未収録、実機改善は未確認 | 今回1。FR113上端HUDの同症状継続、同根因通算未集計 |
| FR-114-POST-RESTART-PAUSE | 2026-11-18 | 4周は実RS/次UUIDまで成功後、初歩前に停止 | 新runのlive91→PAUSE92を記録。方向入力0、拍取得開始後約1.29秒。追加PAUSE命令なし。発生源と利用者が先に感じた停止との前後関係は未記録 | 利用者は停止まで未操作と記録。Navは実GOLD候補とUP床を正常選択するため変更しない。無根拠の自動再開を加えず、114限定の既存読取診断で次回の前面化/終了工程を記録 | 原70..91の通常Navを22枚で校正。CI232で新診断/直接関連を実3.9の28件で確認。G1経路の存在だけで今回の原因と断定しない。原因未確定・改善未確認 | 今回1、同根因数は不明。0と扱わない |
| FR-114-PUBLICATION-LATENCY | 2026-11-18 | 正常RS終了から次UUID開始まで約65.14秒 | Ring本体は11〜43ms。回収/照合/ZIP/公開/次startの工程別時刻がなく、遅延の内訳は未確定 | wire/資格を維持した114限定の任意host集計。既RpcReply.timingsと工程境界を私的sidecarへ保存し、追加の入力やlive RPCを行わない | 実native終了/次startの単調時計差と回収量を照合済み。CI232で計測/保存の新12・直接16が実3.9で成功。実効速度は未達として残す | 今回1。遅延の同根因数は不明 |

3周の実対象は通常producerでcandidate（exact約.934、既TARGET閾値.94）として再現。実Cで採用・候補保持・PAUSE ACK/新画像241・耐久保存し、以後RSなし。TARGET確定やOS通知配信まで証明したとはしない。新114の手続き的候補/名前なしTARGET保持2件は旧sourceのままGreenで、保持回帰の基準とする。4周の正常RS→別UUIDも成功として残す。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-114-REVIEW-ALIAS-BOUNDS | 2026-11-18 | 未配布532で選択行が正常でも、別aliasがHUDを跨いだまま陰性 | 物理対の同一性に、各元数値行の全strip範囲検査がない | 各aliasの元Bを既box_validで検査。境界外はUNKNOWN | sy229/231の通常producerでassertion Red→修正Green。既10件のassert保持。実機同根因を観測したとはしない | 開発中1、実機再発には加算しない |
| FR-114-REVIEW-ALIAS-UNION | 2026-11-18 | 未配布ab2で範囲外policyのaliasだけにある対象文字/画像を陰性にする | policy9の行資格で225を先に除外し、223の完全証明だけで終了するため225独自の検査領域を失う | 材質/certificateの行資格と、正の検査領域を分離。同じ元成分対の全aliasを検査し、別投影/欠けはUNKNOWN | 通常producerの文字2/画像3の意味あるRed→新14Green。旧12のassert/AST保持。独立した新領域の差分確認済み、実機未確認 | 開発中1境界・5反例。実機再発には加算しない |
| FR-114-REVIEW-RESERVED-VIEW | 2026-11-18 | 新currentのMOVE予約後、新静止画像でbegin拒否 | 2証明成立後もproof IDとframingを更新し、予約済み3を2へ戻す | 証明Bと予約を固定。以後は同じimmutable anchorへの再検査と実sampleだけを追加 | 未配布1471の指定assertion Red→修正Green。旧begin guardは緩和せず、新12の中で確認。実機未確認 | 開発中1。実機再発には加算しない |
| FR-114-REVIEW-DRAIN-PROFILE | 2026-11-18 | 新current経路が実drain tokenのないprofileにも入力権限を公開 | C側は全cycleを許可し、Runtimeのproducer-return/UI gateはyield有効時だけ | 新current経路を既restart_yield enabledへ限定。Runtimeは不変 | 同じ公開初期化/neutral companionでyieldだけ無効にした指定Red1/error0→新12Green。既11methodのAST保持、独立差分再確認済み | 開発中1。実機再発には加算しない |
| FR-114-REVIEW-DIAGNOSTICS | 2026-11-18 | 任意診断で隠しJSON値・事前symlink読取・時計例外が主処理へ影響し得る | 非canonical JSONの再利用、ZIP読取の順序、helper外の任意時計呼出 | canonical bytes一致、読取前symlink拒否、任意時計のfail-soft化 | 新3methodの意味あるRed3/error0→実Python3.9の3Green。元25を履歴に残し、最終新12/直接16はCIで一度結合。独立差分レビュー残0 | 開発中3境界。実機再発には加算しない |
| FR-114-ALIAS-DUPLICATE-WORK | 2026-11-18 | 全aliasの安全検査を追加した未配布5e45で、原250/251のホスト時間が約116/118ms | 独立policy探索で同じ225行の5セル/広域文字を再計算 | 同一job内・同じ元行index/left/sy/Bの完了済みpixel proofだけ4枠で再利用。現在時計/checks/取消checkpointと各policyの数値certificateは保持 | 元100ms枠の固定費用モデルで指定Red1/error0→最終新15Green。最終571eaで原250/251は約66/72ms、候補236/成功177はResult全bytes保持。ホスト診断を実機速度達成とはしない | 開発中1。実効速度は実機で未受入 |
| FR-114-C-FIXTURE-QUALIFICATION | 2026-11-18 | 新profile正例の初期化が進まず、新ctypes constructorで試験processが異常終了 | 初期PAUSEに必要なirregular companionとconstructorのpointer型指定が不足 | 新114 factory内だけで公開opt-in・neutral companion・正しいctypes型を使用。初期PAUSE→RESUMEを実APIで実行 | 型/環境失敗はRedに加算せず保存。同じ最終fixtureで旧D7の無効profile Red1/error0→最終C新12Green。旧11methodのAST・旧helperは保持 | 開発中の試験資格2条件。製品・実機再発ではない |

TEST114/build232配布前確認: CODEd5360e1/run44218410323でhost61・実Python3.9の28件・実Mac旧Cの指定Red1/現2ケースが成功。実Spool2export/48合成PNG、36native中2変更/34保持、実compiler、全1068 CODE sourceを照合した。IPA18,246,786bytes/SHA569e9ed7、5実物gateは5attemptで全成功。crossbinding 1dcb9f54。照合のための追加試験・分類・compileはない。固定公開・匿名取得は次工程。各行の原因未確定・実機改善未確認・再発数は維持する。

TEST114の固定公開確認: 配布source3e81a16（CODEからdocs3件だけ）・全1068files/CRC/pathを照合し、test114-build232/Release449438834をpublisher233で公開。IPA/source/hash表の3assetを匿名GET200・全bytes/SHA・Release digest・tag commitまで確認した。source9,891,521bytes/SHA47696be4。公開後の変更はこのdocs記録だけで、配布assetは置換しない。実機改善未確認・速度未受入・再発数は維持する。

## TEST115: TEST114実機4周の対応（2026-11-18）

8ZIP/4固有run、96PNG/106記録を照合。[計画](plans/test115-device-failures.md)。以下は原因確認と実装中の対策で、実機改善完了ではない。同症状の通算と同根因数を混同しない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-115-PASSAGE-PRESEND-SOURCE | 2026-11-18 | 1周は通路でLEFT後停止 | 元128→後続の通常MotionはUNKNOWN。送信前129は元128への直接零/同Decisionを持ち、129→同後続は通常unit。quietが古いsourceを保持しpassageは既referenceの対象外 | 確実未送信中だけ同じ凍結票のFRESH更新を検証。新ID/実sourceを記録し、後付reference/UNKNOWN再送をしない | 実128/129/135..141とbegin時刻を校正。新assertion/実Runtime境界/関連回帰を予定。実機改善未確認 | 今回1。同系停止は継続、同根因通算不明 |
| FR-115-OCCLUDED-FLOOR-FRINGE | 2026-11-18 | 1周capture30の通路候補を見送り | 実GOLDセル0。上左遮蔽口の外側が観測FLOORで、既cornerが要求する壁と異なる | 壁支持/観測vantageを持つ限定FLOOR縁の候補を検証。金色閾値を変えない | 原30の通常Navと形状反例を確認予定。未知口へ直接移動しない。実機未確認 | 今回1。候補見逃しの継続、同根因通算不明 |
| FR-115-UPPER-PLANNING-RESERVE | 2026-11-18 | 2周は上部横扉を開けた後停止 | 記録target/周期/元親期限で4歩予約が23.286ms超過。全歩後の最早visualに加えDATA最大150msを最低所要として先取り。private stageは未保存 | 4歩見通し/最早visual80msを保持し、実MOVE親期限とDATA自身の最大枠を分離する案を検証 | 正常producerの全HHDDを実機相当275ms ACKで確認予定。初歩だけで合格にしない。実機未確認 | 今回1。FR112上部入口と同症状継続、同根因通算不明 |
| FR-115-CURRENT-PARTIAL-VIEW | 2026-11-18 | 3周は開扉後2商品だけで停止 | 上端重複ITEM消失/新GOLDで旧framingが失効。既top_aliasはframingを除外し、現在150の独立PARTIALからやり直せない | 旧hard/元親期限/潜在商品保護を維持した現在DATAを検証。既未使用一回だけ移し、直接2零/新fit/実drainを要求 | 元148→150の通常Motion/Scene/結果を校正。開始済PAUSE/不明MOVE/予算等の反例と実Runtime結合を予定。実機未確認 | 今回1。FR113/114上端観測と同症状継続、同根因通算不明 |
| FR-115-UNLOCALIZED-STATIONARY | 2026-11-18 | 4周はLEFT一歩後停止 | 実GOLD0のCANDIDATEが既CLEAR数値零の対象外。88は零成立、89..96は元blur上限超過でREADY後の再観測が終了条件になる | 固定anchor/未解決の元2拍W/確認後の元親Pを既076と同じ状態別に保持。途中不成立はW内だけ未送信資格を外して待ち、W内に再確認すればP内の新拍へ進む。閾値/期限を増やさない | 原84→86..107を直接校正。早いfit/実begin/ACK/MOVEDの手続き的検査と、W後READY継続/P終了・W後不明の拒否を確認する。実機未確認 | 今回1。FR113未送信静止と別分類、同根因通算不明 |
| FR-115-JSON-STRING-ALLOCATION | 2026-11-18 | 終端観測から公開まで70〜89秒 | JSON前検査が非escape base64値を復号・破棄しjson.loadsでも割当。全遅延の寄与率/端末providerは未確定 | 既fallback/全JSON・認証制限を維持し不要割当の削減を検証。遅くなる案は採用しない | 割当Red→実Python3.9の関連境界/同bytesベンチを予定。端末速度は未確認、全遅延解消とはしない | ソースで1境界。実機同根因数は不明 |
| FR-115-REVIEW-W-PHASE | 2026-11-18 | 未配布115の新候補が再確認後も2拍Wで止まる | 115初案がREADY/ISSUEDにもWを強制。既076正本/単体では未解決OBSERVEがW、READY後の新ID/拍は元Pを継承する | 既状態別期限へ訂正。W内の再確認後はP内の次拍へ。W以降の再度不明は即終了。追加したW入力clampを除去し、期限値は増やさない | 初案/旧assert/logを私的保存し、初案に対する新Red→訂正Green。既076assertは無変更。実機の再発とは分ける | 開発中1。配布前の対策、実機再発に算入しない |
| FR-115-STATIONARY-DUPLICATE-WORK | 2026-11-18 | 通常Motionと補助零の計算が最早準備・10ms入力窓を圧迫 | 同じ2画像のView/raw73候補を別々に計算。ホスト約10〜13ms、同じ現画像で公開/beginにも費用がある | 一呼出しの局所View.blur/候補だけ共有。通常全25段/全出力/優先順を保持しUNKNOWN時だけ元数値零を補助。global cacheは加えない | primitive呼出4View/146候補のRed→2/73、37実pairの通常出力全bytes一致、関連の動き/無効/保護反例。ホスト約6〜7ms、実機速度未確認 | ソースで1境界。端末上の同根因発火数は不明 |
| FR-115-POST-BEGIN-CLOCK | 2026-11-18 | C.begin検査中に10ms入力期限を越えても実送信し得る | RuntimeはC.begin前の時計だけで最終許可し、その後gesture前に再取得しない | 同じ最終run.lock内でC.begin後の時計/入力窓/owner/lock/authority鮮度を再検査。物理未送信ならそこでcomplete0を確定し、同時取消によるUNKNOWN/入力加算を防ぐ | 新旧Runtimeで同じtest-only begin-return時計遅延を用い、実Mac旧bodyの遅延gesture Red→新bodyの送信0/加算0/無再送、等号/取消等を確認予定 | 配布前レビュー1境界。実機の同根因数は不明 |
| FR-115-FIXTURE-INHERITED-RGBA | 2026-11-18 | CI234の新時計caseがMOVE前の商品停止で失敗 | 既resetCycleFixtureのFULL商品RGBA hookがnativeV1にも残り、walkGoodsEnabled=falseでも歩行画像を置換 | 新115のnativeV1二caseだけreset直後に既hookを解除。R3専用renderer/全assert/製品bytesは保持 | 実234はcompile0・初回PAUSE ACK/商品停止・指定外FAILでありRedには数えない。独立差分確認後に同じ旧Runtimeで指定assertionを再試験 | 新fixture1。実機再発へ算入しない |

TEST115配布前の進捗: C8c740b31/Nav9c872fd8で新19件と、既076の状態別期限＋商店11件の計12件が成功。実Mac235/run44235308732では旧Runtime dc082のcompileエラー0・指定assertion Red1を確認し、期限D+1nsで実gesture1/ACK/input1となる記録を保存した。その後Runtime e655aa10を反映し、同じロック内の送信直前再検査/既知未送信確定を独立確認。現Runtime4case/時計7条件・IPAの最終確認は次工程。234のfixture失敗はRedへ算入しない。JSON割当試作は遅くなったため不採用でvalidation.pyを元bytesに保持し、回収70〜89秒は未改善。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-115-FIXTURE-CAMERA-BOUNDARY | 2026-11-18 | CI236の送信前FRESH caseが指定時刻へ届かず失敗 | 元票の作成後、fake captureの82msが準備中に進み、指定capture開始境界を25.627ms通過。元票自体には108msの余地があった | 新fixtureだけACK2後の取得間隔を22msへし、次取得を予約後に止め、明示的な一枚を元時刻へ許可。時計の巻戻し/元target・D移動はしない | 実236の時刻を独立確認し、元絶対時刻・準備epoch・全assert保持の差分を確認。新実行は次CI、製品bytes不変 | 新fixture1。実機再発へ算入しない |
| FR-115-FIXTURE-POSTUP-CANCEL | 2026-11-18 | CI236のPARTIAL caseが移動成功後の正常producer assertで失敗 | 実UP/MOVED後のjob3/source58が実行中token1でcancel。raw戻り値の数値は未記録だが、途中取消が厳格なstatus0検査を妨げるfixture順序 | 新fixtureだけ第3の正常UNKNOWN・pending0・実return token0を待ってから明示cancel。既status0 assertは維持 | 236で入力3/実移動2、時計7条件とpartial_cancelの成功、他2case不合格を別記。未記録のCANCELLED数値を観測済みとしない。新実行は次CI | 新fixture1。実機再発へ算入しない |

TEST115最終確認: CODE1028137/CI237/run44239484029でhost65・実3.9の4件・現Mac4case/時計7条件・旧C/旧Runtime指定Red各1が成功。修正後fixture616fを用い、236の2件も全assert保持で通過。実Spool2export/48合成PNG、全1082 CODE source、実compiler/MachO9/primary2とhost hook不在を照合。36資産中3変更/33保持、seal766070e1、IPA18,250,993bytes/SHA107e3db9。5実物gateは初回5attempt・失敗0、crossbinding f787c4dc。確認の追加semantic/compile/classifier実行0。各原因の実機改善未確認/同根因通算不明を維持し、単体・Mac・配布物の合格で実機を完了扱いしない。固定公開/匿名全取得は次工程。

TEST115公開確認: docs4件のみを締めたsource4765027・全1082filesを照合し、test115-build237/Release449551269をpublisher238で公開。IPA/source/hash表3assetを匿名全GET200・全bytes/SHA・Release digest・tag targetまで確認。source9,963,234bytes/SHA7e106016。公開後の変更はdocs記録だけで配布assetは置換しない。実機改善未確認・速度未受入・再発数の区別は維持する。

## TEST116: TEST115実機3周の対応（2026-11-18）

7ZIP/3campaign/4固有run、96PNG/110記録を全照合。e0b8は正常完全陰性45.157ms→実RS→新床まで成功し比較基準とする。残る3件の開扉後停止と見逃しを改善完了にしない。[全体計画](plans/test116-device-failures.md)・[商店](plans/test116-shop-continuation.md)・[連続化](plans/test116-continuous-campaign.md)。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-116-CREDIT-CURRENT-PARTIAL | 2026-11-18 | 1周0084は開扉後、全商品を見ず停止 | 元117→120の通常直接零/上端移行は115条件内だが、静止credit獲得後の分岐から現在PARTIALの再判定を呼ばない | 未消費・確実未送信のcredit/予約だけを退役し同じ独立DATAへ。元期限/共有DATA2/潜在商品/一UPを保持 | 実guard校正、変更前の指定assertion Red→新PARTIALケース。正常producerの一UP→全商品陰性→保存RSと直接関連を確認。実機未確認 | 今回1。FR115の適用状態漏れが継続、同症状通算不明 |
| FR-116-CURRENT-TOP-REVERSAL | 2026-11-18 | 3周36b6は現在PARTIAL再判定後に2商品で停止 | 188→190で115処理は動いたが191で元のtop複製ITEMが戻りcurrentの完全一致検査が失効 | 元current anchorへの直接零と固定下段/元潜在領域内のtop支持を合成。新fit/独立2零/未消費一UPを保持 | 元188/190/191の通常Motion/Ring校正、指定Red→同PARTIALケースと反例。元商品の未観測部分を陰性にしない。実機未確認 | 今回1。上端表示変化の同症状継続、同根因通算不明 |
| FR-116-EARLY-FULL-LATE-UNIT | 2026-11-18 | 2周最後134eは開扉後のUPに商品FULLが見えた後停止 | 元136→142の移動確認はUNKNOWNで商品優先に切替。144は元136から正常unitだがDATA anchor142からはUNKNOWN/新GOLD | 元ACK/元before/元visualD内の通常同方向unitだけで未creditを単回確定し独立DATAへ。142のUNKNOWNは上書きせず候補優先を維持 | §10/11の限定仕様、新旧指定Redと元event/trace/参照の整合、元期限/新入力/候補/逆方向の反例。実機未確認 | 今回1。早期商品切替と後続unitの境界、同症状通算不明 |
| FR-116-CAPPED-FLOOR-NECK | 2026-11-18 | 1周capture25の観測通路を見送りRS | 観測済FLOORの口の両脇がUNKNOWNで旧形状外。金色閾値や115対策削除ではない | 外側cap/側壁2点と既部屋壁3点を要求し、既床だけで接近する既候補へ追加 | 同一新6件が旧Navで41assert失敗/error0→新6＋直接旧68成功。元Scene不変、mask0→8/既床5歩。金壁露出/実機到達は未確認 | 今回1。旧観測口の別形状適用外、同症状通算不明 |
| FR-116-CAMPAIGN-COLLECTION-BARRIER | 2026-11-18 | 正常RS後の新床で意図的PAUSE、次UUIDまで84.306秒 | 旧112の有限run区切りが端末PAUSE→host全回収/検証/公開→新startを逐次要求 | 最新指示に従う新opt-inの端末内耐久保存/実drain→fresh UUID無PAUSE継続を実装。旧上限/旧mode/候補/取消を維持し総quotaも有限化 | 独立設計R2のP0/P1/P2=0。最終C/Spool/Runtime/実3.9境界はCI249等で確認、IPA最終同一性/実機は別途。回収自体の70〜89秒が速くなったとは扱わない | 今回の意図的区切り1。旧112設計と最新運用要求の不整合、削除回帰ではない |

TEST116開発中の追加境界（実機再発数へ加算しない）:

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-116-DEV-PUBLICATION-RETRY | 2026-11-18 | 実Mac244は正常RS/次child後、公開ACK確認で失敗 | 非current回復objectを公開時に解放し、直後の同じreceipt再送が回復pendingへ戻る。既predicateは成功後も再評価する | 既history64内にowner/profile/export/manifest/archiveの小耐久ACKだけ保持。画像cacheを増やさない | 修正前normal_chainの指定FAIL、最終Macで初回全返信/同ACK/receipt-only再送と異identity拒否を確認する。未配布、実機未確認 | 開発中1。実機発火数不明 |
| FR-116-DEV-CAPTURE-RETURN | 2026-11-18 | capture deferのdoneflag/queue enqueueを実Thread returnと扱い得る | enqueue後もThread本体のreturnは未完了 | 新modeだけ保持Thread.isFinishedまで終端/lease解放/child開始を遮断し、既timerで再確認。終了後参照を解放 | defer enqueue後のparkでchild0/lease保持、実return後だけ継続するMac境界。旧mode不変、実機未確認 | 開発中1。実機再発へ加算しない |
| FR-116-DEV-RECOVERY-STORAGE | 2026-11-18 | 新連続modeの回復で破損header原本やreceipt-only公開ledgerを容量会計から外し得る | 通常headerだけのcohort復元/単一ledger内だけの公開proof検査 | 耐久予約・sealのlinkからstorage-only会計を再構成し実manifestとreceiptをcross-bind。原headerを修復せず入力権限も復元しない | 旧Spoolの指定assertion Red→同fixtureの実Mac正常/破損/公開/conflict境界を確認する。実機未確認 | 開発中2境界。実機発火数不明 |
| FR-116-DEV-ATOMIC-TEMP | 2026-11-18 | 故障時に同slot .part合計2MiBを超えて診断回収も拒否され得る | 既orphanと次atomic一時bytesを併算せず、並行usage refreshがactive予約を上書きし得る | 同slot tempをpart open前に予約、active予約は実usageと分離してrefresh後も保持し、実完了/故障時だけ解除。上限/原本不変 | 実RGBA orphan1.48MiB＋新PNG拒否/原本inventory、予約後の第三ledger refresh割込みを固定16case内で確認する。実機未確認 | 開発中2境界。実機再発へ加算しない |
| FR-116-DEV-BOOTSTRAP-GUARD | 2026-11-18 | 実Mac248のsuccessor_lockedが開始待機から終端へ進まない | 最初のmain guardでlock失格でも取消せず、後続activation待機がcancel/lockを見ない。試験時計はframeなしで静止し、実時計でも不要な3秒待機とforeground理由への誤分類がある | 新modeの開始guardでowner5/locked4を即取消し、待機中も同guardを確認する。旧mode/認証拒否は維持 | 248指定FAILを保持して同36ケースで確認する。successor_ownerは認証無効中statusを正しく拒否していたfixture観測不足として分離し、実lease解放後だけ認証復元して全drain/statusを検査する。実機未確認 | 開発中1製品境界＋1試験観測境界。実機発火数不明 |

TEST116 CI249の結合・回収確認: CODE98e2d2d/run44267350921でhost99・実3.9の40・Mac36が合格。43出力/815記録/600画像の実原本・公開ACKを読取照合し、通常2child/48画像/58記録は実3.9の既client proofにも一致。Spool247の旧7Red→現16Greenは同bytesで再利用。実機改善・毎拍/実効速度は未確認のまま、同症状/同根因の再発数を成功扱いで0へ戻さない。IPA最終同一性/固定公開は次工程。

TEST116の実物8gateも全合格。全9Mach-Oのhook不在/newcap/C API・実iOS compiler/sourceとIPA SHA551270d1を照合、crossbinding1e37d967。追加compile/意味試験/分類0。実機改善・速度・同根因の再発数は未確認を維持し、固定公開/実機受入は次工程。

TEST116固定公開確認: source974dc18・全1109filesを照合した公式ZIP SHA2ac55672、IPA SHA551270d1/hash表と共にtest116-build249/Release449734852へpublisher250で保存。3assetの匿名全GET200・全bytes/SHA・CRC・Release digest/tag targetを一致確認。公開後assetは置換しない。実機改善・実効速度は未確認、再発数も前記のまま維持する。

## TEST117: TEST116実機4周の原因確認（2026-11-18）

8ZIP/4campaign/4run・96PNG/110記録を照合。4件全て実機不合格。過去の補助検証成功を完了扱いせず、[今回計画](plans/test117-device-failures.md)の元画像/時刻の反例から修正する。以下は原因と対策設計であり、製品/実機の改善完了ではない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-117-SINGLE-BOARD-FOOTPRINT | 2026-11-18 | 1周962cは3商品を見た後RSなし | 188/189の完全左SHOPと3offer/価格から行はできるが、右看板が文字/HUDで分断。coverageが2看板を要求しBOARD/ROWS258 | 完全1看板と実offer/価格/範囲の独立証明を設計。正の検査領域は保持し、断片看板やUNKNOWNを陰性根拠にしない | 元画像/時刻/通常producerの拒否Red→独立certificate/結果採用→RSの直接関連で確認予定。実機未確認 | 今回1。商品可視後停止の同症状継続、同根因通算不明 |
| FR-117-PARTIAL-PROTECTION | 2026-11-18 | 2周8efcは開扉後RSせず停止 | PARTIAL choiceは商品保護haloをさらに5cross拡張。245/247のorigin/destは安全でも隣接haloでchoice拒否、ROUTE10 | FULLと同じ実origin/destのexact保護へ限定し、開始済入力・真のITEM/保護destは拒否。新壁露出の独立DATAも確認 | 原245/247の通常Nav/零/保護mask/choiceのRed、次のDATA/一回移動と既FULL/候補保持を確認予定。実機未確認 | 今回1。既FULL対策のPARTIAL適用漏れ、同症状継続 |
| FR-117-CLOSED-PRICE-BASELINE | 2026-11-18 | 同2周の3商品でrow0 | 中央閉宝箱の価格が他2品より下で、同じ9px窓の3価格inkが15<18。row後の既回復へ到達しない | 各slot18ink/高さ9px以内の3独立価格群（2baseline+1有限lower）をPerception/Ring共有の純幾何で設計。閉template複製/weak依存なし、row.syと全正探索union維持 | 元245と既closed正例の形態を独立同定。原反例と本物上端/四隅・価格未確認の拒否、独立certificateで確認予定。実機未確認 | 今回1。入力拒否とは別の潜在判定原因、同症状通算不明 |
| FR-117-SINGLE-GOLD-STATIONARY | 2026-11-18 | 3周098fは実2歩後停止 | 遠方材質揺れで通常Motion不明。GOLD1/旧STONE0を既零証明が扱わず元W終了 | GOLD1/旧DIRT独立anchorと既数値を用いるzero-only資格を設計。MOVED/全体Motion/期限を緩めない | 元67→88/90の既数値合格と70/89/91/92不合格を保持したRed、元W/P内の再観測/新fit/一回入力を確認予定。実機未確認 | 今回1。旧2GOLD/STONE証明の形状適用外 |
| FR-117-CLEAR-READY-LOSS | 2026-11-18 | 4周3b28は実2歩後SCREEN | 219でREADY、222で零資格一時消失。既unlocalized回復がCLEARを対象外とし元W/P内でも終了 | 未送信資格を撤回し同anchor/元2拍W/親PでOBSERVEへ戻す。開始済/期限後は回復しない | 原215→219→220/221→222順のRed、後続独立zero/fitの同じ元期限境界と反例を確認予定。実機未確認 | 今回1。FR115の状態適用漏れ継続、回帰削除ではない |
| FR-117-DIRT-L-VANTAGE | 2026-11-18 | 同4周capture128の通路候補を見送り | DIRT境界外側の床L/石capは既116 FLOOR口形状外。実GOLD0でmask0 | 独立屋根壁を加えた限定fringeから既床3歩vantageだけ候補化。壁/未知床/閾値は変更しない | 元128＋公開疎形状の旧Nav指定Red2、支持欠落40反例等。未来の金露出・実機到達は未確認 | 今回1。候補見逃し同症状継続、別形状適用外 |
| FR-117-CURRENT-FULL-DATA | 2026-11-18 | 元1/2周の観測が先に届くと既DATAがsticky拒否 | 全商品可視でも、遠方材質差/newGOLDが旧zero/関係条件外。元private状態未出力のため既DATA有無2文脈を区別したcutで確認 | 同FULL3/厳密halo/cap/下床/元GOLD・近傍外材質限定の新DATA mode2。Motion/MOVE信用0、旧候補先/実return/元parent/既2DATA/current一回、新UNKNOWN HELD | 原188結果先→189は既17で採用、観測先の既DATA/R2両順の計5拒否cutをRed固定。private最小Green・現版統合を確認中。実機未確認 | 限定cut5拒否。元実機の同根因発火数はprivate状態未出力につき不明 |
| FR-117-PROCESS-REAL-CUT | 2026-11-18 | 前回補助試験合格でも実機4周全失敗 | 単一正常world/位相補助とbyte照合が、実際の看板分断・価格差・状態適用漏れを含まない | 実source/時刻/producer/拒否guard→旧Red→同cutGreen→未来独立モデルを分離し、必要helper状態適用表を配布前に確認 | 工程独立レビューP1の3点を今回手順へ反映。検査件数や完全トレース再生未実装を品質達成としない | 今回の工程不備1。過去の同機構数は未集計 |

利用者の最新指示（2026-11-18）で初回もRSへ変更する。旧条件付き案を採用しない判断は上書きし、初回専用flag/資格でroot一度だけRS→新floorへ進める。既述4失敗の原因修正や再発数をこの開始仕様変更で完了にしない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-117-INITIAL-ROOT-RESTART | 2026-11-18 | 初回もリスタートから開始する指定 | 利用者の明示的な開始仕様変更。実機4停止の共通原因とはしない | true-only initial_restartをTEST117 rootへ一度だけ設定。PAUSEはRESUMEせずRS、FLOORは商品優先後PAUSE→RS。自動successorへ継承しない | 公開callerの早い35ms商品画像と有限/連続を検査。実Mac root FLOORのRS1/RESUME0、通常2chainの初回RS→陰性RS→次childと17復元拒否境界を確認。実機未確認 | 仕様変更であり再発集計対象外。既停止の再発数は維持 |

### TEST117 配布前に検出した不足（実機再発と分離）

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-117-DEV-PRICE-DOMAIN | 2026-11-18 | 新layout3が下床未知・余剰ITEM/保護でも完全陰性 | 旧single-sign形状だけを流用し、新設計必須のexact footprintを合成していない | 新layout3 producerだけ全3ITEM/正確halo/3下床FLOORを必須化。Cも別に同条件検査。旧7layout1/2不変 | 独立public3異常の実拒否Red→新拒否method Green、実247の足場は正常。C統合は別確認。実機未確認 | 配布前1。実機再発へ加算しない |
| FR-117-DEV-CERT-BOUNDS | 2026-11-18 | 新certificate validatorが破損row範囲を先に参照し得る | 共通ABI/size/status/row_count上限の検査順不足 | 参照前の構造・row_count1..4/selected bounds検査を先行 | 巨大rowCount等の新拒否反例と独立差分確認が成功。compile障害を意味Redとしない | 配布前1。実機発火は不明 |
| FR-117-DEV-INITIAL-EARLY-GOODS | 2026-11-18 | 初回RS ACKから35ms後の商品画像でHELD停止 | 既ACK後の正HUD/FLOORにも余分な200msを要求し、早期PARTIAL/FULLを恒久保持にした | postRS追加待機だけ除去。元ACK/prefix/鮮度/正HUD/FLOOR/親Pと同first画像の商品優先を維持し、preRS/次PAUSEの200msは保持 | 公開callerの元35ms反例を固定しPARTIAL/FULL/positive保持のRed→Green確認中。実機未確認 | 配布前1。実機再発へ加算しない |
| FR-117-DEV-RESPONSE-CHECK | 2026-11-18 | 封印37sourceの検査がresponse署名で拒否 | 初回flagの既定false引数を追加したのに2checkerが旧Swift署名literalだけを認めた | 旧/新のreview済exact署名合計1だけ許可、historical後端順/API version body一意を保持 | 新2意味Red→新2＋旧負例4 Green、再applyなしの37source検査成功。Runtime変更なし | 配布前1。実機再発ではない |
| FR-117-DEV-MAC-WORLD | 2026-11-18 | Mac正常モデルがchildへ到達できない | 固定shop/MOVE0で既walking-yield条件を満たさず、newfloor描画もchild生成後へ依存していた | 製品条件を維持し実gestureでactorを動かすPARTIAL→MOVE→FULLと実2回目RS後のnewfloorへモデル修正 | 通常producer/caller両variantがinputs1/moves1/restarts2/Tqualified1。Mac実行は別未確認 | 配布前2条件。実機再発へ加算しない |
| FR-117-DEV-CI-SELECTOR | 2026-11-18 | CI251がMac旧094 API/Runtimeを選択して失敗 | 旧fallback5条件が116までの除外で止まり、新117を追加していない | 117だけ5条件から除外し、全fallback stepを機械列挙して117の旧群0/新checker1を検査 | CI251のpinned host165/実3.9の65成功とMac未実行を分離。oldAPI allowlist/oldRuntime publication失敗logを保存、製品source不変で配線を再確認 | 配布前1。実機再発ではない |
| FR-117-DEV-HOST-RECEIPT | 2026-11-18 | CI252のnative検証JSONをPython65の記録が上書き | 共通run_scopeが同じtest117-host-scope.jsonへ固定書込 | 書込名をnative/Pythonの閉2名称へ分離、既txt/schemaは維持 | 実artifactで消失を確認。sentinel保持の意味Red4→実3.9 selector8 Green、失敗/error/skipでもnative証拠不変。製品不変 | 配布前1。実機再発ではない |
| FR-117-DEV-RECOVERY-ORACLE | 2026-11-18 | Mac252の不正root metadata検査が30秒待機で失敗 | 生成側はSpool検証で拒否→読取専用default profileへ復元しirregular queryはprofile不一致。fixtureがRuntime解析拒否-32096だけを一律期待 | 拒否層をcase別に固定し最終error観測後もexactcode/入力0を検査。Runtime/Spoolの厳格な拒否は維持 | Macnormal2/目的UI Red成功とroot失敗/IPA未作成を分離。source因果を独立照合、実reply値の採取と再Mac確認は次段階 | 配布前1。実機再発ではない |
| FR-117-DEV-BEGIN-COST | 2026-11-18 | 実Cbeginが検証機で13〜15msかかり、元10ms gateで入力拒否 | observeで検証済みの同C-owned Sceneをtick/beginでも重複解析。費用0のclock cutでは現れない | 元期限を延ばさず、現在のimmutable source/元wait/owner/prefixへ資格を固定し、新Sceneで必ず撤回・再計算する限定設計 | observe/tick/begin各実費を分け、旧bodyの10ms超過時synth0を確認。token後GCCではtick/begin約0.04〜0.11msで原期限内。Mac実費は未確認、実機未確認 | 配布前1。実機の同機構発火数は不明 |

既PerceptionのPillow oracleとの93subassert差は、今回のA新規差と分離した。出荷116と新Aを同じ既知203画像へ通した全Scene bytesは203/203一致。旧assertを削除/skip/弱化せず、今回の変更境界と直接関連を選ぶ。旧oracle未追随を新規Green/実機改善へ数えない。

TEST117最終CODE c5bf0f8 / CI253（run44311471578）ではhost165＋selector8、実CPython3.9.25の65、目的UI feature-off Red＋実Mac5case、IPA作成が成功。表の「確認予定/統合中」は設計時点の記録であり、最終native37/C402/Runtime58で元counter付き採用順8cut/guard5を確認し、Mac通常2caseもPARTIAL→実MOVE→通常FULL陰性→耐久RS→新childまで接続した。初回FLOORはPAUSE→RS1/RESUME0、復元17件は層別exact応答と入力/撮影0を確認。C Scene2caseのbegin実費は約0.042/0.052msで元10ms枠内。実機改善・毎拍・実効速度の受入と各再発数は未確認のまま維持する。実物IPAの最終8gateと固定公開は別工程。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-117-DEV-DELIVERY-READER | 2026-11-18 | 完成原本の配布照合が前段・host・Mac source集合で停止 | 私的readerが非同梱rawpatch、Py65のglobal sortを仮定。先読みでもDarwin /var aliasと独立processの同run_idを扱わない2条件を検出。Mac producerの直下8headerとsealed全9headerも混同 | rawpatchはCODE/完全source/build manifest/native sealで閉結合。唯一のproducer順、成分限定4object一対一alias、case/process付き5export一意性、CODE直下8headerからのMac26exact集合へ訂正。全37native/hash/argv/親子/安全検査を保持 | 原本・製品を書き換えず、旧3attemptのledger/logを保持。各最小差分を独立レビュー後、別fresh出力で読取8gate。fixture/compiler/classifierの追加実行0。結果は配布記録へ追記 | 配布前3起動停止＋先読み2仮定。実機再発へ加算しない |

TEST117実物8gateはattempt4で全合格、crossbinding7f6d815c。原本5export/56合成PNG/78記録と現client連続4child/有限1、両正常caseのPARTIAL/FULL ROI・採用・耐久RS列、全1132CODE blob、37native、実iOS C8/Swift5/RSP6/PBX、全9Mach-O/3107禁止markerを照合。IPA18,466,759bytes/SHAa2e77d4b。旧3reader停止と各修正を保持し、追加compile/classifier/fixture/RPC0。Spool247は保持部品、模擬archive claimは実ZIP公開証明へ使わない。実機改善・実効速度・再発数の未確認は維持し、固定公開/匿名全取得を次工程とする。

TEST117固定公開確認: SOURCE59def9eはCODEからdocs3件のみ。全1132blobを照合した公式source.zip10,222,770bytes/SHAb13a8994とIPA/hash表をtest117-build253/Release450069242へpublisher254/run44320653473で公開。3assetを匿名全GET200・全bytes/SHA・CRC・Release digest/tagまで照合した。公開後assetは置換せず、実機改善・速度・同根因の再発数の未確認は維持する。

## TEST118: TEST117実機4不合格の対応（2026-11-24）

8ZIP/4run・96PNG/110記録を全照合。[計画](plans/test118-device-failures.md)。全4件child0停止であり、117の補助検証を改善完了の根拠にしない。下表は確認した機構と実装/検証中の対策で、実機受入未完了。ユーザー観察歩数とnative creditを混同しない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-118-PREINPUT-AUTHORITY | 2026-11-24 | 1周3歩・2周通路でMOVEMENT停止 | 元106/135からACK後はUNKNOWN。確実preinputの108/109・137/138から同後続へは通常unit。旧比較元を固定し、新しい同位置sourceを使わない | 通常閾値を保持し、同MOVE/準備epoch/元全時刻と既予算で独立SAME新authorityへ一度だけ再発行。開始済/UNKNOWN入力は再送しない | 旧assertion Red→新11件・直接関連合格。元時刻cutで旧ID失効/新ID begin1/実ACKとunit、遅れは既再同期。未保存画像/モデル以後の継続は未証明。Mac263で旧queue失効/同epoch/新beginを確認。実機未確認 | 今回2。同症状継続、117未送信静止とは別経路。同根因通算不明 |
| FR-118-POLICY17-PRICE-FRAGMENT | 2026-11-24 | 3周商品が見えるがUNKNOWN | FR109の18ink未満の白断片除外が新policy17へ未継承。余分な第4/5価格と数える | policy17だけ既価格支持を継承。全対象正探索と真正余剰価格の拒否を保持 | 原106の通常完全陰性/Ring数値証明1、旧Red→新4件・関連合格。原107/108の別cap問題は下行。耐久保存/RSは独立C境界で確認、実機未確認 | 今回1。過去対策の適用漏れ、同症状継続。通算未集計 |
| FR-118-FULL-DATA-STICKY | 2026-11-24 | 同3周の未完了jobが後でSCREEN | actualjob3/source107→108の遠方(4,4)FLOOR→DIRTでvalidation9。元private modeは未記録、mode0宣言cutでsticky拒否、既mode2 DATA証明は成立 | pending FULL/current・元worker identity/source/parent・正確な保護/商品/局所床・既DATA pairが保つ時だけDATA-onlyへ降格。MOVE/UP資格を増やさない | 旧assertion Red→新8件合格、実worker開始/陰性耐久RS・UNKNOWN保持・候補優先・局所/保護/期限/sticky反例。直接関連含む30件合格。未保存job1/2の順序を復元したとは扱わない。実機未確認 | 今回1機構を限定cutで確認。実機元mode未記録、同根因数不明 |
| FR-118-FLOOR-CAP-LIGHTING | 2026-11-24 | 同3周107/108の右capだけ不成立 | 全floor/可視支持があっても旧median色比が3.94/5.35%で既3%外。明暗混合に中央値比だけでは対応しない | 旧証明を保持し、同policyだけraw RGB総和比と各画素比中央値の両方が既3%以内の別証明を追加。625px/上下両half/可視/texture/赤gain/価格の全条件を維持 | 旧Red→新6件・関連合格。原106/107/108全て通常完全陰性/Ring数値証明1。平均だけ合う異色混合/厳密3%境界を拒否確認。閾値引上げなし。実機未確認 | 今回2source。実機1run内の症状であり2runと数えない。同根因通算不明 |
| FR-118-UPPER-COMPOSED-REFRESH | 2026-11-24 | 4周上部開扉後ROUTE停止 | 固定147→149の遠方壁露出と遮蔽対角の材質差が同時に起き、既quiet/current DATAが互いに拒否 | 全oldGOLD/ITEM/保護/同choice/元anchorとstrict零のまま2既関係を合成して新DATAへ。元parent・共有DATA2・level内一回性を保持 | 旧同条件のDATA未発行Red→新DATAのGreen、counter再arm/保護/支持欠落の拒否を確認。移動・陰性信用は与えず、候補を優先。実機未確認 | 今回1。旧対策の合成適用漏れ、上部停止は継続。通算不明 |
| FR-118-UPPER-VARIANT-AND-TIME | 2026-11-24 | 同4周が下まで進み3商品を見ない | 既7幅@y3形状外の実5幅@y4。release差約2msの独立画像を捨てると1拍遅れる。HHDD4後row2は3商品が見えても第3下床がHUDでUNKNOWN | V1のHHDD4/元Pを保持。凍結source-end/worker実returnの初回独立画像を限定利用。別計画のV2だけHHDDD5/初回1period配分と独立sync等のclamp、固定route cap/各job短縮を実装。片面policy18は14以上の観測GOLDと全3下床等をRing/Cが独立証明 | 元Pの4歩clockと新5歩componentを分離。新7/旧V1関連3・割当14条件がGreen。初期832,790nsを含む実C費用と最終総worker100ms後417.972ms残。host begin15.387msの不合格も保持し端末10ms保証としない。Mac263でHHDDD全7MOVED/8ACK・通常完全陰性/耐久RS/次child。実機未確認 | 今回1。上部形状・時間・全帯観測位置を分離。過去の同根因通算不明 |

| FR-118-UPPER-BEGIN-COST | 2026-11-24 | 補助Mac257でH2のbegin成功後に確実未送信 | main入場がNB+7.730ms。C begin時の残2.270msに対しbegin/後続guardが2.520ms、実sendがD+249,740ns。同anchor/currentへの通常Motionをobserveとbeginで重複計算 | V2だけC所有の全画像bytes・metadata・episodeが同一ならobserveの直接strict零を再利用。新画像は毎回通常Motion、未証明/V1は旧fallback。元10ms/最終実時計guardは保持 | 旧回数assertion Red6subcase→新8件、上部/V1関連10件合格。原RAW static成分はLinux単発3.277→0.010ms。Mac全begin・iPhone速度は別確認 | 補助Macで今回1。実機上部停止と同根因かは未確認、実機再発数へ加算しない |
| FR-118-UPPER-JOB-FENCE | 2026-11-24 | Mac258でH1後にH2を予約せずUNKNOWN停止 | 正常job2/source68の返却を3.848ms跨ぐ独立画像69が初回限定条件で除外。70では準備cutを過ぎ、一拍遅れで残4歩が固定上限を419.141ms超過 | 実unit後bridge0新jobのV2・既return fence有効時だけ、凍結source-end/owner/level/opening/current prefix/歩数と元worker-returnを結ぶ一回資格。同job再結果/bridge1の再armなし。元parent/窓/予算/通常strict零、旧初回/V1/feature-offを保持 | 原RAW68→69の通常BLOCKED(0,0)、床/保護/全GOLD・potential、UNKNOWN採用を確認。旧Red6条件→新3件・関連21件合格。原時刻metadataと近傍fit約28ms余地はlive完全再現と区別。Mac263の全経路/正常陰性/実RS/次childが合格。実機未確認 | 補助Macで今回1。257のbegin/sendとは別原因。実機同根因数不明 |
| FR-118-UPPER-LAST-SLOT | 2026-11-25 | Mac260でHHDDの4実MOVED後、最後D3を予約せず停止 | D1後の長い撮影で一拍遅れ、D2後94の採用が次拍の準備50ms境界を約4ms過ぎる。既定slotの公開入口が元Pより85.500376ms後。94はworker返却後の新画像でありearly fenceの問題ではない | V2最後D3だけ、最新D2 ACK/通常unit・現在の直接零/床/model・次physical beatを結び、未来の未発行NBを使う限定例外を検証。元P/送信10ms/通常50ms・実Runtime guardは保持し、既発行/NOT_SENT/UNKNOWNを再送しない | 原ledger1778/drop0と原93/94を照合。公開Cの左右2条件で旧意味Red、設計P0なし。新3＋直接関連21の計24件が合格。静的guardと専用negative未実施を区別。Mac263全HHDDD/実RSが合格、iPhone未確認 | 補助Mac260で今回1。259未送信/258画像破棄と別原因。実機同根因数不明 |
| FR-118-UPPER-POSTUNIT-PREP | 2026-11-25 | Mac261でHHDDD実送信後、最後D3の移動確認前に停止 | H2後の独立66が準備50ms境界に約20ms遅れ、未来のNBを使わず一拍待つ。残経路の80ms見通しは元P内でも、最終ACKはPより47.939920ms後。D3限定対策は不適用 | V2の実unit後で同じ予約証明を統合する別設計を実装。過去の実観測offsetを必要性filterに使い、元P/10ms/再送禁止は維持する | 原ledger1655/drop0と全命令を独立照合。前提付き旧Redは左右6条件、新3＋継承3＋関連21の計27件が合格。元66RAWは欠測で全Scene再実証なし。独立差分レビューP0/P1なし。Mac263の全経路/正常陰性/実RS/次childが合格。実機未確認 | 補助Mac261で今回1。50ms境界系列の残る適用位置。実機同根因数不明。TEST141で1（8e4398ed、H1後の静止画像が次の拍のNBを約4ms過ぎ、この対策の適用外で保留。FR-141-UPPER-CADENCE） |

### 補助試験・診断の記録

実機4runの再発数とは別に記録する。製品の期限や判定閾値を、補助試験に合わせて変更しない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-118-MAC-FIXTURE | 2026-11-24 | Mac255/256の3case、257の2caseが不合格、IPA未作成 | 255は0nsへの誤assertと重複画像検証。256はtile単位/capture指定と過大な二件待機。257 DATAは旧UNKNOWNが新観測より20ms先着しpending境界を試せていない。上部257/258は別行の製品境界 | 実費0を保持、検証をdrain後、正しいtile/exact captureを使用。DATAは一件の実C observeを元100ms内で待つ。画像/通常判定/期限は保持 | 各不合格原ZIP/sourceを保持。258でpreinputとDATAが実Runtime合格、DATAは通常陰性/耐久保存/実RS/次childまで確認。iPhone改善とは別 | 補助CI4実行、case不合格数3/3/2/1。実機障害数へ算入しない |
| FR-118-DISPATCH-DIAGNOSTICS | 2026-11-25 | Mac259初回H1、変更なしの一度の再試行でH2が未送信 | 初回はC観測終了がD+125486ns、その後Runtime prebegin拒否。二回目は観測終了D−23.336ms、begin0/CAPTUREでD+165801ns終了。first-only記録が古い別命令だけを残し、H2のtime/準備epoch失効を識別できない | 製品を推測で変える前に、upper限定・有限整数ledgerで各実予約/main/既begin/getter返値を記録。時計加算/追加資格呼出/hotRPCなし、全元条件を保持 | 原不合格2ZIP/原記録を保存。時計二重加算を否定。260で1778行/drop0、HHDD全実begin/MOVEDを確認し最後D3の別停止を特定。259二回目の未保存時刻は確定せず、実機未確認 | 補助Mac259の2試行で各1件。遅延の内訳と同根因通算は未確定。実機件数へ加算しない |
| FR-118-INFLIGHT-ASSERTION | 2026-11-25 | Mac261がinflight誤採用という検査名で失敗 | fixtureがACKと観測済みunitを混同し、唯一の未確認D3 observed0を適格画像集合へ要求。全実source/非零observedは集合内 | 入力sourceは全件適格必須、observedは整数/非負を要求し、非零だけ画像適格性を検査。後段の全歩/陰性/RS条件は保持 | 独立read-only原記録照合。元261は6MOVED/期待7、RS1/期待2で後段FAILを維持。assert1の限定差分はP0/P1なし、後段条件bytes保持。Mac263で全8ACK/7MOVEDと後段陰性/RS/childが合格。製品Redではない | 補助fixture前提1。実機障害数へ加算しない |
| FR-118-DATA-OBSERVER-COST | 2026-11-25 | Mac262 DATAの通常陰性から実RSへ進まない | 入場残86.005msに対しfixture待機/確認65.146ms＋producer→C37.905msで17.046ms超過。判定は正常NEGで、元Dの拒否が正しく働く。個々RPCの内訳は未保存 | native/期限/判定を変更せず、同pending境界の全確認を実C observe内の読取専用PODへ一度コピーし、実費課金後の同pending検査へ置換。実費課金・全assert/元原本を保持 | 原45/46/47 RAW/meta、正常陰性・全時刻と入場残を独立照合。実装/独立差分確認後、Mac263で正常陰性採用D前22.045ms→耐久RS→次child合格。実機原因とは断定しない | 補助Mac今回1。259〜261の同case合格は262の期限余裕を保証しない。実機件数へ加算しない |


TEST118固定配布確認（2026-11-25）: SOURCE7dc68c2はCODEdca8ca3からdocs4件だけ。全1160blob/同native、IPA5be4d1ca・sourceb1d0eccc・SHA表c38e8208の匿名全GET/実tag/GitHub digest/CRCを照合。元4実機不合格/再発数は変更せず、新版iPhoneは未確認。公開後文書だけを保存しassetを置換しない。


## TEST119: TEST118実機4周の再確認（2026-11-25）

9ZIP/4campaign/5run・132PNG/154記録を全照合。実順5fd/a1/893/3f→ef。3fは通常policy17完全陰性→durable→実RS18→新floor221→ef継承が実機で成功。efは別途UNKNOWN停止。成功した同Runtimeの連続化を壊さず、停止を個別に修正する。前回Mac3合格を今回の実機失敗の改善完了にしない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-119-REFINED-PASSAGE-WAIT | 2026-11-25 | 5fdで1LEFT後、次DOWN未開始のまま停止 | 109→110は通常strict零で旧FRESH、110→111もstrict零だが新床露出でDOWNからLEFTへ判断変更。refreshed-source guardが既ROUTE待機より先にSCREEN終了 | 確実未開始/clear/現在strict零の限定条件で旧票を撤回し既元P/W内の無入力ROUTE待機へ。新独立proofと通常model後だけ新routeを予約する | 原109/110/111のSHA/Scene/通常Motion/Decisionを校正。旧109→111 UNKNOWNは変更しない。正式新6件は旧SCREENでassertion Red、修正後＋関連10件Green。独立差分レビューP0/P1なし。元P/W内の無入力waitを確認。実機改善未確認 | 今回1。同じ途中停止でもFR118のACK後比較元とは別段階。同根因通算不明 |
| FR-119-SIDE-SEPARATE-PRICE | 2026-11-25 | 893で3商品が見えても陰性未成立、最後は期限切れ | 中央100価格と同じx列の上方白1pxが結合し高さ20。中央価格が他より7px低い。FR109/118のx別小断片除外は同x縦分離に適用されない | 旧layout3の独立低価格geometryを2看板policy4へ限定継承。白run全数・小run総ink・exact3価格/全商品・rawSceneの独立C再検査を保持。元期限は変更せず閉容器総走査を避ける | 原322/344の通常Ringは旧UNKNOWN/PRICE64。最終元D+1,875nsと正常完走時の不成立を分離。新8件と関連をGreen、旧Ring/Cでassertion Red。唯一lowerのconsumer不一致も新8件目でRed→Green、独立最終P0/P1なし。成功3fの判定packet一致。実機改善未確認 | 今回2source/1run。既価格断片対策の適用範囲外。同根因通算未集計 |
| FR-119-PARTIAL-REMOTE-MATERIAL | 2026-11-25 | a1で開扉後、全商品可視へ進まず停止 | 原233→235は同choice/両corridor/正確ITEM・保護/次FLOOR/strict零だが遠方(7,4)DIRT→STONEを旧quietが拒否 | 既framingの同じ全guard下で空corridorの限定遠方材質関係を許し、商品が見える位置への観測を継続。商品未観測は陰性にしない | 原233→235の通常C cutで拒否10→0。新2件は旧assertion Red→修正後Green、直接関連もGreen。独立差分P0/P1なし。実機改善未確認 | 今回1。既遠方材質対策の適用範囲外。同根因通算不明 |
| FR-119-EARLY-FULL-ENTRY | 2026-11-25 | ef childで商品可視後UNKNOWN停止 | 早期FULL174は元LEFT166に対し通常UNKNOWN、176/177は同元166から通常LEFT unit。既entered refreshはprotected床露出1個を要求し今回0。後続は次床DIRT/新GOLD/遠方材質差もある。実周回のyield有効時には旧current-DATAが実unit確認より先に動く | 現在の床を別行の正の画素証明へ結び、元ACK/元visualD内の実unitを一度だけ反映。protected露出0専用tokenで新DATAを採用し次観測の画像所有元も更新。yield有効時も同じ限定entered確認を旧DATA降格より先に試す。共用DATA2/元親期限/候補優先/送信後token消費を維持 | 新7件は旧Cで15 assertion Red、修正後＋直接旧13件の20件Green。最初の独立差分P0/P1なし。追加yield有効subcaseは旧Cで2件assertion Red→修正後Green、同20件も再確認。増分独立レビューもP0/P1なし。原166/174/176/177限定cutは一回unit/source176/DATA1/queued177、通常判定はUNKNOWNを維持。Mac画像lease確認は別途。178以降や実機改善は未確認 | 今回1child。3f成功後の別停止。旧guard削除の回帰とは未確定 |
| FR-119-TORCH-CURRENT-FLOOR | 2026-11-25 | efの入店後、実際の床がDIRTとなり次観測を拒否 | 松明が床中央/左下の色を変え旧床条件から外れる。既UR/LLや外側帯の証明も今回画素では成立しない | 現在の非重複UL/LRと上帯の旧floor色/texture、下3GOLD、下端の単一で密な有限warm成分を全て要求する別の正のFLOOR証明。旧非床/商品優先と閾値は保持 | 新5件は旧Perception assertion Red→修正後Green、関連11件Green。132PNGの全Scene bytes比較ではef4画像/5セルだけDIRT→FLOOR、他同bytes。独立最終P0/P1なし。校正画像であり未知端末精度/実機改善は未確認 | 今回4画像/1child。同根因通算不明。既床対策の回帰とは未確定 |
| FR-119-CI-PRIVATE-FIXTURE | 2026-11-25 | CI265の床回帰が画像不足で停止しMacへ進まない | 選択した旧known-floor試験はGit外のTEST043全画像を要求。手元には有るが公開CIには無く、単独methodでも先行画像検証で失敗 | 旧test/assert全bytesを保持し、CIの普通床1件だけ既公開floor_quantization試験へ選択変更。22色境界とflat/HUD/gold優先を通常Cと独立Pillowで確認。native4/37seal/130件は保持 | 元CI265ログ/原ZIPのGHdigest・CRCを保持。旧known-imageは同Cのlocal130でPASS、新選択1件は存在しないprivate根とsealed源でGreen。CIは新CODEで改めて実施。製品Red/実機改善とは扱わない | CI今回1。実機再発数へ加算しない |
| FR-119-DELIVERY-TEE-INVENTORY | 2026-11-25 | 配布前の読取attempt1がruntimeのファイル一覧で停止 | checkerの25本だけを列挙し、同CODE workflowがteeで保存するruntime-command.txtを未登録 | 閉じた一覧へ必須26本目を追加し、同CODEのtee/pipefailとfrozen checker最終printへ原78Bをexact結合。任意extra無視や既assert緩和はしない | 原attempt1/source/8入力/ledgerを保持。独立増分P0/P1なし。同じ原8入力・IPA・CIの新attemptで6項目が合格。分類/compile/製品試験は再実行せず | 読取consumer今回1。実機の再発数へ加算しない |

TEST119配布前確認: CODE617fc248・CI266でhost130/実Py3953/Mac1case・2subrun/IPAが合格。実compiler・全source・9MachO等の6照合も合格。IPA2fa20bf2、37native中4変更/33保持。固定公開後の匿名3取得は別途確認する。実機の改善/速度/未知精度は未確認、各行の再発数は据え置く。

TEST119公開後確認: SOURCEd8aa39e（CODE617fc248からdocs4件のみ）/公式1181blob/同native、固定IPA・完全source・SHA表の匿名全GET/全SHA/GH digest/CRC/実tagが一致。IPA2fa20bf2・sourcea546316e・SHA表1f6e83cc。公開job267は再ビルドせずbuild266を保存。各実機再発数と改善未確認の記録は変更せず、公開後文書だけを追記した。

## TEST120: TEST119の成功3件を保持して停止4件を修正（2026-11-25）

11ZIP/7run/4campaign・170PNG/203記録を全照合。[計画](plans/test120-device-failures.md)。実順723、1a358→ca2、6423→c41、aa8→2d1。成功3rootは全て正常完全陰性→C採用→耐久保存→実RS→新floor→同Runtime childを確認した。特にaa8のpolicy4/layout3は119の価格修正が実機で効いた例で、同原画は263でUNKNOWN、119で完全陰性。末尾resetのnullを失敗と扱わない。停止は別原因として下表に記録する。実装・補助検証を実機改善完了へ数えない。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-120-WAIT-ROUTE-OBSERVATION | 2026-11-25 | 723で3歩後、通路の待機中にSCREEN | 元323→330はUNKNOWNのまま、直前に採用した329→330は通常strict零。同じDOWNでもvantage targetが変わりsame_choiceが元P/W内で拒否 | 旧UNKNOWNを信用せず、直前の採用済みproofと現在の直接零から一度だけDATA観測へ引継ぐ。元P/W・owner・予算を保持し、次の独立proofと通常fitの後だけ未来の新IDを発行 | 原323/329/330と実時刻を校正。旧119公開Cで期待DATAに対しSCREENのassertion Redを確認、新9件と関連22件が最終CでGreen、独立combined差分P0/P1なし。原本に無い未来経路は未証明 | 今回1。119のlive票側対策が既待機側を覆わない別段階。同根因通算不明 |
| FR-120-GOLD-VANTAGE-OBSERVATION | 2026-11-25 | ca2 childでLEFT1歩後にSCREEN | 原67→69の通常零と同GOLDは成立。旧UP経路のFLOOR→DIRT等を伴う新LEFT判断が既開口/壁露出条件外 | 確実未開始の旧UPを撤回し、現在の正床・同GOLD/保護・直接零から限定route観測へ。元P/Wと一回性を保持、独立proof後に未来の新IDだけ許可 | exact263/119の公開C cutで同一停止。旧119正式assertion Redを確認、実装/関連検証中。実機の個別C入場時刻は未記録 | 今回1。旧新回帰ではなく既条件の適用範囲外。同根因通算不明 |
| FR-120-NEARER-DOOR-REFRESH | 2026-11-25 | c41 childが6歩後の通路でSCREEN | 原122→123は通常strict零。床1セル先の後に新DOORとbracket GOLDが露出し、遠方DIRT→FLOORも併発。既条件は床2セル先/旧DIRT扉を要求 | 元全GOLD・局所床・保護・実方向・固定期限を要求する別の閉じたbracket証明。既FRESH資格と同physical beat/epochを使い、扉開けや移動creditを捏造しない | 原Scene/Motion/Navの旧新同値、旧119正式assertion Redを確認。最小実装/関連検証中。未保存71/79/80画像を補完しない | 今回1。既遠い扉の証明と距離/材質が異なる。同根因通算不明 |
| FR-120-PARTIAL-BEGIN-PROOF | 2026-11-25 | 2d1 childが開扉後、2商品だけ見えて停止 | PARTIAL/UNKNOWNは正しい。LEFT22はC予約/begin承認後、実送信guardが元Dを50,136ns超過。同じ画像pairの通常Motionをobserve後beginで再計算。記録の7.466542msはCだけでなくRuntime guard全区間 | 予約後の独立observeが得た直接零を、C所有の全Scene bytes/metadata/全command/epoch/ownerへ固定し同一時だけ再利用。missは通常再計算、元10ms/DとRuntime最終guardを保持 | exact旧119で新6件のうち4 assertion Red→最小cacheで6件/直接旧13件Green、独立owned差分P0/P1なし。Linuxの原pair中央値4.447→0.030msは診断に限定し、Cbegin↔Runtimeだけ別Mac境界で確認する。未観測3商品を陰性にしない | 今回1。重複費用の存在は確認、実機の費用内訳と新版改善は未確認 |
| FR-120-UPPER-LEFT-CANDIDATE | 2026-11-25 | aa8 capture62で赤丸の左上通路を見逃す | 旧263/119のScene全bytes同一。既左上fringeは外cap FLOORを要求するが原画はDIRT、外側はUNKNOWN。候補mask0 | 全屋根/左壁/正内床を要求する別witnessをmask0時だけ既bit5へ追加。木扉DIRT/外側UNKNOWNと既chooserを保持し、観測床だけの再観測へ | 新6件は旧119で5 assertion Red→新Green、直接旧39含む45件Green。170原画でScene変化/書換え0、旧nonzero2件保持、capture62だけ0→32。独立最終diff P0/P1なし | 今回1。ユーザー訂正は左上。右下案は撤回、方向/bit/APIの拡張なし |

新120のcap/namespaceは旧118/119・初回RS/同root回復/連続周回を保持。独立レビューでコメント内タグの誤認を検出し、新120だけblock-commentを拒否する最小修正で閉鎖した（既6method内の6反例assertion Red→Green、旧metadata11件も保持）。これは配布識別の補助不具合であり実機停止の原因件数へ加算しない。新IPA/実Mac/公開配布とiPhone受入はまだこれから。

| FR-120-DEV-ROUTE-VISUAL-PARENT | 2026-11-25 | 配布前レビューで新routeの入力後に元P後のunitをcreditし得る | publication/beginだけP/Wをclipし、private route消費後のvisual/scheduleは新source+3秒まで残る | 新route active時だけreserve wait_horizonとprepare_recovery_slot horizonへ元Pを継承する2行修正 | 元be35の12 assertion Red→最終cf471の新9件/関連22件Green。8境界subcaseでP-1/Pの正常unitとP後/commit-only P+1拒否を確認、独立最終P0/P1なし。旧attempt1保持 | 配布前1。実機の再発数へ加算しない |

TEST120配布前確認: CODE723c1c6・CI268で公式host122/実Py3964/Mac1case2subrun/実IPAが合格。原3ZIPのGHdigest/CRC、全CODE1201blob、37nativeの3変更34保持、実compilerと全9MachO等6項目はattempt1で合格。IPA45fab1d1。実機改善/速度の受入と各実機再発数は据え置き、固定公開/公式SOURCE/匿名取得は別途確認する。

| FR-120-DEV-DELIVERY-DIGEST | 2026-11-25 | reader source reviewで原GH digest欠損を拒否しない不足 | 継承118 gateはdigestが存在する場合だけ比較 | 新120だけ3原ZIPのname/ID一意・exact digestを必須にしてから元CI gate全assertへ委譲 | 私有旧source保持。純関数1accept/18reject、独立最終P0/P1なし。actual6gateで全原GHdigest照合成功 | 配布前source不足1。実機の再発数へ加算しない |

TEST120公開後確認: SOURCEa540008（CODE723c1c6からdocs4件のみ）/公式1201blob/同native、固定3assetの匿名GET200/全bytes/SHA/GHdigest/size/ZIP CRC/実tagが一致。IPA45fab1d1・source db18a0f1・SHA表6e313491。公開job269/run45553051523はbuild268を保存するだけで再ビルドしていない。固定assetは置換せず文書のみ追記し、実機改善/速度と再発数の未確認を維持する。

## TEST121: TEST120実機3root/1childの再確認（2026-11-25）

7ZIP/4run/3campaign・99PNG/117記録を全照合、提出欠損なし。[計画](plans/test121-device-failures.md)。実順3a4a→5572→a084 child→18c0。5572の正常policy17/layout1完全陰性→C採用→durable→実RS24→新floor306→同Runtime childの実歩行まで成功。120新route/cacheのhitは非公開のため因果・速度改善を先取りしない。以下は確認した原因と対策計画で、実機改善未確認。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-121-CLOSED-DOOR-PALETTE | 2026-11-25 | 3a4aが6歩後の扉前でSCREEN | 同LEFT/同閉DOOR/直接通常零だが、behind対角DIRT→STONEをquietが拒否し、同時の遠方DIRT→FLOORをmonotoneも拒否。実停止は元Dより101ms以上前 | 未開始closedDOOR同票のnear正blocking差ちょうど1だけを旧far規則と合成し、元ID/source/NBD/epoch/予算を保持 | exact旧120で主assert8失敗→新6＋直接旧14の固定20件Green。原cutはquiet0→1、成功5572のUNKNOWN gate-refitは保持。owned2body以外全C同bytes、独立最終P0/P1なし。実機改善未確認 | 今回1。既閉扉quietの適用範囲外、120新route回帰ではない。通算不明 |
| FR-121-SPLIT-BOARD-AND-CAP | 2026-11-25 | a084で3商品が見えてもUNKNOWN/RSなし | 同じ右看板が文字で2成分に分裂しEXTRA_BOARD。groupしたcutにも左cap upper Floor証明の独立拒否が残る | 全3成分を2物理看板へ結ぶpolicy20と、元floor/色度閾値を保持するUL/LR別床支持。真正余剰・全alias対象探索・元partial tailを保持、独立C検査 | 原215は通常NEG20/partial5・Ring証明/独立own-anchor C各1。新7件は旧120で9assert Red→cache有無各Green、関連16Green。実機改善未確認。FR105/109/118の適用漏れとして確認 | 今回1。商品可視停止の同症状継続、分裂＋床支持の同根因通算未集計 |
| FR-121-SINGLE-BOARD-AUTH | 2026-11-25 | 18c0で3商品が見えてもUNKNOWN/RSなし | 単一SIGN/Scene7GOLD/3ITEM/両cap/全掃引は成立するが、元merchant2画素例とSHOP glyphの認証が描画差で不成立、ROWS0 | 元4文字形/閾値と同じSIGN成分背景の相対明暗を結ぶpolicy19。実sign数値を保存しmerchantは0、全商品登録やUNKNOWN緩和なし | 原125は通常NEG19/partial3・Ring証明/独立own-anchor C各1。旧119/120の元packet同値、看板30行は原因外。新7/関連16と実3.9数値保存が合格、実機改善未確認 | 今回1。FR096/103/117系列の未対応条件が継続、同根因通算未集計 |
| FR-121-SPLIT-ROOF-FLOOR-MOUTH | 2026-11-25 | a084 capture1の左上候補を見送り | FLOOR口/UNKNOWN inboard/屋根3黒gapで、120全屋根cap形と別。旧119/120 mask0、同原時刻C cutもPAUSE予約 | 旧mask集合優先、0時だけ既bit5へ独立witness。観測済み3床で再観測し、不達口/未知床を保つ | 旧Navの新8件で10assert Red→新8＋旧9の17件Green。269原画はScene不変・旧nonzero5全保持、差はcapture1だけ0→32。原frame Cも候補保持/SYNCへ変化、旧chooser全bytes保持。独立最終P0/P1なし、実機到達未確認 | 今回1。前回cap成立後の退行ではなく別shape。上左系列通算不明 |

両FULL UNKNOWNは元Dより約53/82ms前に正常採用され、PAUSE ACK→durable→GOODS1へ進む。時間切れとして修正しない。ControllerのFULL追加観測MOVEは原ACK observed214/124とjob source215/125の不一致で資格外、実private mode/残DATAは未収録のため補完しない。まずproducerの正しい全被覆→独立C採用を確認する。


TEST121配布前確認（2026-11-25）: CODE4574786・CI270/run45566129079、host88/実Py39 75/実IPAが合格。元3artifact必須GHdigest、全1215CODE blob、37nativeの5変更32保持、実compiler/profile/全9MachO等のread-only5項目がattempt1合格。IPA671bb82f。新Mac0、旧成功5packetは同値。実機改善/速度と再発数は未確認、固定公開/公式SOURCE/匿名全取得は別途確認する。


TEST121公開後確認（2026-11-25）: SOURCEd2fae5c（CODE4574786から文書4件だけ）/公式全1215blob・同nativeを照合。固定3assetの匿名全GET200、原本全bytes/SHA/GitHub digest/size、両ZIP CRC、実tag SOURCEを確認した。IPA18,493,552B/SHA671bb82f1d14c732e668b7ecd7a7876e381cae0aa2af4d59551bec80cd620d97、source10,623,801B/SHA4deec35fecdf562b630da4fcfe18bd07c273ab8aefc214b919d51ad59f07ea7d、SHA表c9e9f422d73b30cdcfa2768c23eedf9459e50d47fafdc6d2b6d49d231f8288a5。公開271/run45569222642は検証済みbuild270を再ビルドせず保存した。公開後は文書のみを更新し、固定asset/実tagは置換しない。実機改善・速度と元再発数は未確認のまま。

## TEST122: TEST121実機4rootの原因分離（2026-11-26）

[計画](plans/test122-device-failures.md)。8ZIP/4root/96PNG/111記録を全照合。実順fbbd/de9f/ca23/7a9d、初回RS4/4・実MOVED4/4・開扉3/4・全商品可視2/4・商品後RS0/2。正常UNKNOWN採用3件と後続status上書きを区別する。以下の限定実装・単体/直接関連はGreen。配布と実機改善を先取りしない。

| ID | 修正日 | 実機事象 | 確認した原因 | 対策 | 改善確認方法・現在の範囲 | 同原因再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-122-SINGLETON-DEPENDENCY | 2026-11-26 | fbbdで商店への通路、UP既知ACK後停止 | 8比較の通常UNKNOWN。原153の唯一側方露出/強いdependency画素支持が、旧world支持不足/全旧STONE保持条件で採用されない | 唯一singleton/遠方STONE限定に全72代替排除と独立axis絶対支持を組み合わせる別unit証明。元visual/8枠/一度信用を保持 | 原134→153/早い140..151と元時計を校正し、新10＋関連34Green。旧scheduleは復活させず通常回復へ。実機改善未確認 | 今回1。FR096/108/113の同系列、同根因通算不明 |
| FR-122-PRICE-INDEPENDENT-OFFER | 2026-11-26 | de9fで全3商品可視でもRSなし | 原124の正常PRICE64 UNKNOWNを元D前56.067msに採用。single policy7へ既低価格helperが未継承 | 価格を必須にしない独立21/4。全3商品/halo/床/囲い/merchant/cap/全alias対象探索を正に証明し独立C検査 | 原124正常NEG21/4/Ring証明/own-anchor C各1、新4＋関連15Green。旧5全packet/19・20/元期限を保持。実機改善未確認 | 今回1。FR119価格対策の適用漏れ、同症状継続・通算不明 |
| FR-122-UPPER-MATERIAL | 2026-11-26 | ca23の上部入口で開扉後下行せず | V2/同商品/正床/直接静止零でも、歩行外4材質差を全tiles一致が拒否。最後の実commit>Pは正しい拒否 | 初回H1前だけ、全ITEM/保護/旧GOLD/DOORと両歩行crossを保持したV2静止材質関係。旧完全一致/後続bridge/元Pを保持 | 原339/340/402..407のguardを校正し、新9＋関連24Green。末尾からの5歩予算成立は主張せず、早い公開earned V2モデルを区別。未出力history/未来商品画像を補わない。実機改善未確認 | 今回1。FR118上部入口の別静止境界、同根因通算不明 |
| FR-122-FULL-HALO-DATA | 2026-11-26 | 7a9dで商品可視でも新DATA判定へ進まず停止 | 原234はcap89.28%でUNKNOWNが正しい。次235/236は既完全NEGだが保護halo1セルUNKNOWN→DIRTを旧pairが拒否 | 同ITEM/mask/GOLD/DOOR/歩行cross/直接零の1halo露出に限り別DATA資格。旧MOVEを救わず新immutable mode2へ | 原234 UNKNOWN・235/236旧NEGを保持。新8＋関連15Greenで公開未発行framing→新DATA→通常producer/独立C/保存RSと共有DATA2/一回/元Pを確認。Runtime実drain再実行0、境界sourceは保持。実機改善未確認 | 今回1。FR110/114の現在DATAの別適用外、同根因通算不明 |

TEST122配布前確認（2026-11-26）: CODEf5143e3・CI272/run45763652619、host102/実Py3986/実IPAが合格。元3artifact必須GHdigest、全1231CODE blob、37nativeの5変更32保持、実compiler/profile3/全9MachO等のread-only5項目がattempt1合格（receipt SHA8b974960）。IPA18,500,451B/SHAa9affa880979b1abd05686c907f489c8ac355a89eb91ad829e2c833cd02efa96。新Mac0、旧5成功全6112bytes同値。実機改善/毎拍・速度と再発数は未確認、固定公開/公式SOURCE/匿名全取得は公開工程で確認する。


TEST122公開後確認（2026-11-26）: SOURCE6dfe3f7（CODEf5143e3から文書4件のみ）、公式全1231Git blob/全bytes/CRC/同nativeを照合。固定3assetを匿名全GET200し、原本全bytes/SHA/GitHub digest/size、両ZIP CRC、実tag SOURCEを確認した。IPA18,500,451B/SHAa9affa880979b1abd05686c907f489c8ac355a89eb91ad829e2c833cd02efa96、source10,702,007B/SHA26443b772b3d6634882a919a18c014d1c3039e3f634d151ec4ba6bf57d4f4cbc、SHA表156B/SHAcccca710b0f2a6eed1a77b3eb46145485ec4b7171f22eeddc0d3185d2758e6d8。公開273/run45765891436は元build272を再ビルドせず固定保存した。公開後は文書だけを更新し、asset/実tagは置換しない。実機改善/毎拍・速度と再発数は新返却まで未確認。

## TEST123: TEST122の実RS成功と4停止（2026-11-26）

[計画](plans/test123-device-failures.md)。9ZIP/4campaign/5run/120PNG/143記録を全照合、不足0。実初回RS4/4・実unit/開扉5/5・全商品可視4/5・商品後実RS1/4。66c8/source148の旧policy15→C採用/保存→実RS15 knownACK→新floor→child開始は実成功として保持する。新21成功hit0、他新対策のprivate途中hit不明を通しの不使用と同一視しない。以下は今回の原因/実装中の確認で、実機改善済みではない。

| ID | 修正日 | 実機事象 | 確認した原因 | 対策案 | 改善確認方法・現在の範囲 | 同原因再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-123-TWO-SIGN-HUD-ALIAS | 2026-11-26 | f5a3で全3商品可視でもRSせず | 原235は正常BOARD/ROWS258 UNKNOWNをD内採用。実fullfaceは非HUDだが探索ROIだけ1px HUD重複、同2看板の縦6px aliasを別行とする | 実face/観測3商品帯の正のcanonicalと、2bboxから復元する全seed/alias画像探索を別証明にする | 原235の新正常22/5 NEGと独立Ring/C検査を確認。原234の既NEG9は別sourceとして保持。exact旧122 Red→新Green、全alias集合の独立証明を補強。性能/最終差分・実機改善は確認中 | 今回1。同症状継続、旧15/21等とは別形。同根因通算不明 |
| FR-123-VERTICAL-CAP | 2026-11-26 | b6cbで全3商品可視でもRSせず | 原106は正常ENDCAP16 UNKNOWN。右full/lower Floor成立、upper材質と旧別証明が不成立 | 同25x25を固定左右12x25/13x25で全被覆する別証明。全元threshold・数値stats/area/count和・独立C検査を保持 | 原106の新正常22/5・marker3 NEGと独立Ring/Cを確認。原両patchは元floor/90%/bright成立、105/108の既NEG4を106へ流用しない。実3.9の数値往復を確認。実機改善未確認 | 今回1。FR121別床支持の別partition、同根因通算不明 |
| FR-123-TWO-SIGN-ROW-ALIAS | 2026-11-26 | 4a98で全商品可視でもRSせず | 原169は正常ROWS256 UNKNOWN。同physical列のleft301/302を2行と数える | 2実看板bboxの全seed/同world格子/原全rowと両外partialをexact対応し、対象/name/tailを落とさない | 原169の新正常22/5 NEGと独立Ring/Cを確認。原168/169同条件。全alias削除・追加・重複・順変更/両外tailを拒否。性能/最終差分・実機改善は確認中 | 今回1。同症状継続、同根因通算不明 |
| FR-123-TOP-PROJECTION-RAIL | 2026-11-26 | 636eで開扉後、全商品未視のまま停止 | 正常safe UNKNOWN採用後、上端ITEM投影＋UPnext対角の旧GOLD rail穴1セル露出を旧関係が拒否。原121で元P残2.539秒 | 旧MOVEを救わずPARTIALの新immutable DATA、一用/共有DATA2と旧Pを保持。旧model/slotは撤回し既HUD履歴だけ保持して新current/newfitへ | 原119→121正常直接零/同UP/次床、旧121/122同拒否10を校正。最終同fixtureはexact旧122で19assertion failure/errors0→新11/旧25Green。原phaseにworker100ms/currentage31msを加えた通常次unitは元P内1.575秒残。未来実機画像/私的履歴は補わず実機改善未確認 | 今回1。FR106/107投影/材質の合成系列の別境界、同根因通算不明 |


TEST123配布前確認（2026-11-26）: CODE578a9ef・CI274/run45833855464でhost83/実Py3997/実IPA合格。元3artifactの必須GHdigest/全bytes/CRC、CODE全1243blob、37nativeの4変更33保持、実compiler/profile3/全9MachOのread-only五項目がattempt1合格（verification SHAe4bac2b7）。IPA18,508,986B/SHA30a48a1d019f472d49d5450e84431d0d4bdc17e1c6a777ae241f1b29c83863f9。商品exact旧122の3原Red/公開新8の11意味assertion Red→新Green、metadata6/overflow3の意味Red→Green、control最終11/旧25Green、selector14は旧122で11意味Red→現14Green。独立combined差分P0/P1/P2残0（SHA83f659a1）。原成功66c8/旧5/19・20/21/PARTIALの全6112Bを保持。新22だけmembership最適化し、Linux元D校正b6は2/3対旧1/3・中央値約2.16ms改善だがall_within=false。元期限は延ばさず、全期限安定達成・実機改善・速度と再発数は未確認のまま。固定公開/公式SOURCE/匿名取得は次工程。


TEST123公開後確認（2026-11-26）: SOURCE8c85a8a（CODE578a9efから文書4件のみ）・公式全1243Git blob/同nativeを照合。固定IPA・完全source・SHA表の匿名全GET200/全bytes/SHA/GitHub digest/size、両ZIP CRC、実tag SOURCEを確認した。IPA30a48a1d・source19bf9dea・SHA表1c5142d4、public receipt2c7f592e。公開275/run45836807840は検証済みbuild274を再ビルドせずrelease459504666/test123-build274へ保存した。公開後は文書のみを更新し、固定asset/実tagを置換しない。実機改善/毎拍・速度と元再発数は新返却まで未確認。


## TEST124: TEST123実機5rootの停止と対象見逃し（2026-11-27）

[計画](plans/test124-device-failures.md)。10ZIP/5run/5campaign/120stable PNG/138記録を全照合、不足0。初回RS要求/knownACK5/5・開扉4/5、native FULL1/5と人の3商品icon可視2/5を区別する。対象はroot3で実在したが正常候補検出0。root5の対象外全商品可視後RS0。正常jobs3件は元D内にUNKNOWN採用、root1/4はjob0で別制御境界である。新124の実機改善は未確認。

| ID | 修正日 | 原事象/確定した境界 | 対策/確認の範囲 | 同原因再発数 |
| --- | --- | --- | --- | --- |
| FR-124-PARTIAL-POSITIVE-SEED | 2026-11-27 | aa0d/source196の実のろいのゆびわを見逃す。看板0でrow/partial0、正常UNKNOWNをD前約88ms採用。看板のHUD/上端clipでkernelに到達しない | 観測ITEM由来の有限safe全poseを元kernelで候補だけ探索する別資格。原196意味Red1＋公開9methodの6意味Red/errors0→新9/関連5Green。原対象を候補.8324へ、他24packet全bytesを保持。PAUSE/ACK/保存・MOVE/RS0、独立review残0。実機未確認 | 今回1。正常同原packetは旧122/123同値の既適用不足、通算不明 |
| FR-124-OPENED-GOLD-QUIET | 2026-11-27 | d7a4の開扉後、同未送信LEFTで遠方単一DIRT→GOLDがrun8更新枠のBUDGET5。直前採用GOLD消失も保持が必要 | 正に支持されたremote GOLDだけを同ID/元時計のquietへ。公開run8/実unit/開扉をearnedした意味Red2/errors0後、新8Green。全GOLD保持caller fence・旧12helper bytesと直接関連13Green・独立review残0。旧072の2method/7assertは旧123でも同じ失敗を保持し非選択。実機未確認 | 今回1。同症状継続、先行8全てを不要と断定せず、同根因通算不明 |
| FR-124-REFINED-CURRENT-DATA | 2026-11-27 | ea66で初LEFT実unit後、anchor78→81 UNKNOWN、current80→81通常零/同LEFT。既待機は別方向専用でSCREEN | 旧UNKNOWN/旧票を救わず、退役後の独立A/Bと新fitから別DATAの新IDだけへ。元schedule/P/W/一用を保持。公開earned意味Red後、新14/関連16Green。退役actualtick後の二proof/新fit、別GOLD anchorから通常FLOOR/DOOR/DIRT復帰を検証し独立P1閉鎖。旧076同2assert失敗は保持、実機未確認 | 今回1。FR115/119の同方向＋混在palette境界、通算不明。TEST141で1（370077dc、ラベル不変の照明の揺らぎだけで材質の条件が不成立。FR-141-REFINED-LIGHTING） |
| FR-124-UPPER-AFTER-ENTRY | 2026-11-27 | b48eの上部入口、最終278は7ITEM/元V2不成立/最後ACKはMOVEDで既admit適用外 | 新実看板による2potential増加。hold ancestryから既V2履歴をコード上絞り、公開H1earned意味Red後に旧5＋新2/全保護・元Pを保持してLEFT残1→DOWN3の新12/関連15Green。原D3未観測は解決まで不可、独立review残0。通常画素とcontrol経路は別証明、実機未確認 | 今回1。同症状継続、元job1原因は未確定、同根因通算不明 |
| FR-124-FULL-SHADOW-CAP | 2026-11-27 | 6fa4/source188は3商品可視だが右cap black73.76%でUNKNOWNが正しい。ACK16は通常UNKNOWN、商品後view実入力0 | 原188NEGや閾値緩和は不可。旧full_admitの未発行arm、または同guardに資格のある未armの一回だけをDATAへ所有移送。公開A意味Red後、元P/spent/DATA2維持と新current直接二零/新fitから新9/関連7/旧setup1Green。新unit→通常NEG/C/保存RSのモデルを確認、独立review残0。private spent/mode原値は補完せず実機未確認 | 今回1。FR123verticalとは別の未観測、同根因通算不明 |


TEST124配布前確認（2026-11-27）: CODE2077895・実CI276/run45860793228でhost137/実Py39108/実IPA合格。新52＋直接旧57を含み、元3artifact GHdigest/全bytes/CRC、全1261CODE blob・37nativeの3変更34保持、実compiler/profile3/全9MachOの五項目がattempt1合格（verification f7698b0b）。IPA18,520,248B/SHA35fcfe28f500c929f37a01216395ffb3f21e5368e59a9e8c33b6329880fef3ea。原対象は候補へ、他24packetを全bytes保持。初回RS/連続周回・候補優先・元P/D/W/予算を維持。実機改善/速度/再発数は未受入、公式SOURCE/固定公開/匿名取得は次工程。


TEST124公開後確認（2026-11-27）: SOURCEfbbaf4c（CODE2077895から文書4件のみ）・公式全1261Git blob/同nativeを照合。固定IPA/完全source/SHA表を匿名全GET200し、原本全bytes/SHA/GitHub digest/size・両ZIP CRC・実tag SOURCEを確認（public receipt7d9ecc3a）。IPA18,520,248B/SHA35fcfe28、source10,881,837B/SHA921d1c4a、SHA表156B/SHA1e797933。公開277/run45863674713は元build276を再ビルドせずrelease459690227/test124-build276へ保存。公開後は文書のみを更新し、asset/実tagは置換しない。実機改善/速度/元再発数は新返却まで未受入。


## TEST125: TEST124実機の継続3停止と実RS成功（2026-11-27）

[計画](plans/test125-device-failures.md)。7ZIP/3campaign/4run・96PNG/115記録を全照合、不足0。95stable＋元inflight1を分け、9043/source156 normal19完全NEG→保存→実RS17→新floor178→child5296の成功を保持する。残3runは通常UNKNOWNをD内採用後に停止。前回124の限定条件/模擬成功だけで別入口の継続を覆えていなかった。

| ID | 修正日 | 原事象/確定した境界 | 対策/確認の範囲 | 同原因再発数 |
| --- | --- | --- | --- | --- |
| FR-125-PARTIAL-REMOTE-FLOOR | 2026-11-27 | d301の空PARTIAL UP framing、原122→124は通常直接零/同UP/保護・金壁・次FLOOR不変。遠方UNKNOWN→FLOORだけがstatic ROUTE10 | 元source/候補範囲を保持する共有材質関係。exact124の意味Red後、新規/直接関連66Green。原画像predicateはstatic10→0、元context不変 | 今回1。FR109遠方材質系列のUP適用漏れ継続。通算不明、実機改善未受入 |
| FR-125-PARTIAL-GOLD-CONTRACTION | 2026-11-27 | 8831の上端重複ITEM10→5で旧ITEM内の支持GOLDをtop-aliasがROUTE10。通常直接零・同UP、下段5ITEM/全旧GOLD保持 | 旧大potentialを保持する投影縮退を共有判定へ。追加DATA/枠残推測なし。意味Red後、上記66Green。原画像predicate10→0、元context/Scene不変（dffbec61） | 今回1。同症状継続、旧TOP/rail系列の別役割境界。通算不明 |
| FR-125-UPPER-WEAK-PROBE | 2026-11-27 | child5296原131は通常UNKNOWN safe1/4partial。弱maxのbox下端382がHUD380を越え、upper_slotが拒否 | 弱探索位置と正の存在/陰性証拠を分離したUNKNOWN観測専用契約。意味Red後、新6/直接24Green。global HUD/NEG・通常packetは不変 | 今回1。同症状継続、旧ROI/上部入口修正では未網羅。通算不明 |
| FR-125-UPPER-POSTUNIT-PALETTE | 2026-11-27 | 同childのH1後129→130/131は同ITEM/保護/金壁/次LEFT・通常直接零だが、遠方の既知F/D/S三セルで旧pre-H1限定relationから外れ再判定へ。実unit/sourceとの結合も失う | 元unit/owner/job/sourceと旧Pを保持した既知材質だけの共有静止関係。UNKNOWN・近傍・商品変更を除外。固定d3bの意味Red後、新8＋弱probe6＋直接24=38Green、begin/正常H2/DOWNと宣言FULLを確認 | 今回1。同childの停止前段、追加の適用漏れ。通算不明、実機の次拍/全商品到達は未受入 |


TEST125配布前確認（2026-11-27）: CODEc18db303・実CI278/run45921464109でhost132/実CPython3.9.25の119/実IPAが合格。新native24/直接旧80を含む元16groupが失敗/skip0。元3artifact GHdigest/全bytes/CRC・全1275CODE blob・37nativeの2変更35保持・実compiler/profile3/全9MachOを五項目attempt1照合（d627fe80）。IPA18,521,182B/SHA97a7c05463c44416a03742535136fc0111cd66c99b7c8f6c3733ca97e2261ddf。成功policy19と実RSを保持、元P/予算・未確認≠NEG・候補優先・UNKNOWN無再送を維持。新実機改善/速度・再発数は未受入。公式SOURCE/固定公開の匿名全取得は次工程。


TEST125固定公開確認（2026-11-27）: 公式SOURCE `cb59218c6d0e39565b23bef168bcea407f962751` はCODEc18db303から文書4件だけ。全1275Git blob/全bytes/CRC/同nativeを照合。source.zipは10,944,917B/SHA `18fe3b9f65b1e6ef30004610eec3a535c07e1063d62df736d5a885e9d2868450`。公開279/run45923051755は元build278のartifact15165181499を再ビルドせずrelease460063102/test125-build278へ保存した。固定IPA/完全source/SHA表を匿名全GET200し、原本全bytes/SHA/GitHub digest/size、両ZIP CRC、実tag SOURCEを確認（public receipt SHA `b4b0bb6a96eb08c0fc85896296eab5d4f43625d38dd4105285fbffd0fe1da26f`）。IPA18,521,182B/SHA97a7c054、SHA表156B/SHA27172b7a。公開後は文書だけを更新し、asset/実tagは置換しない。新実機の商品到達/実RS/速度・再発数は次の返却まで未受入。


## TEST125起動準備修正1（2026-11-28）

[計画](plans/test125-startup-preparation.md)・[検証](reviews/test125-startup-preparation.md)。実診断は認証済みHTTP200、通知pending→authorized、3回ともscan pending。未完了scanの件数0は未回収なしの証明ではない。scanの長期停止・外出先Wi-Fi原因・別時点のserver停止はこの資料では未確定。

| ID | 修正日 | 事象/原因 | 対策/改善確認方法 | 同原因再発数 |
| --- | --- | --- | --- | --- |
| FR-125-STARTUP-SCAN-PENDING | 2026-11-28 | 保存scan完了前の単回prepare ready=falseを通知権限エラーへ一律変換し終了 | TEST125連続clientだけ元8秒開始資格内で同probe/False照会を待機。sole POST guardも同期限、late readyは開始0。scan/通知pending・明示失敗を区別。意味Red後、新14＋直接19の33件/実Py3.9.25、独立レビュー1回と指摘閉鎖PASS。次実機で準備→商品→実RSを確認する | 今回の診断1件。旧画像ではscan状態不明のため通算不明、修正後実機未確認 |

client CODE `c55192eca75561dcbbbd79db67d155b8b3bc9244`。明示失敗のdeadline境界P2は新Red後に訂正。native/旧assert・旧116〜124/Finite125・UNKNOWN無再送/旧回収は保持。新IPA/全Runtime CIは不要として未実施、実IPA278を使う。scanのpeer読込/画像hashは負荷候補にとどめ、未計測の最適化は混ぜない。固定sourceと同native/匿名全取得は公開工程で追記する。


起動準備修正1の固定公開確認（2026-11-28）: client CODE `c55192eca75561dcbbbd79db67d155b8b3bc9244` → 公式SOURCE `48cc1be74ccac089548c80350746538d5ca95124` は文書4件だけ。完全1282Git blob/全bytes/CRC一致。source.zip 10,969,461B/SHA `4ed7645a4380d09d319b8c8ad2df0969560a316fb7b23d08fbf08736501e54fb`、SHA表77B/SHA `bccbfa328c2ecc9a5d7655718f24898170ccfa1e4aea6964513d64501d4e925d`。app CODEc18db303との保護87Git blob/mode（native37の生成入力、canonical15＋binary、R12原本40を含む）は差分0、SOURCE側receipt SHA `e289ebd91841b9db17336d5cb640254406f0e29e3f02aca28bc3bc10546f28f6`。実IPA278の以前のcompiler/全MachO検証は再実行と数えない。

local uploadの401後、空draft461192412へ配布専用branch `work/test125-startup-publish` / commit0f077edのAction run46089536793（publish-source 1job成功）が検証済みsource/SHA表だけを保存・公開した。新nativeビルド0、旧release/IPA/tagは不変。専用workflowの静的独立レビューPASS。固定tag `test125-startup-fix1` → SOURCEを確認し、2assetの匿名全GET200/原本全bytes/SHA/GitHub digest/size/CRC一致、public receipt SHA `4a0737a13cc2d5c429876a60f5bf139f7ffaf4ecbe0a1e9f74539f86c35a2c0f`。公開assetは置換しない。後続の文書追記だけをhotfix branchへ保存し、次版もこのclient修正を継承する。新実機は未受入。


TEST125修正1の実機再確認（2026-11-28）: 修正版の保存確認中→cycle_recovery_scan_pending表示で開始未到達1件を受領。後続診断はHTTP前のschema接続拒否111/samples0、利用者の最新訂正はStopped。元の通知誤分類が再発したとは扱わず、scan未完了と後続の接続不能を別観測として残す。同じprocess/停止理由/scan負荷との因果は不明。[受領と次の照合](reviews/test125-startup-refused.md)。同原因の通算は不明、改善完了へ更新しない。製品/IPA/既33試験は変更・再実行していない。


TEST125接続拒否の追加3log確認（2026-11-28）: 10:47:23起動/許可成功→10:47:27背景まで、10:57:56は別PID。旧日次224行と同bytesのprefix＋66行を確認。明示stop/listener失敗/tearDown/exit/signalは未収録、死因とscanとの因果は未確定。[受領](reviews/test125-startup-refused.md#同時刻の保存3ログ受領)。同事象の追加資料なので再発件数を増やさず、次はOS crash/Jetsam記録を照合する。新コード/試験/IPAは作らない。


## TEST126: 起動時のメモリ上限終了（2026-11-28）

[計画](plans/test126-startup-memory.md)。Jetsam原本SHA `adba680099595922270b7473fd70771535e4deb4e230b2e21628adab6d294b3f`、report timestamp10:50:19+0900。今回App logと同じLoopCtrlAllInOne PID11645にreason=per-process-limit、rpages=lifetimeMax134272、pageSize16384（2199912448B/2098MiB）を確認した。OSのメモリ上限による終了が確定した。killDelta/timeDeltaを未定義のまま終了walltimeへ換算しない。scan内のどの割当が原因かは未計測である。

| ID | 修正日 | 事象/確定原因と候補 | 対策/確認方法 | 再発数 |
| --- | --- | --- | --- | --- |
| FR-126-STARTUP-JETSAM | 2026-11-28 | TEST125起動未到達/後続refused。OSは同PIDのメモリ上限終了を記録。sourceではscanの全peer/ledger保持・N² metadata読込・autorelease一時物・全artifact読込が候補 | compact scan-local summary/一件処理/64KiB逐次hash。検証skipや記録削除で解決しない。実Mac意味Red後に最小修正、pending集合/出版/破損/容量の旧assertを維持して関連Green、新IPAへ | 今回OS記録1。同症状の以前のconnection_errorは死因未収録なので同原因通算不明。修正/実機改善未確認 |


TEST126配布前確認（2026-11-28）: CODE75d3282/実CI46129888763/#1/appbuild1001。host14/実Py3.9.25の47/実MacSwift14・実IPAが成功。8namespaceのmetadata64→20/同時source8→2、hash scratch1483776→65536Bを実Mac/実FSで確認し、元pending/原本/digest/出版/破損/容量の期待を維持した。native37はRPC/Spoolの2変更・35保持。元3artifactと全1294Git blob/実compiler/profile3/全9MachOを五項目attempt1照合、verification SHA `2f8f2aca94a529e0057c31fe4141d7163110182992f0c236202b6c0b37c054fb`。IPA18,536,391B/SHA788720feec4d1324d4da573830815b46293ba82b8d2e26d42133bdee4374c64f。固定SOURCE/匿名公開確認は次工程。FR-126の実機改善・再発数は未受入のままとし、OS記録1件を修正完了0件へ書き換えない。


TEST126固定公開確認（2026-11-28）: CODE75d3282から文書4件だけの公式SOURCE `e9a86fa7597fb0e38c1bd294b8c5b1a62e7423bd`、完全1294Git blob/全bytes/CRC/同nativeを照合。source.zip11,018,665B/SHA `d25113b492a58cd2f84ef7ccddd346de04124d859f72ecbdeac9f6e2e6930137`。公開280/run46131121683は検証済みartifact15257770438の元IPAを再ビルドせずrelease461445393/test126-build1001へ保存した。CI build run #1/appbuild1001と公開workflow #280を混同しない。publish-download1job成功/他17skip。固定3assetを匿名全GET200し、原本全bytes/SHA/GitHub digest/size、両ZIP CRC、lightweight tag→SOURCEを確認（public receipt SHA `6b6673724e15be6d5fd45a5d5a2b54a8bcf6810d32a76c6c7f44431b2ab19f7b`）。IPA18,536,391B/SHA788720fe、SHA表156B/SHAb3af1faa。公開後は文書だけを追記し、asset/tagは置換しない。新iPhoneのmemory peak/起動/商品到達・実RS/速度・再発数は未受入。


## TEST126: 開始拒否理由の欠落（2026-11-28）

[計画](plans/test126-start-admission.md)・[検証](reviews/test126-start-admission.md)。22:55の画面で起動準備後に開始拒否2回。native -32095は11出口あり、今回の条件は未確定。FR-126-STARTUP-JETSAMの再発と断定しない。

| ID | 修正日 | 事象/原因 | 対策/確認方法 | 再発数 |
| --- | --- | --- | --- | --- |
| FR-126-START-REFUSAL-DETAIL | 2026-11-28 | clientが認証済み11種類の開始拒否を汎用コードへ縮約し、理由を失って反復実行を案内 | 126連続clientだけ固定11理由を保存/日本語表示。未知は未特定。Red25 assertion→新15/関連149 Green、独立レビュー。native/build1001不変 | 今回2回。拒否条件と実機改善は未確認 |


固定公開確認（2026-11-28）: CODE3bfc15e→文書4件だけのSOURCE `8ec2985b81d919284e392aad1e321ea3c1b80d56`。公式source.zip11,031,444B/SHA `e40f0780569b77cf433d183c7f6cdd633814bd47d39ac80a39a103fa02244913`、完全1298Git blob/CRC/全bytes一致。build1001から保護316パスのmode/blob変更0、native37/canonical/R12を保持。source/native receipt SHA `149500eea2505540d1ce94db6ceadc1a8bae54ec812d29a8b010b9c824adf804`。新IPA0。

空draft461605829/tag test126-admission-fix1へ、transport e34e400のpublisher run46153463050（1job成功）がsource/SHA表のみを保存・公開した。固定2assetの匿名全GET200、原本全bytes/SHA/GitHub digest/size、ZIP CRC、lightweight tag→SOURCEを確認。SHA表77B/SHAf17e65ad。public receipt SHA `da34a6e28512c6bb2e47d09a3ec11b0acd5485234c5fb25d762ed6a84f7549c7`。旧asset/tagは置換しない。実機起動拒否の条件・改善は次の表示待ち。


TEST126表示修正後の実機受領（2026-11-29、09:07画面）: 固定理由 `cycle_start_storage_unavailable` の説明表示を確認。FR-126-START-REFUSAL-DETAILの理由保持はこの1件で実機確認できたが、起動拒否そのものは継続。具体的なquota失敗は未確定で容量/namespace上限等を確認中。旧汎用拒否2回と同原因か不明。新実装/試験/IPAは作らず[受領解析](reviews/test126-start-admission.md#2026-11-29-0907画面-保存予約の拒否を確認)へ記録した。


## TEST126: 保存予約の内部条件を識別（2026-11-29）

[計画](plans/test127-storage-admission.md)・[検証](reviews/test127-storage-admission.md)。実機available_now5820MiBに対し初回予約156MiB、nativeの実件数/実際の失敗条件は未取得。以前の拒否全てが同原因とは断定しない。

| ID | 修正日 | 事象/原因 | 対策/確認方法 | 再発数 |
| --- | --- | --- | --- | --- |
| FR-127-STORAGE-REFUSAL-DETAIL | 2026-11-29 | nativeのquota作成/予約の複数Failureを同一拒否へ縮約し、内部条件を返していなかった | 既存操作の実件数/実空きと固定guardを診断。Mac公開経路Red→native8/旧Spool14、実Py39179、独立レビュー、実IPA/五項目照合。容量/件数上限や入力条件は維持 | 詳細診断は実機未確認、起動拒否は継続。旧一般拒否との同原因通算は未確定 |


固定公開確認（2026-11-29）: CODEf10cb48から文書4件だけの公式SOURCE `52953896a8370ba535f00fe1dd7d1b8691e721d7`、完全1308Git blob/全bytes/CRC/同nativeを照合。source.zip11,076,523B/SHA `0ee9a6967e21721520727587fd15cffd47797f595763d1cd4a6968d9dd827949`。固定release462019548/tag `test126-build2002` に元IPA18,543,432B/SHA615b76ebとsource/SHA表を保存した。3assetを匿名全GET200し、原本全bytes/size/GitHub digest、両ZIP CRC、lightweight tag→SOURCE一致を確認。public receipt SHA `cd22a3af7e9e730f85d4c4aa428dde4f6f1b8182107914d8e280dcd28df36ccd`。SHA表156B/SHA26927edc。

publisher run46216314532/head1fafd13は配布だけの1job成功、他はskip。Native実CI46214218793/#2/app2002とは別で、再build0。初回publisher46215991841は新しい配布名が既存形式制約を満たさず、upload前の入力検証で停止した。未公開source/空draftの原本を保全し、READMEだけ標準形式test126-build2002へ直して再照合した。旧公開asset/tagは置換しない。実機の保存件数・拒否条件・起動改善は更新後の表示待ち。

## TEST128: 128件の原本保持による新規予約拒否（2026-11-29）

実機23:15画面の詳細は `quota_namespace_count` / `limit/campaign-namespace` / 保存128件 / available未計測。FR-127の詳細表示はこの1件で確認でき、今回の拒否は空き容量検査より前の件数上限と確定した。旧available_now5820MiBとは別の観測で、容量不足と断定しない。回収・公開済みも自動整理せず残すライフサイクルが原因。利用者の指摘により256への拡張案は撤回し、未配布・製品差分復元。単なる上限の先延ばしを改善としない。

[計画](plans/test128-storage-lifecycle.md)は全原本filebytes/modeをiSH控えへ耐久保存・照合後、認証済み引渡しとfresh全原本検証・全実drain・UUID保護を経てLoopCtrl重複分を整理する。実Macの旧版128件反例はCI46275500657で意味Redを確認したが、製品・新IPA・実機改善は進行中。過去のJetsam修正やgameplay修正と同一原因にまとめず、実機未確認を0再発や完了としない。


### FR-128-STORAGE-RECLAMATION: 原本引渡し後の保存枠整理

2026-11-29（UTC）、CODE `42dfb839153e21f326fb4cb311fc52c873aae61f` / CI46285467774/#9 / app3009で実装・ソフトウェア検証完了。原因は、公開・回収済みも元namespaceへ蓄積し続け、128件の上限に達していたこと。256への拡張案は撤回し未配布。上限128と既存slot/予約量は維持した。

元RGBA/session/PNG metadata/publication/.part/failed・receipt-only ledgerを含む全bytes/modeをiSHの圧縮ZIPへ保存し、SHA/CRC/全file一覧・親階層fsyncを確認してから、認証済みの特定inventory/proofとfresh原本照合・全worker実returnを条件に重複分を整理する。consumed UUID墓標、durable journalと途中復旧、UNKNOWNの同proof status限定を追加した。原本未回収・不明・変更時は保持して拒否し、helper単体は入力しない。managed shellで開始前と正常停止・回収後だけ実行し、周回中は割り込ませない。

host14/実Py3.9の233/関連Mac試験・実IPA・五項目照合PASS、verification SHA `d7f61fc255b019967bb2caa47fecfc06cbf5d97839f60ce4093a475707338cbc`。native37は5変更・32保持、ゲームC/R12/Ringと既存の入力authority/prefix/owner/取消/期限を保持。[詳細](reviews/test128-storage-lifecycle.md)。実機改善と再発数は未受入。

### FR-129-HANDOVER-LATENCY: 実機の大量引渡し中の通信期限切れ

2026-11-30（日本時間）受領画面はbuild3009の12,885 files / 5,169,499KiB中127,604KiBで `rpc_deadline`、通常ゲーム未開始。FR-128の実機引渡し未完了を初めて確認した観測1件。通信・暗号・応答解析を含む1RPCの2秒超過であり、正確な内部stageやnative crashとは画面だけで断定しない。全体300秒とは別。

コード調査で各64KiB読取に全兄弟file再hashを行う速度不足と、未完成volumeの再取得中に旧highwaterを越すまでnative TTLが延びずhost fresh previewも呼ばれない別の再開不具合を確認した。後者を今回の停止の確定原因にしない。[限定計画](plans/test129-handover-latency.md)の通り対象fileの全SHA・削除前fresh全原本検査を維持して無関係な再読だけを除く。実装・反例・新IPA・実機改善は進行中、再発0とはしない。


TEST129修正・ソフトウェア確認追記: CODE7fe396316c195d8a45130a770e97f7be33f85ff9 / CI46342491715/#10 / app3010。native chunkはdescriptorへ結合した対象FDの全bytesをstream SHAし、最大64KiBだけ返す。兄弟bytesの再読を除き、前後witness・named inode・mode/uid/nlinkを保持する。helperのinventory/chunkだけ8秒、fresh READY完了基準200秒で巻途中の再取得も再確認する。原本・確定済み控え・通常ゲーム期限・UNKNOWN status-onlyは保持した。

旧版を使う実Macの意味Red→修正後73ケースと別read probe7回、Python3.9の新10 Red→旧233＋新10 Green、独立レビューP0/P1なし、実IPAと五項目照合PASS。verification SHA `83b7944f724234dbb7e529dea0476230321ac14a7ffc625ec235fd1ae203e958`、別read probe SHA `403f098fbc98ed4b6f6aaa45879521903f71b8c2132505d61bbd60e434e8c830`。初回の私的読取scope設定不足は保存し、期待やreader・製品を変えず必要6値を補充した。実機の転送完了・速度・再発数は未受入。

### FR-130-HANDOVER-WAIT: 3010でも大量転送と全確認待ちが継続

2026-11-30受領の16:25画面。利用者はIPA3010上書き・再起動を確認。185,347/5,169,499KiBまで進み、旧rpc_deadline位置は越えたが全体約3.6％で、原本確認中0〜62秒。旧停止の再発ではなく、速度未達・固定200秒全再確認の追加待ちとして記録する。引渡し完了・rpc_deadline再発数は未確定。

全兄弟bytesの再読を除いた実装・先頭完成巻の再利用だけで実用速度へ達したとは扱わない。Nativeの通常前進はidle期限を更新する一方、hostが正常前進にも全原本previewを固定間隔で呼ぶため不要な全確認が入る。残るRPC/復号/ZIPの内訳は未測定。まず[読取専用診断](plans/test130-handover-measurement.md)を使い、ユーザー操作やWi-Fiへ原因を転嫁せず、既存の原本・確定済み控えを保持して測定する。

19:06画面のDIAG130 completeで測定完了。engine native_i386、64KiB中央値301.786ms（HTTP98.793/認証66.406/復号100.590/parse31.476ms）、RAW60,834,816→10,423,622B（17.1％）、PNGは約99％、fresh確認46秒。fallbackや利用者の未更新が原因とはしない。新optional readの最大1MiB圧縮/256KiB identityと、nativeの前進後残期限を用いる[限定計画](plans/test130-compressed-handover.md)へ進む。新巻level1、旧確定巻・全SHA/custody・UNKNOWNは保持する。実機引渡し速度と完了は未受入。


TEST130ソフトウェア確認: CODE241de5e / 実CI46401080664/#3 / app4003。最大1MiBの圧縮まとめ読み、256KiB identity fallback、前進後の残期限を送信時刻へ結合した9秒余裕、新巻level1を実装した。既存巻、全file SHA/witness、最終全巻照合、削除前fresh、UNKNOWN status-only、通常ゲームは保持。実Macの意味Red→新10＋旧90、host11/実Py3.9の99、独立差分レビュー、実IPAと完全1352source/37native/profile3/全9MachOの五項目PASS（verification SHA `2a7252cebae91d1c19673ddc90d9b41127491471a0d4b0fdbb0fd13daa913550`）。実機の所要時間・引渡し完了・再発数は未受入。診断完了やソフトウェア合格を速度達成としない。


TEST130固定公開: SOURCE49c0e5399590858f6afd81190f2087352283f786はCODEの直接子・既存MD5件だけ。全1352blob/mode・SOURCE11,332,123B/SHA636d16d7を照合後、配布専用run46405076945が元IPAを再ビルドせずrelease463244997/test126-build4003へ保存した。固定3assetの匿名全GET200・原本全bytes/SHA/size・CRC・tag→SOURCE一致を確認（public proof SHA543331709db91d765df4ee6eb8d9292c7bccb014b9075a82c7edd563732935ea）。実機速度・引渡し完了と再発数は未受入。

## TEST131: 公開済み過去ログを通常開始から分離（2026-11-30）

FR-131-PUBLISHED-RETENTION。公開済みの過去回も内部RAWを保持する設計を、全原本の再退避で解決しようとしたため、今回の自動化前に約5GBの転送・照合が発生した。TEST130後も5分以上継続する実画面を受領。旧rpc_deadline再発とは断定せず、利用者が必要としない過去原本の追加保存が開始条件になっていた設計を改める。[計画](plans/test131-log-retention.md): 既存の照合後publication ACKを根拠に過去内部ログを整理し、今回campaign・未回収・不明を保持。host ZIPと旧控えを維持、件数128拡張なし。意味Red/実装/関連回帰・新IPA・実機の整理完了と開始時間は進行中。改善済み/再発0とは記録しない。


TEST131ソフトウェア確認: CODE `f61c34d453788a9bef51db905de7935fcc596df6` / CI `47489735278/#8` / app5008。host11、実CPython3.9の52、新Runtime1/gates10/Spool37＋旧73/17＝138が成功。公開4003の意味Redとcanonical session変更の意味Redを、それぞれ元compiler入力・fixture・全artifactへ照合し、修正後のGreenは最終CODEへ別々に結合した。実IPAと完全CODE 1371 source/native37/profile3/全9Mach-Oの五項目を照合（SHA `23ba97c7e3f4bf5015f5e1520046408fb343c5123d117c055e1f2724e083a579`）。今回campaignと未回収保持、公開済み過去整理、通常開始の全原本追加コピー除去はソフトウェア範囲の確認。iPhoneの整理完了・商品到達・実効速度・再発数は未受入。

FR-131-COLD-FIRST（2026-12-05）。事象: 起動直後の整理がbusy反復または一時的restart_requiredで開始できない。原因: schema取得はRuntimeを初期化せず、最初の保守要求で非同期scanとhandleが同時に進む。対策: request_authorization=falseだけを許す読取専用prepareでreadyを待つ。RPC2秒、scanと保守の共有300秒、取消と旧UNKNOWN同operationを維持。確認: 意味Red36method/failures24/errors0→host/実3.9の36 Green。旧44＋新8＝52を確認。最終CI/SOURCE/IPAは上記。native不変、実機未受入。再発記録: 作成中1件（配布前の起動境界。実機再発数は未集計）。

CI7 `47489186893` の新UNKNOWN保存fixtureは、既定umask022で作るdirectoryが0700ではなく、既存のprivate journal guardに拒否された。新fixture二箇所のmkdirだけmode=0700を明示した。製品の権限検査・assert・選択52/全source65は変更しない。CI8の正式Greenは上記で確認する。このfixture不整合を製品の意味Redや端末改善へ数えない。

TEST131固定公開確認（2026-12-05）: CODEf61c34dから文書4件だけの直接子SOURCE `d1e0ea38eb59c1c310021190c32e3be029df8163`。公式完全source11,427,826B/SHA `e6e7e58ed590ca92a3f311d8349259fbacb75f5d1c1a449b9da6063eb5464098`、1371 Git blob/mode/CRC一致（source proof SHA `a2f70fcff2de874b00e7efdddc24c45c1a406e8c2e300c0dac83cc169cac2543`）。publisher47492008262のubuntu1jobが元artifact15919899213を再ビルドせずrelease470103367/tagtest126-build5008へ保存した。IPA18,933,468B/SHA `ad3b4b91230ebd16f2af6ed2aaba30f1615b57173f73b3b9cb6336b812a8b2d1`。固定3assetを匿名全GET200・原本全bytes/size/GitHub digest・両ZIP CRC・lightweight tag→SOURCEまで照合（public proof SHA `1616f33bf744e4269f52dc5a1806664eccdebf2bd498201c585b2c941e358fba`）。公開後asset/tagを更新しない。実機の商品到達・RS/次回・整理時間・再発数は未受入。

## TEST132: 再起動後にも起動確認が期限切れ（2026-12-07）

FR-132-STARTUP-DISPOSITION/MASKED-FAILURE。正常再起動後の16:41にも `retention_deadline` を1件再観測し、16:52の読取専用prepareは-32094。metadata指定でもquota復元から過去RAWを再読する経路と、cached failedが先行storage guardに隠れる経路を確認した。固定5008/実Mac CI47776064221で各1つの意味assertion Redを確認し、起動専用ACK/metadata判定と明示false prepareのcached照会へ変更した。旧publication API、明示recover/export・削除前検証、未知保持、ゲーム処理、300秒上限は維持する。[計画](plans/test132-startup-disposition.md)・[検証](reviews/test132-startup-disposition.md)。

Runtimeはscan失敗のio/invalid/limitと固定ソース条件を既存reasonへ保存し、clientは具体的なreasonを表示して従来の `retention_recovery_scan_failed` で停止する。未知/不適合値は従来の `recovery_scan_failed` へ戻す。accepted128件の実機statusは17:08にrunning/commit/none、restart_required true、preserved_unpublished/unknown0だった。これはaccepted journalの初期statusで、実削除数や現在の停止位置を意味しない。どのguardで止まるかは未特定で、実機解消・再発0とは扱わない。

未配布CODE4fe5efb/CI47779609269/#9は新Spool43/core1/gate14・host11/実Py3.9の52が成功したが、旧73/17が共通fixtureの `handover128_fixture_all_physical_sources_have_durable_publication` で失敗し、IPA未作成。新しい判定を旧API全体へ適用した影響だった。旧fixture/assertを変えず、旧public/private/HOST入口をf61の完全一致2680bytesへ復元し、新しいstartup入口へ限定した。これは開発中の回帰1件で、配布後の実機再発には数えない。

別の実Mac診断CI47781128729ではimmutable5008のreal producer128件/12,885files・約181MiB RAWを作り、257unlink後の実process終了→新processで残12,628filesを2.818秒でreconcile完了した。artifact16043150102/SHA `bf98106a9e603150d74cbbe6bbb1e299e40821b39bb1f7ec38aa8c856dc8081e`。意味Redではなく、iPhoneの約5GB/負荷/失敗条件の再現でもない。accepted処理に推測の破棄や緩和を加えない。

最終CODE `afd5d62ff1d1c672c18684ca2ef950dce3432a7b` / CI `47782037416/#10` / app5010。正式Green host11・実Python3.9の52・native148成功、実IPA・完全CODE/native37/profile3/全9Mach-O照合 原CI IPA・CODE全1373file・native37・実compiler/profile3・全9Mach-O照合済み。文書4件だけの直接子SOURCE `CODEの文書4件のみの直接子` と固定公開/匿名取得 固定Releaseへ配布し、公開後の照合を最新statusへ記録 の正確なID・公開照合結果は最新statusへ記録する。実機の整理完了・商品到達・実RS/次回・速度・再発数は未受入。

固定公開確認（2026-12-07）: SOURCE `5ed9f5b43fb22e49762f95c59fbea4a4805ca3b6` はCODEの文書4件だけの直接子。全1373 Git blob/mode/ZIP CRCを照合。release472047128/tagtest126-build5010、publisher47788372158は元artifact16043832296を再ビルドせず配布した。IPA18940776B/SHA `f520e26fe798019ccfade57d5a289a3198d30582c19bc67b023787c20b856aec`、source11445507B/SHA `c45e09b07997d47d8897138cb2cdc056332a5c8a46cc7f825232f1cc8adec9a2`。固定3assetを匿名全GET200・原本全bytes/SHA/size・GitHub digest・両ZIP CRC・tag→SOURCEまで照合（public proof SHA `36db7ea9962d882e410f93849173d7d545275bee78702e5b33fc810ca688bc2d`）。公開後asset/tagを更新しない。実機の整理完了・商品到達・RS/次回・速度は未受入。

## TEST133: accepted回復で属性不一致（2026-12-07）

FR-133-RETENTION-WITNESS-DIAGNOSTIC。19:42のbuild5010実機画面で `recovery_scan_failed_invalid_retention_changed` を1件受領。source取得は成功、ゲーム未開始、整理は未完了。TEST132の理由表示は確認できたが、元directory/隔離directory/残存fileのどのfieldが変わったかは未特定。通常rename後のdirectory時刻は比較対象外で、移送・コピー・file時刻変化を原因と断定しない。[計画](plans/test133-retention-witness-diagnostic.md)に沿い、既存の拒否判断・記録保持を変えず三箇所の対象と差分bitmaskを診断へ出す。診断の意味Red/Greenと実機field取得は作業中。整理修復・再発0とは扱わない。

TEST133の診断実装: CODE `3cbb04c0c571f9709d47cfbd541b68f4d0f0932d` / CI `47807010217/#11` / app5011。Spool一つだけを変更し、残36native・Runtime・全clientモジュール・`test_126_retained.sh` を公開5010と同じbytesで保持する。元directoryと隔離directoryのdev/ino/mode、残存fileのcanonical全属性という拒否判断は維持し、差異の対象・8bit項目だけを固定reasonへ写す。mask00でも元比較が失敗すれば拒否する。

実producerのaccepted journalと実FSのmode/ctime変化による三つの意味Redはimmutable5010/CI47805606713で確認済み。各seed/resumeは別process、原bytes/journal保持と新開始拒否を確認した後の固定理由assertだけが失敗した。正式Green host11・実Python3.9の52・native151成功、実IPA・完全source・native37・実compiler/profile3・全9Mach-O照合 原IPA・全1375source/native37/profile3/全9Mach-O照合済み、固定公開 固定公開・匿名全GET照合済み。完全sourceはこのCODEの文書4件だけの直接子とし、source自身と公開後の照合結果は後続記録へ残す。

次の実機はStop Server→IPA更新→完全終了・Start Serverの後、既存5010フォルダの同一clientでfalse prepareだけを照会する。表示する対象・差異を取得する診断で、新規cleanupやゲーム開始を要求しない。返却は状態・理由・対象・差異の画面。これは整理修復ではなく、実機のfield取得・原因確定・整理完了・商品到達・再発数は未確認として残す。

診断版固定公開（2026-12-07）: SOURCE `9e61245ebcc970f5e26cf978131fe185d4f1a5a5` はCODEの文書4件のみの直接子。全1375 Git blob/mode/CRCを照合。release472202158/test126-build5011、publisher47810850119が元artifact16055620324を再ビルドせず保存。IPA18943260B/SHA `0b1f6b8acea193ab550bd81292aa2472367ffab37f063497ca97793393b5e552`、source11456745B/SHA `31bc0a8d7389f8c0e93522e786c9a7863c2995aee9d3c7d4ba33e98debeda5d9`。固定3assetを匿名全GET200・原本全bytes/SHA/size・GitHub digest・両ZIP CRC・tag→SOURCEまで照合（public proof SHA `29d1e3da02664134ffad56d785d3b87a07e5b2040f45ba7de414a4804a10bbeb`）。公開後asset/tagを変更しない。今回の変更は差異診断だけで、実機のfield、整理修復・完了・ゲーム到達は未確認。

## TEST134　回収済みの過去ログの整理中、隔離先のデバイス番号が不一致（2026-12-07）

20:39のbuild5011実機で、整理計画と比較した最初の隔離フォルダはinode・モードが一致し、デバイス番号だけが異なった。TEST132・133から続く同じ整理要求でゲーム開始前に停止。今回の診断表示を1件確認した。以前の停止のうち同じ属性が原因だった件数は不明。[修復と実機の合格条件](plans/test134-retention-device-number.md)

旧版が残した整理記録を変更せず、Mac上で同一APFSボリュームを別のデバイス番号で再マウントして再現した。build5011は実機と同じ理由で拒否。修正版は残存7ファイルを整理し、保護対象8ファイルの内容を維持し、同じ記録を再照会してから新規記録を作成できた。対象不一致の拒否、残りを保管する途中の強制終了も別に確認した。修正版を入れたiPhoneでのゲーム開始は未確認。[旧版の再現](https://github.com/shuhei0720/necrogold-automation/actions/runs/47813636082)・[修正版](https://github.com/shuhei0720/necrogold-automation/actions/runs/47814255305)

## TEST135　保存先番号とctimeが変わったファイルでゲーム開始前に停止（2026-12-07）

22:51の実機で `retention_file_diff_31` を1件確認。build5012は番号の変化を処理できても、残存ファイルのctimeを元の計画と厳密比較して停止した。前回の再マウント試験ではctimeが一致していた。同じ停止が過去の何件に含まれたかは未確定。[修正条件と検証方法](plans/test135-retention-file-time.md)

修正版build5013を固定公開した。旧版の整理中断時の記録をそのまま使い、同一APFSボリュームを再マウントして変更時刻も異なる条件を再現。実内容が変わったRAWの保管、保護対象の保存、公開prepareから通常の初回リスタート要求の受付をホストで確認した。実機での入力と商店到達は未確認。[旧版](https://github.com/shuhei0720/necrogold-automation/actions/runs/47835675173)・[修正版](https://github.com/shuhei0720/necrogold-automation/actions/runs/47836847786)

## TEST136　過去ログの照合中に新たな差異が出て実機の起動前に停止（2026-12-07）

23:24の実機で `retention_remount_file_changed` を1件確認。過去ログの整理がゲームを止める現象は継続。build5013は、最初の属性確認を通った後にファイルが変わると処理を終了する箇所を残していた。どのファイルで、どの比較が実機の停止を引き起こしたかは画面だけでは判別できない。[修正と試験条件](plans/test136-retention-read-changes.md)

修正版build5015、CODE `8ae86b74ab3f27593b52d158805a656139ea696d`。照合中にファイルの状態が変わった場合に、整理途中のフォルダでそれ以上削除せず、残存分を検査して端末内に保管する。保管分は解放バイト数から差し引く。旧版で実機の理由を2条件で再現した。修正版の両条件で変更された実ファイルと保護対象8ファイルを保ち、通常の起動要求を受け付け、初回リスタートを指定した新しい記録ができた。Mac上で検証し、実機入力・商品到達は未確認。[旧版](https://github.com/shuhei0720/necrogold-automation/actions/runs/47842275507)・[修正版](https://github.com/shuhei0720/necrogold-automation/actions/runs/47843439202)・[削除直前の回帰試験](https://github.com/shuhei0720/necrogold-automation/actions/runs/47843131310)・[実機用配布物](https://github.com/shuhei0720/necrogold-automation/releases/tag/test126-build5015)
## TEST137　結果保存後の起動準備と、上部扉から全商品が見えた回の停止（2026-12-08）

build5015の実機で1回目は対象なし判定からリスタートし、次フロアへ進んだ。2回目は上部扉から左へ一歩入って3商品が見えた。全商品可視の観測を受けた画像判定は「不明」を返し、期限までに対象なしを確定できず停止した。下へ歩く必要のなかった回として扱う。上部扉で商品が見えない過去の停止とは条件が異なる。[受領結果と検証計画](plans/test137-interrupted-result-recovery.md)

同じ試験後にiSHが中断した。再実行後の2回分のZIPは画像48枚・記録59件が索引と一致した。その後の起動準備では `recovery_scan_failed` が2回表示された。旧版では、端末内の受理済み整理が一時的なI/Oエラーで失敗すると、LoopCtrlが原因を保持せず次のゲームを拒否する経路をMacで再現した。修正候補では同じ記録からの復旧と新規セッションの受付を確認し、持続するエラーでは記録を保持して原因を表示した。実機で発生した内部例外はゲームのZIPに含まれない。[旧版](https://github.com/shuhei0720/necrogold-automation/actions/runs/47852878041)・[修正候補](https://github.com/shuhei0720/necrogold-automation/actions/runs/47852925124)

上部扉で売り場の外側が暗い場合に、2看板・金壁・店主・観測した3商品を照合する判定を追加した。1回目253の従来の対象なし判定を保ち、2回目188は宝箱と2種類の名前付き商品の識別から対象なしを確定。認識対象の指輪を重ねた画像や商品が隠れた画像では自動リスタートの許可を出さないことを確認した。実機の上部扉で対象なしから次の周回に進めるかは未確認。

build5016（CODE `3d3cfc9766c2f2cc0bbf2a10bf99676e83960389`）を固定配布した。ビルドに使用した最終コードで、実機画像48枚のうち2回目188だけが新たに対象なしと判定された。修正箇所の9テスト、関連56テスト、上部入口から金壁を下る既存の制御も通過。Macで受理済み整理の一時的なI/O失敗を復旧できた。試験で保護対象の原本が変化していないことを確かめ、恒久エラーのときは原因を表示した。iPhoneでの次の実周回を確認する。[修正版の保存後起動](https://github.com/shuhei0720/necrogold-automation/actions/runs/47857820421)・[ビルドと検証](https://github.com/shuhei0720/necrogold-automation/actions/runs/47857762610)・[配布物](https://github.com/shuhei0720/necrogold-automation/releases/tag/test126-build5016)

## TEST138　保存先番号が同じときのctime差で起動前に停止（2026-12-08）

build5016を上書き後の通常コマンドで `recovery_scan_failed_invalid_retention_file_diff_30` が1件。07:44の実機ではゲームを開始していない。過去ログ整理での起動前停止が再発した。旧版は保存先番号の変化を伴うctime差を扱っていたが、同じ保存先番号のときは回収済みログの照合を打ち切った。診断試験もこの停止を正常な期待値としていた。ファイル名や時刻を変えたきっかけは実機画面から特定できない。[原因と再現条件](plans/test138-same-device-file-time.md)

build5017（CODE `209c1a624cc44130e75d325d4d51d47468359dc6`、CI `47938831413`/#17）を固定配布した。build5016から変わったnativeは `NG2CycleSpool.swift` だけ。独立差分レビューはP0 0件・P1 1件・P2 5件。P1の「途中まで削除した状態と全ファイルの時刻変化が未試験」は、実Macの公開起動入口で5ケースを追加した。build5016は5ケースとも同じ理由で2回起動を拒否し、残存ファイルとjournalは不変。build5017は5ケースとも整理を完了し、変化・照合不能なファイルを元のinodeと内容で保管し（707〜1,484,201バイト）、2回目の起動で初回リスタートを受け付けた。P2の理由コード分離・境界ごとの中断・保管データの蓄積は未対応として残す。iPhone上の整理・起動・周回は未確認。[独立レビューと追加検証](reviews/test138-same-device-file-time.md)・[追加検証](https://github.com/shuhei0720/necrogold-automation/actions/runs/48332641730)・[同じ保存先の修正確認](https://github.com/shuhei0720/necrogold-automation/actions/runs/47938859228)・[公開](https://github.com/shuhei0720/necrogold-automation/actions/runs/48333714998)・[配布物](https://github.com/shuhei0720/necrogold-automation/releases/tag/test126-build5017)

## TEST139　商品が見えた直後の画面の揺れでリスタートせず停止（2026-12-10）

build5017の実機、同じLoopCtrl起動中の3回分を受領した。報告された2件は、どちらも全3商品が見えた後に `screen` で停止し、リスタートしなかった。商品可視後の停止という症状は継続している。今回の2件はFR-112/119の入店確認とFR-113/114/118の現在DATAに残っていた別の境界で、どちらも最初のFULL画像の直後に画面が揺れていたことが共通する。3件目（ad6d0dbe、0歩・`geometry`）はゲームが落ちた回とユーザーが申告したため、原因件数に数えない。[受領結果と修正](plans/test139-settling-first-full.md)

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-139-SETTLE-BEAT | 2026-12-10 | df877032は店の入口で3商品が見えた後に停止しRSなし | 156の早期FULL後、揺れる158/159で既存の待機が拍の推定を破棄。160で元の一歩を移動と確認した処理が次の入力枠を計算できず拍の失敗を記録し、DATA結合の条件が拒否 | 移動の確定前に推定が破棄済みで、それまで失敗がない場合だけ、この確定で付いた失敗の記録を戻す。DATA結合は推定を再び破棄し、以後の入力には新しい静止証明と推定を要求 | 停止詳細を手続き的再現とデバッグcoreで照合。TEST119全ケースに揺れ1〜2枚を挟んだ新試験が修正前18件Red→修正後Green。関連178件は既存4件を除き合格。実機未確認 | 今回1。FR-112/119の入店確認に残る境界。商品可視後の停止の同症状は継続、同根因通算未集計 |
| FR-139-PRICE-REVEAL | 2026-12-10 | 75265e9eは上の扉から入店し3商品が見えた後に停止しRSなし | 最初の316は中央の価格欄だけ判定できずUNKNOWN。次の317はその欄がFLOORで通常判定は対象なし・完了。既存の再判定は直接の静止証明と保護セルの一致を求め、揺れの途中の316→317（UNKNOWN zero）を拒否 | 連続リセマラの現在DATA開始にだけ、価格欄1か所の不明→FLOOR以外が同じ組を新DATAとして認める関係を追加。元画像の移動・静止・証明は引き継がない。他の変化と範囲外は従来どおり拒否 | 実316/317の通常判定を照合。連続リセマラ構成の新試験で、判定の実行後と実行中の両方が修正前Red→新DATA・対象なし・保存・RSでGreen。反例11種でDATA/RSなし（周囲の反例はレビュー後に置換し、検査を外すとRed）。入店確認の未発行・TEST124の引継ぎでは使わない（レビューP1、外すとRed）。UNKNOWN zeroで再判定しない既存のTEST113 assertは維持。実機未確認 | 今回1。FR-113/114/118の現在DATAの適用漏れ。同症状継続、同根因通算未集計 |
| FR-139-GOODS113-RESTYPE | 2026-12-10 | CI #18のTEST139手順で、既存の `NativeGoodsUpView113Tests` が固定のPython 3.9.25（python-build-standalone 20251031）でsegmentation fault。`harness()`/`armed()` から最初の `ng2_controller_observe` を呼んだ時点で落ちる。build5017のソース `209c1a6` でも再現 | 試験側の型宣言の不足。借用したTEST100の `harness()` は `ng2_controller_create_cycle` でengineを作るが、`Goods113Base.setUpClass` はその引数（`c_uint64`）と戻り値（pointer）を宣言せず、宣言している `NativeOpenedFade100Tests.setUpClass` もこのclassでは実行されない。既定の `c_int` で64bitのアドレスが切り詰められる。PIEのPython 3.9.25ではheapが4GBより上にあり（`0x5654bd0adcd0` が `0xffffffffbce95000` になる）、非PIEの手元python3 3.13では4GB未満（`0x29a2d6a0`）のため通っていた | `Goods113Base.setUpClass` に、`NativeOpenedFade100Tests.setUpClass` と同じ2行の宣言を追加。assert・製品・nativeは変更なし。`test_native_opened_fade100.py` 自身のsetUpClassは宣言済みで不足なし。`run_test131_host.py` の `EXPECTED_REPOSITORY_CHANGES` とworkflowのpush対象に `tests/test_native_goods113.py` を加え、TEST139の手順をmodule全体の実行に戻した（2026-12-13追記: 試験の2行はコミット7e6ea14で幹へ取り込み済み。旧CIの照合とworkflowの更新は、旧CIを整理で消すため取り込まない。新しいCIは全モジュールを毎回実行し、このmoduleは基準で全件合格） | 修正前: Python 3.9.25で同classがexit 139。修正後: 同module 18件（DataRetry 9・UpView 9）がPython 3.9.25とpython3 3.13.18の両方で合格、skip 0。TEST139の手順全体（6module、65件、約1分46秒）もPython 3.9.25で合格。照合: 試験だけ変えたcommitでは `exact changed/new repository paths differ` で停止し、照合の更新後は合格（他の保持source 966件はbaselineと一致）。選択試験5件が合格し、push対象の1行を外すとRed。nativeの照合（LoopCtrl upstreamが必要）とCI（ubuntu-latest/macos-26）は未実行。製品の挙動と実機には関係しない | 今回1（試験側。製品・実機の再発ではない）。同種のpointer型の指定不足はFR-114-C-FIXTURE-QUALIFICATION、借用helperが他classの型宣言に依存する点はFR-092-HARNESS-RECOVERY-TYPEと同じ |

CI #18では、既存の `NativeGoodsUpView113Tests` が、試験側で `ng2_controller_create_cycle` に戻り値の型を設定していないため、Python 3.9でsegmentation faultになった。build5017のソースでも再現するため、今回の変更による回帰ではない。CIの選択は今回の変更が依存するクラスに絞った。

独立差分レビューはP0 0件・P1 1件・P2 3件。P1（新しい関係が入店確認の未発行段階にも及び、元の一歩を数えないまま新しいMOVEの予約へ進めた）は修正した。P2のうち周囲の反例は修正、拍の失敗の条件は理由を記録、重複検査は維持。[レビューの内容](plans/test139-settling-first-full.md#独立差分レビュー)

関連回帰では、full_footprint102の2件とgoods111の2件が失敗した。修正前のソースとTEST137より前のコミット `6c590ed` でも同じく失敗するため、今回の変更による回帰ではない。失敗が始まった版は未特定。

build5019（CODE `f1219ca784723bf3a9b7385fabd4bff12bb76888`、CI `48457321524`/#19）を固定配布した。build5017から変わったnativeは `NG2Controller.c` だけ。CIのhostでTEST139の新試験12件と関連の試験が合格し、IPAのビルド・compiler profile・来歴・Mach-Oの照合も合格した。公開後に認証なしで取得し、HTTP 200、IPA 19,007,845 bytes・SHA `a636b9f568a2f826a2110644c735541458248270d71c49b75ad9bd17fae418f5`、source.zip 11,400,022 bytes・SHA `e1733c81436420734b3e2c23d386f4e85a703cee4df8c9941ac43fd833b0db63`（`SHA256SUMS.txt` と一致）を確認した。IPAは44 entry・全4か所の `CFBundleVersion` 5019・bundle ID不変。sourceの `NG2Controller.c` はmanifestのSHAと一致する。iPhone上の改善は未確認。[ビルドと検証](https://github.com/shuhei0720/necrogold-automation/actions/runs/48457321524)・[公開](https://github.com/shuhei0720/necrogold-automation/actions/runs/48478871218)・[配布物](https://github.com/shuhei0720/necrogold-automation/releases/tag/test126-build5019)

同じ検証済みの配布物を、試験の回の番号に合わせたRelease `test139-build5019` でも公開した（IPA・source・SHA表のSHA-256は `test126-build5019` と同一）。実機手順はこちらを使い、iSHでは新しいフォルダ `~/necro-test139-build5019/` に展開する。iSH側のプログラムはbuild5010から変わっていない。`test_126_retained.sh` と `test-126-*.zip` の名前は記録の保存場所と結びついたプログラム側の名前のため変えていない。[公開](https://github.com/shuhei0720/necrogold-automation/actions/runs/48479724027)・[配布物](https://github.com/shuhei0720/necrogold-automation/releases/tag/test139-build5019)

## TEST140　通路の移動確認と、扉を開けた直後の停止（2026-12-10）

build5019の実機、同じLoopCtrl起動中の5回分を受領した。3周目の1回目・2回目はRSできた。停止3件はどれも敵の移動が直接の原因ではなかった（1周目は文字の消去と照明、2周目は拍のマーカー、3周目3回目は右寄りの商品列）。過去の対策（TEST091・097・109・125）の既存assertは変えず、それぞれの適用範囲の外にあった境界だけを追加した。[受領結果と修正](plans/test140-device-stops.md)

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-140-CLEAR-MATERIAL-UNIT | 2026-12-10 | dc813817は金壁候補から商店へ向かう通路で、左へ実際に一歩進んだのに `movement` 停止 | 開始部屋の文字の消去と照明の変化で画像全体の比較は.46〜.49（閾値.45をわずかに超える）。既存の通路の証明は金壁か古い石2個以上を要し、198は石1個で全証明がUNKNOWN | 移動証明の最後に、既存の全証明がUNKNOWNの場合だけの別証明を追加。一歩分の比較先頭（>.45・差.08・全73有限）、金壁/扉/商品/保護なし、石2個未満、地形ラベルが一歩分で95%以上一致し他の0〜2セルの平行移動は24セル以上重なって25%超不一致（土9以上・非共線）、位相帯・独立位相・world blur95%・axis75%をすべて要求 | 受領8ZIPの全方向4248組で旧版と比較し、変わったのは1周目198→206〜215の左だけ（レビュー後の競合の最低重なりの追加後も同じ）。新試験は修正前21件Red→Green。画像の面とラベルの条件を1つずつ失わせる反例を追加し、条件を外した変異で試験が失敗することを確認（一直線・単位の重なり24は他の条件から実質的に満たされるため記録のみ）。石2個はTEST091の結果のまま。実機未確認 | 今回1。FR-074-CLEAR-UNIT/FR-091-TERRAIN-AXISの通路の移動確認の系列。石1個の場合は適用外だった。同症状の通算は未集計 |
| FR-140-BEAT-TRACK-ROW | 2026-12-10 | 3d4071caは左の扉を開けた直後に `screen` 停止 | 183で守られた斜め (−2,−1) の土→FLOORと、拍のマーカーが横切る最下行 (2,4) の不明→土が同時に起きた。前者はTEST097、遠方の変化はTEST109/125で許されるが、最下行の不明→土はどの関係にも含まれずROUTE10 | 左右の同じ方向の扉を実際に開けた後で判定結果が安全な場合だけ、最下行（y=4）の元FLOOR/PARTIALの不明→土を静止比較で許す。上方向の入店と他の行は従来の材質の範囲のまま | TEST109の左右の構成で修正前2件Red→新しい一歩の入力・ACK・MOVEDまでGreen。他の行・元FLOOR・石・保護・安全でない結果・上方向は停止のまま。TEST125（上方向の (7,4) 不明→土を拒否）とTEST109 `near_destination` の既存assertを維持。側面の再分類 `cycle_rebind_composed_upper` でも同じ変化を拒否しなくなる（入力なし、計画に記録）。実機未確認 | 今回1。FR-109-PARTIAL-REMOTE/FR-125-PARTIAL-REMOTE-FLOORの遠方材質の系列。開扉後停止の同症状の通算は未集計 |
| FR-140-EXACT-FRAMING | 2026-12-10 | a717cc27は上の扉を開けた先に商品が見えたのに観測の一歩を出さず `goods` 停止 | 看板が切れて判定結果が空。TEST097の観測の一歩は商品の推定範囲がx143〜663に収まることを求め、右寄りの列でx742となりこの条件だけ不成立 | 保護マスクが商品とその上下左右だけで正確に説明できる場合だけ、左右の範囲を外した別判定を権利の付与と静止比較に追加。上方向の一歩では左右と上のHUDの元位置は旧画像でもHUD、下は `bottom+36<=315` で除かれるため、正式条件は保たれる。入店確認と現在PARTIALの遷移は旧判定のまま | 右寄り・左寄りの列で修正前3件Red→観測の一歩1回でGreen。説明できない保護・低い商品・低い保護・保護まで正確な低い商品・最上行なし・商品の変化は停止のまま。レビューP1で反例が権利付与を見逃す作りと判明し、権利なしと独立した画像後も一歩なしを確かめる形に修正。TEST097の範囲外の保護を拒否する既存assertを維持し、TEST097の反例7種も強い確認で再実行。一歩の後の処理は旧範囲のままで、実画像がなく未確認。実機未確認 | 今回1。FR-097-FRAMING-FULL/FR-102-CORRIDOR-FRAMINGの上方向framingの系列。同症状の通算は未集計 |
| FR-141-REFINED-LIGHTING | 2026-12-10 | 370077dcは左へ2歩の後、上への通路の票を3回退役し、84で `screen` 停止 | TEST124の同方向のrefined票の退役は、比較元83（before）→現在84に遠方のDIRT→FLOORとDIRT→STONEの両方を求めた。83と84はラベルが全て同じで照明の揺らぎ（signature）だけが違い、83→84は厳密な静止。元81→84はUNKNOWN | ラベルが1つも変わらない組も退役を認める。材質が変わる場合は従来どおり両方を要求。元sourceからの直接の静止証明・旧票の周期・退役後の独立証明と新しい拍の推定は維持 | 新しい `tests/test_native_refined_lighting141.py`（TEST124の手続きを継承し、既存のTEST124の試験ファイルは変えない）。ラベル不変の組が修正前Red→退役・独立した一歩のMOVEDまでGreen。現在の静止証明がない場合と、片方だけの材質の変化は従来どおり停止。TEST124の既存試験は合格。実機未確認 | 今回1。FR-124-REFINED-CURRENT-DATAの系列 |
| FR-141-SHOP-DIRT | 2026-12-10 | 5bd055a0は店の右の扉から入り3商品が見えたのに `screen` 停止 | 148で看板の右側が暗く判定は不明（FULL・UNKNOWN）。TEST101の観測の一歩の権利は、一歩先がFLOORであることだけが不成立。店内の暗い床 (−1,0)・(−3,0) をPerceptionがDIRTと読んでいた（ユーザー確認: 店内に土壁はない）。TEST139のdf877032でも同じマスがFLOOR/DIRTで揺れていた | 扉の枠（上下が金壁）から、一歩先がDIRTでも、同じ行がFLOOR/DIRTだけで反対側の金壁に閉じ、全商品がその間にあり、保護がなければ、観測の一歩の権利・静止比較・遠方DATAの関係だけで床とみなす。共有の判定と入店確認の更新・TEST124の引継ぎは変えない（df877032の流れを保つ） | 新しい `tests/test_native_full_shop_dirt141.py`（TEST101の手続きを継承）。修正前は観測の一歩の代わりにPAUSE（Red）→一歩のMOVEDと新しいjobまでGreen。保護・行の石/不明・開いた行・下の金壁なし・壁の外の商品・近い壁の奥の商品・一歩先が石/不明/扉/金壁・権利後の一歩先の材質の変化は停止のまま。権利後の遠方だけの変化（149相当）は新しいDATAのjobだけを始め入力なし。条件を1つずつ外したコードで各試験がRedになることを確認。右向きは画面の範囲の条件（左端143・右端663）で商品の行が成立せず実質使われない。受領した全337枚で新判定が働くのは148〜150とdf877032の158・159だけ。148で権利、149は遠方DATA、150は待機まで保存画像で確認。151以降は画像がなく未確認。実機未確認 | 今回1。FR-101-FULL-OBSERVEの系列（暗い床の誤認は新形） |
| FR-141-UPPER-CADENCE | 2026-12-10 | 8e4398edは上の扉から入りV2の経路でH1を出した後、下の商品を見に行かずに保留・`goods` 停止 | V2の親の期限は凍結の `base+period` で連続した拍を前提にする。実機ではH1後の静止画像の解析終了が目標+376.1msで、次の拍のNB（+372ms）を約4ms過ぎ、2歩目以降は1歩に2拍かかる。残り4歩の見通しが親の期限−80msを超え `upper_hold` | 連続リセマラ（campaign）の構成でだけ、V2の親の期限を `max(base+period, 最初の目標+10拍)` とし、従来の上限（sync・session/root・walk）をすべて適用、1回だけ凍結して延長しない。大きい親の期限はH2〜D3だけに使い、H1は従来の `min(親の期限, base+period)` の見通しのまま（独立レビューP1-1）。jobごとの期限は親の期限以下を求める形に変更し、各MOVEは従来どおり `reserve` でjobの期限内。それ以外の構成は従来値 | 実機の時刻を手続き的に再現した新しい `tests/test_native_upper_cadence141.py` が修正前Red（H1後に保留）→左右とも5歩MOVEDまでGreen。6歩目なし・5歩だけで商品なしにしない・延長なし・非campaignは従来値・H1が2〜5拍遅れたら従来どおり保留（修正前のcampaignでは出ていた）・rootで親の期限が切られる・jobの期限を過ぎたら次の歩なし（STALE）・campaignでもTEST125の弱い候補の観測継続と遠方の材質変化でのjob保持が成立。条件を外したコードで各試験がRed（`assessment≤job期限` とsessionの上限の2つは他の検査で同じ制限があり外してもGreen）。upper系の既存試験は変更なしで合格。実機未確認 | 今回1。FR-118-UPPER-VARIANT-AND-TIME（V2の初回1period配分）とFR-118-UPPER-POSTUNIT-PREPの系列。native契約§6とTEST118計画の「元Pを拡張しない」を今回の根拠で変更 |

build5020（CODE `ac557f86742fd8da6b7dba507fbdfefd2c188d96`、CI `48528488639`/#20）を、Release `test140-build5020` で固定配布した。build5019から変わったnativeは `NG2Controller.c` と `NG2Navigation.c`。CIのhostでTEST140の新試験11件と関連の8モジュールが合格し、IPAのビルド・compiler profile・来歴・Mach-Oの照合も合格した。公開前に、受領した全8run（TEST139を含む）の保存画像193枚で修正前後の判定を比べ、動きが変わるのは3か所の停止箇所だけだった（[実画像比較](plans/test140-device-stops.md#配布前の実画像比較)）。公開後に認証なしで取得し、HTTP 200、IPA 19,012,854 bytes・SHA `06eb449018298d6ed23e0eb32a24d0e5a0e00e3939cbb031ae2315cba51445bc`、source.zip 11,422,883 bytes・SHA `d3d40fbe29b2c269d07fc070aaed98c459bb70b5e7da8428661edc30d3856300`（`SHA256SUMS.txt` と一致）を確認した。IPAは44 entry・全4か所の `CFBundleVersion` 5020・bundle ID不変。sourceの全1386ファイルはCODEと一致する。iSHでは新しいフォルダ `~/necro-test140-build5020/` に展開する。iSH側のプログラムはbuild5019から変わっていない。iPhone上の改善は未確認。[ビルドと検証](https://github.com/shuhei0720/necrogold-automation/actions/runs/48528488639)・[公開](https://github.com/shuhei0720/necrogold-automation/actions/runs/48532132682)・[配布物](https://github.com/shuhei0720/necrogold-automation/releases/tag/test140-build5020)

build5021（CODE `36dcc027006d30a3e34a4e4d8e8d7cb102150961`、CI `48680306614`/#21）を、Release `test141-build5021` で固定配布した。build5020から変わったnativeは `NG2Controller.c` だけ。CIのhostでTEST141の新試験17件と関連の8モジュールが合格し、IPAのビルド・compiler profile・来歴の照合も合格した。手元の全体の回帰（242モジュール）はTEST140と同じ失敗だけだった。公開前に、受領した全14run（TEST139〜141）の保存画像337枚で停止Bの新しい判定を確かめ、働くのは5bd055a0の148〜150とdf877032の158・159だけだった（[実画像比較](plans/test141-device-stops.md#配布前の実画像比較)）。公開後に認証なしで取得し、HTTP 200、IPA 19,012,808 bytes・SHA `bddfe1494c33f20994c53bf2983433b6613112748c3e48e079919a5369566cab`、source.zip 11,447,145 bytes・SHA `65a8c252298f7f5204eef66e8d390cb0a3e332f23ef6577b1850e133628fda7e`（`SHA256SUMS.txt` と一致）を確認した。IPAは44 entry・全4か所の `CFBundleVersion` 5021・bundle ID不変。sourceの全1390ファイルはCODEと一致する。iSHでは新しいフォルダ `~/necro-test141-build5021/` に展開する。iSH側のプログラムはbuild5020から変わっていない。iPhone上の改善は未確認。[ビルドと検証](https://github.com/shuhei0720/necrogold-automation/actions/runs/48680306614)・[公開](https://github.com/shuhei0720/necrogold-automation/actions/runs/48684776682)・[配布物](https://github.com/shuhei0720/necrogold-automation/releases/tag/test141-build5021)

TEST142受領（build5021、2026-12-11）: RS完了は5回中1回。停止4件を系統に分類した（[計画](plans/test142-generalization.md)）。今回から [一般化優先の開発](development-flow.md) に従い、再発数を系統単位でも数える。以下の行は原因の記録で、対策は実装中（未確認）。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-142-MOTION-GENERAL | 2026-12-11 | be12f492は上へ実際に1マス進み金壁と扉が見えたのに `movement`。7a83a903は開いた扉に入る実際の1歩をUNKNOWN | 基本判定の固定条件。前者は位置合わせが明確（一致度0.08、2位との差0.76）でも暗所で模様のある画素267 < 300、後者は店内が一気に明るくなり画像全体の一致度0.51〜0.63 > 0.45 | 系統「移動判定」の一般規則を追加（[計画3.1](plans/test142-generalization.md)）: 9×9画素の区画ごとの位置合わせの多数一致。既存の判定がUNKNOWNのときだけ判断し、主人公と行き先が保護されていない床のときだけ。補助判定は足さない | 実画像コーパス（19run・308ラベル）で違反0・逆転0・改善16（be12f492 152→158/160/170、7a83a903 104→112を含む）、[単体](../tests/test_native_motion_consensus142.py)。実機未確認 | 系統: FR-140-CLEAR-MATERIAL-UNIT（照明で.46〜.49）からの再発。FR単位ではFR-140の対策の適用外。TEST153周1・2・4で暗い画面の2区画の再観測3（FR-154-TILE-REGISTRATIONで一般化） |
| FR-142-PASSAGE-RULE | 2026-12-11 | 044b302bはRS判断画像227の左上通路を候補にせず、RS12回で終了（ユーザー指定） | 既存の左通路判定5種がどれも入口(−3,−2)が明るいFLOORであることを要求。暗い入口はUNKNOWNで候補0 | 系統「候補検出」の一般規則を追加（[計画3.2](plans/test142-generalization.md)）: 壁の列の欠け（床か暗いマス）＋両隣の壁＋外側の通路の壁＋到達できる観測済みの床。暗い角はもう一方の列の通路でもありうるときは決めない。商品優先の条件は他の通路の仮説と同じ | 床の状態の受領画像335枚で変化は2枚（044b302b 227の左、574d16dc 243の上）だけで、どちらも次の画像で通路と確認。[単体](../tests/test_native_passage_rule142.py)。実機未確認 | 系統: FR-106-OBSERVED-LEFT・FR-106-SPLIT-LEFT・FR-109-DARK-SIDE-MOUTH・FR-120-UPPER-LEFT-CANDIDATE に続く再発 |
| FR-142-BEAT-SKIP-TEXT | ― | d56ff259は下へ1歩の後、左の票を3拍連続で取り消して `beat` | 最初の取消は223→224の移動判定（validation 11 MOTION）。その後、未入力の拍ごとにゲームが主人公の頭上へ「ビートスキップ」を表示し、(0,−1)が床とDIRTを毎拍行き来する | 変更なし。FR-142-MOTION-GENERALで223→224と224〜250の連続画像はすべて静止と判断でき、文字はすでに許容されている。どの再取得経路が退役したかは未特定のまま | 実画像コーパスで223→224が静止（改善）。実機未確認。次の実機ログで同じ取消を確認する | 系統: 文字やUIの重なり（FR-139・FR-140-BEAT-TRACK-ROW）。この文字は初観測。再発1（TEST158の1周目の2回目 aaffbd18: 文字が扉のマスの読みに重なり、停止としては初。FR-158-BEAT-SKIP-TEXT） |
| FR-142-SHOP-ENDCAP | 2026-12-13（実機未確認） | 7a83a903は3商品と価格が読め全部対象外なのに `goods` 保留 | 3つ目の右隣（右endcap）が暗く、4つ目がないことを証明できずcoverage incomplete（failure_flags 16）。これは正しい判定。止まった原因は、TEST101の「横の扉のマスから店内へ1歩入って見直す」権利の発動条件 `cycle_full_history` が入力履歴の並びを文字どおりに要求していたこと: (1) 開扉が入店の直前のeventであること（実機は間に送られなかった予約event 9が挟まった）、(2) 入店の移動判定がUNKNOWNであること（FR-142-MOTION-GENERAL以降この1歩は正しくMOVEDと確定し、build5025以降は入店を正しく読めるほど権利が発動しない） | ユーザー指示「見える位置まで移動しろ」（2026-12-13）。新しい権利は足さず、発動条件を上の扉（`cycle_cache_up_history`）と同じ2形にそろえた: 確定した入店（同方向へちょうど1マスMOVED）か、未確定の入店＋その前に実際に送った最後の入力が同方向の開扉（送られなかった予約は飛ばす）。加えて、背中側に商品が1つもないことを要求（レビューで検出: 商品が背中側でも外へ歩く穴が変更前からあった）。場所の証明（扉の枠・商品の保護・ROI・1歩先の床）、同じ画像、1回限り、静止証明、Ring、値は不変。見えない端は陰性にしない（[計画](plans/test144-entry-observation.md)） | 修正前のCでRed 14件（観測の1歩ではなくPAUSE＝実機と同じ症状）、商品が背中側の配置でRed 3件→ `test_native_entry_observation144` 20件を含む関連33件Green。関連回帰193 module・実画像コーパス308件は不変。独立レビューP0なし・P1修正済み（[記録](reviews/test144-entry-observation.md)）。実際のRingで「扉のマス→UNKNOWN→1歩→端が見えてNEGATIVE→RS」を確認。画像112は現在のRingでも実機と同じUNKNOWN/flags 16。7a83a903はトレース以前で制御全体の再生は不可。実機未確認 | 系統: 商品列の判定。「端が暗くて未確定」はFR-101-FULL-OBSERVE・FR-112-FULL-ACK・FR-124-FULL-SHADOW-CAPと同じ形で、当初の「初観測」は誤り。権利が発動しない停止としては今回1（7a83a903）。build5025の2回は別の原因で先に止まり未到達。1歩入っても暗い配置は未観測 |
| FR-142-CAMPAIGN-CLEAR-LIMIT | 2026-12-13（実機未確認） | 044b302bは候補なしでRS12回に達し、リセマラ全体が終了 | campaignは店の陰性→実RS後だけ次のrunへ継続する設計（TEST116）。nativeは `clear_search_limit` の引継ぎを許可済みだがcampaignは `native_limit` で終了し、外側の層（`sh run.sh`）は毎回場面を聞いてEnterを待つ | ユーザー指示「上限いらん」（2026-12-13）。一般規則を `necroprobe/field_session.py` の `boundary` に置いた: 周が予算の区切り（`native_limit`・`run_limit`・`escrow_quota`・`session`）だけで終わり、回収と照合が完了し、端末の入力が確定し（未確認の入力・送信中・画面の凍結なし）、全部の回が照合済みで、途中の回は全部が対象なしの確認、最後の回が端末の証明した引き継ぎか対象なしの確認なら、場面を聞かずEnterも待たずに次の周を始める。1つでも欠ければ今までどおり止まって聞く。nativeの各上限（1回のrunのRS12回・子16・root48分・LoopCtrlの1起動あたり128run）と契約は変えていない。区切りごとに記録の回収と照合が入り、128runに達するとLoopCtrlの再起動が要る（`run_limit` で続行するときに案内を表示） | 単体: Red（区切りで質問して止まる）→Green。受領した全14周回の索引へ規則を当てると、自動で続くのは044b302bだけで、実際の停止13周回は止まって聞く。実機未確認（次の実機で、区切りから次の周の開始までの時間を記録から測る）。`run_limit`・`escrow_quota`・`session` の終わり方は実機で未観測 | 初記録 |
| FR-142-REPLAY-TRACE | 2026-12-11 | 2026-12-10に約束した「停止時の記録の強化」と「配布前の制御全体の再生」がbuild5021まで入っておらず、ユーザーの指摘で判明 | 約束を作業項目として追跡せず、停止の修正の配布を優先した。TEST139〜142の停止解析は保存画像24枚と停止理由だけで、画像のない間の判定と制御の状態を推定で補っていた | 制御への全入力・観測ごとの判定と直後の状態・64観測ごとの内部状態を記録し、terminal recordに入れる（[計画](plans/test142-replay-trace.md)）。`tools/replay_trace.py` で時系列表示と再生。記録は診断専用で、他のrecordの取り分を使わない上限内に収め、収まらなければ省略して従来どおり保存する | C単体（28種の記録・入れ子・輪・保存状態・段階・容量）とmutation 6件の検出、合成worldの再生で不一致0件、変更前後の既存試験2082件の結果一致、Swiftの型検査の誤り一覧が変更前後で同じ。独立レビュー1周目（P0なし、P1 3件・P2 5件、[計画§9](plans/test142-replay-trace.md)）に対応: irregular runで保存状態が残らない欠陥を直し、150〜700コマのirregular runと輪が一周した700コマのrunを差0で再生。spoolの新ケース `terminal_trace_room` を手元Linuxで合格し、C変異5種とSwift変異4種を検出。2周目のP0（spoolがWireに依存し、spool単体をコンパイルするmacOS試験が失敗する）を直し、spool単体の組み合わせの型検査を手元の確認に加えた。CI #24でmacOSのRuntime試験が失敗（取消が先に届き制御が作られないケースに確認を置いた試験の誤り）。runを取り消さず自ら止まるケース `terminal_trace` に移し、macOS CIで実cycle runのterminal recordのトレース展開を確認する。実機の記録量と再生一致は未確認（TEST143で受領後に確認） | 初記録。約束の未実施として数える |

build5025（CODE `f3935cc7b5987da3b77d8acf438cc9cd0520caf8`、CI `48827370999`/#25）を、Release `test142-build5025` で固定配布した。build5021から変わったnativeは `NG2Controller.c`・`NG2Controller.h`・`NG2Navigation.c`・`NG2CycleSpool.swift`・`NG2Runtime.swift`。CI #24（build5024）はmacOSのRuntime試験の置き場所の誤りで失敗し、配布していない（FR-142-REPLAY-TRACE）。#25ではhostの全ステップ（一般規則・既存規則の証明・制御の再生トレース）と、macOSのspool・Runtime・handover128の全ケースが合格した。新ケース `terminal_trace` で、実際に開始したcycle runのterminal recordに、展開・長さ・hash・先頭（制御の作成）が一致するトレースがあることを確かめた（EVIDENCE `records=record-0001-terminal.json drained=true result=ok`）。公開後に認証なしで取得し、IPA 19,027,030 bytes・SHA `36efe39fc3f80970c787740908940ab9206cd6b721fb2ba81a93c4f50bab72b3`、source.zip 11,547,977 bytes・SHA `7ff9fe70c621a6eee6fbd916b6657eab44d48558c1f85910f61de464053a5487`（`SHA256SUMS.txt` と一致）を確認した。IPAは44 entry・全4か所の `CFBundleVersion` 5025・bundle ID不変で、トレースの識別文字列を含む。sourceの全1406ファイルはCODEと一致する。iSHでは新しいフォルダ `~/necro-test142-build5025/` に展開する（取得・照合・展開をこの環境で試し、展開先まで確認）。iSH側のプログラムはbuild5021から変わっていない。iPhone上の改善・記録量・再生一致は未確認。[ビルドと検証](https://github.com/shuhei0720/necrogold-automation/actions/runs/48827370999)・[公開](https://github.com/shuhei0720/necrogold-automation/actions/runs/48833087562)・[配布物](https://github.com/shuhei0720/necrogold-automation/releases/tag/test142-build5025)

TEST143受領（build5025、2026-12-12）: 2回とも商店の扉を開けた後に停止。今回から終了記録に制御全体のトレースが入り、2回とも開始から全部残り、開発機での再生がiPhoneの判断と全項目一致した（[計画](plans/test143-device-stops.md)、[実機台帳](device-tests/README.md)）。以下の対策は実装・単体・関連回帰・実画像/再生で確認済みで、実機未確認。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-143-PRICE-LINE | 2026-12-12 | e9430f70は左の扉から3商品（宝箱・マイナーズキャップ・トーチ）と価格が全部見えたのに `capture` 停止 | Ring（policy 19）は全部見えた・対象なしを作ったが、同じRingの陰性証明が「価格の上下の幅9px超」で却下し `KERNEL`。宝箱の価格は他より7px低く（sy+82..89）、宝箱の留め金の白1画素（sy+74、7行離れる）が価格の枠に入って高さ15pxになった。宝箱の識別（0.948/0.938）は閾値0.95にわずかに届かず | 系統「価格の行」の一般規則（[計画3.1](plans/test143-device-stops.md)）: 価格は窓の中の18画素以上のただ1つの行で、行sy+90までに終わり次の行が空き（その上の弱い行は商品の光沢。全policyの `price_witness` に共通）。3価格の並びは「1本の基線」か「2つが基線・1つだけFR-117の幾何で下（枠の下端sy+89..91）」を、Ring証明・Controllerの独立検証で同じ関数 `ng2_price_row_layout` で判定（coverage121の帯の検査2か所を置換）。coverage121の生成は「全部見えた」の前に自分の証明で確かめる（policy 137と同じ）。どのpolicyでも生成と証明の不一致は停止せず未確定（`NG2_RING_COV_CERTIFICATE`、診断専用）。窓・基線は不変 | [単体](../tests/test_native_price_line143.py)（Red7件→Green。独立レビュー後に3件を追加し親のコードでRed）。受領14run・43枚で変化は125だけ（KERNEL→完全陰性）。125のRingの結果を差し替えた再生で陰性の受理→PAUSE→リスタートへ。初版は窓を広げて別policyの判定を1件変えたため絞った。関連回帰の失敗集合はHEADと同一。実機未確認 | 系統: FR-100-SIDE-SHOP・105・106・109・117・118に続く再発（継承漏れ型は今回で3回目） |
| FR-143-TOP-RETURN | 2026-12-12 | 9866e2dcは上の扉の真下から扉を開け、商品が画面の最上端で切れて見えたまま `screen` 停止 | 最上端の行（y=−5）の商品表示が1マス左にずれて（195→197）戻った（199）。下の完全な行（y=−4）と保護は同じ。197は1回だけの再分類（job 2）に回り、199で戻った2列が新しい商品扱いになり、再分類を使用済みのためROUTE→停止 | 系統「上端の切れた行の揺れ」の一般規則（[計画3.2](plans/test143-device-stops.md)）: 同じ位置（同じ持ち主・level・入力数・移動数・リスタート数）で分類済みの分類元を再結合で置き換えるとき、その上端のITEM列を記録し、その列へのUNKNOWN/FLOOR/DIRT→ITEMを「戻り」とする。縮み（ALIAS）と戻りだけなら静止の確認を通す。未分類の列は従来どおり新しいjob。移動・入力・リスタート・新levelで忘れる | [単体](../tests/test_native_top_return143.py)（Redは実機と同じHELD・screen→Green。忘れる境界は白箱の4件で、境界を外した変異体が失敗）。新しいControllerで2回目を再生し、199より前は記録と全一致、199で停止せずjob 2のままSEARCHへ。上への1歩は単体で確認（再生は拍の再同期の画像がない）。実機未確認 | 系統: FR-101-TOP-ALIAS・106/107・115・116・123・125に続く再発 |
| FR-143-HTTP-TIMEOUT-39 | 2026-12-13 | 実機の報告ではなく基準の監査で発見: `tests/test_http_diagnostics.py` の時間切れの分類の試験が、追加した5a684a3（TEST044）から実機と同じCPython 3.9で一度も合格していない | `HttpTransport._error_kind` が `isinstance(exc, TimeoutError)` で時間切れを判定。3.9の `socket.timeout` は `TimeoutError` の仲間ではない（3.10から同じ型）ため、iSHでは接続の時間切れが `io_error` になり、起動前のschema読み取りの再試行（`RETRY_KINDS` に `timeout` はあるが `io_error` は無い）が効かず、表示も時間切れの文にならない | `(TimeoutError, socket.timeout)` で判定する（どの版でも同じ分類）。再試行の条件・回数・期限は変えない | 既存の試験が3.9でassertの不合格（`io_error`）→合格。3.13でも合格。[監査](validation/test143-baseline-audit.md)。iSH上の改善は未確認（時間切れが起きた回でだけ差が出る） | 系統: 起動・接続・前面。初出（3.9でだけ起きる型の違いは初）。同じ種類の見逃しを防ぐため、試験の規則に3.9で判断することを追記 |
| FR-143-RESIDUAL-REFERENCE | 2026-12-13（未解決。製品は未変更） | 実機の停止ではなく基準の監査で発見: 合成の世界 `tests/test_native_recovery_world.py` の2本（遅いカメラの東・鉄扉、左→上の曲がり）が、TEST142の移動判定の一般規則（b7dea6f）から商品へ届かず理由10で停止する | 一般規則は、カメラがまだ落ち着いていない途中の画像を「移動済み」と確認することがある（実画像で0.5〜1px手前の例を確認）。送信までに新しい画像が来なければ、その画像が次の入力の参照になり、落ち着いた後の画像は「動いていない」と読まれる（1px遅れた参照からの22例で、製品コアは静止22/22、次の移動の確認は扉の開き1/7・移動7/9）。入力は出るので、動けなかった扱いの安全な停止になる。旧規則は途中の画像を未確認とするので起きない | 未実施。2本は旧規則コアへ分離し、製品コアでの不合格を `tests/data/earlier_rules_on_product142.json` の `open` に理由つきで固定した（直したら一覧から外さないと試験が失敗する）。直すときは、確認に使う画像を落ち着いた画像に限るか、参照の更新を保証する一般規則として計画する（特例にしない） | `tools/real_corpus.py chain`（保管済み全21run、測れる19組）: 製品コアは保つ18・見失う1（3d4071caの入力10→12。参照が更新されない最悪の仮定）・誤り0、旧規則コアは保つ18・未確認1。対策後は見失う0かつ誤り0、合成の2本が製品コアで合格。実機は、理由10の停止の直前の確認が早い確認（入力から約300ms以内、次の画像と1px未満ずれる）だったかをトレースで確かめる | 実機0（build5025の2run、早い確認の後の5組は全て継続）。build5025より前のTEST142規則なしの版は対象外。他は不明 |

build5028（CODE `933d69e24833f6d2ef1dab7f1648e10d74f66689`、配布のworkflowの実行 `49054764771`）を、Release `test143-build5028`（id 480018232）で固定配布した（2026-12-13）。同じ実行の中で全試験（基準と相違なし）・Swiftの試験5本・macOSのビルドが成功した後に公開された。READMEのリンクから認証なしで取得して照合: `LoopCtrl.ipa` 19,033,807 bytes・SHA `fabbf022c227de19309d1380b4910340b66c34adadf42f8e24bba5b7dba7478c`（`CFBundleVersion` 5028）、`source.zip` 10,958,670 bytes・SHA `0a6ad9faf29d7663c3c2d4013d642af2b841cac2ece130ae2333fe231405db50`、`SHA256SUMS.txt` SHA `8ddc73ab302d7a943dae5d1c7218438b5a4251e9cfb14faa66a88ba5968b1ea9`。READMEの取得の手順も実際のReleaseに対して展開まで通した。build5027（実行 `49051915013`、CODE 04fa61f）は同じ製品だが、Releaseがタグの名前を外れて公開されたため配布に使わない（[経過](reviews/test143-foundation.md)）。FR-143の対策はどれも実機未確認。

build5029（CODE `ddaadc9badb4f72fecb59b2d22598f18f94faa46`、配布のworkflowの実行 `49061615232`）を、Release `test144-build5029`（id 480062283）で固定配布した（2026-12-13）。試し運転（実行 `49060485081`、cf6735e）と公開の実行のどちらも、全試験（基準と相違なし）・Swiftの試験・macOSのビルドが成功し、公開は宣言したタグで見つかった。READMEのリンクから認証なしで取得して照合: `LoopCtrl.ipa` 19,033,773 bytes・SHA `becfdbd0c4db779b5a0620df1977659765c6c16a5a5449670f4de1beb6f5fccb`（`CFBundleVersion` 5029）、`source.zip` 10,976,678 bytes・SHA `5cb80bf88dd95bf9e5287c41c716d01ecb33c99dbe0d36019542e9404dcbe016`、`SHA256SUMS.txt` SHA `fa4c22c72a70de72766f673c6d2f8ff4bfb144a9c22c1373b67afd2e4903ca53`。完全ソースの `NG2Controller.c` はリポジトリと同じSHA（`ce5758f5…`）で、区切りの自動続行も入っている。READMEの取得の手順も実際のReleaseに対して展開まで通した。内容はFR-142-SHOP-ENDCAP・FR-142-CAMPAIGN-CLEAR-LIMITの対策と、実機未実施のbuild5028の全部。どれも実機未確認。

TEST144受領（build5029、2026-12-13）: 3周・4回。商品の確認まで到達したのは1回（2周目1回目、左の扉から入って対象なし→リスタート→次の回へ自動で継続）。止まった3回は次の2系統。4回分のトレースは開発機の再生でiPhoneと一致（差0）。どちらも未修正。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-144-UPPER-TOP-VIEW | 2026-12-13（実機未確認） | 28b37d05（1周目）は上の扉の1マス手前で、店の商品3つと価格が画面の最上端の近くに見えたまま `goods` 保留。ca5cf993（3周目）も同じ配置で、追加観測の後に `screen` 停止 | 2回とも、主人公は開いた上の扉（原点の真上の金壁の間）の1マス下に立ち、商品の行（y=−4）の上の看板が画面の上端で切れて商品は「一部見え」（goods PARTIAL）。28b37d05はRingが行を読めず（row 0・flags 1）、制御はすぐポーズして保留。ca5cf993は追加観測（OBSERVE_MORE）中に、切れた最上端の行（y=−5）が商品として読まれたり消えたりして画面の変化と判定（`cycle_partial_comparison`→`cycle_failure`）。どちらも、扉のマスへ1歩上がれば行全体が画面に入る配置。Sceneは商品3つを5マスのITEMとして読んでいる | 一般規則3つ（[計画3.1](plans/test145-upper-view.md)）: 切れる帯は上の2行（y=−4だけの正確な行も「上へ1歩」の証拠）、分類し直す理由（最上端の行・遠くの材質）は足し合わせてよい、空の結果の権利の間も変わった静止画面は分類し直す。入力の権限・期限は増やさない | 変更前のCで実機の形がRed（保留・`screen`）→Green。受領トレースの再生で相違は止まった2か所だけ。関連回帰195 module後退0。y=−5を必須とした既存の拒否4か所はこの実機の形そのものなので正の試験へ移した。実機未確認 | 系統: 画面の変化の判定（上端の切れた行。系統別索引ではここ）／開扉・入店・店内の移動（上の扉の手前）。今回2（28b37d05・ca5cf993）。FR-143-TOP-RETURN・FR-112-UPPER-ENTRY・FR-139-PRICE-REVEALと同じ「上の扉・上端で切れた行」の形 |
| FR-144-ROUTE-OSCILLATION | 2026-12-13（実機未確認） | f0e3d501（2周目2回目）は商店へ向かう途中で右→右→上×4→下×2→左→右→上→下→左→右→上と行き来し（ユーザー報告「経路がおかしくなってウロウロ」）、15歩目の後に `screen` 停止 | world (1,−4)（壁のたいまつの真上の暗い床）の読みが53回中27回床・26回土と揺れ、理由8の経路の目標が読みごとに入れ替わって往復。最後はこのマスの土→床の変化で再検証が不成立になり `finish(SCREEN)`。当初の「土を掘らないと届かない」は誤り（ユーザーの指摘で拡大画像を確認） | 一般規則（[計画3.2](plans/test145-upper-view.md)）: 同じ階で床は土に変わらず、掘るのは1回。位置が確かな画像で床と土の間を3回以上行き来し、床が2回以上かつ3分の1以上のマスは、その階の経路選びでは床。場面の比較・移動・安全の確認は読んだまま | 変更前のCでRed（下へ戻る）→Green。記録の全入力の判断を再計算すると呼び出し840で確定し、以後は扉の下へ一定。成功した回の再生は全呼び出し同じ。関連回帰195 module後退0。実機未確認 | 系統: 移動判定（系統別索引でFR-108-UNSENT-ROUTEと同じ節。経路の選び直し）。今回1。FR-108-UNSENT-ROUTE（観測床の選び直し）と近い |
| FR-146-WALL-MATERIAL-BESIDE-DOOR | 2026-12-13（実機未確認） | 5e90fdaf（3周目）は商店の閉じた扉の右隣で、扉へ入る1歩を送る前に `screen` 停止 | 観測929→940でプレイヤーの真下の壁が土→石と読み揺れた（遠くの床1マスも床→不明）。扉への1歩を保つ規則（FR-121）は斜め後ろの1マスの土→石だけを認める特例で、真下は拒否していた | FR-121の特例を一般規則に置き換えた: 扉へ入る1歩の周り（3×3と扉の周り）で、土と石の間で揺れた壁は向き・数によらず変化に数えない（どちらの読みでも通れない壁で、1歩を開く・閉じる・塞ぐことがない）。床・不明への変化、何もなかった所の新しい壁、扉・金壁・商品・保護マス・商品の見え方の変化は従来どおり拒否 | TEST121の扉の試験に真下・2つの角・石→土の3通りを足しRed（3つとも理由17で停止）→Green。従来の拒否の試験から重複する2つ（2つの角・石→土）を移した。受領済み全トレースの再生で、新しく変わったのは5e90fdafの呼び出し940だけ。関連回帰196モジュール2,046件で基準からの新しい失敗0。iPhone上は未確認 | 同系統（FR-121-CLOSED-DOOR-PALETTE）の再発1 |
| FR-147-HEART-ROW-EVIDENCE | 2026-12-13（実機未確認） | 4a082f99（1周目）は上の扉から店に入り、商品3つと価格3つが画面の下寄りに全部見えているのに「一部しか見えない」のまま、上の扉の手前で見直す待ちの期限で `late` 停止 | 画像の読み取り（`ng2_merchandise`）と商品の判定の行の検出（`observe.c` とPythonの写し）が、行の外枠（左端−18〜＋90）を拍のハートの広い範囲 {405,321,485,414} と比べていた。証拠（3つ目の価格「3」は x410〜413）はハートが描かれる所（赤 x422〜472）にかかっていない | 外枠の検査をやめ、各商品の領域と各価格の白い画素（4画素広げる）が「隠れうる画素」（描かれる固定表示＝ハートは受領513枚で実測した形 {429,329,477,414}・{418,338,429,414}、と拍のマーカーの帯 y352〜）にかからないことで判定する（`ng2_goods_row_seen`）。カーネルは i386 の補助と同じファイルなので写しを持ち、試験で一致を確かめる。補助は zig 0.15.2 で作り直した（旧ソースで配布物と同一バイトを再現）。従来の方式と制御の箱の検査は広い表のまま | 合成の店で Red（PARTIAL・行なし）→Green。受領商品画像100枚で読み取りが変わったのは 4a082f99 の235〜266だけ（全部見えている）。実画像コーパスの逆転0、受領トレースの再生で変化なし、関連回帰で基準からの新しい失敗0。iPhone上は未確認 | 新規（同系統: FR-113-UPPER-HUD-VIEW・FR-123 のHUDに触れた探索枠）。2026-12-17: ハートの箱はFR-155-NO-HEART-NO-NAMESで外した（ハートは表示しない設定）。証拠の画素で判定する形は残る |
| FR-147-VISIBLE-EVIDENCE-NEGATIVE | 2026-12-13（実機未確認） | 964ac68b（2周目の最後）は右の扉の前で全商品が見え、商品の判定が不明（BOARD\|ROWS）のまま `goods` で止まる。4a082f99 も手順2の後は同じ形で止まる | 商品名が出ると右の看板に重なり、964ac68b では右の看板に明かりが届かず黒い。12通りの場面ごとの方式も121・122・123・137も引き受けず、2つの看板の方式が最後に不成立を記録しただけ | 場面ごとの方式をもう1つ足さず、どの方式も証明しないときに働く一般の証明（方式24）を足した: 観測行と別名、目印は看板の面と文字か商人、シーンは3つの品物マスちょうど、5マスの商品の領域は隠れうる画素にかからない、名前がアイコンの上端にかかる商品は自分の名前の行が見えている、その行で対象の名前が立ちうる範囲全体が見えている、各商品に明るい画素、3つの価格が共通の価格の並びの規則、両端の床の箱。制御が数値と自分のシーンを独立に検査する | 合成の店12件（目印2通りで陰性、目印なし・他の看板・対象5マス×揺れ・自分の名前の行が無い・縁取りの名前が対象に重なり自分の行がポーズで切れる・4つ目の品物・暗い商品・暗い端・シーンの食い違い・隠れうる画素・証明の改ざんで陰性にならない）Red→Green。差分レビューのP0（行が途中で切れた名前）を合成で再現しRed→Green。既存の試験2件は方式24が正当に置き換える条件として改めた（計画11.5）。受領商品画像で違反0、対象のスクリーンショットは候補のまま、対象なし13→26（4a082f99 の239〜263、964ac68b の123・124、2503ce6b の131・132）、制御も受け入れる。iPhone上は未確認 | 新規（同系統: FR-105-SIGN-FRAGMENT・FR-121-SPLIT-BOARD-AND-CAP・FR-123 の2つの看板）。2026-12-14: 名前の証明は商品名を表示しない設定（利用者）によりFR-152-VISIBLE-OFFERSで削除 |

TEST147受領（build5032、2026-12-13）: 4周・4回とも商品の確認の前後で停止（[計画](plans/test148-still-hold.md)、[実機台帳](device-tests/README.md)）。4回とも全体の記録で作成から再生し、iPhoneと一致。名前なしの4周目は名前による照合不足は出なかった。同系統の再発: FR-146-WALL-MATERIAL-BESIDE-DOOR・FR-140-BEAT-TRACK-ROW・FR-109-PARTIAL-REMOTE（待つ間の遠くの読み揺れ、系統「画面の変化の判定」）が周2・周4で、FR-113-UPPER-HUD-VIEW（上端の看板とポーズの印）が周3で、FR-147-VISIBLE-EVIDENCE-NEGATIVE（方式24の端のマス）が周4で再観測。以下は実装・単体・関連回帰・コーパス・受領トレースの再生まで。iPhone上は未確認。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-148-REBIND-QUIET-CELLS | 2026-12-13（実機未確認） | d4dade50（2周目）は上の扉の下で、商品の行が上端にある店を待つ間に `screen` 停止（呼び出し1583） | 基準159に対し162が、金壁の陰の斜め(1,-2)の床→土と遠く(-1,2)の床→土を読んだ。静止の規則（`cycle_partial_quiet_cell`）は斜めだけ、判定し直しの規則（`cycle_far_change_cell`）は遠くだけを認め、食い違った | 静止の規則が揺れと認めるマスは判定し直しでも拒否しない（理由が足し合わさるだけ、TEST144の上端の行と同じ）。揺れの許可を1つにまとめる案は既存の試験31件／10件（安全の前提を含む）を変えたため採らず、前提と1マスの規則を分ける別作業に残した（計画3節） | `test_native_hold_flicker148` で Red（SCREEN）→Green（新しい判定）。近くの床・行き先・金壁・商品・保護の変化は従来どおり止める。受領トレースの再生で1583が判定し直しへ変わり、他の受領runは変化なし | 同系統の再発1（FR-109/125/140の遠くの読み揺れの系列） |
| FR-148-PAUSE-BARS | 2026-12-13（実機未確認） | 5e085d32（3周目）は商品の行が上端の店で、取得159の画面の状態が読めず `screen` 停止 | 半透明のポーズの印が黄色い看板と商品名の上に重なり、棒が無彩色にならず、印の検出がしきい値の境目で落ちた（158は通過）。全受領保存画像では下の表示があって印が無いのはこの重なりの4枚だけ | 印の検出に、半透明の白い棒の性質（各行で棒の6列のうち5列以上が最小の色成分70以上、棒の間より20以上明るく、彩度は棒の間+40以下。18行以上、続けて外れるのは2行まで）を加えた（C と Pillow の基準実装）。従来の無彩色の経路は残す（9画素の断片などは従来の経路だけが認める） | `test_native_pause_bars148` で Red（状態0）→Green。既存の印の試験（TEST066/084/110、断片・ずれ・赤い棒・周りの雑音）は基準どおり。全受領保存画像745枚で変わったのは4枚だけ（隠れた4枚は21〜23行、他は9行以下）。商品のコーパス違反0、実画像コーパス逆転0。命令直後の切り替わりの11フレームは画像が無く未確認 | 同系統（FR-113-UPPER-HUD-VIEW、FR-066/084/110の印の断片）の再発1 |
| FR-148-NEGATIVE-SAME-GOODS | 2026-12-13（実機未確認） | 71e04293（1周目、名前あり）は取得177で対象なしと判定できたのに、判定中に届いた178を判定し直して不明になり `goods` で停止 | 178は商品・保護・金壁・扉が同じで静止、違いはプレイヤーの斜めの店内の床（土↔床）と遠くの壁だけ。`cycle_retry_relation`（足元の3×3を拒否）が再試行を止める印 bit 1 を立て、対象なしの後に `cycle_current_data_start` が178を判定し直した | 対象なしの証明は商品についての証明。後の画面が静止し、商品のマスと保護・金壁・扉・足元の十字が同じで、他の地形の読みだけ違うときは bit 4 を立てる。bit 4 は他の所では bit 1 と同じに扱い、対象なしの判定し直しだけはしない。bit 4 の後も届く画面を検査し、同じ商品の静止画面でなければ bit 1 にする（レビューP1-1） | `test_native_hold_flicker148` で Red（job 2 を開始）→Green（対象なしのままポーズ→リスタート）。地形だけの画面の後に動いた・新しい金壁の画面が来たら判定し直す（レビューP1-1の Red→Green）。新しい金壁・移動の可能性のある画面は従来どおり判定し直す。受領トレースの再生で1698の判定し直しが始まらず、1700でポーズ | 新規（同系統: FR-118 の現在の見え方の判定、FR-124/139 の判定し直し） |
| FR-148-THREE-PRICED-OFFERS | 2026-12-13（実機未確認） | 3b91ed43（4周目、名前なし）は右の扉から商品3つと値段3つが見えていたのに不明のまま、待つ間の読み揺れで `screen` 停止 | 方式24が行の外のマスに「明るい床」を求め、右の外のマス（74%が黒）で不成立（取得289/290） | 店は常に3つの商品を持ち（ユーザー、2026-12-13）、店の商品は値段とともに売られる。方式24は3つの商品と3つの値段を共通の値段の並びの規則で証明するので、行の外のマスには明るい床を求めず、商品の画素（明るい画素24未満）と見えている場合の値段の文字が無いことだけを求める（Ring と制御の検査）。暗いマスの商品は値段も出ないため、この緩和は3つの値段の証明があるときだけ | `test_native_visible_evidence147` で Red（暗い端で対象なしにならない）→Green。端に商品の画素・4つ目の値段があれば対象なしにしない。TEST147の「暗い端は対象なしにしない」2件を計画5節で置き換え、TEST122の試験の前提（端を黒くして不明）は端に商品の画素を置く形に直した。商品のコーパス違反0、対象なし27→36（新しい9件は全部「全部見えて対象なし」）、対象のスクリーンショットは候補のまま。289の判定を差し替えた再生で次の tick にポーズを予約 | 同系統（FR-147-VISIBLE-EVIDENCE-NEGATIVE）の再発1 |

TEST149（[計画](plans/test149-shop-interior-and-flicker.md)）: TEST148受領（build5033）で利用者が見た3周の停止（周1 `movement`、周2・周3 `screen`）と、TEST146〜148で続く同じ系統の停止を、系統の規則で直す。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-149-SHOP-INTERIOR | 2026-12-13（実機未確認） | 3f681f37（TEST148の3周目）は上の経路の待ちで、店内の床 (-4,0)・(-3,0) が床→土と読み揺れ、静止の検査が拒否した（遠い (8,2) と合わせて `screen`）。TEST147の1・4周目、TEST141の5bd055a0、TEST139のdf877032も店内の暗い床を土と読んでいた | 画像の判定は暗い床を土と読むことがある。店の中に土壁は無い（ユーザー、TEST141と2026-12-13）のに、その事実を画像の判定に持たず、TEST141で扉の行の1経路だけの特例（`cycle_full_shop_dirt141`）を足していた | 画像の判定（`ng2_analyze_rgba`）で1つの関数 `ng2_shop_interior_floor`（共有ヘッダー）: 商品が見え、金壁と商品のマスが張る長方形の幅がちょうど7マス（店の幅）で両端の列に金壁があり、長方形の内側に金壁が無いとき、内側（境界を除く）の土を床にする。石・金壁・扉・商品・不明・保護は変えない。真ん中の列の商品の行より上（商品のマスが無いときは真ん中の列の全部）は店主と体力の表示の列で、変えない（独立レビュー P1-3: 店主は商品の2つ上に立ち、受領の店のある全runで土と読まれていた。店主のマスへの一歩は攻撃）。2回当てても同じ。Pythonの写し（`shop_navigation.scan`）も同じ。制御は受け取った読みのまま（本番の画面は全部画像の判定を通る。取り込みにも当てる案は合成の試験35件が変わり本番は同じなので取りやめ）。再生ツールに記録の画面を今の読みに直す `--reread` を追加。TEST141の特例は消した | `test_native_shop_interior149` と TEST141 の試験（画像の判定が送る画面に直した）で、関数を何もしない形にすると8件の assertion が Red→実装で Green。CとPythonの一致（手続き的な地図400）、境界・幅6/8・片側の金壁なし・内側の金壁では変えない。店主の列（商品の上・商品のマスが無いとき全部）は土のまま（Red 2件→Green）。TEST141の試験は特例なしで合格し、特例の行の条件だけを固定した4件を計画5節の理由で書き換えた。受領記録の異なる画面2458のうち長方形が成立するのは145（幅7より広いものは無い）、土を床にしたのは772マス。商品のコーパス変化0、実画像コーパス逆転0。全受領トレースの再生（`--reread`）で変わるのは3run（4a082f99・3b91ed43は後の停止の時刻と理由が変わるだけ、3f681f37は遠い (8,2) で同じ停止＝規則2で扱う）。店主の列を除いた後は、3b91ed43は記録と同じになり、3f681f37の最初の違いは規則2の停止（1432）だけ（店主の列の読み直しによる1391の違いが消えた）。`--reread` なしの再生は変化0（特例を消しても受領の記録は同じ）。関連回帰278モジュールで新しい失敗0 | 同系統（FR-141-SHOP-DIRT、FR-148-REBIND-QUIET-CELLS・FR-148-NEGATIVE-SAME-GOODSの店内の床の揺れ）の再発3。特例を系統の規則で置き換え |
| FR-149-STILL-VIEW | 2026-12-13（実機未確認） | 3f681f37（TEST148の3周目）は上の経路で次の一歩を予約した後、遠い (8,2) の床→不明（と店内の2マス）の画面で `screen` 停止（呼び出し1432） | 上の経路は1回だけ取り直す。取り直しの後の静止の検査は完全一致か TEST122/125 の個別の許可だけで、遠い地形の読みの違いで止まった。同じ形の停止は待つ間の関係ごとに個別の許可で直してきた（FR-062〜FR-148の約50件） | 1つのマスの規則 `still_view_cell`（保護は同じ、足元と行き先の3×3は変わらない、それ以外は不明・床・土・石の間だけ。金壁・扉・商品は構造）を、店で待つ間に止まる所の全部に当てる: 上の入口の静止、上の経路の取り直しの後、現在の見え方のデータへの切り替えの後、FULLの観測の待ちとデータの後。予約した一歩を送る直前の検査（上の経路 `upper_begin_static`、FULLの観測と現在の見え方の送信、移した見え方の予約 `cycle_transferred_static124`）も同じ規則（独立レビュー P1-1: 観測の時だけに当てると、遠い読みが続くとき止まる所が送信に移るだけ）。差が遠い地形の読みだけなら同じ見え方として続ける。新しい判定をする所はそのまま。全関係への一律の適用（既存の試験60件が変わり、合成の世界が商品に届かない・扉や足元や前提つきの許可を外す）と待つ間の関係だけの適用（24件）は採らなかった（計画4節） | `test_native_still_view149` で、上の入口の遠い地形の読み（Red: 一歩なし）→一歩、上の経路の取り直しと予約の後の遠い読み（Red: `screen`）→予約のまま（Green）。遠い読みが送る直前まで続く場合（上の経路・現在の見え方の2回の証明・FULLの観測の店の壁と遠い読み・移した見え方の2回の証明）、旧は送信で `screen` か予約なし（4件 Red）→一歩を送る（Green）。足元・行き先の3×3の変化、遠くの新しい金壁・扉は従来どおり止まる。既存の試験の変化は1件（計画5節の理由で書き換え）。関連回帰203モジュールで他の新しい失敗0。全受領トレースの再生（`--reread`）で変わるのは3f681f37だけで、1432の停止が予約の継続になる。記録の続き（138→139の画面は同じ遠い読み）で予約した一歩をその送信可能時刻に送ると、旧は `screen`、新は送信（レビューの指摘で確かめた） | 同系統（画面の変化の判定・静止中の揺れ）の再発。系統の規則を止まる所に一本化。TEST159（build5044）で同系統の再発3（周1 da867cbe・周4 da9e919e は保護された商品の隣のマス、周2 5706366f は通った扉のマスの扉→床）。規則の穴として FR-159-ITEM-NEIGHBOUR・FR-159-PASSED-DOOR で規則そのものを広げた |
| FR-149-DARK-VIEW-STILL | 2026-12-13（実機未確認） | 0e738230（TEST148の1周目）は上の扉を開ける入力の後、上の店が明るく見えたが、移動の判定がどの画面でも不明（呼び出し1020〜1197）で `movement` 停止 | 開ける前の画面が暗く、TEST142の区画の一致で比べられる区画が3つだけ。3つとも動いていないで一致し他のずれへの票は0だったが、4区画以上を求める条件で不明 | 閉じた扉へ向かう入力（カメラは動かない）で、比べられる区画が3つで全部が動いていないで一致し、他のずれへの票が無いときも「動いていない」（扉が開いた）とする。他のマスへ向かう入力では、プレイヤーが動いた画面でも画面に固定された内容の3区画が動いていないに票を入れうる（独立レビュー P2-8）ので4区画以上のまま。扉の読みが開いた入口の誤読でも、mask はプレイヤーの周りを除くので、3区画の0票は世界の内容が動いていないこと（独立レビュー2周目 P2-4、誤読の扉の受領画像が来たら移動のコーパスにラベルを足す）。動いたの判定は従来どおり4区画以上 | `test_native_dark_view_motion149` で扉へ向かう暗い画面の3区画（Red: 不明）→動いていない・扉が開いた（Green）。床・不明・土へ向かう3区画は不明（扉に限る前の形で Red）。3区画の1マスのずれは不明のまま、2区画・1区画が食い違うときは不明。全受領実画像の移動判定コーパスで違反0、TEST148の版との差0（扉に限る前は改善1: 044b302b 272→273の静止。扉へ向かう入力ではないので元の不明に戻った）。受領トレースの再生で1060に扉が開いたと解決（以後は実機が先に止まったため比べられない）。関連回帰247モジュールで新しい失敗0 | 同系統（FR-142-MOTION-GENERAL の暗所の区画一致）の再発1。TEST153周1・2・4で比べられる区画が2つの再観測3（FR-154-TILE-REGISTRATIONで置き換え） |
| FR-149-SIGN-INTERPOLATION | 2026-12-13（実機未確認） | 918eaf95（TEST148の2周目）は商品3つと看板が見えていたのに、取得128〜130の商品の判定が不明のままで、再試行の後に停止 | 方式24の目印（看板の文字 .94/.95 か店主の顔）が両方不成立: 文字は基準の位相の間にあり、線の片側が中間の明るさ、反対側に1画素広がった（IoU .892）。店主の顔は .846。さらに真ん中の商品の上端の白い光沢（3×3）を、名前が商品を覆う白とみなした | 看板の文字の照合（`relative_glyph_auth121`、方式19/20/24で共通）: 基準の線の画素は暗いか、暗い画素の隣の中間なら文字（文字の無い中間の明るさの面を文字としない: 独立レビュー P1-2）、基準の外は語全体で同じ片側に1画素の広がり（その先は暗くない）と中間の画素を数えない。名前の判定（`visible_name147`）: 商品の上端の白が4×4の中に収まれば光沢 | `test_native_sign_glint149` で、位相の間に描いた看板（Red: 不明）→対象なし、名前を消した表示での商品の光沢（Red: 不明）→対象なし（Green）。両側に太った文字・光沢より広い白い筋は従来どおり不成立。既存の文字の否定例（隙間を埋めた12画素・文字の欠け・違う文字・背景）と、名前が対象を覆う全高さの試験は変更なしで合格。文字の無い中間の明るさの面・まばらな黒点つき・線を中間の明るさだけで描いたもの（レビュー P1-2、Red: 対象なし）→不成立（Green）。文字の外の中間の画素も数える形は受領の「対象なし」8枚（TEST139〜146）を不明に戻したので採らない（基準の位相の看板でも線の両側に中間の画素がある。文字の間を中間で埋めた面はTEST149の前の測り方でも成立する、以前からの性質）。全受領画像の商品のコーパスで違反0、不明→対象なしが9枚（全部「全部見えて対象なし」のラベル）、対象のスクリーンショットは候補のまま。周2の記録で129の判定を差し替えると次の拍でリスタートのポーズを予約し、130で止まらない。関連回帰123モジュールで新しい失敗0 | 同系統（FR-121の看板の相対の照合、FR-147-VISIBLE-EVIDENCE-NEGATIVE）の再発。2026-12-14: 名前の証明の例外の4×4の光沢はFR-152-VISIBLE-OFFERSで削除（看板の文字の規則は残る） |
| FR-149-SHOP-WALL | 2026-12-13（実機未確認） | 918eaf95（TEST148の2周目）の商品の再試行の待ちで、店の左の壁 (-6,3) が不明→扉と新しく読めた画面（取得130、呼び出し1093）を再試行の関係が拒否し `screen` 停止。受領の記録で店で待つ間の店の壁の読みの違いは87件（金壁→不明22、金壁→土18など）。連続する2画面で数え直すと92件で、規則5が揺れとするのは27件（土→金16、不明→金7、不明→扉2、床→金1、扉→金1）。残る65件（金→不明22・金→床11・金→土8、商品の見込みのマスの出入り16など）は変化のまま（独立レビュー2周目 P1-4） | 店の壁の読みの違いを全部「構造の変化」として止めていた。店の扉は1つ、木の扉は開けたら閉じない、鉄の扉は通り過ぎると閉じる（ユーザー、2026-12-13）。店の壁は実際には変わらず、変わりうるのは入った扉が閉じることだけ | 共有ヘッダーに店の長方形 `ng2_shop_box`（規則1と同じ長方形。上下の行は金壁3つ以上で壁）と店の壁 `ng2_shop_wall`（両端の列と壁の行）。待つ間の1マスの規則（`still_view_cell_in`）で、店の壁のマス（足元と行き先を除く）が金壁でない読みから不明・金壁・扉・土・石に変わるのと、開いた（床の）壁のマスが閉じた読みになるのは揺れ。金壁を失う読みは変化のまま（商品の証明の拒否を保つ。受領で最も多い壁の揺れはこちらで、待つ間に止まる所へ来れば従来どおり `screen` で止まる。金壁の消失のうち商品の証明に関わらない形を分けるのは別の計画）。壁のマスが新しく床と読めるのは壁の読みではなく、足元と行き先の3×3の外では他のマスと同じ遠い地形の読み（TEST149の前と同じ）。商品は壁の読みではない（両端の列に一部の商品の見込みのマスが入りうる）。商品の再試行のデータの関係（`cycle_retry_data_relation`）と期限の再試行の関係（`cycle_retry_relation`、独立レビュー2周目 P1-2: 待ちの間に断ると止まる、周2と同じ停止がこの経路に残っていた）も同じ規則で、壁の読みの違いは次の画面の再試行になる。再試行の関係で断ると立つ印は判定中の陰性の判定し直しにも使われる（TEST148）ので、判定中の陰性は店の壁の読みの違いでは判定し直さず前の画面の証明のまま進む（3周目 P1-1、受け入れた。店の外の新しい金壁・扉では従来どおり判定し直す）。`test_native_shop117` は書き換えず、価格の店の画面に店の外の金壁を足して TEST117 の境界を試し続ける（計画5節）。同じ商品の見え方の関係（`cycle_same_goods_view`）は変えない。Pythonの写し（`_shop_box`・`_shop_wall`） | `test_native_shop_wall149` 13件。CとPythonの長方形と壁の一致（手続き的な地図）。FULLの観測の待ちで壁の読み (0,-3)→扉・(0,-4)→金壁・(0,-2)→土（Red: 止まる）→一歩、通り過ぎた開いた壁 (-3,1) が扉・金壁に閉じる（Red: 止まる）→一歩、再試行で壁の扉・金壁（Red: 止まる）→新しい判定の仕事（Green）。旧の制御で4件Red。期限の再試行の待ちで壁の扉（Red: `screen`）→再試行の仕事（Green、2件）。判定中の価格の店（TEST117）で壁だけ違う画面: 不明は後の画面で再試行（Red: 止める）、準備済みのポーズは取り消し判定し直しは次の画面（Red: すぐ判定）、陰性は前の証明のまま（Red: 判定し直し）、店の外の金壁では判定し直す（守り）。守り（止まる＝理由17を確かめる）: 金壁の消失（床・不明・商品・扉へ）・金でない壁のマスの商品・壁の外 (4,-3) の扉・足元の変化。金壁の消失を揺れにする変異は4件で検出（強める前は1件）。商品を壁の読みにする変異は保護の一致の検査が先に断るので検出されない（守りが二重）。関連回帰274モジュールで新しい失敗0。全受領トレースの再生（`--reread`）で変わるのは918eaf95の1093（記録17→再生1）で、周2の130で止まらない | 同系統（FR-121-CLOSED-DOOR-PALETTE、FR-146-WALL-MATERIAL-BESIDE-DOOR、FR-148-REBIND-QUIET-CELLS の壁の読みの揺れ）の再発。店の構造の事実を1つの規則にした。TEST159周2（5706366f）: 壁の読みから床への変化（通った扉のマスの扉→床、足元の隣）を断って停止。FR-159-PASSED-DOOR |
| FR-150-STILL-IN-PLACE | 2026-12-14（実機未確認） | TEST149の周2〜4（15be5dd6 `goods`・04278dc3 `screen`・69c439a0 `beat`）は、どれも階の始め（タイム 0:04〜0:07）に、止まっているのに移動の判定が不明のまま。周4は静止の確認の待ちが期限切れ、周3は通路の元の画面の証明が不成立、周2は上の経路の静止の確認が不明で一歩を取り消して1回だけの取り直しに入り、判定が不明で停止 | ゲームは階の始めの部屋の床にモードの説明文を書き、数秒でフェードさせる（世界に貼り付き、止まっていても濃さが変わる）。松明の明かりもちらつく。その場で変化する区画がどのずれにも一致せず、TEST142の区画の合意の「有効な区画の半数以上」に届かない（周4: ゼロに14〜16票／有効32、他は2票以下。周3: 9票／20） | `block_consensus_motion`（`NG2Navigation.c`）: 「ずれゼロ」の結果に限り、半数の分母を「いずれかのずれで一致した区画」にする（どのずれでも一致しない区画は、その場で変化していて、静止の証拠にも移動の証拠にもならない）。最多票4以上・次点の2倍以上は同じ。動いた（1マス）は従来どおり全部の有効な区画の半数以上。区画の比べる範囲に画面に固定された表示は無い。ただし動いた画面でも繰り返す模様の区画はゼロに一致しうる（受領で最大17/35）ので、ゼロを守るのは次点の2倍以上・keptの半数以上と、送った一歩の判定窓（ACKの後・目標+80ms以降）。残る危険（その場の変化が動きの区画に偏る場合、1画素未満の動き）と受領での大きさは[計画](plans/test150-floor-start-text.md)3節。補助判定は足さない | `test_native_still_in_place150` で、止まった画面の区画の大部分がその場で変化する（Red: 不明）→静止（Green）。守り: 同じ変化で動いた画面は静止にならない、3区画しか残らない画面は不明、繰り返す模様の壁で動いた画面は静止にならない（2倍の条件）、keptの半数に届かないゼロは不明（半数の条件。2つとも条件を外した変異でRed）。TEST142・TEST149の移動の試験は変更なしで合格。全受領画像の移動のコーパス（受領の事実のラベル766件・40回）で違反0・逆転0。受領のアプリが動いたと確かめた一歩113組（TEST143〜149）で判定の変化0。周4の待ちの画面25枚と周3の取得178が静止。全受領トレースの再生（`--reread`）で、以前の版の記録の違いはTEST149の前と同じ、変わるのは周2（1513で下への一歩が取り消されない）・周3（止まった1780で進む）・周4（待ちの始まりの983で静止）。静止の照明/パレットの合成の対をUNKNOWNと前提するTEST103〜117の補助判定の試験9モジュールは、TEST142の手順どおり一般規則を外したコアのコピー（`tests/native_layers.py`）で変更なしに実行し、製品のコアでの違い133件（すべて前提のassertで、安全の否定ではない）を `tests/data/earlier_rules_on_product142.json` に列挙。製品のコアの非推移の2試験（`test_native_nontransitive142`）は雑音を元の画面と同じ濃淡の幅に強めた | 同系統（FR-142-BEAT-SKIP-TEXT: 取り消しの連続とビートスキップの文字、当時は一般の判定で足りるとして変更なし）の再発。TEST148の0e738230（扉を開けた後）にも同じ説明文が出ていた。周2の止まり方（取り直しの判定が不明で止める）はFR-150-UPPER-RETRY-UNKNOWNに未解決として記録 |
| FR-150-UNSENT-STILL-VIEW | 2026-12-14（実機未確認） | TEST149の周1（f9c7b377 `capture`）は、階の始めの説明文の間に一歩の取り下げと予約し直しが続いた後、最後の一歩（命令15、取得115から）をアプリが窓（10ms）の0.79ms後に送ろうとして送らず（complete(0)、送信の開始なし）、期限を過ぎた未送信の回復が断って `capture` で止まった（呼び出し1104） | 期限を過ぎた確実未送信の回復（`recover_unsent_continuous_scene`、FR-063-UNSENT）は、元の画面と最新の画面の地形の完全一致を求めていた。止まっていて（115→118の移動の判定は静止）判断も同じだったが、遠い2マス（(-4,2)・(4,4)）が土→石と読み揺れていた。アプリが送れなかったのは、一歩の公開（窓の97ms前）の後に届いた取得118の処理が窓の時刻（窓の開始の2.3ms後に観測を確定）と重なったためとみられる（推定。アプリの待ち行列の時刻は記録に無い。受領の一歩の送信256回で窓を逃したのはこの1回） | `NG2Controller.c` の回復: 元の画面と最新の画面を、TEST149の1つのマスの規則（`still_view_tiles`、足元と行き先の3×3・保護・金壁・扉・商品は同じで、遠い地形の読みの揺れだけ違ってよい。店の箱がある画面では店の壁の項（FR-149-SHOP-WALL）も含む）で比べる。同じ判断・画像の移動0（BLOCKED）・送信の開始なし・期限・同期の予算（12秒）は従来どおり。規則に合わない違いは従来どおり静かな接近（`unsent_quiet_approach_scene`）だけ。通路の一歩（TEST076）も同じ（通路の窓の中の観測は前から遠い読みで止まらない。通路の前提は変えない）。店の入口を開けた後の一部見えの一歩（TEST093）も同じで、店の壁の項まで含む。取り下げた後の待ち（TEST065）は、地形の違う画面ではこの分岐に届かない（観測が先にSCREEN）。新しい補助判定・予算は足さない | `test_native_unsent_still150`: 公開の入口で、窓の開始の2.3ms後の観測（遠い1マスの読みの違い）で一歩が生きたまま、期限後のcomplete(0)（Red: CAPTURE）→回復して次の拍の新しい一歩（Green）。守りを1つずつ切り分けた試験（指紋だけ動いた画面・通路の行き先の3×3・判断が変わる読み。それぞれ条件を外した変異でRed）と、足元の3×3の変化・遠い金壁/扉/商品・動いた画面は回復しない（旧コードと同じ）。通路の一歩でも遠い読みの揺れ（Red: CAPTURE・SCREEN）→回復。一部見えの一歩でも遠い読みの揺れと店の箱の壁の読み（Red: LATE）→回復、遠い金壁は回復しない、壁が扉と読めると止まる。`test_native_passage_unsent076` の変わった証拠の遠いマスの1件は、近いマスの変化に置き換えた（[計画](plans/test150-floor-start-text.md)5節）。`test_native_unsent_continuous` は変更なしで合格。全受領トレースの再生（`--reread`）で、周1は1104で回復して記録の終わりまで止まらない。他の記録の違いはFR-150-STILL-IN-PLACEと同じ、引き継いだ回は全部同じ | FR-063-UNSENT（窓を越えた確実未送信の回復）の、地形の比べ方がTEST149の静止の規則にそろっていなかった所。引き金（階の始めの説明文による読みの揺れ）はFR-150-STILL-IN-PLACEと同じ系統で、その再発として数える。アプリの処理の重なりで窓を逃すこと自体は残る（[計画](plans/test150-floor-start-text.md)の7節） |
| FR-150-UPPER-RETRY-UNKNOWN | 2026-12-14（未解決。製品は未変更） | TEST149の周2（15be5dd6 `goods`）: 上の扉から入った後、上の経路の静止の確認が不明で一歩を取り消して1回だけの取り直しに入り、取り直しの判定が不明（商品の行が拍の棒の帯にかかる）で止めた | 上の経路は、取り直しを1回に限り、その判定が不明なら止める作り。周2の引き金（階の始めの説明文による静止の証明の失敗）はFR-150-STILL-IN-PLACEで直り、再生で周2は止まらない。本当の変化（敵が見えた等）で取り直しが起き、行が帯にかかる店なら同じ止まり方が残る | 未実施。行が帯にかかる上の扉の店では、商品の側へ進めば行が上がる。それだけで止まった受領が出たら、安全な継続（取り直しの判定が不明でも商品の側へ1歩進む）を一般の規則として計画する（[計画](plans/test150-floor-start-text.md)7節） | 受領のトレースで、上の経路の取り直しの判定が不明で止まった回を数える（引き金が静止の証明の失敗か、本当の変化か） | 実機1（周2、引き金は別に直した）。以後は未集計 |

TEST151（[計画](plans/test151-one-press.md)）: TEST150受領（build5035）で止まった2回（周1・周2とも `screen`）と、再生で見つけたTEST148周4の `screen` を、送る前の保持の一般の規則で直す。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-151-ONE-PRESS | 2026-12-14（実機未確認） | TEST150の周1（e515eca8、呼び出し2397）と周2（c557279e、呼び出し2051）は、階の始めに3歩進んだ後、左への一歩を拍の前に予約したまま `screen` で止まった。左のマスは歩ける床で、上の土壁の側面が立体的に重なって見え（利用者が確認）、読みが床と土の間で揺れていた。周1は地面の記憶（TEST144）で床とみなしたマスへの見に行く一歩（理由8）で、生の読みは土。周2は掘る一歩（理由6）で、次の画面で行き先が土→床。TEST148周4（9347146f）は扉へ向かう床の一歩（理由7）が遠い読みの揺れで2回出し直され（SAME）、予算（chain 2）を使い切って `screen` | 送る前の静かな保持（`quiet_gate_scene`）が一歩の種類と材質ごとの特例だった: 見に行く一歩は行き先が2つの画面とも床（TEST072）、掘る一歩は閉じた金の扉の2マス手前で行き先が2つの画面とも土（TEST079）、扉へ向かう床の一歩（理由7）は保持なし。保てない一歩は予約し直しへ回るが、予約し直しは生の床の行き先（`safe_step`）を求めるので、掘る一歩も土と読める床への一歩も作れず止まり、作れても遠い揺れのたびに予算を使う | 1回のキー入力の規則（`NG2Controller.c` の `route_step`・`same_press`）: 床へ歩く一歩と同じ目標へ掘る一歩は同じキーの1回の押下で、どちらが起きたかはACKの後の変位が決める。入口の外の経路の一歩（理由6・7・8、行き先が床か土）は、2つの画面がTEST149の1つのマスの規則で同じ見え方、行き先がどちらの画面でも床か土（保護でない）、画像の移動0（行き先の土→床の `TERRAIN_OPENED` もずれ0なら同じ）、選び直した一歩が同じ押し方（同じ向き・同じ目標。理由8は目標が動いてよい）なら、同じ一歩（同じID・拍・期限）のまま保つ。TEST072の見に行く床の一歩とTEST079の掘る一歩の特例を置き換え、TEST113の閉じた扉の1マス手前の床の一歩で遠い石の読みを拒む制限（独立レビュー P1-1）と、この場面でのTEST071の掘る一歩の取り下げも、この規則が先に決める。送る前の遅い回復（TEST111）は元の前提（理由8の床の一歩・行き先が2つの画面とも生の床・完全に同じ選び直し）を自分で持つ。予約し直し・送る直前の確認・ACKの後の確認・予算・期限は変えない | `test_native_one_press151`: 旧コードで26件失敗→新コードで合格（どの扉へ向かう掘る一歩も遠い揺れで保つ、掘る一歩の行き先が床と読める、歩く一歩の行き先が土と読める、地面の記憶の床が土と読める中の一歩。4方向、ACKの後に移動・掘りを数える）。守り（新旧同じ）: 行き先の石・不明・扉、足元と行き先の隣、保護、金、動いた画面は保たない。`test_native_dirt_ticket079` の否定2件（開いた扉・遠い目標）は新しい試験の肯定へ移した。押し方の比較の配線: 遠い石の読みで選び直した一歩の目標・規則・向きが変わる3盤面は保たない（比較を外した変異でRed）、近いマスの変化は同じ向きのSAMEで出し直す。遠い変化で予約し直しを起こして予約し直し自体を試す既存の試験（6モジュールのクラス・制御の35件・TEST118の2件）は、保持の規則だけを外した試験用のコア（`without_one_press_core`）で変更なしに実行し、製品のコアでの違い（すべて予約し直しの前提のassert）を `tests/data/earlier_rules_on_product142.json` に列挙。全受領トレースの再生で違いは16回: 止まった2回の所と、14回で旧コードが同じ向きに出し直した所を同じ一歩のまま保つ所（記録の次の命令は14回とも同じ向き）。実機で確かめた移動の画像の対のうち行き先が土の3組は3組とも移動と判定 | FR-079-DIRT・FR-072-OBSERVE（送る前の保持の特例）と FR-144 の地面の記憶の場面の、同じ系統の再発。TEST148周4は当時未解析で、再生で同じ系統と分かった。実機1（TEST150の2回）＋再生1（TEST148周4）。規則の範囲の外の通路の一歩（理由10）の行き先の床↔土はTEST156周2（FR-156-PASSAGE-GROUND） |


TEST152（[計画](plans/test152-general-rules.md)）: TEST151受領（build5036）で止まった5回（周1 `capture`、周2・周4・周5 `screen`、周3 `goods`）を、拍・金・押し方・商品の行の一般の規則で直す。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-152-GOLD-BAND | 2026-12-14（実機未確認） | TEST151の周2（ecc10bdc）は階の始めに一歩も動かず `screen`（取得251）。壁の松明が拍ごとにちらつき、金の読みの山がおよそ12〜13取得ごとに1〜5取得続けて不定の帯（100〜134）に上がった（取得203〜251の11枚） | 最初の一歩の前の再取得（FR-113-PRETICKET-REACQUIRE）が、帯の画面のたびに拍の当てはめを取り消して取り直しを始め、取り直しの間の次の帯の画面で止めた。帯の画面は金について何も決めない（対象なしでも候補でもない）のに、変化として扱っていた | `NG2Controller.c` の `uncertain_gold_frame`: 通路を歩く間、入力を始める前（state 0・1）に、最後に受けた画面より後の新しい画面（重ならず、FRESH以内）で、ほかに新しいことの無い不定の金の床の画面（`uncertain_passage_floor`: 床、商品も金も不明、山100〜134、足元が床、金壁・商品・保護のマスが無い。レビューP2-3で、受けた画面と静止の見え方の規則（TEST149 `still_view_tiles`、自分と予約の行き先の3×3は同じ）で同じことも求める）は、画面として採らず、拍の標本にせず、予約も当てはめも取り消さない（捨てた数を数える）。FR-113の再取得（`start_prefirst_scene_reacquisition`・`retained_prefirst_candidate`）を削除して置き換え。金・商品・保護・重なり・始めた入力・リスタートの意図の間は従来どおり。FR-091の階の始めの再取得とFR-107の凍結は残す | `test_native_gold_band152`（7件）: 旧コードで3件失敗（1件は周2と同じ `screen`）→新コードで合格。帯の画面5枚の後も当てはめが残り次の一歩が出る、13取得ごとのちらつきで最初の一歩の前に止まらない、一歩の間と予約した一歩・最初の一歩の予約の下の帯。守り: 重なり・金のマスは `screen`、商品・保護は `partial goods`、始めた入力はACKの規則、近いマス・行き先の周り・遠い扉の変化を見せる帯の画面は `screen`（静止の見え方の規則の前のコアで3件Red）、遠い地形の揺れは捨てる。`test_native_initial_uncertain113` の前提（帯の画面で取り消す）を置き換え（当てはめの無い側の assert は全部残す）。再生（build5036と最初の相違を比較）: 周2は帯の画面で止まらない（取得226から捨てる）。TEST146 4a082f99 も取得64の帯の画面を捨てる | FR-113-PRETICKET-REACQUIRE（置き換え）・FR-107-INITIAL-FADE・FR-119-TORCH-CURRENT-FLOOR と同じ照明の系統。実機1（TEST151周2） |
| FR-152-PASSAGE-PRESS | 2026-12-14（実機未確認） | TEST151の周4（9a0bbc99）は3歩の後、通路へ近づく上への一歩（理由10、行き先は見えている床）を予約したまま `screen`（取得381）。敵が動いて経路の目標が (-1,-1)→(-2,-1) に変わった（利用者:「敵に追われててもいつも通り動かないとダメ」） | 予約した通路の一歩を確かめ直す所（TEST119の元の画面の証明、送る前の保持、tickのFRESHの比較、begin）が判断の全体（目標の座標まで）の一致（`same_choice`）を求めた。理由8（FR-072）と理由6・7・8（FR-151）は同じ押下の関係を持つが、理由10はその外だった | `same_passage_press`: 通路へ近づく2つの判断（理由10、どちらも床へ）は向きが同じなら同じ押下で、遠い目標は動いてよい。`same_step`（`same_choice` か同じ押下）を、元の画面の証明・送る前の静かな保持・送れなかった一歩の回復・tickのFRESHの比較・beginで使い、`same_continuous_action` も同じ押下を含む。一歩自身の安全（`safe_step`・保護・金・商品・移動）は毎回の画面で確かめる | `test_native_passage_press152`: 目標のマスを消して目標が動く盤面で、旧コードは `screen`→新コードは同じ一歩を保ち2歩目へ。守り: 向きが変わる判断は経路の待ちへ回る（切符は残さない）。`test_native_controller` の判断の比較の変異の試験は `same_choice` の範囲の述語を数えるので、`same_passage_press` を範囲の外へ置いた（動作は同じ）。再生（build5036と最初の相違を比較）: 周4は止まらない（呼び出し3885）。ほかに4本（TEST147〜150）で、同じ押下で目標だけが動いた所の一歩を保つ | FR-072-OBSERVE・FR-120-WAIT-ROUTE-OBSERVATION・FR-151-ONE-PRESS と同じ系統（予約した一歩と選び直した一歩の同一性）。実機1（TEST151周4） |
| FR-152-SOURCE-MEMO | 2026-12-14（実機未確認） | TEST151の周1（bd314a8e）は5歩の後、通路の一歩（命令31、元の画面の証明つき）をアプリが窓に間に合わず送らず（begin から7.6ms後に未送信の完了の報告）、その報告で `capture`（呼び出し3169） | begin が、観測で計算済みの「元の画面からこの画面への移動の判定」（`ng2_motion`）をもう一度計算した（iPhoneで4.5ms）。同じ2つの画像と向きの純粋な計算を、tick・beginごとに繰り返していた | `passage_source_motion`: 元の画面（作った後は変わらない）からある画面への移動の判定を、画面のバイト列と向きが完全に同じときだけ保ち、tick・beginは計算し直さない（計算し直した結果と常に等しい）。元の画面の証明の他の条件は変えない | `test_native_passage_press152`: begin での移動の判定の計算は0回（規則の前のコアで1回）、新しい画面のバイト列では観測で計算し直す。`test_native_clear_stationary095` の begin の段階の故障の注入は計算し直さないので効かない（基準では既に superseded の不合格）。再生: 周1は begin の最初の違い | FR-117-DEV-BEGIN-COST・FR-118-UPPER-BEGIN-COST・FR-120-PARTIAL-BEGIN-PROOF と同じ begin の費用の系統（場面ごとの証明の写しは、この形の一般の保持で置き換えられる候補。今回は変えない）。始めた入力（state 2）の未送信からの回復が無いことは別の候補。実機1（TEST151周1） |
| FR-152-VISIBLE-OFFERS | 2026-12-14（実機未確認） | TEST151の周3（668f5951）は上の扉で3商品（巻物・片眼鏡・シャベル）と看板2つ・店主が見えたのに判定が不明のまま店の判定を保持して `goods`（取得136〜138）。周5（04a9b0d3）は看板1つの店で3商品（短剣・太鼓・ハート）が見えたのに判定が不明のまま `screen`（取得129〜137、呼び出し1451） | 見えている証拠だけの陰性の証明（方式24）が3か所で成り立たなかった: 黄色の巻物を看板の場所の外の看板の部品と数えた（周3）。商品名は表示しない設定（利用者がTEST148の周4から設定）なのに、名前が商品を覆う場合の証明（TEST147）が残り、シャベルの上端の白い輪郭を名前の白とみなしてその商品の名前の行を求めた（周3）。太鼓の白いばちの先（白18画素未満）を4つ目の値段とみなした（周5） | `NG2Ring.c`: R1 看板の色の部品が1つの商品のマスの中に収まれば、その商品で看板の外の部品と数えない（`visible_anchor147`）。R2 名前の行を探さない（利用者 2026-12-14「商品の名前はひょうじしない」）。商品の上の白はその商品自身の画素として掃引と証人が判定し、証明書は名前の箱を持たない（Ringの証明書の検証と制御の証人 `cycle_visible_numbers147` は名前の箱があれば拒む）。TEST147の名前の証明（`visible_name147` ほか）とTEST149の4×4の光沢の例外を削除して置き換え。R3 値段は全部の方式で白18画素以上（`price_witness`。TEST143の値段の行の規則）。埋める規則（レビューP1-1、`visible_cover152`）: 商品の範囲の観測の白・看板の色の黄色・白の周り2画素の暗い輪郭を対象で埋めたとき、どれかの商品の置き場所（中心±2画素、上端 sy+24〜37）で対象らしさが .80 以上なら方式24は証明しない（対象の一部が覆われた画面を対象なしにしない。build5036にもあった黄色の穴も閉じる） | `test_native_visible_offers152`（11件）: R1〜R3と守り（看板の外の黄色、値段の白を持つ4つ目の列、対象自身の光沢は0〜9画素のどの持ち上がりでも対象のまま、名前の箱を持つ証明書は2つの検証が拒む＝変異で各1件Red、対象の上の白5種・黄色2種と白い文字は2つの行・持ち上がり0〜9の全部で陰性にならない＝埋める規則の前のコアで104件Red、平らな黄色は不明・字の線のある巻物は対象なし。輪郭・黄色・規則の各部分を外した変異で各Red）。名前を表示する前提の試験（TEST147・TEST149の5件）は名前の無い前提へ置き換え、対象を守る試験（どの持ち上がりでも・一時停止の横でも対象のまま）は名前を描かない合成画像で残した。商品のコーパス（208枚、build5036と比較、埋める規則を入れた最終のコア）: 違反0・欠け0、対象は候補のまま、対象なし60枚（build5036は45）。新しい対象なし15枚は全部が3商品と値段の見える対象外の正解（周3の136〜138、周5の130〜136、TEST139〜143の5枚。うち3枚は名前の判定を外した分）。移動のコーパス（766ラベル）: 違反0・逆転0 | FR-147-VISIBLE-EVIDENCE-NEGATIVE・FR-148-THREE-PRICED-OFFERS・FR-149-SIGN-INTERPOLATION・FR-143-PRICE-LINE と同じ方式24の系統。実機2（TEST151周3・周5） |


TEST153（[計画](plans/test153-unsent-reissue.md)）: TEST152受領（build5037）で止まった周1 `capture` と、周2 `escrow_quota` の区切りの表示を一般の規則で直す。周3（d0355e1a、`movement`、下を送った後に動かず）は利用者の判断で対象外（「3周目多分ミスったから無視して」。操作の誤りの可能性）。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-153-PASSAGE-REISSUE-UNSENT | 2026-12-15（実機未確認） | TEST152の周1（a11211e4）は通路を2歩歩いた後、3歩目（上、理由10）の一歩をアプリが窓に間に合わず送らず（begin なし、complete(8,0)）、`capture`（呼び出し1448）。この一歩は送る前の更新（TEST115/119）で同じ時刻に出し直した切符（命令7→8、出し直しの数1）で、窓の開始の約1.8ms前に始まった観測の後ろでアプリの送信が待った | 期限を過ぎた確実未送信の回復（`recover_unsent_continuous_scene`）の通路の分岐が、出し直した一歩（`continuous_chain_count`>0）を除いていた（TEST076の前提「探索の静かな保持は出し直しを作らない」）。TEST115/119から通路の一歩も出し直すので前提が成り立たない。他の回復の条件（静止の規則・同じ判断・移動0・安全な一歩）は全部成り立っていた | 期限を過ぎて送っていない通路の一歩は、どの入口（complete・tick・観測・begin）でも、出し直した一歩（SAME・FRESH）でも、出し直しの待ちでも、期限後の回復が決める。通路の分岐の出し直しと待ちの除外を外し、精細化した元の画面の証明（送る時の証明）は期限内だけ求める（通路の外と同じ。特例が3つ減る。後の2つはレビューの指摘P1-1・P2-2）。出し直しの予算（chain≤2・run≤8）、通路の前提、静止の規則・同じ判断・strict BLOCKED・送信の開始なし・期限・同期の予算、UNKNOWN無再送は変えない | `test_native_passage_reissue_unsent153`: FRESHとSAME（実機の経路）の出し直しの窓を逃した後の4つの入口と、待ちのまま期限を過ぎた一歩を、旧コードは `capture`/`late`/`screen`（Red）→新コードは回復して次の拍の同じ向きの新しい一歩。守り: 送って UNKNOWN の一歩は終了、動いた画面は回復しない。再生（build5037のコアと受領の全トレースTEST146〜152を比較）: 違いは3本で全部この規則（周1は1448で止まらない。TEST149 04278dc3・TEST151 9a0bbc99 は記録の後の仮の続きで `late` が回復に変わる） | FR-063-UNSENT・FR-076-PASSAGE・FR-150-UNSENT-STILL-VIEW と同じ送れなかった一歩の回復の系統。引き金（観測と窓の重なり、受領のMOVE271枚で窓を逃したのは3枚）は FR-152-SOURCE-MEMO と同じ。送った（state 2）一歩の complete(0) は契約の対象外のまま。実機1（TEST152周1） |
| FR-153-BOUNDARY-NOTICE | 2026-12-15（実機未確認） | TEST152の周2（630116a9）は4回とも商品を確認して対象なしでリスタートした後、5回目の保存場所の予約（244MiB）を断られて店のポーズで止まった（`escrow_quota`、設計どおり）。iSHは「自動周回が停止しました」と表示し、約5.5分の回収の後で初めて「自動で次の周を始めます」と表示した（利用者:「商品見えてるけどリスタートせず停止」） | 区切りで止まった時の表示が区切り以外の停止と同じ文で、回収の後に自動で続くこと（FR-142の規則）を回収の前に言わなかった。予約を断った条件は記録に無いが、iPhoneの空き約1.28GBが5回目に要る約1.25GBとほぼ同じで、空き容量と判断した（利用者が整理して約15.6GB） | `sh run.sh`（field_session）は子へ `NECROPROBE_CONTINUES_AT_BOUNDARY=1` を渡し、子（campaign116）は自分で周を始めた実行で、停止理由が区切り（`escrow_quota`・`run_limit`・`native_limit`・`session`）・端末の入力が確定・画面の凍結なしなら、区切りの範囲の全部・回収する回数・全部の回を確かめられれば自動で次の周を始めること（できなければ回収の後に場面を聞くこと）・触らずに待つことを回収の前に表示する（「不具合ではありません」とは言わない。レビューの指摘P1-2）。それ以外は従来の表示。自動で続けるかの判断（`boundary()`）と保存の予約の量は変えない | `test_boundary_notice153`: 区切りの4つの理由の表示と範囲、入力が未確定・画面の凍結・区切り以外は従来の表示、campaign116.run を試験用の端末で動かして自分で始めた周だけが区切りの表示（回収だけの実行と環境変数の無い実行は従来の表示）、field_session が子へ環境変数を渡す、値は '1' だけを認める。FR-142の `escrow_quota` での自動の続行は、TEST152周2→周3で実機で初めて動いた | FR-142-CAMPAIGN-CLEAR-LIMIT・FR-116-CAMPAIGN-COLLECTION-BARRIER・FR-127-STORAGE-REFUSAL-DETAIL と同じ周回の区切りの系統。封をした回にも244MiBの予約を回収まで残す見積り（端末上の実使用は1回あたり約40MB）は残り（計画5節）。実機1（TEST152周2） |

TEST154（[計画](plans/test154-dark-view-and-doorway.md)）: TEST153受領（build5038）で止まった6周を全部、4つの一般の規則で直す。原因と対策は利用者に確認済み（2026-12-15・12-17）。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-154-TILE-REGISTRATION | 2026-12-17（実機未確認） | TEST153の周1（95baf744）は木の扉へ上の一歩で実際に1マス動いたのに、周2（3c215a8c）・周4（20a43abc）は鉄の扉を開ける一歩（カメラは動かない）で、どれも8回とも移動不明の `movement` | 暗い画面で9×9画素の区画のうち比べられるのが2つだけ。2つとも正しいずれ（周1は1マスの移動、周2・4は動いていない）で一致し他の票は0だったが、区画の一致（TEST142）は4区画、TEST149の例外も扉へ向かう入力の3区画を求めた。区画の数を下げるだけでは、繰り返し模様や画面に固定された内容の少数の区画の一致（TEST150レビュー1・TEST149レビューP2-8）と区別できない | タイルの地図をカメラの2つ目の位置合わせにする一般規則: 両方の画面で分かる壁と床（床・石・土。金・扉・商品は比べない）が、あるずれで16マス以上・違い1割以下、2マス以内の他の全部のずれで違いが4分の1を超えるなら、地図はそのずれで位置が合う。区画が4未満でも、比べられる区画が2つ以上で全部一致・他の票0・地図が同じずれで合えば、そのずれを採る。TEST149の扉の3区画の例外はこの規則に置き換えた（特例が1つ減る）。動いた判定は従来どおり行き先が保護されていない床 | `test_native_tile_registration154`（8件）: 周1・周2/4の形、4方向、地図が決められない・区画と食い違う・1区画や反対の区画・既知のマスが少ない・違いが多いは不明のまま。全受領実画像の移動のコーパス（56回・1028ラベル）で違反0・TEST153の版からの逆転0・新たに決まる19（周1の96→104〜114の移動5、周2・4の扉の開き、TEST148の0e738230の静止3を含む）。受領の再生で周1は942、周2は1303、周4は1330で解決。実機未確認 | 系統: 移動判定（暗い画面）。FR-142-MOTION-GENERAL・FR-149-DARK-VIEW-STILLの再発3（TEST153周1・2・4）。TEST155周1で再発1（他のずれの票、FR-156-COMPETING-VOTEで一般化） |
| FR-154-DOORWAY-STEP | 2026-12-17（実機未確認） | TEST153の周3（987ee76b）は鉄の扉を開け、商品の行が一部（PARTIAL）のまま、扉の中への一歩を予約した直後に取り下げ、次の一歩の時には扉が閉まって `screen`（呼び出し1941）。利用者:「鉄の扉は放置したら閉まるから入らないと」 | 一歩は最も早い拍N+2に予約した（判定と入力の準備の後で最初の拍。拍は失っていない）。送る直前の画面（1818）で遠い壁のマスの読みが変わり、一部の商品の関係が新しい判定を求め（商品の確定、native契約10節の商品優先）、一歩を取り下げた。1拍の遅れで鉄の扉が閉まった | 利用者が承認した商品優先の例外（2026-12-15、木の扉も同じ 2026-12-17）: 確認された扉の開きの後、その扉の中への送っていない一歩は、元の判定の画面に対して画像の動きが厳密に0で最新の画面からの判断が同じなら、一部の商品の画面が変わっても送る。商品は入った後で判定し直す。開けた扉のマスは必ず床（利用者）なので行き先の条件は足さない。商品の確定が既にある・FULLの行・動いた画面・違う判断・開けた扉への一歩でない・送った後は従来どおり。対象の候補を保持し自動購入しない | `test_native_doorway_step154`（5件、変更前2件Red）: 周3の形で予約した一歩を送る、予約の前の変化でも遅れない、開いていない・動いた画面・FULLの行は従来どおり。それ以前の一部の商品の試験12件はこの規則で前提が変わり、層のコアで元のまま合格（前提の層）。受領の再生で周3は1818で予約のまま。実機未確認 | 系統: 開扉・入店・店内の移動（商品優先との順序）。鉄の扉が閉まる停止は初観測 |
| FR-154-PARTIAL-STILL-VIEW | 2026-12-17（実機未確認） | TEST153の周6（f18f3d60）は木の扉が開き商品が一部（100・50）見えた後、`screen`（呼び出し1703） | たいまつで照らされた店の金壁のマス（行き先の横）を基準の画面で扉、後の画面で金と読んだ。一部の商品の関係（`cycle_partial_quiet_cell`）だけがTEST149の1つのマスの規則でなく、それ以前の個別の一覧で判断していた（TEST149の適用の漏れ）。一部の行は店の箱（幅7）を作れず、店の壁の規則も使えなかった | 一部の商品の関係も1つのマスの規則（店の壁の読みを含む）で比べる。古い一覧は全部が遠い地形の読みで規則の中に入り、金で守られた斜めのマス（TEST097）だけを前提つきの許可として残す（特例が6つ減る）。一部の行の店の箱: 金と商品のマスの幅が7未満で片方の端の列だけに上下の行の間の金（横の壁の金）があれば、その列が横の壁で店は反対側へ6マス先まで（扉の脇・上の壁の角の金は横の壁にしない。制御だけ。Perceptionの店内の規則は全体の箱のまま） | `test_native_partial_still_view154`（8件）: 周6の扉→金の読みで観測を続ける、店の他の壁の読み、遠い地形は同じ画面、金を失う・行き先・店の外の金は止まる、横の壁が無ければ箱は無い、箱の断り（両端・内側の金・幅・上の行）と扉の脇の金（レビュー）。既存の試験の書き換え2件（計画4節）。それ以前の一部の商品の関係の試験は前提が変わり（規則cで29・規則bで12）、層のコアで元のまま合格。受領の再生で周6は1703で続く。実機未確認 | 系統: 画面の変化の判定（静止中の揺れ）。FR-149-STILL-VIEW・FR-149-SHOP-WALLの適用の漏れ（再発1、TEST153周6） |
| FR-154-GOLD-GROWTH | 2026-12-17（実機未確認） | TEST153の周5（bfa745a8）はRS2回の後、一歩も動かず `no_path`（利用者:「一歩も動かず停止」） | 左の金・扉・金の型の通路の待ち（GOLD）が、金が1つしか読めなかった最初の画面（呼び出し415）を基準にし、以後の静止した画面（427〜）は金が2つと扉で、同じ金にならず期限（3秒）で経路なし | 足元が床の静止した画面が、基準の金を全部保ち、壁の読み（不明・土・石）のマスに金を足すだけ（保護は変わらない）なら、同じ場所がよく見えたもの。次の静止した画面がその金と同じなら待ちを終え、その画面を基準にする。基準と同じ金の画面も従来どおり待ちを終える（1画面の金の揺れで基準を変えない、レビューP1-1）。元の期限は変えない。金を失う画面、床・扉・保護されたマスの新しい金はよく見えた画面にしない | `test_native_gold_growth154`（7件、変更前3件Red、揺れの2件はレビューで追加）。受領の再生で周5は427をよく見えた画面とし438で待ちが終わり、1003で一歩を予約。実機未確認 | 系統: 地形と候補の検出（通路の待ちの金）。基準の画面の金が少ない形は初観測 |
| FR-155-HALO-READING | 2026-12-17（実機未確認） | TEST154の周1（8e515475、取得350〜352）・周2（9c97445d、248〜251）は3商品と値段が見えているのに判定が不明のまま `screen`。周6（22ca7858）の取得122も同じ形 | 方式24（見えている証拠の陰性の証明）が、行の商品の下と両端のマスの読みが床であることを求めた。そのマスは暗い・覆われる・落ち着く途中で、たいまつの下や右端が不明に読めた | 方式24は行の3つの商品のマスと保護の周りの形を従来どおり求め、行の下と両端のマスの読みは求めない（Ring の `visible_scene147`・制御の `cycle_visible_scene147`）。証明は行の画素（3商品・3値段・共通の値段の並び・端に商品の画素が無い・対象らしさの埋める規則・隠れうる画素）に立つ | `test_native_visible_halo155`（3件、変更前Red）、`test_native_visible_evidence147` の書き換え（行の周りの読みは証拠でない）。商品のコーパス（TEST150以降の109枚、古い試料は利用者の指示で外した）で違反0、陰性15→32、対象は候補のまま。実機未確認 | 系統: 商品列の判定。FR-147-VISIBLE-EVIDENCE-NEGATIVE・FR-148-THREE-PRICED-OFFERSの条件の残り（再発3: TEST154周1・2・6） |
| FR-155-NO-HEART-NO-NAMES | 2026-12-17（実機未確認） | TEST154の周3（369d5f7f、取得333〜341）は3商品と値段が画面の下に見えているのに判定が不明のまま `screen` | 隠れうる画素の表に拍のハートの箱が残り、画面の下の商品の行が証拠を隠しうるとされた。ハートと商品名は表示しない設定（利用者、「だから心臓とか商品名とか出さなくしたって前言ったやんけ」）なのに、ハートの箱（表・金の読み・Navigationの石の規則）と名前の前提（指輪の判定の名前の探索と拒否、TEST137の方式23）が残っていた | ハートの箱を Ring・iSH の補助・Python の写し・金の読み・Navigation から外す（固定表示は6つ、拍のマーカーの帯は残す）。指輪の判定（TARGET_ONLY）は名前を探さず、名前による拒否を削除。方式23を削除し番号は欠番。古いバンクの方式・拍の抽出の除外・ABIの検査は変えない。補助は zig 0.15.2 で作り直した | `test_goods_row_evidence147`・`test_overlay_table147`（ハートの無い表、周3の形の行）。周1の条件だけを外したコアでは333〜341が不明のままで、ハートを外すと陰性（切り分け）。商品のコーパスで違反0、移動のコーパス（262ラベル）で違反0・逆転0。`test_native_hud_unit090` は削除した規則だけの試験で削除。`test_native_target_only095` の名前の探索だけの試験1件を削除。実機未確認 | 系統: 文字やUIの重なり。FR-090-HUD-STONE・FR-147-HEART-ROW-EVIDENCEのハートの部分は退役。名前はFR-152-VISIBLE-OFFERSの残り（再発1: TEST154周3） |
| FR-155-STILL-FRAME | 2026-12-17（実機未確認） | TEST154の周6（22ca7858）は一歩の後に商品が見え、取得123を判定元にして不明のまま `goods` | 取得123は一歩の開始から284ミリ秒（完了の報告は275ミリ秒）で、カメラのスクロールの途中だった。商品の判定の最初の結び付けが、一歩の後の最初の画面を静止か確かめずに使った | 一歩を送った後は、その完了の後に撮られ、直前の画面（完了の後のもの）から画像の動きが厳密に0の画面が来るまで商品の判定を始めない（`still_note155`、一般の入口と待っていたFULLの行、一歩の後に判定する入口・下・上・全体の枠の段階4の経路）。待つ間は一時停止を予約しない（レビューP0-1）。一歩の後でない画面は従来どおり。構造体の末尾に項目を足した（保存する状態 779064→802992） | `test_native_still_frame155`（経路と静止の試験、変更前Red）。一歩の画面で結び付ける従来の制御の試験は規則3を外した試験用の写し（`tests/native_layers.py` の `without_still_frame`）で続け、製品のコアでの違いは `tests/data/earlier_rules_on_product142.json` に列挙した。受領の再生（TEST150〜154の22本）で新しく変わる所は全部この規則で、どれも次の静止した画面で結び付ける。実機未確認 | 系統: 画面の変化の判定（動いている画面）。FR-114-CURRENT-FULL-VIEWの直接静止の考えを最初の結び付けへ広げた。初観測 |
| FR-155-STEP-FRAME | 2026-12-17（実機未確認） | 実機の停止ではない。FR-155-STILL-FRAMEの試験で、静止した画面で結び付けた後のFULLの枠の続きが一時停止（PAUSE）になった | 一歩の記録と判定の画面を照合する検査が、一歩の画面と判定の画面が同じ番号であることを求めていた。静止を待つと判定の画面は一歩の画面より後になりうるので、一歩の後の続き（入った後の再判定・上の扉の拍と材料・早いFULLほか）が断られた | 利用者が承認した一般規則（「いいよ」2026-12-17）:「判定の画面は、歩いた結果の画面か、それ以降で入力がなく動いていない画面ならよい」。照合の9か所を一つの規則 `step_frame155`（一歩が判定の区切りのままで、一歩の画面の番号が判定の画面以下）にした。規則3を外した試験の写しでは同じ画面を求める。一歩の画面と同じ時点の基準（通路・`unit_capture`・拍の証明）は変えない | `test_native_still_frame155` の照合の試験（9か所それぞれ、1か所ずつ同じ画面の照合に戻すと失敗、変更前のコアで7件Red）。受領の再生（22本）で結果は同じ。実機未確認 | 系統: 判定の画面の同一性（FR-155-STILL-FRAMEの結合）。新規 |

TEST156（[計画](plans/test156-competing-vote-and-first-beat.md)）: TEST155受領（build5040）で止まった周1 `movement` を移動判定の一般の規則で直し、利用者の依頼で最初の一歩を早める（「最初の一歩がちょっと遅い」「今までも含めて遅いから改善できたらしたい」）。原因と対策は利用者に確認済み（2026-12-19）。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-156-COMPETING-VOTE | 2026-12-19（実機未確認） | TEST155の周1（c30d5c52、RS3回・6歩）は店の扉の2マス下で上への一歩（MOVE 18、取得167→173〜185）が実際に1マス動いた（174から扉が真上）のに、8回とも移動不明の `movement` | 暗い画面で1マスのずれで比べられる3区画は全部一致し、タイルの地図（壁と床29マス、違い0）も同じずれで合った。左へ2マスのずれでだけ比べられる区画が1つ、繰り返しの土の模様でそこで一致し、FR-154の「他のずれに票が無い」条件で不明のまま | 地図が1つのずれで合う（2マス以内の他の全部のずれで4分の1を超えて違う）なら、地図は別の整数マスのずれを否定するので、その票を不明の理由にしない（`block_consensus_motion`）。否定には、そのずれでも地図の比べるマスが16以上（位置合わせと同じ最小、TEST140の競合の規則と同じ考え。レビューの指摘で追加）。マスの途中のずれの票・選んだずれで合わない区画・最良が2番目の2倍（TEST142）は従来どおり不明 | `test_native_competing_vote156`（9件、変更前Red。細い通路の地図で2マス横の票は不明のまま）。移動のコーパスで違反0・逆転0・新しいラベル12（167→173〜185）。受領の再生で周1は呼び出し1692で解決、TEST153の3c215a8cは2枚早く移動（画像144〜148は1マス上で静止）。実機未確認 | 系統: 移動判定（暗い画面）。FR-154-TILE-REGISTRATIONの再発1（TEST155周1） |
| FR-156-FIRST-BEAT-SPAN | 2026-12-19（実機未確認） | 実機の停止ではない。最初の一歩が遅い（利用者、TEST155）。TEST152〜155の受領でリスタートから最初の一歩まで中央値2.6秒 | 通常1-1のprofileは、HUDの拍の標本が2秒にわたるまで最初の拍の推定をしなかった（その幅は計測されていなかった） | 最初の推定・有効性・追跡の窓の最小を1.25秒に。追跡で回帰した周期がprofile（.515〜.530秒）を外れたら、窓の長さによらず近い境界に留めて位相を推定し直す（それまでは拒否。予測と残差の検査は不変）。C（`NG2Beat.c`・`NG2Controller.c`）とPythonの写し（`beat_sync.py`）。native契約§4の2秒を1.25秒に。最初の案（1秒、2秒未満だけ留める）はレビューで変えた: 2秒の切り替えで停止が増えた | 全受領トレースのオフライン計測（制御と同じ間引き）: 実データ61階で停止0（最初の案1、d4dade50が2.11秒）。実際の残差を振り直した各4000階で、最初の案137・2秒の推定52。推定の後の歩く時間を揃えた3つの種で1.25秒165・2秒の推定164・1秒186。最初の推定は中央値1.27秒（2秒: 2.02秒）。`test_native_beat_span156`（8件、変更前Red）。前提の更新（計画5節）。実機未確認 | 系統: 拍と入力時刻（拍の取得）。新規 |
| FR-156-PASSAGE-GROUND | 2026-12-20（実機未確認） | TEST156の周2の5回目（ab185e04、RS0回・4歩）は開始の部屋の左上の角で、左の通路へ向かう左への一歩（命令5、理由10）を予約した後、送る前の画面（呼び出し707、取得72）で取り下げ、経路の待ちが2拍で切れて `no_path`（呼び出し1003）。行き先は歩ける床で、上の土壁の側面が立体的に重なって見え（利用者が確認）、読みが床↔土で揺れていた | 経路選びは地面の記憶（TEST144）で行き先を床として通路の一歩を選んだが、通路の一歩の安全の確認（`safe_step` の通路の分岐）は行き先の生の床を求めた。送る前の静かな保持も経路の待ちの解除も `safe_step` を使うので、生の読みが土の間は保てず解けない。FR-151の1回の押下の規則（理由6・7・8）は通路の一歩（理由10）を含まず、FR-152は床どうしの判断の関係だった | `safe_step` の通路の分岐: 経路選びの行き先が床（`choose_step` の obstacle FLOOR。生の床か、地面の記憶が床とした土）なら、画面の行き先の読みは床でも土でもよい。床へ歩くのと土を掘るのは同じキーの1回の押下で、ACKの後の実変位が結果を決める（FR-151と同じ）。`safe_step` を使う全部の所（送る前の保持・元の画面の証明・経路の待ち・期限後の回復・tick・begin・連続の検査・ACKの後）が同じ規則になる。送る前の保持と元の画面の証明は、ずれ0の行き先の土→床も同じ押下の読みとして認める（TEST151と同じ。レビューP1-1の逆向きの揺れ）。特例は足さない。地面の記憶のない土・石・扉・不明・保護・商品・金のない床の前提・向きは従来どおり | `test_native_passage_ground157`（5件）: 送る前の画面で覚えた床が土（または土から床）に見えても切符を保ち、押すと移動・掘るとして数えて次の一歩へ（左・上、8件が変更前Red）。拍の補正の前の最初の一歩、動かなかった土の一歩は `movement` で止まり再送しない。守り: 地面の記憶のない土へは通路の一歩を出さない・送る前に取り下げる、行き先の石・扉・不明・金の出現・保護（行き先・その先・足元）・動いた画面は取り下げて送らない（32件、変更前後で同じ）。受領の全トレース（TEST146〜156）: 新旧の最初の相違は全runのトレース43本でab185e04だけ（呼び出し707）、土の行き先を新しく受け入れたのは43本とセッションの記録65本でab185e04の取得71〜96だけ（逆向きの揺れを取り込んだ後も同じ）。商品の判定の実画像120枚で違反0。実機未確認 | 系統: 予約した一歩と選び直した一歩の同一性（行き先の床↔土の読み）。FR-151-ONE-PRESS・FR-152-PASSAGE-PRESS・FR-144-ROUTE-OSCILLATION と同じ。FR-151の範囲の外の場面で、対策の回帰ではない。実機1（TEST156周2） |
| FR-157-UPPER-WAIT-STILL-VIEW | 2026-12-20（実機未確認） | TEST157の11回目（b1253eaf、RS5回・4歩）は店の右の壁の横の扉（店主と同じ高さ）を開け、商品の行が暗いので上の経路の型1（左2・下2）を受け付けた後、1歩目の前に1.95秒待ち、時間が足りず `goods`（呼び出し2283） | 最初の遠い変化が1回だけの取り直しを使い（呼び出し1713）、その基準の画面（取得191）が遠いマス (5,2) を土・(8,2) を不明と読んでいた。`upper_observe` は取り直しの後、経路の世界が同じなら完全一致まで待ち、TEST149の1つのマスの規則はその待ちの後（予約した段階3だけ）に当てていた。以後の画面は遠いマス（(5,2)・(8,2)・(8,-3)・店主のハート）だけが違い、呼び出し2260まで一致しなかった | 1つのマスの規則（`upper_still_view149`）と画像の移動0（`upper_normal_zero`）を待つかどうかの判断の前に当てる。差が遠い地形の読みだけなら同じ見え方として準備へ進む。待つのはそれでも断られる画面（近い・保護・構造の変化、移動の証明なし）で経路の世界が同じ時だけ。止まる所の判断・取り直しの回数と順番は変えない。特例は足さない（FR-149の規則の適用の場所を1つ増やしただけ） | `tests/test_native_upper_wait_time158.py`: 型1の取り直しの後、基準と遠いマスの読みだけが違う画面で1歩目を予約（左・右、変更前Red: 一歩なし）。足元・行き先の3×3・保護・遠い扉・遠い金壁の変化では一歩なし（変更前後で同じ）。規則を待ちの後へ戻した版で2件Red。取り直しの後、正しいタイルのまま画像だけが動いた画面では一歩なし（左・右、変更前後で同じ、画像の移動0を外した版でRed。レビューP1-2）。受領の全トレース119本（TEST146〜157の全run44本とセッションの記録75本）を新旧のコアで再生し、違うのはb1253eafだけ（最初の違いは呼び出し1734で準備へ進み、呼び出し1848で1歩目の左を予約。目標は扉が開いた確認から約0.92秒。`310a28a` でも同じ。飛ばしたもの0本）。関連の回帰（`tools/regress.py --since defd797`、`310a28a`）は334モジュール3739件で基準との差なし（新しい不合格0）。Swiftの上の経路の試験（`ngg2_runtime118_tests.swift`）はmacOSが要るため未実施。実機未確認 | 系統: 画面の変化の判定（静止中の揺れ）。FR-149-STILL-VIEW の適用の漏れ（TEST149計画の表の `upper_static_footprint` の待ち）。実機1（TEST157の11回目） |
| FR-157-UPPER-TIME | 2026-12-20（実機未確認） | TEST157の11回目（b1253eaf）。待ちの規則だけを直した再生でも、型1の親の期限（受け付けた時の続きの期限、受け付けから2567ms・約4.9拍）では、1歩目の後の実機の1歩2拍で2歩目に時間が尽きる（1歩目の予算の余りは123ms） | 実機では1歩目の後の各歩が2拍かかる（TEST141の計測、8e4398ed）。FR-141はこれをV2だけに入れ、V1は元の親の期限（FR-118）のままだった。またFR-141は受け付けた時の次の拍から数えるので、1歩目が待ちで遅れると最後の確認の余りが減る（再生で1歩目は最初の目標の1拍後） | 連続リセマラの構成でだけ、両方の型で1歩目（H1）を送る時（`impl_begin`、経路の入力0→1、送信の確認が全部通った後）に親の期限を1回だけ `max(今の親の期限, min(H1の目標+2拍×歩数, 受け付けた時の独立の上限, 経路の親の期限を除いた今の同期の上限))` へ凍結し直す（`upper_refreeze158`。V1は8拍、V2は10拍）。受け付けた時の独立の上限（`upper_limit158`、制御の構造の末尾のtraceの前に足した）は受け付けた時に経路を有効にする前の同期・周の同期・session/root・walkの最小で、FR-141のV2の上限と同じ値（両方の型で計算するようにした）。`sync_deadline` は経路の親の期限の分とそれ以外（`sync_deadline_except_upper`）に分けただけ。下げない・2歩目以降は凍結し直さない・H1自身の予算は変えない・他の構成は凍結し直さない。凍結した期限は上げない: H1のデータの仕事の期限は予約した時の同期の上限（V1は受け付けた時の親の期限）のままで、H2はその中で予約する（レビューP1-1、記録と試験） | `tests/test_native_upper_wait_time158.py`: 連続リセマラの構成で実機の計測の時刻（TEST141の値）で型1が4歩とも移動し最後の画面がデータの仕事に結ばれ、左は実際の画素の判定で対象なし（左・右、変更前Red: 1歩目の後に保留）。親の期限は予約では変わらず送った時に1歩目の目標+8拍、2歩目の送信で変わらず、1歩目の仕事の期限は受け付けた時の親の期限のまま（変更前Red）。V2は1歩目が最初の目標で拍が短い時FR-141の割り当てのまま（下げない条件を外した版でRed）、1歩目が1拍遅いと1歩目の目標+10拍（変更前Red、V1だけ凍結し直す版でRed）。rootの上限が切る（変更前Red）。H1の予算は1・2・5拍待ちでrestart_yieldの構成と同じ、restart_yieldの構成は親の期限が変わらない（変更前後で同じ）。毎歩凍結し直す版で3件、構成の条件を外した版で1件Red。受け付けた時の上限（`upper_limit158`）を外した版はGreen（この試験の組み立てでは今の同期の上限が先に効く。FR-141のsessionの上限と同じく、受け付けた時の上限を保つための重ねの守り）。受領の全トレース119本の再生で違いはb1253eafだけ（FR-157-UPPER-WAIT-STILL-VIEWと同じ記録。記録の後は1歩目が送られていないので、時間の規則そのものは実機の記録では未確認）。実機未確認 | 系統: 拍と入力時刻（上の経路の時間）。FR-141-UPPER-CADENCE をV1にも当て、1歩目から数える形に一般化。FR-115-UPPER-PLANNING-RESERVE・FR-118-UPPER-VARIANT-AND-TIMEの系列。native契約§6（TEST141の段落）をこの計画の根拠で変更。実機1（TEST157の11回目） |

TEST159（[計画](plans/test159-late-reissue-beat-skip-relook.md)）: TEST158受領（build5043）で止まった2回（周1の2回目 aaffbd18・周2の9回目 f317c1db、どちらも `screen`）と、周1の道中の不安定な歩き（拍を飛ばす）を直す。原因と対策は画像で利用者に確認済み（「いいよ」、2026-12-20）。

| ID | 修正日 | 事象 | 原因 | 対策 | 改善確認方法 | 再発数 |
| --- | --- | --- | --- | --- | --- | --- |
| FR-158-LATE-SAME-REISSUE | 2026-12-20（実機未確認） | TEST158の周1の2回目（aaffbd18、RS1回・6歩）は道中の6歩のうち3歩で拍を1つ飛ばした（1歩約1秒、利用者:「途中で不安定になって」） | 予約した一歩の送信可能時刻（not_before）の0.9〜10.9ms前に届いた同じ判断・移動0の画像で、送る前の出し直し（`preinput_same_source`、SAME。TEST115/118/119）が予約を取り下げて同じ一歩を作り直した。作り直した一歩の公開は画像の2.7〜19.2ms後（受領の全トレースTEST150〜158の183回、中央値7.3ms）で、アプリはnot_beforeから6.1ms以降に公開された一歩を一度も送れていない（5.3ms以内は全部送れた）。受領でnot_beforeの17ms以内の画像による取り下げ26回のうち6回が拍を失った（この回の3回を含む） | 送る前の出し直しは、画像の時刻がnot_beforeの17ms（`REISSUE_PUBLICATION`）前より後なら行わず、予約の一歩をそのまま送る（従来はnot_before以降だけ）。その画像は予約と同じ判断・移動0で、出し直しの利点（新しい元の画像）は予約のままでも失われない。17msは受領の最長の公開の遅れでもnot_before+2.2msに公開される値。判断が違う・動いた画像は従来どおり出し直しの外の検査が扱う。予算（chain≤2・run≤8）・凍結した期限・SAME/FRESHの他の条件は変えない。native契約§6に境界を加えた | `tests/test_native_late_reissue159.py`: not_beforeの0.9・5・10.9ms・17ms−1ns前の同じ画像で予約のまま送り移動する（変更前Red: 4件とも出し直す）。17ms・30ms前は同じ拍・同じ期限で出し直す。17ms以内でも動いた画像・行き先が石の画像では予約の一歩を送らない（変更前後で同じ）。TEST153の試験（`test_native_passage_reissue_unsent153`）はSAMEを起こす画像を8ms前から20ms前へ（計画5節）。再生（受領の全トレース110本）: HEADで記録と同じ45本のうち18か所が予約のままになる（16か所は記録で出し直しが間に合った所、aaffbd18の747と15eed30aの2686は拍を失った所）。関連の回帰（`tools/regress.py --since 6c1b467`、227モジュール2286件）で基準との差は、状態の大きさの固定（`test_native_trace_parts146`、末尾に40バイト足した理由を書いて803040へ）と負荷時の時間切れ（`test_field_session`、単独で合格）だけ。レビューの修正の後の回帰（228モジュール2314件、基準に記録した後）は基準との差0。基準で不合格だった合成の世界の試験（`test_native_goal_world` の遅れ80/85msの56件）が合格に変わった（規則Aの効果）。同じ判断の出し直しの他の経路（画面が変わった後の検査で5回・通路の元の画像の更新で1回、うち拍を失ったのは15eed30aの命令16の1回）は、予約の一歩の基準の画面が古くなるので当てず記録した（レビューP2-5）。実機未確認 | 系統: 拍と入力時刻（送る前の出し直し）。FR-153-PASSAGE-REISSUE-UNSENT（間に合わなかった後の回復）・FR-152-SOURCE-MEMO（送る時の計算）と同じ引き金で、出し直しそのものを止めた。実機1（TEST158周1）。TEST159実機（build5044）: 18回のうち5回で規則Aが働いた（build5043のコアで再生すると違う所、2cfca216・67d8d94f・f85d213f・6ac0385d・84b0d055）。拍の飛ばしの減少は未集計 |
| FR-158-BEAT-SKIP-TEXT | 2026-12-20（実機未確認） | TEST158の周1の2回目（aaffbd18）は上の木の扉を開けて3商品と値段は見えたが看板と店主が上で切れ（一部の商品）、扉のマスへ1歩入る判断をした後、`screen`（呼び出し1484、validation 10 ROUTE。利用者:「商店の扉開けた後停止」） | 判定の間に次の拍を逃し（入力19の後、1拍の間に入力なし）、次の拍の一歩（命令20）を送る直前の取得143で、拍を逃した時にゲームが出す「ビートスキップ」の白い文字が扉のマス (0,−1) に重なり、床を閉じた扉と読んだ。一部の商品の関係（`cycle_partial_choice`）の判断が変わり、作り直しも不成立。文字は世界に貼り付き、主人公の上の3マス（x −1..1）に、逃した拍から（始まりが写った3回で）0.36〜0.44秒後に行 −1 に現れて行 −2 へ上がり約2.1秒で消える。最も早く写った画像は0.316秒後（aaffbd18 取得110、頭の高さ）。拍を逃すたびに新しい文字が出て重なり、一歩の後も残る（受領の全画像1609枚のうち6回の65枚で計測） | 最後の入力（MOVE・ACK・移動の判定済み）の送信から1拍と0.3秒（`SKIP_TEXT_ONSET`）たった後、次の入力を始めるまでのFLOORの画面では、主人公の上の6マス（x −1..1、y −1..−2）のタイルと保護を、その時刻の前に撮った最後の安定した画面（その入力の移動を判定した画像より後、同じ位置）の読みに置き換える（`skip_view159`、観測の入口で1回。記録には元の画面）。画面が商品・金壁と読むマスはその読みのまま、保護はどちらかの読みにあれば残す（レビューP1-2）。他のマス・商品の判定・金壁の状態は画面のまま。置き換えた6マスは次の一歩の移動の基準にも残る。その画面が無ければ画面のまま。決めた一歩を送り、商品は一歩の後に判定し直す。期間を逃した拍から始める案（隠す時間が約2倍）は採らなかった（計画3節） | `tests/test_native_beat_skip_text159.py`: 拍を逃した後、文字の出る時刻から6マスに文字（行 −1 の扉・行 −2 の土・両方）がかかる画面で4方向とも決めた一歩を送り移動する（変更前Red: 9件）。守り: 拍の前と6マスの外は画面のまま、文字の出る前から写って続く扉は読む（期間を拍から始める版でRed）、次の入力で期間が終わる、基準が無ければ画面のまま、期間の6マスの商品・金壁・保護は取り除かない（取り除く版でRed 3件）、文字に隠れた保護は残す（保護を画面だけから取る版でRed 3件）、最初の入力の後に保った読みを次の入力の後に使わない（読みを消さない版でRed）。規則Bだけのコアの再生（110本）で違うのは2本: aaffbd18（1484で止まらない）と15eed30a（2805で、記録が同じ向きの出し直しを重ねた所を予約のまま）。期間の画面は16回の87枚で、置き換えたのは20枚（19枚は床→土の揺れ、1枚が取得143の文字の扉）、金壁・石・保護の置き換え0。関連の回帰（`tools/regress.py --since 6c1b467`、227モジュール2286件）で基準との差は、状態の大きさの固定（`test_native_trace_parts146`、末尾に40バイト足した理由を書いて803040へ）と負荷時の時間切れ（`test_field_session`、単独で合格）だけ。レビューの修正の後の回帰（228モジュール2314件、基準に記録した後）は基準との差0。商品の判定の実画像（TEST150〜158と画面写真の144枚）は違反0・ラベルなし0でHEADと同じ。実機未確認 | 系統: 文字やUIの重なり。FR-142-BEAT-SKIP-TEXT（移動の判定は許容済みとして変更なし）の再発で、地形の読みへの重なりは初。FR-150-STILL-IN-PLACE（階の始めの説明文）と同じ「フェードする文字」。実機1（TEST158周1）。TEST159実機: 当たる場面なし（未確認） |
| FR-158-REFRESH-STILL-VIEW | 2026-12-20（実機未確認） | TEST158の周2の9回目（f317c1db、RS0回・4歩）は上へ4歩で左上に店の扉と金壁が見えた後、`screen`（呼び出し693） | 取得64だけ左の暗い床 (−1,0) を土と読み、来た道を下へ戻る一歩を予約。取得65で床と読めたので取り下げ、左→上→上の観測の見直し（VANTAGE_REPLAN）に入った。見直しの途中の取得68で遠い壁 (−3,3) が土→石に揺れた。見直しの画面の検査（`observation_refresh_scene`）はVANTAGE_REPLANで基準との完全一致を求め、石への変化は閉じた入口の特例（`closed_approach_refresh`・`closed_floor_refresh`）の時だけ許す | 見直しが走っている間は、VANTAGE_REPLANでは全部の画面を、他の見直しでは石の変化がある画面を、固定した基準とTEST149の1つのマスの規則（`still_view_tiles`）で比べる（他の見直しの石の変化の無い画面は従来どおり）。VANTAGE_REPLANの完全一致と、見直しの途中の石の変化への閉じた入口の特例（店の入口が未知・商品が不明の条件を含む）を使わない（特例が2つ減る）。足元と行き先の3×3・保護・金壁・扉・商品・同じ判断・画像の移動0は従来どおり。見直しを始める判断は従来の許可のまま（一律に当てる案は始める判断の試験を変えるので採らなかった） | `tests/test_native_refresh_still_view159.py`: 見直しの途中の遠い読み（土・石・不明）で見直しを続け新しい経路の一歩を出す（変更前Red: 40件が理由17。不明はレビューP2-7で追加）。近い・構造・保護・画像の移動では止まる（変更前後で同じ）。前提の書き換え: `test_native_vantage_replan108`・`test_native_unissued111`（遠い読みは続け、近い石・遠い扉・遠い金壁は17。試験名を変更）、`test_native_closed_refresh081`（距離4の遠い石は続け、最後の遠い石の後の近い石で17）、`test_native_nontransitive142`（継承で試験名だけ）。再生: f317c1dbの693で止まらない（他に規則Cの違いなし）。関連の回帰（`tools/regress.py --since 6c1b467`、227モジュール2286件）で基準との差は、状態の大きさの固定（`test_native_trace_parts146`、末尾に40バイト足した理由を書いて803040へ）と負荷時の時間切れ（`test_field_session`、単独で合格）だけ。レビューの修正の後の回帰（228モジュール2314件、基準に記録した後）は基準との差0。実機未確認 | 系統: 画面の変化の判定（静止中の揺れ）。FR-149-STILL-VIEW の適用の漏れ（観測の見直しの途中）。FR-151のP1-1（閉じた床の遠い石の拒否を外した）と同じ形。実機1（TEST158周2）。TEST159実機: 当たる場面なし（未確認） |
| FR-159-ITEM-NEIGHBOUR | 2026-12-20（実機未確認） | TEST159の周1（da867cbe、呼び出し1321）は上の経路が次の一歩（左）を予約した後、周4（da9e919e、呼び出し1916）は下の扉を開けた一部の商品の観測（上へ1歩）で、どちらも `screen` | 周1: 画面の下の拍のバーが短剣の下の値段のマス (−4,4) にかかり床→不明（取得153、基準141）。周4: 商品の行の上の画面の上で切れた行 (1,−5) が不明→土（取得205、基準203）。どちらも商品の上下の隣でPerceptionの保護の中。TEST149の1つのマスの規則は保護のマスの変化を全部断る | 1つのマスの規則（`still_view_cell_in`）に、両方の画面で保護され、どちらでも商品でなく、上下左右の隣（配列の中）に両方の画面で商品があり、足元と行き先の3×3の外のマスの不明・床・土・石の間の違いを同じ見え方とする条件を加えた。商品のマス・金壁・扉・保護の違い・隣に商品の見えない保護のマス・近い3×3は変化のまま。規則を使う13か所の呼び出しは同じ規則（[計画](plans/test160-item-neighbour-passed-door.md)、利用者が承認 2026-12-20） | `tests/test_native_still_neighbour160.py`: 上の経路の予約の後の商品の隣の読み（4種）で予約のまま送る、一部の商品の観測の上で切れた行・行の端・値段の行で観測を続ける、FULLの観測の遠い商品の隣で一歩を送る（変更前Red: 理由17か新しい判定）。商品のマス・金壁・扉・保護の違い・隣に商品のない保護のマス・行き先の3×3の保護のマス・一歩の押しの遠い保護のマスで隣の商品が無い場合では止まる（変更前後で同じ）。再生: da867cbe の1321・da9e919e の1916で止まらない。実機未確認 | 系統: 画面の変化の判定（静止中の揺れ）。FR-149-STILL-VIEW の規則の穴（保護の中を一律に断る）。FR-143-TOP-RETURN・FR-144-UPPER-TOP-VIEW（上で切れた行）と同じ場所。実機2（TEST159周1・周4） |
| FR-159-PASSED-DOOR | 2026-12-20（実機未確認） | TEST159の周2（5706366f、呼び出し1262）は店の右の壁の上の扉を開けて通り、店の中へ1マス入って下へ1歩の予約中に `screen` | 主人公のすぐ右の通った扉のマス (1,0) を、基準の取得140では扉、取得146では床と読んだ（すぐ下の壁のたいまつの炎）。店の壁の規則（FR-149-SHOP-WALL）は床から壁の読みへの違いは許すが壁の読みから床へは許さず、足元の3×3の中なので遠い地形の規則も当たらない | 1つのマスの規則に、この階で主人公が立ったことのあるマス（訪問の記録）の扉と床の間の違いを、足元の隣でも同じ見え方とする条件を加えた。足元のマス・行き先のマス・保護のマスと、扉と床の間以外の違いは従来どおり（[計画](plans/test160-item-neighbour-passed-door.md)、利用者の「扉を開けたら入るマスは床」「鉄の扉は通ると閉まる」、承認 2026-12-20） | `tests/test_native_still_neighbour160.py`: H1・H2の後の取り直しで扉と読む基準から、通った扉のマスが床と読める画面で下への一歩を送る、扉・床・扉と続けても同じ画面、店の外の通ったマスの扉の読み、下へ1歩の後の上の通ったマス（世界の座標で引く。変更前Red: 理由17）。足元・行き先・通っていない隣のマス・扉と床以外の読み・下の通っていないマスでは止まる。再生: 5706366f の1262で止まらない。実機未確認 | 系統: 画面の変化の判定（静止中の揺れ）。FR-149-SHOP-WALL（通った扉が閉じる）の逆向き。実機1（TEST159周2） |
