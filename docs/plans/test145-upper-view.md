# TEST145: 上の扉の手前で商品の行が上端で切れているとき、止まらずに扉のマスへ上がる

2026-12-13（日本時間）。状態: 実装の途中（3節の規則1・2は実装と再生の確認済み、規則3は未実装、関連回帰とレビューは未完了）、実機未確認。build5029の実機4回（[TEST144受領](../device-tests/README.md)）のうち、止まった3回を系統に分けた。この計画は2回分（系統A）を、[一般化優先の節](../development-flow.md) に従って既存の一般規則の穴を塞ぐ形で直す。残る1回（系統B、経路の往復）は原因を特定し、直し方の案を6節に置く。

## 1. 実機根拠

4回分とも終了記録に制御全体のトレースがあり、開発機の再生はiPhoneの判断と全項目一致した（差0）。

| 回 | 結果 | 止めた箇所（再生で確認） |
| --- | --- | --- |
| 1周目 28b37d05 | RS1回・5歩・`goods` | 画像124。開いた上の扉の1マス下に立ち、商品3つ（ホルスター25・宝箱75・マイナーズキャップ100）は4マス上（y=−4）。その上の看板が画面の上端で切れ、Sceneは商品を「一部見え」（PARTIAL、ITEMはy=−4のx=0..4）と読んだ。Ringは何も固定できず（行0・部分0・`failure_flags` 1）、`cycle_assess` は空の結果のための「上へ1歩」の権利（`cycle_framing_admit`、TEST097）を調べたが、その証拠 `cycle_framing_scene_proof` が「最上端の行（y=−5）にITEMがあること」を要求していて不成立。そのまま保留（HELD）→ポーズ |
| 3周目 ca5cf993 | RS5回・7歩・`screen` | 同じ配置（宝箱50・チタンシャベル100・カバン13）。画像243でRingは部分2つを読み陽性なし→静止の確認待ち（OBSERVE_MORE）。画像245で、切れた看板が最上端の行（y=−5、x=0..4）のITEMとして読まれ、同時に遠くの2マスの材質の読みが変わった（(−2,−4) UNKNOWN→DIRT、(10,1) FLOOR→DIRT）。最上端の行の新しいITEMは「新しい分類へ1回だけ回す」既存の経路（`cycle_rebind_changed_partial`→`cycle_top_projection_growth`）の対象だが、その判定が最上端以外のマスに「静止の証明用の狭い許容（`cycle_partial_quiet_cell`）」を使っていて、遠くの2マスで不成立→`cycle_failure(SCREEN)` |
| 2周目1回目 df80e4b2 | 成功 | 左の扉から入り、全商品を見て対象なし→ポーズ→リスタート→次の回へ継続 |
| 2周目2回目 f0e3d501 | 15歩・`screen` | 系統B（6節） |

どちらも、扉のマスへ1歩上がれば行全体と看板が画面に入る配置。y=−4の行が「一部見え」になるのは、行の絵の上端（sy+24）が画面上部のポーズボタンのHUD（y<45）にかかるためで、行そのものは画面内にある。

## 2. 系統と過去の対策

| 系統 | 過去の同系統FR | 過去の対策の形 |
| --- | --- | --- |
| 上端の切れた行（空の結果→上へ1歩） | FR-097（framing credit）、FR-140-EXACT-FRAMING（横にずれた行）、FR-115-CURRENT-PARTIAL-VIEW | 証拠の形（y=−5のITEM・通路のrail・正確な保護）を1つずつ追加 |
| 上端の切れた行の揺れ／静止中の変化 | FR-101-TOP-ALIAS、FR-104（変わった静止画面は新しい分類へ）、FR-106/107、FR-116、FR-123、FR-125、FR-143-TOP-RETURN | 揺れの形ごとの関係、再結合の経路を1つずつ追加 |

TEST104の一般規則は「静止したまま画面が変わったら、止まらずに新しい画面を分類し直す（MOVEの権限は引き継がない）」。今回の2件はこの規則の適用漏れで、新しい考え方は要らない。

