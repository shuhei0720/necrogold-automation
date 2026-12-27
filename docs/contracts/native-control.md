# Nativeの不変条件

[要件](../requirements/necrogold.md)・[通路と限定変更](passage-approach.md)。[087](../plans/test087-target-pause.md)・[090限定差分](../plans/test090-device-stops.md)以外は維持。

## TEST094の専用profile拡張

旧API/cap15・profile1/2・Status/Event/Scene ABIは維持。専用cap/profileの端末内判定・陰性周回は[限定計画](../plans/test094-native-goods-cycle.md)、上左の観測床候補は[Nav計画](../plans/test094-shadow-passage.md)を適用する。companion ABIと閉schemaを分離し、正常な完全陰性証明/耐久保存/新規UI資格/実ACKと新floorだけ次levelへ進める。候補保持・UNKNOWN凍結/無再送・全worker実drain・元期限と累積予算は解除しない。診断回収の許可を入力解放と同一視しない。

## 2. 保存

`legacy/r12/`40ファイルは[元manifest](../r12-source-manifest.json)とbyte一致。scope外G1/保護資産不変。raw/端末設定/pairing/秘密値はGit外。

2026-11-30の保存方針変更は[TEST131計画](../plans/test131-log-retention.md)に限定する。今回campaignと未回収/不明のscopeを保護し、既存の結果ZIP照合後の耐久publication ACKを検証した過去回だけ内部原本を退役できる。全worker実return・owner・排他・durable intent/UUID再使用拒否を要求する。旧full-custody proofを偽造せず別dispositionとして記録し、既存結果ZIPやUNKNOWN解決能力は保持する。ログ整理は入力資格を生まない。

2026-12-26の変更は[TEST174計画](../plans/test174-storage-returned.md): 受理済みの計画のファイルは、名前・inode・権限・大きさ・持ち主・リンク数・装置が同じなら、変更時刻（ctime）が違っても同じファイルとして消す。ほかの点が違えば1つも消さずに断る。取り置き場所 `NGG2RetentionHeld` へは何も移さず、前の版が残した物は、受領が「完了」の掃除の物だけを消す。

## 3. owner/prefix/取消

端末monotonic ns。入力権限は取得両端のcompleted prefix一致/非inflight安定画像のみ。交差/旧世代/取消拒否。CはcontrolQueue直列、main begin中caller同期停止。解析はcapture worker、Sceneはimmutable heap所有。observe/証跡は同owner/generation/cancel gateでcommitし、capture/解析/main実終了までdrain。最新優先/queue上限・EXIF1〜8・px/pt・alpha/sRGB/比率/stride/範囲/overlap検査を保つ。

main.sync/run lock外でAX照会、callback実returnまでlease保持。最終callbackにAX IPCを置かず、query-start≤end≤now・1秒以内を待機/IPC込みで検査。sample共有はC epochで証明された同logical MOVEのSAME/FRESH、同run/clock/owner/世代/PID/prefix・元拍/期限だけ（初歩/retune/ACK後不可）。synth直前に最新ID/方向/座標/実時計/前面/lock/owner/世代/取消/元ticketを検査し1回送信。旧IDは新状態不変、未確認input≤1。UNKNOWN再送/自動cleanup、停止後/別アプリへの旧画像入力は禁止。

## 4. 初期slot/再取得

初歩はlead+50ms準備の拍を選び、notBefore100〜50ms前に最新判断から公開。それ以前のticket/event/replan生成は禁止。元境界は§6。

再取得はinputs/moves/lead_confirmed=0・取消/商品/終了なしの未発行candidate/state1未送信初歩/pendingだけ。track/同拍8%補正/stale/準備窓/未送信D失効で旧IDをnot_sent、slot全field/initial_ticket/model/raw撤回。event/replan/入力予算不変、同observe refit禁止。後続HUDの1.25秒span/fitで別候補選択（TEST156。追跡でprofile範囲外の回帰は窓の長さによらず周期を近い境界に留め、予測・残差の検査は不変、[計画](../plans/test156-competing-vote-and-first-beat.md)）。旧ticket時刻/ordinal不変。

sync12秒は公開/begin/completeの等号で終了。TicketGuard短絡→complete0はstate1の純D超過だけ撤回。確認済連続/pendingは[065](../plans/test065-pending-unsent.md)。期限内complete0/state2/3/4/retune/権限失効は対象外。旧ID/状態検査は時計/予算更新より先。確認後同期は§8。TEST162から、絵が動かない床の画面で未送信の一歩が拒否された時の扱いは末尾の「TEST162」の節（終了せず取り下げて計画し直す。この段落の値と対象外は変えない）。

091は初歩state1のScene拒否だけ、同level入力/移動/lead=0・固定原点・同prefix・確実未送信・正常FLOOR/商品UNKNOWN/非保護下で旧票とslot/modelを撤回する。既初歩replan上限2回と元sync12秒/initial view/walk/sessionを保持し、独立2枚の新しい同候補支持（新actual GOLDも含む）が揃うまで別IDなし。送信済みUNKNOWN/移動後へ広げない。[限定計画](../plans/test091-device-stops.md)。

TEST152（[計画](../plans/test152-general-rules.md)規則A）: 通路を歩く間・入力前（state0/1）に、重ならない新しい画面がFLOOR・商品UNKNOWN・金UNKNOWN・山100〜134・足元FLOOR・GOLD/ITEM/保護なしで、受けた画面と静止の見え方の規則（TEST149）で同じなら、その画面はSceneにせず、拍の標本にせず、票・当てはめ・slotを撤回しない（捨てた数に数える。地面の記録・静止待ちの証明の取り消し・片付けの引き継ぎの取り消しなど、どの新しい画面でも動く処理はそのまま）。091の撤回もこの画面には及ばない。それ以外の画面・state2以上・リスタートの意図の間は従来どおり。FR-113の初歩前の再取得は廃止。

## 5. 未送信再予約

[066](../plans/test066-shop-action.md)・[071](../plans/test071-observed-entry.md)の限定quietは同ID保持。それ以外は初歩≤2回、continuousはchain≤2/run≤8。（TEST162から、この回数に達した時に絵が動かない床の画面なら、終了せず取り下げて新しい拍・新しいIDで選び直す。回数の値は同じ。末尾の「TEST162」の節。）確実未送信・両Scene safe_floor/同gold/strict BLOCKEDが必須。初歩は同direction/origin・next近傍保護、continuousは全protected/元・保存の完全5field Decision/最新actionを検査。元target/notBefore/deadline/period/ordinal/horizon保持。reason8/FLOORは許可済み遠方target座標だけ変更可（direction/reason/obstacle/最新判断を再検査）。TEST152からreason10/FLOOR（通路への一歩）も同じ（下のTEST152の段落）。未知inputの次拍置換は禁止、初歩失効は§4で撤回。

TEST150（[計画](../plans/test150-floor-start-text.md)5節）: 期限を過ぎた確実未送信の回復（`recover_unsent_continuous_scene`）は、元の画面と最新の画面の地形をTEST149の1つのマスの規則（静止の見え方）で比べる（完全一致に限らない）。同じ判断・strict BLOCKED・送信の開始なし・期限・同期の予算は変えない。規則に合わない違いは従来どおり静かな接近だけ。通路の一歩も同じ規則で比べ、通路の前提（通路の床・安全な一歩・保護と商品なし）は変えない。店の入口を開けた後の一部見えの一歩（TEST093）も同じ規則（店の箱がある画面では店の壁の項を含む）で比べ、一部見え・入口の床・取り下げの後に始まった取得を待つ前提は変えない。取り下げた後の待ち（TEST065）は、地形の違う画面ではこの分岐に届かない（観測が先にSCREEN）。

TEST151（[計画](../plans/test151-one-press.md)3節）: 送る前の同ID保持（`quiet_gate_scene`）に、入口の外の経路の一歩（reason6/7/8、行き先FLOORかDIRT）を加え、TEST072のreason8/FLOOR保持とTEST079のreason6/DIRT保持を置き換えた。条件: 確実未送信のstate1、TEST149の1つのマスの規則で同じ見え方、行き先は両Sceneで床か土（保護でない）、画像の移動0（行き先の土→床のTERRAIN_OPENEDもずれ0なら可）、両Sceneから選び直した一歩が同じ押し方（同じ向き・同じ目標。reason6/7は材質の違いだけ、reason8は目標座標の移動を許す）。保つのは元のID/target/notBefore/deadline/予算で、保持は予約し直しの予算を使わない。SAME/FRESHと送る直前の同じ出所の確認（`preinput_same_source`）は生の床（`safe_step`）を求めたまま（行き先が両Sceneとも生の床なら、送る直前の確認が同じ向きのSAMEを1回出すことは従来どおりある）。送る瞬間に行き先の生の床を確かめる処理は入口の外の一歩には元々無く、保った土の行き先の一歩もそのまま送られ、ACKと実変位が結果を決める（UNKNOWN無再送）。TEST113の閉じた扉の1マス手前の床の一歩で遠い石の読みを拒む制限は製品では使わない（規則が静止として決める）。期限を過ぎた送る前の遅い回復（`unsent_quiet_approach_scene`、TEST111）は元の前提（reason8/FLOOR・行き先が両Sceneとも生の床・完全に同じ選び直し）を自分で持ち、保持の広がりを持ち込まない。

TEST152（[計画](../plans/test152-general-rules.md)規則B）: 通路への一歩（reason10、行き先FLOOR）の2つの判断は、同じ向きで両方reason10・両方FLOORなら、目標座標が動いても同じ押し方とする（`same_step`＝完全5field一致か`same_passage_press`）。TEST072のreason8/FLOORの遠方target（`same_continuous_action`）と同じ扱いで、敵などで計画の目標だけが動いた通路の一歩（TEST151周4 9a0bbc99）を変わった画面として止めない。使う所: 送る前の通路の静かな観測（`quiet_passage_observation`）、通路の元の画面の証明（`passage_source_proof`）、期限後の確実未送信の回復（`recover_unsent_continuous_scene`。通路の券は`safe_step`が両Sceneで同じ向き・reason10・FLOORを既に求める）、FRESHの予約の照合、送る直前の通路の確認、`same_continuous_action`。各所のそれ以外の前提（`safe_step`・保護・金・商品・静止の見え方・strict BLOCKED・期限・予算・UNKNOWN無再送）は変えない。reason10以外の判断は完全5field一致のまま。

TEST157（[計画](../plans/test157-passage-ground-press.md)3節）: 通路の一歩の安全の確認（`safe_step` の通路の分岐）は、選び直した判断（`choose_step`）が同じ向き・reason10・行き先FLOOR（TEST144の地面の記憶の見方）なら、Sceneの行き先の読みがFLOORでもDIRTでもよい（それまで生のFLOORだけ）。床へ歩くのと土を掘るのは同じ1回の押下で、ACKと実変位が結果を決める（TEST151と同じ。掘れば開いたマスとして数える）。地面の記憶が床としないDIRTは判断の行き先がDIRTになり通路の一歩でない。STONE・DOOR・UNKNOWN、足元と行き先の周りの保護、商品、金のない床の前提、静止の見え方・strict BLOCKED・期限・予算・UNKNOWN無再送は変えない。`safe_step` を使う全部の所（送る前の静かな観測、通路の元の画面の証明、経路の待ちの解除、期限後の確実未送信の回復、tick・begin、連続の一歩の検査、ACKの後の判定）が同じ規則になり、通路の一歩ではSAME・FRESH・送る直前の確認も覚えた床の土の読みへ出し直せる（TEST151の段落の「生の床を求めたまま」は通路の外の一歩の話）。送る前の静かな観測と通路の元の画面の証明は、両Sceneで `safe_step` が成り立つとき、ずれ0の行き先の土→床（TERRAIN_OPENED）もBLOCKEDと同じに認める（入力の前の土→床は読みで、掘ったのではない。TEST151の `quiet_gate_scene` と同じ）。

TEST153（[計画](../plans/test153-unsent-reissue.md)規則A）: 期限を過ぎて送っていない通路の一歩（state1でbeginなし、または出し直しの待ちのstate0）は、どの入口（complete・tick・観測・begin）でも期限後の確実未送信の回復（`recover_unsent_continuous_scene`）が決める。送る前の更新（TEST115/119の`preinput_same_source`・`passage_source_refinable`）で出し直した一歩（`continuous_chain_count`>0）と、出し直しの待ち（SAME/FRESH）も、通路の外の分岐と同じく対象にする（TEST076の出し直しの除外と、通路の分岐だけの待ちの除外を外した）。精細化した元の画面の証明（`passage_source_proof`）は送る時の証明で、期限内だけ求める（期限後は回復が決め、回復しなければ観測は`screen`、beginは`late`）。出し直しの予算（chain≤2・run≤8）・通路の前提・静止の見え方・同じ判断・strict BLOCKED・送信の開始なし・期限・同期の予算・UNKNOWN無再送は変えない。state2（beginの後）のcomplete0は従来どおり対象外。

FRESH（validation12）はlead確認済みcontinuousでSAME不成立時に最新判断へ替える。両FLOOR/GOODS_UNKNOWN/GOLD_CANDIDATE・origin FLOOR・全protected不変・source5field単一証明・strict BLOCKEDを要求。全230セルでUNKNOWN→FLOOR/DIRT/STONE/GOLD/DOOR、FLOOR→DIRT/STONE/GOLD/DOOR、DIRT→STONE/GOLD/DOORだけ許可。GOLD/STONE/DOOR/ITEM不変、新DOORはgold bracket必須。