## 3. 一般規則

1. **切れる帯は上の2行。** 画面の上端とその下のHUDにかかるのはy=−5とy=−4の2行。全部のITEMがy≤−4（保護はy≤−3、ITEMで説明できる保護だけ、古い画素は1歩後も画面内）にある行は、y=−5に写しがあってもなくても「上へ1歩」の証拠とする。`cycle_framing_scene`・`cycle_exact_framing_scene140` の「y=−5のITEMが必要」を外す（行・保護・画素の保存の条件は全部そのまま）。
2. **分類し直す理由は足し合わせてよい。** 「最上端の行の伸び」と「歩から離れた材質の変化」は、それぞれ単独で新しい分類へ回る。同じ画像で同時に起きても新しい分類へ回す。遠くの材質の変化の条件は1つの関数 `cycle_far_change_cell` にまとめ（歩の起点と行き先の3×3の外、ITEM・保護の変化なし、金壁が消えない、保護マスは同じ開扉後に見えた壁だけ）、従来の再結合の中の同じ条件と共有する。「最上端の行が縮む・既分類の写しへ戻る（新しい商品ではない）」＋遠くの材質の変化も同じく新しい分類へ回す。静止の証明（MOVEを出す直前の確認）は広げない。
3. **空の結果の権利の間も同じ。** 「上へ1歩」の権利を得た後に静止画面が変わったら（切れる帯の中の商品の読みの変化、遠くの材質の変化）、止まらずに新しい画面を分類し直す（`cycle_rebind_framing144`）。新旧とも1の証拠を満たし、同じ判断（上へ1歩）、歩の周りは不変、画像は静止、元の期限内。

どれも入力の権限は増やさない。新しいjobは通常の分類を受け、その結果で従来の規則（空→1の権利、読めて陽性なし→静止の確認、候補→保持）に進む。候補・対象があれば保持して歩かない。回数の上限は元の継続期限（`continuation_deadline_ns`）で、延ばさない。

置き換え・整理: 再結合の中の遠方の条件の重複1か所を関数へ。y=−5を必須とする特例2か所を削除。新しい経路は3の1つ（既存の `cycle_rebind_changed_partial` が権利の間を対象外にしているため）。

## 4. 試験（Red→Green）

`tests/test_native_upper_view144.py`。公開のC APIを手続きで動かす（実機の画素は入れていない）。

- 28b37d05の形: y=−4だけの行・空の結果→権利→静止の画像→上へ1歩→1マス移動。行・保護の限界（y=−3のITEM、説明できない保護、ITEMなし、保護されないITEM）は従来どおり拒否。
- 権利の後に最上端の行が商品として読まれる→新しいjob→空→再び権利→静止→上へ1歩。
- ca5cf993の形: 部分2つ・陽性なし→最上端の行の伸び＋遠くの2マス（実機と同じ(−2,−4) U→D、(10,1) F→D）→新しいjobが1つ→静止→上へ1歩。
- 遠くの地面の読みの全12通り×3か所: 止まらない（従来の静かな読みは同じjobのまま、他は新しいjob）。
- 既分類の最上端の行が消えて戻る＋遠くの読み: 止まらず、戻りは新しい商品に数えない。
- 歩の隣の変化・保護された遠くのマス・金壁が消える: 新しいjobを作らず、歩かない（従来どおり）。
- Red: 変更前のCで、上の実機の形の試験がどれも実機と同じ結果（HELD・ポーズ、`screen`）になることを確認した。
- 置き換えた既存の試験: 「y=−5にITEMがない行は権利なし」の4か所（`test_native_partial_framing097` 1、`test_native_device_stops140` 2、`test_native_entry_episode102` 1。最後のものは「入店の段階を始めない」を、空の結果の権利の状態そのもの（`admitted()`）を確かめる形にした）。`test_native_entry_corridor102` の同じ配置の拒否は「独立した画像の前に入力しない」を確かめていて、そのまま通る。
- 規則1の初版は `cycle_framing_scene`（y=−5の写しがある形を意味し、別の2か所が写しの有無の区別に使う）を広げていて、関連回帰で既存の30件が落ちた。広げる対象を正確に説明された行の証拠（`cycle_exact_framing_scene140`）だけに絞った。規則2の「足し合わせ」も、遠くの変化は保護のないマスだけにした（`test_native_partial_wall_refresh105` の保護マスの変化の拒否を守る）。この配置そのものが28b37d05で実機の停止になったため、拒否の一覧から外し、正の試験として上のファイルへ移した。他の拒否（ITEMなし・保護なし・低いITEM・低い保護・fringe）は全部残している。

## 5. 確認の結果と限界

- 再生: 受領した4トレースを新しいコアで再生。28b37d05は最初の相違が呼び出し1250（ポーズを出さない）、ca5cf993は2350（停止せず新しいjob）で、意図した箇所だけ。f0e3d501とdf80e4b2は全項目同じ。TEST143以前のトレースは制御の状態の大きさが違い再生できない（既知の制約）。
- 関連回帰（`NG2Controller.c` に関係する全module）: 結果は7節。
- 画像の判定（Perception・Ring・Motion）は変えていない。
- 未確認: iPhone上で権利が発動し、1歩上がった画像で全商品が読めるか。権利の後の揺れの実際の形（今回の試験は243〜245の形から作った）。
- 残る弱点: 「読めて陽性なし」の経路の、最上端の行の新しい列の再分類は1回限り（`cycle_partial_rebind_used`）のまま。3種類目の揺れ方が出ると止まる。実機で出たら、この1回限りを期限だけの制限へ置き換える。

## 6. 系統B（経路の往復、f0e3d501）: 原因と次の計画

- 記録の各入力に対する経路選び（`ng2_choose`）を、記録のSceneと訪問回数から再計算すると全入力が一致した。往復はどれも「理由8（金壁に近い見晴らしのよい床へ寄る）」の選択。
- 配置（画像193の拡大で確認、ユーザーの指摘「土壁を掘らなくても行ける」のとおり）: 通路の上（world (2,−4)）から左（world (1,−4)）、その上（world (1,−5)）、その上が商店の扉。world (1,−4) は壁のたいまつの真上の暗い床。
- 原因: world (1,−4) の読みが画像ごとにFLOORとDIRTを行き来した（記録で十数回）。FLOORと読めた画像では扉の下へ向かい、DIRTと読めた画像では届かないので別の床へ寄る。目標が交互に入れ替わって往復し、最後はこのマスのDIRT→FLOORの変化で `screen` 停止。たいまつの炎がこのマスの下端に重なっているのが誤読の原因と見ている（未検証）。同じ「暗い床をDIRTと読む」はFR-141-SHOP-DIRT（店内）。
- 当初この計画に書いた「土を1つ掘らないと届かない」は誤り（DIRTと読めた画像だけを見ていた）。
- 直し方の案（次の版、別の計画）: ゲームでは自分が掘らない限り床が土に変わらない。その階で一度でもFLOORと読めたマスは、その階のあいだ経路選びでFLOORとして扱う（画像の判定は変えず、制御の側で読みを積み上げる）。逆向きの誤読（DIRTをFLOORと読む）への影響と、全受領画像のラベルの逆転0件を確認してから配布する。

## 7. レビュー・回帰

（結果を記入する）

## 8. 引き継ぎ（2026-12-13、ここから先の作業の手順）

commit 87fbaba の時点。3節の規則1・2は実装済みで、`tests/test_native_upper_view144.py` の6件がGreen（変更前のCでは実機の形の3件がRed）。残りは次の順で行う。