通常1MOVEを別ID/latest sourceへ予約。pending全5field（TEST152からreason10/FLOORは同じ押し方）/最新direction・x・yを検査。FRESH→SAMEで元方向へ戻さず、SAMEとchain2/run8・同拍/ordinal/全凍結期限を共有。未予約FRESHの重複/元source・phase horizon延長は禁止。

090は前方3セルの旧DIRT→bracket DOORと旧金1→金2の露出、遠方DIRT→FLOORだけの限定関係を、元guard/完全source Decisionと同方向・同目標・FLOOR/reason8→7・strict BLOCKED後のFRESH12へ追加する。global monotone・旧時刻/予算・UNKNOWN無再送は変更しない。

## 6. 全期限・予算

| 項目 | 上限・境界 |
| --- | --- |
| 方向入力 / restart | 16回 / 12回（続けるまとまりの中の回だけ48回、TEST166） |
| walk / session | 45秒 / 180秒 |
| source画像 / 位相 / 前面query-start | 3秒 / 3秒 / 1秒 |
| MOVE入力窓 | 元notBeforeから10ms以内 |
| 送る前の同じ判断の出し直し（TEST159） | 画像の時刻がnotBeforeの17ms前より後なら出し直さず予約のまま |
| 状態遷移 / heartbeat | 4秒 / 5秒、watchdog100ms周期 |

初reserveでscheduleD=min(次拍notBefore+10ms,source/phase/walk/session期限)、visualD=min(source開始+3秒,phase sample+3秒,walk+45秒,session+180秒)を凍結。SAME/FRESH/初歩再予約の期限/原点延長禁止。scheduleDは高速次拍/限定fallbackの親期限、visualDは同ACK画像確認期限。model/source/phase/dispatchも短縮のみ。待機/保存後も期限/取消/主処理・停止・回収の専用期限を検査。

親motion/次ordinalを分離。同nominal/periodのcandidate target/窓を対更新し初reserveで凍結。continuous初回はnotBefore100ms前/取得開始200ms前以降。更新前Dを次actualtickまでmin保持、超過は発行拒否。[061設計](../plans/test061-verified-progress.md)。

[141](../plans/test141-device-stops.md)のV2上部routeは、連続リセマラ（campaign）の構成でだけ、凍結する親の期限を `max(base+period, 初回目標+10拍)` とする。実機ではH1後の各歩が2拍かかるためである。sync/cycle sync/session・root/walkの上限を後から全て適用し、1回だけ凍結して延長しない。この大きい親の期限はH2〜D3だけに使い、H1（入力前）の `upper_budget` は従来の `min(親の期限, base+period)` のままとする。各jobの期限は親の期限以下とし、各MOVEは従来どおり `reserve` でそのjobの期限内に限る。他の構成は `base+period` のまま。各歩の `upper_budget`・静止証明・入力上限・ACKと実変位・UNKNOWN無再送は変えない。[TEST158](../plans/test158-upper-wait-and-time.md)で、連続リセマラの構成では型1（V1）と型2（V2）の両方が、1歩目（H1）を送る時に親の期限を1回だけ `max(今の親の期限, min(H1の目標+2拍×歩数, 受け付けた時の独立の上限, 経路の親の期限を除いた今の同期の上限))` へ凍結し直す（V1は8拍、V2は10拍）。受け付けた時の独立の上限はV2の上の上限と同じ値（経路を有効にする前の同期・周の同期・session/root・walk）。下げず、2歩目以降は凍結し直さない。H1自身の予算（入力前の `min(親の期限, base+period)`、V1は元の親の期限）と送信の確認はその前に通ったものだけ。他の構成は凍結し直さない。凍結した期限は上げない: H1のデータの仕事の期限は、H1を予約した時に凍結した同期の上限（V1では受け付けた時の親の期限）のままで、H2はその中で予約する。

[068](../plans/test068-fringe-collection.md)は観測床1歩。[069](../plans/test069-collection-gate.md)開扉/[071](../plans/test071-observed-entry.md)新床回復は各1run1回、独立静止/別ID/元予算必須。069はfreshfit、071は有効HUD/sample≥proof。未送信の開通credit禁止。

## 7. 拍/lead

通常1-1 profile（.515〜.530秒）はlive HUDで確認。動画.52秒/送信時刻を固定epoch・受付幅にしない。初期lead未確認、150/75/225/300/375/450/25msを各1回、安全床/ACK後strict BLOCKED/同gold・経路確認時だけ試す。UNKNOWN/partial/商品変化/gate/dirt/保護対象はretune禁止。同方向実1歩MOVEDでlead選択、全試行を元入力/walk予算へ算入。

## 8. ACK/変位確認

ACKだけで移動扱いしない。state3同MOVE/command/before・安定ACK prefix、取得開始≥max(ACK,target+80ms)、[070](../plans/test070-cadence-lighting.md)はUNKNOWN/TWEEN≤8評価。2〜7回は直前start+元period/10、8回は初回+元periodも必須、旧版≤3。全てvisualD内。before差替えで回数/期限を回復禁止。ACK中HUD失効は次入力の位相資格を撤回し同MOVE確認は継続。state4 UNKNOWN synthはUI凍結・再送/cleanup禁止。通常cleanupは最新ACK prefixの新鮮FLOOR必須。

RuntimeはC直前observeStartをobserve_atへ渡す。MOVED/DOOR_OPENED/TERRAIN_OPENED/BLOCKED-retuneはcapture終了≤actualcommit≤visualD、次actualtickまでvisualD保持。C中/直後の超過も新入力禁止。旧observeはmax(capture終了,last_now)。期限後GOODSは保持し移動creditを拒否。

高速確認は元continuous拍を保持。遅い真の移動/開通確認やACK中位相失効は旧次候補/reference/preparationを破棄して再同期（UNKNOWN/TWEEN不可）。新slotはmodel採用HUD ID≥proof ID・将来拍prep≥50ms必須。失効位相は新HUDでfit、episode元12秒は再失効でも不変、walk/sessionで制限。初歩/retune/開通後もprep必須。再取得の拍間隔を毎拍/速度受入と区別。

TEST118の限定例外は[最後D3](../plans/test118-upper-last-slot.md)から[実unit後の統合計画](../plans/test118-upper-postunit-slot.md)へ改訂する。V2・既return fence有効・正常H1/H2/D1/D2後の次H2/D1/D2/D3だけ、最新eventと保持command/counter/画像が同じ通常unitで、現在の直接零/非保護床・同route/現在modelの全証明が揃い、既定50ms slotがその次physical beatを一拍飛ばす場合に限る。既定の残経路が元Pに入らないか、最新unitの凍結anchor end−不変targetの実測offsetで末端を予測しても元Pを越すことを必要性filterにする。この予測は未来費用の保証でも入力権限でもない。候補自身は元budgetへ適合し、未発行NBがまだ未来なら準備50ms未満を許可する。初回H1・開扉・V1・他routeには適用しない。publication100ms/source200ms、tailの50ms鮮度余裕、schedule/visual/元P/入力上限と送信10ms、実AX/Runtimeのguardは保持する。旧ticketやNOT_SENT/UNKNOWNを復活させず、reserve不成立で追加slot状態を残さない。

[067](../plans/test067-motion-confirmation.md)の追加MOVED証拠/入口BLOCKED再fitは元閾値/予算・消去前snapshot維持。motion全73候補、強度.45/差.08、texture支持300/75%、構造補助95%/全候補15pp差/2領域各100を保つ。MOVEDは同方向unit変位のみ。開扉/茶壁破壊と進入を分け、開通で歩数を増やさない。partial/逆方向/未知/入力数で移動を捏造せず、観測gold/保護/入口を維持。

090の追加proofだけは、元可視STONEちょうど1個が投影先の心臓HUDでUNKNOWNとなる場合を扱う。残る可視STONE≥2/非共線DIRT≥9・9候補唯一・旧raw/band/world95%/axis75%/全73差を全て要求する。HUD外消失や既知矛盾は許可せず、旧16段の判定/閾値を変更しない。

[140](../plans/test140-device-stops.md)の追加proofは、全旧proofがUNKNOWNの金なし通路で元可視STONEが2個未満の場合だけを扱う。地形ラベルの一歩分一致95%以上（既知矛盾は5%まで）・他の0〜2セル平行移動は24セル以上重なり25%超不一致・非共線DIRT≥9、旧raw.45/差.08/全73有限・band/独立位相/world95%/axis75%/全73差を全て要求する。ACKだけの移動扱い・新入力・UNKNOWN再送は許可しない。

[142](../plans/test142-generalization.md)の一般proof（区画の合意）は、全旧proofの後もUNKNOWNかつdx=dy=0、前後ともFLOOR state、原点が両frameで非保護FLOORの場合だけを扱う。mask内の9×9区画ごとに有効画素≥40・分散下限を満たす区画を、平均とコントラストで正規化した整数相関（NCC≥0.6）で全73候補について数え、最多票≥4・次点の2倍以上・有効区画の半数以上の候補だけを採る（TEST149: 閉じた扉へ向かう入力の0ずれだけは3区画全員一致・次点0でも採る。下のTEST149の節。TEST154でこの例外はタイルの地図の規則に置き換えた（下のTEST154の節）。TEST150: 0ずれの半数の分母は、いずれかのずれで一致した区画だけ。どのずれでも一致しない区画（その場の変化、1画素未満の動き）は静止にも移動にも数えない。動いた画面でも繰り返す模様の区画は0ずれに一致しうるので、0ずれは最多票4以上・次点の2倍以上を要し、送った一歩の確認はACKの後かつ目標+80ms以降の画面だけを読む。残る危険と受領での大きさは[計画](../plans/test150-floor-start-text.md)3節。1マスの移動は従来どおり全有効区画の半数以上）。0ずれは既存の静止分類（BLOCKED/開扉/開通）、指示方向ちょうど1マスは行き先が非保護FLOORのときだけMOVED、他はUNKNOWNのまま。TWEEN/UNEXPECTED/旧proofの結果を上書きせず、旧proofの閾値（.45/.08/texture300/75%等）は変えない。商品・金・遠方保護はカメラの移動量ではないため本proofの条件にせず、入力・再送・回復の前提としては制御側の既存検査（safe_step/safe_floorの商品UNKNOWN、same_gold、保護一致、stationary_wait_scene、can_replan）がこれまでどおり要求する。ACKだけの移動扱い・新入力・UNKNOWN再送は許可しない。

## 9. 元画像fallback

入力権限は最新Scene。immutable元Scene/capture・start・prefix/元ticket・period・期限/完全Decision/位置・visits・entranceはlead確認済/moves>0のcontinuous safe-floor logical MOVEだけ保持。資格付き未送信更新が必須。

元画像から送信前の全安定current-prefix画像へ直接strict BLOCKED(dx=dy=0)を確認。mask0/HUD/signatureのみ/pending→reserveも含む。両FLOOR/GOODS_UNKNOWN/GOLD_CANDIDATE・safe_floor、全gold/保護、元/保存/最新5field Decision（TEST152からreason10/FLOORは同じ押し方）、位置/visits/入口/prefix/全凍結境界を検査。初不成立で同MOVE中の資格は永久失効。

FRESH後の旧referenceは再作成/SAME復活禁止。primary UNKNOWN時だけ元画像で既存ng2_motionを補助し同方向unit MOVEDのみ採用。TWEEN/BLOCKED/既知/開扉等を上書きせず、初歩/retune/次ordinalへ流用しない。fallbackはscheduleD/元位相で失効しvisualDへ延長しない。reference失格だけでreason8再予約/primary確認を追加拒否しない。

## 10. 商品優先

商品latchを追加入力より優先。適格な同一商品frameの移動確認は1回credit可、UNKNOWN/TWEENも商品保持して終了。earliest前/期限後は移動を捏造せず最終実評価診断を残す。不可視≠対象なし、候補保持/購入禁止/通知を維持。

TEST116の限定例外: 開扉後の既知UP ACKが最初のFULLで通常UNKNOWNになっても、商品を優先して旧入力待機を閉じたまま、元before/同command/prefixから後続FULLへの通常同方向unitを元visualD・評価数/間隔・actualcommit内で一度だけ採用できる。早期FULLからの静止や移動へ置換せず、既候補/未終了worker・開始済みの新入力・不明synthがあれば採用しない。元eventと主MotionReferenceを実際の後続captureへ結び、同じ位置/visit更新を一度だけ行う。新しい入力を再送せず、元親/同期/共用DATA枠内の独立した現在DATA・直接零2枚・新fit・未消費の一回観測UPだけへ進む。早期FULLの通常UNKNOWN結果は保持し、後続の完全陰性を別に証明する。

090の薄鉄検出は既FLOOR/上下金bracket/商品UNKNOWN・非原点/非保護/全ROI非HUDの固定縦線だけをDOORへ回復する。開いたSceneは変えず既DOOR_OPENEDの0歩creditを使う。商人/看板露出やPARTIALは商品確認完了ではない。

## 11. ABI/診断

Status192B/Event128B/Scene23864Bは不変。MotionWait48B layoutも不変だがdeadline_nsはvisualDへ意味変更（cap13で識別）。SceneDetail.validation=2 SAME/12 FRESH_ALLOWED。MotionReference80B別query/ACK MOVE≤16行（[12key閉schema](../../necroprobe/native_walk.py)）。

観測前observed=全motion=0・attempted=false・selected=authority。reference_prefixは同MOVE前の最終ACK（未送信event除外）。未適格fallbackの評価済表示禁止。通常event/trace observed一致、goods=1最終ACK MOVEだけ未評価/最後のUNKNOWN・TWEEN traceと後の商品event observedとの差を許す。

TEST116の上記late-unitは、元ACK event/主traceのobservedを同じ実後続captureへ更新する。主sourceは元MOVE authorityのままでfallbackは実行しない。早期FULLのRing source/job/raw証拠を後続unitのsourceへ偽装せず、以後の独立DATAは新source/jobとして残す。

RecoveryTrace192B/RecoveryStatus456Bの別getterで消去前model/raw samples≤13をsnapshotしrefit/最終PAUSE/export後も保持。最初/最新≤2件、sequence=1/record_count、dropped_records=record_count−保持件数。mode0通常/1初歩/2確認後、reason1〜8、clock1capture_end/2actual_tick/3actual_commit、episode0の失効記録も可。[061閉schema/enum](../plans/test061-verified-progress.md#診断と互換)の全named fieldを保存し、ns/countは非bool非負int<2^63、model/sample型/有限double/enum/件数/sequenceと余剰key拒否を検査。初期counter/ns=0・mode0・records=[]。accepted空診断の補完は応答copyだけで保存report/lifecycle不変。既存診断/初故障も保持。

TEST142の再生トレース（[計画](../plans/test142-replay-trace.md)）は診断専用。制御は状態を変える公開関数28種の呼び出し・観測・構造体入力と、64観測ごとの内部状態を別確保の領域へ記録するだけで、記録を読まない。Status/Event/Scene等の既存layout・ABIは不変で、追加は `ng2_controller_trace_export` だけ。書き出しはcontrolQueueで行い、terminal recordの `controller.trace` にだけ入れる（checkpoint・HTTP report・sealには入れない）。大きさは `terminalRecordLimit`（他のrecordの取り分を使わない上限）と本文の実測で決め、収まらなければ省略して従来どおり保存する。入力・移動の功績・回復・商品・停止のどの権限にもならない。

TEST146の全体の記録（[計画](../plans/test146-full-replay.md)）も診断専用。制御は作成の呼び出しから全呼び出しを番号つきの区切り（4,096呼び出しか1MiB）にし、`ng2_controller_trace_part_take/close/waiting/state` で渡すだけで、区切りを読まない。Runtimeは観測のたびにcontrolQueueで受け取り、utility優先度で圧縮してメモリに持つ。走行中はspoolに書かない。圧縮済みと圧縮待ちの合計に6MiBを足して64MiBを超える回は、既存の上限と同じく取消（理由14）で止め、そこまでの記録を全部残す。終了時は画像の後・terminal recordの前に `trace_part` recordとして書き、terminalの `controller.trace_parts` に一覧とSHA・完全かを書く。spoolは `trace_part` を他のrecordとは別の枠（88MiB）で数え、metadata・terminalの取り分・後続の封印/受領のrecord枠を使わない。書く前に `traceRoom` で全部入ることを確かめ、入らなければ書かずに理由を記す（spoolを壊さない）。1回の保存の枠（slot）は244MiB（raw64＋PNG88＋metadata2＋一時2＋trace88）、引き渡しの種類に `trace` を加える。iSHは他のrecordの4MiBとは別に88MiBまで受け、一覧・SHA・番号の連続を照合し、回収の期限を64KiBごとに0.5秒延ばす（呼び出し側が期限を渡した場合は延ばさない）。入力・移動の功績・回復・商品・停止のどの権限にもならない。

## 12. 起動/旧client回復

092は最初の正常decode前だけ、既activation3秒内の新取得/64回/50msで厳密portrait反転aspectを再観測する。既発行captureの2秒reply/drainは維持、正常後/他failure/Raster/EXIFは不変。世代/owner/取消/lock/前面を再検査し再launch/入力しない。[限定計画](../plans/test092-startup-stationary-status.md)。

新規v16/API1.98.16-ngg2/cap15、cap14互換。081計画§5のrevision対応。v1〜15=profile1、v16=profile2。全応答APIはv1〜13=.14、v14=.15、v15/16=.16。v12〜16はmotion_references、v14〜16はrecovery必須。旧診断不在可/存在時同閉schema。motion_wait≤8はAPI.16/v15・16のみ、旧版≤3。v10〜16は4chunk、v9は1、v1〜8はlegacy。started回復は元UUID/clock/owner・GET0/start0、新cap不要。未開始旧journalは同UUIDでv16へ移行。unknown start無再送。fresh preflight許可transientは最大4試行/計8秒/各2秒。

## 13. Export

profile1 `normal-1-1-v1` は旧initial/優先・PNG≤20/各512KiB/計4MiB・legacy/paged同一。profile2 `normal-1-1-evidence-v2` は各map最終正常見送りsource≤12＋既critical≤7に、091で一致snapshot/拒否時刻/prefixを証明したlead未確認・原点・CLEAR sourceの未送信MOVE SCREEN拒否raw最大1枚（累積入力/移動不変。level入力0の証明や回復権限にはしない）を追加する。既criticalの順序/保持は維持し合計critical≤8/20pin、PNG≤20/各512KiB/計10MiB、paged-only/bulk拒否。profile/予算はrun固定、wireから拡張禁止。欠落/oversizeを記録。chunk64KiB、manifest wire512KiB/chunk wire256KiB、batch≤4chunk/256KiB。各chunk検証/取消/期限、検証済prefixだけhash/cursorへ反映。atomic fragment→journal順保存、再中断も未検証suffix保持、active journalが回復権限。暗号/HTTP上限不変。

RPC2秒/結果8秒。unsafe/非pagedは90秒を残session180秒内へ。[069](../plans/test069-collection-gate.md)のterminal/drained・input0/3・非inflight/非凍結pagedは独立300秒。同UUID/cursorのread-only、start/入力/keepalive/cancelなし。旧返信cache消去・未知input解決の誤認禁止。local原本保持、全画像検証/ZIP公開前の終了/次start禁止。§3排他。

TEST116の新cap/明示`continuous_campaign:true`だけは[連続化計画](../plans/test116-continuous-campaign.md)を適用する。旧正常完全陰性→実RS/newFLOOR/outcomeの耐久保存・候補veto・全実callback return・端末内全原本の封印と容量予約が揃った時だけ、新UUIDを無PAUSEで開始できる。hostへのPNG転送/ZIP公開を入力資格にせず停止後へ遅延するが、原本をRAMだけに残して継続しない。子ごとの旧予算、root絶対期限/総容量、同owner/取消/前面/lockを検査し、古い画像/位相/入力権限は継承しない。通常mode・旧yield・読取回復の禁止は維持する。再起動後の封印/予約情報は保存容量と読取回収だけに使い、自動再開・入力権限を復活させない。全childのZIP/公開を照合する前に回収完了と表示しない。

## 14. Compileと封印

profilev2はPerception/Navigation strict O2（-fno-fast-math/-ffp-contract=off）、Beat/Controller O0、Swift Onone。native_v6/profilev1互換を保つ。22seal/PBX/raw args/RSP/profile/manifest/IPAは同code。app/runner API/cap・全Mach-O HOST/fixture/spy除外、全tracked sourceZIP bytes/CRC/path照合。標準macos-26/ubuntu-latest。

## 15. 検証

[試験区分](../testing.md)。画像不足/hash不一致はlocal失敗、CI除外と区別。模擬/未測定は実機成功/速度達成にせず、run別評価。

## TEST117の指定初回リスタート

2026-11-18の利用者の明示指定を受け、`initial_restart:true`をirregular profileのstartへopt-inする。省略の旧開始契約は維持する。同owner/UUIDのmodeはimmutable。初回rootだけ、現在のPAUSEからRS、または有効FLOORの商品候補保持を優先したPAUSE→RSを行う。初回専用の状態で元UI資格・ACK・新floor確認を経て通常処理へ戻す。初回の商品候補の判定が陰性だった床は、その判定からPAUSE画面を確認するまで、判定に使えない遅い画面（不安定・古いprefix・入力中のうち、判定した床を写していて＝判定した時と同じprefix、または最新の入力のprefixで判定の後に送ったのがPAUSEだけ、判定した画面より多くの商品が見えていないもの）では判定を始め直さない（FR-170-CLEARED-FLOOR-LATCH、TEST170。判定していない商品の優先・期限・予算は変えない。制御の状態と保存する大きさも変えない）。商品陰性の耐久保存/yieldとは混同せず、既新floorを継ぐcontinuous successorへflagを渡さない。期限/予算/取消/UNKNOWN無再送を維持する。

TEST117 current DATA mode2は同FULL3ITEM/正確halo/両cap/全下床/元GOLDを保ち、商品/実player近傍外の有限material変化だけで最新DATAを取り直す。元parent/2DATA/current一回・同prefix・旧worker候補先/実returnを保つ。通常Motionをzeroとせず、MOVE/UP/移動信用を与えない。新UNKNOWNはHELD、最新画像の完全陰性/独立C証明/耐久保存ができてから既UI資格でRSする。

## TEST121の追加商品証明

[限定計画](../plans/test121-goods-coverage.md)。新cap121に結び、公開POD/ABI・既profile3・元source150ms/worker100ms/D/Pを保持する。layout1/board_mode同値のpolicy19/20を旧policyへ偽装しない。

- 19は唯一の観測SIGN成分のcount/実bboxを照合し、同成分の背景と元4SHOP文字形の相対明暗で認証する（TEST149で補間の写り方の測り方に変えた。下のTEST149の節）。元一致率を保持し、sign既fieldへ実box/有限scoreを保存、merchant全値は0。両capの元floor値1を要求する。
- 20は元3成分を捨てず、唯一のpartitionで2物理看板へ結ぶ。片capだけの`floor_upper=2`は、全体/下半/非重複UL・LRの元床支持と有限の上半色差を要求する別証明で、通常の上半床1を意味しない。他capとfull/lowerは1。旧policyと19へ値2を通さない。
- 全numeric aliasの5cellと広い名前領域を、床の失敗で打ち切る前に対象探索する。先頭2partialは選択rowの両端、残りは元領域外partialの保持情報とし、新19/20だけ総数2..12を許す。切捨てず、超過は未確認のまま。tailは追加商品の被覆証明にせず、候補を維持する（TEST155から名称のvetoは無い: 商品名は表示されない）。各aliasとtailの座標・box・score・word整合を独立Cでも検査し、未観測/非有限値を陰性にしない。
- 同じimmutable画像の同じsprite/整数座標のboundだけを、当該呼出内の有限heapで再利用できる。元kernel値・全訪問順・対象優先・clock checkpoint・取消/期限を維持し、全出口で解放する。cache不足は元計算または非OKで、入力権限やNEGを作らない。

正常producerの完全陰性、独立C証明、耐久保存と既UI資格が揃ってからRSへ進む。新証明は追加MOVE・UNKNOWN再送・未観測商品の陰性化を許可しない。

## TEST147の見えている証拠の陰性証明（方式24）

[計画](../plans/test147-overlay-occlusion.md) 11節。他の全方式の後、結果が不明で全商品の証明が未完のときだけ走る。`policy_version`=`board_mode`=24、`layout_version`=7。公開POD/ABI・元source150ms/worker100msを保持する。

- 行は観測行とその別名（左右2px・上下6px以内、最大2）。目印は行の左右の看板の位置にそろう29〜30pxの面と元4SHOP文字形の照合（.94/.95、測り方はTEST149の節）、または中央の商品の上の商人（.94/.95）。表に載る黄色の部品は全部、行の2つの看板の位置か、1つの商品マスの中に入る（TEST152: 巻物のような黄色の商品）。
- シーンは行の3つの品物マスちょうどと保護範囲ちょうど、金1マス以上。TEST155から行の下と両脇のマスの読みは問わない（[計画](../plans/test155-still-frame-and-visible-row.md)の規則1: 商品と値段は画像で見えていて、周りのマスの読みは見えていることの証拠ではない）。
- 隠れうる画素（`ng2_overlay_unseen_hit`: 描かれる固定表示6つと拍のマーカーの帯 y352〜414）は証拠にしない。TEST155から拍のハートの箱は無い（利用者のゲーム設定で表示されない）。全別名の5cellの商品領域（商品はsy+68まで、両端はsy+65まで）はそれにかからない。180×67は探索範囲で、全別名の5cellと広い名前領域を従来どおり対象探索する。
- TEST152から商品名は見ない（利用者のゲーム設定で商品名は表示されない。TEST148の4周目から）。名前の行を探さず、証明の名前の箱は空（2つの検査が空でない箱を拒否する）。アイコンの上の白は、その商品自身の画素か、上に描かれた物（白い敵・ビートスキップの文字）。埋める規則（TEST152のレビューP1-1）: 商品の領域（sy+68まで）の白・看板の黄色・白から2px以内の暗い縁取りを、隠れうる画素として対象の値で埋め、商品が立つ位置（3つの商品マスの中心±2px、上端sy+24〜37）のどの対象の姿勢も候補の上限.80に届かないときだけ証明を続ける。各商品の領域（sy+35〜）に明るさ100以上の画素を要る。3つの価格は共通の価格の並びの規則（TEST143）に従い、見えている。白が18画素未満の欠片は全方式で価格に数えない（TEST152）。
- 選んだ行の両端の床の箱（25×25）は見えて品物の画素（明るさ55超が24画素以上）が無い。その下の価格は見えていれば白18未満、隠れていれば問わない。TEST148から明るい床は求めない: 店の商品は常に3つで値段とともに売られる（[要件](../requirements/necrogold.md)の2026-12-13）ので、3つの値段で証明された3つの商品が店の全部。この前提だけに依る点は要件に記録した。
- 商品の判定（`ng2_ring_negative_certificate`）と制御（`cycle_negative_witness`）が数値と自分のシーンを独立に検査する。目印・明るさ・見えている画素・埋める規則のどれかが欠ければ不明のまま。追加MOVE・UNKNOWN再送・未観測商品の陰性化を許可しない。

## TEST148の待つ間の変更

[計画](../plans/test148-still-hold.md)。入力権限・ACK・UNKNOWN無再送・未観測商品の陰性化禁止は変えない。

- 再試行を止める印に bit 4 を足した: 判定中に届いた画面が、商品のマス・保護・金壁・扉・足元の十字が同じで画像の移動0、違いが他の地形の読みだけのとき。bit 4 は他の全ての所で bit 1 と同じに扱い（再試行・DATA・上への観測を止める）、陰性の結果を判定し直すことだけはしない。bit 4 の後も届く画面を検査し、同じ商品の静止画面でなければ bit 1 にする。bit 1 でも、最新の画面が現在の見え方の組（TEST117/122/139）にならなければ、陰性は前の画面の証明のまま進む（TEST149の3周目のレビューで確認、以前からの性質）。TEST149から、店の壁の読みの違い（規則5）は再試行の関係で同じ見え方なので、印を立てない（下の節）。
- 判定し直し（`cycle_far_change_cell`）は、静止の規則が認めるマスを拒否しない。新しい判定の結果が出るまで入力しない。
- ポーズの印は、従来の無彩色の検出に加え、半透明の白い棒の形と明るさでも読む（画面の状態の判定）。
- 床（操作できる画面）は、ポーズの印が見えて、その上に何も重なっていない画面（TEST171、FR-171-COVERED-PAUSE-BUTTON、`ng2_pause_covered`。[計画](../plans/test171-covered-pause-button.md)）。通知の帯は半透明で棒が透けて見えるので、印の周りのタップの行（y 20〜29、棒の左・間・右の1,240画素）の半分以上が「無彩色・最小RGB 24以上・左隣との差1以下」の滑らかな板なら、床としない（読めない画面）。制御は変えない: 読めない画面では入力を出さず、予約済みのポーズ・歩きの1歩は送らずに取り下げて、その回を `screen` で終える（同じ階の歩きは続けない。アプリのループが次の回を始める）。何も予約していない時は4秒まで待ち、床が戻れば続く。ポーズ画面の読みと、不規則な画面の読みの印のビット（`hud_mask`）は変えない。

## TEST149の止まる所と画像の判定の変更

[計画](../plans/test149-shop-interior-and-flicker.md)。入力権限・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・商品優先・期限は変えない。

- 店の中（画像の判定）: 商品が見え、金壁と商品のマスが張る長方形の幅がちょうど7で両端の列に金壁があり、内側に金壁が無いとき、内側の土を床にする。真ん中の列の商品の行より上（店主と体力の表示）は変えない。石・金壁・扉・商品・不明・保護は変えない。Pythonの写しも同じ。
- 静止の見え方（止まる所）: 店で待つ間に断れば止まる所（上の入口の静止、上の経路の取り直しの後（TEST158から、その後の待ちも同じ規則で、遠い読みの違いだけなら待たずに準備へ進む）、現在の見え方のデータへの切り替えの後、FULLの観測の待ちとデータの後）と、予約した一歩を送る直前の検査（上の経路、FULLの観測と現在の見え方の送信、移した見え方の予約）は、1つのマスの規則で同じ見え方を決める: 保護は同じで保護のマスは変わらない。足元と行き先の3×3の外の不明・床・土・石の読みの違いは同じ見え方。店の長方形の壁のマス（両端の列と、両端の列を含めて金壁が3つ以上ある上下の行）は、足元のマスと行き先のマスだけを除き（3×3の中でも）、金壁でない読みから不明・金壁・扉・土・石へ、開いた（床の）マスから閉じた読みへの違いも同じ見え方（店の扉は1つで、鉄の扉は通り過ぎると閉じる。閉じる扉は足元の隣にある）。壁でないマスの足元と行き先の3×3の変化、金壁を失う読み・商品・保護・店の外の新しい金壁と扉は変化。商品の再試行の関係（期限・DATA）も同じ規則を使う。そこで断ると立つ印は待ちの間に走行を止め、陰性の判定し直しにも使われる（TEST148）ので、判定中の陰性は店の壁の読みの違いでは判定し直さず前の画面の証明のまま進み、店の外の新しい金壁・扉では従来どおり判定し直す。各関係の経路の検査（行き先と足元の床、商品の保護の一致）と画像の移動0は従来どおり要る。新しい判定をする所（データの仕事、上の経路の1回の取り直し、下の経路の遠い変化）はそのまま（上の陰性の判定し直しの例外を除く）。
- 区画の合意（TEST142、TEST154で下の節のタイルの地図の規則に置き換えた）: 閉じた扉へ向かう入力（カメラは動かない）だけ、比べられる区画が3つで全員が0ずれ・他のずれへの票0なら静止（扉が開いたかは既存の静止分類）。他のマスへ向かう入力は従来どおり4区画以上。扉の読みが開いた入口の誤読である場合も、mask はプレイヤーの周りを除くので、3区画の0票は世界の内容が動いていないことを示す。動いた（1マス）は4区画以上。
- 看板の文字の照合（方式19/20/24で共通、閾値 .94/.95 は同じ）: 基準の線の画素は、暗いか、暗い画素の隣の中間（面の3/4以下）なら文字。基準の外の暗い画素は数えるが、語全体で同じ片側に1画素だけ広がり、その先が暗くない画素は数えない。基準の外の中間の画素は従来どおり数えない（文字の間を中間で埋めた面はTEST149の前の測り方でも成立する）。文字の無い中間の明るさの面は成立しない。
- 名前の判定（方式24）: 商品の上端の白が4×4の中に収まるなら、その商品の光沢で名前ではない。TEST152で名前を見なくなり廃止（上の方式24の節の埋める規則が白を扱う）。

## TEST154の移動判定・開けた扉への一歩・一部の商品・金の待ちの変更

[計画](../plans/test154-dark-view-and-doorway.md)。入力権限・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・期限・予算は変えない。

- 区画の合意（TEST142）: 一致する区画が4未満でも、比べられる区画が2つ以上で全部が同じずれに一致し、タイルの地図（両方の画面で分かる床・石・土。金・扉・商品は比べない）が同じずれで位置が合う（比べるマス16以上・違い1割以下・2マス以内の他の全部のずれで違いが4分の1を超える）なら、そのずれを採る。他のずれへの票（TEST154は票が無いことを求めた）は、TEST156（[計画](../plans/test156-competing-vote-and-first-beat.md)）から、整数マスのずれで地図がそのずれを否定する（そのずれでも比べるマス16以上・違いが4分の1を超える）ときだけ不明の理由にしない。マスの途中のずれの票、地図の比べるマスが16未満のずれの票、最良が2番目の2倍未満（TEST142）は不明のまま。TEST149の扉へ向かう入力の3区画の例外はこの規則に置き換えた。MOVEDには従来どおり行き先が非保護FLOORで主人公が床にいること。
- 10節の商品優先の例外（利用者が承認、FR-154-DOORWAY-STEP）: 確認された扉の開き（`cycle_opened_partial`）の後、一部の商品の観測の待ちの権利で予約した扉の中への一歩は、まだ送っていなければ（state 0/1）、元の画面からの画像の動きが厳密に0（BLOCKED・ずれ0）で、最新の画面からの判断が同じとき、一部の商品の画面が変わっても取り下げずに送る（鉄の扉は入らないと閉まる。木の扉も同じ）。開けた扉のマスは床なので行き先の条件は足さない。商品は入った後に判定する。商品の確定（`candidate_latched`）がある・FULLの行・動いた画面・違う判断・送った後（state 2）は従来どおり。対象候補の保持と自動購入しないことは変えない。
- 一部の商品の関係（`cycle_partial_quiet_cell`）は、TEST149の1つのマスの規則（店の壁の読みを含む）が受け入れるマスを全部受け入れ、それ以前の個別の一覧を使わない（TEST097の金で守られた斜めのマスの前提つきの許可は残す）。店の箱は、幅7に足りない一部の行でも、片方の端の列だけに上下の行の間の金（横の壁の金。上下の行だけの金は扉の脇や上の壁の角で、横の壁にしない）があれば、その列を横の壁として反対側へ6マス先までとする（`partial_shop_box`、制御だけ。Perceptionの店内の規則は全体の箱のまま）。この箱は1つのマスの規則が2つの画面を比べる所の全部で店の壁になる（`still_view_wall`）。
- 通路の金の待ち: 足元が床の静止した画面が、基準の画面の金を全部保ち、壁の読み（不明・土・石）のマスに金を足すだけなら、よく見えた画面として覚え、次の静止した画面がその金と同じなら（基準と同じ金の画面と同じく）待ちを終え、その画面を基準にする。基準と同じ金の画面は従来どおり待ちを終える（1画面だけの金の揺れで基準を変えない。レビューP1-1）。元の期限は変えない。金を失う画面、床・扉・保護されたマスに新しい金が出る画面は、よく見えた画面にしない。

## TEST155の静止した画面での商品の判定・商品名とハートの前提の削除

[計画](../plans/test155-still-frame-and-visible-row.md)。入力権限・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・期限・予算は変えない。

- 商品の判定の画面（利用者が承認、FR-155-STILL-FRAME）: MOVEのBEGINから、その一歩の動きが決まった（state 0）後に届いた画面が、前に届いた画面（両方ともACK以後の撮影）から画像の動き0（BLOCKED・ずれ0）になるまで、その一歩の後の商品の画面を判定に使わない。待つ所は、最初の判定（`cycle_bind`）とFULLの順番待ち、一歩の後に判定する経路（入口・下・上・全体の枠の段階4、`still_wait155`）。待つ間は保持の一時停止も予約しない（レビューP0-1）。期限はそれぞれの元の期限（保持のTRANSITION、親、判定の期限）。比べる計算は商品が見えている画面か待っている経路のあるときだけ行う。全体の枠の順番待ちの画面は、動きを決めた画面と画像の動き0のときだけ使う（静止した画面の組）。基準の画面との動き0を確かめる結び付け（bridge）は従来どおり。PAUSE・RESTARTはこの待ちを作らない。
- 判定の画面と歩いた画面の対応（利用者が承認 2026-12-17、FR-155-STEP-FRAME）: 判定の画面は、歩いた結果の画面か、それ以降で入力がなく動いていない画面ならよい。一歩の記録と判定の画面を照合する9か所は一つの規則（`step_frame155`: 一歩が判定の区切り（prefix）のままで、一歩の画面の番号が判定の画面の番号以下）を使う。一歩の画面と同じ時点で作る基準（通路の基準・`unit_capture`・拍の証明）との照合は同じ画面を求めたまま。
- 商品名（FR-155-NO-HEART-NO-NAMES）: 商品名は表示されない（利用者のゲーム設定）。対象の名前の探索・名前による候補への引き上げ・名称のvetoを全部削除した。陰性の証明の名前の箱は従来どおり空。
- 拍のハート: 表示されない（利用者のゲーム設定）。隠れうる画素の表・地形の読み・金の読みからハートの箱と前提を除いた。
- 方式24（FR-155-HALO-READING）: 行の下と両脇のマスの読みを求めない（Ringの`visible_scene147`、制御の`cycle_visible_scene147`）。他の条件（目印・3商品と3値段・埋める規則・独立の検査）は変えない。

## TEST159の送る間際の出し直し・ビートスキップの文字・見直しの途中の見え方

[計画](../plans/test159-late-reissue-beat-skip-relook.md)。原因と対策は利用者が承認（2026-12-20）。入力権限・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・凍結した期限・予算は変えない。

- 送る前の出し直し（FR-158-LATE-SAME-REISSUE）: SAMEの出し直し（`preinput_same_source`）は、画像の時刻（commit）が予約のnotBeforeの17ms（`REISSUE_PUBLICATION`）前より後なら行わず、予約のIDのまま送る。作り直した一歩の公開は画像の2.7〜19.2ms後（受領183回）で、notBeforeから6.1ms以降に公開した一歩をアプリは送れなかった。他の条件（同じ判断・移動0・新しい元の画像・chain≤2・run≤8・同じ拍と期限）は従来どおり。判断が違う・動いた画像は従来どおり出し直しの外の検査が扱う。
- ビートスキップの文字（FR-158-BEAT-SKIP-TEXT）: 最後の入力（MOVE・ACK・移動の判定済み）の送信から1拍と0.3秒（`SKIP_TEXT_ONSET`。受領で文字が写った最も早い画像は0.316秒後）たった後、次の入力を始めるまでのFLOORの画面では、主人公の上の6マス（x −1..1、y −1..−2）のタイルと保護を、その時刻の前に撮った最後の安定した画面（その入力の移動を判定した画像より後）の読みに置き換えて全部の判断に使う（`skip_view159`）。ただし画面が商品・金壁と読むマスはその読みのまま、保護はどちらかの読みにあれば残す（商品・金壁・保護の証拠は取り除かない）。置き換えた画面がその画像の読みとして残るので、次の一歩の移動の基準と変化の検査も置き換えた6マスを見る。記録（trace）には元の画面を保存し、再生は同じ置き換えを行う。そのような画面が無ければ画面のまま。他のマス・商品の判定・金壁の状態は画面のまま。
- 見直しの途中（FR-158-REFRESH-STILL-VIEW）: 観測の見直しが走っている間、VANTAGE_REPLANでは全部の画面を、他の見直しでは石の変化がある画面を、固定した基準とTEST149の1つのマスの規則（`still_view_tiles`）で比べる（他の見直しの石の変化の無い画面は従来どおり保護の外の不明・床・土の揺れを許す）。VANTAGE_REPLANの完全一致と、見直しの途中の石の変化への閉じた入口の特例（店の入口が未知・商品が不明の条件を含む）は使わない。商品・画像の移動0・同じ判断の検査は従来どおり。見直しを始める判断は従来の許可のまま。

## TEST160の商品の隣のマスと通った扉のマス

[計画](../plans/test160-item-neighbour-passed-door.md)。原因と対策は利用者が承認（2026-12-20）。入力権限・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・凍結した期限・予算は変えない。TEST149の1つのマスの規則（`still_view_cell_in`）に2つの条件を加え、規則を使う13か所の呼び出し（止まる所・送る直前・一部の商品・再試行・見直し）は全部同じ規則のまま。

- 商品の隣のマス（FR-159-ITEM-NEIGHBOUR）: 両方の画面で保護されたマスで、どちらの画面でも商品ではなく、上下左右の隣（タイルの配列の中）に両方の画面で商品があり、足元と行き先の3×3の外なら、不明・床・土・石の間の読みの違いは同じ見え方。商品のマス自身・金壁・扉・保護の違い、配列の中で隣に商品の無い保護のマス、近い3×3の違いは変化のまま。TEST175（FR-174-EDGE-ITEM、[計画](../plans/test175-edge-item-neighbour.md)、利用者が承認 2026-12-27）から、配列の端のマスは、配列の外の隣も商品の隣と数える（Perceptionは配列の外の商品でも端のマスを保護する）。
- 通った扉のマス（FR-159-PASSED-DOOR）: この階で主人公が立ったことのあるマス（訪問の記録。階を変える時に消える）の扉と床の間の読みの違いは、足元の隣でも同じ見え方（開けた扉のマスは床、鉄の扉は通り過ぎると閉じる）。足元のマス・行き先のマス・保護のマスと、扉と床の間以外の違いは従来の規則のまま。
- 呼び出し側の前提: 各呼び出しは自分の前提を先に確かめ、規則はその後に使う。観測の見直しの画面（`observation_refresh_scene`）は保護のマスの違いと金壁・扉・商品の違いを、門の前の待ちの経路の一歩以外（`quiet_gate_scene`）は近い3×3の違いを先に断るので、そこでは2つの条件は効かない（従来どおり）。

## TEST161の最初の一歩の静止の確認と読めない行き先

[計画](../plans/test161-initial-still-view-unreadable-dest.md)。原因と対策は画像で利用者へ示し、利用者の「ここからは実機テスト依頼まで止まらずに修正して」（今回だけ、2026-12-20）で直した。入力権限・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・凍結した期限・予算・回数は変えない。

- 最初の一歩の静止の確認（FR-160-INITIAL-STILL-VIEW）: 公開した最初の一歩（`quiet_initial_observation`）と下の縁の最初の一歩（`quiet_edge_observation`）の確認は、予約の元の画面と新しい画面を1つのマスの規則（`still_view_tiles`、一歩の向き）で比べる。TEST064・TEST068の独自の一覧（不明・床・土だけ、または石まで）は使わない。遠い石は、判断が両方の画面で同じなら同じ見え方。従来の前提（公開の窓・金壁候補と同じ金壁・同じ保護・両方の画面で同じ判断・画像の移動0・作り直しの2回の予算）は変えない。
- 読めない行き先（FR-160-UNREADABLE-DEST）: 未送信の続きの一歩の基準で床の行き先が、新しい画面で不明と読め、その1マスを床と読み替えると基準と同じ見え方（1つのマスの規則・同じ状態・商品・金壁候補と同じ金壁・同じ保護・同じ判断）で画像の移動0なら、その画面は証拠にも反証にもならない。他の見直しが当たらないときに観測の見直しを、基準を予約の元の画面として始め、未送信の一歩を取り下げ、最大2拍（見直しの期限と始めから2拍の早い方）待つ。見直しの間の同じ関係の画面は証明でも失敗でもなく、読める画面の証明で出した一歩がまだ送られていない（BEGIN前・結果なし）なら取り下げて待ちに戻る。他の理由で始まった見直しの途中でも同じで、読めない画面はその見直しの期限を最初の読めない画面から2拍までに縮める（縮めるだけで延ばさない）。一歩を送るのは床と読める画面の従来の証明の後だけ。行き先が土・石などと読めた画面と、期限までに読める画面が無い場合は従来どおり（作り直し・拍の停止）。

## TEST162の未送信の一歩の取り下げ・入口の奥の床・壁の正面の下の床

[計画](../plans/test162-unsent-replan-mouth-wall-face.md)・[レビュー](../reviews/test162-unsent-replan-review.md)。原因と対策は画像で利用者へ示し、了承を得た（「3とも進めて」2026-12-22）。入力権限・prefix・owner/世代・取消・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・自動購入なしと、§4〜§6の値（最初の一歩2回、連続2回・1ラン8回、入力16回、sync12秒、歩行45秒、セッション180秒、入力の窓10ms、準備50ms）は変えない。変えるのは、未送信の一歩の検査が通らなかった時の結果だけ。

- 未送信の一歩の取り下げ（FR-161-UNSENT-REPLAN、`unsent_replan162`）: 予約してBEGINの許可を受けていない一歩（state1、またはその出し直しの待ちのstate0）について、読みの変化・出し直しの回数・送る窓の超過・同じ判断の証明の不足で検査が通らなかった時、予約の元の画面と判断中の画面がどちらも床の画面（FLOOR・商品UNKNOWN・足元が床）で、元の画面からの画像の移動が0（`ng2_motion` がBLOCKEDでずれ0）なら、実行を終えない。対象の終了理由は `screen`・`late`・`capture`（`capture` は一歩の締切を過ぎた時だけ）。その一歩を未送信として閉じ（not_sent。入力・移動・ordinalは増えない。イベントは1つ使う）、待ちと証明を消して、最新の画面から通常の経路で計画し直す。最初の一歩（入力・移動・lead確認0）は§4の再取得（`initial_recover`）、歩行中は移動後の回復（`post_move_recover`、理由 `UNSENT_DEADLINE`）。新しい一歩は準備50ms以上を空けられる拍に新しいIDで予約し、通常の検査（安全な床・保護・商品・金・BLOCKED）を全部受ける。準備が足りる時は取り下げた一歩と同じ拍へ出せる。
- 取り下げても動かないもの: sync12秒（確認した最後の移動、または階の公開から）、歩行45秒、セッション180秒、入力16回、イベント64、店の経路の親期限（入口・下・上の経路の親、続きの期限）。計画できる画面が来ないまま12秒に達すれば従来どおり `beat` で終わる。歩行中の一歩を取り下げる時は、その一歩に付いていた待ちと証明（静止の待ちの親 `stationary_wait_parent`、入口の見直しの期限 `gate_refresh_deadline`、精細化した元の画面の期限、経路の観測 `route120` の期限）も一緒に消す。これらは取り下げた一歩の元の画面を使える間を区切る期限で、新しい一歩は自分の予約で scheduleD/visualD を凍結する。
- 取り下げないもの（従来どおり終わる、または従来の経路）: 入力なしで絵が動いた（`movement`）、床の画面でない（ポーズ・不明・商品が見えた）、商品の判定の途中、経路なし、時間の上限、BEGINの許可の後（state2〜4。UNKNOWNは再送しない）、締切の内のcomplete(0)（§4）、権限の失効、取消。枠取りの一歩、扉を開けた直後に入る一歩の親（`opened_entry_parent`）、通路の待ち、`reserve()` の内の LATE/STALE、その階の最初の入力が動かなかった後の取り直しの一歩（入力あり・lead未確認。§7の取り直しが決める）は対象外。
- 送る窓の超過の入口: tick が締切の超過を見た時、締切の後のBEGINの拒否、アプリの票の検査が締切の後の送信を断って報告する complete(0)（BEGINを呼ばない）のどれでも同じ扱い。出し直しの待ち（state0、`screen` で閉じた一歩、`continuous_pending`）の間に、tick がその出し直しの票（continuous ticket）の締切の超過を見た時（`late`）も同じ。待ちの間に過ぎた他の期限（証明の期限・精細化の予定など）は時間の上限で、従来どおり `late` で終わる。
- 店の経路の一歩（入口・下・上の経路 `route_still162`/`route_withdraw162`、一部の商品の一歩 `partial_wait162`）: 検査が通らない静止の画面（画像の移動0）では、未送信の予約を取り下げて何も送らず、検査を通る画面を親期限の内で待つ。入口・下の経路と一部の商品の一歩は、商品の根拠（商品の状態・保護・商品のマス）が元と同じ画面だけを待つ（違えば従来どおり終わる）。上の経路は従来の自分の待ち（観測した世界 `upper_observed_world124`、TEST124/158。商品の一部⇔全部などを同じ世界とする）の内で取り下げる。どの経路も、経路の静止の検査を通らない画面では何も送らない。通ればその画面から同じ経路の一歩を新しいIDで出す。親期限に達すれば従来どおり終わる。商品のマスへは歩かない検査、保護、商品優先は変えない。通らない読みが続く間は、一部の商品の一歩を予約しない（`reserve()` の門）。
- BEGINの拒否: 拒否した後に、同じ静止の確認と画像の移動の確認をする（許可の前は従来どおり確認しない）。
- 入口の奥の床（FR-161-MOUTH-FLOOR-BEYOND、`mouth_scene162`）: 通路の入口（`passage_mouth` の10か所）が土と読め、通路に沿った次のマスが床と読め、どちらも保護でなく、lead確認済みで、入口の内側の隣のマス（FR-080が閉じた入口を判断するマス）に立っていて、その階でその入口をまだ押していない時、経路の選択だけ入口を床として扱う（地面の記憶と同じく、比較・移動の判定・商品・安全の検査はSceneの読みのまま）。入口への一歩は通路の一歩（reason10、TEST157の安全の確認）で、1回押す。結果はACKと実変位が決める（歩いた・掘って開いた・動かない）。動かず開かない（strict BLOCKED）なら、FR-080の閉じた入口の結果（次の候補かリスタート）に進み、その入口へは再び押さない。押した記録は送信の許可（BEGIN）の時に付け、階が変わると消す。掘って開いた入口がまた土と読める時も2回目は押さない（従来の土の入口の結果）。金壁の根拠なしに掘らない規則の例外はこの1マス・1回だけ（[要件](../requirements/necrogold.md)）。
- 壁の正面の下の床（FR-161-WALL-FACE-FLOOR、`ng2_wall_face_floor162`）: 土と読めたマスの上のマスが土か石なら、壁の正面が掛からない下の帯（マスの行20〜30）で読み直し、帯が床の色なら床と読む。帯が暗い時・上のマスが壁でない時は変えない。金壁・石・扉・商品・保護の読みは変えない。
- 既存の試験: 「静止の画面で未送信の一歩が止まる」ことを前提にした試験は、規則なしの写し（`NG2_TEST_WITHOUT_UNSENT_REPLAN`、[試験の層](../../tests/native_layers.py)）で画面と確認を変えずに走らせ、製品での違いは一覧（`tests/data/earlier_rules_on_product142.json`）で固定する。

## TEST163の入力の前の待ち・遅れた商品の判定の取り直し・割れ目の壁の停止

[計画](../plans/test163-idle-band-late-retake-crack.md)・[レビュー](../reviews/test163-idle-band-late-retake-crack-review.md)。原因と対策は画像で利用者へ示し、了承を得た（「進めていいよ」2026-12-23）。入力権限・prefix・owner/世代・取消・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・自動購入なしと、§4〜§6の値（商品の判定の枠＝撮影から150ms・worker 100ms、階ごとの取り直し2回、店の経路の親期限、sync12秒、歩行45秒、セッション180秒）は変えない。

- 入力の前の待ち（FR-163-IDLE-BAND、`idle_band_frame163`）: 通路の探索の間（`passage_active`）で、送信中でなく（input_state 0）現在の命令が無く、取り下げた判定が待っていない時（`withdrawn_wait163`: 出し直しの待ち・計画し直しの待ち・静止の引き継ぎとその再試行・ゲートの更新・地形の更新・観測の更新・経路の待ち・精細化の段階のどれでもない）、床の画面で金の読みが不定（金UNKNOWN・山が100以上135未満、商品UNKNOWN、足元が床、金壁・商品・保護のマスなし）、基準の画面も床・商品UNKNOWN・足元が床、新しい取得で鮮度の内、基準からの画像の移動が0（`ng2_motion` がBLOCKEDでずれ0）なら、その画面を捨てる（公開の状態で増えるのは `capture_count` と `discarded_frames` だけ）。捨てた画面は場面・拍の標本・回復の記録・イベントを変えない。その後は次の画面が決める（`idle_band_hold163`、2周目レビュー）: 捨てた画面より新しい画面を受け入れるか、新しい不定の画面が1つのマスの規則を満たす（`uncertain_gold_frame`。最新の絵が受け入れた場面とまた合う）まで、一歩を予約しない。この待ちは、捨てた時に受け入れていた画面の取得IDに結び付く。拍の当てはめ・予定した拍・期限は変えないので、待つ間に拍が過ぎた時は従来の規則がそのまま決める（階の最初の一歩は拍の取り直し `initial_recover`、一歩の後は予約の無い拍を逃した時と同じ `late`）。金が読めた・商品が見えた・保護がある・絵が動いた・重なる画面・予約がある時（従来の `uncertain_gold_frame` と FR-161-UNSENT-REPLAN）・取り下げた判定が待っている時（待ち自身の規則がマスの読みを比べる）は従来どおり。捨てた画面は場面を更新しないので、不定の画面だけが続けば、受け入れた場面が鮮度の3秒（FRESH）を過ぎた時に従来どおり `stale` で終わる。
- 遅れた商品の判定の取り直し（FR-163-LATE-RETAKE、`late_owner163`・`late_retake163`・`late_retake_observe163`）: 店の経路（入口・下・上）の判定の段階、枠取りのデータ判定、枠取りの一歩の後の判定のどれか1つだけが持つ判定が、枠（撮影から150ms、または worker 100ms）に間に合わなかった時、`late` で終えずに判定の仕事だけを取り下げ、持ち主の状態（経路の段階・一歩の数・親期限）を保って次の画面を待つ。次の画面が同じ絵（同じprefix、床の画面、商品の状態と金壁が同じ、足元が床、保護が同じ、1つのマスの規則 `still_view_tiles`、画像の移動0）なら、持ち主自身の結び直しでその画面から判定を出し直す。回数は階ごとの取り直しの予算（`cycle_retry_used<2`）を既存の `cycle_retry_wait` と共有し、3回目は従来どおり `late`。絵が変わった（移動・商品の状態・金の状態・足元・保護）時、親期限に達した時（待ちの間の画面・遅れて戻った結果のどちらでも）、持ち主が2つ以上・0の時は従来どおり。次は取り直さない（従来どおり `late`）: 判定の仕事が別の規則の証明の同一性になっている時（TEST124の投影が有効）、枠取りのデータ判定で画面が関係を満たさなかった印（`cycle_full_data_blocked`）が付いた時、入力を予約した後（商品が全部見えている時は最初の tick が保持のPAUSEを予約する）。worker がまだ動いている間に来た画面は判定を終わらせず、worker が戻ってから取り直す。古い画面・鮮度切れ（撮影から150msを過ぎた）・読めない画面は待つ。遅れた結果に陽性の手掛かりがある時は従来どおり候補として保持する（陰性にしない）。枠の値と親期限は延ばさない。
- 割れ目の壁の報告（FR-163-CRACK-STOP、`ng2_controller_crack_at`、ABI追加。受けた後の動きは TEST164 で停止からリスタートに替えた。下の TEST164 の節）: アプリは周回のprofileの各画面で `ng2_crack_scan_rgba` を読み、対象（土壁・1番硬い壁の割れ目）がある時だけ、その画面の観測の直後に報告する。コントローラは次を全部満たす時だけ受ける（返り値1）: 終了していない・終了の要求中でない・この実行でまだ受けていない、種類が土か1番硬い壁、マスが画面の内で自分のマスでない、報告の取得IDとprefixが受け入れた最新の画面と同じ、その画面が床の画面で商品UNKNOWN、そのマスの読みが土か石、段階が SEARCH・FLOOR・SYNC・WALK、最初の指定リスタートが済んでいる（`initial_restart_active` でない）、報告の時刻がその画面の取得の終わりとコントローラの時計より前でない、入力は「無し」か「予約しただけの MOVE」（送信の始まった入力＝状態2〜4の間と、PAUSE・RESUME・RESTART の予約中は受けない。割れ目は次の画面でも見えるので、その一歩が決まった後の画面で受ける）、商品の判定・店の経路・枠取り・不規則の回復・リスタートの譲りの持ち主が無い。受けた時は記録（種類・マス・一致度・段階・取得ID・prefix・時刻）を残し、通常の終了（`finish`、理由 `crack`＝21）へ入る: 未送信の予約は取り下げ（FR-161 の取り下げ直しは `screen`・`late`・`capture` だけが対象で、`crack` は対象外）、PAUSEで止めて終わる。新しい入力の種類・期限・権限は足さない。受けない時は何も変えない（公開の状態が1バイトも変わらない）。商品が見えている時は商品の判定が優先する（周回のprofileでは、商品の判定が待つ間と店の経路の合間は終了の要求中で、その条件が先に断る。商品・持ち主の条件は2つ目の守り）。
- 割れ目の壁の停止の外側: `cycle_fail`・`cancel` が受ける外部の理由の上限は従来の `geometry`（20）のまま（`crack` は報告の入口だけが作る）。アプリは判定に使った画像を保存の対象に固定し（`pinDispatchSourceLocked`。保存の順位は終了の画像の直後）、終了の記録に `crack`（schema `ngg2-crack-v1`）を書く。iSH は理由21を従来の「不明な停止」の系統（その周を終える）として扱い、壁の種類とマスを表示する。ポーズ画面を確認して終わった時（記録の `paused` が1）は「ゲームはポーズ画面で止めています」、確認できずに終わった時は、ポーズ画面にできたかを記録から確認できなかった旨（ゲームが動いている場合がある）を出す。この版は自動でリスタートしない（TEST164 で切り替えた）。
- 記録と再生: トレースの種類29（`CRACK_AT`）が報告の引数と結果を残し、`tools/replay_trace.py` が再生する。
- 既存の試験: 「予約なしの待ちで足元の読みが揺れた不定の画面で止まる」「データ判定が遅れたら終わる」を前提にした試験は、規則なしの写し（`NG2_TEST_WITHOUT_IDLE_BAND_LATE_RETAKE`、[試験の層](../../tests/native_layers.py)）で画面と確認を変えずに走らせる。

## TEST164の割れ目の階のリスタート・最後の移動の確認・宝箱のある値段の行・判定の待ちの間の扉のマス

[計画](../plans/test164-crack-restart-settled-goods-doorway.md)・[レビュー](../reviews/test164-crack-restart-settled-goods-doorway-review.md)。原因と対策は画像で利用者へ示し、了承を得た（「割れた壁は良さそうなのでリスタートするようにしていい」「進めていいよ」2026-12-23）。入力権限・prefix・owner/世代・取消・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・自動購入なしと、期限・予算の値（歩行45秒、セッション180秒、リスタート12回、一歩の確認8回、商品の判定の枠）は変えない。

- 割れ目の階を離れる（FR-163-CRACK-STOP の2つ目の版、`crack_leave`）: 報告を受ける条件は TEST163 のまま。受けたら停止せず、候補の無い階と同じ道（段階 FLOOR → PAUSE → RESTART → 新しい階の指紋の変化）でその階を離れる。金壁・通路の候補があっても離れる。予約しただけの一歩は取り下げ（NOT_SENT のイベントの理由は `crack`）、一歩の待ちと証拠・通路の候補・拍のモデルを片付ける。新しい入力の種類・権限・期限は足さない。
- 離れる途中の印（`crack_leave164`）: 印がある間は、拍の標本を取らず、次の報告を受けず、金や通路が見えても取り消さない。マスの分からない金が見えても `NO_PATH` で終わらない（`restart_intent` は「候補が無い」ことの権限なので立てない）。商品が見えたら商品の判定が優先し、印を下ろす。印は、新しい階の始まり・商品の保持・不規則の回復の始まりで下ろす。
- 回数: リスタートが上限（12回。まとまりの中の回はTEST166から48回）に達した階では報告を受けず、その階を従来どおり進む。「候補の無い階」の証明の引き継ぎ（`CLEAR_SEARCH_LIMIT`）は割れ目の階へ広げない。
- 記録: 受けた報告を順に最大12件（TEST166から48件）残す（`ng2_controller_crack_record`、ABI追加。`ng2_controller_crack` は最後の1件）。アプリは終了の記録の `crack`（schema `ngg2-crack-v2`、`records`）に書き、判定に使った画像を全部（TEST166から、最後の12件）、停止・商品・リスタートの証拠の後の順で保存の対象にする。iSH は、その回で受けた割れ目（壁の種類・マス・画像の名前）を結果に表示する。理由21は過去の記録を読むために残す（製品では新しく起きない）。
- 最後の移動の確認（FR-164-SETTLED-MOVE、`ng2_motion_settled`）: 一歩の結果の確認の最後の1回（最初の確認から1拍以上後なので、カメラは止まっている）で、通常の判定 `ng2_motion` が UNKNOWN の時だけ使う。区画の多数決の「半分以上」を、どこかのずれで一致した区画の中で数える。条件: 賛成4区画以上、2番目の2倍以上、画素のずれが1マスの倍数で0でない、壁と床の並び（`tile_map_registers`）が同じ移動で成り立つ。使うのは送った向きの1マスの MOVED だけで、動かなかった・扉が開いたなどの結果はこの判定から作らない。7回目までの確認、他の比較（静止の確認・結び直し・取り下げ）は従来どおり。
- 商品の全部が見えたかの判定（FR-164-PRICE-ROW-VIEW、`ng2_goods_price_row`）: 3つの値段の墨の箱が、指輪を探す側（Ring・Controller）と同じ値段の行の決まり（`ng2_price_row_layout`。宝箱の値段だけが7〜9行低い）を満たせば、3つの値段が見えたとする。看板1枚・上の扉の店だけの補いは外した。見えた後の商品の判定・陽性の保持・陰性の証明は変えない。
- 判定の待ちの間の扉のマス（FR-154-DOORWAY-STEP の続き）: 扉を開けた後の「読みが揺れても扉のマスへ1歩入る」関係（`cycle_doorway_relation`）を、商品の判定が次の画面を待つ間（OBSERVE_MORE）にも使う。順番は、新しい画面での判定し直し・待ちが先で、どちらも使えず `screen` で終わる所だけ、保護か経路の読みだけが違い関係が成り立てば、終わらずに一歩を出す。期限（`continuation_deadline_ns`）は延ばさない。関係の条件（扉を開けた直後・同じ扉・同じ決定・足元と扉のマス・画像の移動0・商品は一部だけ）は変えない。商品が全部見えた画面は、そこで判定する。
- 既存の試験: 「割れ目で停止する」ことを前提にした3件は、最初の版の写し（`NG2_TEST_WITHOUT_CRACK_RESTART`、[試験の層](../../tests/native_layers.py)）で画面と確認を変えずに走らせる。扉を開けた直後の商品の読みの変化で「停止する」ことで元の規則の守りを確かめる7件は、扉のマスの待ちだけを外した写し（`NG2_TEST_WITHOUT_DOORWAY_WAIT`）で同じように走らせる。

## TEST165の移動の2つの証拠・止まらずに続けるループ・アプリの中からの要求

[計画](../plans/test165-nonstop-loop-app.md)・[レビュー](../reviews/test165-nonstop-loop-app-review.md)。利用者の指示（2026-12-24「（停止を）無くせ」「停止したところはこれまで通りちゃんと直せよ」「次の実機テストからは本番UIを実装してそれでやろう」）による。制御の入力権限・prefix・世代・取消・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・自動購入なしと、1回の中の期限・予算の値は変えない。

- 入力の前の画面（FR-165-SECOND-VIEW、`second_view_motion165`）: 送った一歩について、送る直前に受け入れてある床の画面が、一歩を決めた画面より新しければ残す。結果の確認の最後の1回（8回目）で、これまでの判定と落ち着いた絵の判定（TEST164）の後もなお UNKNOWN の時だけ、残した画面と比べる。使う答えは、送った向きの1マスの MOVED・扉が開いた・壁を掘れたの3つだけ。「動かなかった」は作らない（次の入力を許すことになるため）。7回目までの確認は従来どおり。
- 動いた先のマスの読み（FR-165-ENTERED-READING、`entered_wall_reading`）: 区画の多数決が送った向きの1マスを示し、行き先のマスが床と読めない時、壁と床の並びの既知16マス以上・違い1割以下で同じ移動が成り立ち、並びが「動いていない」を否定するなら MOVED とする。行き先が金・商品・保護のマスの時は従来どおり認めない。
- 続けるループ（`NG2LoopDriver`、アプリの中）: 回の中の判断と入力はコントローラだけが行う。ループは終わった回の後に、外のクライアントと同じ要求を同じ順（準備・開始・状態・回収・受領の返事・再開）で出すだけで、入力を作らない。
  - 続ける終わり方: 画面・移動・取得・道・拍・リスタートなどの読みの停止、商品を判定できなかった店、記録・回数・保存の区切り。次の回は `initial_restart` で始まり、その階を離れる。未判定の店は陰性にせず「判定できなかった店」として数える（MODE-01）。
    - 送り終えた入力（`input_state` 3）の後に期待した画面を確かめられずに終わった回も、読みの停止として続ける（TEST171、FR-171-FINISHED-TAP-GOES-ON、`NG2LoopPolicy.inputUnknown`。[計画](../plans/test171-finished-tap-goes-on.md)）。入力は送り終えてACKが返っている（ゲームが処理し終えた証明ではない。制御は通常、ACKの後3〜4秒待ってから終わる。取消や期限で早く終わった回も同じ扱いで、遅れて効いた入力と次の入力が重なる場合は未観測。[レビュー](../reviews/test171-finished-tap-goes-on-review.md)）。次の回は入力の前に必ず画面を読み直し、ポーズ画面ならRESTART、床ならPAUSE→RESTART（床に商品が見えていれば判定が先）、どちらでもなければ何も送らない。この時も、最後の回の理由がゲームから離れた・画面ロック・リモート操作の一時停止なら、その理由で止まる。
  - 必ず止まる終わり方: 対象・対象かもしれない商品（制御・保存画像の再判定・不規則処理のどれか1つでもそう言う時。利用者の停止より優先）、利用者の停止・ゲームから離れた・画面ロック・リモート操作の一時停止、入力の結果が不明（入力がまだ届いていないかもしれない時: `input_state` が2・4・定義の無い値・状態に無い、`ui_frozen`、理由 `unknown_input`。UNKNOWN無再送）、保存領域の不足。
    - 「ゲームから離れた」の中で1つだけ止めずに続ける（TEST171、FR-171-RETURN-AFTER-OWN-PAUSE、`NG2LoopPolicy.returns`。[計画](../plans/test171-return-after-own-pause.md)）: その回で最後に送った入力が自分のポーズ（ACKあり）で、そのポーズにポーズ画面を受け取った印（`observed_capture_id`）が付かないまま回が終わり（`pauseUnseen`）、前にあるのがゲームでもLoopCtrlでもホーム画面でもない別のアプリの時。ポーズが通知の帯に当たって通知のアプリが開いた形で、次のまとまりの最初の回がいつもどおりゲームを開く。続けて2回は戻らない。前にあるものが分からない時・ホーム画面・LoopCtrl・ポーズ画面が見えた後は、今までどおり止まる。取り消すのは「離れた」の停止だけで、ほかの止まり方（上の一覧、画面ロックで終えたまとまり、進めないまとまりが3つ続いた時）は戻る時にも先に決まる。制御とRuntimeの「前面でなければ入力を送らない・回を理由3で取り消す」は変えない。
  - 歯止め: 1回もリスタートできない周が続けて3つ、または店を1つも確認できない読みの停止が続けて10周で終わる。
  - 見つけたことは、分かった時点で（状態の `stop_reason`、または回の記録を読んだ時）保存先の状態へ先に書き、その後で受領の返事をする。以後の回収の失敗・開始の拒否・利用者の停止・通知の設定・前回の残りの別の回のどれがあっても、次の回は始めず「見つけた」で終わる。次を始めるのは利用者が「見送って続ける」を選んだ時だけ。終わりの記録が無い回は、途中の記録（checkpoint・irregular）が1つでも対象・候補と言えば見つけた扱いにする。終わりの記録が無く保存も失敗した回の後は、店の中身を誰も言えないので続けない。
  - 受領の返事の最初の答えは「まだ」（`accepted` false）なので、同じ返事の要求だけを最大60秒くり返す。回の取り出しはやり直さない。
  - リモート操作の一時停止は、回の途中でも間でも、その場で「一時停止」として終わる。残った回は次の開始で取り出す。
  - 本体が通知しない見つけ方（ポーズの確認の前に終わった・保存画像の再判定だけが言う・前回の残り）は、ループが通知する。
  - 続けた読みの停止は1件ずつ理由・画面・全画像を残し、件数を画面に出す。ループが続くことは原因を直さない理由にならない。
- 持ち主（`NG2Runtime.appOwner`）: アプリの中のループは固定の名前 `necro-app-loop` で要求する。外からの要求は、サーバーが `_necro_owner` を鍵の識別子（16進8桁）で上書きするので、この名前になれない。持ち主が在席かの確認（`ownerPresent`）はこの名前を在席とみなすが、リモート操作の一時停止・取消・画面ロック・ゲームが前面にあることの確認は外のクライアントと同じに働く。
- 1回の起動で始められる回の数（`processRunLimit`）: 128から4096。この集合は同じ番号の再使用を断るためだけにある。保存量の上限（16枠・128フォルダ・空き容量）は変えない。128は約2時間で尽き、続けるループが必ず止まる。4096件の番号は約0.4MB。Swiftの試験は128のまま走らせ、上限に達した時の断り方を確かめる。
- 受領の返事: アプリの中のループは、回のZIPを自分の保存先へ書き、ハッシュを確かめてから `published` を返す。壊れた記録・足りない記録には返事をしない。受け付けた後で同じ返事をもう一度聞かれたら、同じ受領を返す（中身の違う返事は -32602）。最初の保存に失敗して回復した回も同じ（FR-170-RECEIPT-ASKED-AGAIN、TEST170。それまでは回復待ち -32094 を返し、読むだけの回復をもう一度始めていた）。商品も読みの停止も無い普通の回は、画像を除いた記録（トレース・イベント・終了の記録）を残して返事をする。

## TEST166の遊んでいる間の保存・扉のマスへ先に入る・ずれは上下左右だけ・まとまりの中のリスタート48回

[計画](../plans/test166-save-during-play.md)・[レビュー](../reviews/test166-save-during-play-review.md)。原因と対策は画像で利用者へ示し、4件とも了承を得た（「全部進めて」2026-12-24）。制御の入力権限・prefix・owner/世代・取消・凍結期限・商品優先・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・自動購入なしは変えない。値を変えるのは、続けるまとまり（`continuous_campaign`）の中の1回のリスタートの上限だけ。

- 遊んでいる間の取り出し（FR-116-CAMPAIGN-COLLECTION-BARRIER、`campaignReleased`）: まとまりが動いている間、記録の取り出し（manifest・chunk・batch・record）と受領の返事（published）は、次の回へもう進んだ回だけに許す。条件は、同じ持ち主・同じまとまり・動いている回より前の番号・封印済み（`seal`）・終了済み・その回の全部の処理（取得・主処理・保存・判定・再開の制御）が戻っていること。1つでも欠ければ、今までどおり `-32094`（後で）を返す。動いている回・封印の途中の回・ほかのまとまりは対象にならない。取り出しは読むだけで、入力・期限・次の回の始まりに関わる値を変えない。TEST116の計画5節の「まとまりの全部が止まるまで取り出しを断る」規則は、この条件に置き換える。
- 掃除（`storage_retention`）と新しい開始は、今までどおり、まとまりが終わり全部の処理が戻ってからだけ受ける。遊んでいる間に受領を済ませた回のファイルも、その掃除まで残る。
- 保存量: 未受領の枠16（1枠244MiB）は変えない。受領済みの回は枠から外れるが、残っているファイルの実際の量を同じ総量の上限に数える（条件名 `quota_published_bytes`）。フォルダ128・空き容量・1まとまり48分も変えない。`campaign_status` の `child_limit` は未受領の枠の数（16）のままで、遊んでいる間に受領が済むまとまりの `children` は16を超え得る（最大128）。iSHのクライアントは遊んでいる間に受領しないので、16を超えない。枠の残りだけを理由にまとまりを伸ばして、空き容量の見積りを超えない。
- 変換する画像（manifest の `images: "shop"`）: 指定した時だけ、普通の回（店を対象なしと判定し、区切りで終わり、対象・候補を示すものがその回のどこにも無い）の画像を、店の1枚だけPNGにする。普通でない回・取り戻した回・指定の無い要求は、今までどおり全部の画像。ほかの値は `-32602`。画像の記録（capture_id・時刻・元の画像のSHA-256）は全部残し、manifestは `complete: false` になる。変換しなかった元の画像のファイルは、受領済みの記録の中のSHA-256と一致した時だけ掃除で消す。
- 順位: 遊んでいる間の書き出しは1枚ずつ、アプリ側の保存も含めて `utility` の優先度で行う。まとまりが終わった後は最大4枚を並べて変換する。
- ループ（`NG2LoopDriver`）: 保存の途中も0.25秒ごとに状態の確認（keepalive）を挟む。持ち主の期限5秒は変えない。利用者の停止・見つけたことの保存は、保存の終わりを待たない。遊んでいる間の保存に失敗した回は、まとまりが終わった後に今までの手順で取り出す。受領の返事は、今までどおりZIPを書いてハッシュを確かめてから出す。
- 終わりの条件の記録: 次の回の枠を取れなかった時、断った条件の名前と値を、その回の記録（種類 `storage_admission`）に残す。余地が無ければ書かず、まとまりの終わり方は変えない。
- 測る: アプリは回ごとの保存の始まりと終わり、まとまりごとの待ち（終わり・記録・掃除）を、制御の記録と同じ時計で残す。`tools/device_report.py` が、保存中とそれ以外の入力の遅れを並べる。
- 扉のマスへ先に入る（FR-154-DOORWAY-STEP）: 開けた直後の扉のマスへの1歩（`cycle_doorway_relation`）は、判定した時の画面が戻るのを待つ前に出す。TEST164は、待っても戻らない時の最後にだけ出していた。店の明かりがついて床の読みが変わったままになると、待っている間に期限が切れた（`fcc9ed37`）。画面を読み直せる時は、今までどおり読み直しが先。関係の条件（`cycle_doorway_relation`: 直前に同じ向きに開けた扉・同じ判断・画像の移動0・行き先は床・候補なし）は変えない。画面が動いていなければ、扉のまわりと店の壁の読み（金を含む）が変わっていても出す。商品は、入ってから今までどおり判定する。
- 壁と床の並びで比べるずれ（FR-154-TILE-REGISTRATION、`tile_map_registers`）: 1歩で起こり得る上下左右だけを比べる。斜めのずれは1回の入力では起きないので、一致しても反証にしない（`addb62c1`）。
- まとまりの中のリスタートの上限（FR-142-CAMPAIGN-CLEAR-LIMIT、`CAMPAIGN_RESTARTS`）: 12から48。1まとまり48分・1回180秒・方向入力16回・歩行45秒は変えない。上限に達した時の引き継ぎと停止は12回の時と同じ。イベントの表は128件、割れ目の報告は48件。画像を保存の対象にするのは今までどおり12件ずつで、候補の無い階を離れる判断は最初の12件、割れ目は最後の12件（どの階の判断も、記録とトレースの縮小画像には残る）。イベントの表が一杯になった時は、今までどおり `limit` で終わる。まとまりでない回は12回のまま。受領した106回で、12回に達したのは5回だった。
- 既存の試験: 扉を開けた直後に「待つ・止まる」ことで以前の規則の守りを確かめる試験は、この順番だけを外した写し（`NG2_TEST_WITHOUT_DOORWAY_FIRST`、[試験の層](../../tests/native_layers.py)）で画面と確認を変えずに走らせる。製品で結果が変わるケースは `tests/test_native_doorway_first_earlier166.py` が1件ずつ挙げ、ほかが変われば落ちる。

## TEST167の開けた扉へ向きに関係なく入る・商品の行を1つの決まりで探す・端に金壁が見える階の通路

[計画](../plans/test167-doorway-price-row-far-gold.md)・[レビュー](../reviews/test167-doorway-price-row-far-gold-review.md)。原因と対策は画像で利用者へ示し、3件とも了承を得た（「いいよ」2026-12-24）。制御の入力権限・prefix・owner/世代・取消・凍結期限・予算・商品優先・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・自動購入なしは変えない。値は変えない。

- 何も読めなかった判定の後の一歩（TEST172で一般化、FR-172-EMPTY-WALK、`cycle_empty_walk172`。TEST167では開けた扉の所だけ: FR-167-DOORWAY-EMPTY）: 商品が一部見えている画面で、商品の判定が何も読まなかった（UNKNOWN・INCOMPLETE・行0・一部0・`partial_safe_no_positive` なし）。その画面に通常の一歩（`cycle_partial_choice` が選んだ向き、`cycle_choice_valid`）がある。この時は未確定で終えず、`OBSERVE_MORE` で次の静止した画面を待ち、その一歩を出す。向きも、直前の入力が扉を開けたかも問わない（TEST167の `cycle_opened_partial` の限定は外した）。
  - 1歩の確認は今までの一歩と同じ（`cycle_partial_comparison` か `cycle_doorway_relation`、予約、BEGIN）。行き先は床と読めたマスだけで、商品のマスへは入らない。待つ期限（`continuation_deadline_ns`）も同じ。
  - 判定は UNKNOWN・INCOMPLETE のまま、店は数えない。一歩の後の画面で判定し直す。また何も読めず、通常の一歩があれば、もう一歩進む。通常の一歩が無い画面（先が商品・壁、保護のマス）では今までどおり未確定で終わる。歩く長さは親期限・歩行45秒・入力の回数・セッション180秒で止まる。
  - 候補・対象は今までどおり保持して止まる。一部を読んだ判定・遅れた判定・失敗した判定・古い取得の判定・入力の途中・リスタートやポーズを試みた後・保存の失敗・3つとも見えた後では働かない。
  - 上の扉だけの `cycle_framing_admit`（TEST097）は残し、この規則より先に見る。入った後の枠の信用（`cycle_framing_credit`）を使う道があるため。
- 商品の行（FR-167-RING-PRICE-ROW、`price_rule_rows`）: 核の行探しが行を見つけなかった時、完全な看板（高さ29。TEST168から29か30）の左右で、3つの商品の所が明るく、値段の証拠が見え（`ng2_goods_row_seen`）、3つの値段が1つの行をなす（`ng2_goods_price_row`: ふつうの値段は同じ帯、宝箱の1つだけ低い）所を行にする。画面の判定（`ng2_merchandise`）と同じ関数で、看板の枚数を問わない。
  - 行は商品を探す場所で、対象なしの根拠ではない。対象なしの証明（policy）と制御の受け入れの条件は変えない。画面が商品を一部と読んだ時は、行があっても未確定のまま。
  - 看板1枚の時だけの画面全体の探索（`ng2_shop_lower_price_geometry`、FR-117）は製品から外した。看板1枚で値段が3つとも離れて読める時の証明（layout 3）は、同じ行から今までどおり作る。封印済みの核（`tools/ring_native`）は変えない。
- 壁の列の欠け（FR-167-FAR-GOLD-GAP、`passage_wall_gap`）: 金の状態がCLEARの時に加えて、金の反応が見えているがどのマスにも入らない時（`unlocalized_passage_view`: 反応の強さ135以上・金のマス0・商品0・保護0）にも使う。その金は部屋の外に描かれているので、列のすぐ外の壁の読みの代わりの外側の証拠にする。
  - ほかの条件は変えない: 欠けは床か不明、両隣は壁、外と内は壁でない、列に壁3つ以上、暗い角でない、内側へ観測済みの床で届く。金のマスが1つでも読めれば金壁が先。
  - 見えている金は店なしではない（TEST092）。候補が壁と分かった時・候補が無い時は `no_path` で終わり、リスタートしない。
- 既存の試験: 以前の規則の守りを確かめる試験は、規則ごとの写し（`NG2_TEST_WITHOUT_DOORWAY_EMPTY`・`NG2_TEST_WITHOUT_FAR_GOLD_GAP`・`NG2_TEST_WITHOUT_RING_PRICE_ROW`、[試験の層](../../tests/native_layers.py)）で絵と確認を変えずに走らせる。製品で結果が変わるケースは `tests/test_native_earlier_rules167.py` が1件ずつ挙げ、ほかが変われば落ちる。製品はこの3つを定義しない。

## TEST168の値段の墨の余白（横4画素・上下1行）と行探しの看板の高さ

[計画](../plans/test168-price-ink-rows.md)・[レビュー](../reviews/test168-price-ink-rows-review.md)。原因と対策は画像で利用者へ示し、了承を得た（「いいよ、直して出し直して」2026-12-24）。制御の入力権限・prefix・owner/世代・取消・凍結期限・予算・商品優先・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・自動購入なしは変えない。値は変えない。

- 商品の行の証拠（FR-168-PRICE-INK-ROWS、`ng2_goods_row_seen`）: 3つの商品の所（cx−17〜cx+17、sy+24〜sy+65）と、3つの値段の墨が、隠れうる画素（固定の表示6つと拍の棒の帯 y352〜）にかからない時、その行の証拠は見えている。
  - 値段の墨は、cx−11〜cx+11 の白い画素を、値段の行の決まりが読む行（sy+69〜sy+91）の全部で読む。墨の箱を横に4画素・上下に1行ひろげて確かめる。横の4画素は、同じ値段の数字が4画素まで離れて並ぶため。上下は1行で、値段は1行の並びなので、墨のすぐ外の行が隠れうる画素でなければ全部見えている。
  - 今までは上下も4行で、読む行は sy+88 まで。一番下の商品の行（sy 261）の宝箱の値段（y343〜350）が帯にかかると読まれた（TEST159 `da867cbe`）。
  - 墨の無い値段は見えていない。商品の所の確認、隠れうる画素の表、帯は変えない。
  - 写しは3つで、同じ決まり: 共有の定義（`NG2ShopPriceGeometry.h`。画面の判定 `ng2_merchandise` と行探し `price_rule_rows` が使う）、核の `row_seen`（`tools/ring_native/observe.c`）、Pythonの `_row_seen`（`necroprobe/target_assessment.py`）。試験が一致を確かめる。iSHの補助（`ring-i386`）は核から作り直し、台帳に結ぶ。
- 行探しの完全な看板（`price_rule_rows`）: 看板の箱の高さが29行か30行（`y1−y0` が29〜30）。看板1枚の証明（TEST121〜）と同じ読み。幅36以下・`structural_face`・商品の明かり・値段の行は変えない。
  - 変えない: 看板1枚の古い補い（29行）と、対の看板の証明（29行の実在）。
- 行は商品を探す場所で、対象なしの根拠ではない。対象なしの証明（policy）と制御の受け入れ（`cycle_negative_witness`）は変えない。画面が商品を一部と読んだ時・店の目印が無い時は、行があっても未確定のまま。

## TEST172の扉の一歩の引き継ぎ・取り直しの時間・最初の画面の待ち

[計画](../plans/test172-receipt-fixes.md)・[レビュー](../reviews/test172-receipt-fixes-review.md)。利用者の指示（2026-12-26）「不具合見つけたら、対応をこっちに確認せずに直して良いよ」により、直す前の確認は省いた。制御の入力権限・prefix・owner/世代・取消・凍結期限・予算の値・商品優先・ACKと実変位・UNKNOWN無再送・未観測商品の陰性化禁止・自動購入なしは変えない。画面の読み・商品の判定・Swiftは変えない。何も読めなかった判定の後の一歩（FR-172-EMPTY-WALK）はTEST167の節に書いた。

- 引き継いだ扉の一歩の条件（FR-172-HANDOVER-EDGE、`cycle_full_result_fits`・`cycle_full_direct172`・`transferred_direct172`）: 3つとも見えて判定が不明の時の一歩（TEST108）の形の確認は1つで、許す時（`cycle_full_admit`）と、次の静止画面の2回目の読みへ引き継ぐ時（TEST124の `cycle_transferred_capture124`・`cycle_transferred_assess124`）が同じ確認を同じ条件で使う。
  - 条件: 行と1つの商品が一歩の後も中央の枠に入る。開けた扉の所から許した一歩だけ、余白が端で切れた1つの商品を残してよい（TEST109の許し）。許した時に「開けた扉の所から」を覚え、引き継ぎはそれを使う。引き継ぎが許しを使うのは、2回目の読みに行がある時だけ（許す時も行を求める）。
  - 入店の後に許した一歩（開けた扉の所でない）、枠の外の行・商品、良い印、何も読まない2回目の読みは、今までどおり一歩を取り下げる。
- 全部見えた商品の取り直しの時間（FR-172-RETAKE-WORKER-TIME、`cycle_retry_bind`）: 取り直し（遅れた判定の後のTEST111と、時間内に「不明」だった判定の後のTEST113。同じ静止画面で2回まで、対象なしだけを受け入れる）の期限は、結んだ時は親期限（`continuation_deadline_ns`）、仕事が始まった後は「仕事の開始から100ms」と親期限の早い方。取り直しの撮影からの150msは当てない。
  - 値は変えない: 150ms・100ms・親期限・取り直し2回。最初の判定は今までどおり「撮影から150ms」と「仕事から100ms」の両方。
  - 取り直しの後に一歩は出ない。受け入れるのは今の静止画面の対象なしだけ（同じprefix・`cycle_negative_witness`）。それ以外は保持で、3回目は `late`。
  - 今の画面であることは、絵の古さでなく、届いた画面で確かめる: 取り直しが待っている間に届いた画面は全部（階の最後の取り直しでも、`cycle_retake_watched172`）その絵と比べ、同じ静止画面でない画面が1枚でも届けば答えを採らずに終える。
  - 店の経路が持つ判定の取り直し（FR-163-LATE-RETAKE、`late_retake163`）は変えない。後に一歩が続きうるので「撮影から150ms」を保つ。
  - Runtimeは仕事を始めた後の期限（`deadline_ns`）を読んで判定へ渡す。Swiftは変えない。
- 最初の画面の待ちの見切り（FR-172-FIRST-VIEW-LIMIT、`first_view_hold`・`first_view_hold172`・`first_view_hold_ns172`）: 階の最初の画面が確定するまで何も送らない待ち（`initial_view_pending`・`initial_candidate_waiting`）で、判定した画面が続けて同じ1つの理由で保留になり、それが状態の変わり目の期限（`TRANSITION` 4秒）だけ続いたら、`screen` で回を終える。
  - 数える理由は2つ: 金が不確かなまま（`initial_uncertain_floor`）、静止した同じ画面で最初の画面の候補が無くその入口が壁でない（独立・同じ・閉じていない）。
  - 別の読み（揺れている・まだ同じでない・確定した）の画面が1枚でも入れば数え直す。途切れながら続く待ちは今までどおり同期の予算（12秒）で `beat`。候補の無い待ちの4秒（`screen`）は変えない。
  - 入力は増えない。回は「読めなかった回」として終わり、ループは次の回へ進む。値（4秒・12秒）は変えない。
  - 根拠（全受領1,626階）: この2つの理由が途切れずに続いた長さは最大0.44秒・1.66秒。利用者が手で動かした2回（TEST171 `f668ae12`・`db7d6d97`）は11.7秒。経過時間だけで切らない（候補が見え隠れして4〜8秒後に確定した回が4回ある）。
- 既存の試験: 置き換えた前提を確かめる試験は、新しい規則の無い写し（`NG2_TEST_WITHOUT_EMPTY_WALK`・`NG2_TEST_WITHOUT_RETAKE_WORKER_TIME`・`NG2_TEST_WITHOUT_FIRST_VIEW_LIMIT`、[試験の層](../../tests/native_layers.py)）で走らせる。製品で結果が変わる場合は `tests/test_native_earlier_rules172.py` が1件ずつ挙げる。

## TEST176の動きの答えの使い回し・1つのマスの規則の残り2か所

[計画](../plans/test176-motion-once-still-view-rest.md)。原因と対策は利用者が承認（2026-12-27）。入力の権限・窓・締め切り・送る直前の時計・ACKと実変位・UNKNOWN無再送・予算は変えない。

- 動きの答え（FR-175-BEGIN-MOTION、`view_motion`）: 制御が `ng2_motion` を頼む所は1か所だけ。最後の8つの答えを、2枚の画面の全バイトと向きで取っておく。同じバイトなら新しい計算と同じ答えなので、証明の中身は変わらない。答えは番号・時計・経路・入力の権限を持たず、各経路の証明の条件はそのまま要る。計算の失敗は取っておかない。保存する状態の写しには入らない。
- 1つのマスの規則の残り（FR-175-STILL-VIEW-REST）: 上の経路の一歩を予約した後（段階3）は、1つのマスの規則と動き0を満たす画面なら予約を守り、1回だけの取り直しを使わない（予約の前は今までどおり取り直す）。扉を開けた後の見直し（`update_gate_refresh` の `opened`）は、盤面の完全一致の代わりに1つのマスの規則（`still_view_tiles`）で比べる。
- 既存の試験: 経路ごとの使い回しの前提（比べ直しの回数）を確かめる試験は、使い回しの無い写し（`NG2_TEST_WITHOUT_MOTION_MEMORY`）で走らせる。

## TEST177の音量のバーの間のポーズ・確かめた通路と入口の揺れ

[計画](../plans/test177-volume-bar-first-view-flicker.md)。原因と対策は利用者が承認（2026-12-27）。入力の権限・窓・締め切り・送る直前の時計・ACKと実変位・UNKNOWN無再送・予算は変えない。

- ポーズの待ち（FR-176-VOLUME-BAR-PAUSE、`pause_waits`）: ポーズを予約する5か所（ふつうの階のリスタート・最初のリスタート・商品の前・回の終わり・想定外の画面）だけが、画面の写しの上の4行でボタンの列をまたぐ平らな帯（24点以上・境目1つまで・両端が窓の中）がある間、予約しないで待つ。待ちは必ず終わる: ふつうの階のリスタートは押せる状態になってから12秒（階の最初の一歩の予算が先に切れる時は、その1秒前）、ほかは各経路の今の期限の1秒前まで。その後は、何が見えていても今までの条件だけで予約する。画面の状態の読み・送る許可・`ng2_controller_restart_yield_ready` は変えない。
- 最初の画面の通路（FR-176-FIRST-VIEW-FLICKER、`first_view_flicker177`）: 続く2枚が同じ候補と同じ読みを示し、2枚目が階の最初の画面から200ミリ秒以上後なら、その候補は確かめた物になる。その後は、前の画面から動き0の画面で候補が足りなくても、入口が壁でない（不明・扉などが重なる）、または壁の読みが1枚だけなら、候補と予約した一歩を残す。足りない候補の入口が全部壁と読める同じ画面が2枚続いた時（または別の候補が2枚続いた時）は、今までどおり替える。入口が全部壁と読め、同じ画面に別の候補が見える時は、1枚で今までどおり取り下げる。残すのは「どこへ歩くか」だけで、その一歩を送る条件（足元と行き先の床・保護・拍・期限・出所の画面）は変えない。金の光だけ見えて候補も無い画面は、今までどおり最初の画面の待ちに入る。
- 既存の試験: 前提を変えた試験は計画の4節。