1. **規則3を入れる（Red→Green）。** 確認済みの事実: 規則1の権利を得た後（`cycle_framing_credit`、状態OBSERVE_MORE）に、最上端の行がITEMとして読まれる画像（実機の243→245と同じ変化）を渡すと、現在は `cycle_partial_static` の「ITEMの集合が同じ」で `NG2_REVALIDATE_PROTECTED`、続く再結合は全部「権利の間は対象外」で、`cycle_failure(SCREEN)` になる（状態7・理由17・ポーズ）。
   - 試験（先に書いてRedを見る）: `NativeUpperFraming144Tests` に、`pending(items={(x,-4) for x in ROW})`→`admitted()`→ `row_cells(top=True)` を足した画像を `self.p.observe`→新しいjob（job_id+1・pending 1・state 1・理由は `goods` のまま・terminal 0）→`self.q.assess(0, 1)`（空の結果）→再び `admitted()`→同じ画像を `observe`→`next_move` が (4, 3)。遠くの地面の読みが同時に変わる場合、歩の隣が変わる場合（新しいjobなし・歩かない）、新旧どちらかが証拠を満たさない場合（y=−3のITEM）も足す。
   - 実装: `cycle_rebind_top_wall123` の後に新しい関数 `cycle_rebind_framing144` を置き、`cycle_observe_hold` のOBSERVE_MOREの分岐（`if(cycle_rebind_top_wall123(...))return 1;` の次）で呼ぶ。条件: `p->cycle_framing_credit`、状態OBSERVE_MORE、`!pending`、`!input_state`、候補・full_seen・pause・storage・restart_unproved・full_framing・full_spent・entry.active・finish_requested・terminal がどれも無い、`id>cycle.capture_id`、`start>=release_after_ns`、`prefix==cycle.prefix==last_completed_id`、`commit<=continuation_deadline_ns`、`cycle_opened_partial(p,NG2_UP)`、新旧とも `cycle_framing_scene_proof`、`cycle_partial_choice` が同じ判断。マスごと: 新旧どちらかで保護されているマス（証拠によりy≤−3）は変化を許す。それ以外は `cycle_far_change_cell(p,a,scene,NG2_UP,i)`。どこか1つは変わっていること、`ng2_motion(a,scene,NG2_UP)` がBLOCKEDの0。成立したら `cycle_latch(p,scene,commit);cycle_bind(p,scene,id,start,prefix);` と、継続期限を元の値との小さい方へ（`cycle_rebind_changed_partial` の末尾と同じ形。`cycle_scene` の呼び出しも同じ）。入力の権限・期限は増やさない。
   - `patches/loopctrl/ngg2-manifest.json` の `NG2Controller.c` のSHA-256を更新する。
2. **確認。** `python3 tools/replay_trace.py corpus <受領4本>`（相違は28b37d05の1250と ca5cf993の2350だけのまま）、`tools/regress.py --related patches/loopctrl/ngg2/NG2Controller.c`（基準と同じ。試験を足したmoduleは `--update-baseline`）、`tools/check_docs.py`。
3. **独立した差分レビュー1回**（安価なモデルの補助へ。見てもらう点: 新しいjobへ回す条件が入力の権限を増やしていないか、候補があるとき歩かないか、`y=−5不要` で発動が広がる配置に危険がないか）。結果を `docs/reviews/test145-upper-view.md` と7節へ。
4. **記録。** `docs/fix-records.md` の `FR-144-UPPER-TOP-VIEW`（修正日・対策・確認方法）と `FR-144-ROUTE-OSCILLATION`（原因を6節の内容へ更新、未修正のまま）、`docs/status.md`（16384 bytesの上限に注意）。
5. **配布。** `python3 tools/release.py prepare --test 145 --build 5030 --previous-tag test144-build5029`→試し運転→README/status→`main` で `approve`→宣言したタグのURLから匿名で取得して照合→手順をチャットに全文で書く。SideStoreはNightly版が必要（[実機台帳](../device-tests/README.md) のTEST144の導入時の障害）。
6. **系統B** は6節の案で別の計画を作ってから着手する（掘る必要はない。読みの揺れを積み上げで抑える）。
