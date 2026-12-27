/* TEST043 device-clock controller. Synth ACK is never movement evidence.
 * Calls are serialized by the adapter; begin runs on main while that caller
 * is blocked. No callback, shared global state, HTTP model or clock is used. */
#include "NG2Controller.h"
#include "NG2ShopPriceGeometry.h"
#include <math.h>
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
/* Private zero-only recognition; no public Core ABI or motion result changes. */
int ng2_clear_singleton_stationary_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction);
int ng2_clear_singleton_phase_stationary_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction);
int ng2_clear_plural_palette_stationary_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction);
int ng2_unlocalized_passage_motion_zero(const NG2Scene *a,const NG2Scene *b,int32_t direction,NG2Motion *out,int32_t *zero);
/* The TEST151 one-press rule (quiet_gate_scene) is on in every product
 * build.  Host tests whose fixtures reissue a route step through a far
 * reading flicker compile a copy that defines NG2_TEST_WITHOUT_ONE_PRESS,
 * so they keep testing the reissue rules alone (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_ONE_PRESS
#define TEST151_RULES 0
#else
#define TEST151_RULES 1
#endif
/* The TEST154 partial rules (the partial relation's one still-view cell
 * rule, the partial shop's wall wherever that rule compares two views, and
 * the kept step into a just-opened door) are on in every product build. Host tests of the earlier partial
 * rules' own guards compile a copy that defines
 * NG2_TEST_WITHOUT_TEST154_PARTIAL, so they keep testing those rules alone
 * (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_TEST154_PARTIAL
#define TEST154_RULES 0
#else
#define TEST154_RULES 1
#endif
/* The TEST155 still-frame rule (goods are judged only on a frame that has
 * not moved since the previous one, after a step) is on in every product
 * build.  Host tests of earlier rules whose fixtures judge the goods on the
 * first frame after a step compile a copy that defines
 * NG2_TEST_WITHOUT_STILL_FRAME, so they keep testing those rules alone
 * (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_STILL_FRAME
#define TEST155_STILL_FRAME 0
#else
#define TEST155_STILL_FRAME 1
#endif
/* TEST162's general rules (the passage mouth with floor beyond it, and the
 * unsent step that is withdrawn and planned again instead of ending the
 * run). Suites of earlier rules whose premise is the stop or the restart
 * these rules replace build with NG2_TEST_WITHOUT_UNSENT_REPLAN
 * (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_UNSENT_REPLAN
#define TEST162_RULES 0
#else
#define TEST162_RULES 1
#endif
/* TEST163's general rules (a band frame of a still picture with nothing
 * reserved is discarded, and a goods judgement that only ran out of time is
 * taken again under a shop route, the framing data stage or the judgement
 * after the framing step).  Suites of
 * earlier rules whose premise is the stop these rules replace build with
 * NG2_TEST_WITHOUT_IDLE_BAND_LATE_RETAKE (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_IDLE_BAND_LATE_RETAKE
#define TEST163_RULES 0
#else
#define TEST163_RULES 1
#endif
/* TEST164: a cracked level is restarted instead of stopping the run
 * (FR-163-CRACK-STOP, second version).  The suites of the first version
 * build with NG2_TEST_WITHOUT_CRACK_RESTART (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_CRACK_RESTART
#define TEST164_RULES 0
#else
#define TEST164_RULES 1
#endif
/* TEST164: the doorway step (FR-154-DOORWAY-STEP) also while the judgement
 * waits for its next frame.  Suites of earlier partial-goods rules whose
 * premise is that this wait ends the run build with
 * NG2_TEST_WITHOUT_DOORWAY_WAIT (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_DOORWAY_WAIT
#define DOORWAY_WAIT_RULES 0
#else
#define DOORWAY_WAIT_RULES 1
#endif
/* TEST166: the doorway step also goes before the wait for the judged view.
 * The test of that wait's place before it builds with
 * NG2_TEST_WITHOUT_DOORWAY_FIRST (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_DOORWAY_FIRST
#define DOORWAY_FIRST_RULES 0
#else
#define DOORWAY_FIRST_RULES 1
#endif
/* TEST167: an empty goods judgement at a just-opened door releases the
 * doorway step in every direction (FR-167-DOORWAY-EMPTY).  Tests of the
 * earlier rule for a door above (cycle_framing_admit), whose premise is that
 * such a judgement ends the run undecided, build with
 * NG2_TEST_WITHOUT_DOORWAY_EMPTY (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_DOORWAY_EMPTY
#define DOORWAY_EMPTY_RULES 0
#else
#define DOORWAY_EMPTY_RULES 1
#endif
/* TEST172: an empty goods judgement of a view with goods partly in view
 * takes the ordinary next step wherever it happens (FR-172-EMPTY-WALK), not
 * only at a just-opened door.  Tests of the earlier rule, whose premise is
 * that such a judgement away from the opening ends the run undecided, build
 * with NG2_TEST_WITHOUT_EMPTY_WALK (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_EMPTY_WALK
#define EMPTY_WALK_RULES 0
#else
#define EMPTY_WALK_RULES 1
#endif
/* TEST172: the retake of a late judgement of goods in full view has the
 * worker's time and the parent, not 150 ms from its own picture
 * (FR-172-RETAKE-WORKER-TIME).  Tests of the earlier bound build with
 * NG2_TEST_WITHOUT_RETAKE_WORKER_TIME (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_RETAKE_WORKER_TIME
#define RETAKE_WORKER_TIME_RULES 0
#else
#define RETAKE_WORKER_TIME_RULES 1
#endif
/* TEST172: a first-view wait in which one reason has held every picture for
 * the state-transition limit ends there, also when a candidate had started
 * the walk clock (FR-172-FIRST-VIEW-LIMIT).  Tests of the earlier wait up to
 * the sync budget build with NG2_TEST_WITHOUT_FIRST_VIEW_LIMIT
 * (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_FIRST_VIEW_LIMIT
#define FIRST_VIEW_LIMIT_RULES 0
#else
#define FIRST_VIEW_LIMIT_RULES 1
#endif
/* TEST177: a settled passage of the first view survives a flickering reading
 * of its mouth (FR-176-FIRST-VIEW-FLICKER).  Tests of the earlier rule, whose
 * premise is that one picture without the passage withdraws the reserved
 * first step, build with NG2_TEST_WITHOUT_FIRST_VIEW_FLICKER
 * (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_FIRST_VIEW_FLICKER
#define FIRST_VIEW_FLICKER_RULES 0
#else
#define FIRST_VIEW_FLICKER_RULES 1
#endif
/* TEST176: one place keeps the last motion answers (view_motion).  Tests of
 * the earlier memories, which count the comparisons made when their own key
 * does not match, build with NG2_TEST_WITHOUT_MOTION_MEMORY
 * (tests/native_layers.py): every question is then a new comparison. */
#ifdef NG2_TEST_WITHOUT_MOTION_MEMORY
#define MOTION_MEMORY 0
#else
#define MOTION_MEMORY 1
#endif
/* TEST165: the newest still view accepted before BEGIN is a second picture
 * of the place the step leaves.  Tests of the step check with one picture
 * build with NG2_TEST_WITHOUT_STEP_PROOF (tests/native_layers.py). */
#ifdef NG2_TEST_WITHOUT_STEP_PROOF
#define TEST165_RULES 0
#else
#define TEST165_RULES 1
#endif
/* TEST166 (TEST165 918e09f1): a run of the campaign profile ends only at a
 * shop, a stop or a time limit, not at the 12 restarts that bound the earlier
 * profiles.  Twelve levels without a candidate in a row are ordinary (5 of
 * 106 received runs) and take 16 s of the 180 s session; each such end cost
 * a pause to save the run.  Forty-eight take 64 s and two events each, which
 * leaves room for the 16 inputs, their pauses and resumes (EVENT_CAP). */
#define RUN_RESTARTS 12
#define CAMPAIGN_RESTARTS 48
#define NS_LIMIT (UINT64_C(1)<<63)
#define CRACK_CAP 48
#define SECOND UINT64_C(1000000000)
#define FRESH (3*SECOND)
#define TRANSITION (4*SECOND)
#define EVENT_CAP 128
#define MOTION_REFERENCE_CAP 16
#define MOTION_ASSESSMENTS 8
#define UI_SETTLE_NS UINT64_C(200000000)
#define INITIAL_PREPARATION UINT64_C(50000000)
#define INITIAL_PUBLICATION UINT64_C(100000000)
#define CONTINUOUS_PUBLICATION UINT64_C(100000000)
#define CONTINUOUS_SOURCE UINT64_C(200000000)
#define CYCLE_CAPTURE_BUDGET UINT64_C(150000000)
#define CYCLE_WORKER_BUDGET UINT64_C(100000000)
/* TEST159 (FR-158-LATE-SAME-REISSUE): a pre-send reissue is published at the
 * runtime's next cycle: 2.7 to 19.2 ms (median 7.3) after the frame that made
 * it, over the 183 reissues of every received trace (TEST150-158). The
 * runtime began each one published by 5.3 ms after not_before and none
 * published 6.1 ms or more after it. A frame this far ahead leaves the
 * longest delay seen at not_before + 2.2 ms. */
#define REISSUE_PUBLICATION UINT64_C(17000000)
/* V2 upper route allocation in beats from its first target (TEST141). */
#define UPPER_CADENCE_BEATS UINT64_C(10)
static const uint64_t leads[7]={150000000,75000000,225000000,300000000,375000000,450000000,25000000};
static const int dx[5]={0,-1,1,0,0},dy[5]={0,0,0,-1,1};
enum { NG2_CONTINUOUS_NONE=0, NG2_CONTINUOUS_SAME=1, NG2_CONTINUOUS_FRESH=2 };
enum { NG2_GATE_RETRY_NONE=0, NG2_GATE_RETRY_REFIT=1, NG2_GATE_RETRY_ISSUED=2 };
enum { NG2_GATE_REFRESH_NONE=0, NG2_GATE_REFRESH_OBSERVE=1,
       NG2_GATE_REFRESH_READY=2, NG2_GATE_REFRESH_ISSUED=3 };
enum { NG2_OBSERVATION_REFRESH_SIDE_OPENING=2,
       NG2_OBSERVATION_REFRESH_VANTAGE_REPLAN=3,
       NG2_OBSERVATION_REFRESH_ROUTE120=4 };
/* Private entry-only observation episode. Public ABI and old one-shot
 * authorities remain unchanged. Started inputs are never refunded. */
typedef struct {
    int active,stage,inputs,moves,valid,side;
    uint64_t parent,level,opening,job,capture,prefix,issued,last_move,moved_capture,ordinal;
    int parent_box[4],current_box[4];
    NG2Scene reference;
    NG2Decision choice;
} NG2EntryEpisode;
/* A separate DOWN-only observation whose frozen search union determines
 * its finite step count. Parent/count survive jobs; route guards are intact. */
typedef struct {
    int active,stage,inputs,moves,steps,valid;
    uint64_t parent,level,issued,ordinal;
    int box[4],parent_box[4];
    NG2ControllerStopDetail bridge_stop;
} NG2LowerObservation;
/* A direct normal-zero fact owns one exact immutable anchor/current pair.
 * It saves no command or clock authority and never chains through a third
 * image. Full copies also cover signatures, HUD fields and every mask byte. */
typedef struct {
    int valid,direction,horizontal,down,inputs,rebound;
    uint64_t owner,level,opening,job,anchor_id,anchor_start,anchor_end,anchor_prefix;
    uint64_t current_id,current_start,current_end,current_prefix;
    NG2Scene anchor,current;
} NG2UpperStaticProof;
/* A bounded horizontal entry followed by individually observed DOWN steps.
 * V1 retains four starts/base parent. V2 allocates one extra observed step
 * and one frozen period only at its first admission; neither can renew.
 * TEST158: in the campaign profile the parent is re-frozen once, when the
 * first step is sent, inside upper_limit158 (see the controller's end). */
typedef struct {
    int active,stage,valid,direction,inputs,horizontal,down,rebound,x,y,variant,row,steps;
    uint64_t parent,hold,sync,level,opening,job,capture,prefix,issued,ordinal;
    uint64_t base_parent,allocated_parent,allocation_period;
    uint64_t anchor_end;
    int first_inputs,first_horizontal,first_down;
    uint64_t first_owner,first_level,first_job,first_capture,first_start,first_end,first_prefix;
    uint64_t first_opening,first_worker,first_assessment,first_proof;
    NG2UpperStaticProof static_proof;
    NG2Scene world;
} NG2UpperObservation;
/* One composed PARTIAL data refinement belongs to the original level and
 * opening. A job latch cannot recreate this spent authority. */
typedef struct {
    int used;
    uint64_t owner_start,level,opening,job,capture,prefix,parent,hold,sync;
} NG2UpperPartialRefresh;
/* An actual V2 H1 can reveal two more protected potential origins. The
 * original world and five-step parent stay immutable; pending DATA is not
 * movement authority and no failed unrelated world can be restored. */
typedef struct {
    int used,armed,active,invalid,inputs,moves,restarts;
    uint64_t owner,level,opening,parent,hold,sync,job,capture,start,end,prefix;
    NG2Command unit;
    uint8_t potential[NG2_TILE_COUNT];
} NG2UpperProjection124;
/* One original horizontal ACK may be confirmed after its early FULL was
 * UNKNOWN. Only that earned unit owns the bounded, still-unissued exposure;
 * a classified current source never renews this owner or its DATA budget. */
typedef struct {
    int active,inputs,moves,restarts;
    uint64_t owner_start,level,unit_capture,parent,sync,hold,period;
    NG2Command command;
} NG2EnteredCurrent;
/* The same unissued horizontal one-view may outlive an immutable DATA bind.
 * Stage1 owns DATA only,2 waits for two new direct zeros,3 is one reserved ID.
 * This private record is never serialized or reconstructed from recovery. */
typedef struct {
    int stage,inputs,moves,restarts,data_used;
    uint64_t owner,level,old_job,old_capture,old_start,prefix,P,hold,sync,ordinal,new_id;
    uint64_t job,capture,start,end;
    NG2Decision choice;
} NG2TransferredView124;
/* Opt-in boundary after a real, durably recorded negative restart. Old
 * counters and the new floor remain intact; this state grants only PAUSE. */
typedef struct {
    NG2ControllerRestartYieldStatus s;
    NG2ControllerCycleStatus prior;
    uint8_t fingerprint[48],first_fingerprint[48];
    uint64_t first_start,first_end,ack,pause,permit_capture,permit_start;
    uint64_t last_goods_id;
    int required,done,submitted,current_kind,inputs,moves,restarts;
} NG2RestartYield;
/* One definitely-unsent passage source refinement shares the original beat.
 * Its first world and image stay immutable; this is never motion evidence. */
typedef struct {
    int active,refreshed,x,y,inputs,moves,bit,unlocalized;
    uint32_t pending,inspected,unresolved,closed;
    uint64_t prefix,period,schedule,visual,sync;
    NG2Scene anchor;
    NG2Command ticket;
    NG2Decision choice;
    NG2Entrance entrance;
    uint16_t visits[NG2_VISIT_COUNT];
} NG2PassageSource;
/* A definitely-unsent same-route refinement may own DATA once per level.
 * Its original input/schedule/visual bounds never become fresh authority. */
typedef struct {
    int used,stage,gold,x,y,inputs,moves,restarts,bit,unlocalized;
    uint32_t pending,inspected,unresolved,closed;
    uint64_t owner,level,prefix,retired_at,P,W,schedule,period,first_id,first_end,proof,new_id;
    NG2Command retired;
    NG2Decision choice;
    NG2Entrance entrance;
    uint16_t visits[NG2_VISIT_COUNT];
} NG2RefinedPassageData124;
/* A changed route owns DATA, never the retired input's UNKNOWN. One fixed
 * anchor and independently earned current proof share the old world/P/W. */
typedef struct {
    int active,issued,kind,x,y,inputs,moves,restarts,passage,bit,unlocalized;
    uint32_t pending,inspected,unresolved,closed;
    uint64_t owner,level,prefix,verified,used_verified,P,W,period;
    uint64_t anchor_id,anchor_start,anchor_end,proof_id,proof_start,proof_end;
    NG2Scene anchor,proof;
    NG2Command retired,ticket;
    NG2Decision choice;
    NG2Entrance entrance;
    uint16_t visits[NG2_VISIT_COUNT];
} NG2RouteObservation120;
typedef struct {
    int active;
    uint64_t owner_start,trigger,source_command,source_id,source_start,prefix,W,P;
    uint64_t id,start,end,qualified;
    NG2Scene scene;
} NG2StationarySupport;
typedef struct {
    int valid;
    uint64_t owner_start,trigger,source_command,source_id,source_start,prefix,W,P;
    uint64_t capture_id,start,end,support_id,support_start,support_end,support_qualified;
    NG2Scene scene;
} NG2StationaryQualification;
/* Explicit root-only UI initialization. It never certifies a changed world,
 * a negative shop or the finite restart-yield boundary. */
enum { NG2_INITIAL_SOURCE=1, NG2_INITIAL_VETO=2, NG2_INITIAL_PAUSE=3,
       NG2_INITIAL_RESTART=4, NG2_INITIAL_FLOOR=5, NG2_INITIAL_DONE=6,
       NG2_INITIAL_HELD=7 };
typedef struct {
    int configured,stage;
    uint64_t parent,source,source_start,source_end,source_prefix;
    uint64_t veto_capture,veto_prefix,veto_job,pause,restart,ack;
} NG2InitialRestart;
typedef struct NG2Trace NG2Trace;
struct NG2Controller {
    NG2PassageSource passage_source;
    NG2RefinedPassageData124 refined_data124;
    NG2RouteObservation120 route120;
    NG2ControllerStatus s;
    NG2Scene scene,before,retune_anchor,initial_scene_previous;
    NG2Scene motion_reference_scene;
    NG2Scene gate_refresh_anchor,gate_refresh_previous;
    NG2StationarySupport stationary_support;
    NG2StationaryQualification stationary_qualification;
    NG2Decision gate_refresh_choice;
    NG2Entrance entrance;
    NG2BeatModel model;
    NG2BeatSample samples[13];
    NG2ControllerEvent events[EVENT_CAP];
    NG2Command command;
    NG2Command initial_ticket;
    NG2Command continuous_ticket;
    NG2Decision command_choice,continuous_pending_choice;
    NG2ControllerSceneChange scene_changes[3];
    NG2ControllerSceneDetail scene_details[3];
    NG2ControllerMotionWait motion_wait;
    NG2ControllerRecoveryStatus recovery;
    NG2BeatSample recovery_samples[2][13];
    NG2ControllerMotionReference motion_references[MOTION_REFERENCE_CAP];
    NG2Command motion_reference_ticket;
    NG2Decision motion_reference_choice;
    NG2Entrance motion_reference_entrance;
    NG2Entrance stationary_wait_entrance;
    uint16_t visits[NG2_VISIT_COUNT];
    uint16_t motion_reference_visits[NG2_VISIT_COUNT];
    uint16_t stationary_wait_visits[NG2_VISIT_COUNT];
    uint8_t restart_fingerprint[48];
    uint64_t seen_id,seen_start,seen_end,last_now,transition_ns,sync_ns;
    uint64_t ack_ns,command_period,next_nominal,next_deadline,next_period,last_observed_prefix;
    uint64_t motion_retry_start_ns,motion_retry_last_ns;
    uint64_t stationary_gate_retry_proof_id;
    uint64_t edge_validated_capture_id;
    uint64_t latest_verified_ns;
    uint64_t gate_refresh_deadline,gate_refresh_prefix,gate_refresh_proof_id;
    uint64_t gate_refresh_previous_start,gate_refresh_previous_end;
    uint64_t stationary_wait_parent,stationary_wait_trigger_id;
    uint64_t observation_refresh_verified;
    uint64_t next_update_deadline;
    uint64_t schedule_deadline,continuous_schedule_deadline,initial_visual_deadline;
    uint64_t initial_slot_visual_deadline,proof_deadline,proof_capture_id,model_capture_id;
    uint64_t recovery_slot_target,recovery_slot_not_before,recovery_slot_period;
    uint64_t recovery_slot_deadline,recovery_slot_schedule,recovery_slot_visual;
    uint64_t observe_now;
    uint64_t command_sync_deadline;
    int proof_reacquire,visual_phase_failed;
    uint64_t finish_ns,preparation_epoch,preinput_refresh_epoch;
    size_t sample_count,event_count;
    size_t scene_change_count;
    size_t motion_reference_count;
    uint64_t motion_reference_prefix,motion_reference_period,motion_reference_deadline;
    int motion_reference_present,motion_reference_valid,motion_reference_reissued;
    int motion_reference_x,motion_reference_y,motion_reference_moves,motion_reference_inputs;
    uint64_t initial_period;
    uint64_t initial_slot_target,initial_slot_not_before,initial_slot_period;
    uint64_t initial_slot_deadline,initial_slot_motion_deadline;
    uint64_t continuous_period,continuous_motion_deadline;
    int initial_ticket_valid,replan_pending,replan_count;
    int continuous_ticket_valid,continuous_pending,continuous_chain_count,continuous_count;
    int have_scene,finish_requested,final_pause_attempted,need_fresh_cleanup;
    int restart_pending,lead_index,retune_direction,have_anchor,beat_failed;
    int stationary_gate_retry_used;
    int stationary_gate_recovery_pending;
    int stationary_gate_retry_waiting;
    int edge_sent;
    int gate_refresh_state,gate_refresh_used;
    int terrain_refresh_active,terrain_refresh_used;
    int level_input_base,level_move_base;
    uint32_t passage_pending,passage_inspected,passage_unresolved,passage_closed;
    int passage_active,passage_bit,passage_wait_kind,restart_baseline_valid,restart_intent;
    uint64_t passage_wait_deadline,passage_wait_horizon,passage_release_proof_id,passage_anchor_id,passage_anchor_start,passage_anchor_end;
    NG2Scene passage_anchor;
    uint64_t initial_view_id,initial_view_start,initial_view_end;
    uint64_t initial_candidate_id,initial_candidate_end,initial_candidate_prefix;
    uint32_t initial_candidate_mask;
    unsigned char initial_candidate_tiles[30];
    int initial_view_pending,initial_candidate_waiting,initial_scene_reacquiring;
    int passage_unlocalized_gold,initial_candidate_unlocalized;
    int passage_initial_reanchor;
    uint64_t opened_entry_parent,opened_entry_recovery_ns;
    int observation_refresh_active,observation_refresh_count;
    int stationary_wait_active,stationary_wait_x,stationary_wait_y;
    int stationary_wait_inputs,stationary_wait_moves,stationary_wait_passage,stationary_wait_bit;
    uint32_t stationary_wait_pending,stationary_wait_inspected,stationary_wait_unresolved,stationary_wait_closed;
    /* New-profile state is appended; no old public layout or latch changes. */
    int cycle_enabled,cycle_pause_attempted,cycle_storage_error,cycle_partial_credit;
    int cycle_queued_valid,cycle_choice_valid,cycle_framing_credit,cycle_rejection_recorded;
    int cycle_search_restart,cycle_restart_unproved;
    /* One new exposure may be classified while the observer stays still.
     * Only verified displacement or a proven new level restores this bound. */
    int cycle_partial_rebind_used;
    /* Only an adopted, nonempty normal PARTIAL UNKNOWN may retire stale
     * material evidence for a fresh data job. This grants no MOVE credit. */
    int cycle_refresh_safe;
    /* One local observation after a FULL UNKNOWN does not restore world
     * localization. Spent survives verified movement until a proven level. */
    int cycle_full_framing,cycle_full_spent;
    uint64_t cycle_full_old_ordinal;
    NG2Decision cycle_full_choice;
    /* Classification may advance while this one-use movement source stays
     * fixed. Neither a data job nor its queued successor renews its parent. */
    int cycle_full_source_valid,cycle_full_data_active,cycle_full_data_blocked;
    uint64_t cycle_full_source_id,cycle_full_source_start,cycle_full_source_prefix,cycle_full_parent;
    NG2Scene cycle_full_source;
    NG2EnteredCurrent cycle_entered;
    /* At most two fresh data jobs after an initial FULL deadline. The first
     * source and root clocks remain immutable; this state grants no MOVE. */
    int cycle_retry_only,cycle_retry_waiting,cycle_retry_used,cycle_retry_blocked,cycle_late_worker,cycle_assessing;
    int cycle_retry_data;
    uint64_t cycle_retry_parent,cycle_retry_hold,cycle_retry_prefix,cycle_retry_level;
    NG2Scene cycle_retry_source;
    /* Cache the owned prior UP source before a prepared PAUSE can replace
     * before/command. Late credit requires that original ACK's normal unit,
     * never a comparison from the early FULL or an ambiguous synth. */
    int cycle_up_history;
    uint64_t cycle_up_capture,cycle_up_job,cycle_up_level,cycle_up_period;
    NG2Command cycle_up_command;
    NG2Scene cycle_up_before;
    /* A hard-invalid old FULL may fund one independent current DATA job.
     * Its new anchor never migrates; old invalidation and MOVE credit remain. */
    int cycle_current_used,cycle_current_active,cycle_current_invalid,cycle_current_proofs;
    /* Current origin:0 FULL/UP,1 clipped PARTIAL/UP,2 latest FULL/DATA only.
     * Only origin1 retains the original potential projection for routes. */
    int cycle_current_partial;
    uint8_t cycle_current_potential[NG2_TILE_COUNT];
    uint64_t cycle_current_id,cycle_current_start,cycle_current_end,cycle_current_prefix;
    uint64_t cycle_current_level,cycle_current_job,cycle_current_proof_id,cycle_current_proof_end;
    uint64_t cycle_current_parent,cycle_current_sync,cycle_current_ordinal;
    NG2Scene cycle_current_source;
    NG2TransferredView124 transferred_view124;
    NG2ControllerIrregularStatus irregular;
    NG2IrregularObservation irregular_observation,irregular_first_enemy,irregular_menu;
    NG2Scene irregular_live,irregular_move_before,irregular_floor,irregular_goods;
    uint64_t irregular_observation_id,irregular_live_id,irregular_first_id;
    uint64_t irregular_first_start,irregular_first_end,irregular_first_command;
    uint64_t irregular_menu_id,irregular_menu_end,irregular_trigger_prefix;
    uint64_t irregular_ring_job,irregular_ring_capture,irregular_ring_prefix,irregular_ring_deadline;
    uint64_t irregular_death_wait_capture;
    uint64_t irregular_floor_start,irregular_floor_end,irregular_floor_prefix;
    uint64_t irregular_goods_id,irregular_goods_start,irregular_goods_end,irregular_goods_prefix;
    uint8_t irregular_baseline[48];
    int irregular_observation_valid,irregular_call,irregular_lead_before;
    int irregular_ring_pending,irregular_menu_ready,irregular_death_wait,irregular_restart_ui;
    NG2EntryEpisode entry;
    NG2LowerObservation lower;
    NG2UpperObservation upper;
    NG2UpperPartialRefresh upper_partial_refresh;
    NG2UpperProjection124 upper_projection124;
    uint64_t cycle_credit_prefix,cycle_consumed_prefix,cycle_sync_deadline;
    NG2ControllerCycleStatus cycle;
    NG2Scene cycle_anchor,cycle_queued_scene;
    uint64_t cycle_move_data_end;
    NG2Decision cycle_choice;
    NG2ControllerStopDetail first_stop;
    NG2ControllerHandoff handoff;
    NG2Motion diagnostic_motion;
    int diagnostic_validation,handoff_fault,handoff_pause_bound;
    uint64_t diagnostic_capture_id,diagnostic_observed_id;
    uint64_t handoff_initial_ns,handoff_initial_source,handoff_initial_prefix;
    uint64_t handoff_pause_command,last_level_restart_id,last_level_restart_capture;
    uint64_t last_level_restart_prefix;
    int last_level_restart_count;
    NG2RestartYield restart_yield;
    NG2ControllerContinuousStatus campaign;
    NG2InitialRestart initial_restart;
    /* TEST143: top-row (y=-5) ITEM columns of each classified PARTIAL
     * anchor that a same-position rebind replaced. Valid only for the same
     * owner, level, inputs, moves and restarts. Data only: no MOVE credit. */
    uint32_t cycle_top_seen;
    uint64_t cycle_top_seen_owner,cycle_top_seen_level;
    int32_t cycle_top_seen_inputs,cycle_top_seen_moves,cycle_top_seen_restarts;
    /* TEST144: per world cell of this level, FLOOR and DIRT readings on
     * accepted frames with the player's cell known, and whether the cell is
     * confirmed FLOOR. Owner: start and restart count (one level). */
    uint8_t ground_floor[NG2_VISIT_COUNT],ground_dirt[NG2_VISIT_COUNT],ground_confirmed[NG2_VISIT_COUNT];
    uint8_t ground_last[NG2_VISIT_COUNT],ground_switches[NG2_VISIT_COUNT];
    uint64_t ground_owner;
    int32_t ground_restarts;
    /* TEST154: the latest still view on the passage wait that only added gold
     * to the anchor (update_passage_wait). Appended last so an older saved
     * image restores as a prefix with no grown view kept. */
    uint64_t passage_grown_id,passage_grown_start,passage_grown_end;
    NG2Scene passage_grown;
    /* TEST155 (FR-155-STILL-FRAME): the previous observed frame (any
     * stability) and the MOVE begun since the last still frame (0: none).
     * Appended after the TEST154 members for the same reason. */
    uint64_t still_last_id155,still_last_start155,step_unsettled155;
    int still_last_valid155;
    NG2Scene still_last155;
    /* A step-then-bind path whose MOVE resolved before a still frame
     * (1 entry, 2 lower, 3 upper, 4 full framing), and the full framing
     * bounds saved at that resolution. */
    int still_wait155;
    uint64_t still_hold155,still_sync155,still_horizon155;
    /* TEST158 (FR-157-UPPER-TIME): the independent bound fixed at the upper
     * route's admission, which its one re-freeze never passes. Written at
     * every admission; read only while that route is active. Appended after
     * the TEST155 members for the same reason. */
    uint64_t upper_limit158;
    /* TEST159 (FR-158-BEAT-SKIP-TEXT): the six cells under the beat-skip
     * text as the last frame before a beat without an input read them, and
     * the input that frame followed. Appended after the TEST158 member for
     * the same reason. */
    uint8_t skip_tiles159[6],skip_protected159[6];
    uint64_t skip_begin159,skip_command159;
    int skip_valid159;
    /* TEST162 (FR-161-UNSENT-REPLAN, FR-161-MOUTH-FLOOR-BEYOND): the frame
     * impl_observe_at is judging (set at its start, cleared when it returns:
     * NULL in every saved image), the passage mouths pressed once on this
     * level and that press's command. Appended after the TEST159 members for
     * the same reason. */
    const NG2Scene *observing162;
    uint32_t mouth_pressed162;uint64_t mouth_press162;
    /* TEST163 (FR-163-LATE-RETAKE): a late judgement waits to be taken again
     * (1), and the bridge argument of the owning route's last bind.
     * Appended for the same reason. */
    int late163,late_bridge163;
    /* TEST163 (FR-163-IDLE-BAND): the accepted capture that the newest
     * dropped band frame disagreed with (idle_band_hold163). */
    int idle_band_held163;uint64_t idle_band_held_id163;
    /* TEST163/TEST164 (FR-163-CRACK-STOP): the crack reports that were taken,
     * in order (one per level left, so at most CRACK_CAP in a run), and the
     * level is being left for the last of them. */
    NG2ControllerCrack crack164[CRACK_CAP];
    int crack_count164,crack_leave164;
    /* TEST165 (second_view_motion165): the last floor view accepted before the
     * step's BEGIN, and that step.  Appended for the same reason. */
    uint64_t input_scene_command165;
    NG2Scene input_scene165;
    /* TEST172 (FR-172-HANDOVER-EDGE): the granted step with the row in full
     * view came from a direct opening, and so did the one handed over to a
     * second reading (transferred_view124).  Appended for the same reason. */
    int cycle_full_direct172,transferred_direct172;
    /* TEST172 (FR-172-FIRST-VIEW-LIMIT): the reason every picture of the
     * first-view wait has been held for since first_view_hold_ns172 (the
     * capture start of the first of them); 0 when the last picture was held
     * for another reason or not at all.  Appended for the same reason. */
    uint64_t first_view_hold_ns172;
    int first_view_hold172;
    /* TEST177: two agreeing pictures, the later one past the settling time of
     * the level's first picture, have shown the passages in passage_pending
     * (first_view_flicker177).  Appended for the same reason, like the next. */
    int first_view_sure177;
    /* TEST177: when this level's restart was first ready for its PAUSE (pause_waits). */
    uint64_t pause_wait_ns177;
    /* TEST142 replay trace. Every saved state image is the bytes before this
     * member, so the trace never records or restores itself. */
    NG2Trace *trace;
    /* TEST176: the last motion answers (view_motion). After the trace: a
     * saved image holds none, and any of them is found again. */
    struct NG2MotionMemory *motions;
};
/* TEST142 replay trace. Diagnostic only: the controller never reads it, and it
 * grants no input, movement credit, recovery, goods or stop decision. Each
 * public call that may change the controller is recorded once, at its
 * outermost entry, with every argument, its result and its Scene or structure
 * input. Before every 64th recorded Scene the whole controller state (the
 * bytes before `trace`; they hold no pointer but observing162, NULL then, and
 * no global state is read) is saved, so the same calls replayed from that
 * image reproduce the run up to its stop. Signatures are kept for the last 128 Scenes, which
 * always cover the older of the two saved images. A per-frame input (the
 * irregular observation) is kept inside its Scene record, so it lives as long
 * as the Scene; only classification results, one per job, use the structure
 * ring. An image is used only while every later input is still held. */
#define TRACE_CALLS 8192u
#define TRACE_SCENES 512u
#define TRACE_SIGNATURES 128u
#define TRACE_BLOBS 16u
#define TRACE_IMAGES 2u
#define TRACE_IMAGE_EVERY 64u
#define TRACE_SIGNATURE_BYTES (sizeof(((NG2Scene *)0)->signature))
#define TRACE_SIGNATURE_OFFSET (offsetof(NG2Scene,signature))
#define TRACE_SCENE_BYTES (sizeof(NG2Scene)-TRACE_SIGNATURE_BYTES)
#define TRACE_IMAGE_BYTES (offsetof(struct NG2Controller,trace))
#define TRACE_BLOB_BYTES (sizeof(NG2RingResult))
#define TRACE_HEADER_BYTES 128u
#define TRACE_CALL_RECORD 80u
#define TRACE_SCENE_RECORD (16u+TRACE_SCENE_BYTES+sizeof(NG2ControllerStatus)+sizeof(NG2IrregularObservation))
#define TRACE_SIGNATURE_RECORD (8u+TRACE_SIGNATURE_BYTES)
#define TRACE_BLOB_RECORD (16u+TRACE_BLOB_BYTES)
#define TRACE_DECISIONS 32u
#define TRACE_DECISION_HEAD 48u
#define TRACE_DECISION_RECORD (TRACE_DECISION_HEAD+TRACE_SCENE_RECORD)
/* TEST146 parts: the whole run, from its creation call, in numbered parts. */
/* A part closes at 4096 calls or once it holds 1 MiB: at most 1 MiB plus one
 * call, so base64 of it with its record stays under the 2 MiB record limit. */
#define TRACE_PART_CALLS 4096u
#define TRACE_PART_BYTES (1024u*1024u)
#define TRACE_PART_HEADER 96u
typedef struct NG2TracePart { struct NG2TracePart *next; size_t size; uint8_t data[]; } NG2TracePart;
typedef struct {
    uint32_t sequence;
    uint16_t kind,reserved;
    int32_t result;
    uint32_t scene,blob; /* number+1 of this call's Scene/structure input, or 0 */
    uint32_t check; /* FNV-1a 32 of the whole issued NG2Command, or 0 */
    uint64_t a[7];
} NG2TraceCall;
typedef struct {
    uint32_t call,kind;
    uint64_t signature_hash; /* FNV-1a 64 of the 23296 signature bytes */
    uint8_t scene[TRACE_SCENE_BYTES]; /* NG2Scene without its signature */
    NG2ControllerStatus after;
    NG2IrregularObservation observation; /* the irregular frame's input, else zero */
} NG2TraceScene;
/* A frame on which the controller decided about a level; see trace_decision. */
typedef struct {
    uint32_t scene,call,restarts; /* the Scene number, the TICK's sequence, s.restarts at the command */
    int32_t kind,direction;
    uint64_t command,source_capture,capture; /* the command and its source; the kept Scene's capture or 0 */
    NG2TraceScene record;
    uint8_t signature[TRACE_SIGNATURE_BYTES];
} NG2TraceDecision;
struct NG2Trace {
    uint32_t calls,scenes,blobs,images;
    int32_t depth;
    uint32_t image_call[TRACE_IMAGES],image_scene[TRACE_IMAGES];
    NG2TraceCall call[TRACE_CALLS];
    NG2TraceScene scene[TRACE_SCENES];
    uint32_t signature_owner[TRACE_SIGNATURES];
    uint8_t signature[TRACE_SIGNATURES][TRACE_SIGNATURE_BYTES];
    uint32_t blob_call[TRACE_BLOBS],blob_kind[TRACE_BLOBS],blob_size[TRACE_BLOBS];
    uint8_t blob[TRACE_BLOBS][TRACE_BLOB_BYTES];
    uint8_t image[TRACE_IMAGES][TRACE_IMAGE_BYTES];
    uint32_t decisions,decision_level; /* decision_level: s.restarts+1 of the level that has had a command */
    NG2TraceDecision decision[TRACE_DECISIONS];
    /* TEST146 parts (see ng2_controller_trace_part_take). streamed: calls
     * written into parts; the open part; the closed parts not yet taken. */
    uint32_t streamed,part_number,part_first_call,part_calls,part_first_scene,part_scenes,part_first_blob,part_blobs;
    uint32_t next_scene,next_blob,parts_waiting,part_broken;
    int part_has_signature;
    uint8_t *part;size_t part_size,part_capacity;
    uint8_t part_signature[TRACE_SIGNATURE_BYTES];
    NG2TracePart *ready_head,*ready_tail;
};
typedef struct { NG2Trace *t; int outer; } NG2TraceGate;
static void trace_stream(NG2Trace *t);
static void trace_enter(NG2Controller *p,NG2TraceGate *g,int scene_call){
    uint32_t slot;
    g->t=p?p->trace:NULL;g->outer=0;
    if(!g->t)return;
    g->outer=g->t->depth==0;
    /* Every earlier call is complete (its arguments and inputs are written
     * after trace_leave): stream it before this one is recorded. */
    if(g->outer)trace_stream(g->t);
    g->t->depth++;
    if(g->outer&&scene_call&&g->t->scenes%TRACE_IMAGE_EVERY==0){
        slot=g->t->images%TRACE_IMAGES;
        memcpy(g->t->image[slot],p,TRACE_IMAGE_BYTES);
        g->t->image_call[slot]=g->t->calls;g->t->image_scene[slot]=g->t->scenes;g->t->images++;
    }
}
static NG2TraceCall *trace_leave(NG2TraceGate *g,int kind,int32_t result){
    NG2TraceCall *c;
    if(!g->t)return NULL;
    g->t->depth--;
    if(!g->outer)return NULL;
    c=&g->t->call[g->t->calls%TRACE_CALLS];
    memset(c,0,sizeof(*c));
    c->sequence=g->t->calls++;c->kind=(uint16_t)kind;c->result=result;
    return c;
}
static uint64_t trace_signed(int32_t v){return (uint64_t)(int64_t)v;}
static uint32_t trace_check(const void *data,size_t size){
    const uint8_t *b=(const uint8_t *)data;uint32_t h=UINT32_C(2166136261);size_t i;
    for(i=0;i<size;i++){h^=b[i];h*=UINT32_C(16777619);}
    return h?h:1u;
}
static void trace_scene(NG2Controller *p,NG2TraceCall *c,const NG2Scene *scene,
                        const NG2IrregularObservation *observation){
    NG2Trace *t;NG2TraceScene *s;const uint8_t *bytes,*sig;uint32_t slot;size_t i;
    uint64_t h=UINT64_C(14695981039346656037);
    if(!c||!scene)return;
    t=p->trace;s=&t->scene[t->scenes%TRACE_SCENES];
    bytes=(const uint8_t *)scene;sig=bytes+TRACE_SIGNATURE_OFFSET;
    memset(s,0,sizeof(*s));s->call=c->sequence;s->kind=c->kind;
    if(observation)s->observation=*observation;
    for(i=0;i<TRACE_SIGNATURE_BYTES;i++){h^=sig[i];h*=UINT64_C(1099511628211);}
    s->signature_hash=h;
    memcpy(s->scene,bytes,TRACE_SIGNATURE_OFFSET);
    memcpy(s->scene+TRACE_SIGNATURE_OFFSET,sig+TRACE_SIGNATURE_BYTES,
        sizeof(NG2Scene)-TRACE_SIGNATURE_OFFSET-TRACE_SIGNATURE_BYTES);
    ng2_controller_status(p,&s->after);
    slot=t->scenes%TRACE_SIGNATURES;
    memcpy(t->signature[slot],sig,TRACE_SIGNATURE_BYTES);t->signature_owner[slot]=t->scenes+1;
    c->scene=++t->scenes;
}
static void trace_blob(NG2Controller *p,NG2TraceCall *c,const void *data,size_t size){
    NG2Trace *t;uint32_t slot;
    if(!c||!data||size>TRACE_BLOB_BYTES)return;
    t=p->trace;slot=t->blobs%TRACE_BLOBS;
    memset(t->blob[slot],0,TRACE_BLOB_BYTES);memcpy(t->blob[slot],data,size);
    t->blob_call[slot]=c->sequence;t->blob_kind[slot]=c->kind;t->blob_size[slot]=(uint32_t)size;
    c->blob=++t->blobs;
}
/* The frames a reader needs to judge what the controller did with a level
 * (one value of s.restarts): the latest Scene at the first command given in
 * it, and at each PAUSE, the command given while the level is still seen.
 * They are kept with their Scene record for the whole run, because the rings
 * above do not reach back to the earlier levels. Diagnostic only. */
static void trace_decision(NG2Controller *p,uint32_t call,const NG2Command *out){
    NG2Trace *t=p->trace;NG2TraceDecision *d;const NG2TraceCall *observed;uint32_t level,number;int first;
    if(!t||!out)return;
    level=(uint32_t)p->s.restarts+1u;first=t->decision_level!=level;t->decision_level=level;
    if((!first&&out->kind!=NG2_ACTION_PAUSE)||!t->scenes)return;
    number=t->scenes-1;d=&t->decision[t->decisions%TRACE_DECISIONS];
    d->scene=number;d->call=call;d->restarts=(uint32_t)p->s.restarts;d->kind=out->kind;d->direction=out->direction;
    d->command=out->id;d->source_capture=out->source_capture_id;
    d->record=t->scene[number%TRACE_SCENES];
    observed=&t->call[d->record.call%TRACE_CALLS];
    d->capture=observed->sequence==d->record.call&&observed->scene==number+1?observed->a[0]:0;
    memcpy(d->signature,t->signature[number%TRACE_SIGNATURES],TRACE_SIGNATURE_BYTES);
    t->decisions++;
}
static int restart_yield_basis(const NG2Controller *,uint64_t);
static int restart_yield_ui_source(const NG2Controller *,uint64_t,uint64_t,uint64_t,int);
static int cycle_current_data_pair(const NG2Scene *,const NG2Scene *);
static int cycle_transferred_static124(const NG2Controller *,const NG2Scene *,NG2Motion *,int);
static void restart_yield_invalidate(NG2Controller *p){
    if(p->restart_yield.s.pending){p->restart_yield.s.invalid=1;p->restart_yield.s.permitted=0;}
}
static void live_stop_detail(const NG2Controller *p,NG2ControllerStopDetail *out){
    memset(out,0,sizeof(*out));out->abi_version=1;out->struct_size=sizeof(*out);
    out->passage_bit=p->passage_bit;out->wait_kind=p->passage_wait_kind;
    out->passage_pending=p->passage_pending;out->passage_unresolved=p->passage_unresolved;
    out->passage_unlocalized_gold=p->passage_unlocalized_gold;
    out->x=p->s.x;out->y=p->s.y;out->prefix=p->s.last_completed_id;
    out->source_capture_id=p->command.source_capture_id;
    out->observed_capture_id=p->diagnostic_observed_id?p->diagnostic_observed_id:p->s.last_capture_id;
    out->last_comparison_capture_id=p->diagnostic_capture_id;out->validation=p->diagnostic_validation;
    out->motion_kind=p->diagnostic_motion.kind;out->motion_dx=p->diagnostic_motion.dx;out->motion_dy=p->diagnostic_motion.dy;
    out->deadline_ns=p->command.deadline_ns;
    if(p->cycle_partial_credit||p->cycle_full_framing||p->cycle_full_data_active||(p->entry.active&&p->entry.stage<6)||(p->lower.active&&p->lower.stage<6)||(p->upper.active&&p->upper.stage<6)||p->cycle.state==NG2_CYCLE_OBSERVE_MORE){
        out->stage=(p->cycle_partial_credit||p->cycle_full_framing>=2||(p->entry.active&&p->entry.stage>=2&&p->entry.stage<=4)||(p->lower.active&&p->lower.stage>=2&&p->lower.stage<=4)||(p->upper.active&&p->upper.stage>=2&&p->upper.stage<=4))?NG2_STOP_CYCLE_CREDIT:NG2_STOP_CYCLE_OBSERVE;
        out->source_capture_id=out->anchor_capture_id=p->cycle.capture_id;
        if(p->cycle_full_source_valid)out->anchor_capture_id=p->cycle_full_source_id;
        out->deadline_ns=p->upper.active?p->upper.parent:p->entry.active?p->entry.parent:p->cycle.continuation_deadline_ns;
    }else if(p->passage_wait_kind){
        out->stage=NG2_STOP_PASSAGE_WAIT;out->anchor_capture_id=p->passage_anchor_id;
        out->deadline_ns=p->passage_wait_deadline?p->passage_wait_deadline:p->passage_wait_horizon;
    }
}
static void freeze_stop_detail(NG2Controller *p,uint64_t now,int reason,const NG2ControllerStopDetail *basis){
    if(p->first_stop.valid)return;
    if(basis)p->first_stop=*basis;else live_stop_detail(p,&p->first_stop);
    p->first_stop.valid=1;p->first_stop.reason=reason;p->first_stop.at_ns=now;
    if(!p->first_stop.stage)p->first_stop.stage=NG2_STOP_GENERIC;
}
static void diagnostic_comparison(NG2Controller *p,uint64_t id,int validation,const NG2Motion *motion){
    if(p->first_stop.valid)return;
    p->diagnostic_capture_id=id;p->diagnostic_validation=validation;
    if(motion)p->diagnostic_motion=*motion;else memset(&p->diagnostic_motion,0,sizeof(p->diagnostic_motion));
}
void ng2_controller_stop_detail(const NG2Controller *p,NG2ControllerStopDetail *out){
    if(!out)return;
    if(!p){memset(out,0,sizeof(*out));return;}
    if(p->first_stop.valid)*out=p->first_stop;else live_stop_detail(p,out);
}
static int cycle_holding(const NG2Controller *p){
    return p->cycle_enabled&&p->cycle.state!=NG2_CYCLE_SEARCH&&p->cycle.state!=NG2_CYCLE_DONE;
}
static int tile_index(int x,int y){return x>=-11&&x<=11&&y>=-5&&y<=4?(y+5)*23+x+11:-1;}
static int tile(const NG2Scene *s,int x,int y){int k=tile_index(x,y);return k<0?0:s->tiles[k];}
static int protected_at(const NG2Scene *s,int x,int y){int k=tile_index(x,y);return k>=0&&s->protected_cells[k];}
/* TEST162: the goods evidence of two views: the goods state, every protected
 * cell and every ITEM cell.  The withdraw rules with goods in view wait only
 * through frames that keep it; a frame that changes it is refused as before. */
static int goods_evidence_same162(const NG2Scene *a,const NG2Scene *b){
    int i;
    if(a->goods!=b->goods||memcmp(a->protected_cells,b->protected_cells,NG2_TILE_COUNT))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if((a->tiles[i]==NG2_TILE_ITEM)!=(b->tiles[i]==NG2_TILE_ITEM))return 0;
    return 1;
}
/* A goods mask may overlap an impassable wall. It never licenses an ITEM,
 * unknown cell or walking surface; both observations must retain this GOLD. */
static int protected_route_cell(const NG2Scene *a,const NG2Scene *b,int x,int y){
    return protected_at(b,x,y)&&(tile(a,x,y)!=NG2_TILE_GOLD||tile(b,x,y)!=NG2_TILE_GOLD);
}
static int valid_time(uint64_t t){return t<NS_LIMIT;}
static uint64_t minimum(uint64_t a,uint64_t b){return a<b?a:b;}
static int initial_restart_active(const NG2Controller *p){
    return p->initial_restart.configured&&p->initial_restart.stage>=NG2_INITIAL_SOURCE
        &&p->initial_restart.stage<NG2_INITIAL_DONE;
}
/* A view that cannot serve this turn: not stable, of another prefix than the
 * last completed input, or taken while an input is in flight or unknown. */
static int view_late(const NG2Controller *p,uint64_t prefix,int32_t stable){
    return !stable||prefix!=p->s.last_completed_id||p->s.input_state==2||p->s.input_state==4;
}
/* Has anything but PAUSE taps been sent since the input `since` completed
 * (0: since the run began)?  The event table is never cleared. */
static int only_pause_sent_since(const NG2Controller *p,uint64_t since){
    for(size_t i=p->event_count;i>0;--i){
        const NG2ControllerEvent *e=&p->events[i-1];
        if(since&&e->command.id==since)return 1;
        if(e->begin_ns&&e->command.kind!=NG2_ACTION_PAUSE)return 0;
    }
    return !since;
}
/* TEST170 (FR-170-CLEARED-FLOOR-LATCH): the floor that the first restart's
 * veto judged clean starts no second judgement from a view that cannot serve
 * one.  A cycle in NEGATIVE_RESTART holds this for every later shop; the
 * clean veto hands over to the first restart with the cycle back in SEARCH,
 * so a late view of the same floor (the PAUSE reserved or in flight, the old
 * prefix after its ACK, or a capture that spans the ACK) latched again.  That
 * view is discarded and no pause screen can serve the cycle, so RS waited
 * for it until the parent ended the run.  The rule holds from the clean
 * verdict until the pause screen is seen, for a view that shows the judged
 * floor: its prefix is the judged view's (no input has completed since), or
 * the latest input's with nothing but PAUSE taps sent since the judged view.
 * Goods that were not judged keep their priority: a view that shows more
 * than the judged one, any other prefix, a view that can serve a cycle, and
 * every view after the pause screen latch as before (and then still wait, as
 * before).  The judged view is the cycle's anchor while the veto's job and
 * capture are still the cycle's (the identity its verdict was accepted
 * with); the controller keeps no new state for this. */
static int initial_restart_cleared(const NG2Controller *p,const NG2Scene *scene,uint64_t prefix){
    const NG2InitialRestart *initial=&p->initial_restart;
    return initial->configured&&initial->stage==NG2_INITIAL_PAUSE
        &&initial->veto_job&&initial->veto_job==p->cycle.job_id
        &&initial->veto_capture==p->cycle.capture_id
        &&(prefix==initial->veto_prefix
            ||(prefix==p->s.last_completed_id&&only_pause_sent_since(p,initial->veto_prefix)))
        &&(scene->goods==NG2_GOODS_PARTIAL||p->cycle_anchor.goods==NG2_GOODS_VISIBLE);
}
static uint64_t maximum(uint64_t a,uint64_t b){return a>b?a:b;}
/* A campaign can only shorten an original child session; no counter or
 * elapsed budget is reset inside this controller. */
static uint64_t session_bound(const NG2Controller *p){
    uint64_t bound=p->s.started_ns+180*SECOND;
    return p->campaign.enabled?minimum(bound,p->campaign.root_deadline_ns):bound;
}
static int campaign_expired(const NG2Controller *p,uint64_t now){
    return p->campaign.enabled&&now>=p->campaign.root_deadline_ns;
}
static int valid_scene(const NG2Scene *s){
    int i;
    if(!s||s->abi_version!=NG2_ABI_VERSION||s->struct_size!=sizeof(*s)||s->state<0||s->state>2
        ||s->restart_label<0||s->restart_label>1||s->gold_state<0||s->gold_state>NG2_GOLD_EDGE_DOWN
        ||s->gold_peak<0||s->gold_peak>255||s->goods<0||s->goods>2||s->beat_valid<0||s->beat_valid>1)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(s->tiles[i]>NG2_TILE_ITEM||s->protected_cells[i]>1)return 0;
    return 1;
}
/* TEST176 (FR-175-BEGIN-MOTION): the one place that asks ng2_motion. Its
 * answer is a function of the two pictures and the direction only, and takes
 * 4 to 10 ms on the device; a step may be sent for 10 ms. The observation
 * that keeps a reserved step has compared the pair that begin asks about, so
 * the last MOTION_KEPT answers are kept with the complete bytes of both
 * pictures (signature, HUD fields and every mask byte). Equal bytes give the
 * answer a new comparison would give; it carries no identity, clock, route or
 * input permission: every caller checks its own as before. (TEST117, 118, 120
 * and 152 kept an answer for one route each; TEST151 bd314a8e and TEST175
 * 9d245fa7, 837efebc and c80107d1 were routes without one.) Without memory
 * every question is a new comparison. */
#define MOTION_KEPT 8
typedef struct NG2MotionMemory {
    uint64_t clock;
    struct { uint64_t used;int32_t direction;NG2Motion motion;NG2Scene a,b; } pair[MOTION_KEPT];
} NG2MotionMemory;
static int view_motion(const NG2Controller *p,const NG2Scene *a,const NG2Scene *b,int32_t d,NG2Motion *out){
    NG2MotionMemory *m=p->motions;int i,oldest=0;
    if(!m)return ng2_motion(a,b,d,out);
    for(i=0;i<MOTION_KEPT;++i){
        if(m->pair[i].used&&m->pair[i].direction==d&&!memcmp(&m->pair[i].a,a,sizeof(*a))
            &&!memcmp(&m->pair[i].b,b,sizeof(*b)))break;
        if(m->pair[i].used<m->pair[oldest].used)oldest=i;
    }
    if(i==MOTION_KEPT){
        /* A comparison that failed says nothing about the pictures. */
        if(!ng2_motion(a,b,d,out))return 0;
        i=oldest;m->pair[i].a=*a;m->pair[i].b=*b;m->pair[i].direction=d;m->pair[i].motion=*out;
    }
    m->pair[i].used=++m->clock;*out=m->pair[i].motion;return 1;
}
static NG2ControllerEvent *event(NG2Controller *p){return p->event_count?&p->events[p->event_count-1]:NULL;}
/* TEST149 (FR-149-STILL-VIEW): the one cell rule for a still view. While
 * the player stands still (each caller proves zero image motion itself and
 * keeps its own premises: same decision, goods, clocks, budgets), a later
 * frame may read a cell differently from its anchor. Protection must be
 * identical. In the 3x3 of the player and of the step's destination (d; 0
 * for none) nothing may change. Elsewhere UNKNOWN, FLOOR, DIRT and STONE
 * may change into each other. GOLD, DOOR and ITEM changes are structure,
 * never a reading flicker. The one exception to both is a cell the player
 * has stood on in this level, DOOR<->FLOOR (TEST160 FR-159-PASSED-DOOR,
 * still_passed_door below). Every relation accepts at least these cells; its
 * own wider premise-bound cases remain with their premises (an actual
 * opening, a safe result, the same choice).
 * TEST160 (FR-159-ITEM-NEIGHBOUR): Perception protects each ITEM cell and
 * its 4 neighbours, and an overlay over a neighbour (TEST159 da867cbe: a
 * beat bar over the price cell under an item; da9e919e: the cut top row
 * above the items) changed its reading with every item unchanged. So a
 * protected cell that is no ITEM in either frame and has an ITEM 4-neighbour
 * in the tile array in both frames is terrain as any other cell: outside the
 * near 3x3s it may change among UNKNOWN, FLOOR, DIRT and STONE. Its own
 * ITEM, its GOLD or DOOR and a protection change remain changes.
 * TEST175 (FR-174-EDGE-ITEM): an item just outside the array protects an
 * edge cell the same way (ng2_protect), so a neighbour outside the array
 * counts too (TEST174 f984b105: the floor above goods below the last row,
 * under the flashing sign, was read DIRT once and held the decided step). */
static int still_terrain(int t){
    return t==NG2_TILE_UNKNOWN||t==NG2_TILE_FLOOR||t==NG2_TILE_DIRT||t==NG2_TILE_STONE;
}
static int still_near(int x,int y,int d){
    return (abs(x)<=1&&abs(y)<=1)||(d>=1&&d<=4&&abs(x-dx[d])<=1&&abs(y-dy[d])<=1);
}
static int still_item_beside(const NG2Scene *a,const NG2Scene *b,int x,int y){
    int k;
    for(k=1;k<=4;++k)
        if(tile_index(x+dx[k],y+dy[k])<0||(tile(a,x+dx[k],y+dy[k])==NG2_TILE_ITEM
            &&tile(b,x+dx[k],y+dy[k])==NG2_TILE_ITEM))return 1;
    return 0;
}
/* TEST160 (FR-159-PASSED-DOOR): an opened door's cell is floor and an iron
 * door closes once passed (the user, 2026-12-13/15), so a cell the player
 * has stood on in this level (the visit memory) may read DOOR or FLOOR,
 * also beside the player (TEST159 5706366f: a wall torch's flame below the
 * passed door cell beside the player read it DOOR, then FLOOR). The
 * player's own cell, the step's destination and a protected cell keep
 * their rules; only DOOR and FLOOR are such readings. */
static int still_passed_door(const NG2Controller *p,int x,int y,int d,int old,int next){
    int wx,wy;
    if(!p||(!x&&!y)||(d>=1&&d<=4&&x==dx[d]&&y==dy[d])
        ||!((old==NG2_TILE_DOOR&&next==NG2_TILE_FLOOR)||(old==NG2_TILE_FLOOR&&next==NG2_TILE_DOOR)))return 0;
    wx=p->s.x+x;wy=p->s.y+y;
    return wx>=-16&&wx<=16&&wy>=-16&&wy<=16&&p->visits[(wy+16)*33+wx+16]>0;
}
/* TEST149 (FR-149-SHOP-WALL): a shop has one door (user, 2026-12-13); a
 * wooden door stays open, an iron door closes once passed. So the shop's
 * wall (ng2_shop_wall of the anchor's shop box) never really changes, but
 * the one entry door may close. A wall cell other than the player's cell
 * and the step's destination that was not read as GOLD may now read any of
 * UNKNOWN, GOLD, DOOR, DIRT and STONE, and an open (FLOOR) one may read
 * closed. A GOLD reading lost stays a change (the goods proofs veto it)
 * and an ITEM is never a wall reading (the end columns may hold a partial
 * row's ITEM cells; a new ITEM also needs its protected cross, so the
 * protection check refuses it first). A wall cell newly reading FLOOR is
 * not a wall reading: outside the player's and the destination's 3x3 it is
 * a far terrain reading as any other cell. The player's cell and the
 * destination are also guarded by each relation's own floor checks; the
 * exclusion keeps the rule safe on its own. */
static int still_wall_reading(int t){
    return t==NG2_TILE_UNKNOWN||t==NG2_TILE_GOLD||t==NG2_TILE_DOOR||t==NG2_TILE_DIRT||t==NG2_TILE_STONE;
}
static int still_view_cell_in(const NG2Controller *p,const NG2Scene *a,const NG2Scene *b,
                              int d,int i,const int *wall){
    int old=a->tiles[i],next=b->tiles[i],x=i%23-11,y=i/23-5;
    if(a->protected_cells[i]!=b->protected_cells[i])return 0;
    if(old==next)return 1;
    if(a->protected_cells[i])
        return !still_near(x,y,d)&&still_terrain(old)&&still_terrain(next)
            &&still_item_beside(a,b,x,y);
    if(still_passed_door(p,x,y,d,old,next))return 1;
    if(wall&&ng2_shop_wall(wall,x,y)&&(x||y)&&!(d>=1&&d<=4&&x==dx[d]&&y==dy[d])
       &&old!=NG2_TILE_GOLD&&(still_wall_reading(old)||old==NG2_TILE_FLOOR)&&still_wall_reading(next))return 1;
    return !still_near(x,y,d)&&still_terrain(old)&&still_terrain(next);
}
/* TEST154 (FR-154-PARTIAL-STILL-VIEW): a partial row shows too little of
 * the shop for ng2_shop_box (TEST153 lap 6: the GOLD and ITEM cells spanned
 * 5 columns, the left part of the shop unlit). The shop is 7 wide with GOLD
 * side walls, so when the GOLD and ITEM cells span less than that and only
 * one end column holds a side wall's GOLD, that column is a side wall and
 * the shop reaches 6 cells from it towards the other end. A side wall's GOLD
 * lies between the top and bottom rows: a GOLD only in those rows (a door's
 * bracket, a lit corner of the top wall) is no side wall (review P2-1). The
 * same refusals as the full box: no GOLD strictly inside, the top/bottom row
 * a wall only with 3 GOLD cells. Controller only: Perception's interior rule
 * keeps the full box. The box is the shop's wall wherever the one still-view
 * cell rule (still_view_wall) compares two views. */
static int partial_shop_box(const NG2Scene *a,int box[6]){
    int i,x0=11,x1=-11,y0=4,y1=-5,left=0,right=0,top=0,bottom=0,b0,b1;
    if(a->state!=NG2_FLOOR||a->goods==NG2_GOODS_UNKNOWN)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(a->tiles[i]==NG2_TILE_GOLD||a->tiles[i]==NG2_TILE_ITEM){
        int x=i%23-11,y=i/23-5;
        if(x<x0)x0=x;
        if(x>x1)x1=x;
        if(y<y0)y0=y;
        if(y>y1)y1=y;
    }
    if(x1-x0<1||x1-x0>=6)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(a->tiles[i]==NG2_TILE_GOLD){
        int x=i%23-11,y=i/23-5;
        if(y<=y0||y>=y1)continue;
        left|=x==x0;right|=x==x1;
    }
    if(left==right)return 0;
    b0=right?x1-6:x0;b1=right?x1:x0+6;
    for(i=0;i<NG2_TILE_COUNT;++i)if(a->tiles[i]==NG2_TILE_GOLD){
        int x=i%23-11,y=i/23-5;
        if(x>b0&&x<b1&&y>y0&&y<y1)return 0;
        top+=y==y0;bottom+=y==y1;
    }
    box[0]=b0;box[1]=b1;box[2]=y0;box[3]=y1;box[4]=top>=3;box[5]=bottom>=3;
    return 1;
}
static const int *still_view_wall(const NG2Scene *a,int box[6]){
    return ng2_shop_box(a->tiles,a->state,a->goods,box)||(TEST154_RULES&&partial_shop_box(a,box))?box:NULL;
}
static int still_view_tiles(const NG2Controller *p,const NG2Scene *a,const NG2Scene *b,int d){
    int i,box[6];const int *wall=still_view_wall(a,box);
    for(i=0;i<NG2_TILE_COUNT;++i)if(!still_view_cell_in(p,a,b,d,i,wall))return 0;
    return 1;
}
static void clear_route120(NG2Controller *p){
    p->route120.active=p->route120.issued=0;p->route120.proof_id=0;
}
static void clear_stationary_wait(NG2Controller *p){
    memset(&p->stationary_qualification,0,sizeof(p->stationary_qualification));
    memset(&p->stationary_support,0,sizeof(p->stationary_support));
    p->stationary_wait_active=0;p->stationary_wait_parent=0;p->stationary_wait_trigger_id=0;
}
static void terminal(NG2Controller *p,uint64_t now,int reason){
    memset(&p->transferred_view124,0,sizeof(p->transferred_view124));
    p->refined_data124.stage=0;
    clear_route120(p);
    p->cycle_entered.active=0;
    if(reason!=NG2_REASON_LIMIT||p->handoff.kind!=NG2_HANDOFF_RESTARTED_BUDGET)restart_yield_invalidate(p);
    if(!p->s.terminal){
        freeze_stop_detail(p,now,reason,NULL);
        if(reason!=NG2_REASON_LIMIT||!p->handoff.kind)p->handoff_fault=1;
    }
    p->preparation_epoch=0;
    p->cycle_framing_credit=0;
    p->opened_entry_parent=p->opened_entry_recovery_ns=0;
    p->passage_unlocalized_gold=p->initial_candidate_unlocalized=0;p->passage_initial_reanchor=0;
    clear_stationary_wait(p);
    if(!p->s.terminal){p->motion_wait.active=0;p->s.reason=reason;p->s.terminal=1;p->s.phase=NG2_PHASE_DONE;p->s.ended_ns=now;
        if(p->cycle_enabled){p->cycle.state=NG2_CYCLE_DONE;p->cycle.pending=0;p->cycle_partial_credit=0;}}
}
static void not_sent(NG2Controller *p,uint64_t now,int reason){
    NG2ControllerEvent *e=event(p);
    if(p->s.input_state==1){if(e){e->outcome=3;e->reason=reason;e->end_ns=now;}
        p->s.input_state=0;p->s.current_command_id=0;}
}
/* Only the ACK-known visual confirmation is consumed here. Started or
 * unknown synth states must never be converted into cleanup permission. */
static void end_visual_wait(NG2Controller *p){
    p->motion_wait.active=0;p->s.input_state=0;p->s.current_command_id=0;
}
/* The waits and proofs of a step that is given up go with it; their parents
 * bounded the use of the old source, and the sync bound stays. */
static void drop_step_waits(NG2Controller *p){
    memset(&p->transferred_view124,0,sizeof(p->transferred_view124));
    p->refined_data124.stage=0;clear_route120(p);clear_stationary_wait(p);
    p->edge_validated_capture_id=0;
    p->stationary_gate_retry_waiting=NG2_GATE_RETRY_NONE;p->stationary_gate_retry_proof_id=0;
    p->gate_refresh_state=NG2_GATE_REFRESH_NONE;p->gate_refresh_proof_id=0;
    p->terrain_refresh_active=0;p->observation_refresh_active=0;p->passage_release_proof_id=0;
    p->replan_pending=p->continuous_pending=0;
}
static int unsent_replan162(NG2Controller *p,uint64_t now,int reason);
static void finish(NG2Controller *p,uint64_t now,int reason){
    if(unsent_replan162(p,now,reason))return;
    memset(&p->transferred_view124,0,sizeof(p->transferred_view124));
    p->refined_data124.stage=0;
    clear_route120(p);
    p->cycle_entered.active=0;
    if(reason!=NG2_REASON_LIMIT||p->handoff.kind!=NG2_HANDOFF_RESTARTED_BUDGET)restart_yield_invalidate(p);
    if(!p->s.terminal&&(reason!=NG2_REASON_LIMIT||!p->handoff.kind))p->handoff_fault=1;
    if(!p->s.terminal&&!p->finish_requested){
        freeze_stop_detail(p,now,reason,NULL);
    }
    p->preparation_epoch=0;
    p->cycle_framing_credit=0;
    p->opened_entry_parent=p->opened_entry_recovery_ns=0;
    p->passage_unlocalized_gold=p->initial_candidate_unlocalized=0;p->passage_initial_reanchor=0;
    clear_stationary_wait(p);
    p->edge_validated_capture_id=0;
    p->stationary_gate_retry_waiting=NG2_GATE_RETRY_NONE;p->stationary_gate_retry_proof_id=0;
    p->gate_refresh_state=NG2_GATE_REFRESH_NONE;p->gate_refresh_proof_id=0;
    p->terrain_refresh_active=0;
    p->observation_refresh_active=0;p->passage_release_proof_id=0;
    if(p->s.terminal)return;
    if(!p->finish_requested){p->finish_requested=1;p->finish_ns=now;p->s.reason=reason;}
    if(reason==NG2_REASON_GOODS){p->s.reason=reason;p->s.goods=1;}
    if(p->command.kind==NG2_ACTION_MOVE)p->motion_wait.active=0;
    /* Goods latch before matching-prefix admission. Preserve a known ACK just
     * long enough to credit real motion in that same eligible frame, then
     * close even UNKNOWN/TWEEN without postponing the holding pause. */
    if(p->s.input_state==3&&p->command.kind==NG2_ACTION_MOVE&&reason!=NG2_REASON_GOODS)end_visual_wait(p);
    if(p->s.input_state==1)not_sent(p,now,p->s.reason);
    p->s.phase=NG2_PHASE_FINISH;
}
static int guards(int front,int locked,int owner){
    return owner!=1?NG2_REASON_OWNER_PAUSED:locked!=0?NG2_REASON_LOCKED:front!=1?NG2_REASON_FOREGROUND:0;
}
static int fresh(const NG2Controller *p,uint64_t now){
    return p->have_scene&&p->s.last_capture_start_ns<=now&&p->s.last_capture_end_ns<=now
        &&now-p->s.last_capture_start_ns<=FRESH;
}
/* A synth ACK is not proof that the game can accept its next UI action.
 * Require a current floor captured after the proposed UI settling interval.
 * Subtraction keeps both elapsed checks valid near the native clock limit. */
static int pause_ui_ready(const NG2Controller *p,uint64_t now){
    size_t i;
    if(!p->have_scene||p->scene.state!=NG2_FLOOR
        ||p->last_observed_prefix!=p->s.last_completed_id)return 0;
    if(!p->finish_requested&&!cycle_holding(p)&&(p->initial_view_pending||p->initial_candidate_waiting))return 0;
    for(i=p->event_count;i>0;--i){
        const NG2ControllerEvent *e=&p->events[i-1];
        if(e->outcome==2&&(e->command.kind==NG2_ACTION_RESUME||e->command.kind==NG2_ACTION_RESTART)){
            return now>=e->end_ns&&now-e->end_ns>=UI_SETTLE_NS
                &&p->s.last_capture_start_ns>=e->end_ns
                &&p->s.last_capture_start_ns-e->end_ns>=UI_SETTLE_NS;
        }
    }
    return 1; /* Already on the floor, without a preceding UI transition. */
}
/* TEST177 (FR-176-VOLUME-BAR-PAUSE; TEST176 546998b9): iOS draws its volume
 * bar at the top centre, over the game's pause button, for about 2.2 s after
 * the last press.  A tap there goes to the bar and the run ended with
 * ``capture`` 4 s later.  The bar is one row of a scene's signature (the grey
 * of every 4th pixel) across the columns of the button in which a white and
 * a grey part lie side by side, each even: neighbours within 3, one edge at
 * most (with one sample in between).  Both of its ends lie in the window
 * BAR_LEFT to BAR_END, so an even picture or a sheet across the top is none
 * (ng2_pause_covered reads those on the rows of the tap).  In 73,799
 * received floor pictures the bar gives 35 to 59 samples and everything else
 * at most 16; 24 is between. */
enum { BUTTON_LEFT=109, BUTTON_RIGHT=114, BAR_ROWS=4, BAR_LEFT=80, BAR_END=144, BAR_SAMPLES=24, BAR_GREY=24, BAR_EVEN=3 };
static int pause_button_hidden(const NG2Scene *s){
    int x,y,first;
    for(y=0;y<BAR_ROWS;++y){
        const unsigned char *row=s->signature+224*y;
        for(first=BAR_LEFT+1;first<=BUTTON_LEFT;++first){
            int edge=0,edge_at=0,before=(int)row[first]-(int)row[first-1];
            if(row[first-1]>=BAR_GREY&&before>=-BAR_EVEN&&before<=BAR_EVEN)continue; /* not where it begins */
            for(x=first;x<BAR_END&&row[x]>=BAR_GREY;++x){
                int step=x>first?(int)row[x]-(int)row[x-1]:0;
                if(step>=-BAR_EVEN&&step<=BAR_EVEN)continue;
                if(edge&&!(edge==1&&x==edge_at+1))break;
                ++edge;edge_at=x;
            }
            if(x>BUTTON_RIGHT&&x<BAR_END&&x-first>=BAR_SAMPLES)return 1;
        }
    }
    return 0;
}
/* Only the pause waits, and never past ``latest``: from then on it is tried
 * as before, so that no picture can keep a run from being paused.  Steps
 * touch the sides of the screen and are not affected. */
static int pause_waits(const NG2Controller *p,uint64_t now,uint64_t latest){
    return now<latest&&p->have_scene&&p->scene.state==NG2_FLOOR&&pause_button_hidden(&p->scene);
}
static void clear_model(NG2Controller *p){
    p->stationary_qualification.valid=0;
    memset(&p->model,0,sizeof(p->model));p->sample_count=0;p->s.beat_period_ns=0;p->beat_failed=0;
    p->model_capture_id=0;
}
static int level_inputs(const NG2Controller *p){return p->s.inputs-p->level_input_base;}
static int level_moves(const NG2Controller *p){return p->s.moves-p->level_move_base;}
static int initial_recoverable(const NG2Controller *p){
    return !p->finish_requested&&!p->s.terminal&&!p->s.goods&&p->s.walk_started_ns
        &&!p->crack_leave164&&!level_inputs(p)&&!level_moves(p)&&!p->s.lead_confirmed
        &&(p->s.input_state==0||(p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE));
}
/* Every sync bound except the upper route's own parent (TEST158 re-freeze). */
static uint64_t sync_deadline_except_upper(const NG2Controller *p){
    uint64_t deadline=minimum(p->sync_ns+12*SECOND,session_bound(p));
    if(p->s.walk_started_ns)deadline=minimum(deadline,p->s.walk_started_ns+45*SECOND);
    if(p->stationary_wait_parent)deadline=minimum(deadline,p->stationary_wait_parent);
    else if(p->gate_refresh_state)deadline=minimum(deadline,p->gate_refresh_deadline);
    if(p->opened_entry_parent)deadline=minimum(deadline,p->opened_entry_parent);
    if(p->entry.active&&p->entry.parent)deadline=minimum(deadline,p->entry.parent);
    return deadline;
}
static uint64_t sync_deadline(const NG2Controller *p){
    uint64_t deadline=sync_deadline_except_upper(p);
    if(p->upper.active&&p->upper.parent)deadline=minimum(deadline,p->upper.parent);
    return deadline;
}
static void recovery_record(NG2Controller *p,int reason,int clock,uint64_t at,uint64_t capture){
    NG2ControllerRecoveryTrace *row;size_t slot=p->recovery.record_count?1:0;
    row=&p->recovery.records[slot];memset(row,0,sizeof(*row));
    row->sequence=++p->recovery.record_count;row->episode_id=p->recovery.episode_id;
    row->reason=reason;row->clock=clock;row->at_ns=at;row->capture_id=capture;
    row->command_id=p->command.id;
    row->abandoned_target_ns=p->recovery_slot_target?p->recovery_slot_target:
        p->initial_slot_target?p->initial_slot_target:p->s.next_target_ns;
    if(!row->abandoned_target_ns)row->abandoned_target_ns=p->command.target_ns;
    row->sync_deadline_ns=sync_deadline(p);row->model=p->model;
    row->sample_count=(int32_t)p->sample_count;
    memcpy(p->recovery_samples[slot],p->samples,p->sample_count*sizeof(p->samples[0]));
    p->recovery.dropped_records=p->recovery.record_count>2?p->recovery.record_count-2:0;
}
static void clear_recovery_slot(NG2Controller *p){
    p->recovery_slot_target=p->recovery_slot_not_before=p->recovery_slot_period=0;
    p->recovery_slot_deadline=p->recovery_slot_schedule=p->recovery_slot_visual=0;
}
static void clear_slots(NG2Controller *p){
    p->stationary_qualification.valid=0;
    p->initial_slot_target=p->initial_slot_not_before=p->initial_slot_period=0;
    p->initial_slot_deadline=p->initial_slot_motion_deadline=p->initial_slot_visual_deadline=0;
    p->initial_ticket_valid=p->replan_pending=0;memset(&p->initial_ticket,0,sizeof(p->initial_ticket));
    p->initial_period=p->initial_visual_deadline=0;
    p->continuous_ticket_valid=p->continuous_pending=p->continuous_chain_count=0;
    p->continuous_period=p->continuous_motion_deadline=p->continuous_schedule_deadline=0;
    memset(&p->continuous_ticket,0,sizeof(p->continuous_ticket));
    p->next_nominal=p->next_deadline=p->next_period=p->next_update_deadline=0;p->s.next_target_ns=0;
    p->motion_reference_present=p->motion_reference_valid=p->motion_reference_reissued=0;
    p->preparation_epoch=0;clear_recovery_slot(p);
}
static int initial_recover(NG2Controller *p,int reason,int clock,uint64_t now,uint64_t capture){
    uint64_t gate_now=clock==NG2_RECOVERY_CAPTURE_END?maximum(now,p->observe_now):now;
    if(!initial_recoverable(p))return 0;
    if(gate_now>=sync_deadline(p)){
        recovery_record(p,NG2_RECOVERY_SYNC_BUDGET,gate_now==now?clock:NG2_RECOVERY_ACTUAL_COMMIT,gate_now,capture);
        finish(p,gate_now,NG2_REASON_BEAT);return 1;
    }
    if(p->recovery.mode!=NG2_RECOVERY_INITIAL){
        ++p->recovery.episode_id;++p->recovery.initial_reacquisitions;
        p->recovery.mode=NG2_RECOVERY_INITIAL;
    }
    recovery_record(p,reason,clock,now,capture);
    not_sent(p,now,reason==NG2_RECOVERY_UNSENT_DEADLINE||reason==NG2_RECOVERY_PREPARATION?
        NG2_REASON_LATE:NG2_REASON_BEAT);
    clear_slots(p);clear_model(p);memset(&p->command,0,sizeof(p->command));
    p->s.current_command_id=0;p->s.input_state=0;p->s.phase=NG2_PHASE_SYNC;
    return 1;
}
static void phase_failure(NG2Controller *p,int reason,uint64_t at,uint64_t capture){
    if(p->s.input_state==3&&p->command.kind==NG2_ACTION_MOVE){
        if(!p->visual_phase_failed)recovery_record(p,NG2_RECOVERY_VISUAL_PHASE,NG2_RECOVERY_CAPTURE_END,at,capture);
        p->visual_phase_failed=p->beat_failed=1;return;
    }
    if(initial_recover(p,reason,NG2_RECOVERY_CAPTURE_END,at,capture))return;
    if(p->recovery.mode==NG2_RECOVERY_POST_MOVE){
        recovery_record(p,reason,NG2_RECOVERY_CAPTURE_END,at,capture);
        clear_recovery_slot(p);clear_model(p);p->s.next_target_ns=0;return;
    }
    p->beat_failed=1;
}
static int same_gold(const NG2Scene *a,const NG2Scene *b){
    int i;for(i=0;i<NG2_TILE_COUNT;++i)if((a->tiles[i]==NG2_TILE_GOLD)!=(b->tiles[i]==NG2_TILE_GOLD))return 0;
    return 1;
}
/* TEST154 (lap 5 bfa745a8): a view that keeps every gold cell of ``a`` and
 * adds gold only on unprotected wall readings (unknown, dirt, stone) shows the
 * same place better.  A lost gold cell, or new gold on a floor, door or item
 * reading, is not that. */
static int gold_only_added(const NG2Scene *a,const NG2Scene *b){
    int i,added=0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i];
        if((old==NG2_TILE_GOLD)==(b->tiles[i]==NG2_TILE_GOLD))continue;
        if(old==NG2_TILE_GOLD||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)
            ||a->protected_cells[i]||b->protected_cells[i])return 0;
        added=1;
    }
    return added;
}
static int gate_at(const NG2Scene *s,int x,int y){
    return (tile(s,x-1,y)==NG2_TILE_GOLD&&tile(s,x+1,y)==NG2_TILE_GOLD)
        ||(tile(s,x,y-1)==NG2_TILE_GOLD&&tile(s,x,y+1)==NG2_TILE_GOLD);
}
static int safe_floor(const NG2Scene *s,int direction){
    int d,x=dx[direction],y=dy[direction],gold=0;
    if(s->state!=NG2_FLOOR||s->goods!=NG2_GOODS_UNKNOWN||tile(s,0,0)!=NG2_TILE_FLOOR
        ||tile(s,x,y)!=NG2_TILE_FLOOR||gate_at(s,x,y))return 0;
    for(d=0;d<NG2_TILE_COUNT;++d)gold+=s->tiles[d]==NG2_TILE_GOLD;
    if(!gold)return 0;
    for(d=0;d<5;++d)if(protected_at(s,dx[d],dy[d])||protected_at(s,x+dx[d],y+dy[d]))return 0;
    return 1;
}
/* A passage is an observed no-gold route, never a synthetic GOLD cell. */
static void passage_mouth(int bit,int *x,int *y){
    if(bit<5){*x=bit-2;*y=-3;}else{*x=-3;*y=bit-7;}
}
static void passage_goal(const NG2Controller *p,int *x,int *y){
    passage_mouth(p->passage_bit,x,y);
    if(p->passage_bit<5)--*y;else --*x;
}
static int has_gold_tiles(const NG2Scene *s){
    int i;for(i=0;i<NG2_TILE_COUNT;++i)if(s->tiles[i]==NG2_TILE_GOLD)return 1;
    return 0;
}
static int actual_gold(const NG2Scene *s){
    return s->state==NG2_FLOOR&&(s->gold_state==NG2_GOLD_EDGE_DOWN
        ||(s->gold_state==NG2_GOLD_CANDIDATE&&has_gold_tiles(s)));
}
static int clear_gold_floor(const NG2Scene *s){
    return s->state==NG2_FLOOR&&s->gold_state==NG2_GOLD_CLEAR
        &&s->goods==NG2_GOODS_UNKNOWN&&!has_gold_tiles(s);
}
/* This qualifies a current clear source only after this controller observed
 * an actual RESTART into the current level. It never creates skip authority. */
static int clear_handoff_scene(const NG2Scene *scene){
    int i;
    if(!clear_gold_floor(scene)||tile(scene,0,0)!=NG2_TILE_FLOOR||ng2_passage_candidates(scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(scene->protected_cells[i]||scene->tiles[i]==NG2_TILE_ITEM)return 0;
    return 1;
}
static int handoff_original_bounds(const NG2Controller *p,uint64_t now){
    return now<session_bound(p)
        &&(!p->s.walk_started_ns||now<p->s.walk_started_ns+45*SECOND);
}
/* Qualification can only be revoked here. A later clear frame never restores
 * a B marker contradicted before or after its cleanup PAUSE was published. */
static void revoke_clear_handoff(NG2Controller *p,const NG2Scene *accepted,uint64_t now){
    if(p->handoff.kind==NG2_HANDOFF_CLEAR_SEARCH_LIMIT&&!p->s.terminal
        &&(!handoff_original_bounds(p,now)
            ||(accepted&&accepted->state==NG2_FLOOR&&!clear_handoff_scene(accepted))))p->handoff_fault=1;
}
static int restart_budget(const NG2Controller *p){
    return p->campaign.enabled?CAMPAIGN_RESTARTS:RUN_RESTARTS;
}
static int clear_handoff_source(NG2Controller *p,uint64_t now){
    if(!p->cycle_enabled||p->handoff_fault||p->cycle.state!=NG2_CYCLE_SEARCH
        ||p->cycle.pending||p->cycle.candidate_latched||p->cycle_storage_error||p->cycle_restart_unproved
        ||p->s.input_state||p->s.x||p->s.y||p->s.lead_confirmed||level_inputs(p)||level_moves(p)
        ||p->s.restarts<restart_budget(p)||!p->restart_intent||p->restart_pending
        ||p->initial_view_pending||p->initial_candidate_waiting||p->initial_scene_reacquiring
        ||p->passage_active||p->passage_pending||p->passage_wait_kind||p->passage_unresolved
        ||p->passage_unlocalized_gold||p->initial_candidate_unlocalized||p->passage_inspected||p->passage_closed
        ||p->stationary_wait_active||p->gate_refresh_state||p->replan_pending||p->continuous_pending
        ||!p->last_level_restart_id||!p->last_level_restart_capture
        ||p->last_level_restart_count!=p->s.restarts
        ||p->last_level_restart_prefix!=p->s.last_completed_id
        ||p->last_level_restart_id!=p->s.last_completed_id
        ||p->s.last_capture_id<p->last_level_restart_capture
        ||p->last_observed_prefix!=p->s.last_completed_id||!fresh(p,now)
        ||!handoff_original_bounds(p,now)||!clear_handoff_scene(&p->scene))return 0;
    /* A completed earlier negative can remain in SEARCH. It is never enough
     * alone: the new-level/current-source proof above is still mandatory. */
    if(p->cycle.job_id&&(p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_NEGATIVE
        ||p->cycle.coverage!=NG2_RING_COVERAGE_COMPLETE||!p->cycle.durable_ns
        ||!p->cycle.outcome_ns||p->cycle.partial))return 0;
    return 1;
}
static void remember_level_restart(NG2Controller *p,uint64_t command,uint64_t capture,uint64_t prefix){
    p->last_level_restart_id=command;p->last_level_restart_capture=capture;
    p->last_level_restart_prefix=prefix;p->last_level_restart_count=p->s.restarts;
}
static void mint_clear_handoff(NG2Controller *p,uint64_t now){
    NG2ControllerStopDetail basis;
    if(p->handoff.kind||!clear_handoff_source(p,now))return;
    p->handoff.kind=NG2_HANDOFF_CLEAR_SEARCH_LIMIT;p->handoff.reason=NG2_REASON_LIMIT;
    p->handoff_initial_ns=now;p->handoff_initial_source=p->s.last_capture_id;
    p->handoff_initial_prefix=p->s.last_completed_id;
    live_stop_detail(p,&basis);basis.source_capture_id=p->s.last_capture_id;
    basis.observed_capture_id=p->s.last_capture_id;basis.validation=NG2_REVALIDATE_BUDGET;
    freeze_stop_detail(p,now,NG2_REASON_LIMIT,&basis);
}
static void bind_clear_handoff_pause(NG2Controller *p,uint64_t now){
    if(p->handoff.kind!=NG2_HANDOFF_CLEAR_SEARCH_LIMIT||p->handoff_pause_bound||p->handoff_fault)return;
    if(!clear_handoff_source(p,now)){p->handoff_fault=1;return;}
    p->handoff_pause_bound=1;p->handoff_pause_command=p->command.id;
    p->handoff.qualified_ns=now;p->handoff.source_capture_id=p->command.source_capture_id;
    p->handoff.source_prefix=p->s.last_completed_id;p->handoff.completed_prefix=p->command.id;
}
static void mint_negative_handoff(NG2Controller *p,uint64_t now){
    if(!p->cycle_enabled||p->handoff.kind||p->handoff_fault||p->cycle_storage_error
        ||p->cycle_restart_unproved||p->cycle.pending||p->cycle.candidate_latched
        ||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_NEGATIVE
        ||p->cycle.coverage!=NG2_RING_COVERAGE_COMPLETE||p->cycle.partial
        ||!p->cycle.durable_ns||!p->cycle.pause_capture_id||p->s.input_state)return;
    p->handoff.kind=NG2_HANDOFF_NEGATIVE_LIMIT;p->handoff.reason=NG2_REASON_LIMIT;
    p->handoff.qualified_ns=now;p->handoff.source_capture_id=p->cycle.capture_id;
    p->handoff.source_prefix=p->cycle.prefix;p->handoff.pause_capture_id=p->cycle.pause_capture_id;
    p->handoff.completed_prefix=p->s.last_completed_id;
    p->handoff_pause_command=p->s.last_completed_id;p->handoff_pause_bound=1;
}
void ng2_controller_handoff(const NG2Controller *p,NG2ControllerHandoff *out){
    size_t i;const NG2ControllerEvent *pause=NULL;
    if(!out)return;
    if(!p){memset(out,0,sizeof(*out));return;}
    *out=p->handoff;out->abi_version=1;out->struct_size=sizeof(*out);out->allowed=0;
    if(!p->handoff.kind||p->handoff_fault||!p->handoff_pause_bound||!p->s.terminal
        ||p->s.reason!=NG2_REASON_LIMIT||p->s.input_state||!p->s.paused
        ||p->scene.state!=NG2_PAUSE||p->last_observed_prefix!=p->s.last_completed_id
        ||p->s.last_completed_id!=p->handoff_pause_command)return;
    for(i=p->event_count;i>0;--i)if(p->events[i-1].command.id==p->handoff_pause_command){pause=&p->events[i-1];break;}
    if(!pause||pause->command.kind!=NG2_ACTION_PAUSE||pause->outcome!=2
        ||!pause->begin_ns||pause->end_ns<pause->begin_ns||!pause->observed_capture_id
        ||p->s.last_capture_start_ns<pause->end_ns)return;
    if(p->handoff.kind==NG2_HANDOFF_RESTARTED_BUDGET){
        const NG2RestartYield *y=&p->restart_yield;
        if(!restart_yield_basis(p,p->s.ended_ns)||p->cycle.pending||p->cycle.candidate_latched
            ||(y->required&~y->done)||y->pause!=pause->command.id
            ||y->permit_capture!=pause->command.source_capture_id
            ||y->permit_start!=pause->command.source_start_ns
            ||p->handoff.source_capture_id!=y->permit_capture
            ||p->handoff.source_prefix!=y->s.restart_command_id)return;
    }
    out->pause_capture_id=pause->observed_capture_id;out->completed_prefix=pause->command.id;
    out->allowed=1;
}
static int passage_goods_protected(const NG2Scene *s){
    int i;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(s->tiles[i]==NG2_TILE_ITEM||(s->protected_cells[i]&&s->tiles[i]!=NG2_TILE_GOLD))return 1;
    return 0;
}
/* A clipped positive reaction has no map-cell location. It may support an
 * already observed passage, but it is never CLEAR or permission to restart. */
static int unlocalized_gold_floor(const NG2Scene *s){
    return s->state==NG2_FLOOR&&s->gold_state==NG2_GOLD_CANDIDATE&&s->gold_peak>=135
        &&s->goods==NG2_GOODS_UNKNOWN&&!has_gold_tiles(s)&&tile(s,0,0)==NG2_TILE_FLOOR
        &&!passage_goods_protected(s);
}
static int passage_floor(const NG2Scene *s){
    return clear_gold_floor(s)||unlocalized_gold_floor(s);
}
/* The normal producer's indeterminate reaction band is observation data,
 * never new-input or no-shop authority. It may accompany a known ACK while
 * the unchanged motion comparator finishes assessing that existing input. */
static int uncertain_passage_floor(const NG2Scene *s){
    int i;
    if(s->state!=NG2_FLOOR||s->goods!=NG2_GOODS_UNKNOWN
        ||s->gold_state!=NG2_GOLD_UNKNOWN||s->gold_peak<100||s->gold_peak>=135
        ||tile(s,0,0)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(s->tiles[i]==NG2_TILE_GOLD||s->tiles[i]==NG2_TILE_ITEM||s->protected_cells[i])return 0;
    return 1;
}
/* TEST152 general rule (received ecc10bdc): a wall torch flickered on every
 * beat and lifted the gold peak into the band on 1-5 frames of every 13. On
 * the passage walk such a frame is no evidence at all. A proper new frame
 * (after the last accepted one, fresh, not overlapping) whose only news is
 * "gold uncertain" is discarded while no input has begun: it does not become
 * the scene, adds no beat sample and revokes no ticket, fit or slot. "Only
 * news" includes the cells: they keep the still-view rule against the
 * accepted scene (the 3x3 of the player and of a reserved step's
 * destination, every door but a passed door cell's DOOR<->FLOOR (TEST160),
 * gold, item and protection unchanged), so a frame
 * that shows a change keeps its existing handling. What observe does for any
 * new frame before this point still happens (the ground note, the
 * stationary-wait proof and clear-handoff revocations, the diagnostic id).
 * The CLEAR frames around it decide. Gold, items, protection, an overlap or
 * a begun/acknowledged input keep their own handling. This replaces the
 * FR-113 prefirst reacquisition, which revoked the fit on each such frame. */
static int uncertain_gold_frame(const NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end,uint64_t now){
    int d=p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE?p->command.direction:0;
    return p->passage_active&&p->s.input_state<=1&&uncertain_passage_floor(scene)
        &&id>p->s.last_capture_id&&start>=p->s.last_capture_end_ns
        &&end>=start&&now>=end&&now-start<=FRESH&&still_view_tiles(p,&p->scene,scene,d);
}
/* TEST163 (FR-163-IDLE-BAND, received c8c92c89 call 1540, the user
 * 2026-12-23): the band frame above is discarded only when its cells keep
 * the still-view rule.  With nothing reserved or in flight the player cannot
 * have moved, so a proper new band frame of a picture that has not moved
 * (image motion zero against the accepted scene, both on the floor with the
 * player on FLOOR and goods UNKNOWN) is no evidence whatever its cells read:
 * there, (1,1) beside the player read DIRT for one frame.  It is discarded
 * like the frame above; the next frame decides under every normal rule, and
 * a change of the world is still there on it.  Until that frame comes no
 * step is reserved (idle_band_hold163 below): the accepted scene, the beat
 * fit and the planned slot stay, but the newest picture disagrees with the
 * scene a step would be planned from.  A reserved step keeps the
 * still-view cells above and TEST162's withdrawal; a withdrawn judgement that
 * waits for its replacement (below), a picture that moved, gold, items,
 * protection, an overlap and a begun input keep their handling.  No time
 * bound is reset or extended. */
/* States in which a withdrawn judgement waits for its replacement under a
 * rule of its own: TEST115's presend refresh and TEST153's re-issue of a
 * reserved, unsent step (replan/continuous pending: the next tick issues
 * the step again on its kept ticket), the gate, terrain and observation
 * refreshes and the stationary wait that retire such a step until "a later
 * independent pair" of frames agrees, the start-floor gold wait with its
 * second agreeing view, and the retired data judgement.  A frame that
 * contradicts their anchor has to reach that rule, so none of them is
 * "nothing reserved" (review of TEST163, F1: after the presend refresh the
 * next tick issued the step from the older frame although the dropped frame
 * read its destination as a wall).  The proof of a completed step
 * (proof_deadline) is not one of them: the frame that completed the step
 * set it and the next tick clears it, so nothing waits under it; the step
 * after it is held by idle_band_hold163 like any other. */
static int withdrawn_wait163(const NG2Controller *p){
    return p->replan_pending||p->continuous_pending||p->stationary_wait_active
        ||p->stationary_gate_retry_waiting||p->gate_refresh_state||p->terrain_refresh_active
        ||p->observation_refresh_active||p->passage_wait_kind||p->refined_data124.stage;
}
static int idle_band_frame163(const NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end,uint64_t now){
    NG2Motion still;
    if(!TEST163_RULES||!p->passage_active||p->s.input_state||p->s.current_command_id
        ||withdrawn_wait163(p)||!p->have_scene||!uncertain_passage_floor(scene)
        ||id<=p->s.last_capture_id||start<p->s.last_capture_end_ns
        ||end<start||now<end||now-start>FRESH
        ||p->scene.state!=NG2_FLOOR||p->scene.goods!=NG2_GOODS_UNKNOWN
        ||tile(&p->scene,0,0)!=NG2_TILE_FLOOR)return 0;
    memset(&still,0,sizeof(still));
    return view_motion(p,&p->scene,scene,NG2_LEFT,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
/* Review of TEST163, round 2 (safety, finding 1): after the frame above was
 * dropped, the next tick reserved the step from the accepted frame before
 * it, and BEGIN, which re-checks the accepted scene only, sent it although
 * the dropped frame read its destination as a wall.  "The next frame
 * decides" therefore holds the reservation: while the newest proper band
 * frame since the accepted scene failed the still-view rule against it, no
 * step is reserved.  A later accepted frame ends the hold (the scene it
 * disagreed with is no longer the one a step is planned from), and so does
 * a later band frame that keeps the still-view rule (uncertain_gold_frame:
 * the newest picture agrees again).  The slot, its deadlines and the beat
 * fit are untouched, so a slot that passes meanwhile meets its own rule:
 * the first step's re-acquisition (initial_recover), LATE between steps,
 * as when no recent frame was there to reserve from. */
static int idle_band_hold163(const NG2Controller *p){
    return p->idle_band_held163&&p->idle_band_held_id163==p->s.last_capture_id;
}
static int initial_uncertain_floor(const NG2Controller *p,const NG2Scene *scene){
    return (p->initial_view_pending||p->initial_candidate_waiting)
        &&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_UNKNOWN
        &&!passage_goods_protected(scene)&&!actual_gold(scene)&&!clear_gold_floor(scene)
        &&!(unlocalized_gold_floor(scene)&&ng2_passage_candidates(scene));
}
/* TEST144 general rule (received f0e3d501): within one level the ground does
 * not turn from FLOOR into DIRT unless the player digs, and digging turns
 * DIRT into FLOOR. An unlit floor cell (there, the cell above a wall torch)
 * was read FLOOR on 27 and DIRT on 26 frames; every route decision changed
 * with it. A dirt wall, or a cell under the HUD text, read FLOOR only now and
 * then (5 of 61 frames in 28b37d05). A real change of the ground happens
 * once (a dig: DIRT to FLOOR); a misreading flickers. So a cell whose reading
 * went back and forth between FLOOR and DIRT at least three times, read FLOOR
 * on at least two accepted frames and on at least a third of its FLOOR/DIRT
 * readings, while the player's cell was known (no input in flight), is FLOOR
 * for the rest of the level: the route chooser takes a later DIRT reading of it as FLOOR.
 * Nothing else changes: the Scene itself (its comparisons, motion, goods,
 * safety checks) is kept as read, and so are ITEM, GOLD, STONE, DOOR,
 * UNKNOWN and protection. */
static void ground_owner(NG2Controller *p){
    if(p->ground_owner!=p->s.started_ns||p->ground_restarts!=p->s.restarts){
        memset(p->ground_floor,0,sizeof(p->ground_floor));
        memset(p->ground_dirt,0,sizeof(p->ground_dirt));
        memset(p->ground_confirmed,0,sizeof(p->ground_confirmed));
        memset(p->ground_last,0,sizeof(p->ground_last));
        memset(p->ground_switches,0,sizeof(p->ground_switches));
        p->ground_owner=p->s.started_ns;p->ground_restarts=p->s.restarts;
    }
}
static void ground_note(NG2Controller *p,const NG2Scene *scene){
    int i;
    ground_owner(p);
    /* Only frames whose position is known: no input in flight, and no
     * restart between its RESTART and the level reset (x,y are the old
     * level's until reset_level). */
    if(scene->state!=NG2_FLOOR||p->s.input_state>1||p->restart_yield.s.pending
        ||p->cycle.next_floor_capture_id||p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART)return;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int wx=p->s.x+i%23-11,wy=p->s.y+i/23-5,w,t=scene->tiles[i];
        if((t!=NG2_TILE_FLOOR&&t!=NG2_TILE_DIRT)||wx<-16||wx>16||wy<-16||wy>16)continue;
        w=(wy+16)*33+wx+16;
        if(p->ground_floor[w]==255||p->ground_dirt[w]==255){p->ground_floor[w]/=2;p->ground_dirt[w]/=2;}
        if(t==NG2_TILE_FLOOR)++p->ground_floor[w];else ++p->ground_dirt[w];
        if(p->ground_last[w]&&p->ground_last[w]!=t&&p->ground_switches[w]<255)++p->ground_switches[w];
        p->ground_last[w]=(uint8_t)t;
        if(p->ground_switches[w]>=3&&p->ground_floor[w]>=2
            &&3*p->ground_floor[w]>=p->ground_floor[w]+p->ground_dirt[w])p->ground_confirmed[w]=1;
    }
}
/* The view the route chooser uses: the Scene, with a DIRT reading of a
 * confirmed floor taken as FLOOR. Scene comparisons, motion, goods and every
 * safety check keep reading the Scene itself. (x,y) is where the Scene was
 * taken, as the chooser is told. */
static const NG2Scene *ground_scene(const NG2Controller *p,const NG2Scene *scene,int x,int y,NG2Scene *out){
    int i,changed=0;
    if(scene->state!=NG2_FLOOR||p->ground_owner!=p->s.started_ns||p->ground_restarts!=p->s.restarts)return scene;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int wx=x+i%23-11,wy=y+i/23-5;
        if(scene->tiles[i]!=NG2_TILE_DIRT||wx<-16||wx>16||wy<-16||wy>16
            ||!p->ground_confirmed[(wy+16)*33+wx+16])continue;
        if(!changed){*out=*scene;changed=1;}
        out->tiles[i]=NG2_TILE_FLOOR;
    }
    return changed?out:scene;
}
/* TEST159 (FR-158-BEAT-SKIP-TEXT): when a beat passes without an input,
 * the game writes 「ビートスキップ」 in white just above the player (x -1..1),
 * world-anchored: it rises into row -1 and row -2 and fades about 2 s after
 * that beat, moves with the camera after a step, and a further beat without
 * an input draws another. On the received images (TEST140-158) the three
 * captured onsets lay 0.36 to 0.44 s after the time the input would have
 * been sent; the earliest frame with the text was 0.316 s after it (aaffbd18
 * capture 110, at the head, its onset not captured). On those frames the six
 * cells are read through the text (in aaffbd18 the floor of the opened
 * doorway read as a closed door and the decided step was dropped).
 * So from the first beat after our last input plus SKIP_TEXT_ONSET (0.3 s)
 * until our next input begins, the readings of the six cells are not
 * evidence: the Scene takes for them the reading of the last stable frame
 * taken before that time, after that input's motion was resolved, at the
 * same position (no input since). Item and gold readings and protection are
 * never taken away. Every other cell, the goods and the gold state are read
 * as they are. The replaced Scene is what the controller keeps for this
 * frame, so the next step's motion reference and change mask see the kept
 * six cells too (the trace records the frame as it was). With no such
 * frame, or on any other frame, the Scene is read as it is. That kept frame
 * can itself carry the text of an earlier beat without an input: the
 * decision of that frame is then held until the next input (recorded as a
 * remaining risk in the TEST159 plan). */
#define SKIP_TEXT_ONSET UINT64_C(300000000)
static const int skip_x159[6]={-1,0,1,-1,0,1},skip_y159[6]={-1,-1,-1,-2,-2,-2};
static const NG2ControllerEvent *skip_input159(const NG2Controller *p){
    size_t i;
    for(i=p->event_count;i>0;--i){
        const NG2ControllerEvent *e=&p->events[i-1];
        if(!e->begin_ns)continue;
        return e->command.kind==NG2_ACTION_MOVE&&e->outcome==2&&e->motion
            &&e->observed_capture_id&&e->end_ns>=e->begin_ns?e:NULL;
    }
    return NULL;
}
static const NG2Scene *skip_view159(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t prefix,int32_t stable,NG2Scene *out){
    const NG2ControllerEvent *e=skip_input159(p);uint64_t period=p->s.beat_period_ns;int i,changed=0;
    if(!e||e->begin_ns!=p->skip_begin159||e->command.id!=p->skip_command159)p->skip_valid159=0;
    if(!e||!period||e->begin_ns>=NS_LIMIT-SKIP_TEXT_ONSET
        ||period>=NS_LIMIT-SKIP_TEXT_ONSET-e->begin_ns||scene->state!=NG2_FLOOR||p->s.input_state>1
        ||prefix!=e->command.id||prefix!=p->s.last_completed_id||id<=e->observed_capture_id)return scene;
    if(start<e->begin_ns+period+SKIP_TEXT_ONSET){
        if(stable!=1)return scene;
        for(i=0;i<6;++i){
            int k=tile_index(skip_x159[i],skip_y159[i]);
            p->skip_tiles159[i]=scene->tiles[k];p->skip_protected159[i]=scene->protected_cells[k];
        }
        p->skip_begin159=e->begin_ns;p->skip_command159=e->command.id;p->skip_valid159=1;
        return scene;
    }
    if(!p->skip_valid159)return scene;
    for(i=0;i<6;++i){
        int k=tile_index(skip_x159[i],skip_y159[i]);
        uint8_t tile=p->skip_tiles159[i],guard=(uint8_t)(scene->protected_cells[k]|p->skip_protected159[i]);
        /* Item and gold evidence and protection are never taken away (review
         * P1-2): a cell the frame reads as an item or gold keeps that reading,
         * and each cell keeps the protection of either reading. */
        if(scene->tiles[k]==NG2_TILE_ITEM||scene->tiles[k]==NG2_TILE_GOLD)tile=scene->tiles[k];
        if(scene->tiles[k]==tile&&scene->protected_cells[k]==guard)continue;
        if(!changed){*out=*scene;changed=1;}
        out->tiles[k]=tile;out->protected_cells[k]=guard;
    }
    return changed?out:scene;
}
static int route_choose(const NG2Controller *p,const NG2Scene *s,int x,int y,NG2Decision *out){
    NG2Scene view;
    return ng2_choose(ground_scene(p,s,x,y,&view),x,y,p->visits,NG2_VISIT_COUNT,&p->entrance,out);
}
/* TEST162 (FR-161-MOUTH-FLOOR-BEYOND, TEST161 67d13b37): a wall hides what
 * is behind it.  On every received level a real wall at a passage mouth had
 * nothing readable beyond it, and the cell beyond read FLOOR only at mouths
 * that were floor (their reading was the lit face of the wall above).  So a
 * mouth read DIRT whose next cell along the passage reads FLOOR is FLOOR to
 * the route chooser from the mouth's inboard cell, once per mouth per level
 * (recorded when its send is permitted): the one press walks in, or
 * digs that one cell if it really was dirt (the user approved this single
 * dig without gold evidence).  STONE, DOOR, UNKNOWN and protected readings
 * are never taken as floor.  Comparisons, motion, goods and every safety
 * check keep reading the Scene itself, as with the ground memory. */
static int mouth_bit162(int mx,int my){
    int bit,x,y;
    for(bit=0;bit<10;++bit){passage_mouth(bit,&x,&y);if(x==mx&&y==my)return bit;}
    return -1;
}
static const NG2Scene *mouth_scene162(const NG2Controller *p,const NG2Scene *view,const NG2Scene *scene,
    int x,int y,int mx,int my,NG2Scene *out){
    int bit=mouth_bit162(mx,my),d,k,beyond;
    if(!TEST162_RULES||bit<0||scene->state!=NG2_FLOOR||!p->s.lead_confirmed
        ||(p->mouth_pressed162&(1u<<bit)))return view;
    d=bit<5?NG2_UP:NG2_LEFT;k=tile_index(mx-x,my-y);beyond=tile_index(mx-x+dx[d],my-y+dy[d]);
    /* Only from the mouth's inboard cell, where the press is counted and
     * the closed-mouth judgement is made: never sideways, never from afar. */
    if(x!=mx-dx[d]||y!=my-dy[d])return view;
    if(k<0||beyond<0||view->tiles[k]!=NG2_TILE_DIRT||scene->tiles[beyond]!=NG2_TILE_FLOOR
        ||scene->protected_cells[k]||scene->protected_cells[beyond])return view;
    if(view!=out)*out=*view;
    out->tiles[k]=NG2_TILE_FLOOR;return out;
}
static int route_choose_passage(const NG2Controller *p,const NG2Scene *s,int x,int y,int mx,int my,NG2Decision *out){
    NG2Scene view;
    return ng2_choose_passage(mouth_scene162(p,ground_scene(p,s,x,y,&view),s,x,y,mx,my,&view),x,y,mx,my,out);
}
static int choose_step(const NG2Controller *p,const NG2Scene *s,NG2Decision *out){
    int x,y;
    if(p->passage_active){
        if(p->passage_bit<0||p->passage_bit>=10){memset(out,0,sizeof(*out));return 0;}
        passage_mouth(p->passage_bit,&x,&y);
        return route_choose_passage(p,s,p->s.x,p->s.y,x,y,out)>0;
    }
    return route_choose(p,s,p->s.x,p->s.y,out);
}
/* TEST157 (FR-156-PASSAGE-GROUND, TEST156 ab185e04): a passage step is one
 * key press (FR-151 one press, FR-152 passage press).  Its destination is
 * the floor the chooser walks onto: route_choose_passage walks only FLOOR of
 * the TEST144 ground view, where a cell the level's ground memory holds is
 * FLOOR.  The Scene may read that cell FLOOR or DIRT, as walking onto a floor
 * and digging a wall toward it are the same press and the ACK's actual
 * displacement tells which happened.  A DIRT reading the ground memory does
 * not hold is no floor to the chooser and stays refused, as do STONE, DOOR,
 * UNKNOWN and protection. */
static int safe_step(const NG2Controller *p,const NG2Scene *s,int d){
    NG2Decision out;int i;
    if(!p->passage_active)return safe_floor(s,d);
    if(d<1||d>4||!passage_floor(s)
        ||s->goods!=NG2_GOODS_UNKNOWN||tile(s,0,0)!=NG2_TILE_FLOOR
        ||(tile(s,dx[d],dy[d])!=NG2_TILE_FLOOR&&tile(s,dx[d],dy[d])!=NG2_TILE_DIRT)
        ||!choose_step(p,s,&out)||out.direction!=d||out.reason!=10||out.obstacle!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<5;++i)
        if(protected_at(s,dx[i],dy[i])||protected_at(s,dx[d]+dx[i],dy[d]+dy[i]))return 0;
    return 1;
}
static int select_passage(NG2Controller *p,const NG2Scene *s){
    int i,best=-1,length=0;
    for(i=0;i<10;++i)if(p->passage_pending&(1u<<i)){
        NG2Decision out;int x,y,n;
        passage_mouth(i,&x,&y);n=route_choose_passage(p,s,p->s.x,p->s.y,x,y,&out);
        if(n>0&&(best<0||n<length)){best=i;length=n;}
    }
    if(best<0)for(i=0;i<10;++i)if(p->passage_pending&(1u<<i)){best=i;break;}
    p->passage_bit=best;return best>=0;
}
static void initial_candidate_support(const NG2Scene *scene,unsigned char out[30]){
    int bit,x,y;
    for(bit=0;bit<10;++bit){
        passage_mouth(bit,&x,&y);
        out[3*bit]=(unsigned char)tile(scene,x,y);
        out[3*bit+1]=(unsigned char)tile(scene,x+(bit<5?-1:0),y+(bit<5?0:-1));
        out[3*bit+2]=(unsigned char)tile(scene,x+(bit<5?1:0),y+(bit<5?0:1));
    }
}
static void remember_initial_candidate(NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t end,uint64_t prefix){
    p->initial_candidate_id=id;p->initial_candidate_end=end;p->initial_candidate_prefix=prefix;
    p->initial_candidate_mask=ng2_passage_candidates(scene);
    p->initial_candidate_unlocalized=unlocalized_gold_floor(scene);
    initial_candidate_support(scene,p->initial_candidate_tiles);
}
/* A changed fingerprint proves a restart, not completion of its drawing.
 * This fixed first-floor epoch belongs to the level and is never refreshed. */
static void begin_initial_view(NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end){
    p->initial_view_id=id;p->initial_view_start=start;p->initial_view_end=end;
    p->initial_view_pending=!actual_gold(scene);p->initial_candidate_waiting=0;
    p->initial_candidate_id=0;p->initial_candidate_unlocalized=0;
    p->sync_ns=end;
}
/* Closest epoch on the same physical beat; no next-beat search is allowed. */
static uint64_t closest(const NG2BeatModel *m,uint64_t target){
    uint64_t forward=m->epoch_ns>=target?(m->epoch_ns-target)%m->period_ns
        :(m->period_ns-(target-m->epoch_ns)%m->period_ns)%m->period_ns;
    return forward<=m->period_ns/2?target+forward:target-(m->period_ns-forward);
}
static int corrected(const NG2Controller *p,uint64_t nominal,uint64_t period,uint64_t *out){
    uint64_t target=closest(&p->model,nominal),delta=target>=nominal?target-nominal:nominal-target;
    if((double)delta>.08*(double)period)return 0;
    *out=target;return 1;
}
/* A slot plans only one initial physical beat. It grants no scene/input
 * authority and is never selected again after a late or invalid observation. */
static int initial_slot_active(const NG2Controller *p){
    return p->initial_slot_target&&!level_inputs(p)&&!level_moves(p)&&!p->s.lead_confirmed;
}
/* A confirmed parent's next ordinal has no command yet. Track one physical
 * beat from that immutable nominal/period, pairing its current target/window.
 * Once reserved (including a pending reissue), only the ticket's guards apply. */
static int update_next_slot_candidate(NG2Controller *p){
    uint64_t target,not_before;
    if(p->s.input_state!=0||p->replan_pending||p->continuous_pending||p->beat_failed
        ||!p->next_nominal||!valid_time(p->next_nominal)||!p->next_period
        ||!ng2_beat_model_valid(&p->model)
        ||!corrected(p,p->next_nominal,p->next_period,&target)
        ||!valid_time(target)||target<p->s.lead_ns)return 0;
    not_before=target-p->s.lead_ns;
    if(not_before>=NS_LIMIT-10000000)return 0;
    p->s.next_target_ns=target;
    p->next_deadline=not_before+10000000;
    return 1;
}
static int unreserved_next_slot(const NG2Controller *p){
    return !p->finish_requested&&p->s.lead_confirmed&&p->s.moves>0&&p->s.input_state==0
        &&!p->proof_deadline&&p->recovery.mode!=NG2_RECOVERY_POST_MOVE
        &&!p->replan_pending&&!p->continuous_pending&&p->next_nominal&&p->next_period;
}
static int next_slot_expired(const NG2Controller *p,uint64_t now){
    uint64_t deadline=p->next_deadline;
    if(!unreserved_next_slot(p))return 0;
    if(p->next_update_deadline)deadline=minimum(deadline,p->next_update_deadline);
    return now>deadline;
}
static void add_sample(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t end){
    NG2BeatSample sample;NG2BeatModel updated;size_t i,drop;
    uint64_t previous=p->model.last_ns;
    if(p->visual_phase_failed&&p->s.input_state==3)return;
    if(next_slot_expired(p,maximum(end,p->last_now))){finish(p,maximum(end,p->last_now),NG2_REASON_LATE);return;}
    if(!scene->beat_valid||!ng2_make_sample(scene->beat_remaining,scene->beat_spacing,scene->beat_center,start,end,&sample))return;
    if(p->sample_count&&sample.midpoint_ns<=p->samples[p->sample_count-1].midpoint_ns)return;
    /* Observe has no analysis/commit clock. Keep every pre-update deadline
     * until tick supplies that clock, so delayed commits cannot revive a slot. */
    if(unreserved_next_slot(p)&&(!p->next_update_deadline||p->next_deadline<p->next_update_deadline))
        p->next_update_deadline=p->next_deadline;
    while(p->sample_count&&sample.midpoint_ns-p->samples[0].midpoint_ns>20*SECOND){
        memmove(p->samples,p->samples+1,(--p->sample_count)*sizeof(sample));}
    p->samples[p->sample_count++]=sample;
    if(p->sample_count>12){uint64_t density=UINT64_MAX;drop=0;
        for(i=1;i+1<p->sample_count;++i)if(p->samples[i].midpoint_ns!=previous){
            uint64_t width=p->samples[i+1].midpoint_ns-p->samples[i-1].midpoint_ns;
            if(width<density){density=width;drop=i;}}
        /* First and latest survive thinning; previous model.last survives too. */
        if(!drop){phase_failure(p,NG2_RECOVERY_TRACK,end,id);return;}
        memmove(p->samples+drop,p->samples+drop+1,(p->sample_count-drop-1)*sizeof(sample));--p->sample_count;
    }
    if(ng2_beat_model_valid(&p->model)){
        if(ng2_beat_track(&p->model,p->samples,p->sample_count,&updated)){
            p->model=updated;p->s.beat_period_ns=updated.period_ns;p->model_capture_id=id;
        }else {phase_failure(p,NG2_RECOVERY_TRACK,end,id);return;}
    }
    if(!ng2_beat_model_valid(&p->model)&&p->sample_count>=4
        /* TEST156: the profile's first model from 1.25 s of HUD samples. */
        &&sample.midpoint_ns-p->samples[0].midpoint_ns>=SECOND+SECOND/4
        &&ng2_beat_fit(p->samples,p->sample_count,&updated)){
        p->model=updated;p->s.beat_period_ns=updated.period_ns;p->model_capture_id=id;
    }
    if(p->s.lead_confirmed&&ng2_beat_model_valid(&p->model)){
        uint64_t target;
        if(p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE){
            if(!corrected(p,p->command.target_ns,p->command_period,&target))
                phase_failure(p,NG2_RECOVERY_ALIGNMENT,end,id);
        }else if(p->next_nominal){
            if(p->s.input_state==0&&!p->replan_pending&&!p->continuous_pending){
                if(!update_next_slot_candidate(p))phase_failure(p,NG2_RECOVERY_ALIGNMENT,end,id);
            }else if(!corrected(p,p->next_nominal,p->next_period,&target))
                phase_failure(p,NG2_RECOVERY_ALIGNMENT,end,id);
        }
    }
    if(initial_slot_active(p)){
        uint64_t aligned;
        if(!ng2_beat_model_valid(&p->model)
            ||!corrected(p,p->initial_slot_target,p->initial_slot_period,&aligned))
            phase_failure(p,NG2_RECOVERY_ALIGNMENT,end,id);
    }
}
static void reset_level(NG2Controller *p,uint64_t end){
    memset(&p->transferred_view124,0,sizeof(p->transferred_view124));
    memset(&p->refined_data124,0,sizeof(p->refined_data124));
    memset(&p->route120,0,sizeof(p->route120));
    memset(&p->cycle_entered,0,sizeof(p->cycle_entered));
    memset(&p->upper_partial_refresh,0,sizeof(p->upper_partial_refresh));
    memset(&p->upper_projection124,0,sizeof(p->upper_projection124));
    p->cycle_retry_only=p->cycle_retry_waiting=p->cycle_retry_used=p->cycle_retry_blocked=p->cycle_late_worker=0;
    p->late163=p->late_bridge163=0;
    p->cycle_retry_data=p->cycle_up_history=0;
    p->cycle_current_used=p->cycle_current_active=p->cycle_current_invalid=p->cycle_current_proofs=0;
    p->cycle_current_partial=0;memset(p->cycle_current_potential,0,NG2_TILE_COUNT);
    /* Session counters, all used allowances, trace history, IDs, ordinal and
     * the first walk horizon survive a proven new game level. */
    p->level_input_base=p->s.inputs;p->level_move_base=p->s.moves;
    p->cycle_partial_rebind_used=p->cycle_full_framing=p->cycle_full_spent=p->cycle_full_direct172=p->transferred_direct172=0;
    p->cycle_top_seen=0;
    p->cycle_full_source_valid=p->cycle_full_data_active=p->cycle_full_data_blocked=0;
    memset(&p->entry,0,sizeof(p->entry));
    memset(&p->lower,0,sizeof(p->lower));
    memset(&p->upper,0,sizeof(p->upper));
    /* TEST155 review P2: a new level has no step of the old level to settle. */
    p->step_unsettled155=0;p->still_wait155=0;
    p->last_level_restart_id=p->last_level_restart_capture=p->last_level_restart_prefix=0;
    p->last_level_restart_count=0;
    if(!p->first_stop.valid){
        p->diagnostic_capture_id=0;p->diagnostic_validation=0;
        memset(&p->diagnostic_motion,0,sizeof(p->diagnostic_motion));
    }
    p->s.x=p->s.y=0;p->s.lead_confirmed=0;p->s.lead_ns=leads[0];p->lead_index=0;
    memset(p->visits,0,sizeof(p->visits));p->visits[16*33+16]=1;
    p->ground_owner=0;   /* TEST144: a new level forgets the ground memory */
    memset(&p->entrance,0,sizeof(p->entrance));
    clear_slots(p);clear_model(p);memset(&p->command,0,sizeof(p->command));
    p->s.current_command_id=0;p->s.input_state=0;
    p->proof_deadline=p->proof_capture_id=p->latest_verified_ns=0;
    p->proof_reacquire=p->visual_phase_failed=0;p->command_sync_deadline=0;
    p->have_anchor=p->retune_direction=0;memset(&p->retune_anchor,0,sizeof(p->retune_anchor));
    p->gate_refresh_state=NG2_GATE_REFRESH_NONE;p->gate_refresh_proof_id=0;
    clear_stationary_wait(p);
    p->terrain_refresh_active=p->observation_refresh_active=0;
    p->stationary_gate_retry_waiting=NG2_GATE_RETRY_NONE;p->stationary_gate_retry_proof_id=0;
    p->stationary_gate_recovery_pending=0;p->edge_validated_capture_id=0;
    p->schedule_deadline=p->continuous_schedule_deadline=0;
    p->motion_retry_start_ns=p->motion_retry_last_ns=0;memset(&p->motion_wait,0,sizeof(p->motion_wait));
    p->recovery.mode=NG2_RECOVERY_NORMAL;
    p->recovery.schedule_deadline_ns=p->recovery.visual_deadline_ns=p->recovery.ack_ns=0;
    p->passage_active=0;p->passage_bit=-1;p->passage_wait_kind=0;p->passage_initial_reanchor=0;
    p->passage_unlocalized_gold=p->initial_candidate_unlocalized=0;
    p->opened_entry_parent=p->opened_entry_recovery_ns=0;
    p->passage_pending=p->passage_inspected=p->passage_unresolved=p->passage_closed=0;p->mouth_pressed162=0;p->mouth_press162=0;
    p->passage_wait_deadline=p->passage_wait_horizon=p->passage_release_proof_id=p->passage_anchor_id=p->passage_anchor_start=p->passage_anchor_end=0;
    p->passage_grown_id=p->passage_grown_start=p->passage_grown_end=0;
    p->initial_view_id=p->initial_view_start=p->initial_view_end=0;
    p->initial_candidate_id=p->initial_candidate_end=p->initial_candidate_prefix=0;
    p->initial_candidate_mask=0;p->initial_view_pending=p->initial_candidate_waiting=0;
    p->first_view_hold172=0;p->first_view_hold_ns172=0;p->first_view_sure177=0;p->pause_wait_ns177=0;
    p->initial_scene_reacquiring=0;memset(&p->initial_scene_previous,0,sizeof(p->initial_scene_previous));
    memset(p->initial_candidate_tiles,0,sizeof(p->initial_candidate_tiles));
    p->crack_leave164=0;
    p->restart_baseline_valid=p->restart_intent=0;p->sync_ns=end;p->transition_ns=end;p->s.phase=NG2_PHASE_SEARCH;
}
static void start_floor(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t end){
    uint64_t epoch=p->initial_view_end?p->initial_view_end:end;
    if(scene->state!=NG2_FLOOR)return;
    if(unlocalized_gold_floor(scene))p->passage_unlocalized_gold=1;
    if((scene->goods==NG2_GOODS_PARTIAL||passage_goods_protected(scene))&&!actual_gold(scene)){
        finish(p,end,NG2_REASON_PARTIAL_GOODS);return;
    }
    if(initial_uncertain_floor(p,scene))return;
    if(actual_gold(scene)){
        p->passage_unlocalized_gold=0;
        p->passage_active=0;p->passage_wait_kind=0;p->restart_intent=0;
        if(!p->s.walk_started_ns)p->s.walk_started_ns=epoch;
        p->sync_ns=epoch;clear_model(p);p->s.phase=NG2_PHASE_SYNC;
    }else if(scene->gold_state==NG2_GOLD_CLEAR||unlocalized_gold_floor(scene)){
        if(!passage_floor(scene)){finish(p,end,NG2_REASON_SCREEN);return;}
        if(!p->initial_candidate_id)remember_initial_candidate(p,scene,id,end,p->s.last_completed_id);
        p->passage_pending=ng2_passage_candidates(scene);
        if(p->passage_pending){
            if(unlocalized_gold_floor(scene))p->passage_unlocalized_gold=1;
            p->passage_active=1;p->passage_inspected=p->passage_unresolved=p->passage_closed=0;
            select_passage(p,scene);
            if(!p->s.walk_started_ns)p->s.walk_started_ns=epoch;
            p->sync_ns=epoch;clear_model(p);p->s.phase=NG2_PHASE_SYNC;
        }else if(clear_gold_floor(scene)){p->restart_intent=1;p->s.phase=NG2_PHASE_FLOOR;}
        else finish(p,end,NG2_REASON_NO_PATH);
    }else if(scene->gold_state==NG2_GOLD_CANDIDATE)finish(p,end,NG2_REASON_SCREEN);
}
/* Initial-room evidence may be reclassified only before a physical input.
 * After movement the original world mouth must survive camera translation.
 * Unknown/disappearing support retires an unsent ticket but is not a wall. */
/* This path retires input authority, never proves displacement from the old
 * source. A new pair must independently support a new source and initial slot.
 * It shares the existing two-replan allowance and the original sync epoch. */
static int start_initial_scene_reacquisition(NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    const NG2ControllerEvent *e=event(p);
    if(!initial_recoverable(p)||p->replan_count>=2||!p->passage_active||p->passage_wait_kind
        ||p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||!p->command.id
        ||p->s.current_command_id!=p->command.id||!e||memcmp(&e->command,&p->command,sizeof(p->command))
        ||e->begin_ns||e->outcome||p->s.x||p->s.y||p->entrance.valid
        ||!p->initial_ticket_valid||p->replan_pending||p->continuous_pending
        ||p->initial_scene_reacquiring||p->initial_view_pending||p->initial_candidate_waiting
        ||!passage_floor(&p->before)||p->command_choice.reason!=10
        ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_UNKNOWN||passage_goods_protected(scene)
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||id<=p->command.source_capture_id
        ||prefix!=p->s.last_completed_id||start<p->command.source_start_ns
        ||now<end||now<start||now-start>FRESH)return 0;
    if(now>=sync_deadline(p)){finish(p,now,NG2_REASON_BEAT);return 1;}
    if(p->recovery.mode!=NG2_RECOVERY_INITIAL){
        ++p->recovery.episode_id;++p->recovery.initial_reacquisitions;
        p->recovery.mode=NG2_RECOVERY_INITIAL;
    }
    recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,now,id);
    ++p->replan_count;
    not_sent(p,end,NG2_REASON_SCREEN);clear_slots(p);clear_model(p);
    memset(&p->command,0,sizeof(p->command));p->motion_wait.active=0;
    p->initial_scene_reacquiring=1;p->initial_candidate_waiting=1;p->initial_candidate_id=0;
    p->passage_release_proof_id=0;p->s.phase=NG2_PHASE_SYNC;
    return 1;
}
static int recheck_initial_scene(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix){
    NG2Decision before,after;NG2Motion still;unsigned char support[30];uint32_t mask;
    int bit,x,y,d=0,same,actual=actual_gold(scene);
    if(p->observe_now>=sync_deadline(p)){finish(p,p->observe_now,NG2_REASON_BEAT);return 1;}
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_UNKNOWN||passage_goods_protected(scene)
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||(!actual&&!passage_floor(scene))){
        p->initial_candidate_id=0;return 1;
    }
    mask=ng2_passage_candidates(scene);initial_candidate_support(scene,support);
    if(unlocalized_gold_floor(scene)&&!mask){p->initial_candidate_id=0;return 1;}
    same=p->initial_candidate_id&&id>p->initial_candidate_id&&start>=p->initial_candidate_end
        &&prefix==p->initial_candidate_prefix
        &&actual==actual_gold(&p->initial_scene_previous)
        &&unlocalized_gold_floor(scene)==p->initial_candidate_unlocalized
        &&same_gold(&p->initial_scene_previous,scene)
        &&mask==p->initial_candidate_mask;
    for(bit=0;same&&bit<10;++bit){
        if(((p->passage_pending|mask)&(UINT32_C(1)<<bit))
            &&memcmp(support+3*bit,p->initial_candidate_tiles+3*bit,3))same=0;
        if(!actual&&(p->passage_pending&~mask&(UINT32_C(1)<<bit))){
            passage_mouth(bit,&x,&y);
            if(tile(scene,x,y)!=NG2_TILE_DIRT&&tile(scene,x,y)!=NG2_TILE_STONE)same=0;
        }
    }
    if(same&&actual){
        same=route_choose(p,&p->initial_scene_previous,0,0,&before)
            &&route_choose(p,scene,0,0,&after)
            &&before.direction==after.direction&&before.reason==after.reason
            &&before.target_x==after.target_x&&before.target_y==after.target_y&&before.obstacle==after.obstacle;
        if(same)d=after.direction;
    }else if(same&&mask){
        for(bit=0;bit<10;++bit)if(mask&(UINT32_C(1)<<bit))break;
        passage_mouth(bit,&x,&y);
        same=route_choose_passage(p,&p->initial_scene_previous,0,0,x,y,&before)
            &&route_choose_passage(p,scene,0,0,x,y,&after)
            &&before.direction==after.direction&&before.reason==after.reason
            &&before.target_x==after.target_x&&before.target_y==after.target_y&&before.obstacle==after.obstacle;
        if(same)d=after.direction;
    }
    /* Even a no-candidate pair must be stationary before it can license a
     * restart. The fixed direction is proof-only, never an input command. */
    if(same){
        if(!d)d=NG2_LEFT;
        same=view_motion(p,&p->initial_scene_previous,scene,d,&still)
            &&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
    }
    remember_initial_candidate(p,scene,id,end,prefix);p->initial_scene_previous=*scene;
    if(!same)return 1;
    if(p->passage_unlocalized_gold&&!actual&&!mask){finish(p,end,NG2_REASON_NO_PATH);return 1;}
    p->initial_scene_reacquiring=0;p->initial_view_pending=p->initial_candidate_waiting=0;
    p->restart_baseline_valid=p->restart_pending=0;
    p->passage_pending=mask;p->passage_inspected=p->passage_unresolved=p->passage_closed=0;
    p->passage_wait_kind=0;p->passage_wait_deadline=p->passage_release_proof_id=0;
    p->restart_intent=!actual&&!mask;p->passage_active=!actual&&mask!=0;
    if(actual)p->passage_unlocalized_gold=0;
    else if(mask&&unlocalized_gold_floor(scene))p->passage_unlocalized_gold=1;
    if(p->passage_active)select_passage(p,scene);else p->passage_bit=-1;
    if(actual||mask){p->s.phase=NG2_PHASE_SYNC;p->passage_release_proof_id=id;}
    else p->s.phase=NG2_PHASE_FLOOR;
    return 1;
}
/* TEST172 (FR-172-FIRST-VIEW-LIMIT; TEST171 f668ae12, db7d6d97): the first
 * view is held picture by picture, and two of the reasons do not end by
 * themselves when every picture gives the same one: gold that stays
 * uncertain, and a still view in which a candidate of the first view is
 * missing though its mouth is no wall.  On the device the player had been
 * moved by hand before the app sent anything; both waits lasted the whole
 * sync budget, 12 s.  In every earlier received level such a reason lasted
 * 0.44 s and 1.66 s at most without another picture in between (a fade; an
 * unlit mouth that flickers, taken for an enemy then), 1,626 levels.  The tick ends the wait when one of
 * them has held every picture for the state-transition limit. */
enum { FIRST_VIEW_HOLD_UNCERTAIN=1, FIRST_VIEW_HOLD_CONTRADICTED=2 };
static void first_view_hold(NG2Controller *p,int kind,int before,uint64_t start){
    if(before!=kind)p->first_view_hold_ns172=start;
    p->first_view_hold172=kind;
}
/* Every settled passage that the picture does not show has a wall read at its mouth. */
static int first_view_closed(const NG2Controller *p,const NG2Scene *scene,uint32_t mask){
    int bit,x,y;
    for(bit=0;bit<10;++bit)if(p->passage_pending&~mask&(UINT32_C(1)<<bit)){
        passage_mouth(bit,&x,&y);
        if(tile(scene,x,y)!=NG2_TILE_DIRT&&tile(scene,x,y)!=NG2_TILE_STONE)return 0;
    }
    return 1;
}
/* The picture agrees with the one remembered before it: the same passages,
 * the same readings around every mouth in question. */
static int first_view_agrees(const NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t prefix,uint32_t mask,const unsigned char support[30]){
    int bit;
    if(!p->initial_candidate_id||id<=p->initial_candidate_id||start<p->initial_candidate_end
        ||prefix!=p->initial_candidate_prefix||mask!=p->initial_candidate_mask
        ||unlocalized_gold_floor(scene)!=p->initial_candidate_unlocalized)return 0;
    for(bit=0;bit<10;++bit)if((p->passage_pending|mask)&(UINT32_C(1)<<bit))
        if(memcmp(support+3*bit,p->initial_candidate_tiles+3*bit,3))return 0;
    return 1;
}
/* This picture agrees with the one before it on the passages in passage_pending. */
static void first_view_sure(NG2Controller *p,uint64_t start){
    if(start>p->sync_ns&&start-p->sync_ns>=UI_SETTLE_NS)p->first_view_sure177=1;
}
/* TEST177 (FR-176-FIRST-VIEW-FLICKER; TEST176 f4899f6b): nothing moved, and
 * the unlit mouth of a passage in the left wall was read FLOOR, UNKNOWN,
 * DIRT and STONE in turn.  Every other reading withdrew the reserved first
 * step and settled the view anew: three steps withdrawn, 6.4 s, and two
 * STONE readings in a row then left the level without a look into it.  Once
 * two agreeing pictures have shown the passages of the first view, the later
 * one UI_SETTLE_NS after the level's first picture (before that a level may
 * still be fading in), a picture without motion against the last one does not
 * take a passage away because its mouth is no wall in it (unreadable, or
 * covered by anything) or is read as a wall once: 1 is returned and the
 * settled passages stay; so they do when one more is seen once.  Two
 * agreeing pictures in a row that read every missing mouth as a wall (or show
 * one more passage), and one picture that reads them as a wall and
 * shows another passage, are the change they were before.  What the reserved
 * step has to prove before it is sent is its own rule and is not touched
 * here. */
static int first_view_flicker177(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint32_t mask,const unsigned char support[30]){
    NG2Motion still={0};
    if(!FIRST_VIEW_FLICKER_RULES||!p->first_view_sure177||p->initial_view_pending||p->initial_candidate_waiting
        ||!p->passage_active||!p->passage_pending||!p->have_scene||p->last_observed_prefix!=prefix
        ||(!mask&&unlocalized_gold_floor(scene)))return 0; /* neither the gold nor a passage: initial_uncertain_floor's wait */
    if(first_view_closed(p,scene,mask)&&(first_view_agrees(p,scene,id,start,prefix,mask,support)
        ||((mask&~p->passage_pending)&&(p->passage_pending&~mask))))return 0; /* or a wall here and a passage there */
    if(!view_motion(p,&p->scene,scene,NG2_LEFT,&still)||still.kind!=NG2_BLOCKED||still.dx||still.dy)return 0;
    remember_initial_candidate(p,scene,id,end,prefix);return 1;
}
static int recheck_initial_view(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix){
    unsigned char support[30];uint32_t mask;int closed,agrees,held;
    if(p->finish_requested||p->s.goods||level_inputs(p)||level_moves(p)||p->s.lead_confirmed
        ||p->s.x||p->s.y||p->s.input_state>1
        ||p->observe_now<start||p->observe_now-start>FRESH
        ||(!p->initial_view_pending&&!p->initial_candidate_waiting&&!p->passage_active&&!p->restart_intent))return 0;
    /* Any picture judged here ends the hold unless it is held for the same reason. */
    held=p->first_view_hold172;p->first_view_hold172=0;
    if(p->initial_scene_reacquiring)return recheck_initial_scene(p,scene,id,start,end,prefix);
    if(actual_gold(scene)){
        p->initial_view_pending=p->initial_candidate_waiting=0;return 0;
    }
    if(initial_uncertain_floor(p,scene)){
        /* A fade can make gold classification uncertain after the first
         * FLOOR. Freeze authority, not its original finite clock budget. */
        not_sent(p,end,NG2_REASON_SCREEN);clear_slots(p);
        p->initial_candidate_waiting=1;p->initial_candidate_id=0;
        p->passage_wait_kind=0;p->passage_release_proof_id=0;
        first_view_hold(p,FIRST_VIEW_HOLD_UNCERTAIN,held,start);
        return 1;
    }
    if(!passage_floor(scene))return 0;
    mask=ng2_passage_candidates(scene);initial_candidate_support(scene,support);
    if(!p->initial_view_pending&&!p->initial_candidate_waiting&&mask==p->passage_pending){
        if(p->passage_active){
            if(first_view_agrees(p,scene,id,start,prefix,mask,support))first_view_sure(p,start);
            /* so that a reading before this one is not in a row with a later one */
            remember_initial_candidate(p,scene,id,end,prefix);
        }
        return 0;
    }
    if(first_view_flicker177(p,scene,id,start,end,prefix,mask,support))return 0;
    if(mask&&!p->s.walk_started_ns){
        p->s.walk_started_ns=end;
        if(!p->initial_view_end)p->sync_ns=end;
    }
    if(mask!=p->passage_pending||p->initial_candidate_waiting){
        not_sent(p,end,NG2_REASON_SCREEN);clear_slots(p);p->initial_candidate_waiting=1;p->first_view_sure177=0;
    }
    if(p->initial_view_pending&&(id<=p->initial_view_id||start<p->initial_view_end
        ||start<p->initial_view_start||start-p->initial_view_start<UI_SETTLE_NS)){
        return 1;
    }
    closed=first_view_closed(p,scene,mask);agrees=first_view_agrees(p,scene,id,start,prefix,mask,support);
    if(!agrees||!closed){
        if(agrees)first_view_hold(p,FIRST_VIEW_HOLD_CONTRADICTED,held,start);
        remember_initial_candidate(p,scene,id,end,prefix);return 1;
    }
    p->initial_view_pending=0;
    if(p->initial_candidate_waiting){
        if(p->passage_unlocalized_gold&&!mask){finish(p,end,NG2_REASON_NO_PATH);return 1;}
        p->initial_candidate_waiting=0;p->restart_baseline_valid=p->restart_pending=0;
        p->passage_pending=mask;p->passage_inspected=p->passage_unresolved=p->passage_closed=0;
        p->passage_wait_kind=0;p->passage_wait_deadline=p->passage_release_proof_id=0;
        p->restart_intent=!mask;p->passage_active=mask!=0;
        if(mask&&unlocalized_gold_floor(scene))p->passage_unlocalized_gold=1;
        if(mask){
            select_passage(p,scene);
            if(!p->s.walk_started_ns)p->s.walk_started_ns=p->initial_view_end?p->initial_view_end:end;
            p->s.phase=NG2_PHASE_SYNC;
            p->passage_release_proof_id=id;first_view_sure(p,start);
        }else {p->passage_bit=-1;p->s.phase=NG2_PHASE_FLOOR;}
    }
    remember_initial_candidate(p,scene,id,end,prefix);return 1;
}
static int scene_change(const NG2Scene *before,const NG2Scene *after,int *tiles,int *protected_cells){
    int i,mask=(before->state!=after->state?1:0)|(before->goods!=after->goods?2:0);
    *tiles=0;*protected_cells=0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        *tiles+=before->tiles[i]!=after->tiles[i];
        *protected_cells+=before->protected_cells[i]!=after->protected_cells[i];
    }
    return mask|(*tiles?4:0)|(*protected_cells?8:0);
}
static int can_replan(NG2Controller *p,const NG2Scene *scene){
    NG2Decision choice;NG2Motion motion;uint64_t aligned;
    int direction=p->command.direction;
    if(p->s.input_state!=1||p->replan_pending||p->finish_requested||p->replan_count>=2
        ||level_inputs(p)||level_moves(p)||p->s.lead_confirmed||!p->initial_ticket_valid
        ||p->command.kind!=NG2_ACTION_MOVE||direction<1||direction>4
        ||!safe_step(p,&p->before,direction)||!safe_step(p,scene,direction)
        ||!same_gold(&p->before,scene)||!ng2_beat_model_valid(&p->model)
        ||!corrected(p,p->initial_ticket.target_ns,p->initial_period,&aligned)
        ||!choose_step(p,scene,&choice)
        ||choice.direction!=direction
        ||!view_motion(p,&p->before,scene,direction,&motion)||motion.kind!=NG2_BLOCKED
        ||motion.dx||motion.dy)return 0;
    return 1;
}
/* TEST152 (received 9a0bbc99): the passage approach (reason 10) follows a
 * remote target as the vantage rule (reason 8) does (TEST072,
 * same_continuous_action; TEST151, same_press). Enemies moved the planner's
 * target from (-1,-1) to (-2,-1) while the step stayed one press UP onto
 * observed FLOOR, and the unsent press was stopped as a changed screen. Two
 * passage decisions are the same press when the direction is the same and
 * both step onto FLOOR; the target may move. The step's own safety is still
 * checked on every frame (safe_step, protection, gold, goods, motion). */
static int same_passage_press(const NG2Decision *a,const NG2Decision *b){
    return a->direction==b->direction&&a->reason==10&&b->reason==10
        &&a->obstacle==NG2_TILE_FLOOR&&b->obstacle==NG2_TILE_FLOOR;
}
static int same_choice(const NG2Decision *a,const NG2Decision *b){
    return a->direction==b->direction&&a->reason==b->reason&&a->target_x==b->target_x
        &&a->target_y==b->target_y&&a->obstacle==b->obstacle;
}
static int same_step(const NG2Decision *a,const NG2Decision *b){
    return same_choice(a,b)||same_passage_press(a,b);
}
/* Waiting for new terrain is separate from any sent input. The fixed local
 * candidate and the original budgets survive; no old ticket is resurrected. */
enum { PASSAGE_WAIT_GOAL=1,PASSAGE_WAIT_BLOCKED=2,PASSAGE_WAIT_GOLD=3,PASSAGE_WAIT_ROUTE=4 };
static void post_move_recover(NG2Controller *p,uint64_t now,int reason);
static int recover_unsent_continuous_scene(NG2Controller *p,uint64_t now,
    const NG2Scene *scene,uint64_t start,uint64_t end,uint64_t prefix);
static int irregular_blocked(NG2Controller *,const NG2Scene *,uint64_t,uint64_t,uint64_t,const NG2Motion *);
static int irregular_observe(NG2Controller *,const NG2Scene *,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
static int irregular_tick(NG2Controller *,uint64_t,NG2Command *);
static int irregular_begin(NG2Controller *,uint64_t,uint64_t,int,int,int);
static void irregular_hold(NG2Controller *,uint64_t,int);
static void irregular_clear_first(NG2Controller *);
static int reserve(NG2Controller *,uint64_t,int,int,uint64_t,NG2Command *);
static int partial_wait162(NG2Controller *,const NG2Scene *,uint64_t,int);
static const NG2ControllerEvent *passage_move_ack(const NG2Controller *p){
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    if(!p->passage_active||p->passage_bit<0||p->passage_bit>=10
        ||!(p->passage_pending&(1u<<p->passage_bit))||p->finish_requested||p->s.goods
        ||p->command.kind!=NG2_ACTION_MOVE||p->command.direction<1||p->command.direction>4
        ||p->command_choice.reason!=10||p->command_choice.obstacle!=NG2_TILE_FLOOR
        ||!passage_floor(&p->before)||!p->command.id||p->s.last_completed_id!=p->command.id
        ||!e||e->command.id!=p->command.id||e->outcome!=2||!e->begin_ns
        ||e->end_ns<e->begin_ns||e->end_ns!=p->ack_ns
        ||p->motion_wait.command_id!=p->command.id
        ||p->motion_wait.source_capture_id!=p->command.source_capture_id)return NULL;
    return e;
}
static int passage_ack_visual(const NG2Controller *p,const NG2Scene *scene,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    return p->s.input_state==3&&p->s.current_command_id==p->command.id
        &&p->motion_wait.active&&!p->passage_wait_kind&&passage_move_ack(p)
        &&prefix==p->s.last_completed_id&&start>=p->ack_ns&&end>=start&&now>=end
        &&now<=p->motion_wait.deadline_ns&&uncertain_passage_floor(scene);
}
/* A ROUTE wait whose immutable anchor is the actual unit's uncertain view is
 * distinct from ordinary route waits, whose anchors already qualify input.
 * The ACK event and original visual bound remain its only parent authority. */
static int passage_moved_uncertain_wait(const NG2Controller *p){
    const NG2ControllerEvent *e=passage_move_ack(p);int d=p->command.direction;
    return p->passage_wait_kind==PASSAGE_WAIT_ROUTE&&!p->s.input_state
        &&!p->s.current_command_id&&!p->motion_wait.active
        &&uncertain_passage_floor(&p->passage_anchor)&&e&&e->motion==NG2_MOVED
        &&e->dx==dx[d]&&e->dy==dy[d]&&e->observed_capture_id==p->passage_anchor_id
        &&p->motion_wait.last_capture_id==p->passage_anchor_id
        &&p->motion_wait.last_motion==NG2_MOVED
        &&p->passage_anchor_start>=e->end_ns&&p->passage_wait_horizon
        &&p->passage_wait_horizon<=p->motion_wait.deadline_ns;
}
static int quiet_passage_observation(const NG2Controller *p,const NG2Scene *scene,uint64_t now){
    NG2Decision a,b;NG2Motion still;int i,d=p->command.direction;
    if(!p->passage_active||p->passage_wait_kind||p->s.input_state!=1
        ||p->command.kind!=NG2_ACTION_MOVE||p->finish_requested||p->s.goods
        ||d<1||d>4||now>p->command.deadline_ns
        ||!safe_step(p,&p->before,d)||!safe_step(p,scene,d)
        ||memcmp(p->before.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
        ||!choose_step(p,&p->before,&a)||!choose_step(p,scene,&b)
        ||!same_step(&a,&p->command_choice)||!same_step(&a,&b))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=p->before.tiles[i],latest=scene->tiles[i];
        if(old==latest)continue;
        if(old==NG2_TILE_GOLD||latest==NG2_TILE_GOLD||old==NG2_TILE_ITEM||latest==NG2_TILE_ITEM
            ||old==NG2_TILE_DOOR||latest==NG2_TILE_DOOR)return 0;
    }
    /* TEST157: before any input a DIRT->FLOOR destination is a reading of
     * the same press, not a dig (TEST151 quiet_gate_scene); safe_step
     * already holds the step on both frames. */
    return view_motion(p,&p->before,scene,d,&still)&&!still.dx&&!still.dy
        &&(still.kind==NG2_BLOCKED||still.kind==NG2_TERRAIN_OPENED);
}
static int passage_source_world(const NG2Controller *p,uint64_t now){
    const NG2PassageSource *s=&p->passage_source;const NG2Command *t=&s->ticket;
    uint64_t aligned;
    return s->active&&p->passage_active&&!p->passage_wait_kind
        &&!p->stationary_wait_active&&!p->finish_requested&&!p->s.terminal&&!p->s.goods
        &&p->s.phase==NG2_PHASE_WALK&&p->s.lead_confirmed&&p->s.moves>0
        &&p->s.x==s->x&&p->s.y==s->y&&p->s.inputs==s->inputs&&p->s.moves==s->moves
        &&p->s.last_completed_id==s->prefix&&p->last_observed_prefix==s->prefix
        &&p->passage_bit==s->bit&&p->passage_pending==s->pending
        &&p->passage_inspected==s->inspected&&p->passage_unresolved==s->unresolved
        &&p->passage_closed==s->closed&&p->passage_unlocalized_gold==s->unlocalized
        &&!memcmp(p->visits,s->visits,sizeof(s->visits))
        &&!memcmp(&p->entrance,&s->entrance,sizeof(s->entrance))
        &&p->command.kind==NG2_ACTION_MOVE&&p->command.direction==t->direction
        &&p->command.ordinal==t->ordinal&&p->command.target_ns==t->target_ns
        &&p->command.not_before_ns==t->not_before_ns&&p->command.deadline_ns==t->deadline_ns
        &&p->command_period==s->period&&p->schedule_deadline==s->schedule
        &&p->motion_wait.deadline_ns==s->visual&&p->command_sync_deadline==s->sync
        &&now>=t->source_start_ns&&now-t->source_start_ns<=FRESH
        &&now>=t->phase_sample_ns&&now-t->phase_sample_ns<=FRESH
        &&now<=t->deadline_ns&&now<=s->schedule&&now<=s->visual
        &&(!s->sync||now<s->sync)&&ng2_beat_model_valid(&p->model)&&!p->beat_failed
        &&now>=p->model.last_ns&&now-p->model.last_ns<=FRESH
        &&corrected(p,t->target_ns,s->period,&aligned);
}
static int passage_source_proof(NG2Controller *p,const NG2Scene *scene,uint64_t now){
    const NG2PassageSource *s=&p->passage_source;NG2Decision original,latest;NG2Motion zero;
    int i,d=s->ticket.direction;
    if(!passage_source_world(p,now)||d<1||d>4
        ||!clear_gold_floor(&s->anchor)||!clear_gold_floor(scene)
        ||!safe_step(p,&s->anchor,d)||!safe_step(p,scene,d)
        ||memcmp(s->anchor.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
        ||!choose_step(p,&s->anchor,&original)||!same_step(&original,&s->choice)
        ||!same_step(&original,&p->command_choice)||!choose_step(p,scene,&latest)
        ||!same_step(&original,&latest))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(s->anchor.protected_cells[i]||s->anchor.tiles[i]==NG2_TILE_GOLD||scene->tiles[i]==NG2_TILE_GOLD
            ||s->anchor.tiles[i]==NG2_TILE_DOOR||scene->tiles[i]==NG2_TILE_DOOR
            ||s->anchor.tiles[i]==NG2_TILE_ITEM||scene->tiles[i]==NG2_TILE_ITEM)return 0;
    return view_motion(p,&s->anchor,scene,d,&zero)&&!zero.dx&&!zero.dy
        &&(zero.kind==NG2_BLOCKED||zero.kind==NG2_TERRAIN_OPENED);   /* TEST157, as above */
}
static void create_passage_source(NG2Controller *p){
    NG2PassageSource *s=&p->passage_source;
    memset(s,0,sizeof(*s));
    if(!p->passage_active||p->passage_wait_kind||p->stationary_wait_active
        ||!p->s.lead_confirmed||!p->s.moves||p->command.kind!=NG2_ACTION_MOVE
        ||p->command_choice.reason!=10||p->command_choice.obstacle!=NG2_TILE_FLOOR
        ||!clear_gold_floor(&p->scene)||p->passage_unlocalized_gold)return;
    s->active=1;s->anchor=p->scene;s->ticket=p->command;s->choice=p->command_choice;
    s->prefix=p->s.last_completed_id;s->period=p->command_period;
    s->schedule=p->schedule_deadline;s->visual=p->motion_wait.deadline_ns;s->sync=p->command_sync_deadline;
    s->x=p->s.x;s->y=p->s.y;s->inputs=p->s.inputs;s->moves=p->s.moves;
    s->bit=p->passage_bit;s->pending=p->passage_pending;s->inspected=p->passage_inspected;
    s->unresolved=p->passage_unresolved;s->closed=p->passage_closed;s->unlocalized=p->passage_unlocalized_gold;
    s->entrance=p->entrance;memcpy(s->visits,p->visits,sizeof(s->visits));
}
static int passage_source_refinable(NG2Controller *p,const NG2Scene *scene,uint64_t now){
    const NG2PassageSource *s=&p->passage_source;const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    int i,changed=0,d=p->command.direction;
    if(!s->active||s->refreshed||p->s.input_state!=1||p->s.current_command_id!=p->command.id
        ||!e||e->command.id!=p->command.id||e->begin_ns||e->outcome
        ||p->replan_pending||p->continuous_pending||p->continuous_chain_count>=2||p->continuous_count>=8
        ||!passage_source_proof(p,scene,now))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(s->anchor.tiles[i]!=scene->tiles[i]){
        int x=i%23-11,y=i/23-5;
        if(s->anchor.tiles[i]!=NG2_TILE_DIRT||scene->tiles[i]!=NG2_TILE_STONE
            ||(abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))return 0;
        ++changed;
    }
    return changed>0;
}
static void begin_passage_wait(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now,int kind){
    uint64_t horizon,old_sync=p->command_sync_deadline;
    /* A first gold observation can revoke an unstarted no-gold PAUSE before
     * any walking episode exists. Establish its epoch once, never restart it. */
    if(!p->s.walk_started_ns){p->s.walk_started_ns=end;p->sync_ns=end;}
    horizon=sync_deadline(p);
    if(p->s.input_state==1)not_sent(p,end,NG2_REASON_SCREEN);
    if(p->s.lead_confirmed)post_move_recover(p,now,NG2_RECOVERY_VISUAL_SCHEDULE);
    else {clear_slots(p);p->s.phase=NG2_PHASE_SYNC;}
    if(old_sync)horizon=minimum(horizon,old_sync);
    horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);
    horizon=minimum(horizon,session_bound(p));
    p->passage_wait_kind=kind;p->passage_wait_horizon=horizon;p->passage_initial_reanchor=0;
    p->passage_wait_deadline=ng2_beat_model_valid(&p->model)?minimum(now+2*p->model.period_ns,horizon):0;
    p->passage_anchor=*scene;p->passage_anchor_id=id;
    p->passage_anchor_start=start;p->passage_anchor_end=end;
    diagnostic_comparison(p,0,NG2_REVALIDATE_NONE,NULL);
    p->proof_deadline=0;p->proof_reacquire=0;p->proof_capture_id=id;p->motion_wait.active=0;
}
static int begin_uncertain_moved_passage_wait(NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end,uint64_t now){
    const NG2ControllerEvent *e=passage_move_ack(p);size_t samples=p->sample_count;
    uint64_t parent=p->motion_wait.deadline_ns;int d=p->command.direction;
    if(!e||p->s.input_state||p->s.current_command_id||!p->s.lead_confirmed
        ||p->latest_verified_ns!=now||!uncertain_passage_floor(scene)
        ||e->motion!=NG2_MOVED||e->dx!=dx[d]||e->dy!=dy[d]||e->observed_capture_id!=id
        ||p->motion_wait.last_capture_id!=id||p->motion_wait.last_motion!=NG2_MOVED
        ||start<e->end_ns||now>=parent)return 0;
    begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_ROUTE);
    p->passage_wait_horizon=minimum(p->passage_wait_horizon,parent);
    p->passage_wait_deadline=p->passage_wait_deadline?
        minimum(p->passage_wait_deadline,p->passage_wait_horizon):p->passage_wait_horizon;
    /* Keep only same-level, previously admitted HUD observations as data.
     * A fresh positive route must supply a new normal fit before a new slot. */
    clear_slots(p);clear_model(p);p->sample_count=samples;
    p->proof_capture_id=p->proof_deadline=p->passage_release_proof_id=0;
    p->proof_reacquire=0;p->s.phase=NG2_PHASE_SYNC;
    return 1;
}
/* A refined source still cannot authorize a different route. Retire only an
 * unstarted ticket into the existing bounded data wait; a later independent
 * pair and normal recovery slot must authorize a new physical beat. */
static int begin_refined_passage_route_wait(NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    const NG2ControllerEvent *e=event(p);NG2Decision before,latest;NG2Motion zero;
    int i,changed=0,d=p->command.direction;
    if(!p->passage_source.active||!p->passage_source.refreshed
        ||p->s.input_state!=1||p->s.current_command_id!=p->command.id
        ||!e||memcmp(&e->command,&p->command,sizeof(p->command))||e->begin_ns||e->outcome
        ||p->replan_pending||p->continuous_pending||p->entry.active||p->lower.active||p->upper.active
        ||p->cycle_partial_credit||p->cycle_full_framing||p->gate_refresh_state
        ||p->terrain_refresh_active||p->observation_refresh_active
        ||d<1||d>4||p->command_choice.reason!=10||p->command_choice.obstacle!=NG2_TILE_FLOOR
        ||!passage_source_world(p,now)||!p->have_scene
        ||p->s.last_capture_id!=p->command.source_capture_id
        ||p->s.last_capture_start_ns!=p->command.source_start_ns
        ||memcmp(&p->before,&p->scene,sizeof(p->before))
        ||id<=p->s.last_capture_id||start<p->s.last_capture_end_ns||end<=start||now<end
        ||prefix!=p->s.last_completed_id||now-start>FRESH
        ||!clear_gold_floor(&p->before)||!clear_gold_floor(scene)
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(&p->before,dx[d],dy[d])!=NG2_TILE_FLOOR||tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||!choose_step(p,&p->before,&before)||!same_choice(&before,&p->command_choice)
        ||!choose_step(p,scene,&latest)||latest.direction==d
        ||latest.reason!=10||latest.obstacle!=NG2_TILE_FLOOR
        ||!safe_step(p,scene,latest.direction)
        ||tile(&p->before,dx[latest.direction],dy[latest.direction])!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int a=p->before.tiles[i],b=scene->tiles[i];
        if(p->before.protected_cells[i]||scene->protected_cells[i]
            ||a==NG2_TILE_GOLD||b==NG2_TILE_GOLD||a==NG2_TILE_ITEM||b==NG2_TILE_ITEM
            ||a==NG2_TILE_DOOR||b==NG2_TILE_DOOR)return 0;
        if(a!=b){if(a!=NG2_TILE_DIRT||b!=NG2_TILE_FLOOR)return 0;++changed;}
    }
    if(!changed||!view_motion(p,&p->before,scene,d,&zero)
        ||zero.kind!=NG2_BLOCKED||zero.dx||zero.dy)return 0;
    begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_ROUTE);
    return 1;
}
static int refined_data_world124(const NG2Controller *p){
    const NG2RefinedPassageData124 *s=&p->refined_data124;
    return s->used&&s->stage&&s->owner==p->s.started_ns&&s->level==p->cycle.level_id
        &&p->restart_yield.s.enabled&&p->irregular.enabled&&!p->finish_requested&&!p->s.terminal&&!p->s.goods
        &&p->s.x==s->x&&p->s.y==s->y&&p->s.inputs==s->inputs&&p->s.moves==s->moves
        &&p->s.restarts==s->restarts&&p->s.last_completed_id==s->prefix&&p->last_observed_prefix==s->prefix
        &&p->passage_active==!(s->gold&&s->stage>=2)&&p->passage_bit==s->bit&&p->passage_pending==s->pending
        &&p->passage_inspected==s->inspected&&p->passage_unresolved==s->unresolved
        &&p->passage_closed==s->closed&&p->passage_unlocalized_gold==s->unlocalized
        &&!memcmp(p->visits,s->visits,sizeof(s->visits))
        &&!memcmp(&p->entrance,&s->entrance,sizeof(s->entrance));
}
static int refined_data_scene124(const NG2Controller *p,const NG2Scene *scene){
    const NG2RefinedPassageData124 *s=&p->refined_data124;NG2Decision latest;NG2Motion zero;int i;
    if(s->gold){
        int d=s->choice.direction;
        if(!refined_data_world124(p)||d<1||d>4||!actual_gold(scene)||!actual_gold(&p->passage_anchor)
            ||scene->goods!=NG2_GOODS_UNKNOWN||tile(scene,0,0)!=NG2_TILE_FLOOR
            ||!same_gold(&p->passage_anchor,scene)
            ||memcmp(p->passage_anchor.tiles,scene->tiles,NG2_TILE_COUNT)
            ||memcmp(p->passage_anchor.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
            ||!route_choose(p,scene,p->s.x,p->s.y,&latest)
            ||!same_choice(&latest,&s->choice)
            ||(latest.obstacle!=NG2_TILE_FLOOR&&latest.obstacle!=NG2_TILE_DOOR&&latest.obstacle!=NG2_TILE_DIRT)
            ||tile(scene,dx[d],dy[d])!=latest.obstacle)return 0;
        for(i=0;i<NG2_TILE_COUNT;++i)if(scene->protected_cells[i]||scene->tiles[i]==NG2_TILE_ITEM)return 0;
        return view_motion(p,&p->passage_anchor,scene,d,&zero)&&zero.kind==NG2_BLOCKED&&!zero.dx&&!zero.dy;
    }
    if(!refined_data_world124(p)||!clear_gold_floor(scene)||!clear_gold_floor(&p->passage_anchor)
        ||!safe_step(p,scene,s->choice.direction)||!choose_step(p,scene,&latest)
        ||!same_choice(&latest,&s->choice))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(scene->protected_cells[i]||p->passage_anchor.protected_cells[i]
            ||scene->tiles[i]==NG2_TILE_GOLD||p->passage_anchor.tiles[i]==NG2_TILE_GOLD
            ||scene->tiles[i]==NG2_TILE_ITEM||p->passage_anchor.tiles[i]==NG2_TILE_ITEM
            ||scene->tiles[i]==NG2_TILE_DOOR||p->passage_anchor.tiles[i]==NG2_TILE_DOOR)return 0;
    return view_motion(p,&p->passage_anchor,scene,s->choice.direction,&zero)
        &&zero.kind==NG2_BLOCKED&&!zero.dx&&!zero.dy;
}
/* This witness never repairs original-anchor UNKNOWN or issues another
 * same-beat ID. Retire only this current safe route into independent DATA. */
static int begin_refined_passage_data124(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2RefinedPassageData124 *s=&p->refined_data124;const NG2PassageSource *old=&p->passage_source;
    const NG2ControllerEvent *e=event(p);NG2Decision before,latest;NG2Motion zero;
    uint64_t parent,wait;size_t samples=p->sample_count;int i,d=p->command.direction,floors=0,stones=0;
    if(s->used||!p->restart_yield.s.enabled||!p->irregular.enabled||!old->active||!old->refreshed
        ||p->s.input_state!=1||p->s.current_command_id!=p->command.id
        ||!e||memcmp(&e->command,&p->command,sizeof(p->command))||e->begin_ns||e->outcome
        ||p->replan_pending||p->continuous_pending||p->entry.active||p->lower.active||p->upper.active
        ||p->cycle_partial_credit||p->cycle_full_framing||p->gate_refresh_state||p->stationary_wait_active
        ||p->terrain_refresh_active||p->observation_refresh_active||p->passage_wait_kind
        ||d<1||d>4||p->command_choice.reason!=10||p->command_choice.obstacle!=NG2_TILE_FLOOR
        ||!passage_source_world(p,now)||!p->have_scene||p->s.last_capture_id!=p->command.source_capture_id
        ||p->s.last_capture_start_ns!=p->command.source_start_ns||memcmp(&p->before,&p->scene,sizeof(p->before))
        ||id<=p->s.last_capture_id||start<p->s.last_capture_end_ns||end<=start||now<end
        ||prefix!=p->s.last_completed_id||now-start>FRESH||p->continuous_chain_count>2||p->continuous_count>8
        ||!clear_gold_floor(&p->before)||!clear_gold_floor(scene)||!clear_gold_floor(&old->anchor)
        ||!safe_step(p,&p->before,d)||!safe_step(p,scene,d)
        ||!choose_step(p,&p->before,&before)||!same_choice(&before,&p->command_choice)
        ||!choose_step(p,scene,&latest)||!same_choice(&before,&latest))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int a=p->before.tiles[i],b=scene->tiles[i],original=old->anchor.tiles[i],x=i%23-11,y=i/23-5;
        if(p->before.protected_cells[i]||scene->protected_cells[i]||old->anchor.protected_cells[i]
            ||a==NG2_TILE_GOLD||b==NG2_TILE_GOLD||original==NG2_TILE_GOLD
            ||a==NG2_TILE_ITEM||b==NG2_TILE_ITEM||original==NG2_TILE_ITEM
            ||a==NG2_TILE_DOOR||b==NG2_TILE_DOOR||original==NG2_TILE_DOOR)return 0;
        if(a==b)continue;
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||a!=NG2_TILE_DIRT||(b!=NG2_TILE_STONE&&b!=NG2_TILE_FLOOR))return 0;
        floors+=b==NG2_TILE_FLOOR;stones+=b==NG2_TILE_STONE;
    }
    /* TEST141: a label-equal pair (lighting drift only) may also retire.
     * Any material change still needs both remote DIRT->FLOOR and ->STONE. */
    if(((floors||stones)&&(!floors||!stones))||!view_motion(p,&p->before,scene,d,&zero)
        ||zero.kind!=NG2_BLOCKED||zero.dx||zero.dy
        ||!old->period||old->period>=(NS_LIMIT-old->ticket.source_start_ns)/2)return 0;
    parent=minimum(old->visual,sync_deadline(p));
    if(old->sync)parent=minimum(parent,old->sync);
    wait=minimum(old->ticket.source_start_ns+2*old->period,parent);
    if(now>=parent||now>=wait||now>old->schedule)return 0;
    s->used=1;s->stage=1;s->owner=p->s.started_ns;s->level=p->cycle.level_id;
    s->x=p->s.x;s->y=p->s.y;s->inputs=p->s.inputs;s->moves=p->s.moves;s->restarts=p->s.restarts;
    s->bit=p->passage_bit;s->pending=p->passage_pending;s->inspected=p->passage_inspected;
    s->unresolved=p->passage_unresolved;s->closed=p->passage_closed;s->unlocalized=p->passage_unlocalized_gold;
    s->prefix=prefix;s->P=parent;s->W=wait;s->schedule=old->schedule;s->period=old->period;
    s->retired=p->command;s->choice=latest;s->entrance=p->entrance;memcpy(s->visits,p->visits,sizeof(s->visits));
    begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_ROUTE);
    p->passage_wait_horizon=parent;p->passage_wait_deadline=wait;
    /* Past samples are immutable observations admitted at their own stable
     * prefixes. Revoke the old model, not that same-owner/level raw data. */
    clear_slots(p);clear_model(p);p->sample_count=samples;
    p->passage_source.active=p->passage_source.refreshed=0;
    p->proof_capture_id=p->proof_deadline=p->passage_release_proof_id=0;p->proof_reacquire=0;
    return 1;
}
/* Observing actual GOLD retires CLEAR qualification, not the fixed budget.
 * The ordinary shop Decision and a new independent GOLD pair own its action. */
static int refined_data_gold124(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2RefinedPassageData124 *s=&p->refined_data124;NG2Decision latest;size_t samples=p->sample_count;int i;
    if(s->gold||s->stage<1||s->stage>2||p->s.input_state||p->s.current_command_id
        ||!refined_data_world124(p)||!actual_gold(scene)||scene->goods!=NG2_GOODS_UNKNOWN
        ||prefix!=s->prefix||now<end||end<=start||now-start>FRESH
        ||id<=p->passage_anchor_id||start<p->passage_anchor_end||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||!route_choose(p,scene,p->s.x,p->s.y,&latest)
        ||latest.direction<1||latest.direction>4
        ||(latest.obstacle!=NG2_TILE_FLOOR&&latest.obstacle!=NG2_TILE_DOOR&&latest.obstacle!=NG2_TILE_DIRT)
        ||tile(scene,dx[latest.direction],dy[latest.direction])!=latest.obstacle)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(scene->protected_cells[i]||scene->tiles[i]==NG2_TILE_ITEM)return 0;
    s->gold=1;s->stage=1;s->choice=latest;s->first_id=s->first_end=s->proof=s->retired_at=0;
    p->passage_wait_kind=PASSAGE_WAIT_GOLD;p->passage_anchor=*scene;
    p->passage_anchor_id=id;p->passage_anchor_start=start;p->passage_anchor_end=end;
    clear_slots(p);clear_model(p);p->sample_count=samples;
    p->proof_capture_id=p->proof_deadline=p->passage_release_proof_id=0;p->proof_reacquire=0;
    p->s.phase=NG2_PHASE_SYNC;return 1;
}
static void update_refined_passage_data124(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2RefinedPassageData124 *s=&p->refined_data124;
    if(!s->stage||s->stage>=3||p->finish_requested)return;
    if(now>=s->P||now>=s->W||now>s->schedule){finish(p,now,NG2_REASON_LATE);return;}
    if(!s->gold&&actual_gold(scene)){
        if(!refined_data_gold124(p,scene,id,start,end,prefix,now))finish(p,now,NG2_REASON_SCREEN);
        return;
    }
    if(id==p->passage_anchor_id)return;
    if(!s->retired_at)return; /* First actual tick fences C-return before A/B acquisition. */
    if(p->s.input_state||p->s.current_command_id||!refined_data_world124(p)
        ||prefix!=s->prefix||id<=p->passage_anchor_id||start<s->retired_at||end<=start||now<end
        ||now-start>FRESH){finish(p,now,NG2_REASON_SCREEN);return;}
    if(!refined_data_scene124(p,scene))return;
    if(s->first_id&&(id<=s->first_id||start<s->first_end))return;
    add_sample(p,scene,id,start,end);
    if(p->finish_requested)return;
    if(!s->first_id){s->first_id=id;s->first_end=end;return;}
    if(!ng2_beat_model_valid(&p->model)||p->model_capture_id<id)return;
    s->stage=2;s->proof=id;p->proof_capture_id=id;p->passage_release_proof_id=id;
    if(s->gold)p->passage_active=0;
    p->passage_wait_kind=0;p->proof_deadline=s->P;p->proof_reacquire=1;p->s.phase=NG2_PHASE_SYNC;
}
static int refined_data_ready124(const NG2Controller *p,uint64_t now,int issued){
    const NG2RefinedPassageData124 *s=&p->refined_data124;
    return s->stage==(issued?3:2)&&now<s->P&&now<=s->schedule&&s->proof
        &&p->s.last_capture_id>=s->proof&&p->model_capture_id>=s->proof
        &&ng2_beat_model_valid(&p->model)&&!p->beat_failed&&refined_data_scene124(p,&p->scene)
        &&(!issued||(p->command.id==s->new_id&&p->command.kind==NG2_ACTION_MOVE
            &&p->command.target_ns>s->retired.target_ns&&p->command.deadline_ns<=s->schedule
            &&p->schedule_deadline<=s->schedule&&p->motion_wait.deadline_ns<=s->P
            &&same_choice(&p->command_choice,&s->choice)));
}
/* An initial fade is not a stationary source. Retire only its old route/slot
 * authority, then keep a data anchor until two current views independently
 * agree. No clock, input count, displacement or beat-model evidence is reset. */
static int initial_gold_data_scene(const NG2Scene *scene){
    int i;
    if(!actual_gold(scene)||scene->goods!=NG2_GOODS_UNKNOWN||tile(scene,0,0)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(scene->protected_cells[i]||scene->tiles[i]==NG2_TILE_ITEM)return 0;
    return 1;
}
static int reanchor_initial_gold(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now,int can_start){
    if(p->passage_initial_reanchor<0||(!p->passage_initial_reanchor&&!can_start)
        ||!initial_recoverable(p)||p->s.input_state||p->s.current_command_id||p->s.x||p->s.y
        ||p->entrance.valid||!p->passage_active||p->passage_wait_kind!=PASSAGE_WAIT_GOLD
        ||p->restart_pending||p->restart_intent||p->initial_view_pending||p->initial_candidate_waiting
        ||p->initial_scene_reacquiring||(!p->passage_initial_reanchor&&p->replan_count>=2)
        ||!p->passage_wait_deadline||now>=p->passage_wait_deadline||now>=p->passage_wait_horizon
        ||now>=sync_deadline(p)||id<=p->passage_anchor_id||start<p->passage_anchor_end
        ||now<end||now<start||now-start>FRESH
        ||!initial_gold_data_scene(&p->passage_anchor)||!initial_gold_data_scene(scene))return 0;
    if(!p->passage_initial_reanchor){
        if(p->recovery.mode!=NG2_RECOVERY_INITIAL){
            ++p->recovery.episode_id;++p->recovery.initial_reacquisitions;
            p->recovery.mode=NG2_RECOVERY_INITIAL;
        }
        /* Preserve the discarded fade source as a recovery reference. */
        recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,now,p->passage_anchor_id);
        ++p->replan_count;p->passage_initial_reanchor=1;
        clear_slots(p);memset(&p->command,0,sizeof(p->command));
        p->proof_capture_id=p->proof_deadline=p->passage_release_proof_id=0;
        p->passage_pending=p->passage_inspected=p->passage_unresolved=p->passage_closed=0;p->mouth_pressed162=0;p->mouth_press162=0;
        p->passage_bit=-1;p->initial_candidate_id=0;p->initial_candidate_mask=0;
        p->s.phase=NG2_PHASE_SYNC;
    }
    p->passage_anchor=*scene;p->passage_anchor_id=id;
    p->passage_anchor_start=start;p->passage_anchor_end=end;
    return 1;
}
/* A closed mouth is a local route rejection, not an inspection beyond it.
 * Only a verified arrival at the fixed world's inboard neighbour may use two
 * independent, strictly stationary views of the same observed wall. */
static int closed_passage_mouth(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->passage_anchor;NG2Decision choice;
    int mx,my,d,x,y,wall,i,arrival=0;
    size_t j;
    if(!p->passage_active||p->passage_bit<0||p->passage_bit>=10
        ||p->passage_wait_kind!=PASSAGE_WAIT_BLOCKED||p->s.input_state
        ||p->finish_requested||p->s.goods||!p->s.lead_confirmed||!level_moves(p)
        ||!clear_gold_floor(a)||!clear_gold_floor(scene)
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR)return 0;
    passage_mouth(p->passage_bit,&mx,&my);d=p->passage_bit<5?NG2_UP:NG2_LEFT;
    if(p->s.x!=mx-dx[d]||p->s.y!=my-dy[d])return 0;
    for(j=p->event_count;j>0;--j){
        const NG2ControllerEvent *e=&p->events[j-1];
        if(e->command.id==p->s.last_completed_id){
            arrival=e->command.kind==NG2_ACTION_MOVE&&e->outcome==2&&e->begin_ns
                &&e->motion==NG2_MOVED&&e->command.direction>=1&&e->command.direction<=4
                &&e->dx==dx[e->command.direction]&&e->dy==dy[e->command.direction]
                &&e->observed_capture_id
                &&e->observed_capture_id<=p->passage_anchor_id
                &&p->passage_anchor_start>=e->end_ns;
            break;
        }
    }
    if(!arrival)return 0;
    x=mx-p->s.x;y=my-p->s.y;wall=tile(a,x,y);
    if((wall!=NG2_TILE_DIRT&&wall!=NG2_TILE_STONE)||tile(scene,x,y)!=wall)return 0;
    for(i=-1;i<=1;i+=2){
        int sx=x+i*dy[d],sy=y-i*dx[d],old=tile(a,sx,sy);
        if((old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)||tile(scene,sx,sy)!=old)return 0;
    }
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(a->protected_cells[i]||scene->protected_cells[i]
            ||a->tiles[i]==NG2_TILE_ITEM||scene->tiles[i]==NG2_TILE_ITEM)return 0;
    return !choose_step(p,a,&choice)&&!choose_step(p,scene,&choice);
}
static void passage_next_candidate(NG2Controller *p,const NG2Scene *scene,uint64_t now,int inspection){
    uint32_t bit=1u<<p->passage_bit;
    NG2ControllerStopDetail previous;
    live_stop_detail(p,&previous);
    if(p->passage_unlocalized_gold)inspection=0;
    p->passage_pending&=~bit;
    if(inspection==1)p->passage_inspected|=bit;
    else if(inspection==2)p->passage_closed|=bit;
    else p->passage_unresolved|=bit;
    p->passage_wait_kind=0;p->passage_wait_deadline=0;
    if(select_passage(p,scene))return;
    p->passage_active=0;
    if(p->passage_unresolved||p->passage_unlocalized_gold){
        previous.passage_unresolved=p->passage_unresolved;
        freeze_stop_detail(p,now,NG2_REASON_NO_PATH,&previous);
        finish(p,now,NG2_REASON_NO_PATH);return;
    }
    /* Every fixed candidate was independently inspected or locally closed. */
    clear_slots(p);p->proof_deadline=0;p->recovery.mode=NG2_RECOVERY_NORMAL;
    p->restart_intent=1;p->s.phase=NG2_PHASE_FLOOR;
}
static void update_passage_wait(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2Motion still={0};NG2Decision a,b;int kind=p->passage_wait_kind,x,y,d=p->command.direction,motion_ok,grown;
    if(!kind||p->finish_requested)return;
    if(scene->state!=NG2_FLOOR){finish(p,now,NG2_REASON_SCREEN);return;}
    if((scene->goods==NG2_GOODS_PARTIAL||passage_goods_protected(scene))&&!actual_gold(scene)){
        finish(p,now,NG2_REASON_PARTIAL_GOODS);return;
    }
    if(now>=p->passage_wait_horizon){finish(p,now,NG2_REASON_BEAT);return;}
    if(!p->passage_wait_deadline&&ng2_beat_model_valid(&p->model))
        p->passage_wait_deadline=minimum(now+2*p->model.period_ns,p->passage_wait_horizon);
    if(d<1||d>4)d=NG2_UP;
    if(p->passage_wait_deadline&&now>=p->passage_wait_deadline){
        if(kind==PASSAGE_WAIT_GOAL||kind==PASSAGE_WAIT_BLOCKED)passage_next_candidate(p,scene,now,0);
        else finish(p,now,NG2_REASON_NO_PATH);
        return;
    }
    if(passage_moved_uncertain_wait(p)){
        int i;
        /* Never replace this anchor or turn UNKNOWN into CLEAR. A later
         * independent positive route must be strictly still against the
         * actual displacement image, within that input's original bound. */
        if(start<p->passage_anchor_end||id<=p->passage_anchor_id){
            diagnostic_comparison(p,id,NG2_REVALIDATE_STATE,NULL);return;
        }
        if(!view_motion(p,&p->passage_anchor,scene,d,&still)
            ||still.kind!=NG2_BLOCKED||still.dx||still.dy){
            diagnostic_comparison(p,id,NG2_REVALIDATE_MOTION,&still);return;
        }
        if(scene->goods!=NG2_GOODS_UNKNOWN||passage_goods_protected(scene)
            ||tile(scene,0,0)!=NG2_TILE_FLOOR){
            diagnostic_comparison(p,id,NG2_REVALIDATE_STATE,&still);return;
        }
        for(i=0;i<NG2_TILE_COUNT;++i)if(scene->protected_cells[i]){
            diagnostic_comparison(p,id,NG2_REVALIDATE_STATE,&still);return;
        }
        if(clear_gold_floor(scene)){
            if(!choose_step(p,scene,&b)||!safe_step(p,scene,b.direction)){
                diagnostic_comparison(p,id,NG2_REVALIDATE_ROUTE,&still);return;
            }
        }else if(actual_gold(scene)){
            if(!route_choose(p,scene,p->s.x,p->s.y,&b)
                ||!safe_floor(scene,b.direction)){
                diagnostic_comparison(p,id,NG2_REVALIDATE_ROUTE,&still);return;
            }
            p->passage_active=0;p->passage_unlocalized_gold=0;
        }else {diagnostic_comparison(p,id,NG2_REVALIDATE_GOLD,&still);return;}
        diagnostic_comparison(p,id,NG2_REVALIDATE_NONE,&still);
        p->passage_wait_kind=0;p->proof_capture_id=id;p->passage_release_proof_id=id;
        p->proof_deadline=p->passage_wait_horizon;p->proof_reacquire=0;
        p->s.phase=NG2_PHASE_SYNC;return;
    }
    if(actual_gold(scene)&&kind!=PASSAGE_WAIT_GOLD){
        p->passage_wait_kind=PASSAGE_WAIT_GOLD;p->passage_anchor=*scene;
        p->passage_anchor_id=id;p->passage_anchor_start=start;p->passage_anchor_end=end;return;
    }
    if(start<p->passage_anchor_end||id<=p->passage_anchor_id){
        diagnostic_comparison(p,id,NG2_REVALIDATE_STATE,NULL);return;
    }
    if(kind==PASSAGE_WAIT_GOLD&&p->passage_initial_reanchor<0)return;
    motion_ok=view_motion(p,&p->passage_anchor,scene,d,&still);
    if(!motion_ok||still.kind!=NG2_BLOCKED||still.dx||still.dy){
        diagnostic_comparison(p,id,NG2_REVALIDATE_MOTION,&still);
        if(kind==PASSAGE_WAIT_GOLD&&motion_ok&&(still.kind==NG2_MOVED||still.dx||still.dy)
            &&(p->passage_initial_reanchor||(initial_recoverable(p)&&!p->s.input_state
                &&!p->s.x&&!p->s.y&&!p->entrance.valid)))p->passage_initial_reanchor=-1;
        if(motion_ok&&still.kind==NG2_MOTION_UNKNOWN&&!still.dx&&!still.dy)
            reanchor_initial_gold(p,scene,id,start,end,now,1);
        return;
    }
    diagnostic_comparison(p,id,NG2_REVALIDATE_NONE,&still);
    if(kind==PASSAGE_WAIT_GOLD){
        if(p->passage_initial_reanchor){
            if(p->passage_initial_reanchor<0||!initial_recoverable(p)||p->s.input_state
                ||p->s.current_command_id||p->s.x||p->s.y||p->entrance.valid
                ||!initial_gold_data_scene(scene))return;
            if(!same_gold(&p->passage_anchor,scene)
                ||!route_choose(p,&p->passage_anchor,0,0,&a)
                ||!route_choose(p,scene,0,0,&b)||!same_choice(&a,&b)){
                reanchor_initial_gold(p,scene,id,start,end,now,0);return;
            }
        }
        /* TEST154 (lap 5 bfa745a8): a still view that only adds gold to the
         * anchor shows the same place better. It ends the wait as the anchor
         * does once a later still view agrees with it, within the original
         * deadline, and that agreed view becomes the anchor. The anchor's own
         * gold still ends the wait: one view of flickering gold (FR-151)
         * replaces nothing (review P1-1). Only views newer than the anchor
         * count, so a new anchor forgets an older grown view. */
        grown=p->passage_grown_id>p->passage_anchor_id;
        if(!actual_gold(scene)||tile(scene,0,0)!=NG2_TILE_FLOOR
            ||(!same_gold(&p->passage_anchor,scene)&&!(grown&&same_gold(&p->passage_grown,scene)))){
            if(actual_gold(scene)&&tile(scene,0,0)==NG2_TILE_FLOOR&&gold_only_added(&p->passage_anchor,scene)){
                p->passage_grown=*scene;p->passage_grown_id=id;
                p->passage_grown_start=start;p->passage_grown_end=end;return;
            }
            diagnostic_comparison(p,id,NG2_REVALIDATE_GOLD,&still);return;
        }
        if(!same_gold(&p->passage_anchor,scene)){
            p->passage_anchor=p->passage_grown;p->passage_anchor_id=p->passage_grown_id;
            p->passage_anchor_start=p->passage_grown_start;p->passage_anchor_end=p->passage_grown_end;
        }
        p->passage_active=0;p->passage_wait_kind=0;p->proof_capture_id=id;p->passage_release_proof_id=id;
        p->passage_unlocalized_gold=0;p->passage_initial_reanchor=0;
        clear_recovery_slot(p);p->s.phase=NG2_PHASE_SYNC;return;
    }
    if(!passage_floor(scene))return;
    if(kind==PASSAGE_WAIT_BLOCKED&&closed_passage_mouth(p,scene)){
        passage_next_candidate(p,scene,now,2);p->proof_capture_id=id;return;
    }
    passage_goal(p,&x,&y);
    if(kind==PASSAGE_WAIT_GOAL&&p->s.x==x&&p->s.y==y){
        passage_next_candidate(p,scene,now,1);p->proof_capture_id=id;return;
    }
    if(choose_step(p,scene,&b)&&safe_step(p,scene,b.direction)){
        if(kind==PASSAGE_WAIT_ROUTE&&choose_step(p,&p->passage_anchor,&a)&&same_choice(&a,&b)
            &&!memcmp(p->passage_anchor.protected_cells,scene->protected_cells,NG2_TILE_COUNT)){
            p->passage_wait_kind=0;p->proof_capture_id=id;p->passage_release_proof_id=id;return;
        }
        diagnostic_comparison(p,id,NG2_REVALIDATE_ROUTE,&still);
        p->passage_wait_kind=PASSAGE_WAIT_ROUTE;p->passage_anchor=*scene;
        p->passage_anchor_id=id;p->passage_anchor_start=start;p->passage_anchor_end=end;
    }else diagnostic_comparison(p,id,NG2_REVALIDATE_ROUTE,&still);
}
static void update_passage_progress(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2Decision next;int x,y;
    if(!p->passage_active||p->finish_requested||p->s.input_state||p->passage_wait_kind
        ||p->initial_view_pending||p->initial_candidate_waiting)return;
    if(actual_gold(scene)){
        /* A same-frame verified MOVED proof already establishes the new pose.
         * Otherwise wait for independent evidence before changing authority. */
        if(p->latest_verified_ns==now&&level_moves(p)>0){
            p->passage_unlocalized_gold=0;
            p->passage_active=0;p->motion_reference_present=p->motion_reference_valid=0;return;
        }
        begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_GOLD);return;
    }
    if(scene->goods!=NG2_GOODS_UNKNOWN){finish(p,now,NG2_REASON_PARTIAL_GOODS);return;}
    if(!passage_floor(scene)){
        if(!begin_uncertain_moved_passage_wait(p,scene,id,start,end,now))finish(p,now,NG2_REASON_SCREEN);
        return;
    }
    passage_goal(p,&x,&y);
    if(p->s.x==x&&p->s.y==y)begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_GOAL);
    else if(!choose_step(p,scene,&next))begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_BLOCKED);
}

/* A fringe is evidence of a shop below the lattice, not a hidden map cell.
 * Only the already observed next FLOOR may supply this single first step. */
static int edge_floor(const NG2Scene *s){
    int i;
    if(s->state!=NG2_FLOOR||s->goods!=NG2_GOODS_UNKNOWN||s->gold_state!=NG2_GOLD_EDGE_DOWN
        ||tile(s,0,0)!=NG2_TILE_FLOOR||tile(s,0,1)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(s->tiles[i]==NG2_TILE_GOLD||s->protected_cells[i])return 0;
    return 1;
}
static int quiet_edge_observation(const NG2Controller *p,const NG2Scene *scene,uint64_t now){
    NG2Decision before,latest;NG2Motion still;uint64_t aligned;
    if(p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||p->command.direction!=NG2_DOWN
        ||p->finish_requested||p->s.goods||p->edge_sent||level_inputs(p)||level_moves(p)||p->s.lead_confirmed
        ||p->s.x||p->s.y||p->entrance.valid||p->replan_pending||!p->initial_ticket_valid
        ||p->command_choice.reason!=9||!edge_floor(&p->before)||!edge_floor(scene)
        ||p->beat_failed||!ng2_beat_model_valid(&p->model)
        ||now>p->command.deadline_ns||now>p->initial_ticket.deadline_ns||now>=sync_deadline(p)
        ||now<p->command.source_start_ns||now-p->command.source_start_ns>FRESH
        ||now<p->command.phase_sample_ns||now-p->command.phase_sample_ns>FRESH
        ||now<p->model.last_ns||now-p->model.last_ns>FRESH
        ||now-p->s.walk_started_ns>=45*SECOND||now-p->s.started_ns>=180*SECOND
        ||!corrected(p,p->initial_ticket.target_ns,p->initial_period,&aligned))return 0;
    /* TEST161: the one still-view cell rule (FR-149-STILL-VIEW). edge_floor
     * leaves no protected or GOLD cell and no shop box in either frame and
     * only the start cell is visited, so this is the loop it replaces. */
    return still_view_tiles(p,&p->before,scene,NG2_DOWN)
        &&choose_step(p,&p->before,&before)
        &&choose_step(p,scene,&latest)
        &&same_choice(&before,&p->command_choice)&&same_choice(&before,&latest)
        &&view_motion(p,&p->before,scene,NG2_DOWN,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
/* Preserve the published initial ticket through irrelevant remote palette
 * flicker throughout its publication window. Its source/before remain frozen;
 * every accepted current image must independently prove the same safe step. */
static int quiet_initial_observation(const NG2Controller *p,const NG2Scene *scene,uint64_t now){
    NG2Decision before,latest;NG2Motion motion;uint64_t aligned;int d=p->command.direction;
    if(p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||p->finish_requested
        ||p->replan_pending||level_inputs(p)||level_moves(p)||p->s.lead_confirmed
        ||!p->initial_ticket_valid||d<1||d>4||p->beat_failed
        ||p->command.not_before_ns<INITIAL_PUBLICATION
        ||now<p->command.not_before_ns-INITIAL_PUBLICATION||now>p->command.deadline_ns
        ||!safe_step(p,&p->before,d)||!safe_step(p,scene,d)
        ||p->before.gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||!same_gold(&p->before,scene)
        ||memcmp(p->before.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
        ||!ng2_beat_model_valid(&p->model)
        ||!corrected(p,p->initial_ticket.target_ns,p->initial_period,&aligned))return 0;
    /* TEST161 (FR-160-INITIAL-STILL-VIEW): the one still-view cell rule.
     * TEST160 lap 3 (fa33baea): slimes bouncing far right made far wall
     * cells read DIRT, STONE and UNKNOWN in successive frames; each far STONE
     * re-planned the first step until the two re-plans ran out. A far STONE
     * that changes the route is refused by the same choice below. */
    return still_view_tiles(p,&p->before,scene,d)
        &&choose_step(p,&p->before,&before)
        &&choose_step(p,scene,&latest)
        &&same_choice(&before,&p->command_choice)&&same_choice(&before,&latest)
        &&view_motion(p,&p->before,scene,d,&motion)&&motion.kind==NG2_BLOCKED&&!motion.dx&&!motion.dy;
}
static int same_continuous_action(const NG2Decision *a,const NG2Decision *b){
    if(same_passage_press(a,b))return 1;
    if(a->direction!=b->direction||a->reason!=b->reason||a->obstacle!=b->obstacle)return 0;
    /* Reason 8 is observed_floor_vantage. Its remote target may change while
     * the planner still authorizes the same single step onto observed floor. */
    return (a->reason==8&&a->obstacle==NG2_TILE_FLOOR)
        ||(a->target_x==b->target_x&&a->target_y==b->target_y);
}
/* New observations may identify unknown cells or restrict known traversal.
 * Never erase a known blocker/item or manufacture a door without its bracket. */
static int monotone_terrain(const NG2Scene *before,const NG2Scene *after){
    int i,changed=0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int a=before->tiles[i],b=after->tiles[i];
        if(before->protected_cells[i]!=after->protected_cells[i])return 0;
        if(a==b)continue;
        ++changed;
        if(a==NG2_TILE_UNKNOWN){if(b<NG2_TILE_FLOOR||b>NG2_TILE_DOOR)return 0;}
        else if(a==NG2_TILE_FLOOR){if(b!=NG2_TILE_DIRT&&b!=NG2_TILE_STONE&&b!=NG2_TILE_GOLD&&b!=NG2_TILE_DOOR)return 0;}
        else if(a==NG2_TILE_DIRT){if(b!=NG2_TILE_STONE&&b!=NG2_TILE_GOLD&&b!=NG2_TILE_DOOR)return 0;}
        else return 0;
        if(b==NG2_TILE_DOOR&&!gate_at(after,i%23-11,i/23-5))return 0;
    }
    return changed!=0;
}
/* A closed bracket may become readable while the same two-cell floor approach
 * stays stationary. Only remote DIRT/FLOOR palette disagreement extends the
 * ordinary monotone relation; it never clears a nearby traversal obstacle. */
static int revealed_approach_terrain(const NG2Scene *before,const NG2Scene *after,int d){
    int gx=3*dx[d],gy=3*dy[d],sx=dy[d],sy=-dx[d],leaf_x,leaf_y;
    int i,old_gold=0,new_gold=0,palette=0;
    if(tile(before,gx,gy)!=NG2_TILE_DIRT||tile(after,gx,gy)!=NG2_TILE_DOOR
        ||tile(before,2*dx[d],2*dy[d])!=NG2_TILE_FLOOR
        ||tile(after,2*dx[d],2*dy[d])!=NG2_TILE_FLOOR
        ||tile(after,gx+sx,gy+sy)!=NG2_TILE_GOLD
        ||tile(after,gx-sx,gy-sy)!=NG2_TILE_GOLD)return 0;
    if(tile(before,gx+sx,gy+sy)==NG2_TILE_GOLD
        &&tile(before,gx-sx,gy-sy)==NG2_TILE_DIRT){leaf_x=gx-sx;leaf_y=gy-sy;}
    else if(tile(before,gx-sx,gy-sy)==NG2_TILE_GOLD
        &&tile(before,gx+sx,gy+sy)==NG2_TILE_DIRT){leaf_x=gx+sx;leaf_y=gy+sy;}
    else return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int a=before->tiles[i],b=after->tiles[i],x=i%23-11,y=i/23-5;
        old_gold+=a==NG2_TILE_GOLD;new_gold+=b==NG2_TILE_GOLD;
        if(before->protected_cells[i]!=after->protected_cells[i])return 0;
        if(a==b)continue;
        if(before->protected_cells[i]||after->protected_cells[i])return 0;
        if(x==gx&&y==gy&&a==NG2_TILE_DIRT&&b==NG2_TILE_DOOR)continue;
        if(x==leaf_x&&y==leaf_y&&a==NG2_TILE_DIRT&&b==NG2_TILE_GOLD)continue;
        if(a==NG2_TILE_DIRT&&b==NG2_TILE_FLOOR){
            if(abs(x)+abs(y)<6||(abs(x)<=1&&abs(y)<=1)
                ||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))return 0;
            ++palette;continue;
        }
        /* Preserve the ordinary monotone alternatives for every other cell.
         * In particular, known GOLD/STONE/DOOR/ITEM can never disappear. */
        if(a==NG2_TILE_UNKNOWN){if(b<NG2_TILE_FLOOR||b>NG2_TILE_DOOR)return 0;}
        else if(a==NG2_TILE_FLOOR){if(b!=NG2_TILE_DIRT&&b!=NG2_TILE_STONE&&b!=NG2_TILE_GOLD&&b!=NG2_TILE_DOOR)return 0;}
        else if(a==NG2_TILE_DIRT){if(b!=NG2_TILE_STONE&&b!=NG2_TILE_GOLD&&b!=NG2_TILE_DOOR)return 0;}
        else return 0;
        if(b==NG2_TILE_DOOR&&!gate_at(after,x,y))return 0;
    }
    return old_gold==1&&new_gold==2&&palette>0;
}
/* The nearer closed bracket is a different FRESH geometry from the old
 * two-floor approach. It grants no opening, displacement or later beat. */
static int near_closed_approach120(const NG2Scene *a,const NG2Scene *b,int d){
    int i,gx,gy,sx,sy,lx,ly,old_gold=0,new_gold=0,palette=0;
    if(d<1||d>4||a->state!=NG2_FLOOR||b->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN
        ||a->gold_state!=NG2_GOLD_CANDIDATE||b->gold_state!=NG2_GOLD_CANDIDATE
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(b,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx[d],dy[d])!=NG2_TILE_FLOOR||tile(b,dx[d],dy[d])!=NG2_TILE_FLOOR)return 0;
    gx=2*dx[d];gy=2*dy[d];sx=dy[d];sy=-dx[d];
    if(tile(a,gx,gy)!=NG2_TILE_UNKNOWN||tile(b,gx,gy)!=NG2_TILE_DOOR
        ||!gate_at(b,gx,gy))return 0;
    if(tile(a,gx+sx,gy+sy)==NG2_TILE_GOLD&&tile(a,gx-sx,gy-sy)==NG2_TILE_DIRT){
        lx=gx-sx;ly=gy-sy;
    }else if(tile(a,gx-sx,gy-sy)==NG2_TILE_GOLD&&tile(a,gx+sx,gy+sy)==NG2_TILE_DIRT){
        lx=gx+sx;ly=gy+sy;
    }else return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],now=b->tiles[i],x=i%23-11,y=i/23-5;
        if(a->protected_cells[i]||b->protected_cells[i]||old==NG2_TILE_ITEM||now==NG2_TILE_ITEM)return 0;
        old_gold+=old==NG2_TILE_GOLD;new_gold+=now==NG2_TILE_GOLD;
        if(old==now)continue;
        if(x==gx&&y==gy&&old==NG2_TILE_UNKNOWN&&now==NG2_TILE_DOOR)continue;
        if(x==lx&&y==ly&&old==NG2_TILE_DIRT&&now==NG2_TILE_GOLD)continue;
        if(old==NG2_TILE_DIRT&&now==NG2_TILE_FLOOR){
            if(abs(x)+abs(y)<6||(abs(x)<=1&&abs(y)<=1)
                ||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))return 0;
            ++palette;continue;
        }
        if(now==NG2_TILE_DOOR||now==NG2_TILE_GOLD)return 0;
        if(old==NG2_TILE_UNKNOWN){if(now<NG2_TILE_FLOOR||now>NG2_TILE_DIRT)return 0;}
        else if(old==NG2_TILE_FLOOR){if(now!=NG2_TILE_DIRT&&now!=NG2_TILE_STONE)return 0;}
        else if(old==NG2_TILE_DIRT){if(now!=NG2_TILE_STONE)return 0;}
        else return 0;
    }
    return old_gold==1&&new_gold==2&&palette==1;
}
static uint64_t continuous_horizon(const NG2Controller *p){
    uint64_t horizon=minimum(p->continuous_ticket.source_start_ns+FRESH,p->continuous_ticket.phase_sample_ns+FRESH);
    horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);
    if(p->opened_entry_parent)horizon=minimum(horizon,p->opened_entry_parent);
    return minimum(horizon,session_bound(p));
}
static int last_ack_opened_gate(const NG2Controller *p,int direction){
    size_t i;
    if(p->entrance.valid||!p->s.door_changes)return 0;
    for(i=p->event_count;i>0;--i){
        const NG2ControllerEvent *e=&p->events[i-1];
        if(e->command.id==p->s.last_completed_id)
            return e->command.kind==NG2_ACTION_MOVE&&e->command.direction==direction
                &&e->outcome==2&&e->motion==NG2_DOOR_OPENED&&!e->dx&&!e->dy;
    }
    return 0;
}
static int gold_retained(const NG2Scene *a,const NG2Scene *b){
    int i;for(i=0;i<NG2_TILE_COUNT;++i)
        if(a->tiles[i]==NG2_TILE_GOLD&&b->tiles[i]!=NG2_TILE_GOLD)return 0;
    return 1;
}
/* Newly lit wall evidence cannot change a walking surface, nearby bracket,
 * protected material or an already observed GOLD cell. Check both the frozen
 * source and the last accepted image without replacing the source ticket. */
static int distant_gold_growth(const NG2Scene *a,const NG2Scene *b,int d){
    int i;if(d<1||d>4||!gold_retained(a,b))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=b->tiles[i],x=i%23-11,y=i/23-5;
        if(old==latest)continue;
        if(a->protected_cells[i]||b->protected_cells[i])return 0;
        if(latest==NG2_TILE_GOLD
            &&((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_DIRT)
                ||(abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)))return 0;
    }
    return 1;
}
static int partial_shop_floor_step(const NG2Controller *p){
    int d=p->command.direction;
    return d>=1&&d<=4&&p->before.goods==NG2_GOODS_PARTIAL
        &&p->command_choice.obstacle==NG2_TILE_FLOOR
        &&((p->entrance.valid==1&&p->command_choice.reason==8)
            ||(p->command_choice.reason==5&&p->command_choice.target_x==dx[d]
                &&p->command_choice.target_y==dy[d]&&last_ack_opened_gate(p,d)));
}
/* A clipped top row may relabel already protected products before the first
 * UP entrance. The frozen source remains the protection superset; neither a
 * new protected point nor a changed cell outside that envelope is quiet. */
static int clipped_entry_top(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->before;
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    int i,envelope=0;
    if(p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||p->command.direction!=3
        ||p->s.current_command_id!=p->command.id||!e||e->command.id!=p->command.id
        ||e->begin_ns||e->outcome||p->entrance.valid||!p->s.lead_confirmed||!level_moves(p)
        ||!p->continuous_ticket_valid||p->command_choice.reason!=5
        ||p->command_choice.obstacle!=NG2_TILE_FLOOR
        ||p->command_choice.target_x||p->command_choice.target_y!=-1
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_PARTIAL||scene->goods!=NG2_GOODS_PARTIAL
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||!last_ack_opened_gate(p,3))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i],edge=i/23==0&&a->protected_cells[i];
        if(scene->protected_cells[i]&&!a->protected_cells[i])return 0;
        if(!edge){
            if(old!=latest||a->protected_cells[i]!=scene->protected_cells[i]
                ||(p->scene.tiles[i]==NG2_TILE_GOLD&&latest!=NG2_TILE_GOLD))return 0;
            continue;
        }
        envelope=1;
        if(old==latest&&a->protected_cells[i]==scene->protected_cells[i])continue;
        if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT
                &&old!=NG2_TILE_GOLD&&old!=NG2_TILE_ITEM)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_DIRT
                &&latest!=NG2_TILE_GOLD&&latest!=NG2_TILE_ITEM))return 0;
    }
    return envelope;
}
/* This relation grants no input. A complete cached-source Decision and a
 * strict independent zero proof must still authorize a separate FRESH ID. */
static int opened_entry_floor(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->before;
    int d=p->command.direction,i;
    if(d<1||d>4||p->command.kind!=NG2_ACTION_MOVE||p->entrance.valid
        ||!p->s.lead_confirmed||!level_moves(p)||!last_ack_opened_gate(p,d)
        ||p->command_choice.reason!=5||p->command_choice.obstacle!=NG2_TILE_FLOOR
        ||p->command_choice.target_x!=dx[d]||p->command_choice.target_y!=dy[d]
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||a->goods!=scene->goods||scene->goods<NG2_GOODS_UNKNOWN||scene->goods>NG2_GOODS_PARTIAL
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx[d],dy[d])!=NG2_TILE_FLOOR||tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||!gate_at(a,dx[d],dy[d])||!gate_at(scene,dx[d],dy[d]))return 0;
    for(i=0;i<5;++i)
        if(protected_route_cell(a,scene,dx[i],dy[i])
            ||protected_route_cell(a,scene,dx[d]+dx[i],dy[d]+dy[i]))return 0;
    return 1;
}
static int opened_entry_relation(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->before;
    int d=p->command.direction,i,x,y,left=12,right=-12,items=0,inner=0,remote_wall=0,clipped;
    if(!opened_entry_floor(p,scene))return 0;
    clipped=a->goods==NG2_GOODS_PARTIAL;
    if(clipped){
        if(d!=NG2_UP)return 0;
        for(x=-11;x<=11;++x)if(tile(a,x,-5)==NG2_TILE_ITEM||tile(scene,x,-5)==NG2_TILE_ITEM){
            if(x<left)left=x;
            if(x>right)right=x;
            ++items;
        }
        if(items<3||right-left+1!=items)return 0;
        for(x=left;x<=right;++x)
            if(!protected_at(a,x,-5)||!protected_at(scene,x,-5))return 0;
    }
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i],envelope;
        x=i%23-11;y=i/23-5;
        /* ng2_protect projects each observed ITEM to its center and four
         * neighbors. Only its top-row horizontal margin may fluctuate. */
        envelope=clipped&&y==-5&&x>=left-1&&x<=right+1
            &&(a->protected_cells[i]||scene->protected_cells[i]);
        if(envelope){
            if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT
                    &&old!=NG2_TILE_GOLD&&old!=NG2_TILE_ITEM)
                ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_DIRT
                    &&latest!=NG2_TILE_GOLD&&latest!=NG2_TILE_ITEM))return 0;
            continue;
        }
        if(a->protected_cells[i]!=scene->protected_cells[i]
            ||(p->scene.tiles[i]==NG2_TILE_GOLD&&latest!=NG2_TILE_GOLD))return 0;
        if(old==latest)continue;
        if(a->protected_cells[i]||scene->protected_cells[i])return 0;
        /* A bracketed door outside the origin can resolve to solid GOLD.
         * A diagonal neighbor of the destination may close as well: neither
         * actual FLOOR nor its cardinal stepping cross changes. The caller
         * still needs the complete same Decision and direct strict zero.
         * No door or traversable surface is added; old profiles keep their
         * original rule. */
        if(p->cycle_enabled&&old==NG2_TILE_DOOR&&latest==NG2_TILE_GOLD
            &&(abs(x)>1||abs(y)>1)
            &&((abs(x-dx[d])>1||abs(y-dy[d])>1)
                ||(abs(x-dx[d])==1&&abs(y-dy[d])==1))
            &&gate_at(a,x,y)&&gate_at(scene,x,y)){remote_wall=1;continue;}
        /* Before the goods latch, a newly lit continuation of an observed
         * GOLD wall is also positive remote evidence. Neither MOVE footprint
         * nor old wall/protection changes; the caller still needs the full
         * unchanged choice and independent strict zero for a FRESH ticket. */
        if(p->cycle_enabled&&!clipped&&!passage_goods_protected(a)
            &&!passage_goods_protected(scene)&&latest==NG2_TILE_GOLD
            &&(old==NG2_TILE_UNKNOWN||old==NG2_TILE_DIRT)
            &&(abs(x)>1||abs(y)>1)&&(abs(x-dx[d])>1||abs(y-dy[d])>1)){
            int j,neighbor=0;
            for(j=1;j<=4;++j)
                neighbor|=tile(a,x+dx[j],y+dy[j])==NG2_TILE_GOLD
                    &&tile(scene,x+dx[j],y+dy[j])==NG2_TILE_GOLD;
            if(neighbor){remote_wall=1;continue;}
        }
        if(!clipped&&x==2*dx[d]&&y==2*dy[d]&&old==NG2_TILE_DIRT&&latest==NG2_TILE_FLOOR){
            inner=1;continue;
        }
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_DIRT&&latest!=NG2_TILE_STONE))return 0;
    }
    return clipped||inner||remote_wall||p->opened_entry_parent;
}
/* The closed door is beyond the unchanged dig cell. Its observed GOLD pair
 * must be perpendicular to the input axis, in both source and latest frame. */
static int closed_door_two_ahead(const NG2Scene *s,int d){
    int x=2*dx[d],y=2*dy[d];
    return tile(s,x,y)==NG2_TILE_DOOR
        &&tile(s,x+dy[d],y-dx[d])==NG2_TILE_GOLD
        &&tile(s,x-dy[d],y+dx[d])==NG2_TILE_GOLD;
}
/* Exactly one already observed FLOOR leads to the same closed bracket. This
 * is a route qualification, not door-open or entry credit. */
static int closed_floor_one_ahead(const NG2Scene *a,const NG2Scene *b,const NG2Decision *choice){
    int i,gold_a=0,gold_b=0,d=choice->direction;
    if(d<1||d>4||choice->reason!=7||choice->obstacle!=NG2_TILE_FLOOR
        ||choice->target_x!=dx[d]||choice->target_y!=dy[d]
        ||a->goods!=NG2_GOODS_UNKNOWN||b->goods!=NG2_GOODS_UNKNOWN
        ||!closed_door_two_ahead(a,d)||!closed_door_two_ahead(b,d))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        if(a->protected_cells[i]||b->protected_cells[i]
            ||a->tiles[i]==NG2_TILE_ITEM||b->tiles[i]==NG2_TILE_ITEM)return 0;
        gold_a+=a->tiles[i]==NG2_TILE_GOLD;gold_b+=b->tiles[i]==NG2_TILE_GOLD;
    }
    return gold_a==2&&gold_b==2;
}
/* One unstarted closed door can retain its existing ticket through walls
 * beside the step that read DIRT in one image and STONE in the other (TEST121
 * behind corner, TEST146 the wall below the player, either direction, any
 * number): a wall in both readings cannot open, close or block the step.
 * Every other near difference (a wall becoming FLOOR or UNKNOWN, a new wall
 * where nothing was read, the door, its gold, an item or a protected cell)
 * remains a refusal. */
static int closed_door_blocking_corner121(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->before;const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    int i,near_count=0,d=p->command.direction;
    if(d<1||d>4||p->s.input_state!=1||!p->command.id||!p->command.source_capture_id
        ||p->s.current_command_id!=p->command.id
        ||!e||e->begin_ns||e->outcome||memcmp(&e->command,&p->command,sizeof(p->command))
        ||p->command.kind!=NG2_ACTION_MOVE||p->command_choice.reason!=5
        ||p->command_choice.obstacle!=NG2_TILE_DOOR||p->s.phase!=NG2_PHASE_WALK
        ||!p->s.lead_confirmed||!level_moves(p)||p->finish_requested||p->s.terminal||p->s.goods
        ||p->replan_pending||p->continuous_pending||p->passage_active||p->entrance.valid
        ||p->stationary_wait_active||p->gate_refresh_state||p->passage_wait_kind
        ||p->terrain_refresh_active||p->observation_refresh_active||p->stationary_gate_retry_waiting
        ||p->entry.active||p->lower.active||p->upper.active||p->route120.active
        ||p->cycle_partial_credit||p->cycle_full_framing||p->cycle.candidate_latched||cycle_holding(p)
        ||p->last_observed_prefix!=p->s.last_completed_id
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||a->goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx[d],dy[d])!=NG2_TILE_DOOR||tile(scene,dx[d],dy[d])!=NG2_TILE_DOOR
        ||!gate_at(a,dx[d],dy[d])||!gate_at(scene,dx[d],dy[d])||!same_gold(a,scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,old=a->tiles[i],now=scene->tiles[i];
        if(a->protected_cells[i]||scene->protected_cells[i]||old==NG2_TILE_ITEM||now==NG2_TILE_ITEM)return 0;
        if(old==now)continue;
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)){
            if((old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)||(now!=NG2_TILE_DIRT&&now!=NG2_TILE_STONE))return 0;
            ++near_count;
        }
    }
    return near_count>=1;
}
/* TEST151 (FR-151-ONE-PRESS): a route step is one key press. Walking onto a
 * FLOOR and digging a DIRT toward the same target are the same press of the
 * same key; the displacement after the ACK tells which happened (a move, or
 * the opening TEST079 counts). The entrance rule's reasons 6 and 7 differ
 * only in that material, and the vantage rule's (reason 8) remote target may
 * move (TEST072, as same_continuous_action). Entrance steps (reason 5) and
 * every other material keep their own relations. */
static int press_tile(int t){return t==NG2_TILE_FLOOR||t==NG2_TILE_DIRT;}
static int route_press(const NG2Decision *c){
    return (c->reason==6||c->reason==7||c->reason==8)&&press_tile(c->obstacle);
}
static int same_press(const NG2Decision *a,const NG2Decision *b){
    if(a->direction!=b->direction||!route_press(a)||!route_press(b)
        ||(a->reason==8)!=(b->reason==8))return 0;
    return a->reason==8||(a->target_x==b->target_x&&a->target_y==b->target_y);
}
/* Keep an entrance or the same observed-floor vantage through irrelevant
 * remote flicker. Ticket/before and all bounds stay fixed;
 * do not grant safe-floor calibration, reissue or reference eligibility. */
static int quiet_gate_scene(const NG2Controller *p,const NG2Scene *scene,NG2Decision *out){
    NG2Decision before,latest;NG2Motion motion;int i,d=p->command.direction,corner_palette=-1;
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    int obstacle=p->command_choice.obstacle;
    int entrance_step=p->command_choice.reason==5
        &&(obstacle==NG2_TILE_FLOOR||obstacle==NG2_TILE_DOOR);
    int interior_step=p->entrance.valid==1&&p->before.goods==NG2_GOODS_PARTIAL
        &&scene->goods==NG2_GOODS_PARTIAL&&p->command_choice.reason==8&&obstacle==NG2_TILE_FLOOR;
    /* A route step outside an entrance (TEST151) keeps its press through a
     * frame the one still-view cell rule calls still (TEST149), its
     * destination read FLOOR or DIRT in either frame: the level's confirmed
     * floor (TEST144) and a dark object on a floor read DIRT at times. Before
     * any input a DIRT->FLOOR destination is such a reading, not a dig, so the
     * camera only has to stay. This replaces the TEST072 vantage walk onto
     * FLOOR and the TEST079 dig right before a closed gold door. */
    int route_step=TEST151_RULES&&d>=1&&d<=4&&!p->entrance.valid&&p->before.goods==NG2_GOODS_UNKNOWN
        &&scene->goods==NG2_GOODS_UNKNOWN&&route_press(&p->command_choice);
    int box[6];const int *wall=still_view_wall(&p->before,box);
    int closed_floor_step=!p->passage_active&&!p->entrance.valid
        &&p->s.current_command_id==p->command.id&&e&&e->command.id==p->command.id&&!e->begin_ns&&!e->outcome
        &&closed_floor_one_ahead(&p->before,scene,&p->command_choice);
    int opened_entry=entrance_step&&obstacle==NG2_TILE_FLOOR
        &&p->before.goods==NG2_GOODS_PARTIAL&&scene->goods==NG2_GOODS_PARTIAL
        &&last_ack_opened_gate(p,d);
    int gold_changed=!same_gold(&p->before,scene);
    int growth=gold_changed&&(opened_entry||interior_step)
        &&distant_gold_growth(&p->before,scene,d)&&distant_gold_growth(&p->scene,scene,d);
    int clipped_entry=clipped_entry_top(p,scene);
    if(p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||p->finish_requested||p->s.goods
        ||p->replan_pending||p->continuous_pending||!p->s.lead_confirmed||!p->s.moves
        ||p->s.phase!=NG2_PHASE_WALK||!p->continuous_ticket_valid||d<1||d>4
        ||(!entrance_step&&!interior_step&&!route_step&&!closed_floor_step)
        ||(entrance_step&&(p->command_choice.target_x!=dx[d]||p->command_choice.target_y!=dy[d]))
        ||p->before.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||p->before.goods!=scene->goods||scene->goods<NG2_GOODS_UNKNOWN||scene->goods>NG2_GOODS_PARTIAL
        ||p->before.gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||(gold_changed&&!growth&&!clipped_entry)
        ||(!clipped_entry&&memcmp(p->before.protected_cells,scene->protected_cells,NG2_TILE_COUNT))
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||(route_step?!press_tile(tile(&p->before,dx[d],dy[d]))||!press_tile(tile(scene,dx[d],dy[d]))
            :tile(&p->before,dx[d],dy[d])!=obstacle||tile(scene,dx[d],dy[d])!=obstacle)
        ||(entrance_step&&(!gate_at(&p->before,dx[d],dy[d])||!gate_at(scene,dx[d],dy[d]))))return 0;
    for(i=0;i<5;++i)
        if(protected_route_cell(&p->before,scene,dx[i],dy[i])
            ||protected_route_cell(&p->before,scene,dx[d]+dx[i],dy[d]+dy[i]))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int a=p->before.tiles[i],b=scene->tiles[i],x=i%23-11,y=i/23-5;
        int shielded=opened_entry&&x*dx[d]+y*dy[d]==2&&abs(x*dy[d]-y*dx[d])==1
            &&((a==NG2_TILE_FLOOR&&b==NG2_TILE_DIRT)||(a==NG2_TILE_DIRT&&b==NG2_TILE_FLOOR))
            &&tile(&p->before,x-dx[d],y-dy[d])==NG2_TILE_GOLD
            &&tile(scene,x-dx[d],y-dy[d])==NG2_TILE_GOLD
            &&!protected_at(&p->before,x,y)&&!protected_at(scene,x,y);
        if(a==b)continue;
        /* Before TEST151 a closed-FLOOR step sent a STONE reading to its own
         * independent refresh. Such a step is a route step (reason 7, FLOOR,
         * outside an entrance), so the one-press rule now decides that frame
         * like any other; the veto is left only for the separated suites. */
        if(!route_step&&closed_floor_step&&((a!=NG2_TILE_UNKNOWN&&a!=NG2_TILE_FLOOR&&a!=NG2_TILE_DIRT)
            ||(b!=NG2_TILE_UNKNOWN&&b!=NG2_TILE_FLOOR&&b!=NG2_TILE_DIRT)))return 0;
        if(clipped_entry&&i/23==0&&p->before.protected_cells[i])continue;
        if(route_step){
            if(still_view_cell_in(p,&p->before,scene,d,i,wall)
                ||(x==dx[d]&&y==dy[d]&&press_tile(a)&&press_tile(b)&&!p->before.protected_cells[i]))continue;
            return 0;
        }
        if(growth&&b==NG2_TILE_GOLD)continue;
        if(!shielded&&((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))){
            if(corner_palette<0)corner_palette=closed_door_blocking_corner121(p,scene);
            if(!corner_palette)return 0;
        }
        if((a!=NG2_TILE_UNKNOWN&&a!=NG2_TILE_FLOOR&&a!=NG2_TILE_DIRT&&a!=NG2_TILE_STONE)
            ||(b!=NG2_TILE_UNKNOWN&&b!=NG2_TILE_FLOOR&&b!=NG2_TILE_DIRT&&b!=NG2_TILE_STONE))return 0;
    }
    if(!choose_step(p,&p->before,&before)||!choose_step(p,scene,&latest)
        ||(route_step?!same_press(&before,&p->command_choice)||!same_press(&before,&latest)
            :!same_choice(&before,&p->command_choice)||!same_choice(&before,&latest))
        ||!view_motion(p,&p->before,scene,d,&motion)||motion.dx||motion.dy
        ||(motion.kind!=NG2_BLOCKED&&!(route_step&&motion.kind==NG2_TERRAIN_OPENED)))return 0;
    if(out)*out=latest;
    return 1;
}
static int quiet_gate_observation(const NG2Controller *p,const NG2Scene *scene,uint64_t now){
    uint64_t aligned;
    if(p->beat_failed||!ng2_beat_model_valid(&p->model)
        ||now>p->command.deadline_ns||now>p->continuous_ticket.deadline_ns
        ||now<p->command.source_start_ns||now-p->command.source_start_ns>FRESH
        ||now<p->command.phase_sample_ns||now-p->command.phase_sample_ns>FRESH
        ||now<p->model.last_ns||now-p->model.last_ns>FRESH||now>continuous_horizon(p)
        ||(p->command_sync_deadline&&now>=p->command_sync_deadline)
        ||now-p->s.walk_started_ns>=45*SECOND||now-p->s.started_ns>=180*SECOND
        ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned))return 0;
    return quiet_gate_scene(p,scene,NULL);
}
/* A verified opening with no merchandise projection can keep its one live
 * FLOOR ticket. This context grants no generic safe-floor/reference credit. */
static int opened_unknown_quiet_context124(const NG2Controller *p,const NG2Scene *scene){
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    return p->cycle_enabled&&!cycle_holding(p)&&!p->cycle.pending&&!p->cycle.candidate_latched
        &&p->s.input_state==1&&p->s.current_command_id==p->command.id&&p->command.id
        &&p->command.kind==NG2_ACTION_MOVE&&e&&!e->begin_ns&&!e->outcome
        &&!memcmp(&e->command,&p->command,sizeof(p->command))
        &&!p->finish_requested&&!p->s.terminal&&!p->s.goods
        &&p->s.phase==NG2_PHASE_WALK&&!p->replan_pending&&!p->continuous_pending
        &&p->continuous_ticket_valid&&!p->passage_active&&!p->entrance.valid
        &&!p->entry.active&&!p->lower.active&&!p->upper.active&&!p->route120.active
        &&!p->cycle_partial_credit&&!p->cycle_full_framing&&!p->stationary_wait_active
        &&!p->gate_refresh_state&&!p->terrain_refresh_active&&!p->observation_refresh_active
        &&!p->stationary_gate_retry_waiting&&!p->passage_wait_kind
        &&p->last_observed_prefix==p->s.last_completed_id
        &&p->before.goods==NG2_GOODS_UNKNOWN&&p->scene.goods==NG2_GOODS_UNKNOWN
        &&scene->goods==NG2_GOODS_UNKNOWN&&opened_entry_floor(p,scene);
}
/* Exactly one remote DIRT cell completes an already observed wall. The
 * source, ID and all clocks stay frozen; both old and last accepted GOLD
 * survive. Other opened-entry material/door/clipped relations are separate. */
static int opened_unknown_remote_gold124(const NG2Controller *p,const NG2Scene *scene,uint64_t now){
    const NG2Scene *a=&p->before;NG2Decision before,latest;NG2Motion still;
    uint64_t aligned;int i,d=p->command.direction,changed=0;
    if(!opened_unknown_quiet_context124(p,scene)||p->beat_failed||!ng2_beat_model_valid(&p->model)
        ||now>p->command.deadline_ns||now>p->continuous_ticket.deadline_ns
        ||now<p->command.source_start_ns||now-p->command.source_start_ns>FRESH
        ||now<p->command.phase_sample_ns||now-p->command.phase_sample_ns>FRESH
        ||now<p->model.last_ns||now-p->model.last_ns>FRESH||now>continuous_horizon(p)
        ||(p->command_sync_deadline&&now>=p->command_sync_deadline)
        ||now-p->s.walk_started_ns>=45*SECOND||now-p->s.started_ns>=180*SECOND
        ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned)
        ||memcmp(a->protected_cells,scene->protected_cells,NG2_TILE_COUNT)
        ||!gold_retained(a,scene)||!gold_retained(&p->scene,scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,j,neighbor=0;
        if(a->tiles[i]==scene->tiles[i])continue;
        if(a->tiles[i]!=NG2_TILE_DIRT||scene->tiles[i]!=NG2_TILE_GOLD
            ||a->protected_cells[i]||scene->protected_cells[i]||++changed>1
            ||(abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))return 0;
        for(j=1;j<=4;++j)neighbor|=tile(a,x+dx[j],y+dy[j])==NG2_TILE_GOLD
            &&tile(scene,x+dx[j],y+dy[j])==NG2_TILE_GOLD;
        if(!neighbor)return 0;
    }
    return changed==1&&choose_step(p,a,&before)&&choose_step(p,scene,&latest)
        &&same_choice(&before,&p->command_choice)&&same_choice(&before,&latest)
        &&view_motion(p,a,scene,d,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
/* Only the live, unstarted observed-floor approach may reuse this scene
 * proof after its input window expires. Its caller retires the old ticket;
 * this predicate grants neither an expired send nor a new timing budget. */
static int unsent_quiet_approach_scene(const NG2Controller *p,const NG2Scene *scene,NG2Decision *out){
    NG2Decision before,latest;int i,d=p->command.direction;
    if(p->passage_active||p->entrance.valid||p->replan_pending||p->continuous_pending
        ||p->command_choice.reason!=8||p->command_choice.obstacle!=NG2_TILE_FLOOR
        ||p->before.goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||d<1||d>4)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(p->before.tiles[i]!=scene->tiles[i]
            &&(p->before.protected_cells[i]||scene->protected_cells[i]))return 0;
    /* TEST151: the live press may keep a moved vantage target or a FLOOR/DIRT
     * destination reading (same_press); this late recovery keeps its own
     * premises, the same full choice (TEST111) and a FLOOR destination. */
    if(tile(&p->before,dx[d],dy[d])!=NG2_TILE_FLOOR||tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||!quiet_gate_scene(p,scene,&latest)||!choose_step(p,&p->before,&before)
        ||!same_choice(&before,&p->command_choice)||!same_choice(&before,&latest))return 0;
    if(out)*out=latest;
    return 1;
}
static int continuous_allowed(int validation){
    return validation==NG2_REVALIDATE_CONTINUOUS_ALLOWED||validation==NG2_REVALIDATE_FRESH_ALLOWED;
}
/* Retiring an unsent door ticket grants no replacement input. Keep its
 * original geometric permission fixed while independent later captures and
 * a fresh HUD fit establish a new, bounded action. */
static int gate_refresh_scene(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->gate_refresh_anchor;
    const NG2Decision *choice=&p->gate_refresh_choice;
    NG2Decision before,latest;int i,d=choice->direction;
    if(d<1||d>4||p->entrance.valid||choice->reason!=5||choice->obstacle!=NG2_TILE_DOOR
        ||choice->target_x!=dx[d]||choice->target_y!=dy[d]
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx[d],dy[d])!=NG2_TILE_DOOR||tile(scene,dx[d],dy[d])!=NG2_TILE_DOOR
        ||!gate_at(a,dx[d],dy[d])||!gate_at(scene,dx[d],dy[d])
        ||!same_gold(a,scene)||memcmp(a->protected_cells,scene->protected_cells,NG2_TILE_COUNT))return 0;
    for(i=0;i<5;++i)
        if(protected_at(scene,dx[i],dy[i])||protected_at(scene,dx[d]+dx[i],dy[d]+dy[i]))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],now=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(old==now)continue;
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)
            ||(now!=NG2_TILE_UNKNOWN&&now!=NG2_TILE_FLOOR&&now!=NG2_TILE_DIRT&&now!=NG2_TILE_STONE))return 0;
    }
    return choose_step(p,a,&before)
        &&choose_step(p,scene,&latest)
        &&same_choice(&before,choice)&&same_choice(&before,&latest);
}
static int terrain_refresh_scene(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->gate_refresh_anchor;
    const NG2Decision *choice=&p->gate_refresh_choice;
    NG2Decision before,latest;int i,d=choice->direction;
    if(d<1||d>4||choice->reason!=7||choice->obstacle!=NG2_TILE_FLOOR
        ||choice->target_x!=dx[d]||choice->target_y!=dy[d]
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx[d],dy[d])!=NG2_TILE_FLOOR||tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||!same_gold(a,scene)||memcmp(a->protected_cells,scene->protected_cells,NG2_TILE_COUNT))return 0;
    for(i=0;i<5;++i)
        if(protected_at(scene,dx[i],dy[i])||protected_at(scene,dx[d]+dx[i],dy[d]+dy[i]))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],now=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(old==now)continue;
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)
            ||(now!=NG2_TILE_UNKNOWN&&now!=NG2_TILE_FLOOR&&now!=NG2_TILE_DIRT&&now!=NG2_TILE_STONE))return 0;
    }
    return choose_step(p,a,&before)
        &&choose_step(p,scene,&latest)
        &&same_choice(&before,choice)&&same_choice(&before,&latest);
}
static int start_gate_refresh(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2ControllerEvent *e=event(p);NG2Motion unresolved,texture;uint64_t budget,aligned;
    if(p->gate_refresh_used||p->gate_refresh_state||p->stationary_gate_retry_waiting
        ||p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||!p->command.id
        ||p->s.current_command_id!=p->command.id||!e||e->command.id!=p->command.id||e->begin_ns||e->outcome
        ||p->finish_requested||p->s.terminal||p->s.goods||!p->s.lead_confirmed||!p->s.moves
        ||p->s.inputs>=16||!p->latest_verified_ns||!p->continuous_ticket_valid
        ||p->replan_pending||p->continuous_pending||p->proof_deadline||p->s.phase!=NG2_PHASE_WALK
        ||p->beat_failed||!ng2_beat_model_valid(&p->model)
        ||now>p->command.deadline_ns||now>p->continuous_ticket.deadline_ns
        ||now<p->command.source_start_ns||now-p->command.source_start_ns>FRESH
        ||now<p->command.phase_sample_ns||now-p->command.phase_sample_ns>FRESH
        ||now<p->model.last_ns||now-p->model.last_ns>FRESH
        ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned))return 0;
    budget=minimum(p->latest_verified_ns+12*SECOND,p->s.walk_started_ns+45*SECOND);
    budget=minimum(budget,session_bound(p));
    if(p->command_sync_deadline)budget=minimum(budget,p->command_sync_deadline);
    if(now>=budget)return 0;
    p->gate_refresh_anchor=p->before;p->gate_refresh_choice=p->command_choice;
    if(!gate_refresh_scene(p,scene)
        ||!view_motion(p,&p->before,scene,p->command.direction,&unresolved)
        ||unresolved.kind!=NG2_MOTION_UNKNOWN
        ||!view_motion(p,scene,scene,p->command.direction,&texture)
        ||texture.kind!=NG2_BLOCKED||texture.dx||texture.dy)return 0;
    p->gate_refresh_used=1;p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;
    p->gate_refresh_deadline=budget;p->gate_refresh_prefix=p->s.last_completed_id;
    p->gate_refresh_previous=*scene;p->gate_refresh_previous_start=start;p->gate_refresh_previous_end=end;
    p->gate_refresh_proof_id=0;
    p->sync_ns=p->latest_verified_ns;
    ++p->recovery.episode_id;++p->recovery.post_move_reacquisitions;
    p->recovery.mode=NG2_RECOVERY_POST_MOVE;
    recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,now,id);
    not_sent(p,end,NG2_REASON_SCREEN);
    clear_slots(p);clear_model(p);p->motion_wait.active=0;p->visual_phase_failed=0;
    p->s.phase=NG2_PHASE_SYNC;
    return 1;
}
/* This apparent opening happened before begin, so it is not input success.
 * Withdraw the dig ticket and observe the newly visible floor independently;
 * the old model may remain useful, but neither the old ID nor credit survives. */
static int start_terrain_refresh(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2ControllerEvent *e=event(p);NG2Decision before,latest;NG2Motion opening,texture;
    uint64_t budget,aligned;int i,d=p->command.direction;
    if(p->terrain_refresh_used||p->gate_refresh_state||p->stationary_gate_retry_waiting
        ||p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||d<1||d>4||!p->command.id
        ||p->s.current_command_id!=p->command.id||!e||e->command.id!=p->command.id||e->begin_ns||e->outcome
        ||p->finish_requested||p->s.terminal||p->s.goods||!p->s.lead_confirmed||!p->s.moves
        ||p->s.inputs>=16||!p->latest_verified_ns||!p->continuous_ticket_valid
        ||p->replan_pending||p->continuous_pending||p->proof_deadline||p->s.phase!=NG2_PHASE_WALK
        ||p->beat_failed||!ng2_beat_model_valid(&p->model)
        ||now>p->command.deadline_ns||now>p->continuous_ticket.deadline_ns
        ||now<p->command.source_start_ns||now-p->command.source_start_ns>FRESH
        ||now<p->command.phase_sample_ns||now-p->command.phase_sample_ns>FRESH
        ||now<p->model.last_ns||now-p->model.last_ns>FRESH
        ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned)
        ||p->before.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||p->before.goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||p->before.gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(&p->before,dx[d],dy[d])!=NG2_TILE_DIRT||tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||!same_gold(&p->before,scene)
        ||memcmp(p->before.protected_cells,scene->protected_cells,NG2_TILE_COUNT))return 0;
    budget=minimum(p->latest_verified_ns+12*SECOND,p->s.walk_started_ns+45*SECOND);
    budget=minimum(budget,session_bound(p));
    if(p->command_sync_deadline)budget=minimum(budget,p->command_sync_deadline);
    if(now>=budget)return 0;
    for(i=0;i<5;++i)
        if(protected_at(scene,dx[i],dy[i])||protected_at(scene,dx[d]+dx[i],dy[d]+dy[i]))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int a=p->before.tiles[i],b=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(a==b||(x==dx[d]&&y==dy[d]))continue;
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||(a!=NG2_TILE_UNKNOWN&&a!=NG2_TILE_FLOOR&&a!=NG2_TILE_DIRT&&a!=NG2_TILE_STONE)
            ||(b!=NG2_TILE_UNKNOWN&&b!=NG2_TILE_FLOOR&&b!=NG2_TILE_DIRT&&b!=NG2_TILE_STONE))return 0;
    }
    if(!choose_step(p,&p->before,&before)
        ||!same_choice(&before,&p->command_choice)||before.direction!=d||before.reason!=6
        ||before.target_x!=dx[d]||before.target_y!=dy[d]||before.obstacle!=NG2_TILE_DIRT
        ||!choose_step(p,scene,&latest)
        ||latest.direction!=d||latest.reason!=7||latest.target_x!=dx[d]||latest.target_y!=dy[d]
        ||latest.obstacle!=NG2_TILE_FLOOR
        ||!view_motion(p,&p->before,scene,d,&opening)||opening.kind!=NG2_TERRAIN_OPENED||opening.dx||opening.dy
        ||!view_motion(p,scene,scene,d,&texture)||texture.kind!=NG2_BLOCKED||texture.dx||texture.dy)return 0;
    p->terrain_refresh_used=1;p->terrain_refresh_active=1;
    p->gate_refresh_anchor=*scene;p->gate_refresh_choice=latest;
    p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;p->gate_refresh_proof_id=0;
    p->gate_refresh_deadline=budget;p->gate_refresh_prefix=p->s.last_completed_id;
    p->gate_refresh_previous=*scene;p->gate_refresh_previous_start=start;p->gate_refresh_previous_end=end;
    p->sync_ns=p->latest_verified_ns;
    ++p->recovery.episode_id;++p->recovery.post_move_reacquisitions;p->recovery.mode=NG2_RECOVERY_POST_MOVE;
    recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,now,id);
    not_sent(p,end,NG2_REASON_SCREEN);
    clear_slots(p);p->motion_wait.active=0;p->visual_phase_failed=0;p->s.phase=NG2_PHASE_SYNC;
    p->proof_capture_id=id;
    return 1;
}
/* Only this closed, two-cell floor approach extends observation refresh to
 * remote STONE palette changes. All nearby material and the gold bracket
 * remain the fixed formal permission, not a transitive motion reference. */
static int closed_approach_refresh(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->gate_refresh_anchor;
    const NG2Decision *choice=&p->gate_refresh_choice;
    int i,gold=0,d=choice->direction,x,y;
    if(d<1||d>4||p->entrance.valid||!p->s.lead_confirmed||!level_moves(p)
        ||choice->reason!=7||choice->obstacle!=NG2_TILE_FLOOR
        ||choice->target_x!=2*dx[d]||choice->target_y!=2*dy[d]
        ||a->goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN)return 0;
    x=3*dx[d];y=3*dy[d];
    if(tile(a,x,y)!=NG2_TILE_DOOR||tile(scene,x,y)!=NG2_TILE_DOOR
        ||tile(a,x+dy[d],y-dx[d])!=NG2_TILE_GOLD
        ||tile(a,x-dy[d],y+dx[d])!=NG2_TILE_GOLD
        ||tile(scene,x+dy[d],y-dx[d])!=NG2_TILE_GOLD
        ||tile(scene,x-dy[d],y+dx[d])!=NG2_TILE_GOLD)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        x=i%23-11;y=i/23-5;
        gold+=a->tiles[i]==NG2_TILE_GOLD;
        if(((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))
            &&(a->tiles[i]!=scene->tiles[i]||a->protected_cells[i]!=scene->protected_cells[i]))return 0;
    }
    return gold==2;
}
/* The distance-one form remains a separate formal scope. Nearby material
 * and the complete old/new Decision are still checked before a fresh pair. */
static int closed_floor_refresh(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->gate_refresh_anchor;int i,d=p->gate_refresh_choice.direction;
    if(p->passage_active||p->entrance.valid||!p->s.lead_confirmed||!level_moves(p)
        ||!closed_floor_one_ahead(a,scene,&p->gate_refresh_choice))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5;
        if(((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))
            &&(a->tiles[i]!=scene->tiles[i]||a->protected_cells[i]!=scene->protected_cells[i]))return 0;
    }
    return 1;
}
static int observation_refresh_scene(const NG2Controller *p,const NG2Scene *scene,
    NG2Decision *changed_choice){
    const NG2Scene *a=&p->gate_refresh_anchor;
    const NG2Decision *choice=&p->gate_refresh_choice;
    NG2Decision before,latest;NG2Motion still;int i,stone_change=0,d=choice->direction;
    if(d<1||d>4||choice->obstacle!=NG2_TILE_FLOOR
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR||a->goods!=scene->goods
        ||scene->goods<NG2_GOODS_UNKNOWN||scene->goods>NG2_GOODS_PARTIAL
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(a,dx[d],dy[d])!=NG2_TILE_FLOOR||tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||!same_gold(a,scene)||memcmp(a->protected_cells,scene->protected_cells,NG2_TILE_COUNT))return 0;
    for(i=0;i<5;++i)
        if(protected_route_cell(a,scene,dx[i],dy[i])
            ||protected_route_cell(a,scene,dx[d]+dx[i],dy[d]+dy[i]))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],now=scene->tiles[i];
        if(old==now)continue;
        if(a->protected_cells[i]||scene->protected_cells[i])return 0;
        if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT)
            ||(now!=NG2_TILE_UNKNOWN&&now!=NG2_TILE_FLOOR&&now!=NG2_TILE_DIRT)){
            if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)
                ||(now!=NG2_TILE_UNKNOWN&&now!=NG2_TILE_FLOOR&&now!=NG2_TILE_DIRT&&now!=NG2_TILE_STONE))return 0;
            stone_change=1;
        }
    }
    /* TEST159 (FR-158-REFRESH-STILL-VIEW): once a re-look is running, each
     * later frame of a vantage re-look, and each later frame with a STONE
     * change in the other re-looks, is compared with its fixed anchor by the
     * one still-view cell rule (TEST149), as at every other place that waits
     * while the player stands still; frames of the other re-looks without a
     * STONE change keep the check above (UNKNOWN, FLOOR and DIRT changes off
     * protection). A far reading and the anchor of a new vantage need no
     * exact match; the 3x3 of the player and of the destination, protection,
     * gold, doors, items, the goods, the same choice and zero image motion
     * still hold. The closed-entrance cases this replaces for a running
     * re-look also required no known shop entrance and unknown goods; the
     * still-view rule does not, as elsewhere. Starting a re-look is a new
     * judgement and keeps its own permissions. */
    if(p->observation_refresh_active==NG2_OBSERVATION_REFRESH_VANTAGE_REPLAN
        &&!still_view_tiles(p,a,scene,d))return 0;
    if((p->observation_refresh_active==NG2_OBSERVATION_REFRESH_SIDE_OPENING
            ||p->observation_refresh_active==NG2_OBSERVATION_REFRESH_VANTAGE_REPLAN)
        &&(!view_motion(p,a,scene,d,&still)||still.kind!=NG2_BLOCKED||still.dx||still.dy))return 0;
    if(!choose_step(p,a,&before)||!choose_step(p,scene,&latest)||!same_choice(&before,choice))return 0;
    if(!same_choice(&before,&latest)){
        /* A failed cached-source proof never supplies a replacement choice.
         * Both real chooser results are evaluated once, without rescue. */
        if(changed_choice)*changed_choice=latest;
        return 0;
    }
    return !stone_change||((p->observation_refresh_active?still_view_tiles(p,a,scene,d):
            closed_approach_refresh(p,scene)||closed_floor_refresh(p,scene))
        &&view_motion(p,a,scene,d,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy);
}
/* A single newly lit side floor can shorten a known-gold approach before
 * begin. This is a new observation route, never a dig or movement credit. */
static int side_opening_floor(const NG2Controller *p,const NG2Scene *scene,
    const NG2Decision *latest){
    const NG2Scene *a=&p->before;const NG2Decision *old=&p->command_choice;
    int d=old->direction,n=latest->direction;
    if(p->passage_active||p->entrance.valid||d<1||d>4||n<1||n>4
        ||d!=p->command.direction||dx[d]*dx[n]+dy[d]*dy[n]
        ||old->reason!=8||latest->reason!=8
        ||old->obstacle!=NG2_TILE_FLOOR||latest->obstacle!=NG2_TILE_FLOOR
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||a->goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||!actual_gold(a)||!same_gold(a,scene)
        ||!safe_floor(a,d)||!safe_floor(scene,d)||!safe_floor(scene,n)
        ||tile(a,dx[n],dy[n])!=NG2_TILE_DIRT||tile(scene,dx[n],dy[n])!=NG2_TILE_FLOOR)return 0;
    return 1;
}
static int side_opening_refresh_scene(const NG2Controller *p,const NG2Scene *scene,
    const NG2Decision *latest){
    const NG2Scene *a=&p->before;int i,changed=0,n=latest->direction;
    if(!side_opening_floor(p,scene,latest))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        if(a->protected_cells[i]||scene->protected_cells[i]
            ||a->tiles[i]==NG2_TILE_ITEM||scene->tiles[i]==NG2_TILE_ITEM)return 0;
        if(a->tiles[i]==scene->tiles[i])continue;
        if(i!=tile_index(dx[n],dy[n]))return 0;
        ++changed;
    }
    return changed==1;
}
/* One side floor may become visible together with one remote DIRT restriction.
 * This is a separate observation permission, never a broad monotone rule or
 * a MOVE credit. The fixed latest anchor needs an independent exact reproof. */
static int composite_side_opening_refresh_scene(const NG2Controller *p,const NG2Scene *scene,
    const NG2Decision *latest){
    const NG2Scene *a=&p->before;int i,opened=0,restricted=0,d=p->command.direction,n=latest->direction;
    if(p->cycle_full_framing||p->entry.active||p->lower.active
        ||!side_opening_floor(p,scene,latest))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,old=a->tiles[i],now=scene->tiles[i];
        if(a->protected_cells[i]||scene->protected_cells[i]
            ||old==NG2_TILE_ITEM||now==NG2_TILE_ITEM)return 0;
        if(old==now)continue;
        if(x==dx[n]&&y==dy[n]&&old==NG2_TILE_DIRT&&now==NG2_TILE_FLOOR){++opened;continue;}
        if(old!=NG2_TILE_DIRT||now!=NG2_TILE_STONE
            ||(abs(x)<=1&&abs(y)<=1)
            ||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||(abs(x-dx[n])<=1&&abs(y-dy[n])<=1))return 0;
        ++restricted;
    }
    return opened==1&&restricted==1;
}
/* A different observed-floor vantage can become shorter without changing the
 * already observed next step. Only the discarded route may lose one remote
 * STONE observation; the new step's entire local material remains fixed. */
static int vantage_replan_refresh_scene(const NG2Controller *p,const NG2Scene *scene,
    const NG2Decision *latest){
    const NG2Scene *a=&p->before;const NG2Decision *old=&p->command_choice;
    int i,stone_loss=0,opened=0,d=old->direction,n=latest->direction;
    /* latest is supplied only after observation_refresh_scene's one normal
     * old-choice calculation matched the complete cached permission. A failed
     * source calculation leaves it zero and must never be retried here. */
    if(p->passage_active||p->entrance.valid||p->cycle_full_framing||p->entry.active||p->lower.active
        ||d<1||d>4||n<1||n>4||d!=p->command.direction||dx[d]*dx[n]+dy[d]*dy[n]
        ||old->reason!=8||latest->reason!=8
        ||old->obstacle!=NG2_TILE_FLOOR||latest->obstacle!=NG2_TILE_FLOOR
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||a->goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||!actual_gold(a)||!same_gold(a,scene)
        ||!safe_floor(a,d)||!safe_floor(scene,d)||!safe_floor(a,n)||!safe_floor(scene,n)
        ||tile(a,latest->target_x,latest->target_y)!=NG2_TILE_FLOOR
        ||tile(scene,latest->target_x,latest->target_y)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,before=a->tiles[i],after=scene->tiles[i];
        if(a->protected_cells[i]||scene->protected_cells[i]
            ||before==NG2_TILE_ITEM||after==NG2_TILE_ITEM)return 0;
        if(before==after)continue;
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[n])<=1&&abs(y-dy[n])<=1)
            ||(x==latest->target_x&&y==latest->target_y))return 0;
        if(before==NG2_TILE_STONE&&after==NG2_TILE_UNKNOWN){++stone_loss;continue;}
        if((before!=NG2_TILE_UNKNOWN&&before!=NG2_TILE_FLOOR&&before!=NG2_TILE_DIRT)
            ||(after!=NG2_TILE_UNKNOWN&&after!=NG2_TILE_FLOOR&&after!=NG2_TILE_DIRT))return 0;
        if(before==NG2_TILE_DIRT&&after==NG2_TILE_FLOOR&&x*dx[n]+y*dy[n]>1)++opened;
    }
    return stone_loss==1&&opened>0;
}
static uint64_t route120_limit(const NG2Controller *p){
    return minimum(p->route120.P,p->route120.W);
}
static int route120_world(const NG2Controller *p){
    const NG2RouteObservation120 *r=&p->route120;
    return r->active&&r->owner==p->s.started_ns&&r->level==p->cycle.level_id
        &&r->verified==p->latest_verified_ns&&r->prefix==p->s.last_completed_id
        &&r->prefix==p->last_observed_prefix&&!p->finish_requested&&!p->s.terminal
        &&!p->s.goods&&!p->cycle.candidate_latched&&p->s.x==r->x&&p->s.y==r->y
        &&p->s.inputs==r->inputs&&p->s.moves==r->moves&&p->s.restarts==r->restarts
        &&p->passage_active==r->passage&&p->passage_bit==r->bit
        &&p->passage_unlocalized_gold==r->unlocalized&&!p->passage_wait_kind
        &&p->passage_pending==r->pending&&p->passage_inspected==r->inspected
        &&p->passage_unresolved==r->unresolved&&p->passage_closed==r->closed
        &&!memcmp(p->visits,r->visits,sizeof(r->visits))
        &&!memcmp(&p->entrance,&r->entrance,sizeof(r->entrance));
}
static int route120_static(const NG2Controller *p,const NG2Scene *scene){
    const NG2RouteObservation120 *r=&p->route120;NG2Decision choice;
    return route120_world(p)&&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_UNKNOWN
        &&scene->gold_state==r->anchor.gold_state
        &&!memcmp(r->anchor.tiles,scene->tiles,NG2_TILE_COUNT)
        &&!memcmp(r->anchor.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
        &&safe_step(p,scene,r->choice.direction)
        &&choose_step(p,scene,&choice)&&same_choice(&choice,&r->choice);
}
static int route120_proof(const NG2Controller *p,uint64_t now){
    const NG2RouteObservation120 *r=&p->route120;const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    if(!route120_static(p,&p->scene)||now>=route120_limit(p)||!fresh(p,now)
        ||!r->proof_id||r->proof_id!=p->gate_refresh_proof_id||r->proof_id!=p->s.last_capture_id
        ||r->proof_start!=p->s.last_capture_start_ns||r->proof_end!=p->s.last_capture_end_ns
        ||r->proof_id<=r->anchor_id||r->proof_start<r->anchor_end
        ||p->model_capture_id<r->proof_id||!ng2_beat_model_valid(&p->model)
        ||memcmp(&r->proof,&p->scene,sizeof(r->proof))||!e||e->begin_ns)return 0;
    if(r->issued)return p->s.input_state==1&&p->s.current_command_id==r->ticket.id
        &&!memcmp(&p->command,&r->ticket,sizeof(r->ticket))
        &&!memcmp(&e->command,&r->ticket,sizeof(r->ticket))&&!e->outcome;
    return !p->s.input_state&&!p->s.current_command_id&&e->outcome==3
        &&!memcmp(&e->command,&r->retired,sizeof(r->retired));
}
static int route120_start(NG2Controller *p,const NG2Scene *scene,const NG2Decision *choice,
    uint64_t id,uint64_t start,uint64_t end,uint64_t now,uint64_t P,uint64_t W,uint64_t period,int kind){
    NG2RouteObservation120 *r=&p->route120;NG2ControllerEvent *e=event(p);
    if(r->active||r->used_verified==p->latest_verified_ns||!p->latest_verified_ns
        ||!e||e->begin_ns||p->s.input_state==2||p->s.input_state==3||p->s.input_state==4
        ||p->finish_requested||p->s.terminal||p->s.goods||p->cycle.candidate_latched
        ||now>=P||now>=W||!period||id<=p->s.last_capture_id||start<p->s.last_capture_end_ns
        ||end<=start||now<end||now-start>FRESH)return 0;
    memset(r,0,sizeof(*r));r->active=1;r->kind=kind;r->used_verified=p->latest_verified_ns;
    r->owner=p->s.started_ns;r->level=p->cycle.level_id;r->prefix=p->s.last_completed_id;
    r->verified=p->latest_verified_ns;r->P=P;r->W=minimum(W,P);r->period=period;
    r->x=p->s.x;r->y=p->s.y;r->inputs=p->s.inputs;r->moves=p->s.moves;r->restarts=p->s.restarts;
    r->passage=p->passage_active;r->bit=p->passage_bit;r->unlocalized=p->passage_unlocalized_gold;
    r->pending=p->passage_pending;r->inspected=p->passage_inspected;
    r->unresolved=p->passage_unresolved;r->closed=p->passage_closed;
    r->entrance=p->entrance;memcpy(r->visits,p->visits,sizeof(r->visits));
    r->retired=p->command;r->anchor=*scene;r->choice=*choice;
    r->anchor_id=id;r->anchor_start=start;r->anchor_end=end;
    not_sent(p,end,NG2_REASON_SCREEN);
    clear_stationary_wait(p);clear_slots(p);p->preparation_epoch=0;
    p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;p->gate_refresh_proof_id=0;
    p->gate_refresh_deadline=route120_limit(p);p->gate_refresh_prefix=r->prefix;
    p->gate_refresh_choice=*choice;p->observation_refresh_active=NG2_OBSERVATION_REFRESH_ROUTE120;
    p->terrain_refresh_active=0;p->motion_wait.active=0;p->visual_phase_failed=0;
    p->proof_capture_id=id;p->sync_ns=p->latest_verified_ns;
    p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->s.phase=NG2_PHASE_SYNC;
    ++p->recovery.episode_id;++p->recovery.post_move_reacquisitions;
    recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,now,id);
    return 1;
}
static int route120_update(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2RouteObservation120 *r=&p->route120;NG2ControllerEvent *e=event(p);NG2Motion zero;
    if(now>=route120_limit(p)){finish(p,now,NG2_REASON_BEAT);return 0;}
    if(id==r->anchor_id)return 1;
    r->proof_id=0;p->gate_refresh_proof_id=0;
    if(id<r->anchor_id||start<r->anchor_end||end<=start||now<end||now-start>FRESH
        ||!route120_static(p,scene)||!e||e->begin_ns
        ||(r->issued?(p->s.input_state!=1||p->s.current_command_id!=r->ticket.id||e->outcome
            ||memcmp(&p->command,&r->ticket,sizeof(r->ticket))
            ||memcmp(&e->command,&r->ticket,sizeof(r->ticket))):
            (p->s.input_state||p->s.current_command_id||e->outcome!=3
                ||memcmp(&e->command,&r->retired,sizeof(r->retired))))
        ||!view_motion(p,&r->anchor,scene,r->choice.direction,&zero)){
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(zero.kind==NG2_BLOCKED&&!zero.dx&&!zero.dy){
        r->proof=*scene;r->proof_id=id;r->proof_start=start;r->proof_end=end;
        p->gate_refresh_proof_id=id;p->proof_capture_id=id;
        if(!r->issued)p->gate_refresh_state=NG2_GATE_REFRESH_READY;
    }else if(!r->issued&&zero.kind==NG2_MOTION_UNKNOWN&&!zero.dx&&!zero.dy){
        p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;
        clear_recovery_slot(p);p->s.next_target_ns=0;
    }else {finish(p,now,NG2_REASON_SCREEN);return 0;}
    return 1;
}
/* Four concrete changes explain the old GOLD vantage's new orthogonal
 * floor route; this is not a general STONE/DIRT quietness rule. */
static int gold_vantage_route120(const NG2Controller *p,const NG2Scene *scene,NG2Decision *latest){
    const NG2Scene *a=&p->before;NG2Decision before;int i,d=p->command.direction,n,loss=0,opening=0,reveal=0,stone=0,gold=0;
    if(d<1||d>4||p->passage_active||p->entrance.valid
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||!same_gold(a,scene)||!choose_step(p,a,&before)||!same_choice(&before,&p->command_choice)
        ||!choose_step(p,scene,latest)||before.reason!=8||latest->reason!=8
        ||before.obstacle!=NG2_TILE_FLOOR||latest->obstacle!=NG2_TILE_FLOOR)return 0;
    n=latest->direction;
    if(n<1||n>4||dx[d]*dx[n]+dy[d]*dy[n]||!safe_step(p,a,d)||!safe_step(p,scene,d)
        ||!safe_step(p,a,n)||!safe_step(p,scene,n)
        ||tile(a,latest->target_x,latest->target_y)!=NG2_TILE_FLOOR
        ||tile(scene,latest->target_x,latest->target_y)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,old=a->tiles[i],now=scene->tiles[i];
        if(a->protected_cells[i]||scene->protected_cells[i]||old==NG2_TILE_ITEM||now==NG2_TILE_ITEM)return 0;
        gold+=old==NG2_TILE_GOLD;if(old==now)continue;
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||(abs(x-dx[n])<=1&&abs(y-dy[n])<=1)
            ||(x==latest->target_x&&y==latest->target_y))return 0;
        if(x==3*dx[d]&&y==3*dy[d]&&old==NG2_TILE_FLOOR&&now==NG2_TILE_DIRT)++loss;
        else if(x==-2*dx[d]&&y==-2*dy[d]&&old==NG2_TILE_DIRT&&now==NG2_TILE_FLOOR)++opening;
        else if(old==NG2_TILE_UNKNOWN&&now==NG2_TILE_FLOOR)++reveal;
        else if(old==NG2_TILE_STONE&&now==NG2_TILE_DIRT)++stone;
        else return 0;
    }
    return gold==2&&loss==1&&opening==1&&reveal==1&&stone==1;
}
/* TEST161 (FR-160-UNREADABLE-DEST): TEST160 lap 2 (32b51ff3): a wall
 * torch's flame below the observed floor the walk was about to step onto
 * made that one cell read UNKNOWN for a frame, the player standing still
 * and every other cell a still view. A frame cannot show the destination
 * changed when it shows nothing there: it is no evidence either way. So a
 * frame whose destination, FLOOR in the anchor, reads UNKNOWN, and which
 * with that one cell read as FLOOR is a still view of the anchor (the one
 * still-view cell rule, the same state, goods, gold and protection, the same
 * choice, zero image motion), neither proves nor refutes the step. The
 * unsent step is withdrawn and never sent on such a frame; a later readable
 * frame must prove the step as every re-look does, within two beats of the
 * first unreadable frame. */
static int unreadable_destination(const NG2Controller *p,const NG2Scene *a,const NG2Scene *scene,
    const NG2Decision *choice){
    NG2Scene read;NG2Decision before,latest;NG2Motion still;
    int d=choice->direction,i=d>=1&&d<=4?tile_index(dx[d],dy[d]):-1;
    if(i<0||choice->obstacle!=NG2_TILE_FLOOR
        ||a->tiles[i]!=NG2_TILE_FLOOR||scene->tiles[i]!=NG2_TILE_UNKNOWN
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR||a->goods!=scene->goods
        ||a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||!same_gold(a,scene)||memcmp(a->protected_cells,scene->protected_cells,NG2_TILE_COUNT))return 0;
    read=*scene;read.tiles[i]=NG2_TILE_FLOOR;
    return still_view_tiles(p,a,&read,d)
        &&choose_step(p,a,&before)&&choose_step(p,&read,&latest)
        &&same_choice(&before,choice)&&same_choice(&before,&latest)
        &&view_motion(p,a,scene,d,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
/* An exhausted logical ticket need not end a stationary, known-floor walk.
 * Withdraw it first. A later independent pair and future preparation window
 * authorize a different ID; no old timing, epoch or input credit survives. */
static int start_observation_refresh(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2ControllerEvent *e=event(p);NG2Motion still,texture;NG2Decision latest={0};uint64_t budget,aligned;
    int d=p->command.direction,mode=1,unreadable=0;
    if(p->observation_refresh_count>=8||p->observation_refresh_verified==p->latest_verified_ns
        ||p->gate_refresh_state||p->stationary_gate_retry_waiting
        ||p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||d<1||d>4||!p->command.id
        ||p->s.current_command_id!=p->command.id||!e||e->command.id!=p->command.id||e->begin_ns||e->outcome
        ||p->finish_requested||p->s.terminal||p->s.goods||!p->s.lead_confirmed||!p->s.moves
        ||p->s.inputs>=16||!p->latest_verified_ns||!p->continuous_ticket_valid
        ||p->replan_pending||p->continuous_pending||p->proof_deadline||p->s.phase!=NG2_PHASE_WALK
        ||p->beat_failed||!ng2_beat_model_valid(&p->model)
        ||now>p->command.deadline_ns||now>p->continuous_ticket.deadline_ns
        ||now<p->command.source_start_ns||now-p->command.source_start_ns>FRESH
        ||now<p->command.phase_sample_ns||now-p->command.phase_sample_ns>FRESH
        ||now<p->model.last_ns||now-p->model.last_ns>FRESH
        ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned))return 0;
    budget=minimum(p->latest_verified_ns+12*SECOND,p->s.walk_started_ns+45*SECOND);
    budget=minimum(budget,session_bound(p));
    if(p->command_sync_deadline)budget=minimum(budget,p->command_sync_deadline);
    if(now>=budget)return 0;
    p->gate_refresh_anchor=p->before;p->gate_refresh_choice=p->command_choice;
    if(!observation_refresh_scene(p,scene,&latest)){
        if(side_opening_refresh_scene(p,scene,&latest))mode=NG2_OBSERVATION_REFRESH_SIDE_OPENING;
        else if(composite_side_opening_refresh_scene(p,scene,&latest)
            ||vantage_replan_refresh_scene(p,scene,&latest))mode=NG2_OBSERVATION_REFRESH_VANTAGE_REPLAN;
        else if(gold_vantage_route120(p,scene,&latest))mode=NG2_OBSERVATION_REFRESH_ROUTE120;
        else if(unreadable_destination(p,&p->before,scene,&p->command_choice))unreadable=1;
        else return 0;
    }
    if(!view_motion(p,&p->before,scene,d,&still)||still.kind!=NG2_BLOCKED||still.dx||still.dy
        ||!view_motion(p,scene,scene,d,&texture)||texture.kind!=NG2_BLOCKED||texture.dx||texture.dy)return 0;
    if(mode==NG2_OBSERVATION_REFRESH_ROUTE120){
        budget=minimum(budget,p->command.source_start_ns+FRESH);
        budget=minimum(budget,p->command.phase_sample_ns+FRESH);
        if(!route120_start(p,scene,&latest,id,start,end,now,budget,
            minimum(budget,now+2*p->command_period),p->command_period,2))return 0;
        ++p->observation_refresh_count;p->observation_refresh_verified=p->latest_verified_ns;
        return 1;
    }
    ++p->observation_refresh_count;p->observation_refresh_verified=p->latest_verified_ns;
    p->observation_refresh_active=mode;
    /* An unreadable destination keeps the walk's own source as the anchor
     * and waits at most two beats for a frame that reads it. */
    if(unreadable)budget=minimum(budget,now+2*p->command_period);
    else p->gate_refresh_anchor=*scene;
    if(mode!=1)p->gate_refresh_choice=latest;
    p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;p->gate_refresh_proof_id=0;
    p->gate_refresh_deadline=budget;p->gate_refresh_prefix=p->s.last_completed_id;
    p->gate_refresh_previous=*scene;p->gate_refresh_previous_start=start;p->gate_refresh_previous_end=end;
    p->sync_ns=p->latest_verified_ns;
    ++p->recovery.episode_id;++p->recovery.post_move_reacquisitions;p->recovery.mode=NG2_RECOVERY_POST_MOVE;
    recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,now,id);
    not_sent(p,end,NG2_REASON_SCREEN);
    clear_slots(p);p->motion_wait.active=0;p->visual_phase_failed=0;p->s.phase=NG2_PHASE_SYNC;
    p->proof_capture_id=id;
    return 1;
}
/* UNKNOWN never becomes a motion result here. Retire the unsent permission,
 * keep its original world/Scene fixed, and wait for direct strict evidence. */
static int stationary_wait_world(const NG2Controller *p){
    return p->s.x==p->stationary_wait_x&&p->s.y==p->stationary_wait_y
        &&p->s.inputs==p->stationary_wait_inputs&&p->s.moves==p->stationary_wait_moves
        &&!memcmp(p->visits,p->stationary_wait_visits,sizeof(p->visits))
        &&!memcmp(&p->entrance,&p->stationary_wait_entrance,sizeof(p->entrance))
        &&p->passage_active==p->stationary_wait_passage&&p->passage_bit==p->stationary_wait_bit
        &&!p->passage_wait_kind&&p->passage_pending==p->stationary_wait_pending
        &&p->passage_inspected==p->stationary_wait_inspected
        &&p->passage_unresolved==p->stationary_wait_unresolved
        &&p->passage_closed==p->stationary_wait_closed;
}
static int stationary_wait_scene(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->gate_refresh_anchor;const NG2Decision *choice=&p->gate_refresh_choice;
    NG2Decision before,latest;int i,d=choice->direction;
    if(!stationary_wait_world(p)||d<1||d>4||choice->obstacle!=NG2_TILE_FLOOR
        ||choice->reason!=(p->stationary_wait_passage?10:8)
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||!safe_step(p,a,d)||!safe_step(p,scene,d)
        ||!same_gold(a,scene)||memcmp(a->protected_cells,scene->protected_cells,NG2_TILE_COUNT))return 0;
    if(p->stationary_wait_passage){if(!passage_floor(a)||!passage_floor(scene))return 0;}
    else if(a->gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||!has_gold_tiles(a))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest_tile=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(old==latest_tile)continue;
        if(a->protected_cells[i]||(!p->stationary_wait_passage
                &&((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)))
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)
            ||(latest_tile!=NG2_TILE_UNKNOWN&&latest_tile!=NG2_TILE_FLOOR
                &&latest_tile!=NG2_TILE_DIRT&&latest_tile!=NG2_TILE_STONE))return 0;
    }
    return choose_step(p,a,&before)&&choose_step(p,scene,&latest)
        &&same_choice(&before,choice)&&same_choice(&before,&latest);
}
/* Observation, publication and begin share the same definitely-unsent owner.
 * Scalar evidence never rewrites normal Motion or grants displacement credit. */
static int stationary_source_owner(const NG2Controller *p){
    const NG2StationarySupport *s=&p->stationary_support;size_t i;int source=0;
    if(!p->stationary_wait_active||s->owner_start!=p->s.started_ns||s->trigger!=p->stationary_wait_trigger_id
        ||s->prefix!=p->gate_refresh_prefix||s->prefix!=p->s.last_completed_id
        ||s->W!=p->gate_refresh_deadline||s->P!=p->stationary_wait_parent)return 0;
    for(i=0;i<p->event_count;++i){
        const NG2ControllerEvent *e=&p->events[i];
        if(e->command.id==s->source_command&&e->command.kind==NG2_ACTION_MOVE
            &&e->command.source_capture_id==s->source_id&&e->command.source_start_ns==s->source_start
            &&!e->begin_ns&&e->outcome==3){source=1;break;}
    }
    return source;
}
static int stationary_support_zero(const NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end){
    const NG2StationarySupport *s=&p->stationary_support;
    return s->active&&stationary_source_owner(p)&&id>s->id&&start>=s->end
        &&end>start&&end>=s->start&&end-s->start<=FRESH
        &&ng2_single_gold_dirt_support_zero(&p->gate_refresh_anchor,&s->scene,scene,
        p->gate_refresh_choice.direction);
}
static int stationary_current_owner(const NG2Controller *p){
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    return stationary_source_owner(p)&&!p->finish_requested&&!p->s.terminal&&!p->s.goods&&!p->cycle.candidate_latched
        &&(p->gate_refresh_state==NG2_GATE_REFRESH_READY||p->gate_refresh_state==NG2_GATE_REFRESH_ISSUED)
        &&p->last_observed_prefix==p->gate_refresh_prefix
        &&e&&e->command.id==p->command.id&&e->command.kind==NG2_ACTION_MOVE&&!e->begin_ns
        &&((p->s.input_state==0&&!p->s.current_command_id&&e->outcome==3)
            ||(p->s.input_state==1&&p->s.current_command_id==p->command.id&&!e->outcome));
}
static int stationary_wait_zero(const NG2Controller *p,const NG2Scene *scene,const NG2Motion *still,
    int32_t scoped_zero,uint64_t id,uint64_t start,uint64_t end){
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    if(still->kind==NG2_BLOCKED&&!still->dx&&!still->dy)return 1;
    if(still->kind!=NG2_MOTION_UNKNOWN||still->dx||still->dy
        ||!p->stationary_wait_active
        ||p->finish_requested||p->s.terminal||p->s.goods
        ||(p->s.input_state!=0&&p->s.input_state!=1)
        ||(p->gate_refresh_state!=NG2_GATE_REFRESH_OBSERVE
            &&p->gate_refresh_state!=NG2_GATE_REFRESH_READY
            &&p->gate_refresh_state!=NG2_GATE_REFRESH_ISSUED)
        ||p->s.last_completed_id!=p->gate_refresh_prefix
        ||p->last_observed_prefix!=p->gate_refresh_prefix
        ||!e||e->command.id!=p->command.id||e->command.kind!=NG2_ACTION_MOVE||e->begin_ns
        ||(p->s.input_state==0&&(p->s.current_command_id||e->outcome!=3))
        ||(p->s.input_state==1&&(p->s.current_command_id!=p->command.id||e->outcome))
        ||!stationary_wait_scene(p,scene))return 0;
    if(!p->stationary_wait_passage)return scoped_zero||stationary_support_zero(p,scene,id,start,end);
    return ng2_clear_singleton_stationary_zero(&p->gate_refresh_anchor,scene,
        p->gate_refresh_choice.direction)
        ||ng2_clear_plural_stationary_zero(&p->gate_refresh_anchor,scene,
            p->gate_refresh_choice.direction)
        ||ng2_clear_singleton_phase_stationary_zero(&p->gate_refresh_anchor,scene,
            p->gate_refresh_choice.direction)
        ||ng2_clear_plural_palette_stationary_zero(&p->gate_refresh_anchor,scene,
            p->gate_refresh_choice.direction)
        ||scoped_zero;
}
static int unlocalized_stationary_wait(const NG2Controller *p){
    return p->stationary_wait_active&&p->stationary_wait_passage
        &&unlocalized_gold_floor(&p->gate_refresh_anchor);
}
static uint64_t stationary_wait_limit(const NG2Controller *p){
    return p->gate_refresh_state==NG2_GATE_REFRESH_OBSERVE?
        minimum(p->gate_refresh_deadline,p->stationary_wait_parent):p->stationary_wait_parent;
}
/* Lost current proof withdraws an already-owned wait's permission, not its
 * fixed anchor or clocks. An issued replacement may retire only before begin. */
static int stationary_wait_observe(NG2Controller *p,const NG2Scene *scene,
    const NG2Motion *still,uint64_t id,uint64_t end,uint64_t now){
    NG2ControllerEvent *e=event(p);
    if(!p->stationary_wait_active||still->kind!=NG2_MOTION_UNKNOWN||still->dx||still->dy
        ||!stationary_wait_scene(p,scene)
        ||!e||e->command.kind!=NG2_ACTION_MOVE||e->command.id!=p->command.id||e->begin_ns)return 0;
    if(p->gate_refresh_state==NG2_GATE_REFRESH_ISSUED){
        if(p->s.input_state!=1||p->s.current_command_id!=p->command.id||e->outcome)return 0;
        not_sent(p,end,NG2_REASON_SCREEN);p->preparation_epoch=0;p->motion_wait.active=0;
    }else if((p->gate_refresh_state!=NG2_GATE_REFRESH_OBSERVE&&p->gate_refresh_state!=NG2_GATE_REFRESH_READY)
        ||p->s.input_state||p->s.current_command_id||e->outcome!=3)return 0;
    /* READY/ISSUED retained P only while direct proof stayed valid. Losing
     * it cannot reopen OBSERVE at or beyond its original two-beat W. */
    if(now>=p->gate_refresh_deadline){finish(p,now,NG2_REASON_BEAT);return 1;}
    p->stationary_qualification.valid=0;
    p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;p->gate_refresh_proof_id=0;
    p->proof_capture_id=id;clear_recovery_slot(p);p->s.next_target_ns=0;
    p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->s.phase=NG2_PHASE_SYNC;
    return 1;
}
static int stationary_wait_compare(const NG2Controller *p,const NG2Scene *scene,
    NG2Motion *still,int32_t *zero){
    *zero=0;
    if(unlocalized_stationary_wait(p))
        return ng2_unlocalized_passage_motion_zero(&p->gate_refresh_anchor,scene,
            p->gate_refresh_choice.direction,still,zero);
    if(!p->stationary_wait_passage)
        return ng2_single_gold_dirt_motion_zero(&p->gate_refresh_anchor,scene,
            p->gate_refresh_choice.direction,still,zero);
    return view_motion(p,&p->gate_refresh_anchor,scene,p->gate_refresh_choice.direction,still);
}
/* Observe has already proved these exact C-owned bytes. This capability
 * caches no matcher/model result; every live owner/window/phase gate remains. */
static int stationary_wait_proof(const NG2Controller *p,const NG2Scene *scene,uint64_t now){
    const NG2StationaryQualification *q=&p->stationary_qualification;
    const NG2StationarySupport *s=&p->stationary_support;
    return q->valid&&stationary_current_owner(p)&&stationary_wait_scene(p,scene)
        &&q->owner_start==p->s.started_ns&&q->trigger==p->stationary_wait_trigger_id
        &&q->source_command==s->source_command&&q->source_id==s->source_id&&q->source_start==s->source_start
        &&q->prefix==p->gate_refresh_prefix&&q->prefix==p->last_observed_prefix
        &&q->W==p->gate_refresh_deadline&&q->P==p->stationary_wait_parent
        &&q->capture_id==p->gate_refresh_proof_id&&q->capture_id==p->s.last_capture_id
        &&q->start==p->s.last_capture_start_ns&&q->end==p->s.last_capture_end_ns
        &&q->support_id==(s->active?s->id:0)&&q->support_start==(s->active?s->start:0)
        &&q->support_end==(s->active?s->end:0)&&q->support_qualified==(s->active?s->qualified:0)
        &&p->model_capture_id>=q->capture_id&&fresh(p,now)&&now<stationary_wait_limit(p)
        &&!memcmp(scene,&p->scene,sizeof(*scene))&&!memcmp(&q->scene,&p->scene,sizeof(*scene));
}
static void stationary_qualify_current(NG2Controller *p,uint64_t id,uint64_t start,uint64_t end,uint64_t prefix){
    NG2StationaryQualification *q=&p->stationary_qualification;
    const NG2StationarySupport *s=&p->stationary_support;
    q->valid=0;
    if(!stationary_current_owner(p)||!stationary_wait_scene(p,&p->scene)||!ng2_beat_model_valid(&p->model)
        ||!p->gate_refresh_proof_id||p->gate_refresh_proof_id!=id
        ||p->s.last_capture_id!=id||p->s.last_capture_start_ns!=start||p->s.last_capture_end_ns!=end
        ||p->last_observed_prefix!=prefix||prefix!=p->gate_refresh_prefix)return;
    q->owner_start=p->s.started_ns;q->trigger=p->stationary_wait_trigger_id;
    q->source_command=s->source_command;q->source_id=s->source_id;q->source_start=s->source_start;
    q->prefix=prefix;q->W=p->gate_refresh_deadline;q->P=p->stationary_wait_parent;
    q->capture_id=id;q->start=start;q->end=end;q->support_id=s->active?s->id:0;
    q->support_start=s->active?s->start:0;q->support_end=s->active?s->end:0;
    q->support_qualified=s->active?s->qualified:0;
    memcpy(&q->scene,&p->scene,sizeof(q->scene));q->valid=1;
}
static void record_change(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    int mask,int changed_tiles,int changed_protected,int allowed,int validation);
static int start_stationary_wait(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2ControllerEvent *e=event(p);NG2Motion unresolved,texture;uint64_t budget,aligned;
    int d=p->command.direction,mask,tiles,protected_cells;
    if(p->observation_refresh_count>=8||p->observation_refresh_verified==p->latest_verified_ns
        ||p->gate_refresh_state||p->stationary_gate_retry_waiting||p->passage_wait_kind
        ||p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||d<1||d>4||!p->command.id
        ||p->s.current_command_id!=p->command.id||!e||e->command.id!=p->command.id||e->begin_ns||e->outcome
        ||p->finish_requested||p->s.terminal||p->s.goods||!p->s.lead_confirmed||!p->s.moves
        ||p->s.inputs>=16||!p->latest_verified_ns||!p->continuous_ticket_valid
        ||p->replan_pending||p->continuous_pending||p->proof_deadline||p->s.phase!=NG2_PHASE_WALK
        ||p->beat_failed||!ng2_beat_model_valid(&p->model)
        ||now>p->command.deadline_ns||now>p->continuous_ticket.deadline_ns
        ||now<p->command.source_start_ns||now<p->command.phase_sample_ns
        ||now<p->model.last_ns||now-p->model.last_ns>FRESH
        ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned))return 0;
    budget=minimum(p->command.source_start_ns+FRESH,p->command.phase_sample_ns+FRESH);
    budget=minimum(budget,p->latest_verified_ns+12*SECOND);
    budget=minimum(budget,p->s.walk_started_ns+45*SECOND);
    budget=minimum(budget,session_bound(p));
    if(p->command_sync_deadline)budget=minimum(budget,p->command_sync_deadline);
    if(now>=budget)return 0;
    p->gate_refresh_anchor=p->before;p->gate_refresh_choice=p->command_choice;
    p->stationary_wait_x=p->s.x;p->stationary_wait_y=p->s.y;
    p->stationary_wait_inputs=p->s.inputs;p->stationary_wait_moves=p->s.moves;
    p->stationary_wait_entrance=p->entrance;
    memcpy(p->stationary_wait_visits,p->visits,sizeof(p->visits));
    p->stationary_wait_passage=p->passage_active;p->stationary_wait_bit=p->passage_bit;
    p->stationary_wait_pending=p->passage_pending;p->stationary_wait_inspected=p->passage_inspected;
    p->stationary_wait_unresolved=p->passage_unresolved;p->stationary_wait_closed=p->passage_closed;
    if(!stationary_wait_scene(p,scene)||!view_motion(p,&p->before,scene,d,&unresolved)
        ||unresolved.kind!=NG2_MOTION_UNKNOWN||!view_motion(p,scene,scene,d,&texture)
        ||texture.kind!=NG2_BLOCKED||texture.dx||texture.dy)return 0;
    mask=scene_change(&p->before,scene,&tiles,&protected_cells);
    if(mask&&p->passage_active)record_change(p,scene,id,mask,tiles,protected_cells,0,NG2_REVALIDATE_MOTION);
    ++p->observation_refresh_count;p->observation_refresh_verified=p->latest_verified_ns;
    p->stationary_wait_active=1;p->stationary_wait_parent=budget;p->stationary_wait_trigger_id=id;
    p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;p->gate_refresh_proof_id=0;
    p->gate_refresh_deadline=minimum(budget,now+2*p->command_period);
    p->gate_refresh_prefix=p->s.last_completed_id;
    memset(&p->stationary_support,0,sizeof(p->stationary_support));
    p->stationary_support.owner_start=p->s.started_ns;p->stationary_support.trigger=id;
    p->stationary_support.source_command=p->command.id;
    p->stationary_support.source_id=p->command.source_capture_id;
    p->stationary_support.source_start=p->command.source_start_ns;
    p->stationary_support.prefix=p->gate_refresh_prefix;
    p->stationary_support.W=p->gate_refresh_deadline;p->stationary_support.P=budget;
    p->gate_refresh_previous_start=start;p->gate_refresh_previous_end=end;
    p->sync_ns=p->latest_verified_ns;
    ++p->recovery.episode_id;++p->recovery.post_move_reacquisitions;p->recovery.mode=NG2_RECOVERY_POST_MOVE;
    recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,now,id);
    not_sent(p,end,NG2_REASON_SCREEN);clear_slots(p);
    p->motion_wait.active=0;p->visual_phase_failed=0;p->s.phase=NG2_PHASE_SYNC;p->proof_capture_id=id;
    return 1;
}
/* The retired unsent source still equals this fixed anchor before issuance.
 * Only a real Scene difference can use the existing nonzero-mask journal. */
static void record_stationary_failure(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,int validation){
    const NG2ControllerEvent *e=event(p);int mask,tiles,protected_cells;
    if(!p->stationary_wait_active||p->finish_requested||p->s.input_state
        ||(p->gate_refresh_state!=NG2_GATE_REFRESH_OBSERVE&&p->gate_refresh_state!=NG2_GATE_REFRESH_READY)
        ||p->command.kind!=NG2_ACTION_MOVE||!p->command.source_capture_id
        ||!e||e->command.id!=p->command.id||e->begin_ns||e->outcome!=3
        ||p->replan_pending||p->continuous_pending
        ||memcmp(&p->before,&p->gate_refresh_anchor,sizeof(p->before))
        ||id<=p->stationary_wait_trigger_id||start<p->gate_refresh_previous_end
        ||p->s.last_completed_id!=p->gate_refresh_prefix||!stationary_wait_world(p))return;
    mask=scene_change(&p->before,scene,&tiles,&protected_cells);
    if(mask)record_change(p,scene,id,mask,tiles,protected_cells,0,validation);
}
/* A previously strict current fixes position. It can hand off DATA to one
 * newly observed target; it cannot turn the original UNKNOWN pair into zero. */
static int stationary_route120(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now,uint64_t previous_proof){
    const NG2Scene *a=&p->gate_refresh_anchor,*prior=&p->scene;
    NG2Decision old,current,latest;NG2Motion zero;const NG2ControllerEvent *e=event(p);
    int i,d=p->gate_refresh_choice.direction,lost=0,revealed=0;
    if(!p->stationary_wait_active||!p->stationary_wait_passage||!stationary_wait_world(p)
        ||!stationary_source_owner(p)||p->gate_refresh_state!=NG2_GATE_REFRESH_READY
        ||p->s.input_state||p->s.current_command_id||!e||e->begin_ns||e->outcome!=3
        ||!previous_proof||previous_proof!=p->s.last_capture_id
        ||p->last_observed_prefix!=p->gate_refresh_prefix
        ||now>=p->gate_refresh_deadline||now>=p->stationary_wait_parent
        ||id<=p->s.last_capture_id||start<p->s.last_capture_end_ns
        ||!clear_gold_floor(a)||!clear_gold_floor(prior)||!clear_gold_floor(scene)
        ||!stationary_wait_scene(p,prior)||d<1||d>4
        ||!choose_step(p,a,&old)||!same_choice(&old,&p->gate_refresh_choice)
        ||!choose_step(p,prior,&current)||!same_choice(&old,&current)
        ||!choose_step(p,scene,&latest)||latest.direction!=d||latest.reason!=10
        ||latest.obstacle!=NG2_TILE_FLOOR||same_choice(&old,&latest)
        ||abs(latest.target_x)+abs(latest.target_y)>=abs(old.target_x)+abs(old.target_y)
        ||!safe_step(p,a,d)||!safe_step(p,prior,d)||!safe_step(p,scene,d)
        ||tile(a,latest.target_x,latest.target_y)!=NG2_TILE_FLOOR
        ||tile(prior,latest.target_x,latest.target_y)!=NG2_TILE_FLOOR
        ||tile(scene,latest.target_x,latest.target_y)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,before=a->tiles[i],last=prior->tiles[i],after=scene->tiles[i];
        if(a->protected_cells[i]||prior->protected_cells[i]||scene->protected_cells[i]
            ||before==NG2_TILE_ITEM||last==NG2_TILE_ITEM||after==NG2_TILE_ITEM
            ||before==NG2_TILE_GOLD||last==NG2_TILE_GOLD||after==NG2_TILE_GOLD
            ||before==NG2_TILE_DOOR||last==NG2_TILE_DOOR||after==NG2_TILE_DOOR)return 0;
        if(before==after){if(last!=after)return 0;continue;}
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))return 0;
        if(x==old.target_x&&y==old.target_y&&before==NG2_TILE_FLOOR
            &&last==NG2_TILE_FLOOR&&after==NG2_TILE_UNKNOWN)++lost;
        else if(before==NG2_TILE_UNKNOWN&&last==NG2_TILE_FLOOR&&after==NG2_TILE_FLOOR)++revealed;
        else return 0;
    }
    if(lost!=1||revealed!=1||!view_motion(p,a,prior,d,&zero)
        ||zero.kind!=NG2_BLOCKED||zero.dx||zero.dy||!view_motion(p,prior,scene,d,&zero)
        ||zero.kind!=NG2_BLOCKED||zero.dx||zero.dy)return 0;
    return route120_start(p,scene,&latest,id,start,end,now,p->stationary_wait_parent,
        p->gate_refresh_deadline,p->command_period,1);
}
static int update_stationary_wait(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2Motion still;int32_t zero;
    uint64_t deadline=stationary_wait_limit(p),previous_proof=p->gate_refresh_proof_id;
    if(now>=deadline){finish(p,now,NG2_REASON_BEAT);return 0;}
    if(id==p->stationary_wait_trigger_id)return 1; /* Trigger is not independent proof. */
    p->gate_refresh_proof_id=0;
    if(id<p->stationary_wait_trigger_id||start<p->gate_refresh_previous_end
        ||p->s.last_completed_id!=p->gate_refresh_prefix||!stationary_wait_world(p)){
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(!stationary_wait_compare(p,scene,&still,&zero)){
        record_stationary_failure(p,scene,id,start,NG2_REVALIDATE_MOTION);
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(p->stationary_wait_passage&&actual_gold(scene)){
        if(still.kind!=NG2_BLOCKED||still.dx||still.dy){
            record_stationary_failure(p,scene,id,start,NG2_REVALIDATE_MOTION);
            finish(p,now,NG2_REASON_SCREEN);return 0;
        }
        /* Retain P through the existing independent gold handoff. */
        p->stationary_wait_active=0;p->gate_refresh_state=NG2_GATE_REFRESH_NONE;
        begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_GOLD);return 1;
    }
    if(!stationary_wait_scene(p,scene)){
        if(stationary_route120(p,scene,id,start,end,now,previous_proof))return 1;
        record_stationary_failure(p,scene,id,start,NG2_REVALIDATE_ROUTE);
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(!p->stationary_wait_passage&&!p->stationary_support.active&&now<p->gate_refresh_deadline
        &&((still.kind==NG2_BLOCKED&&!still.dx&&!still.dy)
            ||(still.kind==NG2_MOTION_UNKNOWN&&!still.dx&&!still.dy&&zero))
        &&(zero||ng2_single_gold_dirt_support_zero(&p->gate_refresh_anchor,scene,scene,
            p->gate_refresh_choice.direction))){
        p->stationary_support.active=1;p->stationary_support.scene=*scene;
        p->stationary_support.id=id;p->stationary_support.start=start;p->stationary_support.end=end;
        p->stationary_support.qualified=now;
    }
    if(stationary_wait_zero(p,scene,&still,zero,id,start,end)){
        p->gate_refresh_proof_id=id;p->proof_capture_id=id;
        if(p->gate_refresh_state!=NG2_GATE_REFRESH_ISSUED)p->gate_refresh_state=NG2_GATE_REFRESH_READY;
    }else if(stationary_wait_observe(p,scene,&still,id,end,now)){
        /* A later independent direct-anchor proof and current fit may retry
         * publication within the same original two-beat observation bound. */
    }else if(p->gate_refresh_state!=NG2_GATE_REFRESH_OBSERVE||still.kind!=NG2_MOTION_UNKNOWN){
        record_stationary_failure(p,scene,id,start,NG2_REVALIDATE_MOTION);
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    return 1;
}
/* The step a re-look issued is gone without having been sent: no input is
 * reserved or in flight, and the newest event is a MOVE that never began
 * and ended as not-sent. */
static int issued_step_retired_unsent(NG2Controller *p){
    NG2ControllerEvent *e=event(p);
    return p->gate_refresh_state==NG2_GATE_REFRESH_ISSUED&&!p->s.input_state&&!p->s.current_command_id
        &&e&&e->command.kind==NG2_ACTION_MOVE&&!e->begin_ns&&e->outcome==3;
}
static int update_gate_refresh(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2Motion still,texture;int d=p->gate_refresh_choice.direction;
    int opened=p->opened_entry_parent&&p->observation_refresh_active
        &&p->gate_refresh_choice.reason==5&&p->gate_refresh_choice.obstacle==NG2_TILE_FLOOR;
    if(p->route120.active)return route120_update(p,scene,id,start,end,now);
    if(p->stationary_wait_active)return update_stationary_wait(p,scene,id,start,end,now);
    if(now>=p->gate_refresh_deadline){finish(p,now,NG2_REASON_BEAT);return 0;}
    p->gate_refresh_proof_id=0;
    if(opened&&p->gate_refresh_state!=NG2_GATE_REFRESH_ISSUED
        &&start<p->opened_entry_recovery_ns)return 1;
    /* TEST161 (FR-160-UNREADABLE-DEST): no evidence either way. A step
     * issued on an earlier proof is withdrawn only while certainly unsent;
     * none is sent until a later frame reads the destination again. However
     * the re-look began, it ends two beats after the first unreadable frame
     * (review P1-1): the deadline is only ever shortened, never extended.
     * TEST170: the same holds when that step was already retired unsent by
     * the missed-window recovery (nothing reserved, nothing begun, outcome
     * not-sent): there is nothing left to withdraw. */
    if(!opened&&p->observation_refresh_active&&p->s.last_completed_id==p->gate_refresh_prefix
        &&start>=p->gate_refresh_previous_end&&now>=p->gate_refresh_previous_start
        &&now-p->gate_refresh_previous_start<=FRESH
        &&(p->gate_refresh_state!=NG2_GATE_REFRESH_ISSUED
            ||(p->s.input_state==1&&p->s.current_command_id==p->command.id&&event(p)
                &&event(p)->command.id==p->command.id&&!event(p)->begin_ns&&!event(p)->outcome)
            ||issued_step_retired_unsent(p))
        &&!observation_refresh_scene(p,scene,NULL)
        &&unreadable_destination(p,&p->gate_refresh_anchor,scene,&p->gate_refresh_choice)){
        if(p->gate_refresh_state==NG2_GATE_REFRESH_ISSUED){
            not_sent(p,end,NG2_REASON_SCREEN);p->preparation_epoch=0;p->motion_wait.active=0;
            clear_recovery_slot(p);p->s.next_target_ns=0;
            p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->s.phase=NG2_PHASE_SYNC;
        }
        p->gate_refresh_deadline=minimum(p->gate_refresh_deadline,now+2*p->command_period);
        p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;p->proof_capture_id=id;
        p->gate_refresh_previous=*scene;p->gate_refresh_previous_start=start;p->gate_refresh_previous_end=end;
        return 1;
    }
    if(p->s.last_completed_id!=p->gate_refresh_prefix
        ||(opened&&!still_view_tiles(p,&p->gate_refresh_anchor,scene,d))
        ||!(p->observation_refresh_active?observation_refresh_scene(p,scene,NULL):
            p->terrain_refresh_active?terrain_refresh_scene(p,scene):gate_refresh_scene(p,scene))
        ||start<p->gate_refresh_previous_end||now<p->gate_refresh_previous_start
        ||now-p->gate_refresh_previous_start>FRESH
        ||!view_motion(p,opened?&p->gate_refresh_anchor:p->gate_refresh_state==NG2_GATE_REFRESH_ISSUED?&p->before:
            &p->gate_refresh_previous,scene,d,&still)){
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(still.kind==NG2_BLOCKED&&!still.dx&&!still.dy){
        p->gate_refresh_proof_id=id;
        if(p->gate_refresh_state!=NG2_GATE_REFRESH_ISSUED)p->gate_refresh_state=NG2_GATE_REFRESH_READY;
    }else if(p->gate_refresh_state==NG2_GATE_REFRESH_ISSUED||still.kind!=NG2_MOTION_UNKNOWN
        ||!view_motion(p,scene,scene,d,&texture)||texture.kind!=NG2_BLOCKED||texture.dx||texture.dy){
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }else p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;
    if(p->gate_refresh_state!=NG2_GATE_REFRESH_ISSUED){
        p->gate_refresh_previous=*scene;p->gate_refresh_previous_start=start;p->gate_refresh_previous_end=end;
    }
    return 1;
}
/* Only a definitely-unsent ticket may be replaced. Unlike initial lead
 * calibration, continuous revalidation proves the cached source decision,
 * the current action and protected set, without searching for another beat. */
static int continuous_validation(NG2Controller *p,const NG2Scene *scene,uint64_t end,NG2Decision *latest){
    NG2Decision before,after;NG2Motion motion;uint64_t aligned;
    int direction=p->command.direction,strict=0,fresh_allowed,revealed=0,opened=0,near=0;
    if(p->s.input_state!=1||p->replan_pending||p->continuous_pending||p->finish_requested
        ||!p->s.lead_confirmed||!p->s.moves||p->s.phase!=NG2_PHASE_WALK||!p->continuous_ticket_valid
        ||p->command.kind!=NG2_ACTION_MOVE||direction<1||direction>4)return NG2_REVALIDATE_STATE;
    if(p->continuous_chain_count>=2||p->continuous_count>=8)return NG2_REVALIDATE_BUDGET;
    if(end>p->continuous_ticket.deadline_ns||!ng2_beat_model_valid(&p->model)||p->beat_failed
        ||end<p->continuous_ticket.phase_sample_ns||end-p->continuous_ticket.phase_sample_ns>FRESH
        ||end<p->continuous_ticket.source_start_ns||end-p->continuous_ticket.source_start_ns>FRESH
        ||end<p->model.last_ns||end-p->model.last_ns>FRESH||end>continuous_horizon(p)
        ||end-p->s.walk_started_ns>=45*SECOND||end-p->s.started_ns>=180*SECOND
        ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned))return NG2_REVALIDATE_TIMING;
    if(p->before.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||p->before.goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||!safe_step(p,&p->before,direction)||!safe_step(p,scene,direction))strict=NG2_REVALIDATE_FLOOR;
    if(p->before.gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||!same_gold(&p->before,scene)){if(!strict)strict=NG2_REVALIDATE_GOLD;}
    if(memcmp(p->before.protected_cells,scene->protected_cells,NG2_TILE_COUNT)){
        if(!strict)strict=NG2_REVALIDATE_PROTECTED;}
    fresh_allowed=p->before.state==NG2_FLOOR&&scene->state==NG2_FLOOR
        &&p->before.goods==NG2_GOODS_UNKNOWN&&scene->goods==NG2_GOODS_UNKNOWN
        &&p->before.gold_state==NG2_GOLD_CANDIDATE&&scene->gold_state==NG2_GOLD_CANDIDATE
        &&tile(&p->before,0,0)==NG2_TILE_FLOOR&&tile(scene,0,0)==NG2_TILE_FLOOR
        &&(monotone_terrain(&p->before,scene)
            ||(strict==NG2_REVALIDATE_GOLD
                &&(revealed=revealed_approach_terrain(&p->before,scene,direction))));
    if(strict)opened=opened_entry_relation(p,scene);
    if(opened)fresh_allowed=1;
    if(!fresh_allowed&&strict==NG2_REVALIDATE_GOLD&&p->observe_now<=p->continuous_ticket.deadline_ns
        &&(near=near_closed_approach120(&p->before,scene,direction)))fresh_allowed=1;
    if(strict&&!fresh_allowed)return strict;
    /* One cached-source proof serves both policies. A second planner call
     * must never rescue a failed full Decision from the first call. */
    if(!choose_step(p,&p->before,&before)
        ||before.direction!=direction||!same_choice(&before,&p->command_choice))return NG2_REVALIDATE_ROUTE;
    if(!choose_step(p,scene,&after)
        ||after.direction<1||after.direction>4)return NG2_REVALIDATE_ROUTE;
    if(opened&&!same_choice(&before,&after))return NG2_REVALIDATE_ROUTE;
    if(revealed&&(before.reason!=8||after.reason!=7||before.direction!=after.direction
        ||before.obstacle!=NG2_TILE_FLOOR||after.obstacle!=NG2_TILE_FLOOR
        ||before.target_x!=2*dx[direction]||before.target_y!=2*dy[direction]
        ||before.target_x!=after.target_x||before.target_y!=after.target_y))return NG2_REVALIDATE_ROUTE;
    if(near&&(before.reason!=8||after.reason!=7||before.direction!=after.direction
        ||before.obstacle!=NG2_TILE_FLOOR||after.obstacle!=NG2_TILE_FLOOR
        ||before.target_x!=dx[direction]||before.target_y!=dy[direction]
        ||before.target_x!=after.target_x||before.target_y!=after.target_y))return NG2_REVALIDATE_ROUTE;
    if(!same_continuous_action(&before,&after)&&!strict)strict=NG2_REVALIDATE_ROUTE;
    if(strict&&!fresh_allowed)return strict;
    if(!view_motion(p,&p->before,scene,direction,&motion)||motion.kind!=NG2_BLOCKED
        ||motion.dx||motion.dy)return NG2_REVALIDATE_MOTION;
    if(opened&&!p->opened_entry_parent)
        p->opened_entry_parent=minimum(p->continuous_motion_deadline,
            minimum(continuous_horizon(p),sync_deadline(p)));
    *latest=after;
    if(strict)return NG2_REVALIDATE_FRESH_ALLOWED;
    return NG2_REVALIDATE_CONTINUOUS_ALLOWED;
}
/* Optional recognition evidence never supplies input authority. Its original
 * Scene, logical ticket and absolute horizons survive a qualified reissue. */
static int reference_same_move(const NG2Controller *p,int acknowledged){
    const NG2Command *a=&p->motion_reference_ticket,*b=&p->command;
    return p->motion_reference_present&&p->s.lead_confirmed&&p->s.moves>0
        &&b->kind==NG2_ACTION_MOVE&&a->ordinal==b->ordinal&&a->direction==b->direction
        &&a->target_ns==b->target_ns&&a->not_before_ns==b->not_before_ns&&a->deadline_ns==b->deadline_ns
        &&p->command_period==p->motion_reference_period
        &&p->schedule_deadline==p->motion_reference_deadline
        &&p->s.last_completed_id==(acknowledged?b->id:p->motion_reference_prefix)
        &&p->s.inputs==p->motion_reference_inputs+acknowledged&&p->s.moves==p->motion_reference_moves
        &&p->s.x==p->motion_reference_x&&p->s.y==p->motion_reference_y
        &&!memcmp(p->visits,p->motion_reference_visits,sizeof(p->visits))
        &&!memcmp(&p->entrance,&p->motion_reference_entrance,sizeof(p->entrance));
}
static int reference_time_valid(NG2Controller *p,uint64_t now,int acknowledged){
    const NG2Command *ticket=&p->motion_reference_ticket;uint64_t aligned;
    return reference_same_move(p,acknowledged)&&ng2_beat_model_valid(&p->model)&&!p->beat_failed
        &&now>=ticket->source_start_ns&&now-ticket->source_start_ns<=FRESH
        &&now>=ticket->phase_sample_ns&&now-ticket->phase_sample_ns<=FRESH
        &&now>=p->model.last_ns&&now-p->model.last_ns<=FRESH
        &&now<=p->motion_reference_deadline&&now<=p->s.walk_started_ns+45*SECOND
        &&now<=session_bound(p)
        &&(acknowledged||now<=ticket->deadline_ns)
        &&corrected(p,ticket->target_ns,p->motion_reference_period,&aligned);
}
static void validate_motion_reference(NG2Controller *p,const NG2Scene *scene,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2Decision original,latest;NG2Motion motion;int direction=p->motion_reference_ticket.direction;
    if(!p->motion_reference_present||!p->motion_reference_valid)return;
    if((p->s.input_state!=1&&!p->continuous_pending)||p->finish_requested||p->s.phase!=NG2_PHASE_WALK
        ||prefix!=p->motion_reference_prefix||start>now||end>now||start>end||now-start>FRESH
        ||!reference_time_valid(p,now,0)||direction<1||direction>4
        ||p->motion_reference_scene.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||p->motion_reference_scene.goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||p->motion_reference_scene.gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||!safe_step(p,&p->motion_reference_scene,direction)||!safe_step(p,scene,direction)
        ||!same_gold(&p->motion_reference_scene,scene)
        ||memcmp(p->motion_reference_scene.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
        ||!choose_step(p,&p->motion_reference_scene,&original)
        ||!same_choice(&original,&p->motion_reference_choice)||!same_choice(&original,&p->command_choice)
        ||!choose_step(p,scene,&latest)
        ||!same_choice(&original,&latest)
        ||!view_motion(p,&p->motion_reference_scene,scene,direction,&motion)||motion.kind!=NG2_BLOCKED
        ||motion.dx||motion.dy)p->motion_reference_valid=0;
}
/* An optional newer primary source may replace one definitely-unsent ID.
 * P/10 coalesces pre-input captures; only ordinary strict-zero Motion proves
 * the unchanged position. The frozen logical source, not a reissued source,
 * supplies that spacing origin. Exhausted budgets leave the old ID intact.
 * TEST159 (FR-158-LATE-SAME-REISSUE): a frame closer to not_before than one
 * publication (REISSUE_PUBLICATION) also leaves the planned ID: it agrees
 * with it (same decision, zero motion) and its own source is fresh, while a
 * replacement could no longer be begun in this beat (TEST158 lap 1 lost 3 of
 * its 6 beats so; 6 of 14 lost beats in TEST150-158 were such reissues). */
static int preinput_same_source(const NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end,uint64_t prefix,uint64_t now,
    int zero_proven,NG2Decision *latest){
    NG2Decision before,after;NG2Motion zero;const NG2ControllerEvent *e;
    uint64_t epoch;int i,d=p->command.direction;
    if(p->s.input_state!=1||p->command.kind!=NG2_ACTION_MOVE||d<1||d>4
        ||p->event_count>=EVENT_CAP||p->continuous_chain_count>=2||p->continuous_count>=8
        ||p->finish_requested||p->s.terminal||p->replan_pending||p->continuous_pending
        ||p->stationary_wait_active||p->passage_wait_kind||p->gate_refresh_state
        ||p->terrain_refresh_active||p->observation_refresh_active||p->entry.active
        ||p->lower.active||p->upper.active||p->cycle_partial_credit||p->cycle_full_framing
        ||p->stationary_gate_retry_waiting||p->command_choice.reason==9
        ||p->command_choice.obstacle!=NG2_TILE_FLOOR
        ||now+REISSUE_PUBLICATION>p->command.not_before_ns
        ||prefix!=p->s.last_completed_id||p->last_observed_prefix!=prefix
        ||id<=p->command.source_capture_id||start< p->s.last_capture_end_ns
        ||end<=start||now<end||start<p->continuous_ticket.source_start_ns
        ||!p->continuous_period
        ||start-p->continuous_ticket.source_start_ns<p->continuous_period/10)return 0;
    epoch=ng2_controller_preparation_epoch(p,p->command.id,now);
    if(!epoch||p->preinput_refresh_epoch==epoch)return 0;
    e=p->event_count?&p->events[p->event_count-1]:NULL;
    if(!e||e->command.id!=p->command.id||e->begin_ns||e->outcome
        ||p->before.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||p->before.goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||(p->before.gold_state!=NG2_GOLD_CLEAR&&p->before.gold_state!=NG2_GOLD_CANDIDATE)
        ||p->before.gold_state!=scene->gold_state||!same_gold(&p->before,scene)
        ||!safe_step(p,&p->before,d)||!safe_step(p,scene,d)
        ||memcmp(p->before.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
        ||(p->passage_active?!passage_source_world(p,now):!reference_same_move(p,0)))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int a=p->before.tiles[i],b=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(a==NG2_TILE_ITEM||b==NG2_TILE_ITEM)return 0;
        if(a==b)continue;
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||(a!=NG2_TILE_UNKNOWN&&a!=NG2_TILE_FLOOR&&a!=NG2_TILE_STONE&&a!=NG2_TILE_DIRT)
            ||(b!=NG2_TILE_UNKNOWN&&b!=NG2_TILE_FLOOR&&b!=NG2_TILE_STONE&&b!=NG2_TILE_DIRT))return 0;
    }
    if(!choose_step(p,&p->before,&before)||!same_choice(&before,&p->command_choice)
        ||!choose_step(p,scene,&after)||!same_choice(&before,&after))return 0;
    if(!zero_proven&&(!view_motion(p,&p->before,scene,d,&zero)
        ||zero.kind!=NG2_BLOCKED||zero.dx||zero.dy))return 0;
    *latest=after;return 1;
}
static void create_motion_reference(NG2Controller *p){
    NG2Decision choice;int direction=p->command.direction;
    p->motion_reference_present=p->motion_reference_valid=p->motion_reference_reissued=0;
    if(p->passage_active||!p->s.lead_confirmed||!p->s.moves||direction<1||direction>4||p->scene.gold_state!=NG2_GOLD_CANDIDATE
        ||!safe_step(p,&p->scene,direction)
        ||!choose_step(p,&p->scene,&choice)
        ||!same_choice(&choice,&p->command_choice))return;
    p->motion_reference_scene=p->scene;p->motion_reference_ticket=p->command;p->motion_reference_choice=choice;
    p->motion_reference_entrance=p->entrance;memcpy(p->motion_reference_visits,p->visits,sizeof(p->visits));
    p->motion_reference_prefix=p->s.last_completed_id;p->motion_reference_period=p->command_period;
    p->motion_reference_deadline=p->schedule_deadline;
    p->motion_reference_x=p->s.x;p->motion_reference_y=p->s.y;
    p->motion_reference_moves=p->s.moves;p->motion_reference_inputs=p->s.inputs;
    p->motion_reference_present=p->motion_reference_valid=1;
}
static int motion_reference_eligible(NG2Controller *p,uint64_t now){
    if(!p->motion_reference_present||!p->motion_reference_valid||!p->motion_reference_reissued)return 0;
    if(!reference_time_valid(p,now,1)){p->motion_reference_valid=0;return 0;}
    return 1;
}
static NG2ControllerMotionReference *motion_reference_row(NG2Controller *p){
    NG2ControllerMotionReference *row=p->motion_reference_count?&p->motion_references[p->motion_reference_count-1]:NULL;
    return row&&row->command_id==p->command.id?row:NULL;
}
static void record_change_basis(NG2Controller *p,const NG2Scene *source,uint64_t source_id,
    uint64_t command_id,const NG2Scene *scene,uint64_t id,int mask,int changed_tiles,
    int changed_protected,int allowed,int validation,int cycle){
    NG2ControllerSceneChange *change;NG2ControllerSceneDetail *detail;size_t at;int k,total=0;
    if(p->scene_change_count<3)at=p->scene_change_count++;
    else {p->scene_changes[1]=p->scene_changes[2];p->scene_details[1]=p->scene_details[2];at=2;}
    change=&p->scene_changes[at];detail=&p->scene_details[at];
    memset(change,0,sizeof(*change));memset(detail,0,sizeof(*detail));
    change->command_id=command_id;
    change->source_capture_id=source_id;
    change->observed_capture_id=id;change->target_ns=p->command.target_ns;
    change->deadline_ns=p->command.deadline_ns;
    change->change_mask=mask;change->changed_tiles=changed_tiles;change->changed_protected=changed_protected;
    change->state_before=source->state;change->state_after=scene->state;
    change->goods_before=source->goods;change->goods_after=scene->goods;
    change->replan_count=cycle?0:p->replan_count+(validation==NG2_REVALIDATE_INITIAL_ALLOWED);
    change->replan_allowed=allowed;
    detail->command_id=change->command_id;detail->source_capture_id=change->source_capture_id;
    detail->observed_capture_id=id;detail->validation=validation;
    detail->continuous_count=cycle?0:p->continuous_count+continuous_allowed(validation);
    detail->chain_count=cycle?0:p->continuous_chain_count+continuous_allowed(validation);
    for(k=0;k<NG2_TILE_COUNT;++k)if(source->tiles[k]!=scene->tiles[k]
        ||source->protected_cells[k]!=scene->protected_cells[k]){
        if(total<4){NG2ControllerCellChange *cell=&detail->cells[total];
            cell->x=k%23-11;cell->y=k/23-5;cell->tile_before=source->tiles[k];cell->tile_after=scene->tiles[k];
            cell->protected_before=source->protected_cells[k];cell->protected_after=scene->protected_cells[k];}
        ++total;
    }
    detail->cell_count=total<4?total:4;detail->omitted_cells=total-detail->cell_count;
}
static void record_change(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    int mask,int changed_tiles,int changed_protected,int allowed,int validation){
    uint64_t source=(p->replan_pending||p->continuous_pending)?p->s.last_capture_id:p->command.source_capture_id;
    record_change_basis(p,&p->before,source,p->command.id,scene,id,mask,changed_tiles,
        changed_protected,allowed,validation,0);
}
/* Same-ACK state3 cannot replace before. Journal the rejected state without
 * claiming a motion assessment or changing the existing SCREEN stop. */
static void record_ack_nonfloor_failure(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    const NG2ControllerEvent *e=event(p);int mask,tiles,protected_cells;
    if(p->s.input_state!=3||p->command.kind!=NG2_ACTION_MOVE||!p->command.id
        ||!p->command.source_capture_id||p->finish_requested||p->s.terminal||p->s.goods
        ||p->replan_pending||p->continuous_pending
        ||p->s.current_command_id!=p->command.id||p->s.last_completed_id!=p->command.id
        ||p->last_observed_prefix!=p->command.id
        ||!e||memcmp(&e->command,&p->command,sizeof(p->command))||e->outcome!=2
        ||!e->begin_ns||!e->end_ns||e->begin_ns>e->end_ns||e->end_ns!=p->ack_ns
        ||!p->motion_wait.active||p->motion_wait.command_id!=p->command.id
        ||p->motion_wait.source_capture_id!=p->command.source_capture_id
        ||p->before.state!=NG2_FLOOR||scene->state==NG2_FLOOR
        ||id<=p->command.source_capture_id||start<p->ack_ns
        ||start<p->command.source_start_ns||end<=start||now<end
        ||now>p->motion_wait.deadline_ns)return;
    mask=scene_change(&p->before,scene,&tiles,&protected_cells);
    if(mask)record_change(p,scene,id,mask,tiles,protected_cells,0,NG2_REVALIDATE_STATE);
}
static NG2Controller *impl_create(uint64_t now){
    NG2Controller *p;
    if(!valid_time(now)||now>NS_LIMIT-180*SECOND-1)return NULL;
    p=(NG2Controller*)calloc(1,sizeof(*p));
    /* The replay trace is optional: without it the controller is unchanged. */
    if(p)p->trace=(NG2Trace *)calloc(1,sizeof(NG2Trace));
    /* So is this: without it every motion question is compared again. */
    if(p&&MOTION_MEMORY)p->motions=(NG2MotionMemory *)calloc(1,sizeof(NG2MotionMemory));
    if(p){p->s.abi_version=NG2_ABI_VERSION;p->s.struct_size=sizeof(p->s);p->s.started_ns=now;
        p->last_now=now;p->transition_ns=now;p->s.lead_ns=leads[0];p->visits[16*33+16]=1;}
    return p;
}
static NG2Controller *impl_create_cycle(uint64_t now){
    NG2Controller *p=impl_create(now);
    if(p){p->cycle_enabled=1;p->cycle.abi_version=1;p->cycle.struct_size=sizeof(p->cycle);
        p->cycle.level_id=1;p->cycle.state=NG2_CYCLE_SEARCH;}
    return p;
}
void ng2_controller_cycle_status(const NG2Controller *p,NG2ControllerCycleStatus *out){
    if(out){if(p&&p->cycle_enabled)*out=p->cycle;else memset(out,0,sizeof(*out));}
}
void ng2_controller_destroy(NG2Controller *p){
    if(p&&p->trace){
        NG2TracePart *part=p->trace->ready_head;
        while(part){NG2TracePart *next=part->next;free(part);part=next;}
        free(p->trace->part);free(p->trace);
    }
    if(p)free(p->motions);
    free(p);
}
/* This is a new, bounded attempt after an ACK-known stationary input, never
 * replay of an unknown input or displacement credit for a missed beat. Only
 * the same observed FLOOR entrance may request a fresh model once per run. */
static int stationary_gate_scene(const NG2Controller *p,const NG2Scene *scene){
    NG2Decision before,latest;NG2Motion still;
    int i,d=p->command.direction;
    if(d<1||d>4||p->entrance.valid
        ||p->before.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||p->before.goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN
        ||p->before.gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(&p->before,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||!gate_at(&p->before,dx[d],dy[d])||!gate_at(scene,dx[d],dy[d])
        ||memcmp(p->before.tiles,scene->tiles,sizeof(scene->tiles)))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(p->before.protected_cells[i]||scene->protected_cells[i])return 0;
    if(!choose_step(p,&p->before,&before)
        ||!choose_step(p,scene,&latest)
        ||!same_choice(&before,&p->command_choice)||!same_choice(&before,&latest)
        ||before.direction!=d||before.reason!=5||before.target_x!=dx[d]
        ||before.target_y!=dy[d]||before.obstacle!=NG2_TILE_FLOOR)return 0;
    return view_motion(p,&p->before,scene,d,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
static int stationary_gate_proof(const NG2Controller *p,const NG2Scene *scene,uint64_t now){
    const NG2ControllerEvent *e;uint64_t budget;
    if(p->finish_requested||p->s.terminal||p->s.goods
        ||!p->s.lead_confirmed||p->s.moves<=0||!p->latest_verified_ns||p->s.inputs>=16
        ||p->command.kind!=NG2_ACTION_MOVE||p->s.last_completed_id!=p->command.id
        ||!stationary_gate_scene(p,scene))return 0;
    e=p->event_count?&p->events[p->event_count-1]:NULL;
    if(!e||e->outcome!=2||e->motion!=NG2_BLOCKED||e->dx||e->dy)return 0;
    budget=minimum(p->latest_verified_ns+12*SECOND,p->s.walk_started_ns+45*SECOND);
    budget=minimum(budget,session_bound(p));
    if(p->command_sync_deadline)budget=minimum(budget,p->command_sync_deadline);
    return now<budget;
}
static int credit_unit_move(NG2Controller *p,const NG2Scene *before,const NG2Scene *scene,
    int direction,const NG2Motion *motion,const NG2ControllerEvent *e,uint64_t end){
    NG2Entrance entered;
    if(motion->kind!=NG2_MOVED||motion->dx!=dx[direction]||motion->dy!=dy[direction]){
        finish(p,end,NG2_REASON_MOVEMENT);return 0;
    }
    p->opened_entry_parent=p->opened_entry_recovery_ns=0;
    if(ng2_entered_gate(before,scene,direction,p->s.x,p->s.y,motion->kind,&entered))p->entrance=entered;
    p->s.x+=motion->dx;p->s.y+=motion->dy;++p->s.moves;
    p->cycle_partial_rebind_used=0;p->cycle_top_seen=0;
    if(p->s.x < -16||p->s.x>16||p->s.y < -16||p->s.y>16){finish(p,end,NG2_REASON_LIMIT);return 0;}
    if(p->visits[(p->s.y+16)*33+p->s.x+16]<UINT16_MAX)++p->visits[(p->s.y+16)*33+p->s.x+16];
    p->s.lead_confirmed=1;p->latest_verified_ns=p->observe_now;
    if(!p->s.first_move_ns&&e)p->s.first_move_ns=e->begin_ns;
    return 1;
}
/* TEST165 (TEST164 lap 2 9fb29766): the step was planned on a picture taken
 * while the camera still settled from the step before it, and no frame after
 * the input matched that picture.  The newest view accepted before BEGIN
 * shows the same place from the same prefix, so what it proves about the
 * sent step (the move, or the door or wall it opened) is as good.  It never
 * proves BLOCKED: that answer may allow another input and stays with the
 * picture the step was planned on.  Only at the last look, like the settled
 * reading above: a step whose first picture is good is confirmed on the same
 * frame as before, not on an earlier one while the camera still moves. */
static void second_view_motion165(NG2Controller *p,const NG2Scene *scene,int direction,NG2Motion *motion){
    NG2Motion seen;
    if(!TEST165_RULES||motion->kind!=NG2_MOTION_UNKNOWN||p->motion_wait.attempts!=MOTION_ASSESSMENTS-1
        ||p->input_scene_command165!=p->command.id)return;
    if(!view_motion(p,&p->input_scene165,scene,direction,&seen))return;
    if(seen.kind==NG2_MOTION_UNKNOWN&&!ng2_motion_settled(&p->input_scene165,scene,direction,&seen))return;
    if((seen.kind==NG2_MOVED&&seen.dx==dx[direction]&&seen.dy==dy[direction])
        ||seen.kind==NG2_DOOR_OPENED||seen.kind==NG2_TERRAIN_OPENED)*motion=seen;
}
static void resolve_move(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t end){
    NG2Motion motion;NG2Decision decision;NG2ControllerEvent *e=event(p);
    NG2ControllerMotionReference *reference=motion_reference_row(p);
    uint64_t earliest=maximum(p->ack_ns,p->command.target_ns+80000000);
    int direction=p->command.direction;
    if(start<earliest)return;
    if(end>p->motion_wait.deadline_ns||p->observe_now>p->motion_wait.deadline_ns){
        recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,end>p->motion_wait.deadline_ns?
            NG2_RECOVERY_CAPTURE_END:NG2_RECOVERY_ACTUAL_COMMIT,
            end>p->motion_wait.deadline_ns?end:p->observe_now,id);
        end_visual_wait(p);
        finish(p,end,NG2_REASON_LATE);return;
    }
    /* Inspect fresh visual proof often enough to preserve the next beat.
     * Reserve the last bounded comparison for the original full-period
     * opportunity; early UNKNOWN/TWEEN can never consume that final chance. */
    if(p->motion_wait.attempts){
        if(start<p->motion_retry_last_ns||start-p->motion_retry_last_ns<p->command_period/10)return;
        if(p->motion_wait.attempts==MOTION_ASSESSMENTS-1
            &&(start<p->motion_retry_start_ns||start-p->motion_retry_start_ns<p->command_period))return;
    }
    if(!view_motion(p,&p->before,scene,direction,&motion)){motion.kind=NG2_MOTION_UNKNOWN;motion.dx=motion.dy=0;}
    if(reference){
        NG2Motion fallback;int eligible=motion_reference_eligible(p,p->observe_now);
        reference->observed_capture_id=id;reference->reference_eligible=eligible;
        reference->primary_motion=motion.kind;reference->fallback_attempted=0;reference->fallback_motion=0;
        reference->selected_capture_id=p->command.source_capture_id;reference->selected_motion=motion.kind;
        if(motion.kind==NG2_MOTION_UNKNOWN&&eligible){
            reference->fallback_attempted=1;
            if(!view_motion(p,&p->motion_reference_scene,scene,direction,&fallback)){
                fallback.kind=NG2_MOTION_UNKNOWN;fallback.dx=fallback.dy=0;
            }
            reference->fallback_motion=fallback.kind;
            if(fallback.kind==NG2_MOVED&&fallback.dx==dx[direction]&&fallback.dy==dy[direction]){
                motion=fallback;reference->selected_capture_id=p->motion_reference_ticket.source_capture_id;
                reference->selected_motion=motion.kind;
            }
        }
    }
    /* TEST164: the last look is a full beat after the first (above), so the
     * camera has settled; only the sent step itself is taken from it. */
    if(motion.kind==NG2_MOTION_UNKNOWN&&p->motion_wait.attempts==MOTION_ASSESSMENTS-1){
        NG2Motion settled;
        if(ng2_motion_settled(&p->before,scene,direction,&settled)&&settled.kind==NG2_MOVED
            &&settled.dx==dx[direction]&&settled.dy==dy[direction])motion=settled;
    }
    second_view_motion165(p,scene,direction,&motion);
    if(!p->motion_wait.attempts)p->motion_retry_start_ns=start;
    p->motion_retry_last_ns=start;
    ++p->motion_wait.attempts;p->motion_wait.last_capture_id=id;p->motion_wait.last_motion=motion.kind;
    if(e){e->observed_capture_id=id;e->motion=motion.kind;e->dx=motion.dx;e->dy=motion.dy;}
    if(irregular_blocked(p,scene,id,start,end,&motion))return;
    if((motion.kind==NG2_TWEEN||motion.kind==NG2_MOTION_UNKNOWN)&&p->motion_wait.attempts<MOTION_ASSESSMENTS)return;
    irregular_clear_first(p);
    end_visual_wait(p);
    if(motion.kind==NG2_MOVED){
        if(!credit_unit_move(p,&p->before,scene,direction,&motion,e,end))return;
        if(p->refined_data124.stage==3&&p->command.id==p->refined_data124.new_id)
            p->refined_data124.stage=0;
    }else if(motion.kind==NG2_DOOR_OPENED||motion.kind==NG2_TERRAIN_OPENED){
        if(motion.kind==NG2_DOOR_OPENED)++p->s.door_changes;else ++p->s.terrain_changes;
        if(p->refined_data124.stage==3&&p->command.id==p->refined_data124.new_id)
            p->refined_data124.stage=0;
        p->latest_verified_ns=p->observe_now;
        /* An opening is a verified terrain change, never the displacement
         * proof required to calibrate native lead or begin continuous beats. */
        if(!p->s.lead_confirmed){
            p->proof_deadline=p->motion_wait.deadline_ns;p->proof_capture_id=id;p->proof_reacquire=1;
            p->s.next_target_ns=0;p->next_nominal=0;p->s.phase=NG2_PHASE_SYNC;return;
        }
    }else if(motion.kind==NG2_BLOCKED&&!p->s.lead_confirmed){
        if(!safe_step(p,&p->before,direction)||!safe_step(p,scene,direction)||!same_gold(&p->before,scene)
            ||!choose_step(p,scene,&decision)
            ||decision.direction!=direction||p->lead_index>=6){finish(p,end,NG2_REASON_MOVEMENT);return;}
        if(!p->have_anchor){p->retune_anchor=p->before;p->retune_direction=direction;p->have_anchor=1;}
        ++p->lead_index;p->s.lead_ns=leads[p->lead_index];p->s.next_target_ns=0;p->next_nominal=0;
        p->proof_deadline=p->motion_wait.deadline_ns;p->proof_capture_id=id;p->proof_reacquire=1;
        p->s.phase=NG2_PHASE_SYNC;return;
    }else if(motion.kind==NG2_BLOCKED&&TEST162_RULES&&p->mouth_press162&&p->mouth_press162==p->command.id
        &&p->passage_active&&p->passage_bit>=0&&p->passage_bit<10
        &&(p->mouth_pressed162&(1u<<p->passage_bit))){
        /* TEST162: the one press toward a mouth read DIRT neither moved nor
         * opened the cell.  That is the proof that the mouth is closed: the
         * existing closed-mouth result follows (the next fixed candidate, or
         * the restart), and no input is sent again toward this mouth. */
        p->s.last_ordinal=p->command.ordinal;
        passage_next_candidate(p,scene,end,2);
        if(!p->finish_requested&&!p->restart_intent){
            p->proof_capture_id=id;p->proof_deadline=0;p->proof_reacquire=0;
            post_move_recover(p,end,NG2_RECOVERY_VISUAL_SCHEDULE);
        }
        return;
    }else if(motion.kind==NG2_BLOCKED&&!p->stationary_gate_retry_used
        &&stationary_gate_proof(p,scene,p->observe_now)){
        ++p->stationary_gate_retry_used;
        if(p->recovery.mode!=NG2_RECOVERY_POST_MOVE){
            ++p->recovery.episode_id;++p->recovery.post_move_reacquisitions;
            p->recovery.mode=NG2_RECOVERY_POST_MOVE;
            p->sync_ns=p->latest_verified_ns;
        }
        recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,p->observe_now,id);
        p->proof_deadline=p->motion_wait.deadline_ns;p->proof_capture_id=id;p->proof_reacquire=0;
        clear_slots(p);clear_model(p);p->visual_phase_failed=0;
        p->stationary_gate_recovery_pending=1;
        p->stationary_gate_retry_waiting=NG2_GATE_RETRY_REFIT;
        p->s.phase=NG2_PHASE_SYNC;return;
    }else {finish(p,end,NG2_REASON_MOVEMENT);return;}
    p->s.last_ordinal=p->command.ordinal;
    if(p->command_period>=NS_LIMIT||p->command.target_ns>=NS_LIMIT-p->command_period){
        p->s.next_target_ns=0;p->next_nominal=0;finish(p,end,NG2_REASON_SESSION);return;
    }
    /* Captures can finish before the parent bound and commit after it. The
     * first actual tick must confirm that horizon before issuing a child. */
    p->proof_deadline=p->motion_wait.deadline_ns;p->proof_capture_id=id;p->proof_reacquire=0;
    p->next_update_deadline=p->schedule_deadline;
    p->next_nominal=p->command.target_ns+p->command_period;p->next_period=p->command_period;
    if(!update_next_slot_candidate(p))p->beat_failed=1;
    p->s.phase=NG2_PHASE_WALK;
}
/* Cycle evidence never becomes a UI source. Only observe() installs current
 * stable-prefix authority; the worker/writer methods below consume identities. */
static void cycle_failure(NG2Controller *p,uint64_t now,int status,int reason){
    memset(&p->transferred_view124,0,sizeof(p->transferred_view124));
    clear_route120(p);
    p->cycle_entered.active=0;
    restart_yield_invalidate(p);
    if(p->cycle_current_active){p->cycle_current_invalid=1;p->cycle_current_active=0;}
    if(p->cycle.pending&&p->cycle.state==NG2_CYCLE_ASSESS&&!p->cycle_assessing)p->cycle_late_worker=1;
    p->late163=0;
    freeze_stop_detail(p,now,reason,NULL);p->handoff_fault=1;
    if(p->entry.active){p->entry.stage=6;p->entry.valid=0;}
    if(p->lower.active)p->lower.stage=6;
    if(p->upper.active){p->upper.stage=6;p->upper.valid=0;}
    if(p->s.input_state==1&&(p->command.kind==NG2_ACTION_MOVE||p->command.kind==NG2_ACTION_RESTART))
        not_sent(p,now,reason);
    p->cycle_partial_credit=p->cycle_framing_credit=p->cycle_full_framing=p->cycle_refresh_safe=0;p->cycle.pending=0;p->cycle.status=status;
    p->cycle_full_source_valid=p->cycle_full_data_active=p->cycle_full_data_blocked=0;
    p->cycle_retry_waiting=0;
    if(!p->cycle.candidate_latched)p->cycle.outcome=NG2_RING_UNKNOWN;
    p->cycle.state=NG2_CYCLE_HELD;p->cycle.assessment_ns=now;
    p->s.reason=reason;p->preparation_epoch=0;
}
static int cycle_current(const NG2Controller *p,uint64_t job,uint64_t now){
    return p&&cycle_holding(p)&&!p->s.terminal&&!p->finish_requested&&job
        &&job==p->cycle.job_id&&valid_time(now)&&now>=p->last_now;
}
static int cycle_box(const int32_t box[4]){
    if(box[0]<0||box[1]<0||box[2]<=0||box[3]<=0||box[2]>896||box[3]>414
        ||box[0]>896-box[2]||box[1]>414-box[3])return 0;
    return !ng2_overlay_hit(box[0],box[1],box[0]+box[2],box[1]+box[3]);
}
static int cycle_contains(const int32_t outer[4],const int32_t inner[4]){
    return inner[0]>=outer[0]&&inner[1]>=outer[1]
        &&inner[0]+inner[2]<=outer[0]+outer[2]&&inner[1]+inner[3]<=outer[1]+outer[3];
}
static int cycle_overlap(const int32_t a[4],const int32_t b[4]){
    return a[0]<b[0]+b[2]&&b[0]<a[0]+a[2]&&a[1]<b[1]+b[3]&&b[1]<a[1]+a[3];
}
static int cycle_score(double score,double lower){return isfinite(score)&&score>=lower&&score<=1.000001;}
static int cycle_endcap_floor(const NG2RingEndcap *sample){
    int r=sample->r,g=sample->g,b=sample->b;
    if(r<6||r>52||g<3||g>255||b<0||b>255||sample->spread!=1)return 0;
    return (r<=38&&44*r<=100*b&&100*b<=90*r&&40*r<=100*g&&100*g<=90*r
        &&abs(g-b)<=fmax(2,.18*r))||(r>38&&55*r<=100*b+155&&100*b<=70*r
        &&45*r<=100*g&&100*g<=68*r&&abs(g-b)<=fmax(2,.12*r));
}
static int cycle_no_candidate(const NG2RingSlot *slot){
    if(slot->outcome==NG2_RING_TARGET||slot->outcome==NG2_RING_CANDIDATE||slot->icon_score_exact>1
        ||slot->word_present<0||slot->word_present>1||!cycle_score(slot->icon_score,0.0)
        ||!cycle_score(slot->icon_upper_bound,0.0)
        ||(slot->word_present&&(!cycle_score(slot->word_iou,0.0)||!cycle_score(slot->word_coverage,0.0))))return 0;
    return slot->icon_score_exact?slot->icon_score<.80:slot->icon_upper_bound<.80;
}
/* Policy2 certifies the finite target-template domain, without assigning an
 * identity to the other products. The five equal cells partition primary
 * template centres; their conservative maxima are not exact sprite matches. */
static int cycle_binary_no_positive(const NG2RingSlot *slot){
    return slot->outcome<=NG2_RING_IGNORED_CONTAINER&&cycle_no_candidate(slot)&&cycle_score(slot->word_iou,0.0)
        &&cycle_score(slot->word_coverage,0.0)
        &&!(slot->word_iou>=.82&&slot->word_coverage>=.90);
}
static int cycle_zero_box(const int32_t box[4]){
    return !box[0]&&!box[1]&&!box[2]&&!box[3];
}
static int cycle_binary_cell_domain(const NG2RingSlot *slot,int cx,int sy,int index,
                                    const int32_t strip[4],int observed_domain){
    const int32_t *domain=slot->non_target_icon_box,*pose=slot->icon_box;
    if(slot->cx!=cx||slot->sy!=sy||slot->slot!=index||slot->kind!=NG2_RING_GENERIC_NON_TARGET
        ||slot->outcome!=NG2_RING_NON_TARGET||slot->non_target_id||slot->ignored_container_id
        ||slot->non_target_conflict||slot->icon_score_exact
        ||slot->icon_score!=slot->icon_upper_bound||!cycle_binary_no_positive(slot)
        ||slot->non_target_icon_score!=0.0||slot->non_target_name_iou!=0.0
        ||slot->non_target_name_coverage!=0.0||slot->ignored_icon_score!=0.0
        ||slot->ignored_gold_iou!=0.0||slot->ignored_gold_coverage!=0.0
        ||slot->ignored_dark_iou!=0.0||slot->ignored_dark_coverage!=0.0
        ||!cycle_zero_box(slot->non_target_name_box)||!cycle_zero_box(slot->ignored_icon_box)
        ||domain[0]!=cx-18||domain[1]!=sy+24||domain[2]!=36||domain[3]!=67
        ||(observed_domain&&!cycle_box(domain))||!cycle_contains(strip,domain)
        ||!((pose[2]==32&&pose[3]==28)||(pose[2]==33&&pose[3]==28)
            ||(pose[2]==34&&pose[3]==29))
        ||!cycle_box(pose)||!cycle_contains(strip,pose)
        ||pose[0]+pose[2]/2<cx-18||pose[0]+pose[2]/2>=cx+18)return 0;
    if(slot->word_present){if(!cycle_box(slot->word_box))return 0;}
    else if(slot->word_iou!=0.0||slot->word_coverage!=0.0||!cycle_zero_box(slot->word_box))return 0;
    return 1;
}
static int cycle_binary_cell(const NG2RingSlot *slot,int cx,int sy,int index,const int32_t strip[4]){
    return cycle_binary_cell_domain(slot,cx,sy,index,strip,1);
}
static int cycle_binary_witness(const NG2RingResult *result,const NG2RingRow *row){
    const NG2RingCoverage *w=&result->certificate;int i,j,shop=0;
    if(w->non_target_items!=3||w->ignored_containers||result->partial_count!=2
        ||w->strip_box[3]!=67)return 0;
    for(i=0;i<2;++i){
        if(!cycle_score(w->sign_iou[i],0.0)||!cycle_score(w->sign_coverage[i],0.0))return 0;
        if(w->sign_iou[i]>=.94&&w->sign_coverage[i]>=.95&&cycle_box(w->sign_boxes[i]))shop=1;
    }
    if(!shop)return 0;
    for(i=0;i<result->row_count;++i)for(j=0;j<3;++j)
        if(!cycle_binary_no_positive(&result->rows[i].slots[j]))return 0;
    for(i=0;i<3;++i){
        const NG2RingSlot *slot=&row->slots[i];const int32_t *price=w->price_boxes[i];
        if(!cycle_binary_cell(slot,row->left+36*i,row->sy,i,w->strip_box)
            ||memcmp(w->item_boxes[i],slot->non_target_icon_box,sizeof(w->item_boxes[i]))
            ||!cycle_zero_box(w->name_boxes[i])||!cycle_box(price)
            ||price[0]<slot->cx-11||price[0]+price[2]>slot->cx+12
            ||price[1]<row->sy+69||price[1]+price[3]>row->sy+89)return 0;
        for(j=0;j<i;++j)if(!memcmp(price,w->price_boxes[j],sizeof(w->price_boxes[i])))return 0;
    }
    return cycle_binary_cell(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&cycle_binary_cell(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
/* Policy3 uses an observed lower gold structure, not glyph or merchant
 * identity. Recompute it from the immutable source Scene; the worker's numeric
 * gold count alone is never authority. The unseen top/corner remains unknown. */
static int cycle_structural_cell(int pixel,int origin,int *cell){
    int delta=pixel-origin,value=delta/36,remainder=delta%36;
    if(remainder==18||remainder==-18)return 0;
    if(remainder>18)++value;else if(remainder<-18)--value;
    *cell=value;return 1;
}
static int cycle_structural_shape(const NG2Scene *scene,int ax,int ay,int mirror){
    int x,y,solid=ax+(mirror?4:-2),opening=ax+(mirror?-2:4);
    for(y=ay-1;y<=ay+3;++y)if(tile(scene,solid,y)!=NG2_TILE_GOLD)return 0;
    for(x=ax+(mirror?-1:-2);x<=ax+(mirror?4:3);++x)
        if(tile(scene,x,ay+3)!=NG2_TILE_GOLD)return 0;
    if(tile(scene,opening,ay)!=NG2_TILE_GOLD||tile(scene,opening,ay+2)!=NG2_TILE_GOLD)return 0;
    x=tile(scene,opening,ay+1);
    return x==NG2_TILE_FLOOR||x==NG2_TILE_DOOR;
}
static int cycle_structural_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,x;
    if(scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
        ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
        ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ax-2 < -11||ax+4>11||ay-1 < -5||ay+3>4)return 0;
    for(x=ax;x<=ax+2;++x)if(tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    /* Goods projection can legitimately protect both FLOOR endcaps. */
    if(tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    return cycle_structural_shape(scene,ax,ay,0)||cycle_structural_shape(scene,ax,ay,1);
}
/* Policy4 observes the same three offer cells below a five-cell solid side
 * and a separate two-cell doorway. It does not infer an unseen bottom wall. */
static int cycle_side_shop_shape(const NG2Scene *scene,int ax,int ay,int mirror){
    int y,solid=ax+(mirror?4:-2),opening=ax+(mirror?-2:4),middle;
    for(y=ay-3;y<=ay+1;++y)if(tile(scene,solid,y)!=NG2_TILE_GOLD)return 0;
    if(tile(scene,opening,ay-2)!=NG2_TILE_GOLD||tile(scene,opening,ay)!=NG2_TILE_GOLD)return 0;
    middle=tile(scene,opening,ay-1);return middle==NG2_TILE_FLOOR||middle==NG2_TILE_DOOR;
}
static int cycle_side_shop_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,x;
    if(scene->abi_version!=NG2_ABI_VERSION||scene->struct_size!=sizeof(*scene)
        ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
        ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ax-2 < -11||ax+4>11||ay-3 < -5||ay+1>4)return 0;
    for(x=ax;x<=ax+2;++x)if(tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    return cycle_side_shop_shape(scene,ax,ay,0)||cycle_side_shop_shape(scene,ax,ay,1);
}
/* Policy5 has a lower side opening two cells below the offers. Every
 * required wall and both FLOOR caps are observed in this frozen source. */
static int cycle_lower_shop_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,x,y,mirror;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
        ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ax-2 < -11||ax+4>11||ay-1 < -5||ay+3>4)return 0;
    for(x=ax;x<=ax+2;++x)if(tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(mirror=0;mirror<2;++mirror){
        int solid=ax+(mirror?4:-2),gate=ax+(mirror?-2:4),ok=1,opening=tile(scene,gate,ay+2);
        for(y=ay-1;y<=ay+3;++y)ok&=tile(scene,solid,y)==NG2_TILE_GOLD;
        for(x=ax-2;x<=ax+4;++x)ok&=tile(scene,x,ay+3)==NG2_TILE_GOLD;
        if(ok&&tile(scene,gate,ay+1)==NG2_TILE_GOLD
            &&(opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR))return 1;
    }
    return 0;
}
/* The lower rail is fully observed, including at most one interior DOOR.
 * Its extra solid-side GOLD replaces the lost rail support without filling
 * the DOOR or accepting a mere total gold count. */
static int cycle_closed_shop_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,x,y,mirror;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
        ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ax-2 < -11||ax+4>11||ay-1 < -5||ay+3>4)return 0;
    for(x=ax;x<=ax+2;++x)if(tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(mirror=0;mirror<2;++mirror){
        int solid=ax+(mirror?4:-2),gate=ax+(mirror?-2:4),ok=1,doors=0;
        int first=ax-2+mirror,last=ax+3+mirror,opening=tile(scene,gate,ay+1);
        for(y=ay-1;y<=ay+3;++y)ok&=tile(scene,solid,y)==NG2_TILE_GOLD;
        for(x=first;x<=last;++x){
            int value=tile(scene,x,ay+3);
            if(value==NG2_TILE_DOOR){
                ++doors;
                if(x==first||x==last||tile(scene,x-1,ay+3)!=NG2_TILE_GOLD
                    ||tile(scene,x+1,ay+3)!=NG2_TILE_GOLD)ok=0;
            }else if(value!=NG2_TILE_GOLD)ok=0;
        }
        if(doors>1||(doors&&(ay-2 < -5||tile(scene,solid,ay-2)!=NG2_TILE_GOLD)))ok=0;
        if(ok&&tile(scene,gate,ay)==NG2_TILE_GOLD&&tile(scene,gate,ay+2)==NG2_TILE_GOLD
            &&(opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR))return 1;
    }
    return 0;
}
static int cycle_closed_shop_faces(const NG2RingCoverage *w,const NG2RingRow *row){
    const int32_t *a=w->board_boxes[0],*b=w->board_boxes[1];int anchor;
    if(a[2]!=b[2]||abs(a[1]+a[3]-row->sy-15)>2||abs(b[1]+b[3]-row->sy-15)>2
        ||abs(a[1]+a[3]-b[1]-b[3])>2)return 0;
    for(anchor=0;anchor<2;++anchor){
        const int32_t *full=w->board_boxes[anchor],*part=w->board_boxes[1-anchor];
        if(abs(full[1]+full[3]/2-row->sy)<=2&&part[3]<=full[3]&&part[1]>=full[1])return 1;
    }
    return 0;
}
/* Policy7 has one observed full left SIGN and a separately authenticated
 * merchant. Its same-row entrance never supplies an unseen right face. */
static int cycle_single_sign_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,x,y,opening;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
        ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ax-2 < -11||ax+4>11||ay-2 < -5||ay+2>4)return 0;
    for(x=ax;x<=ax+2;++x)if(tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(y=ay-2;y<=ay+2;++y)if(tile(scene,ax-2,y)!=NG2_TILE_GOLD)return 0;
    opening=tile(scene,ax+4,ay);
    return tile(scene,ax+4,ay-1)==NG2_TILE_GOLD&&tile(scene,ax+4,ay+1)==NG2_TILE_GOLD
        &&(opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR);
}
static int cycle_single_sign_merchant(const NG2RingCoverage *w,const NG2RingRow *row){
    const int32_t *box=w->merchant_box;
    return cycle_box(box)&&box[2]==36&&box[3]==36
        &&box[0]>=row->left+15&&box[0]<=row->left+21
        &&box[1]>=row->sy-39&&box[1]<=row->sy-33
        &&cycle_score(w->merchant_score,.94)&&cycle_score(w->merchant_coverage,.95);
}
/* Policy8 positively observes a vertical lower entrance beneath the offers.
 * Ten fixed GOLD cells and both intervening FLOOR cells are independent of
 * the other structural policies' twelve-cell enclosures. */
static int cycle_bottom_shop_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,x,y,opening;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
        ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ax-2 < -11||ax+4>11||ay-2 < -5||ay+3>4)return 0;
    for(x=ax;x<=ax+2;++x)if(tile(scene,x,ay)!=NG2_TILE_ITEM)return 0;
    if(tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(y=ay-2;y<=ay+1;++y)
        if(tile(scene,ax-2,y)!=NG2_TILE_GOLD||tile(scene,ax+4,y)!=NG2_TILE_GOLD)return 0;
    if(tile(scene,ax,ay+3)!=NG2_TILE_GOLD||tile(scene,ax+2,ay+3)!=NG2_TILE_GOLD
        ||tile(scene,ax+1,ay+1)!=NG2_TILE_FLOOR||tile(scene,ax+1,ay+2)!=NG2_TILE_FLOOR)return 0;
    opening=tile(scene,ax+1,ay+3);return opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR;
}
/* Policy9 authenticates the observed offer band independently of its outer
 * wall shape. Every ITEM and protected cell must belong to these three
 * offers; unseen or extra merchandise cannot inherit this certificate. */
static int cycle_observed_shop_scene(const NG2Scene *scene,const NG2RingRow *row,int red_slot){
    int ax,ay,x,i,d;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
        ||(scene->gold_state!=NG2_GOLD_CANDIDATE&&scene->gold_state!=NG2_GOLD_EDGE_DOWN)
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ax-2 < -11||ax+4>11||ay < -5||ay+1>4)return 0;
    for(x=ax;x<=ax+2;++x)
        if(tile(scene,x,ay)!=NG2_TILE_ITEM
            ||tile(scene,x,ay+1)!=(x-ax==red_slot?NG2_TILE_UNKNOWN:NG2_TILE_FLOOR))return 0;
    if(tile(scene,ax-1,ay)!=NG2_TILE_FLOOR||tile(scene,ax+3,ay)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int cx=i%23-11,cy=i/23-5,item=cy==ay&&cx>=ax&&cx<=ax+2,protect=0;
        if((scene->tiles[i]==NG2_TILE_ITEM)!=item)return 0;
        for(d=0;d<5;++d)
            protect|=cy+dy[d]==ay&&cx+dx[d]>=ax&&cx+dx[d]<=ax+2;
        if(scene->protected_cells[i]!=protect)return 0;
    }
    return 1;
}
/* Policy15 positively observes the higher side opening, its complete roof
 * and solid wall. Exact offer projection and lower price floors are checked
 * independently of the producer's numeric fourteen-GOLD certificate. */
static int cycle_upper_side_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,x,y,mirror;
    if(!cycle_observed_shop_scene(scene,row,-1)||row->left<197||row->left>537
        ||row->sy<21||row->sy>323
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ax-2 < -11||ax+4>11||ay-5 < -5||ay+2>4)return 0;
    for(mirror=0;mirror<2;++mirror){
        int solid=ax+(mirror?4:-2),gate=ax+(mirror?-2:4),valid=1,opening=tile(scene,gate,ay-2);
        for(y=ay-5;y<=ay+2;++y)valid&=tile(scene,solid,y)==NG2_TILE_GOLD;
        for(x=0;x<5;++x)valid&=tile(scene,solid+(mirror?-x:x),ay-5)==NG2_TILE_GOLD;
        if(valid&&tile(scene,gate,ay-3)==NG2_TILE_GOLD&&tile(scene,gate,ay-1)==NG2_TILE_GOLD
            &&(opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR))return 1;
    }
    return 0;
}
/* Policy18 is the separately observed row-one offer band after entering a
 * high side gate. Recompute its fourteen distinct roof/side/post supports;
 * the worker's numeric count cannot supply a wall or a hidden lower floor. */
static int cycle_upper_high_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,mirror,x,y;
    if(!cycle_observed_shop_scene(scene,row,-1)
        ||!cycle_structural_cell(row->left,448,&ax)
        ||!cycle_structural_cell(row->sy+48,207,&ay)||ay!=1)return 0;
    for(mirror=0;mirror<2;++mirror){
        int solid=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4,valid=1;
        int opening=tile(scene,gate,ay-4);
        for(y=ay-5;y<=ay+1;++y)valid&=tile(scene,solid,y)==NG2_TILE_GOLD;
        for(x=ax-2;x<=ax+4;++x)valid&=tile(scene,x,ay-5)==NG2_TILE_GOLD;
        if(valid&&tile(scene,gate,ay-3)==NG2_TILE_GOLD
            &&(opening==NG2_TILE_FLOOR||opening==NG2_TILE_DOOR))return 1;
    }
    return 0;
}
/* Policy11 recomputes the observed fourteen-cell offset-entry boundary.
 * Numeric counts and the worker's one-face certificate cannot supply walls
 * or floor missing from this immutable source Scene. */
static int cycle_single_offer_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,mirror,x,y;
    if(!cycle_observed_shop_scene(scene,row,-1)
        ||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
        ||ay-3 < -5||ay+3>4)return 0;
    for(mirror=0;mirror<2;++mirror){
        int wall=mirror?ax+4:ax-2,gate=mirror?ax-2:ax+4,valid=1;
        for(y=ay-3;y<=ay+3;++y)valid&=tile(scene,wall,y)==NG2_TILE_GOLD;
        for(x=ax-2;x<=ax+4;++x)valid&=tile(scene,x,ay+3)==NG2_TILE_GOLD;
        valid&=tile(scene,gate,ay+1)==NG2_TILE_GOLD;
        valid&=tile(scene,gate,ay+2)==NG2_TILE_FLOOR;
        if(valid)return 1;
    }
    return 0;
}
/* Policy17's lower entrance is proved again from the immutable Scene.
 * A numeric count or the missing second face cannot invent these floors. */
static int cycle_single_lower_entry_scene(const NG2Scene *scene,const NG2RingRow *row){
    int ax,ay,mirror,y,gate;
    if(!cycle_observed_shop_scene(scene,row,-1)||row->left<197||row->left>537
        ||row->sy<21||row->sy>224||!cycle_structural_cell(row->left,448,&ax)
        ||!cycle_structural_cell(row->sy+48,207,&ay)||ay-2 < -5||ay+3>4)return 0;
    for(mirror=0;mirror<2;++mirror){
        int wall=mirror?ax-2:ax+4,valid=1;
        for(y=ay-2;y<=ay+2;++y)valid&=tile(scene,wall,y)==NG2_TILE_GOLD;
        if(!valid)continue;
        for(gate=ax;gate<=ax+2;++gate)
            if(tile(scene,gate-1,ay+3)==NG2_TILE_GOLD&&tile(scene,gate+1,ay+3)==NG2_TILE_GOLD
                &&tile(scene,gate,ay+1)==NG2_TILE_FLOOR&&tile(scene,gate,ay+2)==NG2_TILE_FLOOR
                &&tile(scene,gate,ay+3)==NG2_TILE_FLOOR)return 1;
    }
    return 0;
}
/* Numeric face geometry is checked again at adoption, independently of the
 * Ring producer. Common top plus a centered full anchor explains a clipped
 * adjacent component without shifting the observed product/price row. */
static int cycle_observed_shop_faces(const NG2RingCoverage *w,const NG2RingRow *row){
    const int32_t *a=w->board_boxes[0],*b=w->board_boxes[1];
    int cy[2]={a[1]+a[3]/2,b[1]+b[3]/2},anchor;
    if(abs(cy[0]-row->sy)<=2&&abs(cy[1]-row->sy)<=2&&abs(cy[1]-cy[0])<=2)return 1;
    for(anchor=0;anchor<2;++anchor){
        const int32_t *full=w->board_boxes[anchor],*fragment=w->board_boxes[1-anchor];
        if(abs(cy[anchor]-row->sy)<=2&&fragment[1]==full[1]&&fragment[3]<full[3]
            &&abs(fragment[2]-full[2])<=2)return 1;
    }
    return 0;
}
/* A closed red container is a positive identity distinct from generic target
 * absence. The full binary domain remains mandatory after identity checking;
 * no Scene tile is copied or changed to grant lower-floor authority. */
static int cycle_strong_mask_coverage(double value,int ink){
    if(!isfinite(value)||value<0.0||value>1.0||ink<1||ink>1188)return 0;
    double count=round(value*ink);
    return count>=(95*ink)/100&&fabs(value-count/ink)<=1e-9;
}
static int cycle_closed_color_scores(const NG2RingSlot *slot){
    int gold,dark;
    switch(slot->ignored_container_id){case 9:gold=172;dark=548;break;
        case 10:gold=154;dark=484;break;case 11:gold=189;dark=505;break;default:return 0;}
    int strict=cycle_score(slot->ignored_icon_score,.94)&&cycle_score(slot->ignored_gold_iou,.94)
        &&cycle_score(slot->ignored_gold_coverage,.95)&&cycle_score(slot->ignored_dark_iou,.94)
        &&cycle_score(slot->ignored_dark_coverage,.95);
    int strong=cycle_score(slot->ignored_icon_score,.995)
        &&cycle_strong_mask_coverage(slot->ignored_gold_coverage,gold)
        &&cycle_strong_mask_coverage(slot->ignored_dark_coverage,dark);
    return (strict||strong)&&cycle_score(slot->ignored_gold_iou,0.0)&&cycle_score(slot->ignored_dark_iou,0.0)
        &&slot->ignored_gold_coverage<=1.0&&slot->ignored_dark_coverage<=1.0
        &&slot->ignored_gold_iou<=1.0&&slot->ignored_dark_iou<=1.0
        &&slot->ignored_gold_iou<=slot->ignored_gold_coverage+1e-9
        &&slot->ignored_dark_iou<=slot->ignored_dark_coverage+1e-9
        &&slot->ignored_gold_iou+1e-9>=slot->ignored_gold_coverage*gold/1188.0
        &&slot->ignored_dark_iou+1e-9>=slot->ignored_dark_coverage*dark/1188.0;
}
static int cycle_red_closed_cell(const NG2RingSlot *slot,int cx,int sy,int index,const int32_t strip[4],unsigned version){
    const int32_t *pose=slot->ignored_icon_box;NG2RingSlot generic;
    int old=slot->ignored_container_id==11&&cycle_score(slot->ignored_icon_score,.94)
        &&cycle_score(slot->ignored_gold_iou,.94)&&cycle_score(slot->ignored_gold_coverage,.95)
        &&cycle_score(slot->ignored_dark_iou,.94)&&cycle_score(slot->ignored_dark_coverage,.95);
    if(slot->kind!=2||slot->outcome!=NG2_RING_IGNORED_CONTAINER
        ||slot->non_target_id||slot->non_target_conflict
        ||!((version==1&&old)||(version==2&&cycle_closed_color_scores(slot)))
        ||!cycle_box(strip)||!cycle_box(pose)||pose[2]!=36||pose[3]!=33||!cycle_contains(strip,pose)
        ||pose[0]<cx-26||pose[0]>cx-10||pose[1]<sy+24||pose[1]>sy+57)return 0;
    generic=*slot;generic.kind=NG2_RING_GENERIC_NON_TARGET;generic.outcome=NG2_RING_NON_TARGET;
    generic.ignored_container_id=0;generic.ignored_icon_score=generic.ignored_gold_iou=generic.ignored_gold_coverage=0.0;
    generic.ignored_dark_iou=generic.ignored_dark_coverage=0.0;
    memset(generic.ignored_icon_box,0,sizeof(generic.ignored_icon_box));
    return cycle_binary_cell(&generic,cx,sy,index,strip);
}
static int cycle_structural_witness(const NG2Controller *p,const NG2RingResult *result){
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row;int i,j,gold=0,side=w->policy_version==4,lower=w->policy_version==5,closed=w->policy_version==6,single=w->policy_version==7,bottom=w->policy_version==8,red=w->policy_version==10,lower_entry=w->policy_version==17,upper_high=w->policy_version==18,oneface=w->policy_version==11||lower_entry||upper_high,upper=w->policy_version==15,observed=w->policy_version==9||red||oneface,red_slot=-1,v2=w->layout_version==2,v3=w->layout_version==3,object=red||v2,face_count=0,lower_price=-1;
    if(p->cycle.partial||p->cycle.candidate_latched||!p->cycle.full_seen
        ||result->status!=NG2_RING_OK||result->outcome!=NG2_RING_NEGATIVE
        ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
        ||result->selected_row<0||result->selected_row>=result->row_count||result->selected_partial!=-1
        ||result->partial_safe_no_positive||result->partial_count!=2
        ||(w->layout_version!=1&&!v2&&!v3)||((upper||lower_entry||upper_high)&&w->layout_version!=1)||(v3&&!single&&!side)||(w->policy_version!=3&&!side&&!lower&&!closed&&!single&&!bottom&&!observed&&!upper)||w->board_mode!=w->policy_version||w->failure_flags||w->accepted_rows!=1
        ||w->row_index!=result->selected_row||w->observed_items!=3||w->observed_prices!=3
        ||w->non_target_items!=(object?2:3)||w->ignored_containers!=(object?1:0)
        ||w->unmatched_items<0||w->unmatched_items>(180*67)/24||w->unmatched_prices||w->unmatched_boards
        ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE
        ||(!single&&(!cycle_zero_box(w->merchant_box)||w->merchant_score!=0.0||w->merchant_coverage!=0.0)))return 0;
    row=&result->rows[result->selected_row];
    if(row->left<54||row->left>770||row->sy<0||row->sy>325
        ||row->left!=w->row[0]||row->sy!=w->row[1]
        ||!cycle_box(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
        ||w->strip_box[2]!=180||w->strip_box[3]!=67
        ||((observed||v3)&&(w->strip_box[0]<143||w->strip_box[0]+w->strip_box[2]>663
            ||w->strip_box[1]<45||w->strip_box[1]+w->strip_box[3]>315)))return 0;
    if(v3){
        int top=414,bottom_price=0;
        if(!(side?cycle_side_shop_scene(&p->cycle_anchor,row)
                 :cycle_observed_shop_scene(&p->cycle_anchor,row,-1)))return 0;
        for(i=0;i<3;++i){
            const int32_t *price=w->price_boxes[i];
            if(!cycle_box(price)||price[3]<7||price[3]>9)return 0;
            if(price[1]>=row->sy+82){
                if(lower_price>=0)return 0;
                lower_price=i;
            }else{
                if(price[1]<top)top=price[1];
                if(price[1]+price[3]>bottom_price)bottom_price=price[1]+price[3];
            }
        }
        if(lower_price<0||bottom_price-top>9
            ||w->price_boxes[lower_price][1]+w->price_boxes[lower_price][3]<=bottom_price)return 0;
    }
    if(object){
        for(j=0;j<result->row_count;++j)for(i=0;i<3;++i)if(result->rows[j].slots[i].ignored_container_id){
            if(j!=result->selected_row||red_slot>=0
                ||!cycle_red_closed_cell(&row->slots[i],row->left+36*i,row->sy,i,w->strip_box,w->layout_version))return 0;
            red_slot=i;
        }
        for(i=0;i<result->partial_count;++i)if(result->partial[i].ignored_container_id)return 0;
        if(red_slot<0)return 0;
    }
    if(!(upper_high?cycle_upper_high_scene(&p->cycle_anchor,row):lower_entry?cycle_single_lower_entry_scene(&p->cycle_anchor,row):upper?cycle_upper_side_scene(&p->cycle_anchor,row):oneface?cycle_single_offer_scene(&p->cycle_anchor,row):observed?cycle_observed_shop_scene(&p->cycle_anchor,row,red?red_slot:-1):bottom?cycle_bottom_shop_scene(&p->cycle_anchor,row):single?cycle_single_sign_scene(&p->cycle_anchor,row):side?cycle_side_shop_scene(&p->cycle_anchor,row):lower?cycle_lower_shop_scene(&p->cycle_anchor,row):closed?cycle_closed_shop_scene(&p->cycle_anchor,row):cycle_structural_scene(&p->cycle_anchor,row))
        ||(single&&!cycle_single_sign_merchant(w,row)))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)gold+=p->cycle_anchor.tiles[i]==NG2_TILE_GOLD;
    if(gold<(lower_entry?7:(upper||oneface)?14:observed?1:bottom?10:(side||single)?7:12)||w->actual_gold_cells!=gold)return 0;
    for(i=0;i<2;++i){
        const NG2RingEndcap *end=&w->endcaps[i];const int32_t *board=w->board_boxes[i];
        int32_t roi[4]={row->left+72*i-18,row->sy-20,36,40};
        int absent=(single&&i==1)||(oneface&&!w->board_counts[i]);
        if(!cycle_zero_box(w->sign_boxes[i])||w->sign_iou[i]!=0.0||w->sign_coverage[i]!=0.0
            ||(!absent&&(!cycle_box(roi)||!cycle_box(board)||!cycle_contains(roi,board)
            ||board[2]<18||board[2]>36||board[3]<16||board[3]>40
            ||w->board_counts[i]<150||w->board_counts[i]>board[2]*board[3]
            ||(oneface&&board[3]!=29)
            ||abs(board[0]+board[2]/2-row->left-72*i)>2||((oneface||(!closed&&!observed&&!upper))&&abs(board[1]+board[3]/2-row->sy)>2)))
            ||(absent&&(!cycle_zero_box(board)||w->board_counts[i]))
            ||w->board_exterior_count[i]
            ||!cycle_box(end->box)||end->box[0]!=row->left+(i?96:-48)||end->box[1]!=row->sy+36
            ||end->box[2]!=25||end->box[3]!=25||end->count!=625
            ||end->black_count<0||end->black_count>62||end->bright_count<0||end->bright_count>=24
            ||end->price_ink_count<0||end->price_ink_count>=18
            ||end->floor_full!=1||end->floor_upper!=1||end->floor_lower!=1||!cycle_endcap_floor(end))return 0;
        for(j=0;j<4;++j)if(w->board_edge_counts[i][j]||w->board_corner_counts[i][j])return 0;
        face_count+=!absent;
    }
    if(oneface&&face_count!=1)return 0;
    if(!single&&!oneface&&(abs((w->board_boxes[1][0]+w->board_boxes[1][2]/2)
        -(w->board_boxes[0][0]+w->board_boxes[0][2]/2)-72)>2
        ||(!closed&&!observed&&!upper&&abs((w->board_boxes[1][1]+w->board_boxes[1][3]/2)
        -(w->board_boxes[0][1]+w->board_boxes[0][3]/2))>2)))return 0;
    if(closed&&!cycle_closed_shop_faces(w,row))return 0;
    if((observed||upper)&&!oneface&&!cycle_observed_shop_faces(w,row))return 0;
    for(i=0;i<result->row_count;++i)for(j=0;j<3;++j)
        if(!cycle_binary_no_positive(&result->rows[i].slots[j]))return 0;
    for(i=0;i<result->partial_count;++i)if(!cycle_binary_no_positive(&result->partial[i]))return 0;
    for(i=0;i<3;++i){
        const NG2RingSlot *slot=&row->slots[i];const int32_t *price=w->price_boxes[i];
        if(!(i==red_slot?cycle_red_closed_cell(slot,row->left+36*i,row->sy,i,w->strip_box,w->layout_version):cycle_binary_cell(slot,row->left+36*i,row->sy,i,w->strip_box))
            ||memcmp(w->item_boxes[i],slot->non_target_icon_box,sizeof(w->item_boxes[i]))
            ||!cycle_zero_box(w->name_boxes[i])||!cycle_box(price)
            ||price[0]<slot->cx-11||price[0]+price[2]>slot->cx+12
            ||price[1]<row->sy+69||price[1]+price[3]>row->sy+((v2&&i==red_slot)||(v3&&i==lower_price)?91:89)
            ||(v2&&(price[3]>9||(i==red_slot&&price[1]<slot->ignored_icon_box[1]+33))))return 0;
        for(j=0;j<i;++j)if(!memcmp(price,w->price_boxes[j],sizeof(w->price_boxes[i])))return 0;
    }
    if(side||single||v2){
        int top=414,bottom=0;
        for(i=0;i<3;++i){
            if((v2&&i==red_slot)||(v3&&i==lower_price))continue;
            if(w->price_boxes[i][1]<top)top=w->price_boxes[i][1];
            if(w->price_boxes[i][1]+w->price_boxes[i][3]>bottom)bottom=w->price_boxes[i][1]+w->price_boxes[i][3];
        }
        if(bottom-top>9)return 0;
    }
    return cycle_binary_cell(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&cycle_binary_cell(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
/* Independent numeric and own-anchor checks for the two additional positive
 * coverage witnesses. This does not import a producer Scene or its verdict. */
static int cycle_partial_tail121(const NG2RingSlot *slot,const NG2RingRow *row,int group){
    /* Check untrusted int32 coordinates before any addition or abs. */
    if(slot->cx<18||slot->cx>=878||slot->sy<0||slot->sy>347)return 0;
    int outside=abs(slot->cx-row->left+72)<=2||(group&&abs(slot->cx-row->left-144)<=2);
    if(!outside||abs(slot->sy-row->sy)>(group?10:2)
       ||slot->slot||slot->kind||slot->outcome!=NG2_RING_UNKNOWN||!cycle_binary_no_positive(slot)
       ||slot->non_target_id||slot->ignored_container_id||slot->non_target_conflict
       ||slot->non_target_icon_score!=0.0||slot->non_target_name_iou!=0.0||slot->non_target_name_coverage!=0.0
       ||slot->ignored_icon_score!=0.0||slot->ignored_gold_iou!=0.0||slot->ignored_gold_coverage!=0.0
       ||slot->ignored_dark_iou!=0.0||slot->ignored_dark_coverage!=0.0||!cycle_box(slot->icon_box)
       ||!cycle_zero_box(slot->non_target_icon_box)||!cycle_zero_box(slot->non_target_name_box)
       ||!cycle_zero_box(slot->ignored_icon_box))return 0;
    if(slot->word_present)return cycle_box(slot->word_box);
    return slot->word_iou==0.0&&slot->word_coverage==0.0&&cycle_zero_box(slot->word_box);
}
static int cycle_coverage121_witness(const NG2Controller *p,const NG2RingResult *result){
    const NG2RingCoverage *w=&result->certificate;int group=w->policy_version==NG2_RING_GROUPED_SIGN_POLICY;
    if((!group&&w->policy_version!=NG2_RING_RELATIVE_SIGN_POLICY)||p->cycle.partial
       ||p->cycle.candidate_latched||!p->cycle.full_seen||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)
       ||result->status!=NG2_RING_OK||result->outcome!=NG2_RING_NEGATIVE||result->coverage!=NG2_RING_COVERAGE_COMPLETE
       ||result->row_count<1||result->row_count>4||result->selected_row<0||result->selected_row>=result->row_count
       ||result->partial_count<2||result->partial_count>NG2_RING_MAX_PARTIAL||result->selected_partial!=-1||result->partial_safe_no_positive
       ||w->layout_version!=1||w->board_mode!=w->policy_version||w->failure_flags||w->accepted_rows!=1
       ||w->row_index!=result->selected_row||w->observed_items!=3||w->observed_prices!=3
       ||w->non_target_items!=3||w->ignored_containers||w->unmatched_prices||w->unmatched_boards
       ||w->unmatched_items<0||w->unmatched_items>(180*67)/24||w->scene_state!=NG2_FLOOR
       ||w->scene_goods!=NG2_GOODS_VISIBLE||!cycle_zero_box(w->merchant_box)
       ||w->merchant_score!=0.0||w->merchant_coverage!=0.0)return 0;
    const NG2RingRow *row=&result->rows[result->selected_row];int gold=0,alternate=0;
    if(row->left<54||row->left>770||row->sy<0||row->sy>323||w->row[0]!=row->left||w->row[1]!=row->sy
       ||!cycle_box(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67
       ||p->cycle_anchor.abi_version!=NG2_ABI_VERSION||p->cycle_anchor.struct_size!=sizeof(NG2Scene)
       ||!cycle_observed_shop_scene(&p->cycle_anchor,row,-1)
       ||!(group?cycle_closed_shop_scene(&p->cycle_anchor,row):cycle_single_sign_scene(&p->cycle_anchor,row)))return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=p->cycle_anchor.tiles[i]==NG2_TILE_GOLD;
    if(gold<(group?12:7)||w->actual_gold_cells!=gold)return 0;
    for(int side=0;side<2;side++) {
        const int32_t *board=w->board_boxes[side];const NG2RingEndcap *end=&w->endcaps[side];
        int32_t roi[4]={row->left+72*side-18,row->sy-20,36,40};
        if(group||side==0) {
            if(!cycle_box(roi)||!cycle_box(board)||!cycle_contains(roi,board)
               ||board[2]<29||board[2]>30||board[3]<29||board[3]>30
               ||w->board_counts[side]<150||w->board_counts[side]>board[2]*board[3]
               ||abs(board[0]+board[2]/2-row->left-72*side)>2||abs(board[1]+board[3]/2-row->sy)>2)return 0;
        } else if(!cycle_zero_box(board)||w->board_counts[side])return 0;
        if(w->board_exterior_count[side])return 0;
        for(int k=0;k<4;k++)if(w->board_edge_counts[side][k]||w->board_corner_counts[side][k])return 0;
        if(!group&&side==0) {
            const int32_t *glyph=w->sign_boxes[side];
            if(!cycle_box(glyph)||glyph[2]!=24||glyph[3]!=11||!cycle_contains(board,glyph)
               ||glyph[0]<row->left-15||glyph[0]>row->left-9||glyph[1]<row->sy-6||glyph[1]>row->sy
               ||!cycle_score(w->sign_iou[side],.94)||!cycle_score(w->sign_coverage[side],.95)
               ||w->sign_iou[side]>1.0||w->sign_coverage[side]>1.0)return 0;
        } else if(!cycle_zero_box(w->sign_boxes[side])||w->sign_iou[side]!=0.0||w->sign_coverage[side]!=0.0)return 0;
        if(!cycle_box(end->box)||end->box[0]!=row->left+(side?96:-48)||end->box[1]!=row->sy+36
           ||end->box[2]!=25||end->box[3]!=25||end->count!=625||end->black_count<0||end->black_count>62
           ||end->bright_count<0||end->bright_count>=24||end->price_ink_count<0||end->price_ink_count>=18
           ||end->r<0||end->r>255||end->g<0||end->g>255||end->b<0||end->b>255||end->spread!=1
           ||end->floor_full!=1||end->floor_lower!=1||!cycle_endcap_floor(end))return 0;
        if(group&&end->floor_upper==NG2_RING_FLOOR_DIAGONAL_PROOF)alternate++;
        else if(end->floor_upper!=1)return 0;
    }
    if(group&&(alternate!=1||!cycle_closed_shop_faces(w,row)||(w->board_counts[0]<300&&w->board_counts[1]<300)
       ||w->board_boxes[0][2]!=w->board_boxes[1][2]||w->board_boxes[0][3]!=w->board_boxes[1][3]
       ||w->board_boxes[0][1]!=w->board_boxes[1][1]
       ||abs(w->board_boxes[1][0]+w->board_boxes[1][2]/2-w->board_boxes[0][0]-w->board_boxes[0][2]/2-72)>2))return 0;
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *alias=&result->rows[r];
        if(alias->left<54||alias->left>770||alias->sy<0||alias->sy>323
           ||abs(alias->left-row->left)>2||abs(alias->sy-row->sy)>(group?10:2)
           ||!cycle_observed_shop_scene(&p->cycle_anchor,alias,-1))return 0;
        int32_t strip[4]={alias->left-54,alias->sy+24,180,67};if(!cycle_box(strip))return 0;
        for(int s=0;s<3;s++)if(!cycle_binary_cell(&alias->slots[s],alias->left+36*s,alias->sy,s,strip))return 0;
    }
    for(int s=0;s<result->partial_count;s++)if(!cycle_binary_no_positive(&result->partial[s]))return 0;
    for(int s=2;s<result->partial_count;s++) {
        if(!cycle_partial_tail121(&result->partial[s],row,group))return 0;
        for(int j=0;j<s;j++)if(result->partial[s].cx==result->partial[j].cx&&result->partial[s].sy==result->partial[j].sy)return 0;
    }
    int lower=-1;
    for(int s=0;s<3;s++) {
        const int32_t *price=w->price_boxes[s];
        if(!cycle_binary_cell(&row->slots[s],row->left+36*s,row->sy,s,w->strip_box)
           ||memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s]))
           ||!cycle_zero_box(w->name_boxes[s])||!cycle_box(price)||price[0]<row->left+36*s-11
           ||price[0]+price[2]>row->left+36*s+12||price[1]<row->sy+69||price[1]+price[3]>row->sy+89)return 0;
        for(int k=0;k<s;k++)if(!memcmp(price,w->price_boxes[k],sizeof(w->price_boxes[s])))return 0;
    }
    /* TEST143: the same shared row rule as the producer and the Ring
     * certificate (one baseline, at most one lower price), re-checked here
     * on the numeric certificate against this controller's own anchor. */
    if(!group&&!ng2_price_row_layout((const int32_t (*)[4])w->price_boxes,row->sy,&lower))return 0;
    return cycle_binary_cell(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&cycle_binary_cell(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
/* Independent own-anchor and numeric verification of the price-unused
 * layout. No old price-dependent policy is normalized into this proof. */
static int cycle_price_independent_word122(const NG2RingSlot *slot){
    if(slot->word_present<0||slot->word_present>1||!cycle_score(slot->word_iou,0.0)
       ||!cycle_score(slot->word_coverage,0.0))return 0;
    if(slot->word_present)return cycle_box(slot->word_box);
    return slot->word_iou==0.0&&slot->word_coverage==0.0&&cycle_zero_box(slot->word_box);
}
static int cycle_price_independent_witness122(const NG2Controller *p,const NG2RingResult *result){
    const NG2RingCoverage *w=&result->certificate;
    if(p->cycle.partial||p->cycle.candidate_latched||!p->cycle.full_seen
       ||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||result->outcome!=NG2_RING_NEGATIVE||result->coverage!=NG2_RING_COVERAGE_COMPLETE
       ||result->row_count<1||result->row_count>4||result->selected_row<0||result->selected_row>=result->row_count
       ||result->selected_partial!=-1||result->partial_safe_no_positive||result->partial_count<2||result->partial_count>NG2_RING_MAX_PARTIAL
       ||w->policy_version!=NG2_RING_PRICE_INDEPENDENT_POLICY||w->board_mode!=NG2_RING_PRICE_INDEPENDENT_POLICY
       ||w->layout_version!=NG2_RING_PRICE_INDEPENDENT_LAYOUT||w->failure_flags||w->accepted_rows!=1
       ||w->row_index!=result->selected_row||w->observed_items!=3||w->non_target_items!=3||w->ignored_containers
       ||w->observed_prices||w->unmatched_prices||w->unmatched_boards||w->unmatched_items<0||w->unmatched_items>(180*67)/24
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE
       ||p->cycle_anchor.abi_version!=NG2_ABI_VERSION||p->cycle_anchor.struct_size!=sizeof(NG2Scene))return 0;
    const NG2RingRow *row=&result->rows[result->selected_row];int gold=0;
    if(row->left<197||row->left>537||row->sy<21||row->sy>224||w->row[0]!=row->left||w->row[1]!=row->sy
       ||!cycle_box(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67
       ||!cycle_single_sign_scene(&p->cycle_anchor,row)||!cycle_observed_shop_scene(&p->cycle_anchor,row,-1)
       ||!cycle_single_sign_merchant(w,row)||w->merchant_score>1.0||w->merchant_coverage>1.0)return 0;
    for(int i=0;i<NG2_TILE_COUNT;i++)gold+=p->cycle_anchor.tiles[i]==NG2_TILE_GOLD;
    if(gold<7||w->actual_gold_cells!=gold)return 0;
    for(int side=0;side<2;side++) {
        const NG2RingEndcap *cap=&w->endcaps[side];const int32_t *board=w->board_boxes[side];
        int32_t roi[4]={row->left-18,row->sy-20,36,40};
        if(!side) {
            if(!cycle_box(roi)||!cycle_box(board)||!cycle_contains(roi,board)
               ||board[2]<29||board[2]>30||board[3]<29||board[3]>30
               ||w->board_counts[0]<150||w->board_counts[0]>board[2]*board[3]
               ||abs(board[0]+board[2]/2-row->left)>2||abs(board[1]+board[3]/2-row->sy)>2)return 0;
        } else if(!cycle_zero_box(board)||w->board_counts[side])return 0;
        if(!cycle_zero_box(w->sign_boxes[side])||w->sign_iou[side]!=0.0||w->sign_coverage[side]!=0.0
           ||w->board_exterior_count[side]||!cycle_box(cap->box)||cap->box[0]!=row->left+(side?96:-48)
           ||cap->box[1]!=row->sy+36||cap->box[2]!=25||cap->box[3]!=25||cap->count!=625
           ||cap->black_count<0||cap->black_count>62||cap->bright_count<0||cap->bright_count>=24
           ||cap->price_ink_count<0||cap->price_ink_count>=18||cap->r<0||cap->r>255||cap->g<0||cap->g>255
           ||cap->b<0||cap->b>255||cap->spread!=1||cap->floor_full!=1||cap->floor_upper!=1
           ||cap->floor_lower!=1||!cycle_endcap_floor(cap))return 0;
        for(int k=0;k<4;k++)if(w->board_edge_counts[side][k]||w->board_corner_counts[side][k])return 0;
    }
    for(int r=0;r<result->row_count;r++) {
        const NG2RingRow *alias=&result->rows[r];
        if(alias->left<197||alias->left>537||alias->sy<21||alias->sy>224
           ||abs(alias->left-row->left)>2||abs(alias->sy-row->sy)>2
           ||!cycle_observed_shop_scene(&p->cycle_anchor,alias,-1))return 0;
        int32_t strip[4]={alias->left-54,alias->sy+24,180,67};if(!cycle_box(strip))return 0;
        for(int s=0;s<3;s++)if(!cycle_binary_cell(&alias->slots[s],alias->left+36*s,alias->sy,s,strip)
            ||!cycle_price_independent_word122(&alias->slots[s]))return 0;
    }
    for(int s=0;s<3;s++)if(!cycle_zero_box(w->price_boxes[s])||!cycle_zero_box(w->name_boxes[s])
        ||memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s])))return 0;
    for(int s=0;s<result->partial_count;s++) {
        if(!cycle_binary_no_positive(&result->partial[s])||!cycle_price_independent_word122(&result->partial[s]))return 0;
        if(s>=2) {
            if(!cycle_partial_tail121(&result->partial[s],row,0))return 0;
            for(int j=0;j<s;j++)if(result->partial[s].cx==result->partial[j].cx&&result->partial[s].sy==result->partial[j].sy)return 0;
        }
    }
    return cycle_binary_cell(&result->partial[0],row->left-36,row->sy,0,w->strip_box)
        &&cycle_binary_cell(&result->partial[1],row->left+108,row->sy,0,w->strip_box);
}
static int cycle_two_sign_geometry123(const NG2RingCoverage *w,NG2RingRow rows[2]) {
    int seed[2][2],full[2];
    for(int side=0;side<2;side++) {
        const int32_t *b=w->board_boxes[side];
        if(!cycle_box(b)||b[2]<18||b[2]>36||b[3]<16||b[3]>30
           ||w->board_counts[side]<150||w->board_counts[side]>b[2]*b[3])return 0;
        seed[side][0]=b[0]+b[2]/2-72*side;seed[side][1]=b[1]+b[3]/2;
        full[side]=b[2]>=29&&b[2]<=30&&b[3]>=29&&b[3]<=30;
    }
    int master=full[0]?0:full[1]?1:-1;if(master<0)return 0;
    const int32_t *a=w->board_boxes[master],*b=w->board_boxes[1-master];
    if(abs(seed[0][0]-seed[1][0])>2)return 0;
    if(full[1-master]) {if(abs(seed[0][1]-seed[1][1])>2)return 0;}
    else if(b[1]!=a[1]||b[3]>=a[3]||abs(b[2]-a[2])>2)return 0;
    for(int side=0;side<2;side++) {
        const int32_t *box=w->board_boxes[side];
        int cx=seed[master][0]+72*side,sy=seed[master][1];
        /* This ROI bounds the real face, but no pixel outside its actual
         * observed box is read or claimed to be non-HUD. */
        if(box[0]<cx-18||box[0]+box[2]>cx+18
           ||box[1]<sy-20||box[1]+box[3]>sy+20)return 0;
    }
    memset(rows,0,2*sizeof(*rows));rows[0].word_slot=rows[1].word_slot=-1;
    rows[0].left=seed[master][0];rows[0].sy=seed[master][1];
    if(seed[0][0]==seed[1][0]&&seed[0][1]==seed[1][1])return 1;
    rows[1].left=seed[1-master][0];rows[1].sy=seed[1-master][1];return 2;
}
static NG2RingEndcap cycle_two_sign_vertical_stat123(const NG2RingCoverage *w,int side,int half) {
    const int32_t *v=half?w->board_edge_counts[side]:w->sign_boxes[side];
    NG2RingEndcap a={0};a.r=v[0];a.g=v[1];a.b=v[2];a.black_count=v[3];
    a.count=half?325:300;a.bright_count=w->board_corner_counts[side][half];
    a.spread=w->board_corner_counts[side][half+2];return a;
}
static int cycle_two_sign_vertical_numbers123(const NG2RingCoverage *w,int side) {
    NG2RingEndcap a=cycle_two_sign_vertical_stat123(w,side,0),b=cycle_two_sign_vertical_stat123(w,side,1);
    const NG2RingEndcap *cap=&w->endcaps[side];
    NG2RingEndcap halves[2]={a,b};
    for(int h=0;h<2;h++) {
        NG2RingEndcap q=halves[h];
        if(q.r<0||q.r>255||q.g<0||q.g>255||q.b<0||q.b>255||q.spread!=1
           ||q.black_count<0||q.black_count>q.count||q.bright_count<0||q.bright_count>q.count
           ||!cycle_endcap_floor(&q)||!(100*(q.count-q.black_count)>=90*q.count&&625*q.bright_count<24*q.count))return 0;
    }
    return a.count+b.count==cap->count&&a.black_count+b.black_count==cap->black_count
        &&a.bright_count+b.bright_count==cap->bright_count;
}
static int cycle_two_sign_numbers123(const NG2RingResult *result) {
    if(!result||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
       ||(result->outcome!=NG2_RING_UNKNOWN&&result->outcome!=NG2_RING_NEGATIVE)
       ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->selected_row!=0||result->selected_partial!=-1
       ||result->partial_safe_no_positive||result->row_count<1||result->row_count>2
       ||result->partial_count<2*result->row_count||result->partial_count>NG2_RING_MAX_PARTIAL)return 0;
    const NG2RingCoverage *w=&result->certificate;NG2RingRow expected[2];int n=cycle_two_sign_geometry123(w,expected),ax=0,ay=0;
    if(n!=result->row_count||w->policy_version!=NG2_RING_TWO_SIGN_POLICY||w->board_mode!=NG2_RING_TWO_SIGN_POLICY
       ||w->layout_version!=NG2_RING_TWO_SIGN_LAYOUT||w->failure_flags||w->accepted_rows!=1||w->row_index!=0
       ||w->observed_items!=3||w->non_target_items!=3||w->ignored_containers||w->observed_prices||w->unmatched_prices
       ||w->unmatched_boards||w->unmatched_items<0||w->unmatched_items>(180*67)/24
       ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE||w->actual_gold_cells<1||w->actual_gold_cells>NG2_TILE_COUNT
       ||w->merchant_score!=0.0||w->merchant_coverage!=0.0)return 0;
    for(int k=0;k<4;k++)if(w->merchant_box[k])return 0;
    const NG2RingRow *row=&result->rows[0];
    if(row->left!=expected[0].left||row->sy!=expected[0].sy||row->left<197||row->left>537||row->sy<21||row->sy>224
       ||w->row[0]!=row->left||w->row[1]!=row->sy||!cycle_structural_cell(row->left,448,&ax)||!cycle_structural_cell(row->sy+48,207,&ay)
       ||!cycle_box(w->strip_box)||w->strip_box[0]!=row->left-54||w->strip_box[1]!=row->sy+24
       ||w->strip_box[2]!=180||w->strip_box[3]!=67)return 0;
    int alternates=0;
    for(int side=0;side<2;side++) {
        const NG2RingEndcap *cap=&w->endcaps[side];
        if(w->sign_iou[side]!=0.0||w->sign_coverage[side]!=0.0||w->board_exterior_count[side]
           ||!cycle_box(cap->box)||cap->box[0]!=row->left+(side?96:-48)||cap->box[1]!=row->sy+36
           ||cap->box[2]!=25||cap->box[3]!=25||cap->count!=625||cap->black_count<0||cap->black_count>62
           ||cap->bright_count<0||cap->bright_count>=24||cap->price_ink_count<0||cap->price_ink_count>=18
           ||cap->r<0||cap->r>255||cap->g<0||cap->g>255||cap->b<0||cap->b>255||cap->spread!=1
           ||cap->floor_full!=1||cap->floor_lower!=1||!cycle_endcap_floor(cap))return 0;
        if(cap->floor_upper==NG2_RING_FLOOR_VERTICAL_PROOF) {
            if(!cycle_two_sign_vertical_numbers123(w,side))return 0;
            alternates++;
        } else {
            if(cap->floor_upper!=1)return 0;
            for(int k=0;k<4;k++)if(w->sign_boxes[side][k]||w->board_edge_counts[side][k]||w->board_corner_counts[side][k])return 0;
        }
    }
    if(alternates>1)return 0;
    for(int r=0;r<n;r++) {
        const NG2RingRow *alias=&result->rows[r];int x,y;
        if(alias->word_slot!=-1||alias->left!=expected[r].left||alias->sy!=expected[r].sy||alias->left<197||alias->left>537||alias->sy<21||alias->sy>224
           ||!cycle_structural_cell(alias->left,448,&x)||!cycle_structural_cell(alias->sy+48,207,&y)||x!=ax||y!=ay)return 0;
        int32_t strip[4]={alias->left-54,alias->sy+24,180,67};if(!cycle_box(strip))return 0;
        for(int s=0;s<3;s++)if(!cycle_binary_cell(&alias->slots[s],alias->left+36*s,alias->sy,s,strip)
            ||!cycle_price_independent_word122(&alias->slots[s]))return 0;
        for(int h=0;h<2;h++)if(!cycle_binary_cell(&result->partial[2*r+h],alias->left+(h?108:-36),alias->sy,0,strip))return 0;
    }
    for(int s=0;s<result->partial_count;s++) {
        const NG2RingSlot *slot=&result->partial[s];
        if(!cycle_binary_no_positive(slot)||!cycle_price_independent_word122(slot))return 0;
        for(int j=0;j<s;j++)if(slot->cx==result->partial[j].cx&&slot->sy==result->partial[j].sy)return 0;
        if(s>=2*n) {
            int tail=0;
            for(int r=0;r<n;r++)tail|=slot->sy==expected[r].sy
                &&(slot->cx==expected[r].left-72||slot->cx==expected[r].left+144)&&cycle_partial_tail121(slot,&expected[r],1);
            if(!tail)return 0;
        }
    }
    for(int s=0;s<3;s++) {
        for(int k=0;k<4;k++)if(w->price_boxes[s][k]||w->name_boxes[s][k])return 0;
        if(memcmp(w->item_boxes[s],row->slots[s].non_target_icon_box,sizeof(w->item_boxes[s])))return 0;
    }
    return 1;
}

static int cycle_two_sign_witness123(const NG2Controller *p,const NG2RingResult *result){
    if(p->cycle.partial||p->cycle.candidate_latched||!p->cycle.full_seen
       ||result->outcome!=NG2_RING_NEGATIVE||!cycle_two_sign_numbers123(result)
       ||p->cycle_anchor.abi_version!=NG2_ABI_VERSION||p->cycle_anchor.struct_size!=sizeof(NG2Scene))return 0;
    int gold=0;for(int i=0;i<NG2_TILE_COUNT;i++)gold+=p->cycle_anchor.tiles[i]==NG2_TILE_GOLD;
    if(gold!=result->certificate.actual_gold_cells)return 0;
    for(int r=0;r<result->row_count;r++)if(!cycle_observed_shop_scene(&p->cycle_anchor,&result->rows[r],-1))return 0;
    return 1;
}

/* TEST147 (policy 24): the controller's own re-check of the visible-evidence
 * proof. It recomputes every claim it can from numbers and from its own
 * Scene: the row and its aliases, the anchor's place (one authenticated SHOP
 * face or the merchant), the evidence boxes against the pixels an overlay may
 * hide, the cells and words of the exact sweep, the end floor boxes, the
 * empty name boxes (no name is searched: names are not shown), and the exact
 * three-ITEM scene with its protected halo (TEST155: not the halo's
 * readings). */
static int cycle_frame147(const int32_t b[4]){
    return b[2]>0&&b[3]>0&&b[0]>=0&&b[1]>=0&&b[0]<=896-b[2]&&b[1]<=414-b[3];
}
static int cycle_seen147(const int32_t b[4]){
    return cycle_frame147(b)&&!ng2_overlay_unseen_hit(b[0],b[1],b[0]+b[2],b[1]+b[3]);
}
static int cycle_visible_scene147(const NG2Scene *s,int left,int sy,int *ax,int *ay){
    int i,gold=0;
    if(s->abi_version!=NG2_ABI_VERSION||s->struct_size!=sizeof(*s)||s->state!=NG2_FLOOR
        ||s->goods!=NG2_GOODS_VISIBLE||(s->gold_state!=NG2_GOLD_CANDIDATE&&s->gold_state!=NG2_GOLD_EDGE_DOWN)
        ||!cycle_structural_cell(left,448,ax)||!cycle_structural_cell(sy+48,207,ay)
        ||*ax-1< -11||*ax+3>11||*ay-1< -5||*ay+1>4)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int cx=i%23-11,cy=i/23-5,item=cy==*ay&&cx>=*ax&&cx<=*ax+2;
        int halo=(cy==*ay&&cx>=*ax-1&&cx<=*ax+3)||((cy==*ay-1||cy==*ay+1)&&cx>=*ax&&cx<=*ax+2);
        if((s->tiles[i]==NG2_TILE_ITEM)!=item||s->protected_cells[i]!=halo)return 0;
        gold+=s->tiles[i]==NG2_TILE_GOLD;
    }
    /* TEST155 (FR-155-HALO-READING): the halo cells may read as anything
     * but an item, as in the Ring. */
    return gold>0;
}
static int cycle_visible_cells147(int left,int sy){
    int cell;int32_t strip[4]={left-54,sy+24,180,67};
    for(cell=-1;cell<=3;++cell){
        int32_t area[4]={left+36*cell-17,sy+24,35,cell>=0&&cell<=2?45:42};
        if(!cycle_seen147(area))return 0;
    }
    return cycle_frame147(strip);
}
static int cycle_visible_cell147(const NG2RingSlot *slot,int cx,int sy,int index){
    const int32_t *pose=slot->icon_box,*cell=slot->non_target_icon_box;
    if(slot->cx!=cx||slot->sy!=sy||slot->slot!=index||slot->kind!=NG2_RING_GENERIC_NON_TARGET
        ||slot->outcome!=NG2_RING_NON_TARGET||slot->icon_score_exact||!cycle_binary_no_positive(slot)
        ||slot->icon_score!=slot->icon_upper_bound||slot->non_target_id||slot->ignored_container_id
        ||slot->non_target_conflict||slot->non_target_icon_score!=0.0||slot->non_target_name_iou!=0.0
        ||slot->non_target_name_coverage!=0.0||slot->ignored_icon_score!=0.0||slot->ignored_gold_iou!=0.0
        ||slot->ignored_gold_coverage!=0.0||slot->ignored_dark_iou!=0.0||slot->ignored_dark_coverage!=0.0
        ||!cycle_zero_box(slot->non_target_name_box)||!cycle_zero_box(slot->ignored_icon_box))return 0;
    return cycle_frame147(pose)&&((pose[2]==32&&pose[3]==28)||(pose[2]==33&&pose[3]==28)
            ||(pose[2]==34&&pose[3]==29))&&pose[0]+pose[2]/2>=cx-18&&pose[0]+pose[2]/2<cx+18
        &&pose[1]>=sy+24&&pose[1]+pose[3]<=sy+91
        &&cell[0]==cx-18&&cell[1]==sy+24&&cell[2]==36&&cell[3]==67;
}
static int cycle_visible_numbers147(const NG2RingResult *result){
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *base;const int32_t *m=w->merchant_box;
    int ax,ay,side,k,r,j,s,anchors=0,merchant;
    if(result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)||result->status!=NG2_RING_OK
        ||result->outcome!=NG2_RING_NEGATIVE||result->coverage!=NG2_RING_COVERAGE_COMPLETE
        ||result->row_count<1||result->row_count>2||result->selected_row<0||result->selected_row>=result->row_count
        ||result->selected_partial!=-1||result->partial_safe_no_positive||result->partial_count!=2*result->row_count
        ||w->policy_version!=NG2_RING_VISIBLE_EVIDENCE_POLICY||w->board_mode!=NG2_RING_VISIBLE_EVIDENCE_POLICY
        ||w->layout_version!=NG2_RING_VISIBLE_EVIDENCE_LAYOUT||w->failure_flags||w->accepted_rows!=1
        ||w->row_index!=result->selected_row||w->observed_items!=3||w->non_target_items!=3||w->ignored_containers
        ||w->observed_prices!=3||w->unmatched_prices||w->unmatched_boards||w->unmatched_items<0||w->unmatched_items>(180*67)/24
        ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE||w->actual_gold_cells<1
        ||w->actual_gold_cells>NG2_TILE_COUNT)return 0;
    base=&result->rows[result->selected_row];
    {
        int32_t strip[4]={base->left-54,base->sy+24,180,67};
        if(w->row[0]!=base->left||w->row[1]!=base->sy||memcmp(w->strip_box,strip,sizeof(strip))||!cycle_frame147(strip)
            ||!cycle_structural_cell(base->left,448,&ax)||!cycle_structural_cell(base->sy+48,207,&ay)
            ||ax-1< -11||ax+3>11||ay-1< -5||ay+1>4)return 0;
    }
    merchant=!cycle_zero_box(m)||w->merchant_score!=0.0||w->merchant_coverage!=0.0;
    if(merchant&&(!cycle_seen147(m)||m[2]!=36||m[3]!=36||m[0]<base->left+15||m[0]>base->left+21
        ||m[1]<base->sy-39||m[1]>base->sy-33||!cycle_score(w->merchant_score,.94)
        ||!cycle_score(w->merchant_coverage,.95)))return 0;
    for(side=0;side<2;++side){
        const int32_t *face=w->board_boxes[side],*glyph=w->sign_boxes[side];int cx=base->left+72*side;
        if(cycle_zero_box(face)){
            if(w->board_counts[side]||w->sign_iou[side]!=0.0||w->sign_coverage[side]!=0.0||!cycle_zero_box(glyph))return 0;
            continue;
        }
        if(!cycle_box(face)||face[2]<29||face[2]>30||face[3]<29||face[3]>30
            ||w->board_counts[side]<150||w->board_counts[side]>face[2]*face[3]
            ||abs(face[0]+face[2]/2-cx)>2||abs(face[1]+face[3]/2-base->sy)>2
            ||!cycle_box(glyph)||glyph[0]<face[0]||glyph[1]<face[1]
            ||glyph[0]+glyph[2]>face[0]+face[2]||glyph[1]+glyph[3]>face[1]+face[3]
            ||!cycle_score(w->sign_iou[side],.94)||!cycle_score(w->sign_coverage[side],.95))return 0;
        ++anchors;
    }
    if(anchors+merchant!=1)return 0;
    /* TEST152: item names are not shown (the user's setting since TEST148
     * lap 4); the proof searches no name line, so its certificate holds no
     * name box. */
    for(k=0;k<3;++k)if(!cycle_zero_box(w->name_boxes[k]))return 0;
    for(r=0;r<result->row_count;++r){
        const NG2RingRow *alias=&result->rows[r];
        if(alias->word_slot!=-1||abs(alias->left-base->left)>2||abs(alias->sy-base->sy)>6
            ||!cycle_visible_cells147(alias->left,alias->sy))return 0;
        for(j=0;j<r;++j)if(result->rows[j].left==alias->left&&result->rows[j].sy==alias->sy)return 0;
        for(s=0;s<3;++s)if(!cycle_visible_cell147(&alias->slots[s],alias->left+36*s,alias->sy,s)
            ||!cycle_price_independent_word122(&alias->slots[s]))return 0;
        for(s=0;s<2;++s)if(!cycle_visible_cell147(&result->partial[2*r+s],alias->left+(s?108:-36),alias->sy,0)
            ||!cycle_price_independent_word122(&result->partial[2*r+s]))return 0;
    }
    for(side=0;side<2;++side){
        const NG2RingEndcap *cap=&w->endcaps[side];int cx=base->left+(side?108:-36);
        int32_t box[4]={cx-12,base->sy+36,25,25},price[4]={cx-11,base->sy+69,23,20};
        /* TEST148: three items proven by three prices are the shop's whole
         * stock, so a cell beyond the row need not be lit floor; it shows no
         * item pixels and, where visible, no price. */
        if(memcmp(cap->box,box,sizeof(box))||!cycle_seen147(box)||!cycle_frame147(price)
            ||cap->count!=625||cap->black_count<0||cap->black_count>625||cap->bright_count<0||cap->bright_count>=24
            ||cap->price_ink_count<0||cap->price_ink_count>23*20||(cycle_seen147(price)&&cap->price_ink_count>=18))return 0;
    }
    for(s=0;s<3;++s){
        const int32_t *price=w->price_boxes[s];int cx=base->left+36*s;
        if(!cycle_seen147(price)||price[0]<cx-11||price[0]+price[2]>cx+12||price[1]<base->sy+69
            ||price[1]+price[3]>base->sy+89)return 0;
        if(memcmp(w->item_boxes[s],base->slots[s].non_target_icon_box,sizeof(w->item_boxes[s])))return 0;
    }
    {
        int lower=-2;
        return ng2_price_row_layout((const int32_t (*)[4])w->price_boxes,base->sy,&lower);
    }
}
static int cycle_visible_witness147(const NG2Controller *p,const NG2RingResult *result){
    int r,gold=0,ax,ay,x,y;
    if(p->cycle.partial||p->cycle.candidate_latched||!p->cycle.full_seen||!cycle_visible_numbers147(result)
        ||p->cycle_anchor.abi_version!=NG2_ABI_VERSION||p->cycle_anchor.struct_size!=sizeof(NG2Scene))return 0;
    for(r=0;r<NG2_TILE_COUNT;++r)gold+=p->cycle_anchor.tiles[r]==NG2_TILE_GOLD;
    if(gold!=result->certificate.actual_gold_cells)return 0;
    if(!cycle_visible_scene147(&p->cycle_anchor,result->rows[result->selected_row].left,
        result->rows[result->selected_row].sy,&ax,&ay))return 0;
    for(r=0;r<result->row_count;++r)
        if(!cycle_visible_scene147(&p->cycle_anchor,result->rows[r].left,result->rows[r].sy,&x,&y)||x!=ax||y!=ay)return 0;
    return 1;
}

static int cycle_negative_witness(const NG2Controller *p,const NG2RingResult *result){
    const NG2RingCoverage *w=&result->certificate;const NG2RingRow *row;int i,j,gold=0,named=0,ignored=0;
    if(w->policy_version==NG2_RING_VISIBLE_EVIDENCE_POLICY)return cycle_visible_witness147(p,result);
    if(w->policy_version==NG2_RING_TWO_SIGN_POLICY)return cycle_two_sign_witness123(p,result);
    if(w->policy_version==NG2_RING_PRICE_INDEPENDENT_POLICY)return cycle_price_independent_witness122(p,result);
    if(w->policy_version==NG2_RING_RELATIVE_SIGN_POLICY||w->policy_version==NG2_RING_GROUPED_SIGN_POLICY)return cycle_coverage121_witness(p,result);
    if(w->policy_version==3||w->policy_version==4||w->policy_version==5||w->policy_version==6||w->policy_version==7||w->policy_version==8||w->policy_version==9||w->policy_version==10||w->policy_version==11||w->policy_version==15||w->policy_version==17||w->policy_version==18)return cycle_structural_witness(p,result);
    if(p->cycle.partial||p->cycle.candidate_latched||!p->cycle.full_seen
        ||result->coverage!=NG2_RING_COVERAGE_COMPLETE||result->row_count<1||result->row_count>4
        ||result->selected_row<0||result->selected_row>=result->row_count||result->selected_partial!=-1
        ||result->partial_safe_no_positive||result->partial_count<0||result->partial_count>12
        ||w->layout_version!=1||(w->policy_version!=1&&w->policy_version!=2)||w->failure_flags||w->accepted_rows!=1
        ||w->row_index!=result->selected_row||w->observed_items!=3||w->observed_prices!=3
        ||(w->board_mode!=1&&w->board_mode!=2)
        ||w->unmatched_items||w->unmatched_prices||w->unmatched_boards
        ||w->scene_state!=NG2_FLOOR||w->scene_goods!=NG2_GOODS_VISIBLE
        ||p->cycle_anchor.state!=NG2_FLOOR||p->cycle_anchor.goods!=NG2_GOODS_VISIBLE)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)gold+=p->cycle_anchor.tiles[i]==NG2_TILE_GOLD;
    if(gold<1||w->actual_gold_cells!=gold||!cycle_box(w->strip_box)||!cycle_box(w->merchant_box)
        ||!cycle_score(w->merchant_score,.94)||!cycle_score(w->merchant_coverage,.95))return 0;
    if(!((cycle_score(w->sign_iou[0],.94)&&cycle_score(w->sign_coverage[0],.95))
        ||(cycle_score(w->sign_iou[1],.94)&&cycle_score(w->sign_coverage[1],.95))))return 0;
    row=&result->rows[result->selected_row];
    if(row->left<54||row->left>770||row->sy<0||row->sy>325
        ||row->left!=w->row[0]||row->sy!=w->row[1]||w->strip_box[0]!=row->left-54
        ||w->strip_box[1]!=row->sy+24||w->strip_box[2]!=180
        ||w->strip_box[3]!=((w->policy_version==2||w->ignored_containers>0)?67:65))return 0;
    for(i=0;i<2;++i){
        const NG2RingEndcap *end=&w->endcaps[i];const int32_t *board=w->board_boxes[i];
        int width=board[2],height=board[3];
        if(!cycle_box(w->board_boxes[i])||w->board_counts[i]<150
            ||w->board_boxes[i][2]<18||w->board_boxes[i][2]>48
            ||w->board_boxes[i][3]<16||w->board_boxes[i][3]>40
            ||!cycle_box(end->box)||end->box[0]!=row->left+(i?96:-48)
            ||end->box[1]!=row->sy+36||end->box[2]!=25||end->box[3]!=25||end->count!=625
            ||end->black_count<0||end->black_count>62||end->bright_count<0||end->bright_count>=24
            ||end->price_ink_count<0||end->price_ink_count>=18
            ||end->floor_full!=1||end->floor_upper!=1||end->floor_lower!=1||!cycle_endcap_floor(end))return 0;
        if(w->board_counts[i]>width*height||abs(board[0]+width/2-row->left-72*i)>2
            ||abs(board[1]+height/2-row->sy)>2||w->board_exterior_count[i])return 0;
        for(j=0;j<4;++j){
            int edge=w->board_edge_counts[i][j],corner=w->board_corner_counts[i][j];
            if(w->board_mode==1){if(edge||corner)return 0;}
            else{
                int length=j<2?width:height;
                if(edge<0||edge>length||4*edge<3*length||corner<1||corner>4)return 0;
            }
        }
    }
    if(abs((w->board_boxes[1][0]+w->board_boxes[1][2]/2)
        -(w->board_boxes[0][0]+w->board_boxes[0][2]/2)-72)>2
        ||abs((w->board_boxes[1][1]+w->board_boxes[1][3]/2)
        -(w->board_boxes[0][1]+w->board_boxes[0][3]/2))>2)return 0;
    for(i=0;i<result->row_count;++i)for(j=0;j<3;++j)
        if(!cycle_no_candidate(&result->rows[i].slots[j]))return 0;
    for(i=0;i<result->partial_count;++i)if(!cycle_no_candidate(&result->partial[i]))return 0;
    if(w->policy_version==2)return cycle_binary_witness(result,row);
    for(i=0;i<3;++i){
        const NG2RingSlot *slot=&row->slots[i];const int32_t *icon;int price_bottom=row->sy+89;
        if(slot->slot!=i||slot->cx!=row->left+36*i||slot->sy!=row->sy||slot->non_target_conflict
            ||!cycle_box(w->item_boxes[i])||!cycle_box(w->price_boxes[i]))return 0;
        if(slot->kind==1&&slot->outcome==NG2_RING_NON_TARGET&&slot->non_target_id>0&&slot->non_target_id<=8
            &&!slot->ignored_container_id&&cycle_score(slot->non_target_icon_score,.94)
            &&cycle_score(slot->non_target_name_iou,.94)&&cycle_score(slot->non_target_name_coverage,.95)
            &&cycle_box(slot->non_target_name_box)&&cycle_box(slot->non_target_icon_box)
            &&!memcmp(w->name_boxes[i],slot->non_target_name_box,sizeof(w->name_boxes[i]))){
            ++named;icon=slot->non_target_icon_box;
            for(j=0;j<i;++j)if(result->rows[result->selected_row].slots[j].kind==1
                &&!memcmp(w->name_boxes[i],w->name_boxes[j],sizeof(w->name_boxes[i])))return 0;
        }else if(slot->kind==2&&slot->outcome==NG2_RING_IGNORED_CONTAINER&&!slot->non_target_id
            &&(slot->ignored_container_id==9||slot->ignored_container_id==10)&&cycle_box(slot->ignored_icon_box)
            &&cycle_score(slot->ignored_icon_score,.94)&&cycle_score(slot->ignored_gold_iou,.94)
            &&cycle_score(slot->ignored_gold_coverage,.95)&&cycle_score(slot->ignored_dark_iou,.94)
            &&cycle_score(slot->ignored_dark_coverage,.95)){
            ++ignored;icon=slot->ignored_icon_box;price_bottom=row->sy+90;
        }else return 0;
        if(memcmp(w->item_boxes[i],icon,sizeof(w->item_boxes[i])))return 0;
        /* The 35x42 presence window is not a full-template bound: the
         * independently matched bank sprite includes its dark padding. */
        if(icon[2]>36||icon[3]>36||icon[0]<slot->cx-icon[2]/2-8||icon[0]>slot->cx-icon[2]/2+8
            ||icon[1]<slot->sy+24||icon[1]>slot->sy+57||!cycle_contains(w->strip_box,icon)
            ||w->price_boxes[i][0]<slot->cx-11
            ||w->price_boxes[i][0]+w->price_boxes[i][2]>slot->cx+12
            ||w->price_boxes[i][1]<slot->sy+69||w->price_boxes[i][1]+w->price_boxes[i][3]>price_bottom)return 0;
        for(j=0;j<i;++j)if(cycle_overlap(w->item_boxes[i],w->item_boxes[j])
            ||!memcmp(w->price_boxes[i],w->price_boxes[j],sizeof(w->price_boxes[i])))return 0;
    }
    return w->non_target_items==named&&w->ignored_containers==ignored&&named+ignored==3;
}
static void cycle_scene(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix){
    p->scene=*scene;p->have_scene=1;p->need_fresh_cleanup=0;p->last_observed_prefix=prefix;
    p->s.paused=scene->state==NG2_PAUSE;p->s.last_capture_id=id;
    p->s.last_capture_start_ns=start;p->s.last_capture_end_ns=end;++p->s.accepted_frames;
}
static int cycle_exact_item_protection(const NG2Scene *scene);
static int upper_side_variant(const NG2Scene *scene,int direction);
static int cycle_partial_choice(const NG2Controller *p,const NG2Scene *scene,NG2Decision *out){
    int i,d,clear=1;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_PARTIAL||!actual_gold(scene)
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||!choose_step(p,scene,out))return 0;
    d=out->direction;
    if(d<1||d>4||out->obstacle!=NG2_TILE_FLOOR||tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<5;++i)
        if(protected_route_cell(scene,scene,dx[i],dy[i])
            ||protected_route_cell(scene,scene,dx[d]+dx[i],dy[d]+dy[i]))clear=0;
    if(clear)return 1;
    /* The canonical protection already includes the ITEM's cardinal halo.
     * After this same gate's actual opening, actual origin/destination
     * FLOORs need no second dilation. All other route guards stay intact. */
    return last_ack_opened_gate(p,d)&&out->reason==5
        &&out->target_x==dx[d]&&out->target_y==dy[d]&&cycle_exact_item_protection(scene)
        &&!protected_at(scene,0,0)&&!protected_at(scene,dx[d],dy[d]);
}
/* Bounding extrema of the existing icon/price/partial-name search union,
 * including +/-18px ITEM quantization. No slot anchor or absence is inferred. */
static void cycle_framing_bounds(int x,int y,int *left,int *right,int *bottom){
    int cx=448+36*x,cy=207+36*y;
    if(cx-78<*left)*left=cx-78;
    if(cx+78>*right)*right=cx+78;
    if(cy+59>*bottom)*bottom=cy+59;
}
static int cycle_framing_scene(const NG2Scene *scene){
    int i,d,top=0,left=896,right=0,bottom=0;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_PARTIAL
        ||scene->gold_state!=NG2_GOLD_CANDIDATE||!actual_gold(scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5;
        if(scene->tiles[i]==NG2_TILE_ITEM){
            if(!scene->protected_cells[i]||y> -4)return 0;
            if(y== -5)top=1;
            cycle_framing_bounds(x,y,&left,&right,&bottom);
        }
        if(scene->protected_cells[i]){
            if(y> -3)return 0;
            /* A protected edge cell may originate from an ITEM outside the
             * finite array. Include self and all four possible origins,
             * without adding any hypothetical ITEM to the observed Scene.
             * The self bound also contains the protected36x36 rectangle. */
            for(d=0;d<5;++d)cycle_framing_bounds(x+dx[d],y+dy[d],&left,&right,&bottom);
        }
    }
    /* Only old observable pixels are preserved. In this central/top domain,
     * the sole possible destination HUD is pause[429,0,465,45); its UP
     * preimage inside the old viewport was already in that same old HUD.
     * Offscreen/old-HUD potential pixels remain unknown, never complete. */
    return top&&left>=143&&right<=663&&bottom>0&&bottom+36<=315;
}
static int cycle_exact_item_protection(const NG2Scene *scene);
/* A separately observed entry corridor can expose a row-4-only projection.
 * Every rail cell and both steps are positive evidence. Old visible pixels
 * are preserved under UP; offscreen and old pause-HUD pixels stay unknown. */
static int cycle_corridor_scene(const NG2Scene *scene){
    int i,side,rail=0,left=896,right=0,bottom=0;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_PARTIAL
        ||scene->gold_state!=NG2_GOLD_CANDIDATE||!actual_gold(scene)
        ||!cycle_exact_item_protection(scene))return 0;
    for(i=0;i<3;++i)if(tile(scene,0,-i)!=NG2_TILE_FLOOR||protected_at(scene,0,-i))return 0;
    for(side=-1;side<=1;side+=2)
        if(tile(scene,side,-3)==NG2_TILE_GOLD&&tile(scene,side,-2)==NG2_TILE_GOLD
            &&tile(scene,side,-1)==NG2_TILE_GOLD&&tile(scene,-side,-1)==NG2_TILE_GOLD)rail=1;
    if(!rail)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(scene->tiles[i]==NG2_TILE_ITEM){
        int x=i%23-11,y=i/23-5;
        if(y> -4)return 0;
        cycle_framing_bounds(x,y,&left,&right,&bottom);
    }
    return left>=143&&right<=663&&bottom>0&&bottom+36<=315;
}
/* TEST140: a shop row offset to one side may put its conservative ITEM
 * projection past the old x143..663 sufficient bound. That bound is not
 * needed by T((E&V)\H) <= V\H for an UP step: every top/side HUD preimage
 * inside the old viewport is already HUD, and the lower HUD preimages start
 * at y279, excluded by bottom+36<=315. Only an exactly ITEM-explained mask
 * may use this; an unexplained fringe keeps the old bounds. */
static int cycle_exact_framing_scene140(const NG2Scene *scene){
    int i,d,items=0,left=896,right=0,bottom=0;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_PARTIAL
        ||scene->gold_state!=NG2_GOLD_CANDIDATE||!actual_gold(scene)
        ||!cycle_exact_item_protection(scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5;
        if(scene->tiles[i]==NG2_TILE_ITEM){
            if(!scene->protected_cells[i]||y> -4)return 0;
            ++items;
            cycle_framing_bounds(x,y,&left,&right,&bottom);
        }
        if(scene->protected_cells[i]){
            if(y> -3)return 0;
            for(d=0;d<5;++d)cycle_framing_bounds(x+dx[d],y+dy[d],&left,&right,&bottom);
        }
    }
    /* TEST144: the two top rows are the clipped zone (the screen edge and
     * the pause HUD above y45 cut the row's picture at sy+24). An exactly
     * explained row whose every ITEM stands there is the witness, with or
     * without a copy in the very top row (received 28b37d05, capture 124).
     * cycle_framing_scene keeps its top-copy meaning for its other callers. */
    return items&&bottom>0&&bottom+36<=315;
}
static int cycle_framing_scene_proof(const NG2Scene *scene){
    return cycle_framing_scene(scene)||cycle_corridor_scene(scene)||cycle_exact_framing_scene140(scene);
}
static int cycle_framing_admit(const NG2Controller *p,const NG2RingResult *result){
    const NG2Decision *choice=&p->cycle_choice;
    return p->cycle.partial&&!p->cycle.full_seen&&!p->cycle.candidate_latched
        &&!p->cycle_restart_unproved&&!p->cycle_pause_attempted&&!p->cycle_storage_error
        &&!p->s.input_state&&p->s.lead_confirmed&&level_moves(p)>0
        &&p->s.last_completed_id==p->cycle.prefix&&p->last_observed_prefix==p->cycle.prefix
        &&p->cycle_choice_valid&&choice->direction==NG2_UP&&choice->reason==5
        &&!choice->target_x&&choice->target_y== -1&&choice->obstacle==NG2_TILE_FLOOR
        &&last_ack_opened_gate(p,NG2_UP)&&cycle_framing_scene_proof(&p->cycle_anchor)
        &&result->outcome==NG2_RING_UNKNOWN&&result->coverage==NG2_RING_COVERAGE_INCOMPLETE
        &&!result->row_count&&!result->partial_count&&!result->partial_safe_no_positive
        &&result->selected_row== -1&&result->selected_partial== -1;
}
/* A current PARTIAL source owns only the old unused one-view allowance.
 * Its normal Scene is never enlarged with the old potential projection. */
static int cycle_current_partial_local(const NG2Controller *p,const NG2Scene *scene){
    int i,k;
    if(!p->cycle_current_partial||!cycle_corridor_scene(scene)
        ||!cycle_exact_item_protection(scene))return 0;
    for(i=0;i<5;++i)for(k=0;k<2;++k){
        int x=dx[i],y=dy[i]-k,index=tile_index(x,y);
        if(index<0||((scene->protected_cells[index]||p->cycle_current_potential[index])
            &&tile(scene,x,y)!=NG2_TILE_GOLD))return 0;
    }
    return 1;
}
static int cycle_current_partial_top_relation(const NG2Controller *p,const NG2Scene *scene);
/* TEST155: the frame the goods are bound on stands for the frame that
 * resolved the step before it. The bind waits for a frame that has not moved
 * since the one before, so it can be a later frame than the step's own. The
 * step is still the bound prefix (no input since), so the player stands
 * where the step's frame showed. One rule for every check that ties a step
 * to the bound frame. Without the still-frame rule (host tests of earlier
 * rules) the bound frame is the step's own frame. */
static int step_frame155(const NG2ControllerEvent *e,uint64_t prefix,uint64_t bound){
    return e->observed_capture_id&&e->command.id==prefix
        &&(TEST155_STILL_FRAME?e->observed_capture_id<=bound:e->observed_capture_id==bound);
}
/* The entry step through a side door, in the two forms the upper door
 * already takes (cycle_cache_up_history kinds 2 and 1).
 * Credited: the ACKed step is confirmed as one real cell in its direction.
 * Uncredited: its FULL view closed without displacement proof, and the last
 * input sent before it was the actual opening in the same direction. A
 * reservation that was never begun is not an input and does not stand
 * between them (TEST142 7a83a903: revoked by a remote change of the screen).
 * Where the player stands is still proved by the caller from the current
 * view alone (the door bracket and the exact goods protection). */
static int cycle_full_history(const NG2Controller *p,int *direction){
    const NG2ControllerEvent *latest,*opened;int d,i;
    if(p->event_count<1||!p->s.door_changes||!p->s.lead_confirmed||level_moves(p)<=0)return 0;
    latest=&p->events[p->event_count-1];d=latest->command.direction;
    if(latest->command.id!=p->s.last_completed_id||latest->outcome!=2||!latest->begin_ns||!latest->end_ns
        ||!latest->observed_capture_id||latest->command.kind!=NG2_ACTION_MOVE
        ||(d!=NG2_LEFT&&d!=NG2_RIGHT)
        ||latest->end_ns>p->cycle.capture_start_ns||!step_frame155(latest,p->cycle.prefix,p->cycle.capture_id))return 0;
    if(latest->motion==NG2_MOVED&&latest->dx==dx[d]&&!latest->dy){*direction=d;return 1;}
    if(latest->motion!=NG2_MOTION_UNKNOWN||latest->dx||latest->dy)return 0;
    for(i=p->event_count-2;i>=0&&p->events[i].outcome==3&&!p->events[i].begin_ns;--i){}
    if(i<0)return 0;
    opened=&p->events[i];
    if(opened->command.id>=latest->command.id||opened->outcome!=2||!opened->begin_ns||!opened->end_ns
        ||opened->command.kind!=NG2_ACTION_MOVE||opened->command.direction!=d
        ||opened->motion!=NG2_DOOR_OPENED||opened->dx||opened->dy||!opened->observed_capture_id
        ||opened->end_ns>latest->begin_ns||opened->observed_capture_id>latest->command.source_capture_id)return 0;
    *direction=d;return 1;
}
/* A complete-looking offer row can already appear in the opening response.
 * That response is positive opening evidence, not an ACK of an unobserved
 * entry step. It admits the same one-use observation only from its own
 * current prefix/source; the later independent zero still owns the ticket. */
static int cycle_full_opening_history(const NG2Controller *p,int *direction){
    const NG2ControllerEvent *opened;
    if(!p->event_count||!p->s.door_changes||!p->s.lead_confirmed||level_moves(p)<=0)return 0;
    opened=&p->events[p->event_count-1];
    if(opened->command.id!=p->s.last_completed_id||opened->outcome!=2
        ||!opened->begin_ns||!opened->end_ns||opened->motion!=NG2_DOOR_OPENED
        ||opened->dx||opened->dy||opened->command.kind!=NG2_ACTION_MOVE
        ||(opened->command.direction!=NG2_LEFT&&opened->command.direction!=NG2_RIGHT)
        ||opened->end_ns>p->cycle.capture_start_ns
        ||!step_frame155(opened,p->cycle.prefix,p->cycle.capture_id))return 0;
    *direction=opened->command.direction;return 1;
}
/* Perception's ITEM projection is self plus the four cardinal cells. Full
 * observational movement requires the exact mask, including cells that do
 * not intersect the movement footprint. Missing masks cannot bypass the
 * older buffer proof by making its neighborhood appear empty. */
static int cycle_exact_item_protection(const NG2Scene *scene){
    int i,k,items=0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,expected=0;
        items+=scene->tiles[i]==NG2_TILE_ITEM;
        for(k=0;k<5;++k)expected|=tile(scene,x+dx[k],y+dy[k])==NG2_TILE_ITEM;
        if(scene->protected_cells[i]!=expected)return 0;
    }
    return items>0;
}
static int cycle_full_up_local(const NG2Scene *scene){
    int i,n=0,left=12,right=-12,row=0;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE||!actual_gold(scene)
        ||!cycle_exact_item_protection(scene)||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(scene,0,-1)!=NG2_TILE_FLOOR||protected_at(scene,0,0)||protected_at(scene,0,-1)
        ||tile(scene,-1,0)!=NG2_TILE_GOLD||tile(scene,1,0)!=NG2_TILE_GOLD)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(scene->tiles[i]==NG2_TILE_ITEM){
        int x=i%23-11,y=i/23-5;
        if(n&&row!=y)return 0;
        row=y;++n;if(x<left)left=x;if(x>right)right=x;
    }
    return n==3&&right-left==2&&row== -3
        &&tile(scene,left-1,row)==NG2_TILE_FLOOR&&tile(scene,right+1,row)==NG2_TILE_FLOOR;
}
/* Called from the initial FULL bind while command/before still belong to the
 * old MOVE. PAUSE reservation later overwrites both, so admission never reads
 * that replacement as old movement identity. */
static void cycle_cache_up_history(NG2Controller *p,const NG2Scene *scene,uint64_t id,
                                   uint64_t start,uint64_t prefix){
    const NG2ControllerEvent *latest=event(p),*opened;NG2Motion proof={0};int kind=0;
    p->cycle_up_history=0;
    if(!latest||!cycle_full_up_local(scene)||p->cycle_retry_only||p->cycle_full_spent
        ||p->entry.active||p->lower.active||p->upper.active||p->s.input_state
        ||!p->s.door_changes||!p->s.lead_confirmed||level_moves(p)<=0
        ||p->s.last_completed_id!=prefix||p->last_observed_prefix!=prefix
        ||p->command.id!=prefix||p->command.kind!=NG2_ACTION_MOVE||p->command.direction!=NG2_UP
        ||latest->command.id!=prefix||latest->outcome!=2||!latest->begin_ns||!latest->end_ns
        ||latest->end_ns>start||!latest->observed_capture_id||latest->observed_capture_id>id
        ||p->motion_wait.command_id!=prefix
        ||p->motion_wait.source_capture_id!=latest->command.source_capture_id)return;
    if(!view_motion(p,&p->before,scene,NG2_UP,&proof))return;
    if(latest->motion==NG2_MOVED&&!latest->dx&&latest->dy== -1
        &&proof.kind==NG2_MOVED&&!proof.dx&&proof.dy== -1)kind=2;
    if(latest->motion==NG2_MOTION_UNKNOWN&&!latest->dx&&!latest->dy
        &&step_frame155(latest,prefix,id)&&proof.kind==NG2_MOTION_UNKNOWN&&!proof.dx&&!proof.dy
        &&p->event_count>=2){
        opened=&p->events[p->event_count-2];
        if(opened->command.id<latest->command.id&&opened->command.kind==NG2_ACTION_MOVE
            &&opened->command.direction==NG2_UP&&opened->outcome==2&&opened->begin_ns&&opened->end_ns
            &&opened->motion==NG2_DOOR_OPENED&&!opened->dx&&!opened->dy&&opened->observed_capture_id
            &&opened->end_ns<=latest->begin_ns&&opened->observed_capture_id<=latest->command.source_capture_id)kind=1;
    }
    if(!kind)return;
    p->cycle_up_history=kind;p->cycle_up_capture=id;p->cycle_up_job=p->cycle.job_id;
    p->cycle_up_level=p->cycle.level_id;p->cycle_up_command=latest->command;p->cycle_up_before=p->before;
    p->cycle_up_period=p->command_period;
}
static int cycle_full_local(const NG2Scene *scene,int d){
    int i,k,items=0;
    if(scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE||!actual_gold(scene)
        ||(d!=NG2_LEFT&&d!=NG2_RIGHT)||tile(scene,0,-1)!=NG2_TILE_GOLD
        ||tile(scene,0,1)!=NG2_TILE_GOLD||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(scene,dx[d],0)!=NG2_TILE_FLOOR)return 0;
    for(k=0;k<5;++k)
        if(protected_at(scene,dx[k],dy[k])||protected_at(scene,dx[d]+dx[k],dy[k]))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,explained=0;
        if(scene->tiles[i]==NG2_TILE_ITEM){
            ++items;if(!scene->protected_cells[i])return 0;
        }
        if(scene->protected_cells[i]){
            for(k=0;k<5;++k)explained|=tile(scene,x+dx[k],y+dy[k])==NG2_TILE_ITEM;
            if(!explained)return 0;
        }
    }
    return items>0;
}
/* Separate local observation proof: the actual origin/destination are both
 * observed unprotected FLOOR. An extra dilation of the already exact goods
 * projection is not a collision footprint. General route guards are intact. */
static int cycle_full_footprint(const NG2Scene *scene,int d){
    return scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE&&actual_gold(scene)
        &&(d==NG2_LEFT||d==NG2_RIGHT)&&tile(scene,0,-1)==NG2_TILE_GOLD
        &&tile(scene,0,1)==NG2_TILE_GOLD&&tile(scene,0,0)==NG2_TILE_FLOOR
        &&tile(scene,dx[d],0)==NG2_TILE_FLOOR&&!protected_at(scene,0,0)
        &&!protected_at(scene,dx[d],0);
}
/* Before entering, the known GOLD bracket surrounds the next FLOOR rather
 * than the player's origin. Neither unknown floor nor merchandise protection
 * is replaced by this geometry witness. */
static int cycle_full_opening_footprint(const NG2Scene *scene,int d){
    return scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE&&actual_gold(scene)
        &&(d==NG2_LEFT||d==NG2_RIGHT)&&tile(scene,dx[d],-1)==NG2_TILE_GOLD
        &&tile(scene,dx[d],1)==NG2_TILE_GOLD&&tile(scene,0,0)==NG2_TILE_FLOOR
        &&tile(scene,dx[d],0)==NG2_TILE_FLOOR&&!protected_at(scene,0,0)
        &&!protected_at(scene,dx[d],0);
}
static int cycle_full_local_proof(const NG2Scene *scene,int d){
    int old=cycle_full_local(scene,d);
    if(d==NG2_UP)return cycle_full_up_local(scene);
    return cycle_exact_item_protection(scene)
        &&(old||cycle_full_footprint(scene,d)||cycle_full_opening_footprint(scene,d));
}
static int cycle_full_roi(int left,int top,int right,int bottom,int d){
    int shift=-36*dx[d];
    /* Central viewport contains no HUD below y45. Preserve every potential
     * old pixel; this bound never turns an unseen cap into observed floor. */
    return left>=143&&right<=663&&top>=45&&bottom<=315&&left<right&&top<bottom
        &&left+shift>=143&&right+shift<=663;
}
static int cycle_full_slot(const NG2RingSlot *slot,int d){
    return cycle_binary_no_positive(slot)&&slot->cx>=0&&slot->cx<896&&slot->sy>=0&&slot->sy<414
        &&cycle_full_roi(slot->cx-60,slot->sy-32,slot->cx+60,slot->sy+115,d);
}
/* Only a direct opening may retain an already clipped outer name margin.
 * The full observed icon core must be central, and every currently visible
 * potential pixel must remain there after the horizontal observation step.
 * The clipped margin remains UNKNOWN; this grants no negative certificate. */
static int cycle_full_opening_edge_slot(const NG2RingSlot *slot,int d){
    int left,right,visible_left,visible_right,shift;
    if(!cycle_binary_no_positive(slot)||slot->cx<0||slot->cx>=896||slot->sy<0||slot->sy>=414
        ||slot->sy-32<45||slot->sy+115>315||slot->cx-18<143||slot->cx+18>663
        ||slot->sy+24<45||slot->sy+66>315)return 0;
    left=slot->cx-60;right=slot->cx+60;
    if(d==NG2_LEFT){
        if(left>=143||right>663)return 0;
        visible_left=143;visible_right=right;shift=36;
    }else if(d==NG2_RIGHT){
        if(right<=663||left<143)return 0;
        visible_left=left;visible_right=663;shift=-36;
    }else return 0;
    return visible_left<visible_right&&visible_left+shift>=143&&visible_right+shift<=663;
}
static int cycle_full_up_roi(int left,int top,int right,int bottom){
    return left>=143&&right<=663&&top>=9&&bottom+36<=315&&left<right&&top<bottom;
}
static int cycle_full_up_slot(const NG2RingSlot *slot){
    return cycle_binary_no_positive(slot)&&slot->icon_upper_bound<.80
        &&cycle_full_up_roi(slot->cx-60,slot->sy-32,slot->cx+60,slot->sy+115);
}
static int cycle_full_up_admit(const NG2Controller *p,const NG2RingResult *result,NG2Decision *choice){
    const NG2RingRow *row;NG2Motion owned={0};int x,y,i,k,hud=0;
    if(!p->cycle_up_history||p->cycle_up_capture!=p->cycle.capture_id
        ||p->cycle_up_job!=p->cycle.job_id||p->cycle_up_level!=p->cycle.level_id
        ||p->cycle_up_command.id!=p->cycle.prefix||p->cycle_retry_only
        ||(p->cycle_retry_blocked&5)
        ||p->cycle_full_spent||p->cycle_full_framing||p->cycle.partial||!p->cycle.full_seen
        ||p->entry.active||p->lower.active||p->upper.active||p->cycle.candidate_latched
        ||p->cycle_restart_unproved||p->cycle_pause_attempted||p->cycle_storage_error
        ||p->s.input_state||p->finish_requested||p->s.terminal
        ||p->cycle.prefix!=p->s.last_completed_id||p->last_observed_prefix!=p->cycle.prefix
        ||!cycle_full_up_local(&p->cycle_anchor)||result->outcome!=NG2_RING_UNKNOWN
        ||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE||result->row_count!=1
        ||result->partial_safe_no_positive)return 0;
    if(!view_motion(p,&p->cycle_up_before,&p->cycle_anchor,NG2_UP,&owned)
        ||owned.dx||owned.dy!=(p->cycle_up_history==2? -1:0)
        ||owned.kind!=(p->cycle_up_history==2?NG2_MOVED:NG2_MOTION_UNKNOWN))return 0;
    row=&result->rows[0];
    if(!cycle_structural_cell(row->left,448,&x)||!cycle_structural_cell(row->sy+48,207,&y)
        ||y!= -3||!cycle_full_up_roi(row->left-112,row->sy-20,row->left+184,row->sy+52))return 0;
    for(k=0;k<3;++k)
        if(tile(&p->cycle_anchor,x+k,y)!=NG2_TILE_ITEM||row->slots[k].cx!=row->left+36*k
            ||row->slots[k].sy!=row->sy||!cycle_full_up_slot(&row->slots[k]))return 0;
    for(k=0;k<2;++k){
        int left=row->left+72*k-18,right=left+36,top=row->sy-20,bottom=top+40;
        if(left<465&&429<right&&top<45&&0<bottom)hud=1;
    }
    if(!hud)return 0;
    for(k=0;k<result->partial_count;++k)if(!cycle_full_up_slot(&result->partial[k]))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(p->cycle_anchor.tiles[i]==NG2_TILE_ITEM){
        int cx=448+36*(i%23-11),cy=207+36*(i/23-5);
        if(!cycle_full_up_roi(cx-78,cy-86,cx+78,cy+61))return 0;
    }
    memset(choice,0,sizeof(*choice));choice->direction=NG2_UP;choice->reason=5;
    choice->target_y= -1;choice->obstacle=NG2_TILE_FLOOR;return 1;
}
/* Current-only geometry repeats the unchanged FULL UP preservation domain.
 * No old command/cache identity is restamped into this independent proof. */
static int cycle_current_up_layout(const NG2Scene *scene,const NG2RingResult *result){
    const NG2RingRow *row;int x,y,i,k,hud=0;
    if(!cycle_full_up_local(scene)||result->status!=NG2_RING_OK
        ||result->outcome!=NG2_RING_UNKNOWN||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||result->row_count!=1||result->partial_safe_no_positive)return 0;
    row=&result->rows[0];
    if(!cycle_structural_cell(row->left,448,&x)||!cycle_structural_cell(row->sy+48,207,&y)
        ||y!= -3||!cycle_full_up_roi(row->left-112,row->sy-20,row->left+184,row->sy+52))return 0;
    for(k=0;k<3;++k)
        if(tile(scene,x+k,y)!=NG2_TILE_ITEM||row->slots[k].cx!=row->left+36*k
            ||row->slots[k].sy!=row->sy||!cycle_full_up_slot(&row->slots[k]))return 0;
    for(k=0;k<2;++k){
        int left=row->left+72*k-18,right=left+36,top=row->sy-20,bottom=top+40;
        if(left<465&&429<right&&top<45&&0<bottom)hud=1;
    }
    if(!hud)return 0;
    for(k=0;k<result->partial_count;++k)if(!cycle_full_up_slot(&result->partial[k]))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(scene->tiles[i]==NG2_TILE_ITEM){
        int cx=448+36*(i%23-11),cy=207+36*(i/23-5);
        if(!cycle_full_up_roi(cx-78,cy-86,cx+78,cy+61))return 0;
    }
    return 1;
}
/* TEST172 (FR-172-HANDOVER-EDGE; TEST171 bb2cc578): the shape of what was
 * read, for the step taken with the row in full view.  Every row and every
 * single good stays inside the central viewport after the step; only a
 * direct opening may keep a single good whose outer margin is already cut by
 * the edge (TEST109).  The grant and its hand-over to a second reading
 * (TEST124) ask this one test, so the handed-over step keeps the conditions
 * it was granted under. */
static int cycle_full_result_fits(const NG2RingResult *result,int d,int direct){
    int r,k;
    for(r=0;r<result->row_count;++r){
        const NG2RingRow *row=&result->rows[r];
        /* binary_word_veto also scans the whole row's wider name union. */
        if(row->left<112||row->left>712||row->sy<20||row->sy>299
            ||!cycle_full_roi(row->left-112,row->sy-20,row->left+184,row->sy+52,d))return 0;
        for(k=0;k<3;++k)
            if(row->slots[k].cx!=row->left+36*k||row->slots[k].sy!=row->sy
                ||!cycle_full_slot(&row->slots[k],d))return 0;
    }
    for(k=0;k<result->partial_count;++k)
        if(!cycle_full_slot(&result->partial[k],d)
            &&(!direct||!cycle_full_opening_edge_slot(&result->partial[k],d)))return 0;
    return 1;
}
/* 0: no step; 1: the step after an entry (or the step up); 2: the step at a
 * direct opening.  Callers that only ask whether a step is granted read it
 * as a truth value. */
static int cycle_full_admit(const NG2Controller *p,const NG2RingResult *result,NG2Decision *choice){
    int d,k,direct=0;
    if(cycle_full_up_admit(p,result,choice))return 1;
    if(!cycle_full_history(p,&d)){
        if(!cycle_full_opening_history(p,&d))return 0;
        direct=1;
    }
    if(p->cycle_full_spent||p->cycle_full_framing||p->cycle.partial||!p->cycle.full_seen
        ||p->cycle.candidate_latched||p->cycle_restart_unproved||p->cycle_pause_attempted||p->cycle_storage_error
        ||p->s.input_state||p->finish_requested||p->s.terminal||!p->cycle.capture_id
        ||p->cycle.prefix!=p->s.last_completed_id||p->last_observed_prefix!=p->cycle.prefix
        ||!cycle_full_local_proof(&p->cycle_anchor,d)
        ||(direct?!cycle_full_opening_footprint(&p->cycle_anchor,d):
            !(cycle_full_local(&p->cycle_anchor,d)||cycle_full_footprint(&p->cycle_anchor,d)))
        ||result->outcome!=NG2_RING_UNKNOWN||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||result->row_count<1||result->partial_safe_no_positive
        ||!cycle_full_result_fits(result,d,direct))return 0;
    /* The step is taken to see the goods better: no offer lies behind the
     * player. With the goods behind (the door cell on the way out) a lit
     * floor ahead is not a reason to walk on. An offer in the player's own
     * column is not behind (the view before the door, TEST108). */
    for(k=0;k<NG2_TILE_COUNT;++k)if(p->cycle_anchor.tiles[k]==NG2_TILE_ITEM){
        int cx=448+36*(k%23-11),cy=207+36*(k/23-5);
        if((k%23-11)*dx[d]<0||!cycle_full_roi(cx-78,cy-86,cx+78,cy+61,d))return 0;
    }
    memset(choice,0,sizeof(*choice));choice->direction=d;choice->reason=5;
    choice->target_x=dx[d];choice->target_y=0;choice->obstacle=NG2_TILE_FLOOR;
    return direct?2:1;
}
static int same_view149(const NG2Controller *p,const NG2Scene *a,const NG2Scene *b,int d,int still){
    return still?still_view_tiles(p,a,b,d)
        :!memcmp(a->tiles,b->tiles,NG2_TILE_COUNT)&&!memcmp(a->protected_cells,b->protected_cells,NG2_TILE_COUNT);
}
static int cycle_full_static_view(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion,int still){
    if(p->cycle_current_partial==2&&p->transferred_view124.stage>=2)
        return cycle_transferred_static124(p,scene,motion,still);
    const NG2Scene *a=p->cycle_full_source_valid?&p->cycle_full_source:&p->cycle_anchor;
    int local=p->cycle_current_partial&&p->cycle_current_active?
        (p->cycle_full_choice.direction==NG2_UP&&cycle_current_partial_local(p,scene)):
        cycle_full_local_proof(scene,p->cycle_full_choice.direction);
    if(!local
        ||(!same_view149(p,a,scene,p->cycle_full_choice.direction,still)
            &&!cycle_current_partial_top_relation(p,scene)))return NG2_REVALIDATE_PROTECTED;
    if(!view_motion(p,a,scene,p->cycle_full_choice.direction,motion)
        ||motion->kind!=NG2_BLOCKED||motion->dx||motion->dy)return NG2_REVALIDATE_MOTION;
    return NG2_REVALIDATE_NONE;
}
static int cycle_full_static(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    return cycle_full_static_view(p,scene,motion,0);
}
/* An unreserved observation may wait for the same classified view to become
 * directly stationary again. This is not a replacement anchor or a motion
 * proof: only cycle_full_static_view (exact, or the TEST149 still view where
 * a refusal would stop the run) can count a proof toward a ticket. */
static int cycle_full_waitable(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    const NG2Scene *a=p->cycle_full_source_valid?&p->cycle_full_source:&p->cycle_anchor;
    int i;
    if((p->cycle_full_framing!=1&&p->cycle_full_framing!=2)||!p->cycle_full_spent
        ||p->s.input_state||p->cycle.pending||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE
        ||p->cycle.partial||!p->cycle.full_seen||p->cycle.candidate_latched
        ||p->cycle_restart_unproved||p->cycle_pause_attempted||p->cycle_storage_error
        ||p->finish_requested||p->s.terminal||p->beat_failed
        ||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||p->s.last_completed_id!=p->cycle.prefix||p->last_observed_prefix!=p->cycle.prefix
        ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_VISIBLE
        ||scene->gold_state!=a->gold_state||!actual_gold(scene)
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||!cycle_exact_item_protection(scene))return 0;
    /* The material test in cycle_full_static may return before Motion runs.
     * Even a no-input wait therefore checks the immutable source directly. */
    if(!view_motion(p,a,scene,p->cycle_full_choice.direction,motion)
        ||(motion->kind!=NG2_MOTION_UNKNOWN&&motion->kind!=NG2_BLOCKED)
        ||motion->dx||motion->dy)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i];
        if(a->protected_cells[i]!=scene->protected_cells[i])return 0;
        if(old==latest)continue;
        if(a->protected_cells[i]||scene->protected_cells[i]
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE&&latest!=NG2_TILE_DIRT))return 0;
    }
    return 1;
}
/* This direct relation admits data only. Every local movement cell, wall,
 * ITEM and projected protection is still owned by the original FULL source.
 * Two later zero comparisons cannot bridge an unknown original comparison. */
static int cycle_full_data_relation(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    const NG2Scene *a=&p->cycle_full_source;int i,d=p->cycle_full_choice.direction;
    if(!p->cycle_full_source_valid||!p->cycle_full_spent
        ||p->cycle_full_framing>=3||p->s.input_state||p->cycle.candidate_latched
        ||p->cycle_restart_unproved||p->cycle_pause_attempted||p->cycle_storage_error
        ||p->finish_requested||p->s.terminal||p->beat_failed
        ||p->cycle.partial||!p->cycle.full_seen
        ||p->cycle.prefix!=p->cycle_full_source_prefix
        ||p->s.last_completed_id!=p->cycle.prefix||p->last_observed_prefix!=p->cycle.prefix
        ||scene->gold_state!=a->gold_state||!cycle_full_local_proof(scene,d))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(a->protected_cells[i]!=scene->protected_cells[i])return 0;
        if(old==latest)continue;
        if(a->protected_cells[i]||scene->protected_cells[i]
            ||(abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1)
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE&&latest!=NG2_TILE_DIRT))return 0;
    }
    return view_motion(p,a,scene,d,motion)&&motion->kind==NG2_BLOCKED&&!motion->dx&&!motion->dy;
}
/* An early FULL owns pixels only while this already-issued observation MOVE
 * awaits its original visual proof. After the real MOVE is independently
 * confirmed, a direct zero relation may select those still-fresh pixels for
 * data. It never substitutes for the command's frozen movement source. */
static int cycle_moved_data_local(const NG2Scene *scene,int d){
    return scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE&&actual_gold(scene)
        &&(d==NG2_LEFT||d==NG2_RIGHT)&&cycle_exact_item_protection(scene)
        &&tile(scene,0,0)==NG2_TILE_FLOOR&&!protected_at(scene,0,0)
        &&tile(scene,dx[d],0)==NG2_TILE_FLOOR&&!protected_at(scene,dx[d],0);
}
static int cycle_moved_data_relation(const NG2Controller *p,const NG2Scene *a,const NG2Scene *scene,int d){
    NG2Motion still={0};int i;
    if(a->gold_state!=scene->gold_state||!cycle_moved_data_local(a,d)
        ||!cycle_moved_data_local(scene,d))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(a->protected_cells[i]!=scene->protected_cells[i]
            ||(old==NG2_TILE_GOLD&&latest!=old)
            ||((old==NG2_TILE_ITEM)!=(latest==NG2_TILE_ITEM)))return 0;
        if(old==latest)continue;
        if(a->protected_cells[i]||(abs(x)<=1&&abs(y)<=1)
            ||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))return 0;
        /* A positively revealed remote wall is data, never walking credit. */
        if(latest==NG2_TILE_GOLD&&(old==NG2_TILE_UNKNOWN||old==NG2_TILE_DOOR))continue;
        if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE&&latest!=NG2_TILE_DIRT))return 0;
    }
    return view_motion(p,a,scene,d,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
static int cycle_opened_partial(const NG2Controller *p,int d){
    return d>=1&&d<=4&&p->cycle_choice_valid&&p->cycle_choice.direction==d&&p->cycle_choice.reason==5
        &&p->cycle_choice.obstacle==NG2_TILE_FLOOR
        &&p->cycle_choice.target_x==dx[d]&&p->cycle_choice.target_y==dy[d]
        &&last_ack_opened_gate(p,d);
}
/* Keep the frozen source. TEST154 (FR-154-PARTIAL-STILL-VIEW): a cell the
 * one still-view cell rule accepts (TEST149, with the partial shop's wall)
 * is the same view here too. The old list (remote DIRT to UNKNOWN/FLOOR,
 * STONE to DIRT, the corridor's DIRT to STONE, an opened entry's FLOOR to
 * UNKNOWN and UNKNOWN to FLOOR, TEST140's bottom-row UNKNOWN to DIRT) was
 * all far terrain, inside that rule. Only the exact GOLD-shielded diagonal
 * of an acknowledged opened entry (TEST097), which lies beside the
 * destination, stays its own premise-bound case. A cell whose reading is
 * unchanged is quiet whatever its protection; the callers compare the
 * protection themselves. Full choice/protection and independent strict zero
 * remain required below. */
static int cycle_partial_quiet_cell(const NG2Controller *p,const NG2Scene *source,
                                  const NG2Scene *scene,int d,int i,const int *wall){
    int old=source->tiles[i],latest=scene->tiles[i],x=i%23-11,y=i/23-5;
    int opened=cycle_opened_partial(p,d);
    int shielded=opened&&x*dx[d]+y*dy[d]==2&&abs(x*dy[d]-y*dx[d])==1
        &&((old==NG2_TILE_FLOOR&&latest==NG2_TILE_DIRT)
            ||(old==NG2_TILE_DIRT&&latest==NG2_TILE_FLOOR))
        &&tile(source,x-dx[d],y-dy[d])==NG2_TILE_GOLD
        &&tile(scene,x-dx[d],y-dy[d])==NG2_TILE_GOLD;
    if(old==latest||(TEST154_RULES&&still_view_cell_in(p,source,scene,d,i,wall)))return 1;
    if(source->protected_cells[i]||scene->protected_cells[i])return 0;
    if(shielded||TEST154_RULES)return shielded;
    /* The list before TEST154, for the host tests of its own guards only. */
    return !((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))
        &&((old==NG2_TILE_DIRT&&(latest==NG2_TILE_UNKNOWN||latest==NG2_TILE_FLOOR))
            ||(old==NG2_TILE_STONE&&latest==NG2_TILE_DIRT)
            ||(p->cycle_framing_credit&&d==NG2_UP&&opened
                &&cycle_corridor_scene(source)&&cycle_corridor_scene(scene)
                &&old==NG2_TILE_DIRT&&latest==NG2_TILE_STONE)
            ||(opened&&old==NG2_TILE_FLOOR&&latest==NG2_TILE_UNKNOWN)
            ||(opened&&(p->cycle_refresh_safe||p->cycle_framing_credit)
                &&source->state==NG2_FLOOR&&scene->state==NG2_FLOOR
                &&source->goods==NG2_GOODS_PARTIAL&&scene->goods==NG2_GOODS_PARTIAL
                &&old==NG2_TILE_UNKNOWN&&latest==NG2_TILE_FLOOR)
            ||(opened&&p->cycle_refresh_safe&&(d==NG2_LEFT||d==NG2_RIGHT)&&y==4
                &&source->state==NG2_FLOOR&&scene->state==NG2_FLOOR
                &&source->goods==NG2_GOODS_PARTIAL&&scene->goods==NG2_GOODS_PARTIAL
                &&old==NG2_TILE_UNKNOWN&&latest==NG2_TILE_DIRT));
}
static int cycle_partial_distant_dirt(const NG2Controller *p,const NG2Scene *source,
                                     const NG2Scene *scene,int d){
    int i,box[6];const int *wall=still_view_wall(source,box);
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(!cycle_partial_quiet_cell(p,source,scene,d,i,wall))return 0;
    return 1;
}
enum { CYCLE_TOP_ALIAS=1,CYCLE_TOP_ITEM=2,CYCLE_TOP_DATA=4,CYCLE_TOP_RETURN=8 };
/* A material change that asks for a new classification, never for a stop:
 * away from the step's two 3x3 neighbourhoods, no ITEM or protection change,
 * no GOLD lost, and a protected cell only as a wall observed after the same
 * opening. The caller still proves stillness from the image. */
static int cycle_far_change_cell(const NG2Controller *p,const NG2Scene *a,const NG2Scene *scene,int d,int i,
                                 const int *wall){
    int old=a->tiles[i],next=scene->tiles[i],x=i%23-11,y=i/23-5;
    int observed_wall=next==NG2_TILE_GOLD
        &&(old==NG2_TILE_UNKNOWN||old==NG2_TILE_DOOR)&&cycle_opened_partial(p,d);
    if(a->protected_cells[i]!=scene->protected_cells[i]
        ||(old==NG2_TILE_GOLD&&next!=NG2_TILE_GOLD)
        ||((old==NG2_TILE_ITEM)!=(next==NG2_TILE_ITEM)))return 0;
    /* TEST148: a cell the static relation keeps (cycle_partial_quiet_cell,
     * near the step too) is no reason to refuse the new classification that
     * a far change asks for. The reasons add up, as in TEST144. */
    if(old==next||cycle_partial_quiet_cell(p,a,scene,d,i,wall))return 1;
    return !((a->protected_cells[i]&&!observed_wall)||(abs(x)<=1&&abs(y)<=1)
        ||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1));
}
/* TEST143: the top-row ITEM columns already classified from this standing
 * position (same owner, level, inputs, moves and restarts), else none. */
static uint32_t cycle_top_seen_mask(const NG2Controller *p){
    if(!p->cycle_top_seen||p->cycle_top_seen_owner!=p->s.started_ns
        ||p->cycle_top_seen_level!=p->cycle.level_id||p->cycle_top_seen_inputs!=p->s.inputs
        ||p->cycle_top_seen_moves!=p->s.moves||p->cycle_top_seen_restarts!=p->s.restarts)return 0;
    return p->cycle_top_seen;
}
/* Called by a same-position rebind before it replaces a classified PARTIAL
 * UNKNOWN anchor. The anchor's top-row ITEM columns stay known while the
 * observer stays still; any verified move or new level clears them. */
static void cycle_top_seen_note(NG2Controller *p){
    const NG2Scene *a=&p->cycle_anchor;uint32_t mask=cycle_top_seen_mask(p);int x;
    if(p->cycle.pending||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE||!p->cycle.partial||p->cycle.full_seen
        ||p->cycle.candidate_latched||a->state!=NG2_FLOOR||a->goods!=NG2_GOODS_PARTIAL)return;
    for(x=-11;x<=11;++x)if(tile(a,x,-5)==NG2_TILE_ITEM)mask|=1u<<(x+11);
    p->cycle_top_seen=mask;p->cycle_top_seen_owner=p->s.started_ns;p->cycle_top_seen_level=p->cycle.level_id;
    p->cycle_top_seen_inputs=p->s.inputs;p->cycle_top_seen_moves=p->s.moves;p->cycle_top_seen_restarts=p->s.restarts;
}
/* Separate an observed top duplicate from the unchanged real row beneath it.
 * Every other cell still uses the old quiet/shielded rule. The exact ITEM
 * mask explains only its own top margins; it is not a general protection or
 * GOLD exception. A duplicate may contract to its old supported wall rail,
 * retaining the larger old ITEM potential. New ITEM/material evidence still
 * requires a new normal job. */
static int cycle_partial_top_roles(const NG2Controller *p,const NG2Scene *scene,uint32_t seen,int *far){
    const NG2Scene *a=&p->cycle_anchor;
    int i,x,left=12,right=-12,items=0,roles=0,box[6];const int *wall=still_view_wall(a,box);
    if(!p->cycle_refresh_safe||p->cycle_framing_credit||!cycle_opened_partial(p,NG2_UP)
        ||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_PARTIAL||scene->goods!=NG2_GOODS_PARTIAL
        ||!cycle_exact_item_protection(a)||!cycle_exact_item_protection(scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],y=i/23-5;
        if((old==NG2_TILE_ITEM||next==NG2_TILE_ITEM)&&y!=-5&&y!=-4)return 0;
        if(y==-4){
            if((old==NG2_TILE_ITEM)!=(next==NG2_TILE_ITEM))return 0;
            if(old==NG2_TILE_ITEM){
                x=i%23-11;if(x<left)left=x;if(x>right)right=x;++items;
            }
        }
    }
    if(items<3||right-left+1!=items||left<=-11||right>=11)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],cx=i%23-11,cy=i/23-5;
        int top=cy==-5&&cx>=left&&cx<=right;
        int margin=cy==-5&&(cx==left-1||cx==right+1);
        if(top){
            if(!a->protected_cells[i]||!scene->protected_cells[i])return 0;
            if(old==next)continue;
            /* TEST143: a column that was ITEM in an earlier classified
             * anchor from this position returns; it is not new evidence. */
            if(next==NG2_TILE_ITEM&&(seen>>(cx+11)&1u)&&(old==NG2_TILE_UNKNOWN
                    ||old==NG2_TILE_FLOOR||old==NG2_TILE_DIRT))roles|=CYCLE_TOP_RETURN;
            else if(next==NG2_TILE_ITEM&&(old==NG2_TILE_UNKNOWN||old==NG2_TILE_FLOOR
                    ||old==NG2_TILE_DIRT||old==NG2_TILE_GOLD))roles|=CYCLE_TOP_ITEM;
            else if(old==NG2_TILE_ITEM&&(next==NG2_TILE_UNKNOWN||next==NG2_TILE_FLOOR
                    ||next==NG2_TILE_DIRT))roles|=CYCLE_TOP_ALIAS;
            else if(old==NG2_TILE_ITEM&&next==NG2_TILE_GOLD){
                int k;
                if(!cycle_corridor_scene(a)||!cycle_corridor_scene(scene))return 0;
                for(k=2;k<=4;++k)
                    if(tile(a,cx,cy+k)!=NG2_TILE_GOLD||tile(scene,cx,cy+k)!=NG2_TILE_GOLD)return 0;
                roles|=CYCLE_TOP_ALIAS;
            }
            else if((old==NG2_TILE_UNKNOWN||old==NG2_TILE_FLOOR||old==NG2_TILE_DIRT)
                &&(next==NG2_TILE_UNKNOWN||next==NG2_TILE_FLOOR||next==NG2_TILE_DIRT))roles|=CYCLE_TOP_DATA;
            else return 0;
        }else{
            if((old==NG2_TILE_ITEM||next==NG2_TILE_ITEM)&&cy==-5)return 0;
            if(a->protected_cells[i]!=scene->protected_cells[i]&&!margin)return 0;
            if(cycle_partial_quiet_cell(p,a,scene,NG2_UP,i,wall))continue;
            /* TEST144: for a new classification (never for the static
             * proof) the reasons add up: the top row and a far material. */
            if(!far||margin||a->protected_cells[i]||scene->protected_cells[i]
                ||!cycle_far_change_cell(p,a,scene,NG2_UP,i,wall))return 0;
            *far=1;
        }
    }
    return roles;
}
/* A clipped duplicate at the top edge may disappear while its complete,
 * protected lower projection remains. This is not the empty-framing proof:
 * every real lower product, wall and other protected cell is immutable. */
static int cycle_partial_top_alias(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_anchor;int x,i,left=12,right=-12,changed=0;
    int roles=cycle_partial_top_roles(p,scene,cycle_top_seen_mask(p),NULL);
    /* A contraction and a return to an already classified copy share one
     * static proof; any never-classified ITEM column needs a new job. */
    if(roles&&!(roles&~(CYCLE_TOP_ALIAS|CYCLE_TOP_RETURN)))return 1;
    if(p->cycle_framing_credit||!cycle_opened_partial(p,NG2_UP))return 0;
    for(x=-11;x<=11;++x)if(tile(a,x,-5)==NG2_TILE_ITEM){
        if(left==12)left=x;
        right=x;
    }
    if(left>right||left<=-11||right>=11)return 0;
    for(x=left;x<=right;++x){
        int old=tile(a,x,-5),next=tile(scene,x,-5);
        if(old!=NG2_TILE_ITEM||tile(a,x,-4)!=NG2_TILE_ITEM||tile(scene,x,-4)!=NG2_TILE_ITEM
            ||!protected_at(a,x,-5)||!protected_at(scene,x,-5)
            ||!protected_at(a,x,-4)||!protected_at(scene,x,-4)
            ||(next!=NG2_TILE_ITEM&&next!=NG2_TILE_UNKNOWN&&next!=NG2_TILE_FLOOR&&next!=NG2_TILE_DIRT))return 0;
        changed|=old!=next;
    }
    if(!changed)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int cx=i%23-11,cy=i/23-5,top=cy== -5&&cx>=left&&cx<=right;
        int margin=cy== -5&&(cx==left-1||cx==right+1);
        if(!top&&a->tiles[i]!=scene->tiles[i])return 0;
        if(a->protected_cells[i]!=scene->protected_cells[i]
            &&!(margin&&a->protected_cells[i]&&!scene->protected_cells[i]
                &&tile(a,cx,-4)!=NG2_TILE_ITEM&&tile(scene,cx,-4)!=NG2_TILE_ITEM))return 0;
    }
    return 1;
}
/* A static failure is never converted into a motion wait. The anchor remains
 * the classified source, including every ITEM/GOLD/protected cell. */
static int cycle_partial_static(const NG2Controller *p,const NG2Scene *scene,NG2Decision *latest){
    int i;
    if(p->cycle_framing_credit){
        if(!last_ack_opened_gate(p,NG2_UP)||!cycle_framing_scene_proof(&p->cycle_anchor)
            ||!cycle_framing_scene_proof(scene))return NG2_REVALIDATE_FLOOR;
        for(i=0;i<NG2_TILE_COUNT;++i)
            if((p->cycle_anchor.tiles[i]==NG2_TILE_ITEM)!=(scene->tiles[i]==NG2_TILE_ITEM))return NG2_REVALIDATE_PROTECTED;
    }
    if(!p->cycle_choice_valid||!cycle_partial_choice(p,scene,latest)
        ||!same_choice(&p->cycle_choice,latest))return NG2_REVALIDATE_ROUTE;
    if(cycle_partial_top_alias(p,scene))return NG2_REVALIDATE_NONE;
    /* TEST170: the side row's palette permission of TEST109 is gone.  Every
     * view it kept (UNKNOWN, FLOOR and DIRT readings away from the player's
     * and the destination's 3x3, the protection unchanged) is a view the one
     * still-view cell rule keeps (cycle_partial_quiet_cell, TEST154). */
    if(!cycle_partial_distant_dirt(p,&p->cycle_anchor,scene,latest->direction))return NG2_REVALIDATE_ROUTE;
    if(memcmp(p->cycle_anchor.protected_cells,scene->protected_cells,NG2_TILE_COUNT))return NG2_REVALIDATE_PROTECTED;
    return NG2_REVALIDATE_NONE;
}
static int cycle_partial_comparison(const NG2Controller *p,const NG2Scene *scene,int *wait,NG2Motion *motion){
    NG2Decision latest;NG2Motion still={0};int validation=cycle_partial_static(p,scene,&latest);
    if(wait)*wait=0;
    if(motion)memset(motion,0,sizeof(*motion));
    if(validation)return validation;
    if(!view_motion(p,&p->cycle_anchor,scene,latest.direction,&still))return NG2_REVALIDATE_MOTION;
    if(motion)*motion=still;
    if(still.kind==NG2_BLOCKED&&!still.dx&&!still.dy)return NG2_REVALIDATE_NONE;
    if(wait&&still.kind==NG2_MOTION_UNKNOWN&&cycle_opened_partial(p,latest.direction))*wait=1;
    return NG2_REVALIDATE_MOTION;
}
static int cycle_partial_relation(const NG2Controller *p,const NG2Scene *scene){
    NG2Decision latest;NG2Motion motion={0};
    if(cycle_partial_static(p,scene,&latest))return 0;
    return view_motion(p,&p->cycle_anchor,scene,latest.direction,&motion)
        &&motion.kind==NG2_BLOCKED&&!motion.dx&&!motion.dy;
}
/* TEST154 fix b (FR-154-DOORWAY-STEP; TEST153 lap 3, the user 2026-12-15
 * and 2026-12-17, wooden doors too): an iron door closes when it is not
 * entered, and the earliest step into an opened door is already two beats
 * after the opening. So for the credited step into a just-opened door
 * (cycle_opened_partial), a still view (strict zero image motion against the
 * classified source) with the same decision is the step's view even when the
 * PARTIAL row or a far wall reads differently; the goods are classified again
 * from the doorway, after the move. A FULL row still latches at once. */
static int cycle_doorway_relation(const NG2Controller *p,const NG2Scene *scene){
    NG2Decision latest;NG2Motion still={0};
    return p->cycle_choice_valid&&!p->cycle_framing_credit&&!p->cycle.candidate_latched
        &&cycle_opened_partial(p,p->cycle_choice.direction)
        &&cycle_partial_choice(p,scene,&latest)&&same_choice(&p->cycle_choice,&latest)
        &&view_motion(p,&p->cycle_anchor,scene,latest.direction,&still)
        &&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
/* TEST167 (FR-167-DOORWAY-EMPTY; TEST166 de13aed2; the user 2026-12-24):
 * the same step when the judgement of the view at the opened door read
 * nothing at all (no row, no single good, nothing positive): the goods lie
 * out of view past the door (under the bottom edge on the device).  Before,
 * only a door above had such a step (cycle_framing_admit, bound to the
 * picture of a row cut by the top edge); with a door below or at a side the
 * run ended undecided at the open door.  The judgement stays UNKNOWN and
 * INCOMPLETE and no shop is counted.  The release, the reservation and BEGIN
 * check this step as they check every step toward goods partly in view. */
/* TEST172 (FR-172-EMPTY-WALK; TEST171 b00518a3; the user 2026-12-20: with
 * the goods out of sight the walk goes on until they can be seen): the
 * opening was one place of a general case.  One step into the doorway the
 * goods still lay under the bottom edge, the judgement was empty again and
 * the run ended undecided, because the last input was no longer an opening.
 * An empty judgement says only that nothing could be read from here.  So it
 * takes the step the walk toward goods partly in view takes anyway
 * (cycle_partial_choice, bound with the view: a floor step to a floor cell,
 * with the items and their surroundings kept clear), and the goods are
 * judged again from the next still view.  The opening is no longer asked. */
static int cycle_empty_walk172(const NG2Controller *p,const NG2RingResult *result){
    return DOORWAY_EMPTY_RULES&&TEST154_RULES&&p->cycle.partial&&!p->cycle.full_seen
        &&!p->cycle.candidate_latched&&!p->cycle_restart_unproved&&!p->cycle_pause_attempted
        &&!p->cycle_storage_error&&!p->s.input_state&&p->s.lead_confirmed&&level_moves(p)>0
        &&p->s.last_completed_id==p->cycle.prefix&&p->last_observed_prefix==p->cycle.prefix
        &&(EMPTY_WALK_RULES?p->cycle_choice_valid:cycle_opened_partial(p,p->cycle_choice.direction))
        &&result->outcome==NG2_RING_UNKNOWN&&result->coverage==NG2_RING_COVERAGE_INCOMPLETE
        &&!result->row_count&&!result->partial_count&&!result->partial_safe_no_positive
        &&result->selected_row== -1&&result->selected_partial== -1;
}
/* Record only the first independent rejected comparison per bound job. This
 * diagnostic uses the classified source, never the pre-opening MOVE source.
 * A zero change mask is meaningful when only the motion proof is missing. */
static void cycle_record_rejection(NG2Controller *p,const NG2Scene *scene,uint64_t id,int validation){
    int mask,tiles,protected_cells;
    if(p->cycle_rejection_recorded||!p->cycle.capture_id||id<=p->cycle.capture_id)return;
    mask=scene_change(&p->cycle_anchor,scene,&tiles,&protected_cells);
    if(!mask&&validation!=NG2_REVALIDATE_MOTION)return;
    record_change_basis(p,&p->cycle_anchor,p->cycle.capture_id,p->cycle.prefix,
        scene,id,mask,tiles,protected_cells,0,validation,1);
    p->cycle_rejection_recorded=1;
}
static void cycle_bind(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t prefix){
    uint64_t horizon=start+FRESH,sync=p->sync_ns+12*SECOND;
    p->cycle.capture_id=id;p->cycle.capture_start_ns=start;p->cycle.prefix=prefix;
    if(p->initial_restart.stage==NG2_INITIAL_VETO&&!p->initial_restart.veto_job
        &&id==p->initial_restart.veto_capture&&prefix==p->initial_restart.veto_prefix)
        p->initial_restart.veto_job=p->cycle.job_id;
    p->cycle.deadline_ns=start+CYCLE_CAPTURE_BUDGET;p->cycle_anchor=*scene;
    cycle_cache_up_history(p,scene,id,start,prefix);
    diagnostic_comparison(p,0,NG2_REVALIDATE_NONE,NULL);
    p->cycle_rejection_recorded=0;
    p->cycle.partial=scene->goods==NG2_GOODS_PARTIAL;
    p->cycle_choice_valid=cycle_partial_choice(p,scene,&p->cycle_choice);
    if(p->s.lead_confirmed&&p->latest_verified_ns&&p->recovery.mode!=NG2_RECOVERY_POST_MOVE)
        sync=p->latest_verified_ns+12*SECOND;
    if(p->command_sync_deadline)sync=minimum(sync,p->command_sync_deadline);
    p->cycle_sync_deadline=minimum(sync,session_bound(p));
    horizon=minimum(horizon,p->cycle_sync_deadline);
    if(p->model.last_ns)horizon=minimum(horizon,p->model.last_ns+FRESH);
    if(p->s.walk_started_ns)horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);
    if(p->motion_wait.active)horizon=minimum(horizon,p->motion_wait.deadline_ns);
    if(p->opened_entry_parent)horizon=minimum(horizon,p->opened_entry_parent);
    if(p->entry.active)horizon=minimum(horizon,p->entry.parent);
    if(p->upper.active)horizon=minimum(horizon,p->upper.parent);
    p->cycle.continuation_deadline_ns=horizon;
    if(!p->cycle.partial){memcpy(p->restart_fingerprint,scene->fingerprint,48);p->restart_baseline_valid=1;}
}
static void cycle_latch(NG2Controller *p,const NG2Scene *scene,uint64_t now){
    memset(&p->transferred_view124,0,sizeof(p->transferred_view124));
    clear_route120(p);
    uint64_t level=p->cycle.level_id,job=p->cycle.job_id+1;
    int completed=p->cycle.completed_shops,sticky=p->cycle.candidate_latched;
    int search_restart=p->cycle.state==NG2_CYCLE_SEARCH&&p->command.kind==NG2_ACTION_RESTART
        &&(p->s.input_state==2||p->s.input_state==3);
    p->cycle_entered.active=0;
    memset(&p->cycle,0,sizeof(p->cycle));p->cycle.abi_version=1;p->cycle.struct_size=sizeof(p->cycle);
    p->cycle.level_id=level;p->cycle.job_id=job;p->cycle.completed_shops=completed;
    p->cycle.candidate_latched=sticky;p->cycle.state=NG2_CYCLE_HOLD;p->cycle.pending=1;
    p->cycle.partial=scene->goods==NG2_GOODS_PARTIAL;p->cycle.full_seen=scene->goods==NG2_GOODS_VISIBLE;
    p->cycle.hold_started_ns=now;p->cycle_pause_attempted=p->cycle_storage_error=0;
    p->cycle_partial_credit=p->cycle_framing_credit=p->cycle_queued_valid=p->cycle_choice_valid=p->cycle_refresh_safe=0;
    p->cycle_rejection_recorded=0;p->cycle_full_framing=0;
    p->cycle_up_history=0;p->late163=0;
    p->cycle_search_restart=search_restart;p->cycle_restart_unproved=0;
    not_sent(p,now,NG2_REASON_GOODS);clear_slots(p);
    clear_stationary_wait(p);p->gate_refresh_state=NG2_GATE_REFRESH_NONE;
    p->terrain_refresh_active=p->observation_refresh_active=0;
    p->passage_wait_kind=0;p->restart_intent=0;
    p->crack_leave164=0; /* TEST164: goods in view are judged first. */
    /* A first goods frame may also be the first visual RESTART response.
     * Keep that original baseline until the current ACK prefix is admitted. */
    if(!search_restart)p->restart_pending=p->restart_baseline_valid=0;
    p->proof_deadline=p->proof_capture_id=0;p->proof_reacquire=p->visual_phase_failed=0;
    p->s.phase=NG2_PHASE_FINISH;p->s.reason=NG2_REASON_GOODS;
    if(p->cycle.full_seen)p->s.goods=1;
}
/* The token belongs to the original, now normally confirmed ACK, not to a
 * job or a newer image. No DATA latch may renew its clocks or input allowance. */
static int cycle_entered_identity(const NG2Controller *p){
    const NG2EnteredCurrent *t=&p->cycle_entered;
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    return t->active&&t->owner_start==p->s.started_ns&&t->level==p->cycle.level_id
        &&t->inputs==p->s.inputs&&t->moves==p->s.moves&&t->restarts==p->s.restarts
        &&!memcmp(&t->command,&p->command,sizeof(p->command))&&t->period==p->command_period
        &&t->command.id==p->cycle.prefix&&t->command.id==p->s.last_completed_id
        &&t->command.id==p->last_observed_prefix&&t->command.ordinal==p->cycle_full_old_ordinal
        &&t->command.direction==p->cycle_full_choice.direction
        &&t->parent==p->cycle_full_parent&&p->cycle.continuation_deadline_ns<=t->parent
        &&p->cycle_sync_deadline<=t->sync&&t->hold==p->cycle.hold_started_ns
        &&!p->s.input_state&&!p->s.current_command_id&&!p->finish_requested&&!p->s.terminal&&!p->beat_failed
        &&!p->entry.active&&!p->lower.active&&!p->upper.active
        &&!p->cycle.candidate_latched&&!p->cycle_restart_unproved
        &&!p->cycle_pause_attempted&&!p->cycle_storage_error
        &&p->cycle_full_spent&&p->cycle_full_source_valid&&p->cycle_full_framing<3
        &&e&&!memcmp(&e->command,&t->command,sizeof(t->command))&&e->outcome==2
        &&e->begin_ns&&e->end_ns==p->ack_ns&&e->motion==NG2_MOVED
        &&e->dx==dx[t->command.direction]&&!e->dy&&e->observed_capture_id==t->unit_capture;
}
/* Remote new material/GOLD may expose DATA after that earned unit. Both
 * endpoints retain positive local FLOOR, exact goods/halo and all old GOLD;
 * only a direct normal zero from the immutable classified source qualifies. */
static int cycle_entered_data_relation(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    const NG2Scene *a=&p->cycle_full_source;int i,d=p->cycle_full_choice.direction;
    if(!cycle_entered_identity(p)
        ||!p->cycle_full_data_active||p->cycle.partial||!p->cycle.full_seen
        ||p->cycle_full_source_id!=p->cycle.capture_id
        ||p->cycle_full_source_start!=p->cycle.capture_start_ns
        ||p->cycle_full_source_prefix!=p->cycle.prefix
        ||!cycle_full_local_proof(a,d)||!cycle_full_local_proof(scene,d)
        ||tile(a,-dx[d],0)!=NG2_TILE_FLOOR||protected_at(a,-dx[d],0)
        ||tile(scene,-dx[d],0)!=NG2_TILE_FLOOR||protected_at(scene,-dx[d],0)
        ||!cycle_current_data_pair(a,scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5;
        if(a->tiles[i]!=scene->tiles[i]&&((abs(x)<=1&&abs(y)<=1)
            ||(abs(x-dx[d])<=1&&abs(y)<=1)||(abs(x+dx[d])<=1&&abs(y)<=1)))return 0;
    }
    return view_motion(p,a,scene,d,motion)&&motion->kind==NG2_BLOCKED&&!motion->dx&&!motion->dy;
}
static void cycle_full_data_bind(NG2Controller *p,const NG2Scene *scene,uint64_t id,
                                uint64_t start,uint64_t prefix,uint64_t now){
    uint64_t sync=p->cycle_sync_deadline;size_t samples=p->sample_count;
    NG2EnteredCurrent entered=p->cycle_entered;
    if(entered.active&&(!cycle_entered_identity(p)||p->cycle_retry_used>=2)){
        cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return;
    }
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,p->cycle_full_parent);
    p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,p->cycle.continuation_deadline_ns);
    p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,sync);
    if(entered.active){
        p->cycle_entered=entered;++p->cycle_retry_used;
        p->cycle.hold_started_ns=entered.hold;
        p->cycle_full_source=*scene;p->cycle_full_source_id=id;
        p->cycle_full_source_start=start;p->cycle_full_source_prefix=prefix;
    }
    p->cycle_full_data_active=1;p->cycle_full_data_blocked=0;
    clear_model(p);p->sample_count=samples;
    p->proof_capture_id=p->proof_deadline=0;p->preparation_epoch=0;
    if(now>p->cycle.deadline_ns)cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
}
/* An early FULL may have closed visual UNKNOWN before the same ACK's
 * original source can prove its real entry. This exceptional refresh is
 * data only: it consumes that original MOVED once within its old visual
 * bound, then fixes a new FULL source for the already allocated one-use
 * observation. It never calls the early FULL comparison a stationary one. */
static int cycle_full_entered_refresh(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    const NG2Scene *a=&p->cycle_full_source;NG2ControllerEvent *e=event(p);
    NG2Motion moved={0};int i,items=0,revealed=0,d=p->cycle_full_choice.direction,moves=p->s.moves;
    uint64_t hold=p->cycle.hold_started_ns;
    if((p->cycle_full_framing!=1&&p->cycle_full_framing!=2)||!p->cycle_full_spent
        ||!p->cycle_full_source_valid||p->cycle_full_data_active||p->cycle.pending
        ||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->cycle.status!=NG2_RING_OK
        ||p->cycle.outcome!=NG2_RING_UNKNOWN||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||p->cycle.partial||!p->cycle.full_seen||p->cycle.candidate_latched
        ||p->cycle_restart_unproved||p->cycle_pause_attempted||p->cycle_storage_error
        ||p->s.input_state||p->s.current_command_id||p->finish_requested||p->s.terminal||p->beat_failed
        ||p->entry.active||p->lower.active||(d!=NG2_LEFT&&d!=NG2_RIGHT)
        ||p->cycle.capture_id!=p->cycle_full_source_id||p->cycle.prefix!=p->cycle_full_source_prefix
        ||prefix!=p->cycle.prefix||prefix!=p->s.last_completed_id||prefix!=p->last_observed_prefix
        ||p->command.id!=prefix||p->command.kind!=NG2_ACTION_MOVE||p->command.direction!=d
        ||p->command_choice.obstacle!=NG2_TILE_FLOOR||p->motion_wait.active
        ||p->motion_wait.command_id!=p->command.id
        ||p->motion_wait.source_capture_id!=p->command.source_capture_id
        ||p->motion_wait.attempts>=MOTION_ASSESSMENTS
        ||!e||memcmp(&e->command,&p->command,sizeof(p->command))||e->outcome!=2
        ||!e->begin_ns||!e->end_ns||e->end_ns!=p->ack_ns
        ||e->motion!=NG2_MOTION_UNKNOWN||e->dx||e->dy||!step_frame155(e,prefix,p->cycle_full_source_id)
        ||id<=p->cycle_full_source_id||start<p->cycle.release_after_ns||end<start||now<end
        ||start<maximum(p->ack_ns,p->command.target_ns+80000000)
        ||now>p->cycle_full_parent||now>p->cycle.continuation_deadline_ns
        ||end>p->motion_wait.deadline_ns||now>p->motion_wait.deadline_ns
        ||(p->motion_wait.attempts&&(start<p->motion_retry_last_ns
            ||start-p->motion_retry_last_ns<p->command_period/10))
        ||(p->motion_wait.attempts==MOTION_ASSESSMENTS-1
            &&(start<p->motion_retry_start_ns||start-p->motion_retry_start_ns<p->command_period))
        ||p->before.state!=NG2_FLOOR||p->before.goods!=NG2_GOODS_UNKNOWN
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(&p->before,dx[d],0)!=NG2_TILE_FLOOR
        ||scene->gold_state!=a->gold_state||!cycle_full_local_proof(scene,d)
        ||tile(scene,-dx[d],0)!=NG2_TILE_FLOOR||protected_at(scene,-dx[d],0)
        ||!view_motion(p,&p->before,scene,d,&moved)||moved.kind!=NG2_MOVED||moved.dx!=dx[d]||moved.dy)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i],x=i%23-11,y=i/23-5;
        items+=old==NG2_TILE_ITEM;
        if(a->protected_cells[i]!=scene->protected_cells[i]
            ||((old==NG2_TILE_ITEM)!=(latest==NG2_TILE_ITEM))
            ||((old==NG2_TILE_GOLD)!=(latest==NG2_TILE_GOLD)))return 0;
        if(old==latest)continue;
        /* FULL coordinates are after entry. The old ACK origin projects
         * to -direction; the proposed next observation ends at +direction.
         * No changed cell may touch any of those three local footprints. */
        if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y)<=1)
            ||(abs(x+dx[d])<=1&&abs(y)<=1))return 0;
        if(a->protected_cells[i]){
            if(old!=NG2_TILE_UNKNOWN||latest!=NG2_TILE_FLOOR)return 0;
            ++revealed;continue;
        }
        if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE&&latest!=NG2_TILE_DIRT))return 0;
    }
    if(items!=3||(revealed!=1&&(revealed!=0||p->cycle_entered.active||p->upper.active
        ||p->cycle_current_used||p->cycle_current_active||p->cycle_retry_only||p->cycle_retry_data
        ||p->cycle_retry_used>=2||!cycle_current_data_pair(a,scene))))return 0;
    /* Reuse the original movement accounting and primary/reference trace.
     * No input state is reopened, and all resulting old slot candidates
     * are revoked by the data bind before any caller can request a ticket. */
    {
        int unfitted=!ng2_beat_model_valid(&p->model),failed=p->beat_failed;
        resolve_move(p,scene,id,start,end);
        if(p->finish_requested||p->s.terminal||p->s.moves!=moves+1
            ||e->motion!=NG2_MOVED||e->dx!=dx[d]||e->dy)return 1;
        /* TEST139: a waitable early-FULL comparison had already discarded
         * the old fit for the later observation. resolve_move neither fits
         * nor samples; its only beat failure is the next-slot candidate,
         * which cannot exist without a fit. That failure is therefore this
         * earlier discard, not a missed beat. With a valid fit a real slot
         * failure still stops. The data bind below discards the fit again,
         * and any later input still needs a new stationary proof and fit. */
        if(unfitted&&!failed)p->beat_failed=0;
    }
    if(!revealed){
        NG2EnteredCurrent *t=&p->cycle_entered;
        memset(t,0,sizeof(*t));t->active=1;t->inputs=p->s.inputs;t->moves=p->s.moves;t->restarts=p->s.restarts;
        t->owner_start=p->s.started_ns;t->level=p->cycle.level_id;t->unit_capture=id;
        t->parent=p->cycle_full_parent;t->sync=p->cycle_sync_deadline;t->hold=hold;
        t->period=p->command_period;t->command=p->command;
    }
    p->cycle_full_source=*scene;p->cycle_full_source_id=id;p->cycle_full_source_start=start;
    cycle_full_data_bind(p,scene,id,start,prefix,now);
    p->cycle.hold_started_ns=hold;
    return 1;
}
static int cycle_retry_source_qualified(const NG2Scene *scene){
    return scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE&&actual_gold(scene)
        &&cycle_exact_item_protection(scene)&&tile(scene,0,0)==NG2_TILE_FLOOR&&!protected_at(scene,0,0);
}
static int cycle_retry_basis_within(const NG2Controller *p,uint64_t now,int ignored,int retakes){
    uint64_t parent=p->cycle_retry_only?p->cycle_retry_parent:p->cycle.continuation_deadline_ns;
    return !p->restart_yield.s.pending&&p->cycle.capture_id&&!p->cycle.partial&&p->cycle.full_seen
        &&!p->cycle.candidate_latched&&!p->cycle_restart_unproved&&!p->cycle_pause_attempted
        &&!p->cycle_storage_error&&!p->cycle.durable_ns&&!p->cycle.intent_ns&&!p->cycle.pause_capture_id
        &&!p->s.input_state&&!p->finish_requested&&!p->s.terminal&&!p->entry.active&&!p->lower.active&&!p->upper.active
        &&!p->cycle_full_spent&&!p->cycle_full_framing&&!p->cycle_full_data_active
        &&p->cycle_retry_used<retakes&&!(p->cycle_retry_blocked&~ignored)&&parent&&now<=parent
        &&cycle_retry_source_qualified(&p->cycle_anchor)
        &&p->cycle.prefix==p->s.last_completed_id&&p->last_observed_prefix==p->cycle.prefix
        &&(!p->cycle_retry_only||(p->cycle.prefix==p->cycle_retry_prefix&&p->cycle.level_id==p->cycle_retry_level));
}
static int cycle_retry_basis_ignoring(const NG2Controller *p,uint64_t now,int ignored){
    return cycle_retry_basis_within(p,now,ignored,2);
}
static int cycle_retry_basis(const NG2Controller *p,uint64_t now,int transient_unknown){
    return cycle_retry_basis_ignoring(p,now,transient_unknown?2:0);
}
/* TEST172 (FR-172-RETAKE-WORKER-TIME, review): the worker of a retake may
 * start long after its picture, so the picture's age no longer says that it
 * is the present view.  Every picture that arrives while the retake is
 * pending says so, for the last retake of the level as for the first: one
 * that is not the same still view ends it unanswered (cycle_retry_blocked).
 * Only the count differs from cycle_retry_basis; no further retake and no
 * queued picture follow from it. */
static int cycle_retake_watched172(const NG2Controller *p,uint64_t now){
    return RETAKE_WORKER_TIME_RULES&&p->cycle_retry_only&&p->cycle.pending&&p->cycle_retry_used>=2
        &&cycle_retry_basis_within(p,now,2,3);
}
static int cycle_retry_eligible(const NG2Controller *p,uint64_t now){
    return p->cycle.pending&&cycle_retry_basis(p,now,0);
}
/* TEST148 (FR-148-NEGATIVE-SAME-GOODS): a complete negative proof is about
 * the goods: the row's ITEM cells and their protection, in a shop bounded by
 * its GOLD walls and doors. A later image of the same still view (image
 * motion zero, the player's cell and the four cells beside it unchanged, as
 * TEST118 keeps them) in which all of them are the same, and only other
 * terrain readings differ (UNKNOWN, FLOOR, DIRT, STONE; no step follows a
 * negative, the hold pauses and restarts), does not contradict that proof.
 * Such an image marks the retry blocked with bit 4 instead of 1: bit 4 blocks
 * every retry and data step as bit 1 does, but does not make a NEGATIVE
 * classified again (71e04293: 177 NEGATIVE, 178 re-classified UNKNOWN). */
static int cycle_same_goods_view(const NG2Controller *p,const NG2Scene *a,const NG2Scene *b){
    NG2Motion still={0};int i;
    if(a->state!=NG2_FLOOR||b->state!=NG2_FLOOR||a->goods!=b->goods||a->gold_state!=b->gold_state)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=a->tiles[i],y=b->tiles[i],cx=i%23-11,cy=i/23-5;
        if(abs(cx)+abs(cy)<=1&&x!=y)return 0;
        if(a->protected_cells[i]!=b->protected_cells[i]
            ||(x==NG2_TILE_ITEM)!=(y==NG2_TILE_ITEM)||(x==NG2_TILE_GOLD)!=(y==NG2_TILE_GOLD)
            ||(x==NG2_TILE_DOOR)!=(y==NG2_TILE_DOOR))return 0;
    }
    return view_motion(p,a,b,NG2_LEFT,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
static const NG2Scene *cycle_retry_anchor(const NG2Controller *p){
    return p->cycle_retry_only?&p->cycle_retry_source:&p->cycle_anchor;
}
static int cycle_retry_relation(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=cycle_retry_anchor(p);
    NG2Motion still={0};int i,box[6];
    /* TEST149 (FR-149-SHOP-WALL): the shop's wall readings are the same view
     * here too. A refusal sets the sticky bit that ends the run once the
     * retry waits without a job, and that also makes a NEGATIVE classified
     * again (TEST148): so a NEGATIVE proved on the earlier frame stands on a
     * wall reading (this relation needs identical goods and protection and
     * zero image motion), while a new GOLD or DOOR outside the shop still
     * makes the latest frame classified again (review round 3). TEST160
     * (FR-159-PASSED-DOOR): a DOOR<->FLOOR on a cell the player has stood
     * on in this level is the same view here too (a passed iron door
     * closes), so it does not classify a NEGATIVE again. */
    const int *wall=still_view_wall(a,box);
    if(a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_VISIBLE||scene->goods!=NG2_GOODS_VISIBLE
        ||a->gold_state!=scene->gold_state||!actual_gold(scene)
        ||!cycle_exact_item_protection(a)||!cycle_exact_item_protection(scene)
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||protected_at(scene,0,0))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(a->protected_cells[i]!=scene->protected_cells[i])return 0;
        if(old==latest||still_view_cell_in(p,a,scene,0,i,wall))continue;
        if(a->protected_cells[i]||(abs(x)<=1&&abs(y)<=1)
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE&&latest!=NG2_TILE_DIRT))return 0;
    }
    return view_motion(p,a,scene,NG2_LEFT,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
/* The near-neighborhood material refresh is DATA only. Neither this helper
 * nor its original anchor can grant MOVE or loosen pure-DEADLINE recovery.
 * TEST149: the shop's wall readings are the same view, as above. */
static int cycle_retry_data_relation(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_retry_source;NG2Motion still={0};int i,box[6];
    const int *wall=still_view_wall(a,box);
    if(!p->cycle_retry_data||!cycle_retry_source_qualified(a)||!cycle_retry_source_qualified(scene)
        ||a->gold_state!=scene->gold_state)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i];
        if(a->protected_cells[i]!=scene->protected_cells[i])return 0;
        if(old==latest||still_view_cell_in(p,a,scene,0,i,wall))continue;
        if(a->protected_cells[i]
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE&&latest!=NG2_TILE_DIRT))return 0;
    }
    return view_motion(p,a,scene,NG2_LEFT,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
static void cycle_retry_bind(NG2Controller *p,const NG2Scene *scene,uint64_t id,
                             uint64_t start,uint64_t prefix,uint64_t now){
    uint64_t sync=p->cycle_sync_deadline;
    ++p->cycle_retry_used;p->cycle_retry_waiting=0;
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->cycle.hold_started_ns=p->cycle_retry_hold;
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,p->cycle_retry_parent);
    /* TEST172 (FR-172-RETAKE-WORKER-TIME; TEST171 2a3285e3): 150 ms from the
     * capture is the age at which a picture nobody has compared may still be
     * answered.  This picture has been compared: it is the same still view as
     * the one it reads again (cycle_retry_relation after a judgement that ran
     * out of time, cycle_retry_data_relation after one that read "unknown" in
     * time; both retakes are bound here), and no step follows its answer (a
     * negative pauses and restarts, anything else is held).  On a slow phone
     * the picture alone took 90 to 145 ms to arrive, so the same 150 ms cut
     * every retake as it cut the first try.  The retake keeps the worker's
     * time (CYCLE_WORKER_BUDGET from its start, impl_cycle_worker_begin) and
     * the parent, both unchanged.  Its picture's age then says nothing, so
     * every picture that arrives while it is pending is compared with it,
     * and one that differs ends it unanswered (cycle_retake_watched172). */
    p->cycle.deadline_ns=RETAKE_WORKER_TIME_RULES?p->cycle.continuation_deadline_ns
        :minimum(p->cycle.deadline_ns,p->cycle.continuation_deadline_ns);
    p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,sync);
    p->cycle_full_framing=p->cycle_full_source_valid=p->cycle_full_data_active=0;
    clear_slots(p);clear_model(p);p->proof_capture_id=p->proof_deadline=p->preparation_epoch=0;
}
/* Called before freezing a recoverable deadline. An outstanding worker keeps
 * its exact identity until assess() returns, including any late positive hint. */
static int cycle_retry_wait(NG2Controller *p,uint64_t now,int drained){
    if(!cycle_retry_eligible(p,now))return 0;
    if(!p->cycle_retry_only){
        p->cycle_retry_only=1;p->cycle_retry_parent=p->cycle.continuation_deadline_ns;
        p->cycle_retry_hold=p->cycle.hold_started_ns;p->cycle_retry_source=p->cycle_anchor;
        p->cycle_retry_prefix=p->cycle.prefix;p->cycle_retry_level=p->cycle.level_id;
    }
    p->cycle_retry_waiting=1;
    if(!drained)return 1;
    p->cycle.pending=0;p->cycle.status=NG2_RING_DEADLINE;p->cycle.outcome=NG2_RING_UNKNOWN;
    p->cycle.assessment_ns=now;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;
    if(p->cycle_queued_valid&&p->cycle.queued_prefix==p->cycle_retry_prefix
        &&now<=p->cycle.queued_capture_start_ns+CYCLE_CAPTURE_BUDGET){
        NG2Scene queued=p->cycle_queued_scene;
        uint64_t id=p->cycle.queued_capture_id,start=p->cycle.queued_capture_start_ns,prefix=p->cycle.queued_prefix;
        cycle_retry_bind(p,&queued,id,start,prefix,now);
    }
    return 1;
}
static int cycle_result_positive_hint(const NG2RingResult *result){
    int r,k,hint=result->outcome==NG2_RING_TARGET||result->outcome==NG2_RING_CANDIDATE;
    for(r=0;r<result->row_count;++r)for(k=0;k<3;++k){
        const NG2RingSlot *s=&result->rows[r].slots[k];
        if(s->outcome>NG2_RING_IGNORED_CONTAINER||s->icon_score_exact>1||s->word_present<0||s->word_present>1
            ||!cycle_score(s->icon_score,0.0)||!cycle_score(s->icon_upper_bound,0.0)
            ||!cycle_score(s->word_iou,0.0)||!cycle_score(s->word_coverage,0.0))return -1;
        if(s->outcome==NG2_RING_TARGET||s->outcome==NG2_RING_CANDIDATE||s->icon_score>=.80
            ||s->icon_upper_bound>=.80||(s->word_iou>=.82&&s->word_coverage>=.90))hint=1;
    }
    for(k=0;k<result->partial_count;++k){
        const NG2RingSlot *s=&result->partial[k];
        if(s->outcome>NG2_RING_IGNORED_CONTAINER||s->icon_score_exact>1||s->word_present<0||s->word_present>1
            ||!cycle_score(s->icon_score,0.0)||!cycle_score(s->icon_upper_bound,0.0)
            ||!cycle_score(s->word_iou,0.0)||!cycle_score(s->word_coverage,0.0))return -1;
        if(s->outcome==NG2_RING_TARGET||s->outcome==NG2_RING_CANDIDATE||s->icon_score>=.80
            ||s->icon_upper_bound>=.80||(s->word_iou>=.82&&s->word_coverage>=.90))hint=1;
    }
    return hint;
}
static int restart_yield_basis(const NG2Controller *p,uint64_t now){
    const NG2RestartYield *y=&p->restart_yield;
    const NG2ControllerCycleStatus *old=&y->prior;
    return y->s.enabled&&y->s.pending&&!y->s.invalid&&valid_time(now)
        &&now>=y->first_end&&now<=y->s.parent_deadline_ns&&handoff_original_bounds(p,now)
        &&old->job_id==y->s.old_job_id&&old->status==NG2_RING_OK&&old->outcome==NG2_RING_NEGATIVE
        &&old->coverage==NG2_RING_COVERAGE_COMPLETE&&!old->partial&&!old->pending&&!old->candidate_latched
        &&old->durable_ns&&old->intent_ns&&old->outcome_ns&&old->pause_capture_id
        &&old->restart_command_id==y->s.restart_command_id
        &&old->next_floor_capture_id==y->s.new_floor_capture_id
        &&p->cycle.level_id==y->s.level_id&&p->s.x==0&&p->s.y==0&&!level_inputs(p)&&!level_moves(p)
        &&p->s.inputs==y->inputs&&p->s.moves==y->moves&&p->s.restarts==y->restarts
        &&p->s.inputs<=16&&p->s.restarts<=restart_budget(p)&&!p->cycle_storage_error&&!p->cycle.candidate_latched
        &&(!p->irregular.enabled||p->irregular.stage==NG2_IRREGULAR_IDLE
            ||(p->irregular.stage==NG2_IRREGULAR_OUTCOME&&p->irregular.outcome_ns));
}
static int restart_yield_positive_hint(const NG2RingResult *result){
    int row,hint=cycle_result_positive_hint(result);
    if(hint<0)return hint;
    for(row=0;row<result->row_count;++row){
        if(result->rows[row].outcome>NG2_RING_NEGATIVE)return -1;
        if(result->rows[row].outcome==NG2_RING_TARGET||result->rows[row].outcome==NG2_RING_CANDIDATE)hint=1;
    }
    return hint;
}
static int impl_enable_restart_yield(NG2Controller *p){
    if(!p||!p->cycle_enabled||!p->irregular.enabled||p->restart_yield.s.enabled
        ||p->s.terminal||p->finish_requested||p->s.capture_count||p->have_scene||p->event_count)return 0;
    p->restart_yield.s.enabled=1;return 1;
}
static int impl_enable_continuous(NG2Controller *p,int32_t successor,uint64_t deadline){
    if(!p||p->campaign.enabled||successor<0||successor>1||!valid_time(deadline)
        ||deadline<=p->s.started_ns||deadline-p->s.started_ns>2880*SECOND)return 0;
    if(ng2_controller_enable_restart_yield(p)!=1)return 0;
    p->campaign.abi_version=1;p->campaign.struct_size=sizeof(p->campaign);
    p->campaign.enabled=1;p->campaign.successor_floor=successor;
    p->campaign.root_deadline_ns=deadline;return 1;
}
static int impl_enable_initial_restart(NG2Controller *p){
    if(!p||!p->cycle_enabled||!p->irregular.enabled||!p->restart_yield.s.enabled
        ||p->initial_restart.configured||(p->campaign.enabled&&p->campaign.successor_floor)
        ||p->s.terminal||p->finish_requested||p->s.capture_count||p->seen_id||p->have_scene
        ||p->event_count||p->s.input_state||p->s.inputs||p->s.moves||p->s.restarts)return 0;
    p->initial_restart.configured=1;p->initial_restart.stage=NG2_INITIAL_SOURCE;return 1;
}
void ng2_controller_continuous_status(const NG2Controller *p,NG2ControllerContinuousStatus *out){
    if(!out)return;
    memset(out,0,sizeof(*out));out->abi_version=1;out->struct_size=sizeof(*out);
    if(p){*out=p->campaign;out->abi_version=1;out->struct_size=sizeof(*out);}
}
int ng2_controller_restart_yield_ready(const NG2Controller *p,uint64_t now){
    const NG2RestartYield *y;
    if(!p)return 0;
    y=&p->restart_yield;
    return restart_yield_basis(p,now)&&now>=p->last_now&&!p->s.terminal&&!p->finish_requested
        &&!p->s.input_state&&!y->pause&&!p->cycle.pending&&!p->cycle_late_worker
        &&!(y->required&~y->done)&&p->have_scene&&p->scene.state==NG2_FLOOR
        &&p->s.last_capture_start_ns<=now&&p->s.last_capture_end_ns<=now
        &&now-p->s.last_capture_start_ns<=FRESH&&p->s.last_capture_start_ns>=y->ack
        &&p->last_observed_prefix==y->s.restart_command_id
        &&p->s.last_completed_id==y->s.restart_command_id
        &&ng2_fingerprint_changed(y->fingerprint,p->scene.fingerprint)&&pause_ui_ready(p,now)
        &&restart_yield_ui_source(p,p->s.last_capture_id,p->s.last_capture_start_ns,now,0);
}
void ng2_controller_restart_yield_status(const NG2Controller *p,uint64_t now,NG2ControllerRestartYieldStatus *out){
    const NG2RestartYield *y;
    if(!out)return;
    memset(out,0,sizeof(*out));out->abi_version=1;out->struct_size=sizeof(*out);
    if(!p)return;
    y=&p->restart_yield;*out=y->s;out->abi_version=1;out->struct_size=sizeof(*out);
    out->ready=ng2_controller_restart_yield_ready(p,now);
    out->goods_processed=y->current_kind&&(y->done&y->current_kind)!=0;
    out->needs_goods=y->required&~y->done;
    out->source_capture_id=p->s.last_capture_id;out->source_start_ns=p->s.last_capture_start_ns;
    out->source_prefix=p->last_observed_prefix;
    if(y->s.enabled&&!y->s.pending&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART){
        out->old_job_id=p->cycle.job_id;out->restart_command_id=p->cycle.restart_command_id;
        out->new_floor_capture_id=p->cycle.next_floor_capture_id;
        out->new_floor_start_ns=y->first_start;out->prefix=p->cycle.restart_command_id;
    }
}
static int impl_restart_yield_goods(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2RestartYield *y;int kind;
    if(!p)return 0;
    y=&p->restart_yield;
    if(!restart_yield_basis(p,now)||now<p->last_now||p->s.terminal||p->finish_requested
        ||p->s.input_state||y->pause||p->cycle.pending||p->cycle_late_worker
        ||!valid_scene(scene)||scene->state!=NG2_FLOOR||scene->goods==NG2_GOODS_UNKNOWN
        ||!id||id>p->seen_id||id<=y->last_goods_id||id<=y->prior.capture_id
        ||!valid_time(start)||!valid_time(end)||end<=start||end>now||start<y->ack
        ||now-start>CYCLE_CAPTURE_BUDGET||prefix!=y->s.restart_command_id
        ||p->s.last_completed_id!=prefix||p->last_observed_prefix!=prefix
        ||!ng2_fingerprint_changed(y->fingerprint,scene->fingerprint))return 0;
    kind=scene->goods==NG2_GOODS_PARTIAL?1:2;
    if(y->submitted&kind)return 0;
    p->last_now=now;y->required|=kind;y->submitted|=kind;y->current_kind=kind;
    y->last_goods_id=id;y->s.goods_capture_id=id;y->s.goods_start_ns=start;y->s.permitted=0;
    /* Bind ordinary immutable DATA without installing this retained image as
     * the current UI scene, world position or motion reference. */
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,y->s.parent_deadline_ns);
    p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,y->s.parent_deadline_ns);
    p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,y->s.parent_deadline_ns);
    return 1;
}
static int impl_restart_yield_permit(NG2Controller *p,uint64_t capture,uint64_t start,uint64_t prefix,uint64_t now){
    NG2RestartYield *y;
    if(!p||!ng2_controller_restart_yield_ready(p,now)||capture!=p->s.last_capture_id
        ||start!=p->s.last_capture_start_ns||prefix!=p->last_observed_prefix)return 0;
    y=&p->restart_yield;p->last_now=now;y->s.permitted=1;
    y->permit_capture=capture;y->permit_start=start;return 1;
}
static int impl_continuous_finish(NG2Controller *p,uint64_t capture,uint64_t start,uint64_t prefix,uint64_t now){
    NG2RestartYield *y;NG2ControllerContinuousStatus proof;
    if(!p||!p->campaign.enabled||campaign_expired(p,now)||p->campaign.qualified
        ||!ng2_controller_restart_yield_ready(p,now)||p->s.input_state||p->s.current_command_id)return 0;
    y=&p->restart_yield;
    if(!y->s.permitted||y->permit_capture!=capture||y->permit_start!=start
        ||capture!=p->s.last_capture_id||start!=p->s.last_capture_start_ns
        ||prefix!=p->last_observed_prefix||prefix!=y->s.restart_command_id)return 0;
    proof=p->campaign;proof.qualified=1;proof.qualified_ns=now;
    proof.parent_deadline_ns=minimum(y->s.parent_deadline_ns,session_bound(p));
    proof.old_job_id=y->s.old_job_id;proof.restart_command_id=y->s.restart_command_id;
    proof.new_floor_capture_id=y->s.new_floor_capture_id;
    proof.source_capture_id=capture;proof.source_start_ns=start;proof.source_prefix=prefix;
    p->last_now=now;terminal(p,now,NG2_REASON_LIMIT);
    p->campaign=proof;return 1;
}
static int restart_yield_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2RestartYield *y=&p->restart_yield;
    if(!y->s.pending)return 0;
    if(!y->pause)y->s.permitted=0;
    cycle_scene(p,scene,id,start,end,prefix);
    /* A positive/failure retires budget permission, but ordinary finish may
     * still have its one ACK-known holding PAUSE to observe. Closing that
     * exact command grants neither another input nor a budget handoff. */
    if(p->s.input_state==3&&p->command.kind==NG2_ACTION_PAUSE
        &&prefix==p->command.id&&start>=p->ack_ns
        &&((y->pause&&p->command.id==y->pause)
            ||(!y->pause&&y->s.invalid&&p->finish_requested))){
        if(scene->state==NG2_FLOOR&&scene->goods!=NG2_GOODS_UNKNOWN){
            y->required|=scene->goods==NG2_GOODS_PARTIAL?1:2;
            if(y->required&~y->done)restart_yield_invalidate(p);
        }
        if(scene->state==NG2_PAUSE){
            event(p)->observed_capture_id=id;end_visual_wait(p);p->cycle.pause_capture_id=id;
            if(y->pause&&restart_yield_basis(p,now)&&!(y->required&~y->done)&&!p->cycle.pending){
                p->handoff.pause_capture_id=id;terminal(p,now,NG2_REASON_LIMIT);
            }else{restart_yield_invalidate(p);terminal(p,now,p->s.reason?p->s.reason:NG2_REASON_CAPTURE);}
        }
        return 1;
    }
    if(prefix!=y->s.restart_command_id||scene->state==NG2_PAUSE)restart_yield_invalidate(p);
    if(scene->state==NG2_FLOOR&&scene->goods!=NG2_GOODS_UNKNOWN)
        y->required|=scene->goods==NG2_GOODS_PARTIAL?1:2;
    return 1;
}
static int cycle_new_item_protects(const NG2Scene *before,const NG2Scene *after,int x,int y){
    int d;
    for(d=0;d<5;++d)
        if(tile(before,x+dx[d],y+dy[d])!=NG2_TILE_ITEM
            &&tile(after,x+dx[d],y+dy[d])==NG2_TILE_ITEM)return 1;
    return 0;
}
/* Newly visible top duplicates invalidate the old partial data result. Each
 * cell is directly supported by its unchanged, protected lower projection;
 * only its explained halo may grow. This never grants old MOVE authority. */
static int cycle_top_projection_growth(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_anchor;int i,x,left=12,right=-12,items=0;
    if(p->cycle_partial_rebind_used||!cycle_opened_partial(p,NG2_UP))return 0;
    {int far=0;if(cycle_partial_top_roles(p,scene,0,&far)&(CYCLE_TOP_ITEM|CYCLE_TOP_DATA))return 1;}
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],cx=i%23-11,cy=i/23-5;
        if(old!=next){
            if(cy!=-5||next!=NG2_TILE_ITEM
                ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT))return 0;
            if(cx<left)left=cx;
            if(cx>right)right=cx;
            ++items;
        }
        if(a->protected_cells[i]&&!scene->protected_cells[i])return 0;
        if(a->protected_cells[i]!=scene->protected_cells[i]
            &&!cycle_new_item_protects(a,scene,cx,cy))return 0;
    }
    if(items<3)return 0;
    for(x=left;x<=right;++x)
        if(tile(scene,x,-5)!=NG2_TILE_ITEM||!protected_at(scene,x,-5)
            ||tile(a,x,-4)!=NG2_TILE_ITEM||tile(scene,x,-4)!=NG2_TILE_ITEM
            ||!protected_at(a,x,-4)||!protected_at(scene,x,-4))return 0;
    return 1;
}
/* Newly exposed merchandise invalidates the old partial result. A strict
 * stationary proof may bind a fresh data job, never continue the old MOVE.
 * The old observation horizon and one-use allowance survive every bind. */
static int cycle_rebind_exposed_partial(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t prefix,uint64_t commit){
    const NG2Scene *a=&p->cycle_anchor;NG2Decision latest;NG2Motion still;int i,d,new_items=0;
    uint64_t horizon=p->cycle.continuation_deadline_ns;
    if(p->cycle_partial_rebind_used||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->cycle.pending
        ||p->s.input_state||p->cycle_partial_credit||p->cycle_framing_credit||p->cycle.candidate_latched
        ||p->finish_requested||p->s.terminal||!p->cycle.capture_id||id<=p->cycle.capture_id
        ||prefix!=p->cycle.prefix||prefix!=p->s.last_completed_id||commit>horizon
        ||a->state!=NG2_FLOOR||a->goods!=NG2_GOODS_PARTIAL
        ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_PARTIAL||!p->cycle_choice_valid
        ||!cycle_partial_choice(p,scene,&latest)||!same_choice(&p->cycle_choice,&latest))return 0;
    d=latest.direction;
    if(!cycle_opened_partial(p,d))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],x=i%23-11,y=i/23-5;
        int protection=a->protected_cells[i]!=scene->protected_cells[i];
        if(old==NG2_TILE_ITEM&&next!=NG2_TILE_ITEM)return 0;
        if(a->protected_cells[i]&&!scene->protected_cells[i])return 0;
        if(old!=next){
            if(next!=NG2_TILE_ITEM||(old!=NG2_TILE_FLOOR&&old!=NG2_TILE_GOLD)
                ||!scene->protected_cells[i])return 0;
            ++new_items;
        }
        if(old!=next||protection){
            if((abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1))return 0;
            if(protection&&!cycle_new_item_protects(a,scene,x,y))return 0;
        }
    }
    if(!new_items||!view_motion(p,a,scene,d,&still)||still.kind!=NG2_BLOCKED||still.dx||still.dy)return 0;
    p->cycle_partial_rebind_used=1;cycle_top_seen_note(p);
    cycle_latch(p,scene,commit);cycle_bind(p,scene,id,start,prefix);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,horizon);
    return 1;
}
/* A material change outside the fixed MOVE footprint retires the old
 * PARTIAL result rather than widening its static proof. The new immutable
 * source needs its own normal classification and another independent static
 * comparison. Repeated data refreshes keep the original continuation horizon;
 * they do not consume the separate one-use newly-exposed-ITEM allowance. A
 * remote goods halo may overlap a newly observed impassable GOLD wall after
 * the same opening ACK; no protected walking surface or ITEM may change. */
static int cycle_rebind_composed_upper(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    const NG2Scene *a=&p->cycle_anchor;NG2Decision latest;NG2Motion still={0};
    uint64_t parent=p->cycle.continuation_deadline_ns,hold=p->cycle.hold_started_ns,sync=p->cycle_sync_deadline;
    int i,d,new_gold=0,shielded=0,box[6];const int *wall=still_view_wall(a,box);
    if(p->upper_partial_refresh.used||p->cycle_retry_used>=2||p->cycle_retry_only
        ||p->cycle_current_active||p->cycle.pending||!p->cycle_refresh_safe
        ||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->cycle_partial_credit||p->cycle_framing_credit
        ||p->cycle_full_framing||p->cycle_full_spent||p->entry.active||p->lower.active||p->upper.active
        ||!p->cycle.partial||p->cycle.full_seen||p->cycle.candidate_latched||p->cycle_restart_unproved
        ||p->cycle_pause_attempted||p->cycle_storage_error||p->finish_requested||p->s.terminal||p->s.input_state
        ||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE||!p->cycle_choice_valid
        ||!p->cycle.capture_id||id<=p->cycle.capture_id||start<=p->cycle.capture_start_ns
        ||start<p->cycle.release_after_ns||now<end||now>start+CYCLE_CAPTURE_BUDGET
        ||!parent||now>parent||prefix!=p->cycle.prefix||prefix!=p->s.last_completed_id
        ||prefix!=p->last_observed_prefix||a->state!=NG2_FLOOR||a->goods!=NG2_GOODS_PARTIAL
        ||!cycle_exact_item_protection(a)||!cycle_partial_choice(p,scene,&latest)
        ||!same_choice(&p->cycle_choice,&latest))return 0;
    d=latest.direction;
    if(!cycle_opened_partial(p,d)||upper_side_variant(scene,d)!=2)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],x=i%23-11,y=i/23-5;
        int near=(abs(x)<=1&&abs(y)<=1)||(abs(x-dx[d])<=1&&abs(y-dy[d])<=1);
        if(a->protected_cells[i]!=scene->protected_cells[i]||(old==NG2_TILE_GOLD&&next!=old)
            ||((old==NG2_TILE_ITEM)!=(next==NG2_TILE_ITEM)))return 0;
        if(old==next)continue;
        if(cycle_partial_quiet_cell(p,a,scene,d,i,wall)){
            if(near)shielded=1;
            continue;
        }
        if(near||a->protected_cells[i]||next!=NG2_TILE_GOLD
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_DOOR))return 0;
        ++new_gold;
    }
    if(!new_gold||!shielded||!view_motion(p,a,scene,d,&still)
        ||still.kind!=NG2_BLOCKED||still.dx||still.dy)return 0;
    p->upper_partial_refresh.used=1;p->upper_partial_refresh.owner_start=p->s.started_ns;
    p->upper_partial_refresh.level=p->cycle.level_id;p->upper_partial_refresh.opening=prefix;
    p->upper_partial_refresh.job=p->cycle.job_id;p->upper_partial_refresh.capture=p->cycle.capture_id;
    p->upper_partial_refresh.prefix=prefix;p->upper_partial_refresh.parent=parent;
    p->upper_partial_refresh.hold=hold;p->upper_partial_refresh.sync=sync;
    ++p->cycle_retry_used;cycle_top_seen_note(p);
    if(p->s.last_capture_id!=id)cycle_scene(p,scene,id,start,end,prefix);
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->cycle.hold_started_ns=hold;p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,sync);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,parent);
    p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,p->cycle.continuation_deadline_ns);
    return 1;
}
static int cycle_rebind_changed_partial(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t commit){
    const NG2Scene *a=&p->cycle_anchor;NG2Decision latest;NG2Motion still;NG2ControllerEvent *e=event(p);
    uint64_t horizon=p->cycle.continuation_deadline_ns;int i,d,changed=0,top_growth,box[6];
    const int *wall=still_view_wall(a,box);
    if(cycle_rebind_composed_upper(p,scene,id,start,end,prefix,commit))return 1;
    if(!p->cycle_refresh_safe||p->cycle.pending||p->cycle.candidate_latched||p->cycle.full_seen
        ||p->cycle_pause_attempted||p->cycle_storage_error||p->cycle_restart_unproved
        ||p->cycle_framing_credit||p->cycle_full_framing||p->cycle_full_spent||p->entry.active
        ||p->finish_requested||p->s.terminal||!p->cycle.capture_id||id<=p->cycle.capture_id
        ||start<p->cycle.release_after_ns||prefix!=p->cycle.prefix||prefix!=p->s.last_completed_id
        ||!horizon||commit>horizon||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||!p->cycle.partial||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||!((p->cycle.state==NG2_CYCLE_OBSERVE_MORE&&!p->cycle_partial_credit)
            ||(p->cycle.state==NG2_CYCLE_SEARCH&&p->cycle_partial_credit))
        ||(p->s.input_state!=0&&p->s.input_state!=1)
        ||(p->s.input_state==1&&(!p->cycle_partial_credit||p->command.kind!=NG2_ACTION_MOVE
            ||!e||e->begin_ns||e->outcome))
        ||a->state!=NG2_FLOOR||a->goods!=NG2_GOODS_PARTIAL
        ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_PARTIAL||!p->cycle_choice_valid
        ||!cycle_partial_choice(p,scene,&latest)||!same_choice(&p->cycle_choice,&latest))return 0;
    d=latest.direction;
    top_growth=cycle_top_projection_growth(p,scene);
    if(top_growth)changed=1;
    else{
        /* TEST144: a top row that only contracts or returns to a classified
         * copy is not new merchandise; together with a far material change
         * the view is classified again, as the far change alone is. */
        int far=0,roles=cycle_partial_top_roles(p,scene,cycle_top_seen_mask(p),&far);
        if(roles&&!(roles&~(CYCLE_TOP_ALIAS|CYCLE_TOP_RETURN))&&far)changed=1;
        else for(i=0;i<NG2_TILE_COUNT;++i){
            if(!cycle_far_change_cell(p,a,scene,d,i,wall))return 0;
            changed|=a->tiles[i]!=scene->tiles[i];
        }
    }
    if(!changed||!view_motion(p,a,scene,d,&still)||still.kind!=NG2_BLOCKED||still.dx||still.dy)return 0;
    if(top_growth)p->cycle_partial_rebind_used=1;
    cycle_top_seen_note(p);
    if(p->s.last_capture_id!=id)cycle_scene(p,scene,id,start,end,prefix);
    cycle_latch(p,scene,commit);cycle_bind(p,scene,id,start,prefix);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,horizon);
    return 1;
}
/* A newly exposed top projection may complete one previously observed GOLD
 * rail. This is DATA geometry only: the diagonal is outside both actual
 * stepping crosses but remains inside the old refresh's 3x3 exclusion. The
 * old static/MOVE relation stays refused. The local role view is used only
 * by the existing top predicate; normal Motion sees the original Scenes. */
static int cycle_top_wall_data123(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_anchor;NG2Scene roles;NG2Decision latest;
    NG2Motion still={0};int i,k,wall=-1,items=0;
    if(a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_PARTIAL||scene->goods!=NG2_GOODS_PARTIAL
        ||a->gold_state!=scene->gold_state||!cycle_opened_partial(p,NG2_UP)
        ||!cycle_exact_item_protection(a)||!cycle_exact_item_protection(scene)
        ||!cycle_partial_choice(p,scene,&latest)||!same_choice(&p->cycle_choice,&latest)
        ||tile(a,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(a,0,-1)!=NG2_TILE_FLOOR||tile(scene,0,-1)!=NG2_TILE_FLOOR)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(old==NG2_TILE_ITEM){
            if(y!=-4||tile(a,x,-5)==NG2_TILE_ITEM||tile(scene,x,-5)!=NG2_TILE_ITEM)return 0;
            ++items;
        }
        if(old==next)continue;
        if(y==-5&&tile(a,x,-4)==NG2_TILE_ITEM)continue;
        if(wall>=0||abs(x)!=1||y!=-2||old!=NG2_TILE_UNKNOWN||next!=NG2_TILE_GOLD
            ||a->protected_cells[i]||scene->protected_cells[i]
            ||tile(a,x,-3)!=NG2_TILE_GOLD||tile(scene,x,-3)!=NG2_TILE_GOLD
            ||tile(a,x,-1)!=NG2_TILE_GOLD||tile(scene,x,-1)!=NG2_TILE_GOLD)return 0;
        wall=i;
    }
    if(wall<0||items<3)return 0;
    for(k=0;k<2;++k)for(i=0;i<5;++i){
        int at=tile_index(dx[i],dy[i]-k);
        if(at<0||a->tiles[at]!=scene->tiles[at]
            ||a->protected_cells[at]!=scene->protected_cells[at])return 0;
    }
    roles=*scene;roles.tiles[wall]=a->tiles[wall];
    if(cycle_partial_top_roles(p,&roles,0,NULL)!=CYCLE_TOP_ITEM)return 0;
    return view_motion(p,a,scene,NG2_UP,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
/* TEST144 rule 3 (received ca5cf993 after the 28b37d05 credit): while the
 * one-input empty framing credit waits for its still frame, a view that
 * changed only in the very top row (the cut sign read as goods or not) or
 * far from the step is classified again, as every other still view that
 * changed is (TEST104), within the shared DATA allowance and the TEST115
 * capture and owner guards. Both views must be the framing witness with the same UP choice;
 * the step's neighbourhoods, GOLD and the image itself must be still. The
 * new job keeps the original horizon; no input authority is carried over. */
static int cycle_rebind_framing144(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t commit){
    const NG2Scene *a=&p->cycle_anchor;NG2Decision latest;NG2Motion still={0};
    uint64_t horizon=p->cycle.continuation_deadline_ns,hold=p->cycle.hold_started_ns,sync=p->cycle_sync_deadline;
    int i,changed=0,box[6];const int *wall=still_view_wall(a,box);
    if(p->lower.active||p->upper.active||p->cycle_current_active||p->cycle_current_used||p->cycle_full_data_active
        ||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE||!p->cycle.partial
        ||prefix!=p->last_observed_prefix||p->cycle.pause_capture_id||p->cycle.durable_ns||p->cycle.intent_ns)return 0;
    if(!p->restart_yield.s.enabled||p->restart_yield.s.pending||p->cycle_retry_used>=2||p->cycle_retry_only
        ||p->seen_id!=id||p->seen_start!=start||p->seen_end!=end||commit<end||commit>start+CYCLE_CAPTURE_BUDGET
        ||!p->cycle_framing_credit||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->cycle.pending
        ||p->s.input_state||p->cycle.full_seen||p->cycle.candidate_latched||p->cycle_pause_attempted
        ||p->cycle_storage_error||p->cycle_restart_unproved||p->cycle_full_framing||p->cycle_full_spent
        ||p->entry.active||p->finish_requested||p->s.terminal||!p->cycle.capture_id
        ||id<=p->cycle.capture_id||start<p->cycle.release_after_ns
        ||prefix!=p->cycle.prefix||prefix!=p->s.last_completed_id||!horizon||commit>horizon
        ||!cycle_opened_partial(p,NG2_UP)||a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||a->goods!=NG2_GOODS_PARTIAL||scene->goods!=NG2_GOODS_PARTIAL
        ||!cycle_framing_scene_proof(a)||!cycle_framing_scene_proof(scene)
        ||!p->cycle_choice_valid||!cycle_partial_choice(p,scene,&latest)
        ||!same_choice(&p->cycle_choice,&latest))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],y=i/23-5;
        if(a->protected_cells[i]||scene->protected_cells[i]){
            /* Only the very top row, where the sign is cut, may change: the
             * goods reading there comes and goes over the ground readings.
             * The row below and every protected cell under it stay as they were. */
            int top_ok=(old==NG2_TILE_ITEM||old==NG2_TILE_UNKNOWN||old==NG2_TILE_FLOOR||old==NG2_TILE_DIRT)
                &&(next==NG2_TILE_ITEM||next==NG2_TILE_UNKNOWN||next==NG2_TILE_FLOOR||next==NG2_TILE_DIRT);
            if((old!=next||a->protected_cells[i]!=scene->protected_cells[i])&&(y!=-5||!top_ok))return 0;
            changed|=old!=next||a->protected_cells[i]!=scene->protected_cells[i];
            continue;
        }
        if(!cycle_far_change_cell(p,a,scene,NG2_UP,i,wall))return 0;
        changed|=old!=next;
    }
    if(!changed||!view_motion(p,a,scene,NG2_UP,&still)||still.kind!=NG2_BLOCKED||still.dx||still.dy)return 0;
    if(p->s.last_capture_id!=id)cycle_scene(p,scene,id,start,end,prefix);
    p->cycle_framing_credit=0;++p->cycle_retry_used;
    cycle_latch(p,scene,commit);cycle_bind(p,scene,id,start,prefix);
    /* The original owner, hold and sync are kept, as in the TEST123 rebind. */
    p->cycle.hold_started_ns=hold;
    p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,sync);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,horizon);
    p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,p->cycle.continuation_deadline_ns);
    return 1;
}
/* No old MOVE/PAUSE is rescued. One fresh immutable normal PARTIAL job
 * consumes both the shared DATA allowance and the old top-projection once,
 * keeping its original owner, hold, sync and parent instead of renewing any
 * observation/input authority. Runtime still owns the real return fence. */
static int cycle_rebind_top_wall123(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    uint64_t parent=p->cycle.continuation_deadline_ns,hold=p->cycle.hold_started_ns;
    uint64_t sync=p->cycle_sync_deadline;size_t samples=p->sample_count;
    if(!p->restart_yield.s.enabled||p->restart_yield.s.pending
        ||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->cycle.pending
        ||!p->cycle_refresh_safe||!p->cycle.partial||p->cycle.full_seen
        ||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE||p->cycle.candidate_latched
        ||p->cycle_partial_credit||p->cycle_framing_credit||p->cycle_partial_rebind_used
        ||p->cycle_retry_used>=2||p->cycle_retry_only||p->cycle_current_active||p->cycle_current_used
        ||p->cycle_full_spent||p->cycle_full_framing||p->cycle_full_data_active
        ||p->entry.active||p->lower.active||p->upper.active||p->cycle_restart_unproved
        ||p->cycle_pause_attempted||p->cycle_storage_error||p->cycle.pause_capture_id
        ||p->cycle.durable_ns||p->cycle.intent_ns||p->finish_requested||p->s.terminal
        ||p->s.input_state||p->s.current_command_id||!p->cycle.capture_id
        ||id<=p->cycle.capture_id||start<=p->cycle.capture_start_ns||start<p->cycle.release_after_ns
        ||prefix!=p->cycle.prefix||prefix!=p->s.last_completed_id||prefix!=p->last_observed_prefix
        ||p->seen_id!=id||p->seen_start!=start||p->seen_end!=end
        ||p->s.last_capture_id!=id||p->s.last_capture_start_ns!=start||p->s.last_capture_end_ns!=end
        ||memcmp(scene,&p->scene,sizeof(*scene))||now<end||now>start+CYCLE_CAPTURE_BUDGET
        ||!parent||now>parent||!cycle_top_wall_data123(p,scene))return 0;
    ++p->cycle_retry_used;p->cycle_partial_rebind_used=1;cycle_top_seen_note(p);
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->cycle.hold_started_ns=hold;
    p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,sync);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,parent);
    p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,p->cycle.continuation_deadline_ns);
    /* Keep only this owner's immutable past HUD samples, as current DATA
     * does. Old model/slot/epoch stay revoked; an independent new current
     * must add a normal sample and earn a new fit before any future MOVE. */
    clear_slots(p);clear_model(p);p->sample_count=samples;
    p->proof_capture_id=p->proof_deadline=p->preparation_epoch=0;
    return 1;
}
static void entry_box(int box[4],int left,int top,int right,int bottom){
    if(left<box[0])box[0]=left;
    if(top<box[1])box[1]=top;
    if(right>box[2])box[2]=right;
    if(bottom>box[3])box[3]=bottom;
}
static void entry_item_box(int box[4],int x,int y){
    int cx=448+36*x,cy=207+36*y;entry_box(box,cx-78,cy-86,cx+78,cy+61);
}
static int entry_potential(const NG2Scene *scene,const NG2RingResult *result,int box[4]){
    int i,k,r;box[0]=896;box[1]=414;box[2]=box[3]=0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5;
        if(scene->tiles[i]==NG2_TILE_ITEM)entry_item_box(box,x,y);
        if(scene->protected_cells[i])for(k=0;k<5;++k)entry_item_box(box,x+dx[k],y+dy[k]);
    }
    for(r=0;r<result->row_count;++r){
        const NG2RingRow *row=&result->rows[r];
        if(row->left<0||row->left>=896||row->sy<0||row->sy>=414)return 0;
        entry_box(box,row->left-112,row->sy-20,row->left+184,row->sy+52);
        for(k=0;k<3;++k){
            const NG2RingSlot *v=&row->slots[k];
            if(v->cx<0||v->cx>=896||v->sy<0||v->sy>=414)return 0;
            entry_box(box,v->cx-60,v->sy-32,v->cx+60,v->sy+115);
        }
    }
    for(k=0;k<result->partial_count;++k){
        const NG2RingSlot *v=&result->partial[k];
        if(v->cx<0||v->cx>=896||v->sy<0||v->sy>=414)return 0;
        entry_box(box,v->cx-60,v->sy-32,v->cx+60,v->sy+115);
    }
    return box[0]<box[2]&&box[1]<box[3];
}
/* UP maps old pixels downward36px. Pause's visible preimage y0..9 was
 * already old pause HUD; offscreen/HUD possibilities stay unknown. */
static int entry_preserves(const int box[4],int shifted){
    return box[0]>=143&&box[2]<=663&&box[1]<box[3]&&box[3]+shifted+36<=315;
}
static int entry_local(const NG2Controller *p,const NG2Scene *scene){
    int side=p->entry.side,n=p->entry.moves;
    return p->entry.valid&&p->entry.level==p->cycle.level_id
        &&scene->state==NG2_FLOOR&&(scene->goods==NG2_GOODS_PARTIAL||scene->goods==NG2_GOODS_VISIBLE)
        &&actual_gold(scene)&&cycle_exact_item_protection(scene)
        &&tile(scene,0,0)==NG2_TILE_FLOOR&&!protected_at(scene,0,0)
        &&tile(scene,0,-1)==NG2_TILE_FLOOR&&!protected_at(scene,0,-1)
        &&tile(scene,side,-3+n)==NG2_TILE_GOLD&&tile(scene,side,-2+n)==NG2_TILE_GOLD
        &&tile(scene,side,-1+n)==NG2_TILE_GOLD&&tile(scene,-side,-1+n)==NG2_TILE_GOLD;
}
static int entry_identity(const NG2Controller *p){
    size_t i;
    if(!p->entry.valid||p->entry.level!=p->cycle.level_id||p->entry.inputs!=p->entry.moves
        ||p->cycle.job_id!=p->entry.job||p->cycle.capture_id!=p->entry.capture
        ||p->cycle.prefix!=p->entry.prefix||p->s.last_completed_id!=p->entry.prefix
        ||p->last_observed_prefix!=p->entry.prefix)return 0;
    if(!p->entry.inputs)return p->entry.prefix==p->entry.opening&&last_ack_opened_gate(p,NG2_UP);
    if(p->entry.prefix!=p->entry.last_move)return 0;
    for(i=0;i<p->event_count;++i){
        const NG2ControllerEvent *e=&p->events[i];
        if(e->command.id==p->entry.last_move)return e->command.kind==NG2_ACTION_MOVE
            &&e->command.direction==NG2_UP&&e->outcome==2&&e->motion==NG2_MOVED&&!e->dx&&e->dy== -1
            &&e->observed_capture_id==p->entry.moved_capture;
    }
    return 0;
}
static int entry_result_safe(const NG2RingResult *result){
    int r,k;
    if(result->outcome!=NG2_RING_UNKNOWN||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||(result->partial_safe_no_positive&&!result->row_count&&!result->partial_count))return 0;
    for(r=0;r<result->row_count;++r)for(k=0;k<3;++k)
        if(!cycle_binary_no_positive(&result->rows[r].slots[k])
            ||result->rows[r].slots[k].icon_upper_bound>=.80)return 0;
    for(k=0;k<result->partial_count;++k)if(!cycle_binary_no_positive(&result->partial[k])
        ||result->partial[k].icon_upper_bound>=.80)return 0;
    return 1;
}
/* An assessment may retire only its own still-unbegun PAUSE reservation.
 * The cached MOVE history was already captured at FULL bind, before reserve
 * overwrote before/command; a retired PAUSE never supplies that history. */
static int cycle_data_prepared_pause(const NG2Controller *p){
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    return p->s.input_state==1&&e&&p->command.kind==NG2_ACTION_PAUSE
        &&e->command.id==p->command.id&&e->command.kind==NG2_ACTION_PAUSE
        &&!e->begin_ns&&!e->end_ns&&!e->outcome
        &&e->command.source_capture_id==p->command.source_capture_id
        &&p->command.source_capture_id==p->cycle.capture_id
        &&p->cycle.pause_source_capture_id==p->cycle.capture_id
        &&p->s.last_completed_id==p->cycle.prefix&&p->last_observed_prefix==p->cycle.prefix;
}
static void cycle_data_yield_pause(NG2Controller *p,uint64_t now){
    if(!cycle_data_prepared_pause(p)
        ||p->cycle.pause_capture_id||p->cycle.durable_ns||p->cycle.intent_ns
        ||p->entry.active||p->lower.active||p->upper.active||p->cycle.partial||!p->cycle.full_seen
        ||p->cycle.candidate_latched||p->cycle_restart_unproved||p->cycle_storage_error
        ||p->finish_requested||p->s.terminal||p->restart_yield.s.pending
        ||p->cycle_full_spent||p->cycle_full_framing||p->cycle_full_data_active
        ||p->cycle_retry_used>=2||(p->cycle_retry_blocked&5)
        ||now>p->cycle.continuation_deadline_ns||!cycle_retry_source_qualified(&p->cycle_anchor)
        ||(p->cycle_retry_only&&!p->cycle_retry_data))return;
    not_sent(p,now,NG2_REASON_GOODS);p->cycle_pause_attempted=0;p->cycle.pause_source_capture_id=0;
}
static int cycle_data_retry_wait(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    if(result->status!=NG2_RING_OK||!entry_result_safe(result)
        ||(!result->row_count&&!result->partial_count)||cycle_result_positive_hint(result)!=0
        ||(p->cycle_retry_only&&!p->cycle_retry_data)||!cycle_retry_basis(p,now,1))return 0;
    if(!p->cycle_retry_only){
        p->cycle_retry_only=p->cycle_retry_data=1;p->cycle_retry_parent=p->cycle.continuation_deadline_ns;
        p->cycle_retry_hold=p->cycle.hold_started_ns;p->cycle_retry_source=p->cycle_anchor;
        p->cycle_retry_prefix=p->cycle.prefix;p->cycle_retry_level=p->cycle.level_id;
    }
    /* Only a transient unclassified frame may be forgotten after an on-time
     * safe normal result. Hard classified/source invalidation is sticky. */
    p->cycle_retry_blocked&=5;p->cycle_retry_waiting=1;p->cycle.pending=0;
    p->cycle.status=NG2_RING_OK;p->cycle.outcome=NG2_RING_UNKNOWN;
    p->cycle.assessment_ns=now;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;
    if(p->cycle_queued_valid&&p->cycle.queued_prefix==p->cycle_retry_prefix
        &&now<=p->cycle.queued_capture_start_ns+CYCLE_CAPTURE_BUDGET
        &&cycle_retry_data_relation(p,&p->cycle_queued_scene)){
        NG2Scene queued=p->cycle_queued_scene;
        uint64_t id=p->cycle.queued_capture_id,start=p->cycle.queued_capture_start_ns,prefix=p->cycle.queued_prefix;
        cycle_retry_bind(p,&queued,id,start,prefix,now);
    }
    return 1;
}
/* A data-only replacement after a hard old-source rejection owns a separate
 * immutable epoch. Runtime may queue it inside the old callback, but its
 * existing drain-token fence must precede actual worker dispatch and UI. */
static void cycle_current_bind(NG2Controller *p,const NG2Scene *source,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now,int partial){
    uint64_t hold=p->cycle.hold_started_ns,parent=p->cycle.continuation_deadline_ns;
    uint64_t sync=p->cycle_sync_deadline,ordinal=0;size_t samples=p->sample_count,i;
    for(i=0;i<p->event_count;++i)if(p->events[i].command.kind==NG2_ACTION_MOVE
        &&p->events[i].command.ordinal>ordinal)ordinal=p->events[i].command.ordinal;
    /* Callers qualify the exact old definitely-unbegun ticket before any
     * identity changes. No begun MOVE or ambiguous synth reaches this bind. */
    if(p->s.input_state==1)not_sent(p,now,NG2_REASON_GOODS);
    p->cycle_current_partial=partial;
    if(partial==1)memcpy(p->cycle_current_potential,p->cycle_anchor.protected_cells,NG2_TILE_COUNT);
    else memset(p->cycle_current_potential,0,NG2_TILE_COUNT);
    ++p->cycle_retry_used;p->cycle_current_used=1;p->cycle_current_active=1;
    p->cycle_current_invalid=p->cycle_current_proofs=0;
    p->cycle_current_source=*source;p->cycle_current_id=id;p->cycle_current_start=start;
    p->cycle_current_end=end;p->cycle_current_prefix=prefix;p->cycle_current_level=p->cycle.level_id;
    p->cycle_current_parent=parent;p->cycle_current_sync=sync;p->cycle_current_ordinal=ordinal;
    p->cycle_current_proof_id=p->cycle_current_proof_end=0;
    cycle_latch(p,source,now);cycle_bind(p,source,id,start,prefix);
    p->cycle_current_job=p->cycle.job_id;p->cycle_up_history=0;
    p->cycle.hold_started_ns=hold;
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,parent);
    p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,p->cycle.continuation_deadline_ns);
    p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,sync);
    clear_slots(p);clear_model(p);p->sample_count=samples;
    p->proof_capture_id=p->proof_deadline=0;p->preparation_epoch=0;
}
/* A latest FULL image may be classified without declaring its old comparison
 * zero. The exact observed offer projection protects unseen/extra goods and
 * the player's five-cell neighborhood; this predicate grants DATA only. */
static int cycle_current_data_scene(const NG2Scene *scene){
    NG2RingRow row;int i,count=0,left=12,ay=6;
    if(!cycle_retry_source_qualified(scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(scene->tiles[i]==NG2_TILE_ITEM){
        int x=i%23-11,y=i/23-5;
        if(ay!=6&&ay!=y)return 0;
        ay=y;if(x<left)left=x;++count;
    }
    if(count!=3)return 0;
    memset(&row,0,sizeof(row));row.left=448+36*left;row.sy=159+36*ay;
    return cycle_observed_shop_scene(scene,&row,-1);
}
static int cycle_current_data_pair(const NG2Scene *a,const NG2Scene *b){
    int i;
    if(!cycle_current_data_scene(a)||!cycle_current_data_scene(b)
        ||a->gold_state!=b->gold_state)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=b->tiles[i],x=i%23-11,y=i/23-5;
        if(a->protected_cells[i]!=b->protected_cells[i])return 0;
        if(old==latest)continue;
        if(a->protected_cells[i]||abs(x)+abs(y)<=1
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE
                &&latest!=NG2_TILE_DIRT&&latest!=NG2_TILE_GOLD))return 0;
    }
    return 1;
}
/* TEST139: the first post-ACK FULL may still be settling. One offer's price
 * cell can then be unclassified (the existing red_slot shape) and become
 * positive FLOOR in the next, complete image. Like the same-shop pair above,
 * this grants only a new DATA epoch on that later image; no MOVE, zero or
 * old certificate is inherited from the earlier one. */
static int cycle_current_reveal_pair139(const NG2Scene *a,const NG2Scene *b){
    NG2RingRow row;int i,left=12,ay=6,reveal=-1;
    if(!cycle_current_data_scene(b)||!cycle_retry_source_qualified(a)
        ||a->gold_state!=b->gold_state)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(b->tiles[i]==NG2_TILE_ITEM){
        int x=i%23-11;ay=i/23-5;if(x<left)left=x;
    }
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=b->tiles[i],x=i%23-11,y=i/23-5;
        if(a->protected_cells[i]!=b->protected_cells[i])return 0;
        if(old==latest)continue;
        if(abs(x)+abs(y)<=1)return 0;
        if(a->protected_cells[i]){
            if(old!=NG2_TILE_UNKNOWN||latest!=NG2_TILE_FLOOR||y!=ay+1
                ||x<left||x>left+2||reveal>=0)return 0;
            reveal=x-left;
        }else if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR&&latest!=NG2_TILE_STONE
                &&latest!=NG2_TILE_DIRT&&latest!=NG2_TILE_GOLD))return 0;
    }
    if(reveal<0)return 0;
    memset(&row,0,sizeof(row));row.left=448+36*left;row.sy=159+36*ay;
    return cycle_observed_shop_scene(a,&row,reveal);
}
static int cycle_current_data_unissued(const NG2Controller *p){
    return p->cycle_full_spent&&p->cycle_full_framing==1&&p->cycle_full_source_valid
        &&!p->cycle_full_data_active&&(p->cycle_full_choice.direction==NG2_LEFT
            ||p->cycle_full_choice.direction==NG2_RIGHT)
        &&p->cycle_full_source_id==p->cycle.capture_id
        &&p->cycle_full_source_start==p->cycle.capture_start_ns
        &&p->cycle_full_source_prefix==p->cycle.prefix
        &&p->cycle_full_parent==p->cycle.continuation_deadline_ns
        &&!memcmp(&p->cycle_full_source,&p->cycle_anchor,sizeof(p->cycle_anchor))
        &&p->cycle.status==NG2_RING_OK&&p->cycle.outcome==NG2_RING_UNKNOWN
        &&p->cycle.coverage==NG2_RING_COVERAGE_INCOMPLETE;
}
/* One nonwalking cardinal halo can expose positive DIRT while the same
 * complete offer projection stays protected. This relation grants only a
 * new DATA epoch; the old FULL movement/material proof remains refused. */
static int cycle_current_halo_data122(const NG2Controller *p,const NG2Scene *a,const NG2Scene *b,int d){
    NG2Motion still={0};int i,k,halo=0;
    if((d!=NG2_LEFT&&d!=NG2_RIGHT)||!cycle_current_data_scene(a)
        ||!cycle_current_data_scene(b)||a->gold_state!=b->gold_state)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=b->tiles[i],x=i%23-11,y=i/23-5,neighbor=0;
        if(a->protected_cells[i]!=b->protected_cells[i])return 0;
        if(old==latest)continue;
        if(abs(x)+abs(y)<=1||abs(x-dx[d])+abs(y)<=1)return 0;
        if(a->protected_cells[i]){
            if(old!=NG2_TILE_UNKNOWN||latest!=NG2_TILE_DIRT)return 0;
            for(k=1;k<=4;++k)neighbor|=tile(a,x+dx[k],y+dy[k])==NG2_TILE_ITEM
                &&tile(b,x+dx[k],y+dy[k])==NG2_TILE_ITEM;
            if(!neighbor||++halo>1)return 0;
        }else if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_STONE&&old!=NG2_TILE_DIRT)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR
                &&latest!=NG2_TILE_STONE&&latest!=NG2_TILE_DIRT))return 0;
    }
    return halo==1&&view_motion(p,a,b,d,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
static NG2TransferredView124 cycle_transferred_capture124(const NG2Controller *p,
    const NG2RingResult *result,int unissued,uint64_t now,int *direct){
    NG2TransferredView124 t={0};NG2Decision earned={0};const NG2Decision *c=&p->cycle_full_choice;
    int kind;
    *direct=0;
    if(p->s.input_state||p->cycle_pause_attempted||p->cycle_retry_only
        ||p->cycle_retry_data||p->cycle_retry_waiting||p->cycle_full_data_active
        ||p->cycle_current_used||p->cycle_current_active)return t;
    if(!unissued){
        /* The callback may reach DATA before the existing full_admit arm.
         * Qualify that very same right on the untouched old context; NULL
         * callers and paths intercepted before full_admit cannot earn it. */
        if(!result||p->cycle_full_spent||p->cycle_full_framing
            ||result->status!=NG2_RING_OK||result->outcome!=NG2_RING_UNKNOWN
            ||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE||!entry_result_safe(result)
            ||cycle_result_positive_hint(result)!=0
            ||!(kind=cycle_full_admit(p,result,&earned)))return t;
        c=&earned;
    }else kind=p->cycle_full_direct172?2:1;
    if((c->direction!=NG2_LEFT&&c->direction!=NG2_RIGHT)||c->reason!=5
        ||c->target_x!=dx[c->direction]||c->target_y||c->obstacle!=NG2_TILE_FLOOR
        ||!p->cycle.continuation_deadline_ns||now>=p->cycle.continuation_deadline_ns
        ||(unissued&&(!p->cycle_full_parent||now>=p->cycle_full_parent)))return t;
    t.stage=1;t.owner=p->s.started_ns;t.level=p->cycle.level_id;
    t.old_job=p->cycle.job_id;t.old_capture=p->cycle.capture_id;t.old_start=p->cycle.capture_start_ns;
    t.prefix=p->cycle.prefix;t.P=p->cycle.continuation_deadline_ns;
    if(unissued)t.P=minimum(t.P,p->cycle_full_parent);
    t.hold=p->cycle.hold_started_ns;t.sync=p->cycle_sync_deadline;
    t.ordinal=unissued?p->cycle_full_old_ordinal:p->events[p->event_count-1].command.ordinal;
    t.inputs=p->s.inputs;t.moves=p->s.moves;t.restarts=p->s.restarts;t.choice=*c;
    *direct=kind==2;
    return t;
}
static int cycle_current_data_start(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    NG2Scene source;NG2TransferredView124 transferred;int unissued=cycle_current_data_unissued(p),reveal=0,direct=0;
    if(!p->restart_yield.s.enabled||p->cycle_current_used||p->cycle_current_active||p->cycle.pending
        ||p->cycle_retry_used>=2||p->cycle.partial||!p->cycle.full_seen
        ||(p->cycle_retry_only&&(p->cycle_retry_prefix!=p->cycle.prefix
            ||p->cycle_retry_level!=p->cycle.level_id
            ||p->cycle.continuation_deadline_ns>p->cycle_retry_parent))
        ||((p->cycle_full_spent||p->cycle_full_framing)&&!unissued)||p->cycle_full_data_active
        ||p->entry.active||p->lower.active||p->upper.active||p->restart_yield.s.pending
        ||p->cycle.candidate_latched||p->cycle_restart_unproved||p->cycle_storage_error
        ||p->cycle.pause_capture_id||p->cycle.durable_ns||p->cycle.intent_ns
        ||p->finish_requested||p->s.terminal||p->s.input_state>1
        ||(p->s.input_state==1&&!cycle_data_prepared_pause(p))
        ||(p->cycle_pause_attempted&&!cycle_data_prepared_pause(p))
        ||p->s.last_capture_id<=p->cycle.capture_id||p->seen_id!=p->s.last_capture_id
        ||p->seen_start!=p->s.last_capture_start_ns||p->seen_end!=p->s.last_capture_end_ns
        ||p->s.last_capture_start_ns<=p->cycle.capture_start_ns
        ||p->last_observed_prefix!=p->cycle.prefix||p->s.last_completed_id!=p->cycle.prefix
        ||now<p->s.last_capture_end_ns||now>p->s.last_capture_start_ns+CYCLE_CAPTURE_BUDGET
        ||!p->cycle.continuation_deadline_ns||now>=p->cycle.continuation_deadline_ns
        ||(!cycle_current_data_pair(&p->cycle_anchor,&p->scene)
            &&!(reveal=!unissued&&cycle_current_reveal_pair139(&p->cycle_anchor,&p->scene))
            &&(!unissued||!cycle_current_halo_data122(p,&p->cycle_anchor,&p->scene,
                p->cycle_full_choice.direction))))return 0;
    if(result){
        if(!(p->cycle_retry_blocked&(result->outcome==NG2_RING_NEGATIVE?1:5))||cycle_result_positive_hint(result)!=0
            ||(result->outcome!=NG2_RING_NEGATIVE
                &&(!entry_result_safe(result)||(!result->row_count&&!result->partial_count))))return 0;
    }else if((!unissued&&(!p->cycle_retry_only||!p->cycle_retry_data||!p->cycle_retry_waiting))
        ||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->cycle.status!=NG2_RING_OK
        ||p->cycle.outcome!=NG2_RING_UNKNOWN)return 0;
    transferred=cycle_transferred_capture124(p,result,unissued,now,&direct);
    /* TEST139: the revealed price cell only re-reads goods. An original ACK
     * that may still prove its move, and the one observation that TEST124
     * hands over, are not consumed by this DATA-only relation. */
    if(reveal&&transferred.stage)return 0;
    if(transferred.stage)p->cycle_full_spent=1;
    source=p->scene;
    cycle_current_bind(p,&source,p->s.last_capture_id,p->s.last_capture_start_ns,
        p->s.last_capture_end_ns,p->cycle.prefix,now,2);
    if(transferred.stage){
        transferred.job=p->cycle_current_job;transferred.capture=p->cycle_current_id;
        transferred.start=p->cycle_current_start;transferred.end=p->cycle_current_end;
        transferred.data_used=p->cycle_retry_used;p->transferred_view124=transferred;
        p->transferred_direct172=direct;
    }
    /* Only the retired old source carried these flags. New mode2 has its own
     * immutable job and sticky validation, and never grants UP credit. */
    p->cycle_retry_only=p->cycle_retry_data=p->cycle_retry_waiting=p->cycle_retry_blocked=0;
    p->cycle_full_framing=p->cycle_full_source_valid=p->cycle_full_data_active=0;
    return 1;
}
static int cycle_current_start(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    uint64_t id,start,end,prefix;
    NG2Scene source;
    if(!p->restart_yield.s.enabled||p->cycle_current_used||p->cycle_current_active
        ||!(p->cycle_retry_blocked&(result->outcome==NG2_RING_NEGATIVE?1:5))
        ||p->cycle_retry_only||p->cycle_full_spent||p->cycle_full_framing||p->cycle_full_data_active
        ||p->cycle_retry_used>=2||p->cycle.partial||!p->cycle.full_seen
        ||p->entry.active||p->lower.active||p->upper.active||p->restart_yield.s.pending
        ||p->cycle.candidate_latched||p->cycle_restart_unproved||p->cycle_storage_error
        ||p->cycle.pause_capture_id||p->cycle.durable_ns||p->cycle.intent_ns
        ||p->finish_requested||p->s.terminal||p->s.input_state>1
        ||(p->s.input_state==1&&!cycle_data_prepared_pause(p))
        ||(p->cycle_pause_attempted&&!cycle_data_prepared_pause(p))
        ||!entry_result_safe(result)||cycle_result_positive_hint(result)!=0
        ||!cycle_current_up_layout(&p->cycle_anchor,result)
        ||!cycle_full_up_local(&p->scene)||p->s.last_capture_id<=p->cycle.capture_id
        ||p->seen_id!=p->s.last_capture_id||p->seen_start!=p->s.last_capture_start_ns
        ||p->seen_end!=p->s.last_capture_end_ns
        ||p->s.last_capture_start_ns<=p->cycle.capture_start_ns
        ||p->last_observed_prefix!=p->cycle.prefix||p->s.last_completed_id!=p->cycle.prefix
        ||now<p->s.last_capture_end_ns||now>p->s.last_capture_start_ns+CYCLE_CAPTURE_BUDGET
        ||!p->cycle.continuation_deadline_ns||now>p->cycle.continuation_deadline_ns)return 0;
    source=p->scene;id=p->s.last_capture_id;start=p->s.last_capture_start_ns;
    end=p->s.last_capture_end_ns;prefix=p->cycle.prefix;
    /* Check and retire against the OLD capture before any identity changes.
     * Begun/ACK/unknown input is never reinterpreted as an unsent PAUSE. */
    cycle_current_bind(p,&source,id,start,end,prefix,now,0);
    return 1;
}
/* The original empty framing source may expose a stable lower projection
 * after its clipped top duplicate disappears. This is a new DATA source,
 * never an alias exception for the invalid old MOVE/negative identity. */
static int cycle_current_partial_transition(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_anchor;NG2Decision latest;NG2Motion still={0};
    int i,x,left=12,right=-12,items=0;
    if(!cycle_framing_scene(a)||!cycle_corridor_scene(a)||cycle_framing_scene(scene)
        ||!cycle_corridor_scene(scene)||a->gold_state!=scene->gold_state
        ||!cycle_exact_item_protection(a)||!cycle_exact_item_protection(scene)
        ||!cycle_opened_partial(p,NG2_UP)||!cycle_partial_choice(p,scene,&latest)
        ||!same_choice(&p->cycle_choice,&latest))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],y=i/23-5;
        if(old==NG2_TILE_ITEM&&y!=-5&&y!=-4)return 0;
        if(next==NG2_TILE_ITEM&&y!=-4)return 0;
        if(y==-4){
            if((old==NG2_TILE_ITEM)!=(next==NG2_TILE_ITEM))return 0;
            if(old==NG2_TILE_ITEM){x=i%23-11;if(x<left)left=x;if(x>right)right=x;++items;}
        }
    }
    if(items<3||right-left+1!=items||left<=-11||right>=11)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],x=i%23-11,y=i/23-5;
        int top=y==-5&&x>=left&&x<=right,margin=y==-5&&(x==left-1||x==right+1);
        if(top){
            if(old!=NG2_TILE_ITEM||!a->protected_cells[i]||!scene->protected_cells[i]
                ||(next!=NG2_TILE_UNKNOWN&&next!=NG2_TILE_FLOOR&&next!=NG2_TILE_DIRT&&next!=NG2_TILE_GOLD))return 0;
            if(next==NG2_TILE_GOLD&&(tile(scene,x,-3)!=NG2_TILE_GOLD
                ||tile(scene,x,-2)!=NG2_TILE_GOLD||tile(scene,x,-1)!=NG2_TILE_GOLD))return 0;
        }else{
            if(old!=next)return 0;
            if(a->protected_cells[i]!=scene->protected_cells[i]
                &&!(margin&&a->protected_cells[i]&&!scene->protected_cells[i]))return 0;
        }
    }
    /* Keep the old potential mask in both actual stepping crosses. */
    for(i=0;i<5;++i){
        if(protected_route_cell(a,scene,dx[i],dy[i])
            ||protected_route_cell(scene,a,dx[i],dy[i])
            ||protected_route_cell(a,scene,dx[i],dy[i]-1)
            ||protected_route_cell(scene,a,dx[i],dy[i]-1))return 0;
    }
    return view_motion(p,a,scene,NG2_UP,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
static int cycle_current_partial_start(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2Scene source;const NG2ControllerEvent *e=event(p);
    int credited=p->cycle_partial_credit&&p->cycle.state==NG2_CYCLE_SEARCH;
    int unsent=credited&&p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE
        &&p->command.direction==NG2_UP&&p->command.source_capture_id>=p->cycle.capture_id
        &&p->s.current_command_id==p->command.id&&e
        &&!memcmp(&e->command,&p->command,sizeof(p->command))&&!e->begin_ns&&!e->outcome;
    if(!p->restart_yield.s.enabled||p->cycle_current_used||p->cycle_current_active
        ||p->cycle_retry_only||p->cycle_retry_used>=2||p->cycle_full_spent||p->cycle_full_framing
        ||p->cycle_full_data_active||p->entry.active||p->lower.active||p->upper.active
        ||!p->cycle_framing_credit||p->cycle.pending
        ||(!credited&&(p->cycle_partial_credit||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE))
        ||!p->cycle.partial||p->cycle.full_seen
        ||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE||p->cycle.candidate_latched
        ||p->cycle_restart_unproved||p->cycle_storage_error||p->restart_yield.s.pending
        ||p->cycle.pause_capture_id||p->cycle.durable_ns||p->cycle.intent_ns
        ||p->finish_requested||p->s.terminal||p->s.input_state>1
        ||(p->s.input_state==1&&!unsent&&!cycle_data_prepared_pause(p))
        ||(p->cycle_pause_attempted&&!cycle_data_prepared_pause(p))
        ||id<=p->cycle.capture_id||start<p->cycle.release_after_ns||start<=p->cycle.capture_start_ns
        ||prefix!=p->cycle.prefix||prefix!=p->s.last_completed_id||prefix!=p->last_observed_prefix
        ||p->seen_id!=id||p->seen_start!=start||p->seen_end!=end
        ||now<end||now>start+CYCLE_CAPTURE_BUDGET||now>p->cycle.continuation_deadline_ns
        ||!cycle_current_partial_transition(p,scene))return 0;
    source=*scene;p->cycle_retry_blocked|=1; /* The old hard rejection stays retired. */
    if(p->s.last_capture_id!=id)cycle_scene(p,scene,id,start,end,prefix);
    cycle_current_bind(p,&source,id,start,end,prefix,now,1);return 1;
}
static int cycle_current_identity(const NG2Controller *p){
    return p->cycle_current_active&&!p->cycle_current_invalid
        &&p->cycle.job_id==p->cycle_current_job&&p->cycle.level_id==p->cycle_current_level
        &&p->cycle.capture_id==p->cycle_current_id&&p->cycle.prefix==p->cycle_current_prefix
        &&p->s.last_completed_id==p->cycle_current_prefix
        &&p->last_observed_prefix==p->cycle_current_prefix
        &&p->cycle.continuation_deadline_ns<=p->cycle_current_parent
        &&p->cycle_sync_deadline<=p->cycle_current_sync;
}
static int cycle_transferred_identity124(const NG2Controller *p){
    const NG2TransferredView124 *t=&p->transferred_view124;
    return t->stage&&cycle_current_identity(p)&&p->cycle_current_partial==2
        &&p->cycle_current_used&&p->cycle_full_spent&&t->data_used>=1&&t->data_used<=2
        &&p->cycle_retry_used==t->data_used&&p->s.started_ns==t->owner
        &&p->cycle.level_id==t->level&&p->cycle.job_id==t->job&&t->job==t->old_job+1
        &&p->cycle.capture_id==t->capture&&p->cycle.capture_start_ns==t->start
        &&p->cycle_current_end==t->end&&p->cycle.prefix==t->prefix
        &&t->capture>t->old_capture&&t->start>t->old_start
        &&p->cycle.hold_started_ns==t->hold&&p->cycle.continuation_deadline_ns<=t->P
        &&p->cycle_current_parent<=t->P&&p->cycle_current_sync<=t->sync
        &&p->s.inputs==t->inputs&&p->s.moves==t->moves&&p->s.restarts==t->restarts
        &&!p->cycle.candidate_latched&&!p->cycle_restart_unproved&&!p->cycle_storage_error
        &&!p->cycle.pause_capture_id&&!p->cycle.durable_ns&&!p->cycle.intent_ns
        &&!p->cycle_pause_attempted&&!p->finish_requested&&!p->s.terminal
        &&!p->entry.active&&!p->lower.active&&!p->upper.active;
}
static int cycle_transferred_static124(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion,int still){
    const NG2TransferredView124 *t=&p->transferred_view124;const NG2Scene *a=&p->cycle_current_source;
    int d=t->choice.direction;
    if(t->stage<2||!cycle_transferred_identity124(p)||p->cycle_current_active!=2
        ||(d!=NG2_LEFT&&d!=NG2_RIGHT)||!same_choice(&p->cycle_full_choice,&t->choice)
        ||!p->cycle_full_source_valid||p->cycle_full_source_id!=t->capture
        ||p->cycle_full_source_start!=t->start||p->cycle_full_source_prefix!=t->prefix
        ||p->cycle_full_parent>t->P||p->cycle_full_data_active
        ||(t->stage==2?(p->s.input_state||p->s.current_command_id
            ||(p->cycle_full_framing!=1&&p->cycle_full_framing!=2)):
            (p->s.input_state!=1||p->cycle_full_framing!=3||!t->new_id
                ||p->command.id!=t->new_id||p->s.current_command_id!=t->new_id
                ||p->command.kind!=NG2_ACTION_MOVE||p->command.direction!=d)))return NG2_REVALIDATE_STATE;
    if(!cycle_full_local_proof(a,d)||!cycle_full_local_proof(scene,d)
        ||a->gold_state!=scene->gold_state||!actual_gold(scene)
        ||!same_view149(p,a,scene,d,still))return NG2_REVALIDATE_PROTECTED;
    return view_motion(p,a,scene,d,motion)&&motion->kind==NG2_BLOCKED&&!motion->dx&&!motion->dy?
        NG2_REVALIDATE_NONE:NG2_REVALIDATE_MOTION;
}
static int cycle_transferred_assess124(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    NG2TransferredView124 *t=&p->transferred_view124;const NG2Scene *s=&p->cycle_current_source;
    size_t samples;int d=t->choice.direction;
    if(t->stage!=1)return 0;
    if(!cycle_transferred_identity124(p)||now>=t->P||p->s.input_state
        ||result->status!=NG2_RING_OK||result->outcome!=NG2_RING_UNKNOWN
        ||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE||!entry_result_safe(result)
        ||cycle_result_positive_hint(result)!=0||(!result->row_count&&!result->partial_count)
        ||(d!=NG2_LEFT&&d!=NG2_RIGHT)||!cycle_full_local_proof(s,d)
        /* The edge allowance was granted to a row with the edge good beside
         * it (cycle_full_admit asks for the row); without the row this
         * reading keeps the test it always had. */
        ||!cycle_full_result_fits(result,d,p->transferred_direct172&&result->row_count>=1))goto refuse;
    for(int k=0;k<NG2_TILE_COUNT;k++)if(s->tiles[k]==NG2_TILE_ITEM) {
        int cx=448+36*(k%23-11),cy=207+36*(k/23-5);
        if(!cycle_full_roi(cx-78,cy-86,cx+78,cy+61,d))goto refuse;
    }
    t->stage=2;p->cycle_current_active=2;p->cycle_full_framing=1;p->cycle_full_choice=t->choice;
    p->cycle_full_direct172=p->transferred_direct172;
    p->cycle_full_old_ordinal=t->ordinal;p->cycle_full_source=*s;p->cycle_full_source_valid=1;
    p->cycle_full_source_id=t->capture;p->cycle_full_source_start=t->start;
    p->cycle_full_source_prefix=t->prefix;p->cycle_full_parent=p->cycle_current_parent;
    p->cycle_full_data_active=p->cycle_full_data_blocked=0;
    p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;
    samples=p->sample_count;clear_slots(p);clear_model(p);p->sample_count=samples;
    p->proof_capture_id=p->proof_deadline=0;return 1;
refuse:
    memset(t,0,sizeof(*t));return 0;
}
/* The independent current source can regain only the old top duplicates,
 * each supported by its unchanged lower ITEM and original potential mask.
 * This changes no anchor, result, DATA count or one-use observation budget.
 * Every accepted image still needs normal strict zero directly to that anchor. */
static int cycle_current_partial_top_relation(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_current_source;
    int i,left=12,right=-12,count=0,changed=0;
    if(!p->cycle_current_partial||!cycle_current_partial_local(p,a)
        ||!cycle_current_partial_local(p,scene))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(a->tiles[i]==NG2_TILE_ITEM){
        int x=i%23-11,y=i/23-5;
        if(y!=-4)return 0;
        if(x<left)left=x;
        if(x>right)right=x;
        ++count;
    }
    if(count<3||right-left+1!=count||left<=-11||right>=11)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i],x=i%23-11,y=i/23-5;
        int top=y==-5&&x>=left&&x<=right;
        int margin=y==-5&&(x==left-1||x==right+1);
        if(scene->protected_cells[i]&&!p->cycle_current_potential[i])return 0;
        if(top){
            if((old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_GOLD)
                ||(latest!=old&&latest!=NG2_TILE_ITEM)||!a->protected_cells[i]
                ||!scene->protected_cells[i]||!p->cycle_current_potential[i]
                ||tile(a,x,-4)!=NG2_TILE_ITEM||tile(scene,x,-4)!=NG2_TILE_ITEM)return 0;
            if(old==NG2_TILE_GOLD&&(tile(a,x,-3)!=NG2_TILE_GOLD
                ||tile(a,x,-2)!=NG2_TILE_GOLD||tile(a,x,-1)!=NG2_TILE_GOLD))return 0;
            changed|=old!=latest;
        }else{
            if(old!=latest)return 0;
            if(a->protected_cells[i]!=scene->protected_cells[i]
                &&!(margin&&!a->protected_cells[i]&&scene->protected_cells[i]
                    &&cycle_new_item_protects(a,scene,x,y)))return 0;
        }
    }
    return changed;
}
static int cycle_current_relation_view(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion,int still){
    const NG2Scene *a=&p->cycle_current_source;
    if(p->cycle_current_partial==2&&p->transferred_view124.stage>=2)
        return cycle_transferred_static124(p,scene,motion,still)==NG2_REVALIDATE_NONE;
    if(p->cycle_current_partial==2)
        return cycle_current_identity(p)&&cycle_current_data_pair(a,scene);
    return cycle_current_identity(p)&&scene->gold_state==a->gold_state
        &&(p->cycle_current_partial?cycle_current_partial_local(p,scene):cycle_full_up_local(scene))
        &&(same_view149(p,a,scene,NG2_UP,still)||cycle_current_partial_top_relation(p,scene))
        &&view_motion(p,a,scene,NG2_UP,motion)&&motion->kind==NG2_BLOCKED&&!motion->dx&&!motion->dy;
}
static int cycle_current_relation(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    return cycle_current_relation_view(p,scene,motion,0);
}
/* A pending FULL worker may keep its immutable DATA authority even when a
 * distant material label prevents the stronger observation-MOVE proof.
 * Downgrade only: no source/job/budget/clock changes, no UP qualification. */
static int cycle_current_keep_data(NG2Controller *p,const NG2Scene *scene,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    if(p->cycle_current_active!=1||p->cycle_current_partial!=0||!p->cycle.pending
        ||p->cycle_current_invalid||p->cycle_current_proofs||!p->cycle_current_used
        ||p->cycle_retry_used<1||p->cycle_retry_used>2||p->s.input_state
        ||p->cycle.state!=NG2_CYCLE_ASSESS||!p->cycle.worker_started_ns
        ||p->cycle.partial||!p->cycle.full_seen||p->cycle.candidate_latched
        ||p->cycle.pause_capture_id||p->cycle.durable_ns||p->cycle.intent_ns
        ||p->cycle_pause_attempted||p->cycle_storage_error||p->cycle_restart_unproved
        ||p->entry.active||p->lower.active||p->upper.active
        ||p->finish_requested||p->s.terminal||!cycle_current_identity(p)
        ||prefix!=p->cycle_current_prefix||prefix!=p->s.last_completed_id
        ||prefix!=p->last_observed_prefix||start<p->cycle_current_end
        ||start>end||end>now||now<p->cycle.worker_started_ns
        ||now>p->cycle.deadline_ns||now>p->cycle_current_parent
        ||now>start+CYCLE_CAPTURE_BUDGET
        ||!memcmp(p->cycle_current_source.tiles,scene->tiles,NG2_TILE_COUNT)
        ||!cycle_current_data_pair(&p->cycle_current_source,scene))return 0;
    p->cycle_current_partial=2;
    return 1;
}
static int cycle_current_partial_result(const NG2Controller *p,const NG2RingResult *result){
    const NG2Scene *s=&p->cycle_current_source;int i,x,y,box[4];
    if(!cycle_current_partial_local(p,s)||result->row_count
        ||(result->partial_count?result->partial_safe_no_positive!=1:result->partial_safe_no_positive!=0)
        ||!entry_potential(s,result,box)||!entry_preserves(box,0))return 0;
    for(i=0;i<result->partial_count;++i){
        const NG2RingSlot *v=&result->partial[i];
        if(!cycle_structural_cell(v->cx,448,&x)||!cycle_structural_cell(v->sy+48,207,&y)
            ||tile(s,x,y)!=NG2_TILE_ITEM)return 0;
    }
    return 1;
}
static int cycle_current_assess(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    size_t samples;
    if(p->cycle_current_active!=1)return 0;
    if(!cycle_current_identity(p)||now>p->cycle_current_parent){
        p->cycle_current_invalid=1;cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;
    }
    if(p->cycle_current_partial==2){
        if(cycle_transferred_assess124(p,result,now))return 1;
        p->cycle_current_active=0;
        if(result->outcome==NG2_RING_UNKNOWN){
            p->cycle.state=NG2_CYCLE_HELD;++p->cycle.completed_shops;return 1;
        }
        return 0;
    }
    if(result->outcome!=NG2_RING_UNKNOWN){p->cycle_current_active=0;return 0;}
    if(!entry_result_safe(result)||cycle_result_positive_hint(result)!=0
        ||(p->cycle_current_partial?!cycle_current_partial_result(p,result):
            !cycle_current_up_layout(&p->cycle_current_source,result))){
        p->cycle_current_invalid=1;cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;
    }
    p->cycle_current_active=2;p->cycle_full_spent=1;p->cycle_full_framing=1;
    memset(&p->cycle_full_choice,0,sizeof(p->cycle_full_choice));
    p->cycle_full_choice.direction=NG2_UP;p->cycle_full_choice.reason=5;
    p->cycle_full_choice.target_y= -1;p->cycle_full_choice.obstacle=NG2_TILE_FLOOR;
    p->cycle_full_old_ordinal=p->cycle_current_ordinal;
    p->cycle_full_source=p->cycle_current_source;p->cycle_full_source_valid=1;
    p->cycle_full_source_id=p->cycle_current_id;p->cycle_full_source_start=p->cycle_current_start;
    p->cycle_full_source_prefix=p->cycle_current_prefix;p->cycle_full_parent=p->cycle_current_parent;
    p->cycle_full_data_active=p->cycle_full_data_blocked=0;
    p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;
    samples=p->sample_count;clear_slots(p);clear_model(p);p->sample_count=samples;
    p->proof_capture_id=p->proof_deadline=0;return 1;
}
static int cycle_current_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2Motion still={0};int safe,validation=NG2_REVALIDATE_NONE;
    if(!p->cycle_current_active)return 0;
    if(p->cycle.candidate_latched)return 1;
    if(id<=p->cycle_current_id||start<p->cycle_current_end)return 1;
    safe=prefix==p->cycle_current_prefix&&p->s.input_state<=1
        &&now<=p->cycle_current_parent&&now<=start+CYCLE_CAPTURE_BUDGET
        &&cycle_current_relation(p,scene,&still);
    if(!safe&&cycle_current_keep_data(p,scene,start,end,prefix,now))safe=1;
    /* TEST149 (FR-149-STILL-VIEW): where the run would stop, a still view
     * whose only differences are far terrain readings is the same view. */
    if(!safe&&prefix==p->cycle_current_prefix&&p->s.input_state<=1
        &&now<=p->cycle_current_parent&&now<=start+CYCLE_CAPTURE_BUDGET
        &&cycle_current_relation_view(p,scene,&still,1))safe=1;
    if(!safe){
        validation=now>p->cycle_current_parent||now>start+CYCLE_CAPTURE_BUDGET?
            NG2_REVALIDATE_TIMING:prefix!=p->cycle_current_prefix||p->s.input_state>1?
            NG2_REVALIDATE_STATE:memcmp(p->cycle_current_source.tiles,scene->tiles,NG2_TILE_COUNT)
                ||memcmp(p->cycle_current_source.protected_cells,scene->protected_cells,NG2_TILE_COUNT)?
            NG2_REVALIDATE_PROTECTED:NG2_REVALIDATE_MOTION;
        if(!p->cycle_current_invalid){
            diagnostic_comparison(p,id,validation,&still);cycle_record_rejection(p,scene,id,validation);
        }
        p->cycle_current_invalid=1;
    }
    /* An in-flight worker retains candidate priority, even after invalidation.
     * No later image is queued as another anchor or replacement job. */
    if(p->cycle.pending)return 1;
    if(p->cycle_current_invalid){
        cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;
    }
    if(p->cycle_current_active!=2||start<p->cycle.release_after_ns
        ||(p->cycle_current_proof_id&&(id<=p->cycle_current_proof_id
            ||start<p->cycle_current_proof_end)))return 1;
    /* Freeze the independent pair at B. Later direct zero frames revalidate
     * that same anchor and may track phase; they cannot rewrite a reserved
     * framing3 ticket back to observation2 or move its proof identity. */
    if(p->cycle_current_proofs<2){
        p->cycle_current_proof_id=id;p->cycle_current_proof_end=end;
        ++p->cycle_current_proofs;p->proof_capture_id=id;
        if(p->cycle_current_proofs==2){
            p->cycle_full_framing=2;p->s.reason=NG2_REASON_NONE;p->s.phase=NG2_PHASE_SYNC;
            p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->sync_ns=p->latest_verified_ns;
            if(p->cycle_sync_deadline>=12*SECOND)
                p->sync_ns=minimum(p->sync_ns,p->cycle_sync_deadline-12*SECOND);
        }
    }
    add_sample(p,scene,id,start,end);return 1;
}
/* TEST155 (FR-155-STILL-FRAME): after the last MOVE this frame may be a
 * goods source: that step resolved and a still frame has been seen. */
static int still_ready155(const NG2Controller *p,const NG2Scene *scene){
    return !p->step_unsettled155&&!p->finish_requested&&p->s.input_state==0&&scene->state==NG2_FLOOR;
}
static void entry_unknown_hold(NG2Controller *p){
    p->entry.stage=6;p->entry.valid=0;p->cycle.state=NG2_CYCLE_HELD;
    p->cycle_queued_valid=0;
    p->s.reason=NG2_REASON_GOODS;++p->cycle.completed_shops;
}
static int entry_start(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    int side,box[4];
    if(p->entry.active||cycle_framing_scene(&p->cycle_anchor)||!cycle_corridor_scene(&p->cycle_anchor)
        ||!entry_potential(&p->cycle_anchor,result,box)||!entry_preserves(box,0))return 0;
    memset(&p->entry,0,sizeof(p->entry));p->entry.active=p->entry.valid=1;p->entry.stage=1;
    p->entry.parent=p->cycle.continuation_deadline_ns;p->entry.level=p->cycle.level_id;
    p->entry.opening=p->entry.prefix=p->cycle.prefix;p->entry.job=p->cycle.job_id;p->entry.capture=p->cycle.capture_id;
    p->entry.ordinal=p->s.last_ordinal;
    p->entry.reference=p->cycle_anchor;memcpy(p->entry.parent_box,box,sizeof(box));memcpy(p->entry.current_box,box,sizeof(box));
    for(side=-1;side<=1;side+=2)if(tile(&p->cycle_anchor,side,-3)==NG2_TILE_GOLD
        &&tile(&p->cycle_anchor,side,-2)==NG2_TILE_GOLD&&tile(&p->cycle_anchor,side,-1)==NG2_TILE_GOLD
        &&tile(&p->cycle_anchor,-side,-1)==NG2_TILE_GOLD){p->entry.side=side;break;}
    p->entry.choice.direction=NG2_UP;p->entry.choice.reason=5;p->entry.choice.target_y= -1;p->entry.choice.obstacle=NG2_TILE_FLOOR;
    p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
}
static void entry_bind(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t prefix,uint64_t now,int bridge){
    NG2Motion still={0};
    if(bridge&&(!view_motion(p,&p->entry.reference,scene,NG2_UP,&still)
        ||still.kind!=NG2_BLOCKED||still.dx||still.dy))p->entry.valid=0;
    not_sent(p,now,NG2_REASON_GOODS);clear_slots(p);
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->entry.job=p->cycle.job_id;p->entry.capture=id;p->entry.prefix=prefix;
    p->entry.stage=5;p->late_bridge163=bridge;
    if(p->entry.valid)p->entry.reference=*scene;
}
static int entry_assess(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    int box[4];
    if(!p->entry.active)return 0;
    /* A validated complete negative keeps the original durable UI protocol;
     * the entry episode cannot create or withhold that separate authority. */
    if(result->outcome==NG2_RING_NEGATIVE){p->entry.stage=6;p->entry.valid=0;return 0;}
    if(!entry_result_safe(result)||now>p->entry.parent){entry_unknown_hold(p);return 1;}
    if(p->cycle_queued_valid&&result->outcome==NG2_RING_UNKNOWN){
        NG2Scene scene=p->cycle_queued_scene;uint64_t id=p->cycle.queued_capture_id,start=p->cycle.queued_capture_start_ns,prefix=p->cycle.queued_prefix;
        p->cycle_queued_valid=0;entry_bind(p,&scene,id,start,prefix,now,1);return 1;
    }
    if(p->entry.inputs>=2||!entry_identity(p)
        ||!entry_local(p,&p->cycle_anchor)||!entry_potential(&p->cycle_anchor,result,box)
        ||!entry_preserves(p->entry.parent_box,36*p->entry.moves)||!entry_preserves(box,0)){
        entry_unknown_hold(p);return 1;
    }
    memcpy(p->entry.current_box,box,sizeof(box));p->entry.stage=1;
    p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
}
/* TEST162 (FR-161-UNSENT-REPLAN), the shop routes (entry, lower, upper).
 * While a route waits with no input in flight, a still frame that fails the
 * route's own check is not used: the route's reserved step, certainly not
 * sent, is withdrawn, no step is issued until a frame passes the same check
 * again, and the route's parent deadline still ends the wait.  A reserved
 * step whose send window passed or whose send was refused is withdrawn the
 * same way (route_withdraw162).  Steps are issued only on passing frames, so
 * every goods and protection check of the route stays as it is; the route's
 * identity (level, job, prefix, counts) must hold, and a frame that moved, is
 * not the floor, or changes the goods evidence (goods state, a protected
 * cell, an ITEM cell) ends the entry and lower routes as before.  The upper
 * route keeps its own wait (TEST124/158: the observed world) while it has no
 * step; its reserved step is withdrawn in that same world when the picture
 * did not move, and a moved picture ends it as before. */
static int route_unsent162(const NG2Controller *p,uint64_t issued){
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    return p->command.kind==NG2_ACTION_MOVE&&issued&&p->command.id==issued
        &&p->s.input_state==1&&p->s.current_command_id==issued
        &&e&&e->command.id==issued&&!e->begin_ns&&!e->outcome;
}
static int route_zero162(const NG2Controller *p,const NG2Scene *latest,int direction){
    NG2Motion still;
    memset(&still,0,sizeof(still));
    return direction>=1&&direction<=4&&p->cycle_anchor.state==NG2_FLOOR&&latest->state==NG2_FLOOR
        &&view_motion(p,&p->cycle_anchor,latest,direction,&still)
        &&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
static int route_still162(const NG2Controller *p,const NG2Scene *latest,uint64_t now,int direction,
    uint64_t parent,uint64_t level,int identity){
    return TEST162_RULES&&identity&&!p->s.terminal&&!p->finish_requested
        &&!p->cycle.pending&&level==p->cycle.level_id&&now<=parent
        &&goods_evidence_same162(&p->cycle_anchor,latest)&&route_zero162(p,latest,direction);
}
static void route_retire162(NG2Controller *p,uint64_t now,int reason){
    not_sent(p,now,reason);clear_slots(p);
    memset(&p->command,0,sizeof(p->command));p->s.current_command_id=0;
}
static int entry_static(const NG2Controller *p,const NG2Scene *scene,NG2Motion *still){
    if(!entry_identity(p)||!entry_local(p,scene)||!still_view_tiles(p,&p->cycle_anchor,scene,NG2_UP)
        ||scene->goods!=p->cycle_anchor.goods)return NG2_REVALIDATE_PROTECTED;
    if(!entry_preserves(p->entry.parent_box,36*p->entry.moves)||!entry_preserves(p->entry.current_box,0))return NG2_REVALIDATE_FLOOR;
    if(!view_motion(p,&p->cycle_anchor,scene,NG2_UP,still)||still->kind!=NG2_BLOCKED||still->dx||still->dy)return NG2_REVALIDATE_MOTION;
    return NG2_REVALIDATE_NONE;
}
static int entry_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2Motion still={0};int validation;
    if(!p->entry.active||p->entry.stage>=6)return 0;
    cycle_scene(p,scene,id,start,end,prefix);
    if(p->entry.stage==5){
        /* A current normal worker owns its immutable source until adoption.
         * FULL is queued data, never permission to discard a possible target. */
        if(p->cycle.pending&&p->cycle.partial&&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE){
            p->cycle_queued_scene=*scene;p->cycle_queued_valid=1;
            p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
            p->cycle.full_seen=1;p->s.goods=1;
        }
        return 1;
    }
    if(p->entry.stage==4){
        if(p->s.input_state==3&&p->command.id==p->entry.issued){
            NG2ControllerEvent *e=event(p);resolve_move(p,scene,id,start,end);
            if(!p->finish_requested&&p->s.input_state==0&&e&&e->motion==NG2_MOVED&&!e->dx&&e->dy== -1){
                ++p->entry.moves;p->entry.last_move=p->command.id;p->entry.moved_capture=id;p->entry.reference=*scene;
                p->still_wait155=1;
            }
        }
        if(p->still_wait155==1&&still_ready155(p,scene)){
            p->still_wait155=0;
            if(scene->goods==NG2_GOODS_UNKNOWN)cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);
            else entry_bind(p,scene,id,start,prefix,now,0);
        }
        return 1;
    }
    if(p->entry.inputs<2&&p->cycle.partial&&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE){
        /* Qualified prefix only: the prior result was already adopted. A
         * definitely-unsent ticket may retire before this new data job. */
        entry_bind(p,scene,id,start,prefix,now,1);return 1;
    }
    if(now>p->entry.parent)validation=NG2_REVALIDATE_TIMING;
    else if(id<=p->cycle.capture_id||start<p->cycle.release_after_ns)return 1;
    else validation=entry_static(p,scene,&still);
    diagnostic_comparison(p,id,validation,&still);
    if(validation&&validation!=NG2_REVALIDATE_TIMING&&p->entry.stage>=1&&p->entry.stage<=3
        &&route_still162(p,scene,now,NG2_UP,p->entry.parent,p->entry.level,entry_identity(p))
        &&(p->entry.stage!=3||route_unsent162(p,p->entry.issued))){
        if(p->entry.stage==3)route_retire162(p,now,NG2_REASON_SCREEN);
        p->entry.stage=1;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;return 1;
    }
    if(validation){cycle_record_rejection(p,scene,id,validation);cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;}
    if(p->entry.stage==1){
        clear_slots(p);p->entry.stage=2;p->cycle.state=NG2_CYCLE_SEARCH;
        p->s.reason=NG2_REASON_NONE;p->s.phase=NG2_PHASE_SYNC;p->proof_capture_id=id;
        p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->sync_ns=p->latest_verified_ns;
        if(p->cycle_sync_deadline>=12*SECOND)p->sync_ns=minimum(p->sync_ns,p->cycle_sync_deadline-12*SECOND);
    }
    add_sample(p,scene,id,start,end);return 1;
}
static int lower_local(const NG2Scene *scene){
    return scene->state==NG2_FLOOR&&(scene->goods==NG2_GOODS_PARTIAL||scene->goods==NG2_GOODS_VISIBLE)
        &&actual_gold(scene)&&cycle_exact_item_protection(scene)
        &&tile(scene,0,0)==NG2_TILE_FLOOR&&tile(scene,0,1)==NG2_TILE_FLOOR
        &&!protected_at(scene,0,0)&&!protected_at(scene,0,1);
}
/* Exact projection explains every protected point, so its observed ITEM
 * origins already contain that mask. Do not invent additional ITEMs from
 * the neighboring protection cells or omit any normal worker search union. */
static int lower_potential(const NG2Scene *scene,const NG2RingResult *result,int box[4]){
    int i,r,k;box[0]=896;box[1]=414;box[2]=box[3]=0;
    if(!entry_result_safe(result)||(!result->row_count&&!result->partial_count)
        ||(scene->goods==NG2_GOODS_VISIBLE&&result->partial_safe_no_positive)
        ||(scene->goods==NG2_GOODS_PARTIAL&&result->partial_safe_no_positive!=1))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)if(scene->tiles[i]==NG2_TILE_ITEM)
        entry_item_box(box,i%23-11,i/23-5);
    for(r=0;r<result->row_count;++r){
        const NG2RingRow *row=&result->rows[r];
        if(row->left<0||row->left>=896||row->sy<0||row->sy>=414)return 0;
        entry_box(box,row->left-112,row->sy-20,row->left+184,row->sy+52);
        for(k=0;k<3;++k){
            const NG2RingSlot *v=&row->slots[k];
            if(v->cx!=row->left+36*k||v->sy!=row->sy)return 0;
            entry_box(box,v->cx-60,v->sy-32,v->cx+60,v->sy+115);
        }
    }
    for(k=0;k<result->partial_count;++k){
        const NG2RingSlot *v=&result->partial[k];
        if(v->cx<0||v->cx>=896||v->sy<0||v->sy>=414)return 0;
        entry_box(box,v->cx-60,v->sy-32,v->cx+60,v->sy+115);
    }
    return box[0]<box[2]&&box[1]<box[3];
}
/* At x143..663, all viewport/HUD exclusions at y>=45 are bottom-closed.
 * Translating the whole potential union upward never loses an old visible
 * pixel. Its frozen remaining geometric distance must fit wholly centrally. */
static int lower_fits(const int box[4],int remaining){
    return remaining>=0&&box[0]>=143&&box[2]<=663&&box[0]<box[2]&&box[1]<box[3]
        &&box[1]-36*remaining>=45&&box[3]-36*remaining<=315;
}
static int lower_parent_fits(const NG2Controller *p){
    int box[4],remaining=p->lower.steps-p->lower.moves;
    if(!p->lower.valid||p->lower.moves<0||p->lower.moves>p->lower.inputs||p->lower.inputs>p->lower.steps)return 0;
    memcpy(box,p->lower.parent_box,sizeof(box));box[1]-=36*p->lower.moves;box[3]-=36*p->lower.moves;
    return lower_fits(box,remaining);
}
static int lower_history(const NG2Controller *p){
    const NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    return p->entrance.valid==1&&e&&e->command.id==p->cycle.prefix
        &&e->command.kind==NG2_ACTION_MOVE&&e->command.direction>=1&&e->command.direction<=4
        &&e->outcome==2&&e->begin_ns&&e->end_ns
        &&e->motion==NG2_MOVED&&e->dx==dx[e->command.direction]&&e->dy==dy[e->command.direction]
        &&e->observed_capture_id&&e->observed_capture_id<=p->cycle.capture_id
        &&e->end_ns<=p->cycle.capture_start_ns;
}
static void lower_hold(NG2Controller *p){
    /* Data classification is allowed after loss of the old world bridge.
     * Only a final UNKNOWN hold freezes that rejected MOVE qualification;
     * candidate or independently valid NEGATIVE never gets this fault. */
    if(!p->lower.valid&&p->lower.bridge_stop.source_capture_id)
        freeze_stop_detail(p,p->last_now,NG2_REASON_GOODS,&p->lower.bridge_stop);
    p->lower.stage=6;p->cycle.state=NG2_CYCLE_HELD;p->cycle_queued_valid=0;
    p->s.reason=NG2_REASON_GOODS;
}
static void lower_bind(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t prefix,uint64_t now,int bridge){
    NG2Motion still={0};
    if(bridge&&(!view_motion(p,&p->cycle_anchor,scene,NG2_DOWN,&still)
        ||still.kind!=NG2_BLOCKED||still.dx||still.dy)){
        if(p->lower.valid){
            diagnostic_comparison(p,id,NG2_REVALIDATE_MOTION,&still);
            cycle_record_rejection(p,scene,id,NG2_REVALIDATE_MOTION);
            live_stop_detail(p,&p->lower.bridge_stop);
            p->lower.bridge_stop.observed_capture_id=id;
        }
        p->lower.valid=0;
    }
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,p->lower.parent);
    p->lower.stage=5;p->late_bridge163=bridge;
}
static int lower_assess(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    NG2Decision ordinary;int box[4],remaining;
    if(result->outcome==NG2_RING_NEGATIVE){if(p->lower.active)p->lower.stage=6;return 0;}
    if(!p->lower.active){
        /* Keep a normally qualified DOWN on its existing partial path. The
         * local proof fills the last framing gap or the extra goods halo. */
        if(p->cycle.partial&&cycle_partial_choice(p,&p->cycle_anchor,&ordinary)
            &&ordinary.direction==NG2_DOWN)return 0;
        if(p->entry.active||p->cycle_full_spent||p->cycle_full_framing||p->cycle_restart_unproved
            ||p->cycle_pause_attempted||p->cycle_storage_error||p->s.input_state||p->finish_requested||!p->s.lead_confirmed
            ||!p->cycle.capture_id||p->cycle.prefix!=p->s.last_completed_id
            ||p->last_observed_prefix!=p->cycle.prefix||now>p->cycle.continuation_deadline_ns
            ||!lower_history(p)||!lower_local(&p->cycle_anchor)
            ||!lower_potential(&p->cycle_anchor,result,box)||box[3]<=315)return 0;
        remaining=(box[3]-315+35)/36;
        if(remaining>16-p->s.inputs||!lower_fits(box,remaining))return 0;
        memset(&p->lower,0,sizeof(p->lower));p->lower.active=p->lower.valid=1;p->lower.level=p->cycle.level_id;
        p->lower.steps=remaining;memcpy(p->lower.parent_box,box,sizeof(box));
        p->lower.parent=p->cycle.continuation_deadline_ns;p->lower.ordinal=p->s.last_ordinal;
    }else{
        if(!entry_result_safe(result)||now>p->lower.parent){lower_hold(p);return 1;}
        if(p->cycle_queued_valid){
            NG2Scene scene=p->cycle_queued_scene;uint64_t id=p->cycle.queued_capture_id,start=p->cycle.queued_capture_start_ns,prefix=p->cycle.queued_prefix;
            p->cycle_queued_valid=0;lower_bind(p,&scene,id,start,prefix,now,1);return 1;
        }
        remaining=p->lower.steps-p->lower.moves;
        if(remaining<=0||p->lower.inputs!=p->lower.moves||p->lower.level!=p->cycle.level_id
            ||!lower_parent_fits(p)||!lower_local(&p->cycle_anchor)||!lower_potential(&p->cycle_anchor,result,box)
            ||!lower_fits(box,remaining)){lower_hold(p);return 1;}
    }
    memcpy(p->lower.box,box,sizeof(box));p->lower.stage=1;
    p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
}
/* The lower route's own facts that no later frame can restore. */
static int lower_identity162(const NG2Controller *p){
    return p->lower.active&&p->lower.inputs==p->lower.moves&&p->lower.inputs<p->lower.steps
        &&p->lower.level==p->cycle.level_id&&lower_parent_fits(p)
        &&lower_fits(p->lower.box,p->lower.steps-p->lower.moves)
        &&p->cycle.prefix==p->s.last_completed_id&&p->last_observed_prefix==p->cycle.prefix;
}
static int lower_static(const NG2Controller *p,const NG2Scene *scene,NG2Motion *still){
    if(!lower_local(scene)||!lower_parent_fits(p)||!lower_fits(p->lower.box,p->lower.steps-p->lower.moves)
        ||p->lower.inputs!=p->lower.moves||p->lower.inputs>=p->lower.steps
        ||p->lower.level!=p->cycle.level_id
        ||p->cycle.prefix!=p->s.last_completed_id||p->last_observed_prefix!=p->cycle.prefix
        ||scene->goods!=p->cycle_anchor.goods
        ||memcmp(p->cycle_anchor.tiles,scene->tiles,NG2_TILE_COUNT)
        ||memcmp(p->cycle_anchor.protected_cells,scene->protected_cells,NG2_TILE_COUNT))return NG2_REVALIDATE_PROTECTED;
    if(!view_motion(p,&p->cycle_anchor,scene,NG2_DOWN,still)
        ||still->kind!=NG2_BLOCKED||still->dx||still->dy)return NG2_REVALIDATE_MOTION;
    return NG2_REVALIDATE_NONE;
}
static int lower_far_static(const NG2Controller *p,const NG2Scene *scene,NG2Motion *still){
    const NG2Scene *a=&p->cycle_anchor;int i,changed=0;
    if(p->lower.inputs!=p->lower.moves||p->lower.inputs>=p->lower.steps
        ||p->lower.level!=p->cycle.level_id||!lower_parent_fits(p)
        ||p->cycle.prefix!=p->s.last_completed_id||p->last_observed_prefix!=p->cycle.prefix
        ||!lower_local(scene)||scene->goods!=a->goods)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],next=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(a->protected_cells[i]!=scene->protected_cells[i]||(old==NG2_TILE_GOLD&&next!=old)
            ||((old==NG2_TILE_ITEM)!=(next==NG2_TILE_ITEM)))return 0;
        if(old==next)continue;
        if(a->protected_cells[i]||(abs(x)<=1&&y>=-1&&y<=2))return 0;
        changed=1;
    }
    return changed&&view_motion(p,a,scene,NG2_DOWN,still)&&still->kind==NG2_BLOCKED&&!still->dx&&!still->dy;
}
static int lower_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2Motion still={0};int validation;
    if(!p->lower.active||p->lower.stage>=6)return 0;
    cycle_scene(p,scene,id,start,end,prefix);
    if(p->lower.stage==5){
        if(p->cycle.pending&&p->cycle.partial&&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE){
            p->cycle_queued_scene=*scene;p->cycle_queued_valid=1;
            p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
            p->cycle.full_seen=1;p->s.goods=1;
        }
        return 1;
    }
    if(p->lower.stage==4){
        if(p->s.input_state==3&&p->command.id==p->lower.issued){
            NG2ControllerEvent *e=event(p);
            if(scene->state==NG2_UNKNOWN&&start>=p->ack_ns&&now<=p->motion_wait.deadline_ns){
                phase_failure(p,NG2_RECOVERY_VISUAL_PHASE,end,id);clear_slots(p);return 1;
            }
            resolve_move(p,scene,id,start,end);
            if(!p->finish_requested&&p->s.input_state==0&&e&&e->motion==NG2_MOVED&&!e->dx&&e->dy==1){
                ++p->lower.moves;p->still_wait155=2;
            }
        }
        if(p->still_wait155==2&&still_ready155(p,scene)){
            p->still_wait155=0;
            if(scene->goods==NG2_GOODS_UNKNOWN)lower_hold(p);
            else lower_bind(p,scene,id,start,prefix,now,0);
        }
        return 1;
    }
    if(now>p->lower.parent)validation=NG2_REVALIDATE_TIMING;
    else if(id<=p->cycle.capture_id||start<p->cycle.release_after_ns)return 1;
    else if(p->cycle.partial&&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE){
        lower_bind(p,scene,id,start,prefix,now,1);return 1;
    }else validation=lower_static(p,scene,&still);
    if(validation==NG2_REVALIDATE_PROTECTED&&lower_far_static(p,scene,&still)){
        lower_bind(p,scene,id,start,prefix,now,1);return 1;
    }
    diagnostic_comparison(p,id,validation,&still);
    if(validation&&validation!=NG2_REVALIDATE_TIMING&&p->lower.stage>=1&&p->lower.stage<=3
        &&route_still162(p,scene,now,NG2_DOWN,p->lower.parent,p->lower.level,lower_identity162(p))
        &&(p->lower.stage!=3||route_unsent162(p,p->lower.issued))){
        if(p->lower.stage==3)route_retire162(p,now,NG2_REASON_SCREEN);
        p->lower.stage=1;return 1;
    }
    if(validation){cycle_record_rejection(p,scene,id,validation);cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;}
    if(p->lower.stage==1){
        clear_slots(p);p->lower.stage=2;p->s.reason=NG2_REASON_NONE;p->s.phase=NG2_PHASE_SYNC;
        p->proof_capture_id=id;p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->sync_ns=p->latest_verified_ns;
        if(p->cycle_sync_deadline>=12*SECOND)p->sync_ns=minimum(p->sync_ns,p->cycle_sync_deadline-12*SECOND);
    }
    add_sample(p,scene,id,start,end);return 1;
}
/* This is observation authority for an originally hidden lower offer row,
 * not an absence certificate or a general route through merchandise. */
static int upper_side_variant(const NG2Scene *scene,int direction){
    int i,x,y,d,count=0,old=1,lower=1;
    if(direction!=NG2_LEFT&&direction!=NG2_RIGHT)return 0;
    d=dx[direction];
    for(i=0;i<NG2_TILE_COUNT;++i)if(scene->tiles[i]==NG2_TILE_ITEM){
        x=(i%23-11)*d;y=i/23-5;++count;
        if(y!=3||x<1||x>7)old=0;
        if(y!=4||x<3||x>7)lower=0;
    }
    if(tile(scene,d,-1)!=NG2_TILE_GOLD||tile(scene,d,1)!=NG2_TILE_GOLD)return 0;
    if(old&&count==7){
        for(y=-2;y<=1;++y)if(tile(scene,7*d,y)!=NG2_TILE_GOLD)return 0;
        for(x=4;x<=7;++x)if(tile(scene,d*x,-2)!=NG2_TILE_GOLD)return 0;
        return 1;
    }
    if(!lower||count!=5||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(scene,d,0)!=NG2_TILE_FLOOR||tile(scene,2*d,0)!=NG2_TILE_FLOOR
        ||protected_at(scene,0,0)||protected_at(scene,d,0)||protected_at(scene,2*d,0))return 0;
    for(y=-1;y<=2;++y)if(tile(scene,7*d,y)!=NG2_TILE_GOLD)return 0;
    for(x=1;x<=7;++x)if(tile(scene,d*x,-1)!=NG2_TILE_GOLD)return 0;
    return 2;
}
static int upper_potential_protected(const NG2Controller *p,int x,int y){
    if(protected_at(&p->upper.world,x,y))return 1;
    /* The finite row4 source cannot store its y5 cardinal halo. A later
     * observed mask may reveal only that direct neighbour of a known ITEM;
     * this explains protection, never a new ITEM or a walking FLOOR. */
    return p->upper.variant==2&&p->upper.row==4&&y==5
        &&tile(&p->upper.world,x,4)==NG2_TILE_ITEM;
}
static int upper_world(const NG2Controller *p,const NG2Scene *scene){
    int i,ox=p->s.x-p->upper.x,oy=p->s.y-p->upper.y;
    if(!p->upper.valid||p->upper.level!=p->cycle.level_id
        ||ox!=dx[p->upper.direction]*p->upper.horizontal||oy!=p->upper.down
        ||scene->state!=NG2_FLOOR||(scene->goods!=NG2_GOODS_PARTIAL&&scene->goods!=NG2_GOODS_VISIBLE)
        ||!actual_gold(scene)||!cycle_exact_item_protection(scene)
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||protected_at(scene,0,0))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5;
        if(scene->tiles[i]==NG2_TILE_ITEM&&tile(&p->upper.world,x+ox,y+oy)!=NG2_TILE_ITEM)return 0;
        if(scene->protected_cells[i]&&!upper_potential_protected(p,x+ox,y+oy))return 0;
        if(p->upper.world.tiles[i]==NG2_TILE_GOLD&&tile(scene,x-ox,y-oy)!=NG2_TILE_GOLD)return 0;
    }
    return 1;
}
static int upper_identity(const NG2Controller *p){
    return p->upper.active&&p->upper.valid&&p->upper.level==p->cycle.level_id
        &&p->upper.steps==(p->upper.variant==2?5:4)
        &&p->upper.parent==p->upper.allocated_parent
        &&p->upper.job==p->cycle.job_id&&p->upper.capture==p->cycle.capture_id
        &&p->upper.prefix==p->cycle.prefix&&p->s.last_completed_id==p->cycle.prefix
        &&p->last_observed_prefix==p->cycle.prefix
        &&p->upper.inputs==p->upper.horizontal+p->upper.down;
}
static int upper_direction(const NG2Controller *p){
    return p->upper.horizontal<2?p->upper.direction:p->upper.down<p->upper.steps-2?NG2_DOWN:0;
}
static int upper_projection_unit124(const NG2Controller *p){
    const NG2UpperProjection124 *q=&p->upper_projection124;size_t i;
    if(q->prefix!=q->unit.id||q->unit.kind!=NG2_ACTION_MOVE
        ||q->unit.direction!=p->upper.direction)return 0;
    for(i=0;i<p->event_count;++i){
        const NG2ControllerEvent *e=&p->events[i];
        if(e->command.id==q->unit.id)return !memcmp(&e->command,&q->unit,sizeof(q->unit))
            &&e->begin_ns&&e->end_ns>=e->begin_ns&&e->outcome==2&&e->motion==NG2_MOVED
            &&e->dx==dx[q->unit.direction]&&!e->dy&&step_frame155(e,q->prefix,q->capture);
    }
    return 0;
}
static int upper_projection_context124(const NG2Controller *p){
    const NG2UpperProjection124 *q=&p->upper_projection124;
    int n=p->upper.horizontal+p->upper.down,d=p->upper.direction;
    return q->used&&!q->invalid&&(q->active||q->armed)&&p->restart_yield.s.enabled
        &&p->upper.active&&p->upper.valid&&p->upper.variant==2&&p->upper.row==4&&p->upper.steps==5
        &&p->upper.stage<6&&!p->finish_requested&&!p->s.terminal&&!p->cycle.candidate_latched
        &&q->owner==p->s.started_ns&&q->level==p->upper.level&&q->level==p->cycle.level_id
        &&q->opening==p->upper.opening&&q->parent==p->upper.parent
        &&q->parent==p->upper.allocated_parent&&q->hold==p->upper.hold&&q->sync==p->upper.sync
        &&upper_projection_unit124(p)
        &&p->cycle.continuation_deadline_ns<=q->parent
        &&(d==NG2_LEFT||d==NG2_RIGHT)&&upper_side_variant(&p->upper.world,d)==2
        &&n>=1&&n<=5&&p->upper.inputs==n
        &&p->upper.horizontal==(n<2?n:2)&&p->upper.down==(n>2?n-2:0)
        &&p->s.x==p->upper.x+dx[d]*p->upper.horizontal&&p->s.y==p->upper.y+p->upper.down
        &&p->s.inputs==q->inputs+n-1&&p->s.moves==q->moves+n-1&&p->s.restarts==q->restarts;
}
/* The original five-cell world stays immutable. Only two additional
 * potential origins are known; every current ITEM/halo is still protected. */
static int upper_projection_world124(const NG2Controller *p,const NG2Scene *scene){
    const NG2UpperProjection124 *q=&p->upper_projection124;
    int i,ox=p->s.x-p->upper.x,oy=p->s.y-p->upper.y;
    if(!upper_projection_context124(p)||scene->state!=NG2_FLOOR
        ||(scene->goods!=NG2_GOODS_PARTIAL&&scene->goods!=NG2_GOODS_VISIBLE)
        ||!actual_gold(scene)||!cycle_exact_item_protection(scene)
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||protected_at(scene,0,0))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int x=i%23-11,y=i/23-5,index=tile_index(x+ox,y+oy);
        if(scene->tiles[i]==NG2_TILE_ITEM&&tile(&p->upper.world,x+ox,y+oy)!=NG2_TILE_ITEM
            &&(index<0||!q->potential[index]))return 0;
        if(p->upper.world.tiles[i]==NG2_TILE_GOLD&&tile(scene,x-ox,y-oy)!=NG2_TILE_GOLD)return 0;
    }
    return 1;
}
static int upper_observed_world124(const NG2Controller *p,const NG2Scene *scene){
    return upper_world(p,scene)||upper_projection_world124(p,scene);
}
static int upper_floor(const NG2Controller *p,const NG2Scene *scene){
    int d=upper_direction(p);
    return d&&upper_observed_world124(p,scene)&&tile(scene,dx[d],dy[d])==NG2_TILE_FLOOR
        &&!protected_at(scene,dx[d],dy[d]);
}
static int upper_anchor(const NG2Controller *p,int cx,int sy,int outside){
    int x,y,ox=p->s.x-p->upper.x,oy=p->s.y-p->upper.y;
    if(cx<0||cx>=896||sy<0||sy>=414
        ||!cycle_structural_cell(cx,448,&x)||!cycle_structural_cell(sy+48,207,&y))return 0;
    x+=ox;y+=oy;
    if(tile(&p->upper.world,x,y)==NG2_TILE_ITEM)return 1;
    return outside&&y==p->upper.row&&(tile(&p->upper.world,x-1,y)==NG2_TILE_ITEM
        ||tile(&p->upper.world,x+1,y)==NG2_TILE_ITEM);
}
static int upper_projection_anchor124(const NG2Controller *p,int cx,int sy,int outside){
    const NG2UpperProjection124 *q=&p->upper_projection124;int x,y,index,left,right;
    if(!upper_projection_context124(p)||cx<0||cx>=896||sy<0||sy>=414
        ||!cycle_structural_cell(cx,448,&x)||!cycle_structural_cell(sy+48,207,&y))return 0;
    x+=p->s.x-p->upper.x;y+=p->s.y-p->upper.y;index=tile_index(x,y);
    if(index>=0&&q->potential[index])return 1;
    left=tile_index(x-1,y);right=tile_index(x+1,y);
    return outside&&y==p->upper.row&&((left>=0&&q->potential[left])||(right>=0&&q->potential[right]));
}
static int upper_slot(const NG2Controller *p,const NG2RingSlot *slot,int outside){
    return cycle_binary_no_positive(slot)&&(upper_anchor(p,slot->cx,slot->sy,outside)
        ||upper_projection_anchor124(p,slot->cx,slot->sy,outside))
        &&(cycle_zero_box(slot->icon_box)||cycle_box(slot->icon_box))
        &&(slot->word_present?cycle_box(slot->word_box):cycle_zero_box(slot->word_box));
}
/* An inexact probe maximum is a bound over the normal template domain,
 * not a matched sprite. Its position may overlap HUD while still proving
 * no positive in that domain. This grants observation only, never NEGATIVE. */
static int cycle_observation_probe125(const NG2RingSlot *slot){
    const int32_t *icon=slot->icon_box,*word=slot->word_box;
    int x0,x1,y0,y1;
    if(slot->cx<0||slot->cx>=896||slot->sy<0||slot->sy>=414
        ||slot->slot||slot->kind||slot->outcome!=NG2_RING_UNKNOWN||slot->icon_score_exact
        ||slot->icon_score!=slot->icon_upper_bound||!cycle_binary_no_positive(slot)
        ||slot->non_target_id||slot->non_target_conflict||slot->ignored_container_id
        ||slot->non_target_icon_score!=0.0||slot->non_target_name_iou!=0.0
        ||slot->non_target_name_coverage!=0.0||slot->ignored_icon_score!=0.0
        ||slot->ignored_gold_iou!=0.0||slot->ignored_gold_coverage!=0.0
        ||slot->ignored_dark_iou!=0.0||slot->ignored_dark_coverage!=0.0
        ||!cycle_zero_box(slot->non_target_icon_box)||!cycle_zero_box(slot->non_target_name_box)
        ||!cycle_zero_box(slot->ignored_icon_box)
        ||!((icon[2]==32&&icon[3]==28)||(icon[2]==33&&icon[3]==28)
            ||(icon[2]==34&&icon[3]==29))
        ||icon[0]<0||icon[1]<0||icon[0]>896-icon[2]||icon[1]>414-icon[3])return 0;
    x0=slot->cx-icon[2]/2-8;if(x0<0)x0=0;
    x1=slot->cx-icon[2]/2+8;if(x1>896-icon[2])x1=896-icon[2];
    y0=slot->sy+24;y1=slot->sy+57;if(y1>414-icon[3])y1=414-icon[3];
    if(icon[0]<x0||icon[0]>x1||icon[1]<y0||icon[1]>y1)return 0;
    if(!slot->word_present)return cycle_zero_box(word)&&slot->word_iou==0.0&&slot->word_coverage==0.0;
    return word[2]==84&&word[3]==11&&cycle_box(word)
        &&word[0]>=slot->cx-60&&word[0]<=slot->cx-24
        &&word[1]>=slot->sy-20&&word[1]<=slot->sy+35;
}
static int upper_observation_result125(const NG2Controller *p,const NG2RingResult *result){
    return p->restart_yield.s.enabled&&upper_identity(p)&&p->upper.stage==5
        &&p->upper.inputs>0&&p->upper.inputs<p->upper.steps
        &&p->cycle.partial&&!p->cycle.full_seen&&!p->cycle.pending&&!p->cycle.candidate_latched
        &&!p->s.input_state&&!p->s.current_command_id&&!p->finish_requested&&!p->s.terminal
        &&p->cycle.hold_started_ns==p->upper.hold
        /* TEST141: a rebound job may shorten, never renew, the route parent. */
        &&p->cycle.continuation_deadline_ns<=p->upper.parent
        &&p->cycle.assessment_ns&&p->cycle.assessment_ns<=p->cycle.continuation_deadline_ns
        &&upper_floor(p,&p->cycle_anchor)
        &&result->abi==NG2_RING_ABI&&result->size==sizeof(*result)&&result->status==NG2_RING_OK
        &&result->outcome==NG2_RING_UNKNOWN&&result->coverage==NG2_RING_COVERAGE_INCOMPLETE
        &&result->reason<=NG2_RING_EXPOSED_TARGET_ABSENT
        &&!result->row_count&&result->partial_count>0&&result->partial_count<=NG2_RING_MAX_PARTIAL
        &&result->partial_safe_no_positive==1&&cycle_result_positive_hint(result)==0;
}
static int upper_result(const NG2Controller *p,const NG2RingResult *result){
    int r,k,virtual_cell,observation;
    if(!upper_observed_world124(p,&p->cycle_anchor))return 0;
    observation=upper_observation_result125(p,result);
    for(r=0;r<result->row_count;++r){
        const NG2RingRow *row=&result->rows[r];
        for(k=0;k<3;++k)
            if(row->slots[k].cx!=row->left+36*k||row->slots[k].sy!=row->sy
                ||!upper_slot(p,&row->slots[k],0))return 0;
    }
    for(k=0;k<result->partial_count;++k){
        const NG2RingSlot *slot=&result->partial[k];virtual_cell=0;
        for(r=0;r<result->row_count;++r)
            if(slot->sy==result->rows[r].sy&&(slot->cx==result->rows[r].left-36
                ||slot->cx==result->rows[r].left+108))virtual_cell=1;
        if(!upper_slot(p,slot,virtual_cell)&&!(observation&&cycle_observation_probe125(slot)
            &&(upper_anchor(p,slot->cx,slot->sy,virtual_cell)
                ||upper_projection_anchor124(p,slot->cx,slot->sy,virtual_cell))))return 0;
    }
    return 1;
}
/* This callback follows resolve_move's one actual unit. It arms only the
 * normal H1 DATA source, never a second generic PARTIAL movement allowance. */
static void upper_projection_arm124(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2UpperProjection124 *q=&p->upper_projection124;const NG2ControllerEvent *e=event(p);
    int d=p->upper.direction,i,count=0;NG2Entrance entered;
    if(q->used||!p->restart_yield.s.enabled||!p->upper.active||!p->upper.valid
        ||p->upper.variant!=2||p->upper.row!=4||p->upper.steps!=5||p->upper.stage!=4
        ||p->upper.inputs!=1||p->upper.horizontal!=1||p->upper.down||p->s.input_state
        ||p->s.current_command_id||p->finish_requested||p->s.terminal||p->cycle.candidate_latched
        ||p->cycle.pending||!p->cycle.partial||p->cycle.status!=NG2_RING_OK
        ||p->cycle.outcome!=NG2_RING_UNKNOWN||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||(d!=NG2_LEFT&&d!=NG2_RIGHT)||upper_side_variant(&p->upper.world,d)!=2
        ||!e||e->command.id!=p->upper.issued||e->command.id!=prefix||e->outcome!=2
        ||e->command.kind!=NG2_ACTION_MOVE||e->command.direction!=d||!e->begin_ns||!e->end_ns
        ||e->motion!=NG2_MOVED||e->dx!=dx[d]||e->dy||!step_frame155(e,prefix,id)
        ||prefix!=p->s.last_completed_id||prefix!=p->last_observed_prefix
        ||id!=p->s.last_capture_id||id!=p->seen_id||start!=p->s.last_capture_start_ns
        ||start!=p->seen_start||end!=p->s.last_capture_end_ns||end!=p->seen_end
        ||now<end||now>p->upper.parent||now>start+CYCLE_CAPTURE_BUDGET
        ||p->s.x!=p->upper.x+dx[d]||p->s.y!=p->upper.y
        ||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_PARTIAL
        ||!cycle_exact_item_protection(scene)
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||tile(scene,dx[d],0)!=NG2_TILE_FLOOR
        ||protected_at(scene,0,0)||protected_at(scene,dx[d],0)
        ||!ng2_entered_gate(&p->before,scene,d,p->upper.x,p->upper.y,NG2_MOVED,&entered)
        ||!p->entrance.valid||memcmp(&entered,&p->entrance,sizeof(entered)))return;
    for(i=0;i<NG2_TILE_COUNT;++i)if(scene->tiles[i]==NG2_TILE_ITEM){
        int x=(i%23-11)*dx[d],y=i/23-5;
        if(y!=4||x<0||x>6)return;
        ++count;
    }
    if(count!=7)return;
    memset(q,0,sizeof(*q));q->used=q->armed=1;
    q->owner=p->s.started_ns;q->level=p->upper.level;q->opening=p->upper.opening;
    q->parent=p->upper.parent;q->hold=p->upper.hold;q->sync=p->upper.sync;
    q->inputs=p->s.inputs;q->moves=p->s.moves;q->restarts=p->s.restarts;
    q->job=p->cycle.job_id+1;q->capture=id;q->start=start;q->end=end;q->prefix=prefix;q->unit=e->command;
    q->potential[tile_index(dx[d],4)]=q->potential[tile_index(2*dx[d],4)]=1;
    if(!upper_projection_world124(p,scene)){q->armed=0;q->invalid=1;}
}
static int upper_projection_assess124(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    NG2UpperProjection124 *q=&p->upper_projection124;
    if(!q->armed)return 1;
    if(!upper_projection_context124(p)||p->upper.stage!=5||p->s.input_state||p->cycle.pending
        ||p->cycle.job_id!=q->job||p->cycle.capture_id!=q->capture||p->cycle.capture_start_ns!=q->start
        ||p->cycle.prefix!=q->prefix||p->cycle.prefix!=p->s.last_completed_id
        ||p->cycle.prefix!=p->last_observed_prefix||!p->cycle.partial
        ||p->cycle.assessment_ns!=now||now<q->end||now>q->parent||now>q->start+CYCLE_CAPTURE_BUDGET
        ||result->status!=NG2_RING_OK||result->outcome!=NG2_RING_UNKNOWN
        ||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE||result->partial_safe_no_positive!=1
        ||result->row_count||result->partial_count<=0||!entry_result_safe(result)
        ||cycle_result_positive_hint(result)!=0||!upper_result(p,result)){
        q->armed=0;q->invalid=1;return 0;
    }
    q->armed=0;q->active=1;return 1;
}
/* TEST158 (FR-157-UPPER-TIME): on the phone every step after the first
 * takes two beats (TEST141). In the campaign profile both variants size
 * their parent once more, when the first step is sent: that step's target
 * plus two beats per step, which covers the last step's visual response and
 * assessment. It is never lowered, never renewed by a later step, and stays
 * inside the independent bound fixed at admission and every current sync
 * bound. The first step's own budget was already checked before this. */
static void upper_refreeze158(NG2Controller *p){
    uint64_t target=p->command.target_ns,period=p->model.period_ns,beats,bound;
    if(!p->campaign.enabled||!p->upper.active||p->upper.inputs||p->upper.steps<4||p->upper.steps>5
        ||!target||!period||!p->upper_limit158||target>=NS_LIMIT)return;
    beats=2*(uint64_t)p->upper.steps;
    if(period>(NS_LIMIT-target)/beats)return;
    bound=minimum(target+beats*period,minimum(p->upper_limit158,sync_deadline_except_upper(p)));
    if(bound>p->upper.parent)p->upper.parent=p->upper.allocated_parent=bound;
}
static void upper_hold(NG2Controller *p){
    p->upper.static_proof.valid=0;
    p->upper.stage=6;p->upper.valid=0;p->cycle.state=NG2_CYCLE_HELD;
    p->cycle_queued_valid=0;p->s.reason=NG2_REASON_GOODS;++p->cycle.completed_shops;
}
/* TEST141: the campaign cadence allocation sizes H2..D3 only. Until H1 is
 * sent, the route keeps min(parent, base+period), which equals the
 * pre-TEST141 clamped allocation, so the first input gains no extra delay. */
static uint64_t upper_budget_parent141(const NG2Controller *p){
    uint64_t old=p->upper.base_parent+p->upper.allocation_period;
    if(p->upper.inputs||!p->upper.base_parent||!p->upper.allocation_period
        ||p->upper.base_parent>=NS_LIMIT-p->upper.allocation_period)return p->upper.parent;
    return minimum(p->upper.parent,old);
}
static int upper_budget(const NG2Controller *p,uint64_t now,uint64_t target){
    uint64_t last,period=p->model.period_ns,parent=upper_budget_parent141(p);
    int remaining=p->upper.steps-p->upper.horizontal-p->upper.down;
    if(p->upper.steps<4||p->upper.steps>5||remaining<=0||remaining>p->upper.steps
        ||!ng2_beat_model_valid(&p->model)||p->beat_failed
        ||now>parent||now<p->model.last_ns||now-p->model.last_ns>FRESH)return 0;
    if(!target)target=ng2_next_target(&p->model,now,p->s.lead_ns+INITIAL_PREPARATION);
    if(!target||target>=NS_LIMIT||period>(NS_LIMIT-target)/(uint64_t)remaining)return 0;
    last=target+(uint64_t)(remaining-1)*period;
    /* Forecast the earliest visual response, not the maximum normal DATA
     * budget. Actual input/visual checks still use this parent; a pending
     * worker separately owns its unchanged source150ms/worker100ms clocks. */
    return parent>=80000000&&last<=parent-80000000;
}
static int upper_admit(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    NG2Decision choice;int i,variant;uint64_t base,allocated,period=0,independent,first;
    if(p->upper.active||p->entry.active||p->lower.active||p->cycle_full_spent||p->cycle_full_framing
        ||!p->cycle.partial||p->cycle.full_seen||!entry_result_safe(result)
        ||result->reason>NG2_RING_EXPOSED_TARGET_ABSENT
        ||result->row_count
        ||(result->partial_count?result->partial_safe_no_positive!=1:result->partial_safe_no_positive!=0)
        ||p->cycle_restart_unproved||p->cycle_pause_attempted||p->cycle_storage_error
        ||p->s.input_state||p->finish_requested||p->s.terminal||!p->s.lead_confirmed||level_moves(p)<=0
        ||p->s.inputs>12||!p->cycle.capture_id||p->cycle.prefix!=p->s.last_completed_id
        ||p->last_observed_prefix!=p->cycle.prefix||now>p->cycle.continuation_deadline_ns
        ||!cycle_partial_choice(p,&p->cycle_anchor,&choice)
        ||(choice.direction!=NG2_LEFT&&choice.direction!=NG2_RIGHT)||choice.reason!=5
        ||choice.obstacle!=NG2_TILE_FLOOR||!last_ack_opened_gate(p,choice.direction)
        ||!cycle_exact_item_protection(&p->cycle_anchor))return 0;
    for(i=0;i<result->partial_count;++i)
        if(result->partial[i].kind>NG2_RING_GENERIC_NON_TARGET)return 0;
    variant=upper_side_variant(&p->cycle_anchor,choice.direction);
    if(!variant)return 0;
    base=allocated=p->cycle.continuation_deadline_ns;
    /* Capture the independent bound before active would make sync_deadline()
     * include this route's own parent. Both variants keep it (TEST158). */
    independent=minimum(sync_deadline(p),p->cycle_sync_deadline);
    independent=minimum(independent,session_bound(p));
    if(p->s.walk_started_ns)independent=minimum(independent,p->s.walk_started_ns+45*SECOND);
    if(variant==2){
        /* This is a new five-step route allocation, never an old ticket's
         * rolling extension. */
        if(p->s.inputs>11||!ng2_beat_model_valid(&p->model)||p->beat_failed
            ||now<p->model.last_ns||now-p->model.last_ns>FRESH)return 0;
        period=p->model.period_ns;
        if(!base||!period||base>=NS_LIMIT-period)return 0;
        allocated=base+period;
        if(p->campaign.enabled){
            /* TEST141: on the phone each post-unit step returns its MOVED
             * frame, Ring job and static frame after the next beat's lead,
             * so H2..D3 take two beats each. In the campaign profile size
             * the one frozen allocation for that cadence from the first
             * forecast target: four two-beat steps after H1 plus two beats
             * for the last visual response and assessment. It is never
             * smaller than base+period, is never renewed, and keeps every
             * independent sync/session/walk clamp below. Other profiles keep
             * base+period unchanged. */
            first=ng2_next_target(&p->model,now,p->s.lead_ns+INITIAL_PREPARATION);
            if(!first||first>=NS_LIMIT||period>(NS_LIMIT-first)/UPPER_CADENCE_BEATS)return 0;
            allocated=maximum(allocated,first+UPPER_CADENCE_BEATS*period);
        }
        allocated=minimum(allocated,independent);
        if(now>allocated)return 0;
    }
    memset(&p->upper,0,sizeof(p->upper));p->upper.active=p->upper.valid=1;
    p->upper.variant=variant;p->upper.row=variant==2?4:3;p->upper.steps=variant==2?5:4;
    p->upper.direction=choice.direction;p->upper.x=p->s.x;p->upper.y=p->s.y;p->upper.world=p->cycle_anchor;
    p->upper.base_parent=base;p->upper.allocated_parent=allocated;p->upper.allocation_period=period;
    p->upper_limit158=independent;
    p->upper.parent=allocated;p->upper.hold=p->cycle.hold_started_ns;
    p->upper.sync=p->cycle_sync_deadline;p->upper.level=p->cycle.level_id;p->upper.opening=p->cycle.prefix;
    p->upper.job=p->cycle.job_id;p->upper.capture=p->cycle.capture_id;p->upper.prefix=p->cycle.prefix;
    p->upper.ordinal=p->s.last_ordinal;
    if(variant==2&&p->s.last_capture_id==p->cycle.capture_id
        &&p->s.last_capture_start_ns==p->cycle.capture_start_ns
        &&p->s.last_capture_end_ns>=p->cycle.capture_start_ns&&p->s.last_capture_end_ns<=now){
        p->upper.first_owner=p->s.started_ns;p->upper.first_level=p->cycle.level_id;
        p->upper.first_opening=p->upper.opening;
        p->upper.first_job=p->cycle.job_id;p->upper.first_capture=p->cycle.capture_id;
        p->upper.first_start=p->cycle.capture_start_ns;p->upper.first_end=p->s.last_capture_end_ns;
        p->upper.first_prefix=p->cycle.prefix;
        p->upper.first_worker=p->cycle.worker_started_ns;p->upper.first_assessment=now;
        p->upper.anchor_end=p->s.last_capture_end_ns;
    }
    /* Initial partial probes belong to the original ITEM cells themselves.
     * No row means upper_result cannot grant its later coherent-row halo. */
    if(!upper_result(p,result)||!upper_floor(p,&p->cycle_anchor)||!upper_budget(p,now,0)){
        memset(&p->upper,0,sizeof(p->upper));return 0;
    }
    /* Publish only after every admission proof, including the complete
     * route forecast. A failed admission leaves the old cycle parent intact. */
    p->cycle.continuation_deadline_ns=allocated;
    p->upper.stage=1;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
}
static void upper_bind(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,
                       uint64_t prefix,uint64_t now,int bridge){
    NG2Motion still={0};int seen=p->cycle.full_seen,d=upper_direction(p);uint64_t oldjob=p->upper.job;
    p->upper.static_proof.valid=0;
    if(!d)d=NG2_DOWN;
    if(!upper_observed_world124(p,scene)||(bridge&&(!view_motion(p,&p->cycle_anchor,scene,d,&still)
        ||still.kind!=NG2_BLOCKED||still.dx||still.dy))){
        p->upper.valid=0;if(p->upper_projection124.used)p->upper_projection124.invalid=1;
    }
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->upper.anchor_end=p->s.last_capture_id==id&&p->s.last_capture_start_ns==start
        &&p->s.last_capture_end_ns>=start?p->s.last_capture_end_ns:0;
    p->cycle.hold_started_ns=p->upper.hold;p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,p->upper.sync);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,p->upper.parent);
    p->cycle.full_seen|=seen;p->upper.job=p->cycle.job_id;p->upper.capture=id;p->upper.prefix=prefix;
    if(p->upper.variant==2){
        /* Only a genuinely new job after this route's actual unit may arm
         * another first snapshot. Material/FULL bridge1 never rearms it. */
        p->upper.first_job=0;
        if(!bridge&&p->restart_yield.s.enabled&&p->cycle.job_id>oldjob
            &&p->upper.anchor_end&&p->upper.anchor_end>=start&&p->upper.anchor_end<=now
            &&p->upper.inputs>0&&p->upper.inputs<p->upper.steps
            &&p->upper.inputs==p->upper.horizontal+p->upper.down){
            p->upper.first_owner=p->s.started_ns;p->upper.first_level=p->cycle.level_id;
            p->upper.first_opening=p->upper.opening;p->upper.first_job=p->cycle.job_id;
            p->upper.first_capture=id;p->upper.first_start=start;p->upper.first_end=p->upper.anchor_end;
            p->upper.first_prefix=prefix;p->upper.first_inputs=p->upper.inputs;
            p->upper.first_horizontal=p->upper.horizontal;p->upper.first_down=p->upper.down;
            p->upper.first_worker=p->upper.first_assessment=p->upper.first_proof=0;
        }
    }
    p->upper.stage=5;p->late_bridge163=bridge;
}
static int upper_assess(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    if(!p->upper.active)return upper_admit(p,result,now);
    if(result->outcome==NG2_RING_NEGATIVE){
        if(!p->upper.valid||!upper_result(p,result)){
            cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);return 1;
        }
        p->upper.stage=6;p->upper.valid=0;return 0;
    }
    if(!upper_projection_assess124(p,result,now)){upper_hold(p);return 1;}
    /* A queued newly FULL image still deserves a normal data job after
     * the movement cap/root expires. It can retain positives, not MOVE. */
    if(result->outcome==NG2_RING_UNKNOWN&&entry_result_safe(result)
        &&p->cycle_queued_valid&&!p->upper.rebound){
        NG2Scene scene=p->cycle_queued_scene;
        uint64_t id=p->cycle.queued_capture_id,start=p->cycle.queued_capture_start_ns,prefix=p->cycle.queued_prefix;
        p->cycle_queued_valid=0;++p->upper.rebound;upper_bind(p,&scene,id,start,prefix,now,1);return 1;
    }
    if(!p->upper.valid||!entry_result_safe(result)||!upper_result(p,result)
        ||now>p->upper.parent||p->upper.inputs>=p->upper.steps){upper_hold(p);return 1;}
    if(p->upper.variant==2&&p->restart_yield.s.enabled&&p->cycle.partial&&!p->cycle.full_seen
        &&p->upper.first_inputs>0&&!p->upper.first_worker&&!p->upper.first_assessment&&!p->upper.first_proof
        &&p->upper.first_owner==p->s.started_ns&&p->upper.first_level==p->cycle.level_id
        &&p->upper.first_opening==p->upper.opening&&p->upper.first_job==p->cycle.job_id
        &&p->upper.first_capture==p->cycle.capture_id&&p->upper.first_start==p->cycle.capture_start_ns
        &&p->upper.first_end==p->upper.anchor_end&&p->upper.first_prefix==p->cycle.prefix
        &&p->cycle.worker_started_ns>=p->upper.first_end&&p->cycle.worker_started_ns<=now){
        p->upper.first_worker=p->cycle.worker_started_ns;p->upper.first_assessment=now;
    }
    p->upper.stage=1;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
}
/* Before its first unit, V2 may keep its anchor through material flicker
 * outside both current stepping crosses. Goods, walls and protection stay
 * exact; the caller still requires normal zero directly from that anchor. */
static int upper_material_footprint122(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_anchor;int i,d=upper_direction(p),changed=0;
    if(p->upper.variant!=2||p->upper.inputs||p->upper.horizontal||p->upper.down||d<1||d>4)return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],latest=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(old==latest)continue;
        if(a->protected_cells[i]||scene->protected_cells[i]
            ||abs(x)+abs(y)<=1||abs(x-dx[d])+abs(y-dy[d])<=1
            ||(old!=NG2_TILE_UNKNOWN&&old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)
            ||(latest!=NG2_TILE_UNKNOWN&&latest!=NG2_TILE_FLOOR
                &&latest!=NG2_TILE_DIRT&&latest!=NG2_TILE_STONE))return 0;
        changed=1;
    }
    return changed;
}
/* Keep an actual unit's classified source through fully observed remote
 * palette changes. The completed prefix, not a later reservation, owns it;
 * all callers still require direct normal zero and their original clocks. */
static int upper_postunit_material125(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_anchor;const NG2ControllerEvent *unit=NULL,*latest;
    size_t n;int i,d=upper_direction(p),previous,changed=0;
    if(!p->restart_yield.s.enabled||!upper_identity(p)||p->upper.variant!=2||p->upper.row!=4
        ||(p->upper.direction!=NG2_LEFT&&p->upper.direction!=NG2_RIGHT)
        ||p->upper.stage<1||p->upper.stage>3||p->upper.rebound
        ||p->upper.inputs<1||p->upper.inputs>=p->upper.steps
        ||p->upper.horizontal!=(p->upper.inputs<2?p->upper.inputs:2)
        ||p->upper.down!=(p->upper.inputs>2?p->upper.inputs-2:0)
        ||p->cycle.pending||p->cycle_assessing||p->cycle.candidate_latched
        ||!p->cycle.partial||p->cycle.full_seen||p->cycle.status!=NG2_RING_OK
        ||p->cycle.outcome!=NG2_RING_UNKNOWN||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||p->cycle.hold_started_ns!=p->upper.hold
        ||p->cycle.continuation_deadline_ns>p->upper.parent
        ||!p->upper.anchor_end||p->upper.anchor_end<p->cycle.capture_start_ns
        ||p->cycle.worker_started_ns<p->upper.anchor_end
        ||p->cycle.assessment_ns<p->cycle.worker_started_ns
        ||p->cycle.assessment_ns>p->cycle.continuation_deadline_ns||p->finish_requested||p->s.terminal
        ||p->s.input_state>1||d<1||d>4||!upper_floor(p,scene))return 0;
    for(n=0;n<p->event_count;++n)
        if(p->events[n].command.id==p->cycle.prefix)unit=&p->events[n];
    previous=p->upper.inputs<=2?p->upper.direction:NG2_DOWN;
    if(!unit||unit->command.kind!=NG2_ACTION_MOVE||unit->command.direction!=previous
        ||unit->command.id<=p->upper.opening||unit->outcome!=2||!unit->begin_ns
        ||unit->end_ns<unit->begin_ns||unit->end_ns>p->cycle.capture_start_ns
        ||unit->motion!=NG2_MOVED||unit->dx!=dx[previous]||unit->dy!=dy[previous]
        ||!step_frame155(unit,p->cycle.prefix,p->cycle.capture_id))return 0;
    latest=p->event_count?&p->events[p->event_count-1]:NULL;
    if(!p->s.input_state){
        if(latest!=unit||p->s.current_command_id||memcmp(&unit->command,&p->command,sizeof(p->command)))return 0;
    }else if(p->upper.stage!=3||!latest||latest->outcome||latest->begin_ns||latest->end_ns
        ||p->command.id!=p->upper.issued||p->command.id<=unit->command.id
        ||p->command.id!=p->s.current_command_id||p->command.kind!=NG2_ACTION_MOVE
        ||p->command.direction!=d||memcmp(&latest->command,&p->command,sizeof(p->command)))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i){
        int old=a->tiles[i],now=scene->tiles[i],x=i%23-11,y=i/23-5;
        if(old==now)continue;
        if(a->protected_cells[i]||scene->protected_cells[i]||abs(x)+abs(y)<=1
            ||abs(x-dx[d])+abs(y-dy[d])<=1
            ||(old!=NG2_TILE_FLOOR&&old!=NG2_TILE_DIRT&&old!=NG2_TILE_STONE)
            ||(now!=NG2_TILE_FLOOR&&now!=NG2_TILE_DIRT&&now!=NG2_TILE_STONE))return 0;
        changed=1;
    }
    return changed;
}
static int upper_static_footprint(const NG2Controller *p,const NG2Scene *scene){
    return upper_identity(p)&&upper_floor(p,scene)&&scene->goods==p->cycle_anchor.goods
        &&!memcmp(p->cycle_anchor.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
        &&(!memcmp(p->cycle_anchor.tiles,scene->tiles,NG2_TILE_COUNT)
            ||upper_material_footprint122(p,scene)||upper_postunit_material125(p,scene));
}
static int upper_normal_zero(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    if(!view_motion(p,&p->cycle_anchor,scene,upper_direction(p),motion)
        ||motion->kind!=NG2_BLOCKED||motion->dx||motion->dy)return NG2_REVALIDATE_MOTION;
    return NG2_REVALIDATE_NONE;
}
static int upper_static(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    if(!upper_static_footprint(p,scene))return NG2_REVALIDATE_PROTECTED;
    return upper_normal_zero(p,scene,motion);
}
static void upper_remember_zero(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix){
    NG2UpperStaticProof *z=&p->upper.static_proof;
    if(p->upper.variant!=2||!p->upper.anchor_end
        ||p->upper.anchor_end<p->cycle.capture_start_ns||p->upper.anchor_end>start
        ||id!=p->s.last_capture_id||start!=p->s.last_capture_start_ns||end!=p->s.last_capture_end_ns
        ||id!=p->seen_id||start!=p->seen_start||end!=p->seen_end
        ||prefix!=p->last_observed_prefix||memcmp(scene,&p->scene,sizeof(*scene)))return;
    z->valid=1;z->owner=p->s.started_ns;z->level=p->upper.level;z->opening=p->upper.opening;
    z->job=p->upper.job;z->anchor_id=p->cycle.capture_id;z->anchor_start=p->cycle.capture_start_ns;
    z->anchor_end=p->upper.anchor_end;z->anchor_prefix=p->cycle.prefix;
    z->current_id=id;z->current_start=start;z->current_end=end;z->current_prefix=prefix;
    z->direction=upper_direction(p);z->horizontal=p->upper.horizontal;z->down=p->upper.down;
    z->inputs=p->upper.inputs;z->rebound=p->upper.rebound;
    z->anchor=p->cycle_anchor;z->current=*scene;
}
static int upper_same_zero(const NG2Controller *p,const NG2Scene *scene){
    const NG2UpperStaticProof *z=&p->upper.static_proof;
    return p->upper.variant==2&&z->valid&&!p->finish_requested&&!p->s.terminal
        &&!p->cycle.pending&&!p->cycle_assessing&&!p->cycle.candidate_latched
        &&z->owner==p->s.started_ns&&z->level==p->upper.level&&z->level==p->cycle.level_id
        &&z->opening==p->upper.opening&&z->job==p->upper.job&&z->job==p->cycle.job_id
        &&z->anchor_id==p->upper.capture&&z->anchor_id==p->cycle.capture_id
        &&z->anchor_start==p->cycle.capture_start_ns&&z->anchor_end==p->upper.anchor_end
        &&z->anchor_prefix==p->upper.prefix&&z->anchor_prefix==p->cycle.prefix
        &&z->anchor_prefix==p->s.last_completed_id&&z->current_prefix==p->last_observed_prefix
        &&z->current_prefix==z->anchor_prefix&&z->current_id==p->s.last_capture_id
        &&z->current_start==p->s.last_capture_start_ns&&z->current_end==p->s.last_capture_end_ns
        &&z->current_id==p->seen_id&&z->current_start==p->seen_start&&z->current_end==p->seen_end
        &&z->direction==upper_direction(p)&&z->horizontal==p->upper.horizontal&&z->down==p->upper.down
        &&z->inputs==p->upper.inputs&&z->rebound==p->upper.rebound
        &&!memcmp(&z->anchor,&p->cycle_anchor,sizeof(z->anchor))
        &&!memcmp(&z->current,scene,sizeof(z->current));
}
/* TEST149 (FR-149-STILL-VIEW): the still view of the upper route where a
 * refusal would stop it: only far terrain readings (and the shop's wall
 * readings) differ from the anchor. Normal zero is still required. */
static int upper_still_view149(const NG2Controller *p,const NG2Scene *scene){
    return upper_identity(p)&&upper_floor(p,scene)&&scene->goods==p->cycle_anchor.goods
        &&still_view_tiles(p,&p->cycle_anchor,scene,upper_direction(p));
}
static int upper_begin_static(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    /* The send of a reserved step stops the run on a refusal, so it uses
     * the same still view as the observation that reserved it. */
    return upper_static_footprint(p,scene)||upper_still_view149(p,scene)
        ?upper_normal_zero(p,scene,motion):NG2_REVALIDATE_PROTECTED;
}
static int upper_first_snapshot(const NG2Controller *p,uint64_t id,uint64_t start,
    uint64_t end,uint64_t prefix,uint64_t now){
    const NG2UpperObservation *u=&p->upper;
    return u->variant==2&&u->stage==1&&!u->rebound&&!u->first_proof
        &&u->inputs==u->first_inputs&&u->horizontal==u->first_horizontal&&u->down==u->first_down
        &&u->first_opening==u->opening
        &&(u->first_inputs==0?(!u->first_horizontal&&!u->first_down&&u->first_prefix==u->opening):
            (p->restart_yield.s.enabled&&u->first_inputs>0&&u->first_inputs<u->steps
                &&u->first_inputs==u->first_horizontal+u->first_down))
        &&u->first_owner==p->s.started_ns&&u->first_level==u->level&&u->level==p->cycle.level_id
        &&u->first_job==u->job&&u->job==p->cycle.job_id
        &&u->first_capture==u->capture&&u->capture==p->cycle.capture_id
        &&u->first_start==p->cycle.capture_start_ns&&u->first_end>=u->first_start
        &&u->first_end<=u->first_assessment&&u->first_worker>0&&u->first_worker<=u->first_assessment
        &&prefix==u->first_prefix&&prefix==u->prefix
        &&prefix==p->cycle.prefix&&prefix==p->s.last_completed_id&&prefix==p->last_observed_prefix
        &&u->first_assessment==p->cycle.assessment_ns&&u->first_assessment==p->cycle.release_after_ns
        &&!p->cycle.pending&&!p->cycle_assessing&&!p->cycle.candidate_latched&&!p->cycle.full_seen
        &&p->cycle.partial&&p->cycle.status==NG2_RING_OK&&p->cycle.outcome==NG2_RING_UNKNOWN
        &&p->cycle.coverage==NG2_RING_COVERAGE_INCOMPLETE&&!p->s.input_state
        &&!p->finish_requested&&!p->s.terminal&&id>u->first_capture
        &&id==p->s.last_capture_id&&start==p->s.last_capture_start_ns&&end==p->s.last_capture_end_ns
        &&start>=u->first_end&&start>=u->first_worker&&end>=u->first_assessment
        &&now>=end&&now>=u->first_assessment&&now<=u->parent&&now<=start+CYCLE_CAPTURE_BUDGET;
}
static int upper_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,
                          uint64_t end,uint64_t prefix,uint64_t now){
    NG2Motion still={0};int validation,d;
    if(!p->upper.active||p->upper.stage>=6)return 0;
    p->upper.static_proof.valid=0;
    cycle_scene(p,scene,id,start,end,prefix);
    if(p->upper.stage==5){
        /* New accepted geometry can revoke the old source's MOVE/negative
         * identity while its immutable worker drains; positives stay prior. */
        if(scene->state==NG2_FLOOR&&!upper_observed_world124(p,scene)){
            p->upper.valid=0;if(p->upper_projection124.used)p->upper_projection124.invalid=1;
        }
        if(!p->upper.rebound&&p->cycle.pending&&p->cycle.partial
            &&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE){
            p->cycle_queued_scene=*scene;p->cycle_queued_valid=1;
            p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
        }
        return 1;
    }
    if(p->upper.stage==4){
        if(p->s.input_state==3&&p->command.id==p->upper.issued){
            NG2ControllerEvent *e=event(p);d=p->command.direction;
            if(scene->state==NG2_UNKNOWN&&start>=p->ack_ns&&now<=p->motion_wait.deadline_ns){
                phase_failure(p,NG2_RECOVERY_VISUAL_PHASE,end,id);clear_slots(p);return 1;
            }
            resolve_move(p,scene,id,start,end);
            if(!p->finish_requested&&p->s.input_state==0&&e&&e->motion==NG2_MOVED
                &&e->dx==dx[d]&&e->dy==dy[d]){
                if(d==p->upper.direction)++p->upper.horizontal;else if(d==NG2_DOWN)++p->upper.down;
                else {cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);return 1;}
                p->upper.rebound=0;p->still_wait155=3;
            }
        }
        if(p->still_wait155==3&&still_ready155(p,scene)){
            p->still_wait155=0;
            if(scene->goods==NG2_GOODS_UNKNOWN)upper_hold(p);
            else {upper_projection_arm124(p,scene,id,start,end,prefix,now);
                upper_bind(p,scene,id,start,prefix,now,0);}
        }
        return 1;
    }
    if(now>p->upper.parent){cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 1;}
    if(id<=p->cycle.capture_id||(start<p->cycle.release_after_ns
        &&!upper_first_snapshot(p,id,start,end,prefix,now)))return 1;
    validation=upper_static(p,scene,&still);
    if(validation){
        int changed=memcmp(p->cycle_anchor.tiles,scene->tiles,NG2_TILE_COUNT)
            ||memcmp(p->cycle_anchor.protected_cells,scene->protected_cells,NG2_TILE_COUNT)
            ||scene->goods!=p->cycle_anchor.goods;
        /* TEST176 (FR-175-STILL-VIEW-REST): the same view keeps a reserved
         * step (below); before a step is reserved the goods are judged again
         * on any newer reading. */
        int kept=p->upper.stage==3&&upper_still_view149(p,scene)&&!upper_normal_zero(p,scene,&still);
        if(!p->upper.rebound&&!kept&&scene->state==NG2_FLOOR
            &&(scene->goods==NG2_GOODS_PARTIAL||scene->goods==NG2_GOODS_VISIBLE)&&changed){
            if(p->s.input_state==1)not_sent(p,now,NG2_REASON_GOODS);
            clear_slots(p);++p->upper.rebound;upper_bind(p,scene,id,start,prefix,now,1);return 1;
        }
        /* TEST149 (FR-149-STILL-VIEW): a still view whose only differences
         * are far terrain readings is the same view (TEST148 3f681f37: the
         * far (8,2) after the single rebind). TEST158 (FR-157-UPPER-WAIT-
         * STILL-VIEW): the wait below uses the same rule, so after the
         * single rebind it ends in the same view, not only an exact match
         * or the parent (TEST157 b1253eaf: an anchor with far misreadings
         * held the first step 1.95 s). */
        if(validation==NG2_REVALIDATE_PROTECTED&&upper_still_view149(p,scene))
            validation=upper_normal_zero(p,scene,&still);
        /* No response, model or latest mask may stand in for direct zero.
         * Unchanged unsafe floor may wait, but never gains a ticket. */
        if(validation&&p->upper.stage!=3&&upper_observed_world124(p,scene))return 1;
        /* TEST162: the same wait with a reserved step, which is withdrawn. */
        if(validation&&p->upper.stage==3&&TEST162_RULES&&upper_observed_world124(p,scene)
            &&upper_identity(p)&&!p->cycle.pending&&route_unsent162(p,p->upper.issued)
            &&route_zero162(p,scene,upper_direction(p))){
            route_retire162(p,now,NG2_REASON_SCREEN);p->upper.stage=1;return 1;
        }
        if(validation){
            cycle_record_rejection(p,scene,id,validation);
            cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;
        }
    }
    if(p->upper.stage==1){
        if(p->upper.variant==2&&!p->upper.first_proof)p->upper.first_proof=id;
        clear_slots(p);p->upper.stage=2;p->proof_capture_id=id;
        p->s.reason=NG2_REASON_NONE;p->s.phase=NG2_PHASE_SYNC;p->recovery.mode=NG2_RECOVERY_POST_MOVE;
        p->sync_ns=p->latest_verified_ns;
        if(p->upper.sync>=12*SECOND)p->sync_ns=minimum(p->sync_ns,p->upper.sync-12*SECOND);
    }
    upper_remember_zero(p,scene,id,start,end,prefix);
    add_sample(p,scene,id,start,end);return 1;
}

/* An early FULL keeps merchandise prior while its owned UP is still UNKNOWN.
 * A later normal unit of the ORIGINAL ACK may be credited once, within that
 * ACK's untouched visual bound, then funds only independent current DATA.
 * The early FULL is never called stationary or relabelled as that unit. */
static int cycle_early_full_up_refresh(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    const NG2Scene *a=&p->cycle_anchor;const NG2Command *old=&p->cycle_up_command;
    NG2ControllerEvent *e=NULL;NG2ControllerMotionReference *reference=NULL;
    NG2Motion moved={0};size_t i;
    if(!p->restart_yield.s.enabled||p->cycle_up_history!=1||p->cycle_current_used
        ||p->cycle_current_active||p->cycle_retry_only||p->cycle_retry_used>=2
        ||p->cycle_up_job!=p->cycle.job_id||p->cycle_up_level!=p->cycle.level_id
        ||p->cycle_up_capture!=p->cycle.capture_id||old->kind!=NG2_ACTION_MOVE||old->direction!=NG2_UP
        ||old->id!=prefix||p->cycle.prefix!=prefix||p->s.last_completed_id!=prefix
        ||p->last_observed_prefix!=prefix||p->cycle.partial||!p->cycle.full_seen
        ||p->cycle.pending||p->cycle.candidate_latched||p->cycle_restart_unproved||p->cycle_storage_error
        ||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE
        ||!p->cycle_full_spent||(p->cycle_full_framing!=1&&p->cycle_full_framing!=2)
        ||p->cycle_full_choice.direction!=NG2_UP||p->cycle_full_data_active
        ||p->cycle.pause_capture_id||p->cycle.durable_ns||p->cycle.intent_ns
        ||p->entry.active||p->lower.active||p->upper.active||p->restart_yield.s.pending
        ||p->finish_requested||p->s.terminal||p->s.input_state>1
        ||(p->s.input_state==1&&!cycle_data_prepared_pause(p))
        ||(p->cycle_pause_attempted&&!cycle_data_prepared_pause(p))
        ||id<=p->cycle.capture_id||start<p->cycle.release_after_ns||start<=p->cycle.capture_start_ns
        ||now<end||now>start+CYCLE_CAPTURE_BUDGET||now>p->cycle.continuation_deadline_ns
        ||p->motion_wait.command_id!=old->id||p->motion_wait.source_capture_id!=old->source_capture_id
        ||p->motion_wait.active||!p->motion_wait.attempts||p->motion_wait.attempts>=MOTION_ASSESSMENTS
        ||p->motion_wait.last_motion!=NG2_MOTION_UNKNOWN||now>p->motion_wait.deadline_ns
        ||end>p->motion_wait.deadline_ns||!p->cycle_up_period
        ||start<p->motion_retry_last_ns||start-p->motion_retry_last_ns<p->cycle_up_period/10
        ||(p->motion_wait.attempts==MOTION_ASSESSMENTS-1
            &&(start<p->motion_retry_start_ns||start-p->motion_retry_start_ns<p->cycle_up_period))
        ||!cycle_full_up_local(a)||!cycle_full_up_local(scene)||a->gold_state!=scene->gold_state)return 0;
    for(i=0;i<p->event_count;++i){
        NG2ControllerEvent *row=&p->events[i];
        if(row->command.id==old->id)e=row;
        if(row->command.id>old->id&&row->begin_ns)return 0;
    }
    if(!e||memcmp(&e->command,old,sizeof(*old))||e->outcome!=2||!e->begin_ns||!e->end_ns
        ||e->end_ns!=p->ack_ns||e->motion!=NG2_MOTION_UNKNOWN||e->dx||e->dy
        ||!step_frame155(e,prefix,p->cycle.capture_id)
        ||start<maximum(e->end_ns,old->target_ns+80000000))return 0;
    for(i=0;i<NG2_TILE_COUNT;++i)
        if(((a->tiles[i]==NG2_TILE_ITEM)!=(scene->tiles[i]==NG2_TILE_ITEM))
            ||a->protected_cells[i]!=scene->protected_cells[i]
            ||(a->tiles[i]==NG2_TILE_GOLD&&scene->tiles[i]!=NG2_TILE_GOLD))return 0;
    if(!view_motion(p,&p->cycle_up_before,scene,NG2_UP,&moved)
        ||moved.kind!=NG2_MOVED||moved.dx||moved.dy!=-1)return 0;
    /* This is evidence for the existing ACK, never a new input state. Keep
     * original event and primary trace linked to the actual later capture. */
    e->motion=moved.kind;e->dx=moved.dx;e->dy=moved.dy;e->observed_capture_id=id;
    for(i=0;i<p->motion_reference_count;++i)
        if(p->motion_references[i].command_id==old->id)reference=&p->motion_references[i];
    if(reference){
        reference->observed_capture_id=id;reference->primary_motion=moved.kind;
        reference->reference_eligible=reference->fallback_attempted=reference->fallback_motion=0;
        reference->selected_capture_id=old->source_capture_id;reference->selected_motion=moved.kind;
    }
    ++p->motion_wait.attempts;p->motion_wait.last_capture_id=id;p->motion_wait.last_motion=moved.kind;
    p->motion_retry_last_ns=start;
    irregular_clear_first(p);
    if(!credit_unit_move(p,&p->cycle_up_before,scene,NG2_UP,&moved,e,end))return 1;
    p->s.last_ordinal=old->ordinal;
    p->cycle_up_history=2;p->cycle_retry_blocked|=1;
    cycle_current_bind(p,scene,id,start,end,prefix,now,0);
    return 1;
}
/* The full framing MOVE's goods source after its confirmed motion: a still
 * frame (TEST155), with the bounds the hold had when the MOVE resolved. */
static void cycle_full_moved_bind155(NG2Controller *p,const NG2Scene *source,uint64_t id,uint64_t start,
    uint64_t prefix,uint64_t commit,uint64_t hold,uint64_t sync,uint64_t horizon){
    p->cycle_full_framing=0;p->cycle_full_source_valid=p->cycle_full_data_active=0;
    cycle_latch(p,source,commit);cycle_bind(p,source,id,start,prefix);
    p->cycle.hold_started_ns=hold;p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,sync);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,horizon);
    p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,p->cycle.continuation_deadline_ns);
}
/* TEST155 (FR-155-STILL-FRAME, the user 2026-12-17): the goods are judged
 * only on a still frame. A step scrolls the camera for several frames
 * (TEST154 22ca7858: frames 122 and 123 were both taken while the view
 * moved; the goods job took 123, whose shifted view read as partial goods,
 * and the run stopped undecided). A frame is still when its image has not
 * moved since the previous observed frame (ng2_motion BLOCKED at 0,0), and
 * the step had already resolved its motion when this frame came: the
 * previous frame then shows the view after the step (122 resolved MOVED),
 * not the view before a scroll that has yet to start. From a MOVE's BEGIN
 * until such a frame no goods source is bound after that step: the generic
 * first bind and its queued FULL wait, the step-then-bind paths (entry,
 * lower, upper and full framing stage 4) keep the resolution and bind the
 * first still frame (still_wait155), and the unbound hold reserves no PAUSE
 * (review P0-1); each wait keeps its own bound (TRANSITION, the parent or
 * the cycle deadline). The bridge binds keep their own still proof against
 * the anchor (BLOCKED at 0,0), and the full framing's queued source binds
 * only with a zero relation to the resolving frame: both are still frames. */
static void still_note155(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start){
    NG2Motion m;
    int d=p->command.direction>=1&&p->command.direction<=4?p->command.direction:NG2_LEFT;
    /* The comparison (several ms) runs only where a goods source could be
     * taken: goods in view, or a resolved step waiting for its still frame. */
    if(p->step_unsettled155&&(scene->goods!=NG2_GOODS_UNKNOWN||p->still_wait155)
        &&p->s.last_completed_id>=p->step_unsettled155
        &&p->s.input_state==0&&p->ack_ns
        &&p->still_last_valid155&&p->still_last_id155<id&&p->still_last_start155>=p->ack_ns
        &&view_motion(p,&p->still_last155,scene,d,&m)&&m.kind==NG2_BLOCKED&&!m.dx&&!m.dy)
        p->step_unsettled155=0;
    p->still_last155=*scene;p->still_last_id155=id;p->still_last_start155=start;p->still_last_valid155=1;
}
/* The judged goods were only partly in view: the walk toward them goes on
 * from this frame, inside the judgement's own bounds. */
static void cycle_partial_release(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix){
    clear_slots(p);p->cycle_partial_credit=1;p->cycle_credit_prefix=prefix;
    p->cycle.state=NG2_CYCLE_SEARCH;p->s.reason=NG2_REASON_NONE;p->s.goods=0;
    p->s.phase=NG2_PHASE_SYNC;p->s.next_target_ns=0;
    p->proof_capture_id=id;p->proof_deadline=0;p->proof_reacquire=0;
    if(p->s.lead_confirmed){
        if(p->recovery.mode!=NG2_RECOVERY_POST_MOVE){
            ++p->recovery.episode_id;++p->recovery.post_move_reacquisitions;
            p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->sync_ns=p->latest_verified_ns;
        }
    }
    if(p->cycle_sync_deadline>=12*SECOND)
        p->sync_ns=minimum(p->sync_ns,p->cycle_sync_deadline-12*SECOND);
    add_sample(p,scene,id,start,end);
}
static int cycle_observe_hold(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t commit){
    cycle_scene(p,scene,id,start,end,prefix);
    if(cycle_early_full_up_refresh(p,scene,id,start,end,prefix,commit))return 1;
    if(cycle_current_observe(p,scene,id,start,end,prefix,commit))return 1;
    /* In the Runtime drain profile, DATA-only downgrade must not consume
     * an original ACK whose existing late-unit proof can still complete. */
    if(cycle_current_data_unissued(p)){
        NG2Motion still={0};int validation=cycle_full_static(p,scene,&still);
        if((validation==NG2_REVALIDATE_PROTECTED||validation==NG2_REVALIDATE_MOTION)
            &&cycle_full_entered_refresh(p,scene,id,start,end,prefix,commit))return 1;
    }
    if(cycle_current_data_start(p,NULL,commit))return 1;
    /* Tracking an in-flight source is not retry/input admission. In
     * particular, its exact unsent PAUSE must not hide a later hard change
     * before the owning worker returns. No queued source or job is minted. */
    if(p->cycle.pending&&!p->cycle_retry_data&&!p->cycle.partial&&p->cycle.full_seen
        &&cycle_data_prepared_pause(p)){
        if(id>p->cycle.capture_id&&start>p->cycle.capture_start_ns){
            int same=prefix==p->cycle.prefix&&commit<=p->cycle.continuation_deadline_ns
                &&commit<=start+CYCLE_CAPTURE_BUDGET;
            if(same&&scene->state==NG2_UNKNOWN)p->cycle_retry_blocked|=2;
            else if(!same||!cycle_retry_relation(p,scene))
                p->cycle_retry_blocked|=same&&cycle_same_goods_view(p,cycle_retry_anchor(p),scene)?4:1;
            if(p->cycle_retry_blocked){
                p->cycle_queued_valid=0;
                p->cycle.queued_capture_id=p->cycle.queued_capture_start_ns=p->cycle.queued_prefix=0;
            }
        }
        return 1;
    }
    if(p->cycle_retry_data&&(p->cycle_retry_waiting||p->cycle.pending)){
        int safe;
        if(id<=p->cycle.capture_id||start<=p->cycle.capture_start_ns)return 1;
        safe=prefix==p->cycle_retry_prefix&&p->cycle.level_id==p->cycle_retry_level
            &&commit<=p->cycle_retry_parent&&commit<=start+CYCLE_CAPTURE_BUDGET;
        if(safe&&scene->state==NG2_UNKNOWN)return 1;
        if(!safe||!cycle_retry_data_relation(p,scene)){
            p->cycle_retry_blocked|=1;p->cycle_queued_valid=0;
            p->cycle.queued_capture_id=p->cycle.queued_capture_start_ns=p->cycle.queued_prefix=0;
        }else if(!p->cycle_retry_blocked){
            if(p->cycle_retry_waiting&&!p->cycle.pending){
                cycle_retry_bind(p,scene,id,start,prefix,commit);return 1;
            }
            p->cycle_queued_scene=*scene;p->cycle_queued_valid=1;
            p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
        }
        if(p->cycle_retry_waiting&&!p->cycle.pending&&p->cycle_retry_blocked)
            cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);
        return 1;
    }
    /* TEST148 (review P1-1): bit 4 keeps watching. Once a terrain-only frame
     * of the same goods set it, the block below no longer admits frames, yet a
     * later frame that may have moved or shows other walls (outside the
     * shop's wall: TEST149 rule 5) must still make a NEGATIVE classified
     * again, as bit 1 does. Only the bit changes here; the
     * flow stays that of a blocked retry. */
    if((p->cycle_retry_blocked&4)&&!(p->cycle_retry_blocked&1)&&p->cycle.pending
        &&cycle_retry_basis_ignoring(p,commit,6)&&id>p->cycle.capture_id&&start>p->cycle.capture_start_ns){
        int timely=prefix==p->cycle.prefix&&commit<=p->cycle.continuation_deadline_ns
            &&commit<=start+CYCLE_CAPTURE_BUDGET;
        if(!(timely&&(cycle_retry_relation(p,scene)||scene->state==NG2_UNKNOWN
            ||cycle_same_goods_view(p,cycle_retry_anchor(p),scene))))p->cycle_retry_blocked|=1;
    }
    if((p->cycle_retry_only&&p->cycle_retry_waiting)||cycle_retry_eligible(p,commit)
        ||(p->cycle.pending&&cycle_retry_basis(p,commit,1))||cycle_retake_watched172(p,commit)){
        if(id>p->cycle.capture_id&&start>p->cycle.capture_start_ns){
            int safe=prefix==p->cycle.prefix&&commit<=p->cycle.continuation_deadline_ns
                &&commit<=start+CYCLE_CAPTURE_BUDGET&&cycle_retry_relation(p,scene);
            if(!safe){
                int timely=prefix==p->cycle.prefix&&commit<=p->cycle.continuation_deadline_ns
                    &&commit<=start+CYCLE_CAPTURE_BUDGET;
                p->cycle_retry_blocked|=timely&&scene->state==NG2_UNKNOWN?2
                    :timely&&cycle_same_goods_view(p,cycle_retry_anchor(p),scene)?4:1;
                p->cycle_queued_valid=0;
                p->cycle.queued_capture_id=p->cycle.queued_capture_start_ns=p->cycle.queued_prefix=0;
            }else if(!p->cycle_retry_blocked&&p->cycle_retry_used<2){
                if(p->cycle_retry_waiting&&!p->cycle.pending){
                    cycle_retry_bind(p,scene,id,start,prefix,commit);return 1;
                }
                p->cycle_queued_scene=*scene;p->cycle_queued_valid=1;
                p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
            }
        }
        if(p->cycle_retry_waiting&&!p->cycle.pending&&p->cycle_retry_blocked)
            cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);
        return 1;
    }
    if(p->cycle_full_data_active&&p->cycle.pending){
        NG2Motion still={0};int entered=p->cycle_entered.active;
        if(commit>p->cycle.continuation_deadline_ns){
            cycle_failure(p,commit,NG2_RING_DEADLINE,NG2_REASON_LATE);return 1;
        }
        if(id<=p->cycle.capture_id||start<p->cycle.capture_start_ns)return 1;
        if(!(entered?cycle_entered_data_relation(p,scene,&still):cycle_full_data_relation(p,scene,&still))){
            /* Let the bound worker's target/candidate win before a deferred
             * invalidation. Unsafe observations never become queued input. */
            p->cycle_full_data_blocked=1;p->cycle_queued_valid=0;return 1;
        }
        /* Repeated classified pixels need no additional DATA job. A remote
         * exposure, unlike a new timestamp, consumes the shared DATA2 bound. */
        if(entered&&!memcmp(p->cycle_full_source.tiles,scene->tiles,NG2_TILE_COUNT)
            &&!memcmp(p->cycle_full_source.protected_cells,scene->protected_cells,NG2_TILE_COUNT))return 1;
        if(entered&&p->cycle_retry_used>=2){
            p->cycle_full_data_blocked=1;p->cycle_queued_valid=0;return 1;
        }
        if(!p->cycle_full_data_blocked&&!p->cycle_queued_valid){
            /* One bounded FIFO retains the first eligible exposure while
             * its predecessor runs. Later palette flicker cannot erase it. */
            p->cycle_queued_scene=*scene;p->cycle_queued_valid=1;
            p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
        }
        return 1;
    }
    if(p->cycle_full_framing){
        if(p->cycle_full_framing==4){
            if(p->still_wait155==4){
                if(still_ready155(p,scene)){
                    p->still_wait155=0;
                    cycle_full_moved_bind155(p,scene,id,start,prefix,commit,
                        p->still_hold155,p->still_sync155,p->still_horizon155);
                }
                return 1;
            }
            if(p->s.input_state==3&&p->command.kind==NG2_ACTION_MOVE){
                NG2ControllerEvent *e=event(p);uint64_t horizon=p->cycle.continuation_deadline_ns;
                uint64_t hold=p->cycle.hold_started_ns,sync=p->cycle_sync_deadline;
                resolve_move(p,scene,id,start,end);
                if(!p->finish_requested&&p->s.input_state==0&&e&&e->motion==NG2_MOVED
                    &&e->dx==dx[p->cycle_full_choice.direction]&&e->dy==dy[p->cycle_full_choice.direction]){
                    if(p->cycle_queued_valid&&p->cycle.queued_capture_id>p->command.source_capture_id
                        &&p->cycle.queued_capture_id<id&&p->cycle.queued_prefix==prefix
                        &&p->cycle.queued_capture_start_ns>=p->ack_ns&&start>p->cycle_move_data_end
                        &&commit<=p->cycle.queued_capture_start_ns+CYCLE_CAPTURE_BUDGET&&commit<=horizon
                        &&cycle_moved_data_relation(p,&p->cycle_queued_scene,scene,p->cycle_full_choice.direction)){
                        /* The zero relation to this frame makes the queued
                         * frame a still frame (TEST155). */
                        NG2Scene source=p->cycle_queued_scene;
                        cycle_full_moved_bind155(p,&source,p->cycle.queued_capture_id,
                            p->cycle.queued_capture_start_ns,prefix,commit,hold,sync,horizon);
                    }else{
                        p->still_wait155=4;p->still_hold155=hold;p->still_sync155=sync;p->still_horizon155=horizon;
                        if(still_ready155(p,scene)){
                            p->still_wait155=0;cycle_full_moved_bind155(p,scene,id,start,prefix,commit,hold,sync,horizon);
                        }
                    }
                }else if(!p->finish_requested&&p->s.input_state==3){
                    /* Latest-only until confirmation; no immutable worker has
                     * started. Publish the existing queued ID as its pixel lease. */
                    p->cycle_queued_valid=0;
                    p->cycle.queued_capture_id=p->cycle.queued_capture_start_ns=p->cycle.queued_prefix=0;
                    if(prefix==p->command.id&&start>=p->ack_ns&&commit<=horizon
                        &&commit<=start+CYCLE_CAPTURE_BUDGET
                        &&cycle_moved_data_local(scene,p->cycle_full_choice.direction)){
                        p->cycle_queued_scene=*scene;p->cycle_queued_valid=1;p->cycle_move_data_end=end;
                        p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
                    }
                }
            }
            return 1;
        }else{
            NG2Motion still={0};int validation=NG2_REVALIDATE_NONE;
            if(commit>p->cycle.continuation_deadline_ns)validation=NG2_REVALIDATE_TIMING;
            else if(prefix!=p->cycle.prefix||p->s.input_state>1)validation=NG2_REVALIDATE_STATE;
            else if(id>p->cycle.capture_id&&start>=p->cycle.release_after_ns)
                validation=cycle_full_static(p,scene,&still);
            else return 1;
            if((validation==NG2_REVALIDATE_PROTECTED||validation==NG2_REVALIDATE_MOTION)
                &&cycle_full_entered_refresh(p,scene,id,start,end,prefix,commit))return 1;
            if(validation==NG2_REVALIDATE_PROTECTED&&p->cycle_entered.active
                &&cycle_entered_data_relation(p,scene,&still)){
                cycle_full_data_bind(p,scene,id,start,prefix,commit);return 1;
            }
            if((validation==NG2_REVALIDATE_PROTECTED||validation==NG2_REVALIDATE_MOTION)
                &&cycle_full_waitable(p,scene,&still)){
                size_t samples=p->sample_count;
                diagnostic_comparison(p,id,validation,&still);
                if(validation==NG2_REVALIDATE_PROTECTED&&cycle_full_data_relation(p,scene,&still)){
                    cycle_full_data_bind(p,scene,id,start,prefix,commit);return 1;
                }
                clear_slots(p);clear_model(p);p->sample_count=samples;
                p->proof_capture_id=p->proof_deadline=0;p->cycle_full_framing=1;
                p->s.phase=NG2_PHASE_SYNC;
                return 1;
            }
            /* TEST149 (FR-149-STILL-VIEW): where the run would stop, a still
             * view whose only differences are far terrain readings is the
             * same view. */
            if(validation==NG2_REVALIDATE_PROTECTED)validation=cycle_full_static_view(p,scene,&still,1);
            diagnostic_comparison(p,id,validation,&still);
            if(validation){cycle_record_rejection(p,scene,id,validation);
                cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;}
            if(p->cycle_full_framing==1){
                clear_slots(p);p->cycle_full_framing=2;p->proof_capture_id=id;
                p->s.reason=NG2_REASON_NONE;p->s.phase=NG2_PHASE_SYNC;
                p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->sync_ns=p->latest_verified_ns;
                if(p->cycle_sync_deadline>=12*SECOND)
                    p->sync_ns=minimum(p->sync_ns,p->cycle_sync_deadline-12*SECOND);
            }
            add_sample(p,scene,id,start,end);return 1;
        }
    }
    if(p->cycle.state==NG2_CYCLE_OBSERVE_MORE
        &&!p->s.input_state&&!p->cycle.candidate_latched&&!p->cycle_restart_unproved
        &&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE&&id>p->cycle.capture_id
        &&start>=p->cycle.release_after_ns&&prefix==p->cycle.prefix){
        /* A new, qualified FULL observation replaces partial evidence.
         * Normal binding revokes the old credit and starts classification of
         * this source; no old MOVE or input horizon is restored. */
        cycle_latch(p,scene,commit);cycle_bind(p,scene,id,start,prefix);return 1;
    }
    if(p->s.input_state==3&&p->command.kind==NG2_ACTION_MOVE){
        if(scene->state==NG2_UNKNOWN&&start>=p->ack_ns
            &&end<=p->motion_wait.deadline_ns&&commit<=p->motion_wait.deadline_ns){
            /* A transient HUD occlusion is no movement or next-input proof.
             * Keep this known ACK's source and original visual budget. */
            phase_failure(p,NG2_RECOVERY_VISUAL_PHASE,end,id);clear_slots(p);return 1;
        }
        if(scene->state!=NG2_FLOOR){end_visual_wait(p);cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);}
        else{
            event(p)->observed_capture_id=id;resolve_move(p,scene,id,start,end);
            if(p->cycle.full_seen)end_visual_wait(p);
            if(p->s.input_state==0)clear_slots(p);
        }
    }else if(p->s.input_state==3&&start>=p->ack_ns){
        if(p->command.kind==NG2_ACTION_PAUSE&&scene->state==NG2_PAUSE){
            event(p)->observed_capture_id=id;end_visual_wait(p);p->s.paused=1;
            p->cycle.pause_capture_id=id;
        }else if(p->command.kind==NG2_ACTION_RESUME&&scene->state==NG2_FLOOR){
            event(p)->observed_capture_id=id;end_visual_wait(p);clear_model(p);
        }else if(p->command.kind==NG2_ACTION_RESTART&&scene->state==NG2_FLOOR
            &&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART&&p->cycle.intent_ns
            &&p->restart_pending&&p->restart_baseline_valid
            &&ng2_fingerprint_changed(p->restart_fingerprint,scene->fingerprint)){
            event(p)->observed_capture_id=id;end_visual_wait(p);p->restart_pending=0;
            ++p->s.restarts;p->cycle.next_floor_capture_id=id;
            if(p->restart_yield.s.enabled&&!p->restart_yield.s.invalid&&p->s.inputs>0){
                NG2RestartYield *y=&p->restart_yield;
                y->first_start=start;y->first_end=end;y->ack=p->ack_ns;
                y->s.new_floor_capture_id=id;y->s.new_floor_start_ns=start;
                y->s.restart_command_id=p->command.id;y->s.prefix=prefix;
                y->inputs=p->s.inputs;y->moves=p->s.moves;y->restarts=p->s.restarts;
                memcpy(y->first_fingerprint,scene->fingerprint,48);
                if(scene->goods!=NG2_GOODS_UNKNOWN)y->required|=scene->goods==NG2_GOODS_PARTIAL?1:2;
            }
        }else if(p->command.kind==NG2_ACTION_RESTART&&scene->state==NG2_FLOOR&&p->cycle_search_restart){
            int changed=p->restart_pending&&p->restart_baseline_valid
                &&commit-p->ack_ns<TRANSITION
                &&ng2_fingerprint_changed(p->restart_fingerprint,scene->fingerprint);
            event(p)->observed_capture_id=id;end_visual_wait(p);p->cycle_search_restart=0;
            p->restart_pending=0;
            if(changed){
                ++p->s.restarts;++p->cycle.level_id;reset_level(p,end);
            }else{
                /* Closing a known synth's UI wait is not new-level credit.
                 * Protect the visible goods, without retrying that restart. */
                p->cycle_restart_unproved=1;p->restart_baseline_valid=0;p->s.reason=NG2_REASON_RESTART;
            }
        }
    }
    if(p->finish_requested)return 1;
    if(scene->goods==NG2_GOODS_VISIBLE){
        p->cycle.full_seen=1;p->s.goods=1;
        if(p->cycle.capture_id&&p->cycle.partial&&!p->cycle_queued_valid
            &&scene->state==NG2_FLOOR&&p->s.input_state==0&&!p->step_unsettled155){
            p->cycle_queued_scene=*scene;p->cycle_queued_valid=1;
            p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
        }
    }
    if(p->cycle.pending&&!p->cycle.capture_id&&p->s.input_state==0&&scene->state==NG2_FLOOR
        &&scene->goods!=NG2_GOODS_UNKNOWN&&!p->step_unsettled155){
        if(!p->s.walk_started_ns&&actual_gold(scene)){p->s.walk_started_ns=end;p->sync_ns=end;}
        cycle_bind(p,scene,id,start,prefix);
    }
    if(p->cycle.state==NG2_CYCLE_OBSERVE_MORE&&start>=p->cycle.release_after_ns){
        NG2Motion motion;int wait=0,validation;
        if(p->s.input_state||p->cycle.full_seen||p->cycle.candidate_latched
            ||commit>p->cycle.continuation_deadline_ns
            ||(!p->s.lead_confirmed&&level_inputs(p))){
            diagnostic_comparison(p,id,commit>p->cycle.continuation_deadline_ns?
                NG2_REVALIDATE_TIMING:NG2_REVALIDATE_STATE,NULL);
            cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);
        }else if((validation=cycle_partial_comparison(p,scene,&wait,&motion))!=NG2_REVALIDATE_NONE){
            diagnostic_comparison(p,id,validation,&motion);
            cycle_record_rejection(p,scene,id,validation);
            /* Only an unproved zero with every fixed static guard intact may
             * wait. No sample, source, horizon, credit or input is refreshed. */
            if(!wait){
                if(validation==NG2_REVALIDATE_PROTECTED
                    &&cycle_current_partial_start(p,scene,id,start,end,prefix,commit))return 1;
                if(cycle_rebind_exposed_partial(p,scene,id,start,prefix,commit))return 1;
                if(cycle_rebind_changed_partial(p,scene,id,start,end,prefix,commit))return 1;
                if(cycle_rebind_top_wall123(p,scene,id,start,end,prefix,commit))return 1;
                if(cycle_rebind_framing144(p,scene,id,start,end,prefix,commit))return 1;
                /* TEST164 (TEST163 lap 7 4b912638): where no rule reads the
                 * changed row afresh, the doorway step goes on as it does
                 * once reserved (FR-154-DOORWAY-STEP).  TEST166 (TEST165
                 * fcc9ed37: two floors of the opened shop lit up for good, so
                 * the view waited for never came back and the run ended with
                 * LATE): it goes before the wait; its relation is the one
                 * that its reservation and BEGIN check.
                 * TEST162: another still frame that keeps the goods evidence
                 * waits like the unproved zero above; nothing is refreshed. */
                int doorway=TEST154_RULES&&DOORWAY_WAIT_RULES
                    &&(validation==NG2_REVALIDATE_ROUTE||validation==NG2_REVALIDATE_PROTECTED)
                    &&cycle_doorway_relation(p,scene);
                if(doorway&&DOORWAY_FIRST_RULES)
                    cycle_partial_release(p,scene,id,start,end,prefix);
                else if(!partial_wait162(p,scene,commit,validation)){
                    if(doorway)cycle_partial_release(p,scene,id,start,end,prefix);
                    else cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);
                }
            }
        }else{
            diagnostic_comparison(p,id,NG2_REVALIDATE_NONE,&motion);
            cycle_partial_release(p,scene,id,start,end,prefix);
        }
    }
    if(cycle_holding(p))p->s.phase=NG2_PHASE_FINISH;
    return 1;
}
/* TEST163 (FR-163-LATE-RETAKE, received 05f98c7a call 2054, the user
 * 2026-12-23): a judgement that only ran out of time is no answer about the
 * picture.  FR-111's retake (cycle_retry_wait) leaves out every hold that a
 * shop route or the framing step owns; there the judgement after the upper
 * route's last step returned 0.66 ms past the capture budget and the run
 * ended with LATE while 2.2 s of the route's parent remained.  The general
 * rule: such a judgement is taken again on the next frame of the same still
 * view by repeating the owner's own bind.  The owner keeps its state (stage,
 * parent, inputs); only the job is new.
 *   Owners: the judgement stage (5) of exactly one route (upper, lower,
 * entry), the framing data stage, and the judgement after the framing step.
 *   Unchanged: the budgets (CYCLE_CAPTURE_BUDGET from the capture,
 * CYCLE_WORKER_BUDGET for the worker), the owner's parent (the continuation
 * deadline, which also ends the wait), the two retakes of a level
 * (cycle_retry_used), and a late result's positive hint, which is latched as
 * a candidate before this is asked.
 *   Out of scope: a partial row's judgement (its hold is released into a
 * walk step), the restart-yield veto and the irregular stages; a judgement
 * whose own job is another rule's proof identity (TEST124's armed
 * projection) or whose data stage a frame has already invalidated (the
 * retake's bind would clear that mark); and a judgement with an input
 * reserved (goods in full view reserve the holding PAUSE on the first tick).
 * These end with LATE as before. */
static int late_owner163(const NG2Controller *p){
    int routes=!!p->upper.active+!!p->lower.active+!!p->entry.active;
    if(routes>1)return 0;
    if(p->upper.active)return p->upper.stage==5?1:0;
    if(p->lower.active)return p->lower.stage==5?2:0;
    if(p->entry.active)return p->entry.stage==5?3:0;
    if(p->cycle_full_data_active)return 4;
    return p->cycle_full_spent&&!p->cycle_full_framing&&!p->cycle_retry_only?5:0;
}
static int late_retake163(NG2Controller *p,uint64_t now,int drained){
    if(!TEST163_RULES||!late_owner163(p)||p->restart_yield.s.pending||!p->cycle.capture_id
        ||p->cycle.candidate_latched||p->cycle_restart_unproved||p->cycle_pause_attempted
        ||p->cycle_storage_error||p->cycle.durable_ns||p->cycle.intent_ns||p->cycle.pause_capture_id
        ||p->s.input_state||p->finish_requested||p->s.terminal
        ||(p->irregular.enabled&&p->irregular.stage!=NG2_IRREGULAR_IDLE)
        ||p->cycle_retry_used>=2||now>p->cycle.continuation_deadline_ns
        ||p->upper_projection124.armed||p->cycle_full_data_blocked
        ||p->cycle.prefix!=p->s.last_completed_id||p->last_observed_prefix!=p->cycle.prefix
        ||p->cycle_anchor.state!=NG2_FLOOR||p->cycle_anchor.goods==NG2_GOODS_UNKNOWN
        ||tile(&p->cycle_anchor,0,0)!=NG2_TILE_FLOOR)return 0;
    p->late163=1;
    if(!drained)return 1; /* The running worker keeps its source until it returns. */
    p->cycle.pending=0;p->cycle.status=NG2_RING_DEADLINE;p->cycle.outcome=NG2_RING_UNKNOWN;
    p->cycle.assessment_ns=now;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;
    return 1;
}
/* The same still view as the judged frame: both on the floor with the same
 * goods and gold state, the one still-view cell rule, and no image motion. */
static int late_same_view163(const NG2Controller *p,const NG2Scene *scene){
    const NG2Scene *a=&p->cycle_anchor;NG2Motion still;
    if(a->state!=NG2_FLOOR||scene->state!=NG2_FLOOR||a->goods==NG2_GOODS_UNKNOWN
        ||scene->goods!=a->goods||scene->gold_state!=a->gold_state
        ||tile(scene,0,0)!=NG2_TILE_FLOOR||protected_at(scene,0,0)
        ||!still_view_tiles(p,a,scene,0))return 0;
    memset(&still,0,sizeof(still));
    return view_motion(p,a,scene,NG2_LEFT,&still)&&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy;
}
/* While a late judgement waits and no worker holds a source, this owns the
 * frame: an older or unreadable frame waits, the same still view repeats the
 * owner's bind, and any other frame ends the run as the late judgement did. */
static int late_retake_observe163(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    int owner,bridge=p->late_bridge163;
    uint64_t hold=p->cycle.hold_started_ns,sync=p->cycle_sync_deadline,horizon=p->cycle.continuation_deadline_ns;
    if(!p->late163||p->cycle.pending)return 0;
    owner=late_owner163(p);
    cycle_scene(p,scene,id,start,end,prefix);
    if(!owner||p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->s.input_state||p->cycle_retry_used>=2
        ||prefix!=p->cycle.prefix||now>horizon){
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 1;
    }
    if(id<=p->cycle.capture_id||start<=p->cycle.capture_start_ns
        ||scene->state==NG2_UNKNOWN||now>start+CYCLE_CAPTURE_BUDGET)return 1;
    if(!late_same_view163(p,scene)){
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 1;
    }
    p->late163=0;
    if(owner==1)upper_bind(p,scene,id,start,prefix,now,bridge);
    else if(owner==2)lower_bind(p,scene,id,start,prefix,now,bridge);
    else if(owner==3)entry_bind(p,scene,id,start,prefix,now,bridge);
    else if(owner==4)cycle_full_data_bind(p,scene,id,start,prefix,now);
    else cycle_full_moved_bind155(p,scene,id,start,prefix,now,hold,sync,horizon);
    /* The entered data bind counts itself; a failed bind counts nothing. */
    if(p->cycle.pending&&!(owner==4&&p->cycle_entered.active))++p->cycle_retry_used;
    return 1;
}
static int impl_cycle_worker_begin(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,uint64_t now){
    if(p&&p->irregular.enabled&&p->irregular.stage!=NG2_IRREGULAR_IDLE
        &&!(p->irregular.stage==NG2_IRREGULAR_OUTCOME&&p->irregular.outcome_ns))return 0;
    if(!cycle_current(p,job,now)||!p->cycle.pending||p->cycle.state!=NG2_CYCLE_HOLD
        ||!capture||capture!=p->cycle.capture_id||prefix!=p->cycle.prefix)return 0;
    p->last_now=now;
    if(now>p->cycle.deadline_ns){
        if(!cycle_retry_wait(p,now,1)&&!late_retake163(p,now,1))
            cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
        return 0;
    }
    p->cycle.worker_started_ns=now;p->cycle.deadline_ns=minimum(p->cycle.deadline_ns,now+CYCLE_WORKER_BUDGET);
    p->cycle.state=NG2_CYCLE_ASSESS;return 1;
}
static int initial_restart_assess(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    NG2InitialRestart *initial=&p->initial_restart;int hint;
    if(initial->stage!=NG2_INITIAL_VETO||!initial->veto_job
        ||initial->veto_job!=p->cycle.job_id||initial->veto_capture!=p->cycle.capture_id
        ||initial->veto_prefix!=p->cycle.prefix)return 0;
    hint=cycle_result_positive_hint(result);
    if(hint<0){initial->stage=NG2_INITIAL_HELD;
        cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);return 1;}
    if(hint){
        initial->stage=NG2_INITIAL_HELD;restart_yield_invalidate(p);
        p->cycle.candidate_latched=1;p->cycle.outcome=NG2_RING_CANDIDATE;
        p->cycle.coverage=NG2_RING_COVERAGE_INCOMPLETE;p->cycle.state=NG2_CYCLE_HELD;
        p->s.reason=NG2_REASON_GOODS;return 1;
    }
    if(!initial->parent||now>=initial->parent){
        initial->stage=NG2_INITIAL_HELD;finish(p,now,NG2_REASON_RESTART);return 1;
    }
    /* A completed clean veto permits this explicit initial layout skip.
     * It is not an adopted negative shop or its durable restart intent. */
    p->cycle.outcome=NG2_RING_UNKNOWN;p->cycle.coverage=NG2_RING_COVERAGE_INCOMPLETE;
    p->cycle.state=NG2_CYCLE_SEARCH;p->cycle_queued_valid=0;
    p->cycle_partial_credit=p->cycle_refresh_safe=0;p->s.goods=0;p->s.reason=NG2_REASON_NONE;
    initial->stage=p->scene.state==NG2_PAUSE?NG2_INITIAL_RESTART:NG2_INITIAL_PAUSE;
    return 1;
}
static int cycle_assess(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,
    uint64_t now,const NG2RingResult *result){
    int full_kind,late=p&&p->cycle_enabled&&p->cycle_late_worker&&job&&job==p->cycle.job_id
        &&valid_time(now)&&now>=p->last_now;
    if(p&&p->irregular.enabled&&p->irregular.stage!=NG2_IRREGULAR_IDLE
        &&!(p->irregular.stage==NG2_IRREGULAR_OUTCOME&&p->irregular.outcome_ns))return 0;
    if((!cycle_current(p,job,now)&&!late)||!((p->cycle.pending&&p->cycle.state==NG2_CYCLE_ASSESS)||late)
        ||capture!=p->cycle.capture_id||prefix!=p->cycle.prefix)return 0;
    p->last_now=now;
    if(!result||result->abi!=NG2_RING_ABI||result->size!=sizeof(*result)
        ||result->status>NG2_RING_KERNEL||result->outcome>NG2_RING_NEGATIVE
        ||result->coverage>NG2_RING_COVERAGE_COMPLETE||result->row_count<0||result->row_count>4
        ||result->partial_count<0||result->partial_count>12||result->partial_safe_no_positive>1
        ||result->selected_row < -1||result->selected_row>=result->row_count
        ||result->selected_partial < -1||result->selected_partial>=result->partial_count
        ||result->started_ns<p->cycle.worker_started_ns
        ||result->finished_ns<result->started_ns||result->finished_ns>now){
        if(late){p->cycle_late_worker=0;return 0;}
        cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);return 1;
    }
    if(p->cycle_late_worker){
        int hint=p->restart_yield.s.pending?restart_yield_positive_hint(result):cycle_result_positive_hint(result);p->cycle_late_worker=0;
        if(hint>0){p->cycle.candidate_latched=1;p->cycle.outcome=NG2_RING_CANDIDATE;p->s.reason=NG2_REASON_GOODS;return 1;}
        return 0; /* Frozen failures can retain hints, never retry or adopt absence. */
    }
    if(now>p->cycle.deadline_ns||result->finished_ns>p->cycle.deadline_ns||result->status==NG2_RING_DEADLINE){
        int hint=p->restart_yield.s.pending?restart_yield_positive_hint(result):cycle_result_positive_hint(result);
        if(hint<0){cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);p->cycle_late_worker=0;return 1;}
        if(hint){
            cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
            p->cycle_late_worker=0;
            p->cycle.candidate_latched=1;p->cycle.outcome=NG2_RING_CANDIDATE;p->s.reason=NG2_REASON_GOODS;
            return 1;
        }
        if(result->status==NG2_RING_OK||result->status==NG2_RING_DEADLINE){
            if(cycle_retry_wait(p,now,1)||late_retake163(p,now,1))return 1;
        }
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 1;
    }
    p->late163=0;
    if(result->status!=NG2_RING_OK){cycle_failure(p,now,(int)result->status,NG2_REASON_CAPTURE);return 1;}
    if(result->outcome==NG2_RING_NEGATIVE&&!cycle_negative_witness(p,result)){
        cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);return 1;
    }
    p->cycle.pending=0;p->cycle_refresh_safe=0;p->cycle.status=NG2_RING_OK;p->cycle.outcome=(int)result->outcome;
    p->cycle.coverage=(int)result->coverage;p->cycle.assessment_ns=now;
    if(result->outcome==NG2_RING_TARGET||result->outcome==NG2_RING_CANDIDATE){
        memset(&p->transferred_view124,0,sizeof(p->transferred_view124));
        p->cycle_entered.active=0;
        restart_yield_invalidate(p);
        p->cycle.candidate_latched=1;p->cycle_queued_valid=0;
        p->cycle_current_active=0;
        p->cycle_full_framing=p->cycle_full_source_valid=p->cycle_full_data_active=0;
        if(p->entry.active)p->entry.stage=6;
        if(p->lower.active)p->lower.stage=6;
        if(p->upper.active){p->upper.stage=6;p->upper.valid=0;}
        p->s.reason=NG2_REASON_GOODS;
        p->cycle.state=NG2_CYCLE_HELD;++p->cycle.completed_shops;return 1;
    }
    if(initial_restart_assess(p,result,now))return 1;
    if(p->restart_yield.s.pending){
        NG2RestartYield *y=&p->restart_yield;int hint=restart_yield_positive_hint(result);
        if(!restart_yield_basis(p,now)||hint<0){cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);return 1;}
        if(hint){
            restart_yield_invalidate(p);p->cycle.candidate_latched=1;p->cycle.outcome=NG2_RING_CANDIDATE;
            p->cycle.state=NG2_CYCLE_HELD;p->s.reason=NG2_REASON_GOODS;return 1;
        }
        y->done|=y->current_kind;p->cycle.state=NG2_CYCLE_HELD;
        /* A clean veto does not certify this new floor absent or complete.
         * Its next run will resume and observe it independently. */
        p->cycle.outcome=NG2_RING_UNKNOWN;p->cycle.coverage=NG2_RING_COVERAGE_INCOMPLETE;
        p->cycle_queued_valid=0;return 1;
    }
    if(cycle_current_assess(p,result,now))return 1;
    if(cycle_current_start(p,result,now))return 1;
    if(cycle_current_data_start(p,result,now))return 1;
    if(result->outcome==NG2_RING_UNKNOWN&&entry_result_safe(result)
        &&(result->row_count||result->partial_count)&&cycle_result_positive_hint(result)==0)
        cycle_data_yield_pause(p,now);
    if(p->cycle_retry_only){
        if(p->cycle_retry_data&&cycle_data_retry_wait(p,result,now))return 1;
        p->cycle_retry_waiting=0;
        if(p->cycle_retry_blocked){cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;}
        if(result->outcome!=NG2_RING_NEGATIVE){
            p->cycle_queued_valid=0;p->cycle.state=NG2_CYCLE_HELD;++p->cycle.completed_shops;return 1;
        }
    }
    if(p->cycle_full_data_active){
        if(p->cycle_full_data_blocked||now>p->cycle_full_parent){
            cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 1;
        }
        if(result->outcome==NG2_RING_UNKNOWN){
            if(!entry_result_safe(result)||(!result->row_count&&!result->partial_count)){
                p->cycle_entered.active=0;
                p->cycle_full_framing=p->cycle_full_source_valid=p->cycle_full_data_active=0;
                p->cycle_queued_valid=0;p->cycle.state=NG2_CYCLE_HELD;++p->cycle.completed_shops;return 1;
            }
            if(p->cycle_queued_valid){
                NG2Scene queued=p->cycle_queued_scene;
                uint64_t id=p->cycle.queued_capture_id,start=p->cycle.queued_capture_start_ns,queued_prefix=p->cycle.queued_prefix;
                cycle_full_data_bind(p,&queued,id,start,queued_prefix,now);return 1;
            }
            /* The one original observation has not been issued. Its exact
             * return path remains available, but needs a later direct proof
             * and a new fit. This never restores a consumed actual MOVE. */
            p->cycle_full_framing=1;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;
            p->cycle.release_after_ns=now;return 1;
        }
        p->cycle_full_framing=p->cycle_full_source_valid=p->cycle_full_data_active=0;
        p->cycle_entered.active=0;
        p->cycle_queued_valid=0;
    }
    if(upper_assess(p,result,now))return 1;
    if(entry_assess(p,result,now))return 1;
    if(lower_assess(p,result,now))return 1;
    if((full_kind=cycle_full_admit(p,result,&p->cycle_full_choice))){
        p->cycle_full_spent=1;p->cycle_full_framing=1;p->cycle_full_direct172=full_kind==2;
        p->cycle_full_source=p->cycle_anchor;p->cycle_full_source_valid=1;
        p->cycle_full_source_id=p->cycle.capture_id;p->cycle_full_source_start=p->cycle.capture_start_ns;
        p->cycle_full_source_prefix=p->cycle.prefix;p->cycle_full_parent=p->cycle.continuation_deadline_ns;
        p->cycle_full_data_active=p->cycle_full_data_blocked=0;
        p->cycle_full_old_ordinal=p->cycle_full_choice.direction==NG2_UP?
            p->cycle_up_command.ordinal:event(p)->command.ordinal;
        p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
    }
    if(cycle_data_retry_wait(p,result,now))return 1;
    if(p->cycle_full_spent&&result->outcome!=NG2_RING_NEGATIVE){
        p->cycle.state=NG2_CYCLE_HELD;++p->cycle.completed_shops;return 1;
    }
    if(cycle_framing_admit(p,result)){
        if(entry_start(p,result,now))return 1;
        /* Empty remains UNKNOWN/INCOMPLETE. This separate, one-input credit
         * needs a later independent stationary frame and a new future ticket;
         * it never certifies target absence or a completed shop. */
        p->cycle_framing_credit=1;p->cycle_queued_valid=0;
        p->cycle.queued_capture_id=p->cycle.queued_capture_start_ns=p->cycle.queued_prefix=0;
        p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
    }
    if(cycle_empty_walk172(p,result)){
        /* A frame queued during the judgement shows the same place: the
         * goods come into view after the step, so it is not judged instead. */
        p->cycle_queued_valid=0;
        p->cycle.queued_capture_id=p->cycle.queued_capture_start_ns=p->cycle.queued_prefix=0;
        p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
    }
    if(p->cycle.partial&&result->outcome==NG2_RING_UNKNOWN&&result->partial_safe_no_positive==1
        &&result->coverage==NG2_RING_COVERAGE_INCOMPLETE&&!p->cycle.candidate_latched&&!p->cycle_restart_unproved){
        int r,s,refresh_safe=1,observed=result->row_count>0||result->partial_count>0;
        for(r=0;r<result->row_count;++r)for(s=0;s<3;++s)observed&=cycle_no_candidate(&result->rows[r].slots[s]);
        for(s=0;s<result->partial_count;++s)observed&=cycle_no_candidate(&result->partial[s]);
        for(r=0;r<result->row_count;++r)for(s=0;s<3;++s)refresh_safe&=cycle_binary_no_positive(&result->rows[r].slots[s]);
        for(s=0;s<result->partial_count;++s)refresh_safe&=cycle_binary_no_positive(&result->partial[s]);
        if(!observed){cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);return 1;}
        if(p->cycle_queued_valid){
            uint64_t id=p->cycle.queued_capture_id,start=p->cycle.queued_capture_start_ns,old_prefix=p->cycle.queued_prefix;
            ++p->cycle.job_id;p->cycle.pending=1;p->cycle.state=NG2_CYCLE_HOLD;
            p->cycle.worker_started_ns=p->cycle.assessment_ns=0;p->cycle_queued_valid=0;
            p->cycle.queued_capture_id=p->cycle.queued_capture_start_ns=p->cycle.queued_prefix=0;
            cycle_bind(p,&p->cycle_queued_scene,id,start,old_prefix);
            if(now>p->cycle.deadline_ns)cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
        }else if(!p->cycle.full_seen&&!p->cycle_pause_attempted){
            p->cycle_refresh_safe=refresh_safe;
            p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;
        }else p->cycle.state=NG2_CYCLE_HELD;
        return 1;
    }
    p->cycle.state=result->outcome==NG2_RING_NEGATIVE&&!p->cycle_restart_unproved?
        NG2_CYCLE_NEGATIVE_PAUSE:NG2_CYCLE_HELD;
    if(p->cycle_restart_unproved)p->s.reason=NG2_REASON_RESTART;
    ++p->cycle.completed_shops;
    return 1;
}
static int impl_cycle_assess(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,
    uint64_t now,const NG2RingResult *result){
    int accepted;if(!p)return 0;
    p->cycle_assessing=1;accepted=cycle_assess(p,job,capture,prefix,now,result);p->cycle_assessing=0;
    return accepted;
}
static int impl_cycle_durable(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,uint64_t now){
    if(!cycle_current(p,job,now)||p->cycle.pending||p->cycle.durable_ns||p->cycle_storage_error
        ||capture!=p->cycle.capture_id||prefix!=p->cycle.prefix||!p->cycle.pause_capture_id
        ||p->s.input_state||p->scene.state!=NG2_PAUSE||!fresh(p,now)
        ||p->last_observed_prefix!=p->s.last_completed_id)return 0;
    p->last_now=now;p->cycle.durable_ns=now;
    if(p->cycle.outcome==NG2_RING_NEGATIVE&&!p->cycle_restart_unproved)p->cycle.state=NG2_CYCLE_NEGATIVE_PERSIST;
    return 1;
}
static int impl_cycle_intent_commit(NG2Controller *p,uint64_t job,uint64_t command,
    uint64_t source,uint64_t prefix,uint64_t now){
    if(!cycle_current(p,job,now)||p->cycle.state!=NG2_CYCLE_NEGATIVE_RESTART
        ||p->cycle.outcome!=NG2_RING_NEGATIVE||p->cycle.status!=NG2_RING_OK
        ||!p->cycle.durable_ns||p->cycle.intent_ns||p->cycle_storage_error||p->cycle_restart_unproved
        ||p->s.input_state!=1||command!=p->command.id||command!=p->cycle.restart_command_id
        ||p->command.kind!=NG2_ACTION_RESTART||source!=p->command.source_capture_id
        ||prefix!=p->s.last_completed_id||prefix!=p->last_observed_prefix
        ||p->scene.state!=NG2_PAUSE||!p->scene.restart_label||!fresh(p,now)
        ||now>p->command.deadline_ns||now-p->s.started_ns>=180*SECOND
        ||(p->s.walk_started_ns&&now-p->s.walk_started_ns>=45*SECOND))return 0;
    p->last_now=now;p->cycle.intent_ns=now;return 1;
}
static int restart_yield_first_proof(const NG2Controller *p,uint64_t capture,uint64_t prefix,uint64_t now){
    const NG2RestartYield *y=&p->restart_yield;
    return y->s.enabled&&!y->s.invalid&&p->s.inputs>0&&y->first_start&&y->first_end&&y->ack
        &&capture==y->s.new_floor_capture_id&&prefix==y->s.restart_command_id&&prefix==y->s.prefix
        &&y->first_start>=y->ack&&y->first_end<=now&&now-y->first_start<=FRESH
        &&p->s.inputs==y->inputs&&p->s.moves==y->moves&&p->s.restarts==y->restarts
        &&ng2_fingerprint_changed(p->restart_fingerprint,y->first_fingerprint);
}
static int impl_cycle_outcome_commit(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,uint64_t now){
    int original=p&&restart_yield_first_proof(p,capture,prefix,now);
    if(!cycle_current(p,job,now)||p->cycle.state!=NG2_CYCLE_NEGATIVE_RESTART
        ||!capture||capture!=p->cycle.next_floor_capture_id||!p->cycle.intent_ns||!p->cycle.durable_ns
        ||p->cycle_storage_error||p->cycle.outcome_ns||p->s.input_state
        ||prefix!=p->s.last_completed_id||prefix!=p->last_observed_prefix
        ||(!original&&(p->scene.state!=NG2_FLOOR||!fresh(p,now)
            ||!ng2_fingerprint_changed(p->restart_fingerprint,p->scene.fingerprint)))
        ||now-p->s.started_ns>=180*SECOND
        ||(p->s.walk_started_ns&&now-p->s.walk_started_ns>=45*SECOND))return 0;
    p->last_now=now;p->cycle.outcome_ns=now;
    if(p->restart_yield.s.enabled&&!p->restart_yield.s.invalid&&p->s.inputs>0){
        NG2RestartYield *y=&p->restart_yield;
        if(!y->first_start||!y->first_end||!y->ack||p->cycle.status!=NG2_RING_OK
            ||p->cycle.outcome!=NG2_RING_NEGATIVE||p->cycle.coverage!=NG2_RING_COVERAGE_COMPLETE
            ||p->cycle.partial||p->cycle.candidate_latched){cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_RESTART);return 0;}
        y->prior=p->cycle;memcpy(y->fingerprint,p->restart_fingerprint,48);
        y->s.pending=1;y->s.old_job_id=job;y->s.restart_command_id=p->cycle.restart_command_id;
        y->s.new_floor_capture_id=capture;y->s.new_floor_start_ns=y->first_start;
        y->s.prefix=prefix;y->s.level_id=p->cycle.level_id+1;
        y->s.parent_deadline_ns=minimum(y->first_start+TRANSITION,session_bound(p));
        if(p->s.walk_started_ns)y->s.parent_deadline_ns=minimum(y->s.parent_deadline_ns,p->s.walk_started_ns+45*SECOND);
        y->inputs=p->s.inputs;y->moves=p->s.moves;y->restarts=p->s.restarts;
        if(p->scene.goods!=NG2_GOODS_UNKNOWN)y->required|=p->scene.goods==NG2_GOODS_PARTIAL?1:2;
    }
    ++p->cycle.level_id;
    p->cycle.state=NG2_CYCLE_SEARCH;p->cycle.candidate_latched=0;
    p->cycle_pause_attempted=p->cycle_storage_error=p->cycle_partial_credit=p->cycle_framing_credit=p->cycle_queued_valid=0;
    p->s.goods=0;p->s.reason=NG2_REASON_NONE;reset_level(p,now);
    remember_level_restart(p,p->cycle.restart_command_id,capture,prefix);
    if(p->restart_yield.s.pending)return 1;
    if(p->scene.goods!=NG2_GOODS_UNKNOWN){
        cycle_latch(p,&p->scene,now);
        cycle_bind(p,&p->scene,p->s.last_capture_id,p->s.last_capture_start_ns,prefix);
    }else{
        begin_initial_view(p,&p->scene,p->s.last_capture_id,p->s.last_capture_start_ns,p->s.last_capture_end_ns);
        start_floor(p,&p->scene,p->s.last_capture_id,p->s.last_capture_end_ns);
    }
    return 1;
}
static int impl_cycle_fail(NG2Controller *p,uint64_t job,uint64_t now,int32_t reason){
    if(!cycle_current(p,job,now))return 0;
    if(reason<1||reason>NG2_REASON_GEOMETRY)reason=NG2_REASON_CAPTURE;
    p->last_now=now;cycle_failure(p,now,NG2_RING_KERNEL,reason);return 1;
}
static int impl_cycle_storage_failed(NG2Controller *p,uint64_t job,uint64_t now){
    if(!cycle_current(p,job,now))return 0;
    p->last_now=now;p->cycle_storage_error=1;
    if(p->cycle.next_floor_capture_id)p->cycle_pause_attempted=0;
    cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_CAPTURE);return 1;
}

/* Opt-in irregular observations are immutable, same-call companions. They
 * never replace normal Scene/Motion, and NONE grants no input authority. */
static int irregular_observation_ok(const NG2IrregularObservation *o){
    int i;
    if(!o||o->abi_version!=1||o->struct_size!=sizeof(*o)||o->kind<0||o->kind>3
        ||o->glyph_intersection<0||o->glyph_union<o->glyph_intersection||o->glyph_union>6480
        ||o->hud_mask<0||o->hud_mask>15||o->empty_hearts<0||o->empty_hearts>3
        ||o->matches<0||o->matches>2||o->left<0||o->top<0||o->width<0||o->height<0
        ||o->left>896||o->top>414||o->width>896-o->left||o->height>414-o->top
        ||o->enemy_mask>15)return 0;
    for(i=0;i<3;++i)if(o->heart_inter[i]<0||o->heart_union[i]<o->heart_inter[i]
        ||o->heart_inter[i]>382||o->heart_union[i]>625||o->heart_red[i]<0||o->heart_red[i]>306
        ||o->heart_dark[i]<0||o->heart_dark[i]>306
        ||o->heart_bright[i]<0||o->heart_bright[i]>306)return 0;
    for(i=0;i<4;++i)if(o->enemy_matches[i]<0||o->enemy_matches[i]>2
        ||o->enemy_inter[i]<0||o->enemy_union[i]<o->enemy_inter[i]||o->enemy_union[i]>5304
        ||o->enemy_left[i]<0||o->enemy_left[i]>896||o->enemy_top[i]<0||o->enemy_top[i]>414
        ||o->enemy_width[i]<0||o->enemy_width[i]>896-o->enemy_left[i]
        ||o->enemy_height[i]<0||o->enemy_height[i]>414-o->enemy_top[i]
        ||o->enemy_body_luma[i]<0||o->enemy_body_luma[i]>696
        ||o->enemy_body_saturation[i]<0||o->enemy_body_saturation[i]>696
        ||o->enemy_red_outside[i]<0||o->enemy_red_outside[i]>5304
        ||o->enemy_heart_count[i]<0||o->enemy_heart_count[i]>3)return 0;
    return 1;
}
static int irregular_death_present(const NG2IrregularObservation *o){
    return irregular_observation_ok(o)&&(o->matches==1||o->matches==2)
        &&o->left==312&&o->top==312&&o->width==270&&o->height==24
        &&o->glyph_intersection<=522&&o->glyph_union>=522&&100*o->glyph_intersection>=64*o->glyph_union
        &&(o->matches==2||100*o->glyph_intersection>=90*522);
}
static int irregular_death(const NG2IrregularObservation *o){
    int i;
    if(!irregular_death_present(o)||o->kind!=NG2_IRREGULAR_IMAGE_DEATH
        ||o->matches!=1||o->hud_mask!=15||o->empty_hearts!=3
        ||o->left!=312||o->top!=312||o->width!=270||o->height!=24
        ||o->glyph_union<522||100*o->glyph_intersection<64*o->glyph_union
        ||100*o->glyph_intersection<90*522)return 0;
    for(i=0;i<3;++i)if(o->heart_union[i]<382
        ||100*o->heart_inter[i]<90*o->heart_union[i]||100*o->heart_inter[i]<95*382
        ||o->heart_red[i]<225||o->heart_dark[i]<192||o->heart_bright[i]>48)return 0;
    return 1;
}
/* Reuse the original companion validation and death-presence test. A normal
 * Scene alone cannot contradict an unsupported or malformed UI companion. */
static int restart_yield_ui_source(const NG2Controller *p,uint64_t id,uint64_t start,uint64_t now,int same_call){
    return p->irregular.enabled&&(!same_call||p->irregular_call)&&p->irregular_observation_valid
        &&p->irregular_observation_id==id&&now>=start&&now-start<=FRESH
        &&irregular_observation_ok(&p->irregular_observation)
        &&!irregular_death_present(&p->irregular_observation)
        &&p->irregular_observation.kind!=NG2_IRREGULAR_IMAGE_DEATH
        &&p->irregular_observation.kind!=NG2_IRREGULAR_IMAGE_RESTART;
}
static int irregular_restart(const NG2IrregularObservation *o){
    return irregular_observation_ok(o)&&o->kind==NG2_IRREGULAR_IMAGE_RESTART&&o->matches==1
        &&o->left>=160&&o->left<=555&&o->top>=60&&o->top<=332
        &&o->width==181&&o->height==28&&o->glyph_intersection<=223&&o->glyph_union>=223
        &&o->glyph_union-223+o->glyph_intersection>=212
        &&o->glyph_union-223+o->glyph_intersection<=237
        &&100*o->glyph_intersection>=94*o->glyph_union&&100*o->glyph_intersection>=95*223;
}
static int irregular_enemy(const NG2IrregularObservation *o,int d){
    int j=d-1,n,cx,cy,w,h,l,t;
    if(d<1||d>4||!irregular_observation_ok(o)||o->kind!=NG2_IRREGULAR_IMAGE_ENEMY
        ||o->hud_mask!=15||!(o->enemy_mask&(1u<<j))||o->enemy_matches[j]!=1)return 0;
    n=o->enemy_heart_count[j];cx=448+36*dx[d];cy=207+36*dy[d];
    w=o->enemy_width[j];h=o->enemy_height[j];l=o->enemy_left[j];t=o->enemy_top[j];
    return n>=1&&n<=3&&w>=15+17*(n-1)&&w<=15+19*(n-1)&&h>=13&&h<=14
        &&l>=cx-68&&l+w<=cx+68&&t>=cy-43&&t+h<=cy-4
        &&abs(2*l+w-2*cx)<=12&&2*t+h-2*cy>=-64&&2*t+h-2*cy<=-24
        &&o->enemy_inter[j]<=137*n&&o->enemy_union[j]>=137*n&&o->enemy_red_outside[j]==o->enemy_union[j]-137*n
        &&o->enemy_red_outside[j]<=64&&100*o->enemy_inter[j]>=90*o->enemy_union[j]
        &&100*o->enemy_inter[j]>=93*137*n
        &&o->enemy_body_luma[j]>=48&&o->enemy_body_saturation[j]>=96;
}
static int irregular_active(const NG2Controller *p){
    return p->irregular.enabled&&p->irregular.stage!=NG2_IRREGULAR_IDLE;
}
static void irregular_clear_first(NG2Controller *p){
    p->irregular_first_id=p->irregular_first_start=p->irregular_first_end=p->irregular_first_command=0;
    if(!irregular_active(p))p->irregular.proof_capture_id=p->irregular.before_capture_id=0;
}
static void irregular_frame(NG2Controller *p,const NG2Scene *scene,uint64_t id,
                            uint64_t start,uint64_t end,uint64_t prefix){
    p->scene=*scene;p->have_scene=1;p->last_observed_prefix=prefix;
    p->s.last_capture_id=id;p->s.last_capture_start_ns=start;p->s.last_capture_end_ns=end;
    p->s.paused=scene->state==NG2_PAUSE;++p->s.accepted_frames;p->irregular.prefix=prefix;
}
static void irregular_keep_goods(NG2Controller *p,const NG2Scene *scene,uint64_t id,
                                  uint64_t start,uint64_t end,uint64_t prefix){
    if(p->irregular_goods_id||scene->state!=NG2_FLOOR||scene->goods==NG2_GOODS_UNKNOWN)return;
    p->irregular_goods=*scene;p->irregular_goods_id=id;p->irregular_goods_start=start;
    p->irregular_goods_end=end;p->irregular_goods_prefix=prefix;
    /* In OUTCOME this triple is only a bounded raw-image retention hint.
     * There is no normal job, pending worker, or input permission yet. */
    p->cycle.queued_capture_id=id;p->cycle.queued_capture_start_ns=start;p->cycle.queued_prefix=prefix;
    p->cycle_queued_valid=0;
}
static void irregular_hold(NG2Controller *p,uint64_t now,int held){
    if(!p->irregular.enabled)return;
    p->irregular.stage=NG2_IRREGULAR_HELD;
    if(!p->irregular.held_reason||held==NG2_IRREGULAR_CANDIDATE||held==NG2_IRREGULAR_UNKNOWN_INPUT)
        p->irregular.held_reason=held;
    p->irregular.prefix=p->s.last_completed_id;p->preparation_epoch=0;
    if(p->s.input_state==1)not_sent(p,now,NG2_REASON_SCREEN);
    clear_slots(p);clear_model(p);p->proof_capture_id=p->proof_deadline=0;
    if(p->s.input_state==3)end_visual_wait(p);
    if(!p->irregular_ring_pending&&p->s.input_state!=2&&!p->s.terminal)
        terminal(p,now,held==NG2_IRREGULAR_UNKNOWN_INPUT?NG2_REASON_UNKNOWN_INPUT:
            held==NG2_IRREGULAR_CANDIDATE?NG2_REASON_GOODS:
            held==NG2_IRREGULAR_STORAGE?NG2_REASON_CAPTURE:
            held==NG2_IRREGULAR_LIMIT?NG2_REASON_LIMIT:NG2_REASON_SCREEN);
}
static void irregular_start(NG2Controller *p,int kind,uint64_t id,uint64_t now){
    int episodes=p->irregular.episodes+1;uint64_t first=p->irregular_first_id;
    uint64_t before=p->command.kind==NG2_ACTION_MOVE?p->command.source_capture_id:p->irregular_live_id;
    uint64_t parent=minimum(now+TRANSITION,session_bound(p));
    if(p->s.walk_started_ns)parent=minimum(parent,p->s.walk_started_ns+45*SECOND);
    memset(&p->irregular,0,sizeof(p->irregular));p->irregular.abi_version=1;
    p->irregular.struct_size=sizeof(p->irregular);p->irregular.enabled=1;
    p->irregular.kind=kind;p->irregular.episodes=episodes;p->irregular.episode_id=(uint64_t)episodes;
    p->irregular.trigger_capture_id=id;p->irregular.before_capture_id=before;
    p->irregular.live_baseline_capture_id=p->irregular_live_id;
    p->irregular.proof_capture_id=kind==NG2_IRREGULAR_STALLED?first:0;
    p->irregular.prefix=p->irregular_trigger_prefix=p->s.last_completed_id;
    p->irregular.trigger_ns=now;p->irregular.parent_deadline_ns=parent;
    p->irregular_floor_start=p->irregular_floor_end=p->irregular_floor_prefix=0;
    p->irregular_goods_id=p->irregular_goods_start=p->irregular_goods_end=p->irregular_goods_prefix=0;
    p->irregular_restart_ui=0;
    memcpy(p->irregular_baseline,p->irregular_live.fingerprint,48);
    p->irregular_move_before=p->before;
    p->irregular_ring_pending=p->cycle.pending!=0;
    p->irregular_ring_job=p->cycle.job_id;p->irregular_ring_capture=p->cycle.capture_id;
    p->irregular_ring_prefix=p->cycle.prefix;p->irregular_ring_deadline=p->cycle.deadline_ns;
    p->irregular.stage=p->irregular_ring_pending?NG2_IRREGULAR_QUIESCE:NG2_IRREGULAR_CHECKPOINT;
    not_sent(p,now,NG2_REASON_SCREEN);if(p->s.input_state==3)end_visual_wait(p);
    clear_slots(p);clear_model(p);clear_stationary_wait(p);
    p->proof_capture_id=p->proof_deadline=p->preparation_epoch=0;
    p->entry.active=p->lower.active=0;p->cycle_partial_credit=p->cycle_framing_credit=0;
    p->cycle_full_framing=p->cycle_full_source_valid=p->cycle_full_data_active=0;
    p->passage_wait_kind=0;p->gate_refresh_state=0;p->terrain_refresh_active=p->observation_refresh_active=0;
    p->restart_intent=p->restart_pending=p->crack_leave164=0;p->s.phase=NG2_PHASE_FINISH;
    p->cycle.state=NG2_CYCLE_HELD;
    if(p->cycle.candidate_latched)irregular_hold(p,now,NG2_IRREGULAR_CANDIDATE);
    else if(!p->irregular_live_id)irregular_hold(p,now,NG2_IRREGULAR_BASELINE_UNAVAILABLE);
    else if(p->s.restarts>=restart_budget(p)||p->s.inputs>=16||episodes>12||now>=parent)
        irregular_hold(p,now,NG2_IRREGULAR_LIMIT);
}
static int irregular_blocked(NG2Controller *p,const NG2Scene *scene,uint64_t id,
                             uint64_t start,uint64_t end,const NG2Motion *motion){
    const NG2ControllerEvent *e=event(p);int i,d=p->command.direction;
    uint64_t earliest=maximum(p->ack_ns,p->command.target_ns+80000000);
    if(!p->irregular.enabled||irregular_active(p))return 0;
    if(motion->kind!=NG2_BLOCKED||motion->dx||motion->dy){
        if(motion->kind==NG2_MOVED)irregular_clear_first(p);
        return 0;
    }
    if(!p->irregular_call||!p->irregular_observation_valid||p->irregular_observation_id!=id
        ||!irregular_enemy(&p->irregular_observation,d)||!p->irregular_lead_before
        ||!p->s.lead_confirmed||!p->command_period||p->s.input_state!=3
        ||!p->motion_wait.active||p->finish_requested||p->cycle.candidate_latched
        ||p->s.last_completed_id!=p->command.id||p->last_observed_prefix!=p->command.id
        ||!e||e->outcome!=2||!e->begin_ns||e->end_ns!=p->ack_ns
        ||p->before.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||tile(&p->before,dx[d],dy[d])!=NG2_TILE_FLOOR
        ||(tile(scene,dx[d],dy[d])!=NG2_TILE_FLOOR&&tile(scene,dx[d],dy[d])!=NG2_TILE_UNKNOWN)
        ||protected_at(&p->before,0,0)||protected_at(&p->before,dx[d],dy[d])
        ||protected_at(scene,0,0)||protected_at(scene,dx[d],dy[d])){
        irregular_clear_first(p);return 0;
    }
    for(i=0;i<NG2_TILE_COUNT;++i)if(p->before.protected_cells[i]!=scene->protected_cells[i]
        ||((p->before.tiles[i]==NG2_TILE_GOLD||p->before.tiles[i]==NG2_TILE_ITEM
                ||scene->tiles[i]==NG2_TILE_GOLD||scene->tiles[i]==NG2_TILE_ITEM)
            &&p->before.tiles[i]!=scene->tiles[i])){irregular_clear_first(p);return 0;}
    if(!p->irregular_first_id){
        if(p->motion_wait.attempts>=MOTION_ASSESSMENTS||start>p->motion_wait.deadline_ns
            ||p->command_period>p->motion_wait.deadline_ns-start){irregular_clear_first(p);return 0;}
        p->irregular_first_id=id;p->irregular_first_start=start;p->irregular_first_end=end;
        p->irregular_first_command=p->command.id;p->irregular_first_enemy=p->irregular_observation;
        p->irregular.proof_capture_id=id;p->irregular.before_capture_id=p->command.source_capture_id;
        p->irregular.live_baseline_capture_id=p->irregular_live_id;return 1;
    }
    if(p->irregular_first_command!=p->command.id||id<=p->irregular_first_id
        ||start<=p->irregular_first_end){irregular_clear_first(p);return 0;}
    if(start-p->irregular_first_start<p->command_period||start-earliest<p->command_period){
        if(p->motion_wait.attempts<MOTION_ASSESSMENTS)return 1;
        irregular_clear_first(p);return 0;
    }
    irregular_start(p,NG2_IRREGULAR_STALLED,id,p->observe_now);return 1;
}
static int impl_enable_irregular(NG2Controller *p){
    if(!p||!p->cycle_enabled||p->irregular.enabled||p->s.capture_count||p->have_scene||p->event_count)return 0;
    p->irregular.abi_version=1;p->irregular.struct_size=sizeof(p->irregular);p->irregular.enabled=1;return 1;
}
int ng2_controller_irregular_status(const NG2Controller *p,NG2ControllerIrregularStatus *out){
    if(!p||!out)return 0;
    *out=p->irregular;out->abi_version=1;out->struct_size=sizeof(*out);return 1;
}
static int irregular_current(NG2Controller *p,uint64_t episode,uint64_t now){
    return p&&p->irregular.enabled&&episode&&episode==p->irregular.episode_id
        &&valid_time(now)&&now>=p->last_now&&!p->s.terminal;
}
static int impl_irregular_ring_settled(NG2Controller *p,uint64_t episode,uint64_t job,
    uint64_t capture,uint64_t prefix,const NG2RingResult *r,uint64_t now){
    int positive;
    if(!p||!p->irregular.enabled||episode!=p->irregular.episode_id||!episode
        ||!p->irregular_ring_pending||job!=p->irregular_ring_job
        ||capture!=p->irregular_ring_capture||prefix!=p->irregular_ring_prefix
        ||p->s.terminal||p->irregular.held_reason==NG2_IRREGULAR_CONTROL_INVALID
        ||p->irregular.held_reason==NG2_IRREGULAR_UNKNOWN_INPUT
        ||!valid_time(now)||now<p->last_now)return 0;
    p->last_now=now;p->irregular_ring_pending=0;p->cycle.pending=0;
    if(!r||r->abi!=NG2_RING_ABI||r->size!=sizeof(*r)||r->status>NG2_RING_KERNEL
        ||r->outcome>NG2_RING_NEGATIVE||r->coverage>NG2_RING_COVERAGE_COMPLETE
        ||r->row_count<0||r->row_count>4||r->partial_count<0||r->partial_count>12
        ||r->selected_row < -1||r->selected_row>=r->row_count
        ||r->selected_partial < -1||r->selected_partial>=r->partial_count
        ||r->partial_safe_no_positive>1
        ||r->started_ns<p->cycle.worker_started_ns||r->finished_ns<r->started_ns||r->finished_ns>now){
        irregular_hold(p,now,NG2_IRREGULAR_CLASSIFICATION);return 1;}
    positive=r->status==NG2_RING_OK&&(r->outcome==NG2_RING_TARGET||r->outcome==NG2_RING_CANDIDATE);
    if(positive){p->cycle.candidate_latched=1;irregular_hold(p,now,NG2_IRREGULAR_CANDIDATE);return 1;}
    if(r->status!=NG2_RING_OK||now>p->irregular_ring_deadline||now>p->irregular.parent_deadline_ns){
        irregular_hold(p,now,NG2_IRREGULAR_CLASSIFICATION);return 1;}
    if(p->irregular.stage==NG2_IRREGULAR_QUIESCE)p->irregular.stage=NG2_IRREGULAR_CHECKPOINT;
    else if(p->irregular.stage==NG2_IRREGULAR_HELD)irregular_hold(p,now,p->irregular.held_reason);
    return 1;
}
static int impl_irregular_durable(NG2Controller *p,uint64_t episode,uint64_t capture,
                                     uint64_t prefix,uint64_t now){
    if(!irregular_current(p,episode,now)||p->irregular.stage!=NG2_IRREGULAR_CHECKPOINT
        ||p->irregular_ring_pending||p->cycle.candidate_latched||p->irregular.durable_ns
        ||capture!=p->irregular.trigger_capture_id||prefix!=p->irregular_trigger_prefix
        ||prefix!=p->s.last_completed_id||p->s.input_state)return 0;
    p->last_now=now;
    if(now>p->irregular.parent_deadline_ns){irregular_hold(p,now,NG2_IRREGULAR_DEADLINE);return 0;}
    p->irregular.durable_ns=now;p->irregular.stage=p->irregular.kind==NG2_IRREGULAR_DEATH?
        NG2_IRREGULAR_DEATH_CONTINUE:NG2_IRREGULAR_PAUSE;return 1;
}
static int irregular_ui(const NG2Controller *p,int kind){
    const NG2IrregularObservation *o=&p->irregular_observation;
    if(!p->have_scene||p->last_observed_prefix!=p->s.last_completed_id
        ||!p->irregular_observation_valid||p->irregular_observation_id!=p->s.last_capture_id)return 0;
    if(kind==NG2_ACTION_DEATH_CONTINUE)return p->irregular_observation_valid&&irregular_death(o);
    if(p->irregular_observation_valid&&irregular_death_present(o))return 0;
    if(kind==NG2_ACTION_PAUSE)return p->scene.state==NG2_FLOOR
        &&!(p->irregular_observation_valid&&irregular_death(o));
    if(kind!=NG2_ACTION_RESTART)return 0;
    if(p->scene.state==NG2_PAUSE&&p->scene.restart_label)return 1;
    return p->irregular.kind==NG2_IRREGULAR_DEATH&&p->irregular_menu_ready
        &&p->irregular_observation_valid&&irregular_restart(o)
        &&abs(o->left-p->irregular_menu.left)<=2&&abs(o->top-p->irregular_menu.top)<=2;
}
static int irregular_restart_ticket(const NG2Controller *p){
    if(p->command.kind!=NG2_ACTION_RESTART||p->command.id!=p->irregular.restart_command_id
        ||!irregular_ui(p,NG2_ACTION_RESTART))return 0;
    /* Equal points do not make two different UI kinds interchangeable. */
    if(p->irregular_restart_ui==1)return p->scene.state==NG2_PAUSE&&p->scene.restart_label
        &&p->command.x==144&&p->command.y==448;
    return p->irregular_restart_ui==2&&p->scene.state!=NG2_PAUSE
        &&p->command.x==400-p->irregular_observation.top
        &&p->command.y==p->irregular_observation.left+91;
}
static int impl_irregular_intent_commit(NG2Controller *p,uint64_t episode,uint64_t command,
    uint64_t source,uint64_t prefix,uint64_t now){
    int kind;
    if(!irregular_current(p,episode,now)||p->irregular.stage==NG2_IRREGULAR_HELD
        ||!p->irregular.durable_ns||p->irregular_ring_pending||p->cycle.candidate_latched
        ||p->s.input_state!=1||command!=p->command.id||source!=p->command.source_capture_id
        ||prefix!=p->s.last_completed_id||prefix!=p->last_observed_prefix
        ||now>p->command.deadline_ns||now>p->irregular.parent_deadline_ns||!fresh(p,now))return 0;
    kind=p->command.kind;
    if(!irregular_ui(p,kind))return 0;
    if(kind==NG2_ACTION_DEATH_CONTINUE&&p->irregular.stage==NG2_IRREGULAR_DEATH_CONTINUE
        &&command==p->irregular.continue_command_id&&!p->irregular.continue_intent_ns)
        p->irregular.continue_intent_ns=now;
    else if(kind==NG2_ACTION_RESTART&&p->irregular.stage==NG2_IRREGULAR_RESTART_READY
        &&command==p->irregular.restart_command_id&&!p->irregular.restart_intent_ns
        &&(p->irregular.kind!=NG2_IRREGULAR_DEATH||p->irregular.continue_outcome_ns)
        &&irregular_restart_ticket(p))
        p->irregular.restart_intent_ns=now;
    else return 0;
    p->last_now=now;return 1;
}
static int impl_irregular_outcome_commit(NG2Controller *p,uint64_t episode,int32_t kind,
    uint64_t command,uint64_t capture,uint64_t prefix,uint64_t now){
    if(!irregular_current(p,episode,now)||p->irregular.stage==NG2_IRREGULAR_HELD
        ||p->cycle.candidate_latched||p->s.input_state||prefix!=p->s.last_completed_id
        ||prefix!=p->last_observed_prefix||now>p->irregular.parent_deadline_ns)return 0;
    if(kind==NG2_ACTION_DEATH_CONTINUE&&p->irregular.stage==NG2_IRREGULAR_WAIT_MENU
        &&command==p->irregular.continue_command_id&&capture==p->irregular.continue_capture_id
        &&capture&&p->irregular.continue_intent_ns&&!p->irregular.continue_outcome_ns){
        p->irregular.continue_outcome_ns=now;
        if(fresh(p,now)&&irregular_ui(p,NG2_ACTION_PAUSE))p->irregular.stage=NG2_IRREGULAR_PAUSE;
        else if(fresh(p,now)&&irregular_ui(p,NG2_ACTION_RESTART))p->irregular.stage=NG2_IRREGULAR_RESTART_READY;
    }else if(kind==NG2_ACTION_RESTART&&p->irregular.stage==NG2_IRREGULAR_OUTCOME
        &&command==p->irregular.restart_command_id&&capture==p->irregular.next_floor_capture_id
        &&capture&&p->irregular.restart_intent_ns&&!p->irregular.outcome_ns
        &&p->irregular_floor.state==NG2_FLOOR&&p->irregular_floor_prefix==prefix
        &&p->irregular_floor_end>p->irregular_floor_start
        &&ng2_fingerprint_changed(p->irregular_baseline,p->irregular_floor.fingerprint)){
        p->irregular.outcome_ns=now;++p->s.restarts;++p->cycle.level_id;
        reset_level(p,now);remember_level_restart(p,command,capture,prefix);
        begin_initial_view(p,&p->irregular_floor,capture,p->irregular_floor_start,p->irregular_floor_end);
        p->irregular_live=p->irregular_floor;p->irregular_live_id=capture;
        p->s.goods=0;p->cycle.state=NG2_CYCLE_SEARCH;p->cycle.pending=0;
        p->cycle_pause_attempted=p->cycle_storage_error=0;
        /* The accepted first floor is immutable evidence while the writer
         * drains. A later UNKNOWN is no permission to discard its products.
         * Binding retains the source's own clocks and normal worker bounds;
         * this never installs old pixels as current UI authority. */
        if(p->irregular_goods_id){
            cycle_latch(p,&p->irregular_goods,now);
            cycle_bind(p,&p->irregular_goods,p->irregular_goods_id,
                p->irregular_goods_start,p->irregular_goods_prefix);
        }
    }else return 0;
    p->last_now=now;return 1;
}
static int impl_irregular_storage_failed(NG2Controller *p,uint64_t episode,uint64_t now){
    if(!irregular_current(p,episode,now)||!irregular_active(p)
        ||p->irregular.outcome_ns||p->irregular.stage==NG2_IRREGULAR_HELD)return 0;
    p->last_now=now;irregular_hold(p,now,NG2_IRREGULAR_STORAGE);return 1;
}
static int irregular_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,
                             uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    int qualified=p->irregular_call&&p->irregular_observation_valid&&p->irregular_observation_id==id
        &&now>=start&&now-start<=FRESH;
    int death=qualified
        &&irregular_death(&p->irregular_observation);
    int death_present=qualified
        &&irregular_death_present(&p->irregular_observation);
    if(!p->irregular.enabled)return 0;
    p->irregular.prefix=prefix;
    if(!qualified){
        if(irregular_active(p)){irregular_frame(p,scene,id,start,end,prefix);return 1;}
        return 0;
    }
    if(p->irregular.stage==NG2_IRREGULAR_OUTCOME&&p->irregular.outcome_ns){
        p->irregular.stage=NG2_IRREGULAR_IDLE;p->irregular.kind=NG2_IRREGULAR_NONE;
        p->irregular.held_reason=0;p->irregular_menu_ready=0;irregular_clear_first(p);
    }
    if(!irregular_active(p)){
        if(death&&!p->finish_requested){
            if(p->s.input_state==3&&start<p->ack_ns)return 0;
            irregular_frame(p,scene,id,start,end,prefix);
            if(p->s.input_state==1){p->irregular_death_wait=1;p->irregular_death_wait_capture=id;return 1;}
            if(p->s.input_state==2||p->s.input_state==4)return 1;
            if(p->irregular_death_wait&&id<=p->irregular_death_wait_capture)return 1;
            p->irregular_death_wait=0;irregular_start(p,NG2_IRREGULAR_DEATH,id,now);return 1;
        }
        if(death_present){irregular_frame(p,scene,id,start,end,prefix);
            irregular_hold(p,now,NG2_IRREGULAR_INVALID_UI);return 1;}
        if(p->irregular_death_wait){
            if(p->s.input_state)return 1;
            p->irregular_death_wait=0;finish(p,now,NG2_REASON_SCREEN);return 1;
        }
        if(scene->state==NG2_FLOOR&&!death_present){p->irregular_live=*scene;p->irregular_live_id=id;
            p->irregular.live_baseline_capture_id=id;}
        return 0;
    }
    irregular_frame(p,scene,id,start,end,prefix);
    if(p->cycle.candidate_latched){irregular_hold(p,now,NG2_IRREGULAR_CANDIDATE);return 1;}
    if(now>p->irregular.parent_deadline_ns){
        irregular_hold(p,now,p->irregular.stage==NG2_IRREGULAR_WAIT_MENU?
            NG2_IRREGULAR_MENU_UNRECOGNIZED:NG2_IRREGULAR_DEADLINE);return 1;}
    if(p->irregular.stage==NG2_IRREGULAR_HELD)return 1;
    if(p->irregular.stage==NG2_IRREGULAR_RESTART_READY&&p->s.input_state==1
        &&p->command.kind==NG2_ACTION_RESTART&&!irregular_restart_ticket(p)){
        irregular_hold(p,now,NG2_IRREGULAR_INVALID_UI);return 1;
    }
    if(p->irregular.stage==NG2_IRREGULAR_OUTCOME&&!p->irregular.outcome_ns&&!death_present)
        irregular_keep_goods(p,scene,id,start,end,prefix);
    if(death&&p->irregular.kind==NG2_IRREGULAR_STALLED){
        if(p->irregular.stage==NG2_IRREGULAR_PAUSE&&p->irregular.durable_ns&&!p->s.input_state){
            /* The existing checkpoint and all original proof/D identities
             * survive. Runtime persists this fresh DEATH with its distinct
             * continue intent; no new episode or reservation is created. */
            p->irregular.kind=NG2_IRREGULAR_DEATH;
            p->irregular.stage=NG2_IRREGULAR_DEATH_CONTINUE;
        }else irregular_hold(p,now,NG2_IRREGULAR_INVALID_UI);
        return 1;
    }
    if(p->s.input_state==3&&start>=p->ack_ns){
        NG2ControllerEvent *e=event(p);
        if(p->command.kind==NG2_ACTION_DEATH_CONTINUE&&p->irregular.stage==NG2_IRREGULAR_WAIT_MENU){
            if(!p->irregular.continue_capture_id){p->irregular.continue_capture_id=id;
                e->observed_capture_id=id;end_visual_wait(p);}
        }else if(p->command.kind==NG2_ACTION_PAUSE&&p->irregular.stage==NG2_IRREGULAR_PAUSE
            &&scene->state==NG2_PAUSE&&scene->restart_label&&!death_present){
            p->irregular.pause_capture_id=id;e->observed_capture_id=id;end_visual_wait(p);
            p->s.paused=1;p->irregular.stage=NG2_IRREGULAR_RESTART_READY;
        }else if(p->command.kind==NG2_ACTION_RESTART&&p->irregular.stage==NG2_IRREGULAR_WAIT_RESTART
            &&scene->state==NG2_FLOOR&&!death_present&&p->irregular.live_baseline_capture_id
            &&ng2_fingerprint_changed(p->irregular_baseline,scene->fingerprint)){
            p->irregular.next_floor_capture_id=id;e->observed_capture_id=id;end_visual_wait(p);
            p->irregular_floor=*scene;p->irregular_floor_start=start;
            p->irregular_floor_end=end;p->irregular_floor_prefix=prefix;
            p->irregular.stage=NG2_IRREGULAR_OUTCOME;
            irregular_keep_goods(p,scene,id,start,end,prefix);return 1;
        }
    }
    if(p->irregular.stage==NG2_IRREGULAR_WAIT_MENU&&!p->s.input_state&&!death_present){
        const NG2IrregularObservation *o=&p->irregular_observation;
        if(p->irregular_observation_valid&&irregular_restart(o)){
            if(!p->irregular_menu_id){p->irregular_menu=*o;p->irregular_menu_id=id;
                p->irregular_menu_end=end;
            }else if(id>p->irregular_menu_id&&start>p->irregular_menu_end
                &&abs(o->left-p->irregular_menu.left)<=2&&abs(o->top-p->irregular_menu.top)<=2)
                p->irregular_menu_ready=1;
            else {p->irregular_menu_id=0;p->irregular_menu_ready=0;}
        }else if(scene->state!=NG2_PAUSE){p->irregular_menu_id=0;p->irregular_menu_ready=0;}
        if(p->irregular.continue_outcome_ns){
            if(scene->state==NG2_FLOOR)p->irregular.stage=NG2_IRREGULAR_PAUSE;
            else if(irregular_ui(p,NG2_ACTION_RESTART))p->irregular.stage=NG2_IRREGULAR_RESTART_READY;
        }
    }
    return 1;
}
static void initial_restart_parent(NG2Controller *p,uint64_t id,uint64_t start,
    uint64_t end,uint64_t prefix,uint64_t now){
    NG2InitialRestart *initial=&p->initial_restart;
    uint64_t fresh_end=start<NS_LIMIT-FRESH?start+FRESH:NS_LIMIT-1;
    uint64_t transition_end=now<NS_LIMIT-TRANSITION?now+TRANSITION:NS_LIMIT-1;
    if(initial->parent)return;
    initial->source=id;initial->source_start=start;initial->source_end=end;initial->source_prefix=prefix;
    initial->parent=minimum(fresh_end,minimum(transition_end,session_bound(p)));
    if(p->s.walk_started_ns)initial->parent=minimum(initial->parent,p->s.walk_started_ns+45*SECOND);
}
/* Return1 only when this explicit initialization owns the current UI frame.
 * Its first qualified FLOOR falls through to the ordinary goods/source path. */
static int initial_restart_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2InitialRestart *initial=&p->initial_restart;
    if(!initial_restart_active(p)||p->finish_requested)return 0;
    if(p->cycle.candidate_latched){initial->stage=NG2_INITIAL_HELD;return 0;}
    if(initial->parent&&now>=initial->parent){
        initial->stage=NG2_INITIAL_HELD;finish(p,now,NG2_REASON_RESTART);return 0;
    }
    if(initial->stage==NG2_INITIAL_FLOOR){
        int qualified=initial->ack&&p->s.input_state==3&&p->command.id==initial->restart
            &&p->command.kind==NG2_ACTION_RESTART&&prefix==initial->restart
            &&scene->state==NG2_FLOOR&&start>=initial->ack
            &&now>=initial->ack&&now-initial->ack<TRANSITION
            &&restart_yield_ui_source(p,id,start,now,1)&&p->irregular_observation.hud_mask==15;
        if(qualified){
            event(p)->observed_capture_id=id;end_visual_wait(p);
            reset_level(p,end);++p->s.restarts;
            /* This is UI completion, not proof of a changed old world. No
             * level increment, remember_level_restart or finite-yield token. */
            initial->stage=NG2_INITIAL_DONE;p->s.reason=NG2_REASON_NONE;
            begin_initial_view(p,scene,id,start,end);
            return 0;
        }
        if(scene->goods!=NG2_GOODS_UNKNOWN){initial->stage=NG2_INITIAL_HELD;return 0;}
        cycle_scene(p,scene,id,start,end,prefix);return 1;
    }
    if(initial->stage==NG2_INITIAL_VETO)return 0;
    if(!restart_yield_ui_source(p,id,start,now,1))return 0;
    if(scene->state!=NG2_PAUSE&&scene->state!=NG2_FLOOR)return 0;
    initial_restart_parent(p,id,start,end,prefix,now);
    if(scene->state==NG2_FLOOR&&scene->goods!=NG2_GOODS_UNKNOWN){
        initial->veto_capture=id;initial->veto_prefix=prefix;initial->veto_job=0;
        initial->stage=NG2_INITIAL_VETO;return 0;
    }
    cycle_scene(p,scene,id,start,end,prefix);
    if(p->s.input_state==3&&p->command.kind==NG2_ACTION_PAUSE
        &&p->command.id==initial->pause&&scene->state==NG2_PAUSE&&start>=p->ack_ns){
        event(p)->observed_capture_id=id;end_visual_wait(p);p->s.paused=1;p->s.phase=NG2_PHASE_PAUSE;
    }
    if(initial->stage==NG2_INITIAL_SOURCE)
        initial->stage=scene->state==NG2_FLOOR?NG2_INITIAL_PAUSE:
            scene->restart_label?NG2_INITIAL_RESTART:NG2_INITIAL_SOURCE;
    else if(initial->stage==NG2_INITIAL_PAUSE&&scene->state==NG2_PAUSE&&scene->restart_label)
        initial->stage=NG2_INITIAL_RESTART;
    return 1;
}
static void impl_observe_irregular_at(NG2Controller *p,const NG2Scene *scene,
    const NG2IrregularObservation *observation,uint64_t id,uint64_t start,uint64_t end,
    uint64_t prefix,int32_t stable,uint64_t commit){
    NG2IrregularObservation previous;uint64_t previous_id;int previous_valid,accepted;
    if(!p)return;
    previous=p->irregular_observation;previous_id=p->irregular_observation_id;
    previous_valid=p->irregular_observation_valid;
    p->irregular_call=p->irregular.enabled;
    p->irregular_observation_valid=p->irregular.enabled&&irregular_observation_ok(observation);
    p->irregular_observation_id=id;
    if(p->irregular_observation_valid)p->irregular_observation=*observation;
    else memset(&p->irregular_observation,0,sizeof(p->irregular_observation));
    accepted=ng2_controller_observe_at(p,scene,id,start,end,prefix,stable,commit);
    if(accepted!=1){p->irregular_observation=previous;p->irregular_observation_id=previous_id;
        p->irregular_observation_valid=previous_valid;}
    p->irregular_call=0;
}
static int impl_observe_at(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,int32_t stable,uint64_t commit){
    int pending_kind,initial_wait=0,mask=0,changed_tiles=0,changed_protected=0;
    int clipped_entry=0,quiet_gate=0,opened_refresh=0,preinput_zero=0;
    NG2Scene skip_view;
    if(!p)return -1;
    if(p->s.terminal)return 0;
    if(!valid_time(commit)||commit<end||commit<p->last_now)return -1;
    p->observe_now=commit;
    ++p->s.capture_count;
    if(!id||!valid_time(start)||!valid_time(end)||end<=start||start<p->s.started_ns||(start<p->last_now&&p->last_now-start>FRESH)||id<=p->seen_id
        ||(p->seen_id&&(start<=p->seen_start||end<=p->seen_end))){++p->s.discarded_frames;return 0;}
    p->seen_id=id;p->seen_start=start;p->seen_end=end;
    p->stationary_qualification.valid=0;
    if(!valid_scene(scene)||stable<0||stable>1){
        p->diagnostic_observed_id=id;
        ++p->s.discarded_frames;terminal(p,end,NG2_REASON_GEOMETRY);return 0;
    }
    p->last_now=commit;
    /* TEST159: the cells under the beat-skip text keep their reading. */
    scene=skip_view159(p,scene,id,start,prefix,stable,&skip_view);
    p->observing162=scene;
    still_note155(p,scene,id,start);
    if(campaign_expired(p,commit)){ng2_controller_cancel(p,commit,NG2_REASON_SESSION);return 0;}
    /* TEST144: the ground read on frames of this level (route choice only). */
    if(stable==1)ground_note(p,scene);
    if(p->restart_yield.s.enabled&&!p->restart_yield.s.initial_pause_seen){
        if(!stable||prefix||p->s.input_state){++p->s.discarded_frames;return 0;}
        int required=p->campaign.enabled&&p->campaign.successor_floor?NG2_FLOOR:NG2_PAUSE;
        int initial_floor=p->initial_restart.configured&&p->initial_restart.stage==NG2_INITIAL_SOURCE
            &&!(p->campaign.enabled&&p->campaign.successor_floor)&&scene->state==NG2_FLOOR;
        if((scene->state==required||initial_floor)&&restart_yield_ui_source(p,id,start,commit,1))p->restart_yield.s.initial_pause_seen=1;
        else{
            cycle_scene(p,scene,id,start,end,prefix);
            if(scene->state!=NG2_UNKNOWN||!restart_yield_ui_source(p,id,start,commit,1))terminal(p,commit,NG2_REASON_SCREEN);
            return 1;
        }
    }
    if(p->restart_yield.s.pending){
        if(!stable||prefix!=p->s.last_completed_id||p->s.input_state==2||p->s.input_state==4){
            ++p->s.discarded_frames;return 0;
        }
        p->diagnostic_observed_id=id;
        if(!restart_yield_ui_source(p,id,start,commit,1)){
            NG2RestartYield *y=&p->restart_yield;
            int death=p->irregular_call&&p->irregular_observation_valid&&p->irregular_observation_id==id
                &&commit>=start&&commit-start<=FRESH&&irregular_death(&p->irregular_observation);
            restart_yield_invalidate(p);
            if(death&&!y->pause&&!p->finish_requested&&p->s.input_state==0){
                /* The existing irregular owner keeps its real worker drain,
                 * checkpoint and UI proof; budget continuation is retired. */
                y->s.pending=0;
                return irregular_observe(p,scene,id,start,end,prefix,commit);
            }
            cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);finish(p,commit,NG2_REASON_SCREEN);
            restart_yield_observe(p,scene,id,start,end,prefix,commit);p->need_fresh_cleanup=1;return 1;
        }
        if(irregular_observe(p,scene,id,start,end,prefix,commit)){
            restart_yield_invalidate(p);p->restart_yield.s.pending=0;return 1;
        }
        return restart_yield_observe(p,scene,id,start,end,prefix,commit);
    }
    if(p->restart_yield.s.enabled&&!p->restart_yield.s.invalid&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART
        &&p->cycle.next_floor_capture_id&&stable&&prefix==p->s.last_completed_id
        &&p->s.input_state==0&&scene->state==NG2_FLOOR&&scene->goods!=NG2_GOODS_UNKNOWN)
        p->restart_yield.required|=scene->goods==NG2_GOODS_PARTIAL?1:2;
    if(p->irregular.enabled&&stable==1&&prefix==p->s.last_completed_id
        &&p->s.input_state!=2&&p->s.input_state!=4
        &&irregular_observe(p,scene,id,start,end,prefix,commit))return 1;
    if(stable==1&&prefix==p->s.last_completed_id&&p->s.input_state!=2&&p->s.input_state!=4
        &&initial_restart_observe(p,scene,id,start,end,prefix,commit))return 1;
    if(p->cycle_enabled&&!p->finish_requested){
        int partial=scene->goods==NG2_GOODS_PARTIAL;
        int draining_partial=partial&&p->s.input_state==2&&prefix==p->cycle_consumed_prefix;
        if(!p->upper.active&&!p->entry.active&&!p->lower.active&&!cycle_holding(p)
            &&!(view_late(p,prefix,stable)&&initial_restart_cleared(p,scene,prefix))&&(scene->goods==NG2_GOODS_VISIBLE
            ||(partial&&!p->cycle_partial_credit&&!draining_partial))){
            p->refined_data124.stage=0;cycle_latch(p,scene,commit);
        }
        if(!p->upper.active&&!p->entry.active&&!p->lower.active&&cycle_holding(p)&&scene->goods==NG2_GOODS_VISIBLE){p->cycle.full_seen=1;p->s.goods=1;}
    }
    if((p->s.input_state==1||p->replan_pending||p->continuous_pending)&&p->command.kind==NG2_ACTION_MOVE)
        mask=scene_change(&p->before,scene,&changed_tiles,&changed_protected);
    /* A current goods observation latches before prefix/phase checks. Only a
     * subsequent stable matching prefix may authorize the holding pause. */
    if(!p->cycle_enabled&&scene->goods==NG2_GOODS_VISIBLE){finish(p,end,NG2_REASON_GOODS);p->need_fresh_cleanup=1;}
    if(!p->cycle_enabled&&(p->restart_intent||(p->passage_active&&!actual_gold(scene)))
        &&(scene->goods==NG2_GOODS_PARTIAL||passage_goods_protected(scene))){
        finish(p,end,NG2_REASON_PARTIAL_GOODS);p->need_fresh_cleanup=1;
    }
    if(view_late(p,prefix,stable)){++p->s.discarded_frames;return 0;}
    p->diagnostic_observed_id=id;
    revoke_clear_handoff(p,scene,commit);
    if(!p->finish_requested&&late_retake_observe163(p,scene,id,start,end,prefix,commit))return 1;
    if(!p->finish_requested&&upper_observe(p,scene,id,start,end,prefix,commit))return 1;
    if(!p->finish_requested&&lower_observe(p,scene,id,start,end,prefix,commit))return 1;
    if(!p->finish_requested&&entry_observe(p,scene,id,start,end,prefix,commit))return 1;
    if(cycle_holding(p)&&!p->finish_requested)
        return cycle_observe_hold(p,scene,id,start,end,prefix,commit);
    if(p->cycle_enabled&&p->cycle_partial_credit&&!p->finish_requested){
        NG2Motion motion={0};int validation;
        if(prefix!=p->cycle_credit_prefix)validation=NG2_REVALIDATE_STATE;
        else if(commit>p->cycle.continuation_deadline_ns)validation=NG2_REVALIDATE_TIMING;
        else validation=cycle_partial_comparison(p,scene,NULL,&motion);
        diagnostic_comparison(p,id,validation,&motion);
        if(TEST154_RULES&&(validation==NG2_REVALIDATE_ROUTE||validation==NG2_REVALIDATE_PROTECTED)
            &&p->s.input_state<=1&&cycle_doorway_relation(p,scene)){
            /* The unsent doorway step keeps its decision (FR-154-DOORWAY-STEP). */
            cycle_scene(p,scene,id,start,end,prefix);add_sample(p,scene,id,start,end);return 1;
        }
        if(validation!=NG2_REVALIDATE_NONE){
            if(validation==NG2_REVALIDATE_PROTECTED
                &&cycle_current_partial_start(p,scene,id,start,end,prefix,commit))return 1;
            if(cycle_rebind_changed_partial(p,scene,id,start,end,prefix,commit))return 1;
            if(partial_wait162(p,scene,commit,validation)){
                cycle_scene(p,scene,id,start,end,prefix);add_sample(p,scene,id,start,end);return 1;
            }
            cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);
            return cycle_observe_hold(p,scene,id,start,end,prefix,commit);
        }
        cycle_scene(p,scene,id,start,end,prefix);add_sample(p,scene,id,start,end);
        return 1;
    }
    if(!p->finish_requested&&unlocalized_gold_floor(scene))p->passage_unlocalized_gold=1;
    initial_wait=recheck_initial_view(p,scene,id,start,end,prefix);
    if(initial_wait)mask=0;
    if((p->passage_active||p->restart_intent)&&!p->finish_requested&&scene->state==NG2_FLOOR
        &&!initial_wait&&!actual_gold(scene)&&!clear_gold_floor(scene)
        &&!(p->passage_active&&unlocalized_gold_floor(scene))
        &&!passage_ack_visual(p,scene,start,end,prefix,commit)
        &&!passage_moved_uncertain_wait(p)
        &&!(p->s.input_state==3&&p->command.kind==NG2_ACTION_RESTART)){
        /* An uncertain floor cannot keep old skip authority. A PAUSE UI's
         * UNKNOWN gold is normal; an ACK-known RESTART keeps its own proof. */
        if(uncertain_gold_frame(p,scene,id,start,end,commit)){
            p->idle_band_held163=0;++p->s.discarded_frames;return 0;}
        if(idle_band_frame163(p,scene,id,start,end,commit)){
            p->idle_band_held163=1;p->idle_band_held_id163=p->s.last_capture_id;
            ++p->s.discarded_frames;return 0;}
        if(start_initial_scene_reacquisition(p,scene,id,start,end,prefix,commit))initial_wait=1;
        else finish(p,end,NG2_REASON_SCREEN);
        mask=0;
    }
    if(p->restart_intent&&!p->finish_requested&&clear_gold_floor(scene)
        &&!p->initial_view_pending&&!p->initial_candidate_waiting
        &&!level_inputs(p)&&!level_moves(p)&&!p->s.lead_confirmed&&!p->s.x&&!p->s.y
        &&ng2_passage_candidates(scene)){
        if(p->s.input_state==0||(p->s.input_state==1
            &&(p->command.kind==NG2_ACTION_PAUSE||p->command.kind==NG2_ACTION_RESTART))){
            not_sent(p,end,NG2_REASON_SCREEN);clear_slots(p);
            p->restart_intent=p->restart_baseline_valid=p->restart_pending=0;
            start_floor(p,scene,id,end);mask=0;
        }else if(p->s.input_state==3&&p->command.kind==NG2_ACTION_PAUSE)
            finish(p,end,NG2_REASON_NO_PATH);
    }
    if(p->restart_intent&&!p->finish_requested&&scene->state==NG2_FLOOR&&actual_gold(scene)
        &&!(p->s.input_state==3&&p->command.kind==NG2_ACTION_RESTART)){
        p->restart_intent=0;p->restart_baseline_valid=0;p->restart_pending=0;
        if(p->s.input_state==0||(p->s.input_state==1
            &&(p->command.kind==NG2_ACTION_PAUSE||p->command.kind==NG2_ACTION_RESTART))){
            p->passage_active=1;
            begin_passage_wait(p,scene,id,start,end,commit,PASSAGE_WAIT_GOLD);mask=0;
        }else finish(p,end,NG2_REASON_NO_PATH);
    }
    /* TEST153 (FR-153-PASSAGE-REISSUE-UNSENT): the source proof of a
     * refreshed step is a send-time proof and cannot hold past the deadline,
     * when nothing is sent. Past it, the late recovery decides on every
     * entry, as for a first issue; its failure still stops below. */
    if(p->passage_source.refreshed&&!p->finish_requested
        &&(p->s.input_state==1||p->continuous_pending)
        &&commit<=p->command.deadline_ns
        &&!passage_source_proof(p,scene,commit)){
        if(begin_refined_passage_route_wait(p,scene,id,start,end,prefix,commit)
            ||begin_refined_passage_data124(p,scene,id,start,end,prefix,commit)){
            if(mask)record_change(p,scene,id,mask,changed_tiles,changed_protected,0,NG2_REVALIDATE_ROUTE);
        }else{
            not_sent(p,end,NG2_REASON_SCREEN);finish(p,commit,NG2_REASON_SCREEN);
        }
        mask=0;
    }
    if(p->refined_data124.stage&&p->refined_data124.stage<3&&!p->finish_requested){
        update_refined_passage_data124(p,scene,id,start,end,prefix,commit);mask=0;
    }else if(p->refined_data124.stage==3&&p->s.input_state==1&&!p->finish_requested){
        if(!refined_data_ready124(p,commit,1)||!refined_data_scene124(p,scene)){
            not_sent(p,commit,NG2_REASON_SCREEN);finish(p,commit,NG2_REASON_SCREEN);
        }
        mask=0;
    }else if(p->passage_active&&!p->finish_requested&&!p->stationary_wait_active){
        if((scene->goods==NG2_GOODS_PARTIAL||passage_goods_protected(scene))&&!actual_gold(scene))
            finish(p,end,NG2_REASON_PARTIAL_GOODS);
        else if(p->passage_wait_kind){update_passage_wait(p,scene,id,start,end,commit);mask=0;}
        else if(p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE){
            NG2Motion still;
            if(commit>p->command.deadline_ns
                &&recover_unsent_continuous_scene(p,commit,scene,start,end,prefix))mask=0;
            else if((preinput_zero=quiet_passage_observation(p,scene,commit))){
                if(passage_source_refinable(p,scene,commit)){
                    if(mask)record_change(p,scene,id,mask,changed_tiles,changed_protected,1,NG2_REVALIDATE_FRESH_ALLOWED);
                    not_sent(p,end,NG2_REASON_SCREEN);
                    ++p->continuous_count;++p->continuous_chain_count;
                    p->passage_source.refreshed=1;p->before=*scene;
                    p->continuous_pending_choice=p->command_choice;p->continuous_pending=NG2_CONTINUOUS_FRESH;
                    p->motion_reference_valid=0;
                }
                mask=0;
            }
            else if(start_stationary_wait(p,scene,id,start,end,commit))mask=0;
            else if(commit<=p->command.deadline_ns&&scene->state==NG2_FLOOR
                &&(actual_gold(scene)||passage_floor(scene))
                &&view_motion(p,&p->before,scene,p->command.direction,&still)
                &&still.kind==NG2_BLOCKED&&!still.dx&&!still.dy){
                begin_passage_wait(p,scene,id,start,end,commit,
                    actual_gold(scene)?PASSAGE_WAIT_GOLD:PASSAGE_WAIT_ROUTE);mask=0;
            }else {
                if(!start_initial_scene_reacquisition(p,scene,id,start,end,prefix,commit)){
                    not_sent(p,end,NG2_REASON_SCREEN);finish(p,end,NG2_REASON_SCREEN);
                }
                mask=0;
            }
        }
    }
    if(p->gate_refresh_state){
        update_gate_refresh(p,scene,id,start,end,commit);
        /* Every frame uses the fixed gate permission and independent proof,
         * including mask-zero drift. Generic FRESH cannot broaden this door. */
        mask=0;
    }
    if(p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE&&p->command_choice.reason==9){
        p->edge_validated_capture_id=0;
        if(commit>p->command.deadline_ns
            &&initial_recover(p,NG2_RECOVERY_UNSENT_DEADLINE,NG2_RECOVERY_ACTUAL_COMMIT,commit,id)){
            /* A completed observation can beat tick to an expired unsent
             * window. Retire that ID; only a new bounded fit may act again. */
        }else if(quiet_edge_observation(p,scene,commit))p->edge_validated_capture_id=id;
        else {
            not_sent(p,end,NG2_REASON_SCREEN);
            p->replan_pending=p->continuous_pending=0;finish(p,end,NG2_REASON_SCREEN);
        }
        mask=0;
    }
    /* Every accepted pre-dispatch image re-proves this sole entrance. A
     * signature-only failure must retire it even when scene_change is zero. */
    if(p->stationary_gate_retry_waiting==NG2_GATE_RETRY_ISSUED){
        p->stationary_gate_retry_proof_id=0;
        if(stationary_gate_scene(p,scene))p->stationary_gate_retry_proof_id=id;
        else {
            not_sent(p,end,NG2_REASON_SCREEN);
            p->replan_pending=p->continuous_pending=0;
            finish(p,end,NG2_REASON_SCREEN);mask=0;
        }
    }
    /* Even unchanged tiles can hide signature-only drift. Revalidate the
     * immutable original directly against every accepted pre-send image. */
    if((p->s.input_state==1||p->continuous_pending)&&p->command.kind==NG2_ACTION_MOVE){
        validate_motion_reference(p,scene,start,end,prefix,end);
        /* Reuse only this call's strict zero against exactly the current
         * immutable before/source/prefix, never a different reference anchor. */
        if(p->motion_reference_present&&p->motion_reference_valid
            &&p->motion_reference_ticket.source_capture_id==p->command.source_capture_id
            &&p->motion_reference_ticket.source_start_ns==p->command.source_start_ns
            &&p->motion_reference_prefix==prefix
            &&!memcmp(&p->motion_reference_scene,&p->before,sizeof(p->before)))preinput_zero=1;
    }
    clipped_entry=clipped_entry_top(p,scene);
    /* p->scene is the last accepted image until the common install below.
     * Check even mask-zero returns to before, before either old quiet path
     * can erase a positively observed post-opening wall. */
    if(!p->finish_requested&&opened_unknown_quiet_context124(p,scene)
        &&!gold_retained(&p->scene,scene)){
        record_change(p,scene,id,mask,changed_tiles,changed_protected,0,NG2_REVALIDATE_GOLD);
        not_sent(p,end,NG2_REASON_SCREEN);finish(p,commit,NG2_REASON_SCREEN);mask=0;
    }
    if(!p->finish_requested&&p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE
        &&(mask||clipped_entry))quiet_gate=quiet_gate_observation(p,scene,commit)
            ||opened_unknown_remote_gold124(p,scene,commit);
    if(!p->finish_requested&&p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE
        &&opened_entry_relation(p,scene)
        &&(mask||(scene->goods==NG2_GOODS_PARTIAL&&partial_shop_floor_step(p)
            &&!gold_retained(&p->scene,scene))))opened_refresh=1;
    /* A return to source tiles/protection still needs the cached clock and
     * direct strict-zero proof, even when no quarantined GOLD disappeared. */
    if(!p->finish_requested&&clipped_entry&&!mask&&!quiet_gate&&!opened_refresh){
        not_sent(p,end,NG2_REASON_SCREEN);finish(p,end,NG2_REASON_SCREEN);
    }
    /* Returning exactly to the source can have mask zero after an accepted
     * remote GOLD reveal. It still cannot erase that observed wall evidence. */
    if(!p->finish_requested&&p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE
        &&scene->goods==NG2_GOODS_PARTIAL&&partial_shop_floor_step(p)
        &&!gold_retained(&p->scene,scene)&&!(clipped_entry&&quiet_gate)&&!opened_refresh){
        if(mask)record_change(p,scene,id,mask,changed_tiles,changed_protected,0,NG2_REVALIDATE_GOLD);
        not_sent(p,end,NG2_REASON_SCREEN);finish(p,end,NG2_REASON_SCREEN);mask=0;
    }
    if((mask&&quiet_initial_observation(p,scene,commit))||quiet_gate){mask=0;opened_refresh=0;}
    if(!mask&&!opened_refresh&&!p->refined_data124.stage){
        NG2Decision latest;
        if(preinput_same_source(p,scene,id,start,end,prefix,commit,preinput_zero||quiet_gate,&latest)){
            uint64_t epoch=p->preparation_epoch;
            record_change(p,scene,id,0,changed_tiles,changed_protected,1,NG2_REVALIDATE_CONTINUOUS_ALLOWED);
            not_sent(p,commit,NG2_REASON_SCREEN);
            ++p->continuous_count;++p->continuous_chain_count;p->before=*scene;
            p->continuous_pending_choice=latest;p->continuous_pending=NG2_CONTINUOUS_SAME;
            p->preinput_refresh_epoch=epoch;
            if(p->motion_reference_present)p->motion_reference_reissued=1;
        }
    }
    if(mask||opened_refresh){
        NG2Decision latest;
        int validation=p->s.lead_confirmed?continuous_validation(p,scene,end,&latest):
            (can_replan(p,scene)?NG2_REVALIDATE_INITIAL_ALLOWED:NG2_REVALIDATE_INITIAL_REJECTED);
        int allowed=validation==NG2_REVALIDATE_INITIAL_ALLOWED||continuous_allowed(validation);
        if(mask)record_change(p,scene,id,mask,changed_tiles,changed_protected,allowed,validation);
        /* Refresh retains the old UNKNOWN in an unsent event; only a later
         * independent pair may authorize a replacement action. */
        if(allowed||(!start_gate_refresh(p,scene,id,start,end,commit)
            &&!start_terrain_refresh(p,scene,id,start,end,commit)
            &&!start_observation_refresh(p,scene,id,start,end,commit)
            &&!start_stationary_wait(p,scene,id,start,end,commit))){
            not_sent(p,end,NG2_REASON_SCREEN);
            if(validation==NG2_REVALIDATE_INITIAL_ALLOWED){++p->replan_count;p->replan_pending=1;p->before=*scene;}
            else if(continuous_allowed(validation)){
                ++p->continuous_count;++p->continuous_chain_count;p->before=*scene;
                p->continuous_pending_choice=latest;
                if(validation==NG2_REVALIDATE_FRESH_ALLOWED){
                    p->continuous_pending=NG2_CONTINUOUS_FRESH;
                    p->motion_reference_valid=0;
                }else{
                    p->continuous_pending=NG2_CONTINUOUS_SAME;
                    if(p->motion_reference_present)p->motion_reference_reissued=1;
                }
            }else {p->replan_pending=0;p->continuous_pending=0;finish(p,end,NG2_REASON_SCREEN);}
        }
    }
    p->scene=*scene;p->have_scene=1;p->need_fresh_cleanup=0;p->last_observed_prefix=prefix;
    p->s.paused=scene->state==NG2_PAUSE;
    p->s.last_capture_id=id;p->s.last_capture_start_ns=start;p->s.last_capture_end_ns=end;++p->s.accepted_frames;
    if(!p->s.goods)p->s.goods=scene->goods==NG2_GOODS_VISIBLE;
    if(p->finish_requested&&p->s.input_state==3&&p->command.kind==NG2_ACTION_RESTART
        &&scene->state==NG2_FLOOR&&start>=p->ack_ns){
        /* The ACK-known restart is not a new-level proof, but this current
         * floor may safely close its visual wait for the holding pause. */
        event(p)->observed_capture_id=id;end_visual_wait(p);
    }
    if(p->s.input_state==3){
        pending_kind=p->command.kind;
        if(pending_kind==NG2_ACTION_MOVE){
            if(scene->state!=NG2_FLOOR){
                record_ack_nonfloor_failure(p,scene,id,start,end,commit);
                p->s.input_state=0;p->s.current_command_id=0;finish(p,end,NG2_REASON_SCREEN);
            }
            else if(p->s.goods){
                event(p)->observed_capture_id=id;
                resolve_move(p,scene,id,start,end);
                end_visual_wait(p);finish(p,end,NG2_REASON_GOODS);
            }
            else {add_sample(p,scene,id,start,end);resolve_move(p,scene,id,start,end);}
        }else if(start>=p->ack_ns){
            if(pending_kind==NG2_ACTION_RESUME&&scene->state==NG2_FLOOR){
                event(p)->observed_capture_id=id;
                p->s.input_state=0;p->s.current_command_id=0;clear_model(p);
                begin_initial_view(p,scene,id,start,end);start_floor(p,scene,id,end);
            }else if(pending_kind==NG2_ACTION_PAUSE&&scene->state==NG2_PAUSE){
                event(p)->observed_capture_id=id;
                p->s.input_state=0;p->s.current_command_id=0;p->s.paused=1;
                if(p->finish_requested){terminal(p,end,p->s.reason);return 1;}
                p->s.phase=NG2_PHASE_PAUSE;
            }else if(pending_kind==NG2_ACTION_RESTART&&scene->state==NG2_FLOOR
                &&p->restart_pending&&p->restart_baseline_valid&&!p->finish_requested&&!p->s.goods
                &&scene->goods==NG2_GOODS_UNKNOWN
                &&ng2_fingerprint_changed(p->restart_fingerprint,scene->fingerprint)){
                event(p)->observed_capture_id=id;
                p->s.input_state=0;p->s.current_command_id=0;p->restart_pending=0;++p->s.restarts;
                if(p->cycle_enabled)++p->cycle.level_id;
                {uint64_t restart_id=p->command.id;
                    reset_level(p,end);remember_level_restart(p,restart_id,id,prefix);}
                begin_initial_view(p,scene,id,start,end);start_floor(p,scene,id,end);
            }
        }
    }else if(!p->finish_requested){
        if(!initial_wait&&p->s.phase==NG2_PHASE_SEARCH&&scene->state==NG2_FLOOR)start_floor(p,scene,id,end);
    }
    if(irregular_active(p))return 1;
    if(!p->stationary_wait_active)update_passage_progress(p,scene,id,start,end,commit);
    if(!p->finish_requested&&!p->crack_leave164&&p->s.walk_started_ns&&scene->state==NG2_FLOOR
        &&p->s.input_state!=3&&!passage_moved_uncertain_wait(p)
        &&!(p->refined_data124.stage&&p->refined_data124.stage<3))add_sample(p,scene,id,start,end);
    if(p->beat_failed&&!p->finish_requested
        &&!(p->s.input_state==3&&p->command.kind==NG2_ACTION_MOVE)&&!p->proof_deadline)
        finish(p,commit,NG2_REASON_BEAT);
    stationary_qualify_current(p,id,start,end,prefix);
    return 1;
}
static int impl_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,int32_t stable){
    return ng2_controller_observe_at(p,scene,id,start,end,prefix,stable,p?maximum(end,p->last_now):end);
}
/* TEST162 (FR-161-UNSENT-REPLAN, the user 2026-12-22): a step that was
 * certainly never sent does not end the run.  TEST154-161 ended 13 runs with
 * SCREEN, 1 with CAPTURE and none with BEAT/LATE/STALE while a reserved MOVE
 * had no input; each earlier fix accepted one more reading change (still-view
 * cells, FR-149 to FR-161), one more late window (FR-150, FR-153) or one more
 * re-issue.  The general rule: while the picture is still and the screen is
 * the floor, a refusal of an unsent step withdraws that step and the plan is
 * made again from the newest view, on a new beat, through every normal check.
 * What still ends the run: the picture moved with no input, a screen that is
 * not the floor, goods undecided, no path, and the time bounds (sync 12 s
 * from the last verified step, walk 45 s, session 180 s), which this rule
 * neither resets nor extends.  A withdrawn step uses one place of the
 * event table (EVENT_CAP).
 *
 * Scope: the walking steps and the step toward goods that are partly in view
 * (cycle_partial_credit).  The shop routes withdraw their own step
 * (route_withdraw162).  Out of scope, unchanged: the framing step, the step
 * into a just-opened door, a running goods judgement, a passage wait, and
 * every refusal after BEGIN was permitted (state 2-4, UNKNOWN: no re-send).
 * Contract section 4 keeps an in-window complete(0) outside: CAPTURE is
 * withdrawn only past the command's own deadline. */
static int unsent_withdraw162(NG2Controller *p,uint64_t now,int reason,int waiting){
    const NG2Scene *latest=p->observing162?p->observing162:&p->scene;
    NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    NG2Motion still;int reserved,retired,partial;
    if(!TEST162_RULES||(reason!=NG2_REASON_SCREEN&&reason!=NG2_REASON_LATE&&reason!=NG2_REASON_CAPTURE))return 0;
    if(p->s.terminal||p->finish_requested||p->s.goods||!p->s.walk_started_ns||!p->have_scene
        ||irregular_active(p)||(p->irregular.enabled&&p->irregular_death_wait)
        ||p->command.kind!=NG2_ACTION_MOVE||!p->command.id||p->command.direction<1||p->command.direction>4
        ||!e||e->command.id!=p->command.id||e->begin_ns)return 0;
    reserved=p->s.input_state==1&&p->s.current_command_id==p->command.id&&!e->outcome;
    /* Taken back by this refusal, or earlier for a re-issue (SCREEN) that is
     * still waiting when its own ticket's window passes (`waiting`, asked
     * only by the tick's check of that ticket).  Any other late bound after
     * a withdrawal (a proof or schedule deadline) ends as before. */
    retired=p->s.input_state==0&&!p->s.current_command_id&&e->outcome==3
        &&(e->reason==reason||(waiting&&reason==NG2_REASON_LATE&&e->reason==NG2_REASON_SCREEN
            &&p->continuous_pending));
    if((!reserved&&!retired)||(reason==NG2_REASON_CAPTURE&&now<=p->command.deadline_ns))return 0;
    partial=p->cycle_partial_credit&&!p->cycle_framing_credit&&p->cycle.state==NG2_CYCLE_SEARCH
        &&p->s.last_completed_id==p->cycle_credit_prefix&&now<=p->cycle.continuation_deadline_ns;
    if(p->upper.active||p->lower.active||p->entry.active||p->cycle_full_framing||p->cycle_framing_credit
        ||(p->cycle_partial_credit&&!partial)||p->cycle.pending||p->opened_entry_parent||p->passage_wait_kind)return 0;
    memset(&still,0,sizeof(still));
    if(p->before.state!=NG2_FLOOR||latest->state!=NG2_FLOOR
        ||p->before.goods!=(partial?NG2_GOODS_PARTIAL:NG2_GOODS_UNKNOWN)||latest->goods!=p->before.goods
        ||(partial&&!goods_evidence_same162(&p->before,latest))
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(latest,0,0)!=NG2_TILE_FLOOR
        ||!view_motion(p,&p->before,latest,p->command.direction,&still)
        ||still.kind!=NG2_BLOCKED||still.dx||still.dy
        ||now-p->s.started_ns>=180*SECOND||now-p->s.walk_started_ns>=45*SECOND)return 0;
    /* The first step of a level re-acquires as contract section 4 does. */
    if(initial_recoverable(p))
        return initial_recover(p,NG2_RECOVERY_UNSENT_DEADLINE,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
    if(!p->s.lead_confirmed||!level_moves(p)||!p->latest_verified_ns)return 0;
    if(reserved)not_sent(p,now,reason);
    drop_step_waits(p);
    post_move_recover(p,now,NG2_RECOVERY_UNSENT_DEADLINE);
    memset(&p->command,0,sizeof(p->command));p->s.current_command_id=0;
    return 1;
}
static int unsent_replan162(NG2Controller *p,uint64_t now,int reason){
    return unsent_withdraw162(p,now,reason,0);
}
/* TEST162, the step toward goods partly in view: a still frame that fails
 * the partial relation is not used.  A reserved step is withdrawn, no step is
 * sent on that frame (BEGIN re-checks the relation on it), and the wait ends
 * with a frame that passes or with the continuation deadline.  The frame
 * must keep the goods evidence of the judged view. */
static int partial_wait162(NG2Controller *p,const NG2Scene *scene,uint64_t now,int validation){
    NG2Motion still;int d=p->cycle_choice.direction;
    memset(&still,0,sizeof(still));
    if(!TEST162_RULES||validation==NG2_REVALIDATE_STATE||validation==NG2_REVALIDATE_TIMING
        ||p->s.terminal||p->finish_requested||p->cycle.pending
        ||(p->cycle.state!=NG2_CYCLE_SEARCH&&(p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->s.input_state))
        ||p->cycle_framing_credit||p->cycle_full_framing||p->s.input_state>1
        ||!p->cycle_choice_valid||d<1||d>4
        ||p->cycle_anchor.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||p->cycle_anchor.goods!=NG2_GOODS_PARTIAL||!goods_evidence_same162(&p->cycle_anchor,scene)
        ||!view_motion(p,&p->cycle_anchor,scene,d,&still)||still.kind!=NG2_BLOCKED||still.dx||still.dy)return 0;
    return p->s.input_state==0||unsent_replan162(p,now,NG2_REASON_SCREEN);
}
static int reserve(NG2Controller *p,uint64_t now,int kind,int direction,uint64_t target,NG2Command *out){
    NG2ControllerEvent *e;uint64_t deadline,horizon,tail;
    int reissuing=kind==NG2_ACTION_MOVE&&p->continuous_pending;
    uint64_t inherited_sync_deadline=reissuing?p->command_sync_deadline:0;
    /* TEST162: a step under the partial-goods credit is reserved only on a
     * frame that passes the relation its send re-checks (impl_begin), so the
     * wait of partial_wait162 issues nothing that could not be sent. */
    if(TEST162_RULES&&kind==NG2_ACTION_MOVE&&p->cycle_partial_credit&&!p->cycle_framing_credit
        &&!(cycle_partial_relation(p,&p->scene)||(TEST154_RULES&&cycle_doorway_relation(p,&p->scene))))return 0;
    if(kind==NG2_ACTION_MOVE&&p->transferred_view124.stage){
        NG2Motion still={0};  /* TEST149: the still view of its two proofs. */
        if(reissuing||p->transferred_view124.stage!=2||p->cycle_current_proofs!=2
            ||p->model_capture_id<p->cycle_current_proof_id
            ||direction!=p->transferred_view124.choice.direction
            ||now>p->transferred_view124.P||cycle_transferred_static124(p,&p->scene,&still,1))return 0;
    }
    if(kind==NG2_ACTION_MOVE&&p->refined_data124.stage
        &&(reissuing||!refined_data_ready124(p,now,0)||direction!=p->refined_data124.choice.direction))return 0;
    if(kind==NG2_ACTION_MOVE&&p->route120.active
        &&(p->route120.issued||!route120_proof(p,now)))return 0;
    if(p->restart_yield.s.pending&&kind!=NG2_ACTION_PAUSE){restart_yield_invalidate(p);return 0;}
    if(reissuing)validate_motion_reference(p,&p->scene,p->s.last_capture_start_ns,
        p->s.last_capture_end_ns,p->last_observed_prefix,now);
    if(p->event_count>=EVENT_CAP){terminal(p,now,NG2_REASON_LIMIT);return 0;}
    memset(&p->command,0,sizeof(p->command));
    p->command.id=(uint64_t)p->event_count+1;p->command.kind=kind;p->command.direction=direction;
    p->command.source_capture_id=p->s.last_capture_id;p->command.source_start_ns=p->s.last_capture_start_ns;
    p->command.phase_sample_ns=kind==NG2_ACTION_MOVE?p->model.last_ns:0;
    p->command_sync_deadline=kind==NG2_ACTION_MOVE&&p->recovery.mode==NG2_RECOVERY_POST_MOVE?
        sync_deadline(p):inherited_sync_deadline;
    p->command.target_ns=target;p->command.not_before_ns=kind==NG2_ACTION_MOVE?target-p->s.lead_ns:now;
    if(kind==NG2_ACTION_MOVE&&initial_slot_active(p)){
        p->command.target_ns=p->initial_slot_target;p->command.not_before_ns=p->initial_slot_not_before;
    }else if(kind==NG2_ACTION_MOVE&&p->recovery_slot_target){
        p->command.target_ns=p->recovery_slot_target;p->command.not_before_ns=p->recovery_slot_not_before;
    }
    tail=kind==NG2_ACTION_MOVE?p->s.lead_ns+50000000:50000000;
    horizon=minimum(p->s.last_capture_start_ns+FRESH,session_bound(p));
    if(initial_restart_active(p)&&p->initial_restart.parent
        &&(kind==NG2_ACTION_PAUSE||kind==NG2_ACTION_RESTART))
        horizon=minimum(horizon,p->initial_restart.parent);
    if(kind==NG2_ACTION_PAUSE&&p->restart_yield.s.pending&&!p->restart_yield.s.invalid)
        horizon=minimum(horizon,p->restart_yield.s.parent_deadline_ns);
    if(kind==NG2_ACTION_MOVE){horizon=minimum(horizon,p->model.last_ns+FRESH);
        horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);}
    if(kind==NG2_ACTION_MOVE&&p->stationary_wait_parent)horizon=minimum(horizon,p->stationary_wait_parent);
    if(kind==NG2_ACTION_MOVE&&p->route120.active)horizon=minimum(horizon,route120_limit(p));
    if(kind==NG2_ACTION_MOVE&&p->refined_data124.stage)horizon=minimum(horizon,p->refined_data124.P);
    if(kind==NG2_ACTION_MOVE&&p->opened_entry_parent)horizon=minimum(horizon,p->opened_entry_parent);
    if(kind==NG2_ACTION_MOVE&&(p->cycle_partial_credit||p->cycle_full_framing||p->entry.active||p->lower.active||p->upper.active))horizon=minimum(horizon,p->cycle.continuation_deadline_ns);
    if(reissuing)horizon=minimum(horizon,continuous_horizon(p));
    /* Preserve the original target-plus-50ms and actual-send-plus-lead-plus-
     * 50ms contract. Tighten the main ticket; never spend a 10ms allowance
     * beyond image, phase, walk, or session validity. */
    if(horizon<tail||p->command.not_before_ns>horizon-tail){finish(p,now,NG2_REASON_STALE);return 0;}
    deadline=kind==NG2_ACTION_MOVE?p->command.not_before_ns+10000000:now+SECOND;
    if(kind==NG2_ACTION_MOVE&&initial_slot_active(p))deadline=minimum(deadline,p->initial_slot_deadline);
    if(kind==NG2_ACTION_MOVE&&p->recovery_slot_target)deadline=minimum(deadline,p->recovery_slot_deadline);
    if(kind==NG2_ACTION_MOVE&&p->replan_pending)deadline=minimum(deadline,p->initial_ticket.deadline_ns);
    if(kind==NG2_ACTION_MOVE&&p->continuous_pending)deadline=minimum(deadline,p->continuous_ticket.deadline_ns);
    if(kind==NG2_ACTION_MOVE&&p->s.lead_confirmed&&p->next_deadline)deadline=minimum(deadline,p->next_deadline);
    deadline=minimum(deadline,horizon-tail);
    deadline=minimum(deadline,p->s.last_capture_start_ns+FRESH);
    deadline=minimum(deadline,session_bound(p));
    if(kind==NG2_ACTION_MOVE){deadline=minimum(deadline,p->model.last_ns+FRESH);
        deadline=minimum(deadline,p->s.walk_started_ns+45*SECOND);}
    p->command.deadline_ns=deadline;
    if(p->command.not_before_ns>deadline||now>deadline){finish(p,now,NG2_REASON_LATE);return 0;}
    p->command.ordinal=kind==NG2_ACTION_MOVE?p->s.last_ordinal+1:0;
    if(kind==NG2_ACTION_MOVE&&p->cycle_full_framing)
        p->command.ordinal=maximum(p->command.ordinal,p->cycle_full_old_ordinal+1);
    if(kind==NG2_ACTION_MOVE&&p->entry.active)
        p->command.ordinal=maximum(p->command.ordinal,p->entry.ordinal+1);
    if(kind==NG2_ACTION_MOVE&&p->lower.active)
        p->command.ordinal=maximum(p->command.ordinal,p->lower.ordinal+1);
    if(kind==NG2_ACTION_MOVE&&p->upper.active)
        p->command.ordinal=maximum(p->command.ordinal,p->upper.ordinal+1);
    if(kind==NG2_ACTION_MOVE&&!p->s.lead_confirmed
        &&tile(&p->scene,dx[direction],dy[direction])!=NG2_TILE_FLOOR)p->command.ordinal=0;
    p->command.x=kind==NG2_ACTION_RESUME?297:kind==NG2_ACTION_RESTART?144:kind==NG2_ACTION_PAUSE?390:
        direction==NG2_UP?290:direction==NG2_DOWN?124:207;
    p->command.y=kind==NG2_ACTION_MOVE?(direction==NG2_LEFT?49:838):448;
    p->before=p->scene;p->command_period=kind==NG2_ACTION_MOVE&&initial_slot_active(p)?p->initial_slot_period:
        kind==NG2_ACTION_MOVE&&p->recovery_slot_target?p->recovery_slot_period:p->model.period_ns;
    if(kind==NG2_ACTION_MOVE&&p->replan_pending){
        p->command.target_ns=p->initial_ticket.target_ns;
        p->command.not_before_ns=p->initial_ticket.not_before_ns;
        p->command.ordinal=p->initial_ticket.ordinal;
        p->command.direction=p->initial_ticket.direction;
        p->command_period=p->initial_period;p->replan_pending=0;
    }else if(kind==NG2_ACTION_MOVE&&p->continuous_pending){
        /* The source and command ID are new. Every timing field still names
         * the original reservation and its original motion-wait horizon. */
        if(p->command.deadline_ns<p->continuous_ticket.deadline_ns){
            p->continuous_pending=0;finish(p,now,NG2_REASON_STALE);return 0;
        }
        p->command.target_ns=p->continuous_ticket.target_ns;
        p->command.not_before_ns=p->continuous_ticket.not_before_ns;
        p->command.deadline_ns=p->continuous_ticket.deadline_ns;
        p->command.ordinal=p->continuous_ticket.ordinal;
        p->command.direction=direction; /* Latest action; frozen ticket supplies time only. */
        p->command_period=p->continuous_period;
    }else if(kind==NG2_ACTION_MOVE&&!p->initial_ticket_valid){
        p->initial_ticket=p->command;p->initial_period=p->command_period;p->initial_ticket_valid=1;
    }
    if(kind==NG2_ACTION_MOVE){
        uint64_t next,wait_horizon=minimum(p->command.source_start_ns+FRESH,p->command.phase_sample_ns+FRESH);
        if(p->command.target_ns>=NS_LIMIT-p->command_period){finish(p,now,NG2_REASON_SESSION);return 0;}
        next=p->command.target_ns+p->command_period;
        if(next<p->s.lead_ns||next-p->s.lead_ns>=NS_LIMIT-10000000){finish(p,now,NG2_REASON_SESSION);return 0;}
        wait_horizon=minimum(wait_horizon,p->s.walk_started_ns+45*SECOND);
        wait_horizon=minimum(wait_horizon,session_bound(p));
        if(p->stationary_wait_parent)wait_horizon=minimum(wait_horizon,p->stationary_wait_parent);
        if(p->route120.active)wait_horizon=minimum(wait_horizon,p->route120.P);
        if(p->opened_entry_parent)wait_horizon=minimum(wait_horizon,p->opened_entry_parent);
        if(p->cycle_partial_credit||p->cycle_full_framing||p->entry.active||p->lower.active||p->upper.active)wait_horizon=minimum(wait_horizon,p->cycle.continuation_deadline_ns);
        memset(&p->motion_wait,0,sizeof(p->motion_wait));p->motion_retry_start_ns=p->motion_retry_last_ns=0;
        p->motion_wait.command_id=p->command.id;p->motion_wait.source_capture_id=p->command.source_capture_id;
        p->schedule_deadline=minimum(next-p->s.lead_ns+10000000,wait_horizon);
        p->motion_wait.deadline_ns=wait_horizon;
        if(initial_slot_active(p)){
            p->schedule_deadline=minimum(p->schedule_deadline,p->initial_slot_motion_deadline);
            p->motion_wait.deadline_ns=minimum(p->motion_wait.deadline_ns,p->initial_slot_visual_deadline);
        }
        if(p->initial_visual_deadline&&!level_inputs(p))
            p->motion_wait.deadline_ns=minimum(p->motion_wait.deadline_ns,p->initial_visual_deadline);
        if(p->recovery_slot_target){
            p->schedule_deadline=minimum(p->schedule_deadline,p->recovery_slot_schedule);
            p->motion_wait.deadline_ns=minimum(p->motion_wait.deadline_ns,p->recovery_slot_visual);
        }
        if(p->continuous_pending){
            if(p->motion_wait.deadline_ns<p->continuous_motion_deadline){
                p->continuous_pending=0;finish(p,now,NG2_REASON_STALE);return 0;
            }
            p->motion_wait.deadline_ns=p->continuous_motion_deadline;p->continuous_pending=0;
            p->schedule_deadline=p->continuous_schedule_deadline;
        }
        else if(p->s.lead_confirmed){p->continuous_ticket=p->command;p->continuous_period=p->command_period;
            p->continuous_motion_deadline=p->motion_wait.deadline_ns;p->continuous_schedule_deadline=p->schedule_deadline;
            p->continuous_ticket_valid=1;p->continuous_chain_count=0;}
        if(!level_inputs(p))p->initial_visual_deadline=p->motion_wait.deadline_ns;
        p->recovery.schedule_deadline_ns=p->schedule_deadline;
        p->recovery.visual_deadline_ns=p->motion_wait.deadline_ns;p->recovery.ack_ns=0;
        p->visual_phase_failed=0;
        if(!reissuing)create_motion_reference(p);
    }
    /* A command ID is unique within this controller. Only a qualified
     * continuous reissue keeps the opaque identity of its logical MOVE. */
    if(kind==NG2_ACTION_MOVE&&p->s.lead_confirmed&&p->s.moves>0){
        if(!reissuing)p->preparation_epoch=p->command.id;
    }else p->preparation_epoch=0;
    if(kind==NG2_ACTION_PAUSE)bind_clear_handoff_pause(p,now);
    p->s.input_state=1;p->s.current_command_id=p->command.id;
    e=&p->events[p->event_count++];memset(e,0,sizeof(*e));e->command=p->command;
    if(kind==NG2_ACTION_MOVE){
        p->recovery.mode=NG2_RECOVERY_NORMAL;clear_recovery_slot(p);
        p->edge_validated_capture_id=p->command_choice.reason==9?p->s.last_capture_id:0;
        if(p->stationary_gate_retry_waiting!=NG2_GATE_RETRY_NONE){
            p->stationary_gate_retry_waiting=NG2_GATE_RETRY_ISSUED;
            p->stationary_gate_retry_proof_id=p->s.last_capture_id;
        }
        if(p->gate_refresh_state==NG2_GATE_REFRESH_READY){
            p->gate_refresh_state=NG2_GATE_REFRESH_ISSUED;
            p->gate_refresh_proof_id=p->s.last_capture_id;
        }
        if(p->route120.active){p->route120.issued=1;p->route120.ticket=p->command;}
    }
    if(!reissuing)create_passage_source(p);
    if(kind==NG2_ACTION_MOVE&&p->transferred_view124.stage==2){
        p->transferred_view124.stage=3;p->transferred_view124.new_id=p->command.id;
    }
    if(kind==NG2_ACTION_MOVE&&p->refined_data124.stage==2){
        p->refined_data124.stage=3;p->refined_data124.new_id=p->command.id;
        p->command_sync_deadline=minimum(p->command_sync_deadline,p->refined_data124.P);
    }
    *out=p->command;return 1;
}
static int irregular_tick(NG2Controller *p,uint64_t now,NG2Command *out){
    int kind,ready;
    if(!p->irregular.enabled)return -2;
    if(!irregular_active(p)){
        if(p->irregular_first_id&&(now>p->motion_wait.deadline_ns||!p->motion_wait.active))
            irregular_clear_first(p);
        return p->irregular_death_wait?0:-2;
    }
    if(p->irregular.stage==NG2_IRREGULAR_OUTCOME&&p->irregular.outcome_ns)return 0;
    if(p->cycle.candidate_latched){irregular_hold(p,now,NG2_IRREGULAR_CANDIDATE);return 0;}
    if(now>p->irregular.parent_deadline_ns){irregular_hold(p,now,
        p->irregular.stage==NG2_IRREGULAR_WAIT_MENU?NG2_IRREGULAR_MENU_UNRECOGNIZED:NG2_IRREGULAR_DEADLINE);return 0;}
    if(p->irregular.stage==NG2_IRREGULAR_HELD||p->irregular_ring_pending
        ||p->irregular.stage==NG2_IRREGULAR_QUIESCE||p->irregular.stage==NG2_IRREGULAR_CHECKPOINT
        ||p->s.input_state==2||p->s.input_state==3||p->s.input_state==4)return 0;
    if(p->s.input_state==1){
        if(now>p->command.deadline_ns)irregular_hold(p,now,NG2_IRREGULAR_DEADLINE);
        return 0;
    }
    if(!p->irregular.durable_ns||!fresh(p,now)||p->s.restarts>=restart_budget(p)||p->s.inputs>=16)return 0;
    kind=p->irregular.stage==NG2_IRREGULAR_PAUSE?NG2_ACTION_PAUSE:
        p->irregular.stage==NG2_IRREGULAR_DEATH_CONTINUE?NG2_ACTION_DEATH_CONTINUE:
        p->irregular.stage==NG2_IRREGULAR_RESTART_READY?NG2_ACTION_RESTART:0;
    if(!kind||!irregular_ui(p,kind)||(kind==NG2_ACTION_PAUSE&&(!pause_ui_ready(p,now)
        ||pause_waits(p,now,p->irregular.parent_deadline_ns-SECOND))))return 0;
    if(kind==NG2_ACTION_DEATH_CONTINUE&&p->irregular.continue_command_id)return 0;
    if(kind==NG2_ACTION_RESTART&&(p->irregular.restart_command_id
        ||(p->irregular.kind==NG2_IRREGULAR_DEATH&&!p->irregular.continue_outcome_ns)))return 0;
    ready=reserve(p,now,kind,0,now,out);
    if(!ready){irregular_hold(p,now,NG2_IRREGULAR_CONTROL_INVALID);return 0;}
    p->command.deadline_ns=minimum(p->command.deadline_ns,p->irregular.parent_deadline_ns);
    if(kind==NG2_ACTION_DEATH_CONTINUE){
        p->command.x=90;p->command.y=447;p->irregular.continue_command_id=p->command.id;
    }else if(kind==NG2_ACTION_RESTART){
        p->irregular.restart_command_id=p->command.id;
        p->irregular_restart_ui=p->scene.state==NG2_PAUSE?1:2;
        if(p->scene.state!=NG2_PAUSE){p->command.x=400-p->irregular_observation.top;
            p->command.y=p->irregular_observation.left+91;}
    }
    event(p)->command=p->command;*out=p->command;return 1;
}
static int irregular_begin(NG2Controller *p,uint64_t id,uint64_t now,int front,int locked,int owner){
    int kind=p->command.kind,guard=guards(front,locked,owner);
    if(!irregular_active(p)||p->irregular.stage==NG2_IRREGULAR_HELD||p->s.terminal
        ||p->s.input_state!=1||id!=p->command.id)return 0;
    if(guard){ng2_controller_cancel(p,now,guard);return 0;}
    if(p->cycle.candidate_latched){irregular_hold(p,now,NG2_IRREGULAR_CANDIDATE);return 0;}
    if(now>p->irregular.parent_deadline_ns||now>p->command.deadline_ns){
        irregular_hold(p,now,NG2_IRREGULAR_DEADLINE);return 0;}
    if(!p->irregular.durable_ns||p->irregular_ring_pending||now<p->last_now
        ||now>p->irregular.parent_deadline_ns||now>p->command.deadline_ns
        ||now<p->command.not_before_ns||!fresh(p,now)||!irregular_ui(p,kind))return 0;
    if(kind==NG2_ACTION_PAUSE){
        if(p->irregular.stage!=NG2_IRREGULAR_PAUSE||!pause_ui_ready(p,now))return 0;
    }else if(kind==NG2_ACTION_DEATH_CONTINUE){
        if(p->irregular.stage!=NG2_IRREGULAR_DEATH_CONTINUE
            ||id!=p->irregular.continue_command_id||!p->irregular.continue_intent_ns
            ||p->command.x!=90||p->command.y!=447)return 0;
    }else if(kind==NG2_ACTION_RESTART){
        if(p->irregular.stage!=NG2_IRREGULAR_RESTART_READY
            ||id!=p->irregular.restart_command_id||!p->irregular.restart_intent_ns
            ||(p->irregular.kind==NG2_IRREGULAR_DEATH&&!p->irregular.continue_outcome_ns))return 0;
        if(!irregular_restart_ticket(p)){
            irregular_hold(p,now,NG2_IRREGULAR_INVALID_UI);return 0;
        }
    }else return 0;
    if(p->s.restarts>=restart_budget(p)||p->s.inputs>=16||now-p->s.started_ns>=180*SECOND
        ||(p->s.walk_started_ns&&now-p->s.walk_started_ns>=45*SECOND)){
        irregular_hold(p,now,NG2_IRREGULAR_LIMIT);return 0;}
    p->last_now=now;p->s.input_state=2;p->preparation_epoch=0;
    event(p)->begin_ns=now;event(p)->outcome=1;return 1;
}
static void post_move_recover(NG2Controller *p,uint64_t now,int reason){
    if(p->recovery.mode!=NG2_RECOVERY_POST_MOVE){
        ++p->recovery.episode_id;++p->recovery.post_move_reacquisitions;
        p->recovery.mode=NG2_RECOVERY_POST_MOVE;
        p->sync_ns=p->latest_verified_ns?p->latest_verified_ns:now;
    }
    recovery_record(p,reason,NG2_RECOVERY_ACTUAL_TICK,now,
        reason==NG2_RECOVERY_UNSENT_DEADLINE?p->s.last_capture_id:p->proof_capture_id);
    clear_slots(p);p->s.phase=NG2_PHASE_SYNC;
    if(p->visual_phase_failed||p->beat_failed)clear_model(p);
    p->visual_phase_failed=0;
}
/* A missed callback/reissue window is not an unknown synth. Recover a live
 * unstarted MOVE or an already-not-sent SAME/FRESH pending action. Preserve
 * retired event bytes and obtain a new bounded beat from the last proof. */
static int recover_unsent_continuous_scene(NG2Controller *p,uint64_t now,
    const NG2Scene *scene,uint64_t start,uint64_t end,uint64_t prefix){
    NG2ControllerEvent *e=event(p);NG2Motion still;NG2Decision before,latest;uint64_t budget;
    int i,passage=0,partial=0;
    int pending=p->s.input_state==0&&!p->s.current_command_id&&p->continuous_ticket_valid
        &&(p->continuous_pending==NG2_CONTINUOUS_SAME||p->continuous_pending==NG2_CONTINUOUS_FRESH)
        &&e&&e->outcome==3&&e->reason==NG2_REASON_SCREEN;
    const NG2Decision *expected=pending?&p->continuous_pending_choice:&p->command_choice;
    now=maximum(now,p->last_now);
    if((!pending&&(p->s.input_state!=1||p->s.current_command_id!=p->command.id))
        ||p->command.kind!=NG2_ACTION_MOVE||!p->command.id||p->finish_requested||p->s.terminal||p->s.goods
        ||!p->s.lead_confirmed||p->s.moves<=0||!p->latest_verified_ns
        ||p->command.direction<1||p->command.direction>4
        ||!e||e->command.id!=p->command.id||e->begin_ns||(!pending&&e->outcome)
        ||now<=p->command.deadline_ns)return 0;
    p->last_now=now;
    if(now-p->s.started_ns>=180*SECOND){finish(p,now,NG2_REASON_SESSION);return 1;}
    if(p->s.walk_started_ns&&now-p->s.walk_started_ns>=45*SECOND){finish(p,now,NG2_REASON_LIMIT);return 1;}
    if(!p->command_sync_deadline)p->sync_ns=p->latest_verified_ns;
    budget=sync_deadline(p);
    if(p->command_sync_deadline)budget=minimum(budget,p->command_sync_deadline);
    if(now>=budget){
        recovery_record(p,NG2_RECOVERY_SYNC_BUDGET,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
        finish(p,now,NG2_REASON_BEAT);return 1;
    }
    if(p->passage_active){
        /* TEST153 (FR-153-PASSAGE-REISSUE-UNSENT): a reissued passage step,
         * live or still pending its reissue (SAME/FRESH), is as certainly
         * unsent as its first issue (the presend refresh of TEST115/119
         * reissues passage steps), as outside passages (FR-065-PENDING). The
         * chain and run budgets still bound reissues; only the passage
         * premises below are this branch's own. */
        if(p->passage_wait_kind
            ||expected->reason!=10||expected->obstacle!=NG2_TILE_FLOOR
            ||!passage_floor(&p->before)||!passage_floor(scene)
            ||!safe_step(p,&p->before,p->command.direction)||!safe_step(p,scene,p->command.direction))return 0;
        for(i=0;i<NG2_TILE_COUNT;++i)
            if(p->before.protected_cells[i]||scene->protected_cells[i]
                ||p->before.tiles[i]==NG2_TILE_ITEM||scene->tiles[i]==NG2_TILE_ITEM)return 0;
        passage=1;
    }
    partial=p->opened_entry_parent&&p->before.goods==NG2_GOODS_PARTIAL
        &&scene->goods==NG2_GOODS_PARTIAL&&opened_entry_floor(p,scene);
    if(!p->have_scene||start>now||end>now||now-start>FRESH||prefix!=p->s.last_completed_id
        ||p->before.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||(!partial&&(p->before.goods!=NG2_GOODS_UNKNOWN||scene->goods!=NG2_GOODS_UNKNOWN))
        ||(!passage&&(p->before.gold_state!=NG2_GOLD_CANDIDATE||scene->gold_state!=NG2_GOLD_CANDIDATE))
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(scene,0,0)!=NG2_TILE_FLOOR
        ||memcmp(p->before.protected_cells,scene->protected_cells,NG2_TILE_COUNT))return 0;
    /* TEST150 (FR-150-UNSENT-STILL-VIEW): the still player's frames obey
     * the one still-view cell rule (still_view_tiles), not exact tiles; the
     * same choice and BLOCKED zero motion remain this recovery's own
     * premises. Differing tiles outside that rule keep the quiet approach. */
    if(!still_view_tiles(p,&p->before,scene,p->command.direction)
        ||!choose_step(p,&p->before,&before)
        ||!choose_step(p,scene,&latest)
        ||!same_step(&before,expected)||!same_step(&before,&latest)
        ||!view_motion(p,&p->before,scene,p->command.direction,&still)
        ||still.kind!=NG2_BLOCKED||still.dx||still.dy){
        if(!memcmp(p->before.tiles,scene->tiles,NG2_TILE_COUNT)
            ||pending||passage||partial||!unsent_quiet_approach_scene(p,scene,&latest))return 0;
    }
    if(!pending)not_sent(p,now,NG2_REASON_LATE);
    if(partial){
        /* The old event keeps its expired window. Only a subsequent capture
         * begun after retirement may prove this fixed latest authority. */
        p->opened_entry_recovery_ns=now;
        p->gate_refresh_anchor=*scene;p->gate_refresh_choice=latest;
        p->gate_refresh_state=NG2_GATE_REFRESH_OBSERVE;p->gate_refresh_proof_id=0;
        p->gate_refresh_deadline=budget;p->gate_refresh_prefix=prefix;
        p->gate_refresh_previous=*scene;p->gate_refresh_previous_start=start;p->gate_refresh_previous_end=end;
        p->observation_refresh_active=1;
    }
    if(p->command_sync_deadline)p->recovery.mode=NG2_RECOVERY_POST_MOVE;
    post_move_recover(p,now,NG2_RECOVERY_UNSENT_DEADLINE);
    memset(&p->command,0,sizeof(p->command));p->s.current_command_id=0;
    return 1;
}
static int recover_unsent_continuous(NG2Controller *p,uint64_t now){
    if(p->route120.active)return 0;
    return recover_unsent_continuous_scene(p,now,&p->scene,p->s.last_capture_start_ns,
        p->s.last_capture_end_ns,p->last_observed_prefix);
}
/* Select and publish one new physical beat after a verified action. This is
 * not a retry of its old issued ticket, and never bypasses preparation. */
static int prepare_recovery_slot(NG2Controller *p,uint64_t now){
    uint64_t aligned,target,next,horizon,tail=p->s.lead_ns+50000000;
    if(p->recovery.mode!=NG2_RECOVERY_POST_MOVE)return 1;
    if(p->refined_data124.stage&&!refined_data_ready124(p,now,0)){
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(now>=sync_deadline(p)){
        recovery_record(p,NG2_RECOVERY_SYNC_BUDGET,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
        finish(p,now,NG2_REASON_BEAT);return 0;
    }
    if(p->beat_failed||!ng2_beat_model_valid(&p->model))return 0;
    if(now<p->model.last_ns||now-p->model.last_ns>FRESH){
        recovery_record(p,NG2_RECOVERY_MODEL_STALE,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
        clear_model(p);clear_recovery_slot(p);return 0;
    }
    if(p->model_capture_id<p->proof_capture_id)return 0;
    if(p->recovery_slot_target){
        int reason=0;
        if(!corrected(p,p->recovery_slot_target,p->recovery_slot_period,&aligned))reason=NG2_RECOVERY_ALIGNMENT;
        else if(now>p->recovery_slot_not_before-INITIAL_PREPARATION)reason=NG2_RECOVERY_PREPARATION;
        if(reason){
            recovery_record(p,reason,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
            clear_recovery_slot(p);p->s.next_target_ns=0;return 0;
        }
    }else{
        target=ng2_next_target(&p->model,now,p->s.lead_ns+INITIAL_PREPARATION);
        if(p->route120.active)while(target&&target<=p->route120.retired.target_ns){
            if(target>=NS_LIMIT-p->model.period_ns){target=0;break;}
            target+=p->model.period_ns;
        }
        if(!target||target>=NS_LIMIT-p->model.period_ns){finish(p,now,NG2_REASON_SESSION);return 0;}
        next=target+p->model.period_ns;
        if(next<p->s.lead_ns||next-p->s.lead_ns>=NS_LIMIT-10000000){finish(p,now,NG2_REASON_SESSION);return 0;}
        horizon=minimum(p->s.last_capture_start_ns+FRESH,p->model.last_ns+FRESH);
        horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);
        horizon=minimum(horizon,session_bound(p));
        if(p->stationary_wait_parent)horizon=minimum(horizon,p->stationary_wait_parent);
        if(p->route120.active)horizon=minimum(horizon,p->route120.P);
        if(p->opened_entry_parent)horizon=minimum(horizon,p->opened_entry_parent);
        if(horizon<tail||target-p->s.lead_ns>horizon-tail){finish(p,now,NG2_REASON_STALE);return 0;}
        p->recovery_slot_target=target;p->recovery_slot_not_before=target-p->s.lead_ns;
        p->recovery_slot_period=p->model.period_ns;
        p->recovery_slot_deadline=minimum(p->recovery_slot_not_before+10000000,horizon-tail);
        p->recovery_slot_schedule=minimum(next-p->s.lead_ns+10000000,horizon);
        p->recovery_slot_visual=horizon;
    }
    if(p->refined_data124.stage){
        const NG2RefinedPassageData124 *data=&p->refined_data124;
        p->recovery_slot_deadline=minimum(p->recovery_slot_deadline,data->schedule);
        p->recovery_slot_schedule=minimum(p->recovery_slot_schedule,data->schedule);
        p->recovery_slot_visual=minimum(p->recovery_slot_visual,data->P);
        if(p->recovery_slot_target<=data->retired.target_ns
            ||p->recovery_slot_not_before>p->recovery_slot_deadline){finish(p,now,NG2_REASON_LATE);return 0;}
    }
    p->s.next_target_ns=p->recovery_slot_target;
    if(p->recovery_slot_not_before-now>INITIAL_PUBLICATION)return 0;
    if(p->s.last_capture_start_ns<p->recovery_slot_not_before
        &&p->recovery_slot_not_before-p->s.last_capture_start_ns>CONTINUOUS_SOURCE)return 0;
    return 1;
}
/* A late committed MOVED can be current yet too old to acquire the next
 * beat's source permission. Retire only that unissued candidate; the old
 * ACK/event and all new-slot freshness/preparation checks remain unchanged. */
static void recover_late_verified_source(NG2Controller *p,uint64_t now){
    const NG2ControllerEvent *e=event(p);uint64_t not_before;
    if(p->finish_requested||p->s.terminal||p->s.goods||!p->have_scene
        ||p->s.phase!=NG2_PHASE_WALK||!p->s.lead_confirmed||p->s.moves<=0
        ||p->s.input_state||p->s.current_command_id||p->replan_pending||p->continuous_pending
        ||p->proof_reacquire||p->visual_phase_failed||p->beat_failed
        ||p->stationary_wait_active||p->gate_refresh_state||p->passage_wait_kind
        ||!p->proof_deadline||p->proof_deadline!=p->motion_wait.deadline_ns
        ||now>p->proof_deadline||now>p->schedule_deadline||now>p->next_deadline
        ||(p->next_update_deadline&&now>p->next_update_deadline)
        ||!p->next_nominal||!p->next_period||!ng2_beat_model_valid(&p->model)
        ||p->scene.state!=NG2_FLOOR||p->scene.goods!=NG2_GOODS_UNKNOWN
        ||p->command.kind!=NG2_ACTION_MOVE||p->command.direction<1||p->command.direction>4
        ||!e||memcmp(&e->command,&p->command,sizeof(p->command))||e->outcome!=2
        ||!e->begin_ns||!e->end_ns||e->end_ns!=p->ack_ns||e->begin_ns>e->end_ns
        ||e->motion!=NG2_MOVED||e->dx!=dx[p->command.direction]||e->dy!=dy[p->command.direction]
        ||p->s.last_completed_id!=p->command.id||p->last_observed_prefix!=p->command.id
        ||!p->proof_capture_id||p->proof_capture_id!=p->s.last_capture_id
        ||e->observed_capture_id!=p->proof_capture_id||p->motion_wait.active
        ||p->motion_wait.command_id!=p->command.id
        ||p->motion_wait.source_capture_id!=p->command.source_capture_id
        ||p->motion_wait.last_capture_id!=p->proof_capture_id||p->motion_wait.last_motion!=NG2_MOVED
        ||!p->motion_wait.attempts||p->latest_verified_ns!=p->observe_now
        ||p->s.last_capture_start_ns<p->ack_ns||p->s.last_capture_end_ns>now
        ||now<p->latest_verified_ns||p->s.next_target_ns<p->s.lead_ns)return;
    not_before=p->s.next_target_ns-p->s.lead_ns;
    if((now<not_before&&not_before-now>CONTINUOUS_PUBLICATION)
        ||p->s.last_capture_start_ns>=not_before
        ||not_before-p->s.last_capture_start_ns<=CONTINUOUS_SOURCE)return;
    if(p->command_sync_deadline){
        if(now>=p->command_sync_deadline||sync_deadline(p)>p->command_sync_deadline)return;
        p->recovery.mode=NG2_RECOVERY_POST_MOVE; /* Preserve the existing episode's bound. */
    }
    post_move_recover(p,now,NG2_RECOVERY_VISUAL_SCHEDULE);
}
/* A proved V2 unit may keep its never-issued next physical beat when50ms
 * preparation would skip it and the default route has no observed-cost room.
 * This local proposal grants no input and never changes an issued ticket. */
typedef struct {
    uint64_t target,not_before,period,deadline,schedule,visual;
} NG2UpperPostunitSlot;
static int upper_postunit_slot(NG2Controller *p,uint64_t now,NG2UpperPostunitSlot *slot){
    const NG2ControllerEvent *e=event(p);
    uint64_t target,aligned,period=p->model.period_ns,not_before,horizon,tail,next,deadline,last,offset;
    int previous_direction,remaining;
    if(!p->upper.active||p->upper.variant!=2||!p->restart_yield.s.enabled||p->upper.stage!=2
        ||p->upper.steps!=5||p->upper.inputs<1||p->upper.inputs>4
        ||p->upper.horizontal!=(p->upper.inputs<2?p->upper.inputs:2)
        ||p->upper.down!=(p->upper.inputs>2?p->upper.inputs-2:0)
        ||p->finish_requested||p->s.terminal||p->s.input_state||p->s.current_command_id
        ||p->s.inputs>=16||p->event_count>=EVENT_CAP||p->restart_yield.s.pending
        ||p->cycle.pending||p->cycle_assessing||p->cycle.candidate_latched
        ||p->cycle.status!=NG2_RING_OK||p->cycle.outcome!=NG2_RING_UNKNOWN
        ||p->cycle.coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||p->recovery.mode!=NG2_RECOVERY_POST_MOVE||p->replan_pending||p->continuous_pending
        ||!p->recovery_slot_target||!p->recovery_slot_period||!p->recovery_slot_visual
        ||!fresh(p,now)||!ng2_beat_model_valid(&p->model)||p->beat_failed
        ||now<p->model.last_ns||now-p->model.last_ns>FRESH||p->model_capture_id<p->proof_capture_id
        ||!upper_identity(p)||!upper_floor(p,&p->scene)||!upper_same_zero(p,&p->scene))return 0;
    /* The exact latest event is this route's known unit. Any later published,
     * NOT_SENT or UNKNOWN input makes this identity unavailable, even if a
     * later model nudges its numeric representation of that same beat. */
    previous_direction=p->upper.inputs<=2?p->upper.direction:NG2_DOWN;
    if(previous_direction<NG2_LEFT||previous_direction>NG2_DOWN)return 0;
    if(!e||e->command.kind!=NG2_ACTION_MOVE||e->command.direction!=previous_direction
        ||e->outcome!=2||e->motion!=NG2_MOVED||e->dx!=dx[previous_direction]
        ||e->dy!=dy[previous_direction]||!e->begin_ns
        ||e->end_ns!=p->ack_ns||now<e->end_ns||p->s.last_capture_start_ns<e->end_ns
        ||e->command.id!=p->upper.issued||e->command.id!=p->s.last_completed_id
        ||e->command.id!=p->cycle.prefix||e->command.id!=p->upper.prefix
        ||e->command.ordinal!=p->s.last_ordinal||e->command.ordinal!=p->upper.ordinal
        ||!step_frame155(e,p->cycle.prefix,p->cycle.capture_id)||p->upper.capture!=p->cycle.capture_id
        ||memcmp(&e->command,&p->command,sizeof(p->command))||!p->command_period
        ||e->command.target_ns>=NS_LIMIT-p->command_period)return 0;
    if(upper_budget(p,now,p->recovery_slot_target)){
        /* This observed offset only limits where the short preparation is
         * tried; it is no future cost bound or extra input authority. */
        remaining=p->upper.steps-p->upper.horizontal-p->upper.down;
        if(p->upper.anchor_end<e->command.target_ns||p->upper.anchor_end<p->cycle.capture_start_ns
            ||p->upper.anchor_end>p->cycle.worker_started_ns
            ||p->cycle.worker_started_ns>p->cycle.assessment_ns
            ||p->recovery_slot_target>=NS_LIMIT
            ||period>(NS_LIMIT-p->recovery_slot_target)/(uint64_t)remaining)return 0;
        offset=p->upper.anchor_end-e->command.target_ns;
        last=p->recovery_slot_target+(uint64_t)(remaining-1)*period;
        if(offset<=p->upper.parent&&last<=p->upper.parent-offset)return 0;
    }
    target=ng2_next_target(&p->model,now,p->s.lead_ns);
    if(!target||target>=NS_LIMIT-period||target<p->s.lead_ns
        ||!corrected(p,e->command.target_ns+p->command_period,p->command_period,&aligned)
        ||target!=aligned||target>=p->recovery_slot_target
        ||!corrected(p,p->recovery_slot_target,p->recovery_slot_period,&aligned)
        ||aligned!=target+period||!upper_budget(p,now,target))return 0;
    not_before=target-p->s.lead_ns;
    if(not_before<=now||not_before-now>=INITIAL_PREPARATION
        ||not_before-now>INITIAL_PUBLICATION||not_before>=NS_LIMIT-10000000
        ||(p->s.last_capture_start_ns<not_before
            &&not_before-p->s.last_capture_start_ns>CONTINUOUS_SOURCE)
        ||p->s.last_capture_start_ns>=NS_LIMIT-FRESH||p->model.last_ns>=NS_LIMIT-FRESH
        ||p->s.lead_ns>=NS_LIMIT-50000000)return 0;
    tail=p->s.lead_ns+50000000;
    horizon=minimum(p->recovery_slot_visual,p->s.last_capture_start_ns+FRESH);
    horizon=minimum(horizon,p->model.last_ns+FRESH);horizon=minimum(horizon,session_bound(p));
    horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);
    horizon=minimum(horizon,p->cycle.continuation_deadline_ns);horizon=minimum(horizon,p->upper.parent);
    if(horizon<tail||not_before>horizon-tail)return 0;
    deadline=minimum(not_before+10000000,minimum(p->recovery_slot_deadline,horizon-tail));
    next=target+period;
    if(deadline<not_before||now>deadline||next<p->s.lead_ns
        ||next-p->s.lead_ns>=NS_LIMIT-10000000)return 0;
    slot->target=target;slot->not_before=not_before;slot->period=period;slot->deadline=deadline;
    slot->schedule=minimum(p->recovery_slot_schedule,minimum(next-p->s.lead_ns+10000000,horizon));
    slot->visual=horizon;return 1;
}
/* TEST162: the route's reserved step missed its send window or its send
 * was refused.  The newest accepted frame is still the route's place, so the
 * step is withdrawn and the route waits for a passing frame (stage 1). */
static int route_withdraw162(NG2Controller *p,uint64_t now,int reason){
    const NG2Scene *latest=&p->scene;
    if(!TEST162_RULES||!p->have_scene||p->s.terminal||p->finish_requested||p->cycle.pending)return 0;
    if(p->upper.active&&p->upper.stage==3){
        if(!route_unsent162(p,p->upper.issued)||!upper_identity(p)||now>p->upper.parent
            ||!upper_observed_world124(p,latest)||!route_zero162(p,latest,upper_direction(p)))return 0;
        route_retire162(p,now,reason);p->upper.stage=1;p->upper.static_proof.valid=0;return 1;
    }
    if(p->lower.active&&p->lower.stage==3){
        if(!route_unsent162(p,p->lower.issued)
            ||!route_still162(p,latest,now,NG2_DOWN,p->lower.parent,p->lower.level,lower_identity162(p)))return 0;
        route_retire162(p,now,reason);p->lower.stage=1;return 1;
    }
    if(p->entry.active&&p->entry.stage==3){
        if(!route_unsent162(p,p->entry.issued)
            ||!route_still162(p,latest,now,NG2_UP,p->entry.parent,p->entry.level,entry_identity(p)))return 0;
        route_retire162(p,now,reason);p->entry.stage=1;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;return 1;
    }
    return 0;
}
static int upper_tick(NG2Controller *p,uint64_t now,NG2Command *out){
    int d,prepared,postunit=0;NG2UpperPostunitSlot slot={0};
    if(!p->upper.active||p->upper.stage>=6)return -2;
    /* The frozen parent bounds MOVE, not the normal worker's data budget. */
    if(p->cycle.pending){
        if(now>p->cycle.deadline_ns&&!late_retake163(p,now,p->cycle.worker_started_ns==0))
            cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
        return 0;
    }
    if(p->upper.level!=p->cycle.level_id||now>p->upper.parent){
        if(p->s.input_state==3)end_visual_wait(p);
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 0;
    }
    if(p->s.input_state==1){
        if(now>p->command.deadline_ns&&!route_withdraw162(p,now,NG2_REASON_LATE)){
            not_sent(p,now,NG2_REASON_LATE);cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);}
        return 0;
    }
    if(p->s.input_state==3){
        if(now>p->motion_wait.deadline_ns){end_visual_wait(p);cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);}
        return 0;
    }
    if(p->upper.stage!=2)return 0;
    if(!upper_identity(p)||p->upper.inputs>=p->upper.steps||p->s.inputs>=16||!upper_floor(p,&p->scene)){
        upper_hold(p);return 0;
    }
    if(!fresh(p,now))return 0;
    prepared=prepare_recovery_slot(p,now);
    if(!p->finish_requested&&upper_postunit_slot(p,now,&slot)){
        p->recovery_slot_target=slot.target;p->recovery_slot_not_before=slot.not_before;
        p->recovery_slot_period=slot.period;p->recovery_slot_deadline=slot.deadline;
        p->recovery_slot_schedule=slot.schedule;p->recovery_slot_visual=slot.visual;
        p->s.next_target_ns=slot.target;prepared=postunit=1;
    }
    if(!prepared)return 0;
    if(!upper_budget(p,now,p->recovery_slot_target)){upper_hold(p);return 0;}
    d=upper_direction(p);memset(&p->command_choice,0,sizeof(p->command_choice));
    p->command_choice.direction=d;p->command_choice.reason=5;
    p->command_choice.target_x=dx[d];p->command_choice.target_y=dy[d];p->command_choice.obstacle=NG2_TILE_FLOOR;
    if(reserve(p,now,NG2_ACTION_MOVE,d,p->recovery_slot_target,out)==1){
        p->upper.stage=3;p->upper.issued=out->id;p->upper.ordinal=out->ordinal;return 1;
    }
    if(postunit){clear_recovery_slot(p);p->s.next_target_ns=0;if(!p->finish_requested)upper_hold(p);}
    return 0;
}

static int lower_tick(NG2Controller *p,uint64_t now,NG2Command *out){
    if(!p->lower.active||p->lower.stage>=6)return -2;
    if(p->cycle.pending){
        if(now>p->cycle.deadline_ns&&!late_retake163(p,now,p->cycle.worker_started_ns==0))
            cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
        return 0;
    }
    if(p->lower.level!=p->cycle.level_id||now>p->lower.parent){
        if(p->s.input_state==3)end_visual_wait(p);
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 0;
    }
    if(p->s.input_state==1){
        if(now>p->command.deadline_ns&&!route_withdraw162(p,now,NG2_REASON_LATE))
            cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
        return 0;
    }
    if(p->s.input_state==3){
        if(now>p->motion_wait.deadline_ns){end_visual_wait(p);cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);}
        return 0;
    }
    if(p->lower.stage!=2)return 0;
    if(p->lower.inputs>=p->lower.steps||p->s.inputs>=16||!lower_parent_fits(p)){
        cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_LIMIT);return 0;
    }
    if(!fresh(p,now)||!prepare_recovery_slot(p,now))return 0;
    memset(&p->command_choice,0,sizeof(p->command_choice));p->command_choice.direction=NG2_DOWN;
    p->command_choice.reason=5;p->command_choice.target_y=1;p->command_choice.obstacle=NG2_TILE_FLOOR;
    if(reserve(p,now,NG2_ACTION_MOVE,NG2_DOWN,p->recovery_slot_target,out)==1){
        p->lower.stage=3;p->lower.issued=out->id;p->lower.ordinal=out->ordinal;return 1;
    }
    return 0;
}
static int entry_tick(NG2Controller *p,uint64_t now,NG2Command *out){
    if(!p->entry.active||p->entry.stage>=6)return -2;
    if(p->entry.level!=p->cycle.level_id){
        if(p->s.input_state==3)end_visual_wait(p);
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 0;
    }
    /* The parent bounds observational inputs, not the current normal
     * worker's immutable data budget or its possible positive result. */
    if(p->cycle.pending){
        if(now>p->cycle.deadline_ns&&!late_retake163(p,now,p->cycle.worker_started_ns==0))
            cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
        return 0;
    }
    if(now>p->entry.parent){
        if(p->s.input_state==3)end_visual_wait(p);
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 0;
    }
    if(p->s.input_state==1){
        if(now>p->command.deadline_ns&&!route_withdraw162(p,now,NG2_REASON_LATE))
            cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
        return 0;
    }
    if(p->s.input_state==3){
        if(now>p->motion_wait.deadline_ns){end_visual_wait(p);cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);}
        return 0;
    }
    if(p->entry.stage!=2)return 0;
    if(p->entry.inputs>=2||p->s.inputs>=16||!entry_identity(p)){
        cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_LIMIT);return 0;}
    if(!fresh(p,now)||!prepare_recovery_slot(p,now))return 0;
    p->command_choice=p->entry.choice;
    if(reserve(p,now,NG2_ACTION_MOVE,NG2_UP,p->recovery_slot_target,out)==1){
        p->entry.stage=3;p->entry.issued=out->id;p->entry.ordinal=out->ordinal;return 1;}
    return 0;
}
static int restart_yield_tick(NG2Controller *p,uint64_t now,NG2Command *out){
    NG2RestartYield *y=&p->restart_yield;int result;
    if(!y->s.pending)return -2;
    if(!restart_yield_basis(p,now))restart_yield_invalidate(p);
    if(p->cycle.pending&&now>p->cycle.deadline_ns)cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
    if(y->s.invalid){finish(p,now,p->s.reason?p->s.reason:NG2_REASON_CAPTURE);return -2;}
    if(p->campaign.enabled)return 0; /* Runtime's real drain may only end DATA. */
    if(p->s.input_state==1){
        if(now>p->command.deadline_ns){restart_yield_invalidate(p);not_sent(p,now,NG2_REASON_LATE);finish(p,now,NG2_REASON_LATE);}
        return 0;
    }
    if(p->s.input_state||!y->s.permitted||!ng2_controller_restart_yield_ready(p,now))return 0;
    if(y->permit_capture!=p->s.last_capture_id||y->permit_start!=p->s.last_capture_start_ns){y->s.permitted=0;return 0;}
    p->handoff.kind=NG2_HANDOFF_RESTARTED_BUDGET;p->handoff.reason=NG2_REASON_LIMIT;
    p->handoff.qualified_ns=now;p->handoff.source_capture_id=y->permit_capture;
    p->handoff.source_prefix=y->s.restart_command_id;
    finish(p,now,NG2_REASON_LIMIT);p->final_pause_attempted=1;
    result=reserve(p,now,NG2_ACTION_PAUSE,0,0,out);
    if(result==1){
        y->pause=out->id;p->handoff_pause_command=out->id;p->handoff_pause_bound=1;
        p->handoff.completed_prefix=out->id;p->cycle.pause_source_capture_id=out->source_capture_id;
    }else restart_yield_invalidate(p);
    return result;
}
static int cycle_tick(NG2Controller *p,uint64_t now,NG2Command *out){
    if(p->cycle.pending&&((p->cycle.capture_id&&now>p->cycle.deadline_ns)
        ||(!p->cycle.capture_id&&now-p->cycle.hold_started_ns>=TRANSITION))){
        if(p->cycle.capture_id&&(cycle_retry_wait(p,now,p->cycle.worker_started_ns==0)
            ||late_retake163(p,now,p->cycle.worker_started_ns==0)))return 0;
        if(p->cycle.worker_started_ns&&p->cycle.state==NG2_CYCLE_ASSESS&&p->cycle.full_seen&&!p->cycle.partial
            &&!p->s.input_state&&!p->cycle_full_spent&&!p->entry.active&&!p->lower.active
            &&cycle_retry_source_qualified(&p->cycle_anchor)
            &&now<=p->cycle.continuation_deadline_ns)return 0;
        cycle_failure(p,now,p->cycle.capture_id?NG2_RING_DEADLINE:NG2_RING_KERNEL,
            p->cycle.capture_id?NG2_REASON_LATE:NG2_REASON_CAPTURE);
    }
    if(p->cycle.state==NG2_CYCLE_OBSERVE_MORE&&now>p->cycle.continuation_deadline_ns)
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
    if(p->cycle_current_active==1&&p->cycle.pending)return 0;
    if(p->s.input_state==1){
        if(now>p->command.deadline_ns){
            not_sent(p,now,NG2_REASON_LATE);cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_LATE);
        }else return 0;
    }
    if(p->s.input_state==3){
        if(p->command.kind==NG2_ACTION_MOVE&&now>p->motion_wait.deadline_ns){
            end_visual_wait(p);cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
        }else{
            if(now>=p->ack_ns&&now-p->ack_ns>=TRANSITION)
                terminal(p,now,p->command.kind==NG2_ACTION_RESTART?NG2_REASON_RESTART:NG2_REASON_CAPTURE);
            return 0;
        }
    }
    if(p->have_scene&&p->scene.state==NG2_PAUSE&&fresh(p,now)&&p->cycle.pause_capture_id){
        p->s.paused=1;
        if(p->cycle.outcome==NG2_RING_NEGATIVE&&p->cycle.status==NG2_RING_OK
            &&p->cycle.durable_ns&&!p->cycle_storage_error&&!p->cycle_restart_unproved){
            int result;
            if(p->cycle.completed_shops>=4||p->s.restarts>=restart_budget(p)){
                mint_negative_handoff(p,now);terminal(p,now,NG2_REASON_LIMIT);return 0;
            }
            if(!p->scene.restart_label||now<p->ack_ns||now-p->ack_ns<UI_SETTLE_NS)return 0;
            p->restart_pending=1;result=reserve(p,now,NG2_ACTION_RESTART,0,0,out);
            if(result==1){p->cycle.restart_command_id=out->id;p->cycle.state=NG2_CYCLE_NEGATIVE_RESTART;}
            return result;
        }
        if(!p->cycle.pending&&(p->cycle.durable_ns||p->cycle_storage_error))
            terminal(p,now,p->s.reason);
        return 0;
    }
    if(p->cycle_full_framing){
        if(p->cycle_full_framing!=2)return 0;
        if(p->cycle_entered.active&&!cycle_entered_identity(p)){
            cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_SCREEN);return 0;}
        if(now>p->cycle.continuation_deadline_ns||p->s.inputs>=16){
            cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_LIMIT);return 0;}
        if(!fresh(p,now)||p->last_observed_prefix!=p->cycle.prefix)return 0;
        if(!prepare_recovery_slot(p,now))return 0;
        p->command_choice=p->cycle_full_choice;
        if(reserve(p,now,NG2_ACTION_MOVE,p->cycle_full_choice.direction,p->recovery_slot_target,out)==1){
            p->cycle_entered.active=0;p->cycle_full_framing=3;return 1;}
        return 0;
    }
    if(p->cycle.next_floor_capture_id&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART)return 0;
    if(p->cycle_full_data_active&&p->cycle.pending)return 0;
    if(p->cycle.state==NG2_CYCLE_OBSERVE_MORE||(p->cycle.partial&&!p->cycle.full_seen&&p->cycle.pending))return 0;
    /* TEST155 review P0-1: an unbound hold waits for the still frame; a
     * PAUSE now would leave only PAUSE frames, which bind nothing. */
    if(!(p->cycle.pending&&!p->cycle.capture_id&&p->step_unsettled155)
        &&!p->cycle_pause_attempted&&!p->need_fresh_cleanup&&fresh(p,now)&&p->scene.state==NG2_FLOOR
        &&p->last_observed_prefix==p->s.last_completed_id&&pause_ui_ready(p,now)
        &&!pause_waits(p,now,p->cycle.hold_started_ns+TRANSITION-SECOND)){
        int result;
        p->cycle_pause_attempted=1;result=reserve(p,now,NG2_ACTION_PAUSE,0,0,out);
        if(result==1)p->cycle.pause_source_capture_id=out->source_capture_id;
        return result;
    }
    if(now>=p->cycle.hold_started_ns&&now-p->cycle.hold_started_ns>=TRANSITION)
        terminal(p,now,p->s.reason?p->s.reason:NG2_REASON_CAPTURE);
    return 0;
}
static int initial_restart_tick(NG2Controller *p,uint64_t now,NG2Command *out){
    NG2InitialRestart *initial=&p->initial_restart;int result;
    if(!initial_restart_active(p)||p->finish_requested)return -2;
    if(p->cycle.candidate_latched){initial->stage=NG2_INITIAL_HELD;return -2;}
    if(initial->parent&&now>=initial->parent){
        initial->stage=NG2_INITIAL_HELD;finish(p,now,NG2_REASON_RESTART);return -2;
    }
    if(p->s.input_state==1){
        if(now>p->command.deadline_ns){not_sent(p,now,NG2_REASON_LATE);
            initial->stage=NG2_INITIAL_HELD;finish(p,now,NG2_REASON_LATE);}
        return 0;
    }
    if(p->s.input_state)return 0;
    if(initial->stage==NG2_INITIAL_VETO){
        if(!p->cycle.pending)return 0;
        result=cycle_tick(p,now,out);
        if(result==1){
            if(out->kind!=NG2_ACTION_PAUSE){not_sent(p,now,NG2_REASON_SCREEN);
                initial->stage=NG2_INITIAL_HELD;finish(p,now,NG2_REASON_SCREEN);memset(out,0,sizeof(*out));return 0;}
            initial->pause=out->id;
        }
        return result;
    }
    if(!p->have_scene||!fresh(p,now)||!initial->parent
        ||p->last_observed_prefix!=p->s.last_completed_id
        ||!restart_yield_ui_source(p,p->s.last_capture_id,p->s.last_capture_start_ns,now,0))return 0;
    if(initial->stage==NG2_INITIAL_PAUSE&&p->scene.state==NG2_FLOOR&&pause_ui_ready(p,now)
        &&!pause_waits(p,now,initial->parent-SECOND)){
        result=reserve(p,now,NG2_ACTION_PAUSE,0,0,out);
        if(result==1)initial->pause=out->id;
        return result;
    }
    if(initial->stage==NG2_INITIAL_RESTART&&p->scene.state==NG2_PAUSE&&p->scene.restart_label
        &&!p->cycle.pending&&!p->cycle_late_worker&&p->s.restarts<restart_budget(p)
        &&(!initial->pause||(now>=p->ack_ns&&now-p->ack_ns>=UI_SETTLE_NS))){
        result=reserve(p,now,NG2_ACTION_RESTART,0,0,out);
        if(result==1){initial->restart=out->id;initial->stage=NG2_INITIAL_FLOOR;
            event(p)->reason=NG2_REASON_RESTART;}
        return result;
    }
    return 0;
}
static int initial_restart_begin_reason(NG2Controller *p,uint64_t now){
    const NG2InitialRestart *initial=&p->initial_restart;
    if(!initial_restart_active(p))return 0;
    if(!initial->parent||now>=initial->parent||!fresh(p,now)
        ||p->last_observed_prefix!=p->s.last_completed_id
        ||!restart_yield_ui_source(p,p->s.last_capture_id,p->s.last_capture_start_ns,now,0))return NG2_REASON_SCREEN;
    if(p->command.kind==NG2_ACTION_RESTART){
        uint64_t prefix=initial->pause?initial->pause:initial->source_prefix;
        if(initial->stage!=NG2_INITIAL_FLOOR||p->command.id!=initial->restart
            ||p->s.last_completed_id!=prefix||p->scene.state!=NG2_PAUSE||!p->scene.restart_label
            ||p->cycle.pending||p->cycle_late_worker||p->cycle.candidate_latched
            ||(initial->pause&&(now<p->ack_ns||now-p->ack_ns<UI_SETTLE_NS)))return NG2_REASON_SCREEN;
    }else if(p->command.kind==NG2_ACTION_PAUSE){
        if(p->command.id!=initial->pause||p->scene.state!=NG2_FLOOR
            ||p->s.last_completed_id!=initial->source_prefix)return NG2_REASON_SCREEN;
    }else return NG2_REASON_SCREEN;
    return 0;
}
static int impl_tick(NG2Controller *p,uint64_t now,int32_t front,int32_t locked,int32_t owner,NG2Command *out){
    NG2Decision choice;int guard;
    if(out)memset(out,0,sizeof(*out));
    if(!p||!out||!valid_time(now)||now<p->last_now)return -1;
    p->last_now=now;
    if(p->s.terminal)return 0;
    revoke_clear_handoff(p,NULL,now);
    guard=guards(front,locked,owner);
    if(guard){ng2_controller_cancel(p,now,guard);return 0;}
    if(now-p->s.started_ns>=180*SECOND||campaign_expired(p,now)){ng2_controller_cancel(p,now,NG2_REASON_SESSION);return 0;}
    if(p->have_scene&&p->s.last_capture_end_ns>now){ng2_controller_cancel(p,now,NG2_REASON_CAPTURE);return 0;}
    if(p->s.walk_started_ns&&now-p->s.walk_started_ns>=45*SECOND)finish(p,now,NG2_REASON_LIMIT);
    if(p->refined_data124.stage==1){
        NG2RefinedPassageData124 *data=&p->refined_data124;
        const NG2ControllerEvent *retired=event(p);
        if(now>=data->P||now>=data->W||now>data->schedule){finish(p,now,NG2_REASON_LATE);return 0;}
        if(!refined_data_world124(p)||p->s.input_state||p->s.current_command_id
            ||!retired||memcmp(&retired->command,&data->retired,sizeof(data->retired))
            ||retired->begin_ns||retired->outcome!=3||retired->reason!=NG2_REASON_SCREEN){
            finish(p,now,NG2_REASON_SCREEN);return 0;
        }
        if(!data->retired_at)data->retired_at=now;
    }
    if(p->restart_yield.s.enabled&&!p->restart_yield.s.initial_pause_seen){
        if(now-p->s.started_ns>=TRANSITION)terminal(p,now,NG2_REASON_SCREEN);
        return 0;
    }
    {int handled=restart_yield_tick(p,now,out);if(handled!=-2)return handled;}
    if(p->restart_yield.s.enabled&&!p->restart_yield.s.invalid&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART
        &&p->cycle.next_floor_capture_id)return 0; /* Durable outcome has no UI authority yet. */
    if(p->stationary_wait_active&&now>=stationary_wait_limit(p))finish(p,now,NG2_REASON_BEAT);
    {int handled=irregular_tick(p,now,out);if(handled!=-2)return handled;}
    if(p->s.input_state==2||p->s.input_state==4)return 0;
    {int handled=initial_restart_tick(p,now,out);if(handled!=-2)return handled;}
    if(p->upper.active&&!p->finish_requested){int handled=upper_tick(p,now,out);if(handled!= -2)return handled;}
    if(p->lower.active&&!p->finish_requested){int handled=lower_tick(p,now,out);if(handled!= -2)return handled;}
    if(p->entry.active&&!p->finish_requested){int handled=entry_tick(p,now,out);if(handled!= -2)return handled;}
    if(cycle_holding(p)&&!p->finish_requested)return cycle_tick(p,now,out);
    if(initial_recoverable(p)&&now>=sync_deadline(p)){
        recovery_record(p,NG2_RECOVERY_SYNC_BUDGET,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
        finish(p,now,NG2_REASON_BEAT);
    }
    if(!p->finish_requested&&p->recovery.mode==NG2_RECOVERY_POST_MOVE&&now>=sync_deadline(p)){
        recovery_record(p,NG2_RECOVERY_SYNC_BUDGET,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
        finish(p,now,NG2_REASON_BEAT);return 0;
    }
    if(p->s.input_state==1){
        if(p->command_sync_deadline&&now>=p->command_sync_deadline){
            recovery_record(p,NG2_RECOVERY_SYNC_BUDGET,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
            finish(p,now,NG2_REASON_BEAT);return 0;
        }
        if(now>p->command.deadline_ns){
            if(initial_recover(p,NG2_RECOVERY_UNSENT_DEADLINE,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id))return 0;
            if(recover_unsent_continuous(p,now))return 0;
            not_sent(p,now,NG2_REASON_LATE);finish(p,now,NG2_REASON_LATE);
            if(!p->finish_requested)return 0; /* TEST162: withdrawn */
        }
        else return 0;
    }
    if(p->s.input_state==0&&p->continuous_pending&&now>p->command.deadline_ns
        &&recover_unsent_continuous(p,now))return 0;
    if(p->s.input_state==3){
        uint64_t timeout=p->command.kind==NG2_ACTION_PAUSE&&p->finish_requested?FRESH:TRANSITION;
        if(p->command.kind==NG2_ACTION_MOVE&&now>p->motion_wait.deadline_ns){
            recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
            end_visual_wait(p);finish(p,now,NG2_REASON_LATE);
        }else{
            if(now>=p->ack_ns&&now-p->ack_ns>=timeout){terminal(p,now,p->command.kind==NG2_ACTION_RESTART?NG2_REASON_RESTART:NG2_REASON_CAPTURE);}
            return 0;
        }
    }
    if(p->proof_deadline&&!p->finish_requested){
        if(now>p->proof_deadline){
            recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_TICK,now,p->proof_capture_id);
            p->proof_deadline=0;finish(p,now,NG2_REASON_LATE);return 0;
        }
        /* The stationary entrance path already recorded its old model before
         * clearing it. Check the same parent horizon without recording twice. */
        if(p->stationary_gate_recovery_pending)p->stationary_gate_recovery_pending=0;
        else if(p->proof_reacquire||p->visual_phase_failed||p->beat_failed||!ng2_beat_model_valid(&p->model)
            ||now>p->schedule_deadline||!p->s.next_target_ns||now>p->next_deadline
            ||(p->next_update_deadline&&now>p->next_update_deadline))
            post_move_recover(p,now,p->visual_phase_failed||p->beat_failed?
                NG2_RECOVERY_VISUAL_PHASE:NG2_RECOVERY_VISUAL_SCHEDULE);
        else recover_late_verified_source(p,now);
        p->proof_deadline=0;p->proof_reacquire=0;
    }
    if(!p->finish_requested&&initial_slot_active(p)){
        uint64_t aligned;
        if(p->beat_failed||!ng2_beat_model_valid(&p->model)||now<p->model.last_ns
            ||now-p->model.last_ns>FRESH
            ||!corrected(p,p->initial_slot_target,p->initial_slot_period,&aligned)){
            if(initial_recover(p,NG2_RECOVERY_ALIGNMENT,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id))return 0;
            finish(p,now,NG2_REASON_BEAT);return 0;
        }
        if(!p->initial_ticket_valid&&now>p->initial_slot_not_before-INITIAL_PREPARATION){
            if(initial_recover(p,NG2_RECOVERY_PREPARATION,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id))return 0;
            finish(p,now,NG2_REASON_LATE);return 0;
        }
    }
    if(p->finish_requested){
        if(p->have_scene&&p->scene.state==NG2_PAUSE&&fresh(p,now)){p->s.paused=1;terminal(p,now,p->s.reason);return 0;}
        if(!p->final_pause_attempted&&!p->need_fresh_cleanup&&fresh(p,now)&&p->scene.state==NG2_FLOOR
            &&p->last_observed_prefix==p->s.last_completed_id&&pause_ui_ready(p,now)
            &&!pause_waits(p,now,p->finish_ns+TRANSITION-SECOND)){
            p->final_pause_attempted=1;return reserve(p,now,NG2_ACTION_PAUSE,0,0,out);}
        if(now>=p->finish_ns&&now-p->finish_ns>=TRANSITION)terminal(p,now,p->s.reason);
        return 0;
    }
    if(!p->have_scene){if(now-p->s.started_ns>=TRANSITION)terminal(p,now,NG2_REASON_CAPTURE);return 0;}
    if(!fresh(p,now)){finish(p,now,NG2_REASON_STALE);return 0;}
    if(p->scene.state==NG2_UNKNOWN){if(now-p->transition_ns>=TRANSITION)terminal(p,now,NG2_REASON_SCREEN);return 0;}
    if(p->s.phase==NG2_PHASE_SEARCH&&p->scene.state==NG2_PAUSE)return reserve(p,now,NG2_ACTION_RESUME,0,0,out);
    if(p->s.phase==NG2_PHASE_PAUSE){
        if(p->scene.state==NG2_PAUSE&&p->scene.restart_label&&now>=p->ack_ns&&now-p->ack_ns>=UI_SETTLE_NS){
            if(p->s.restarts>=restart_budget(p)){finish(p,now,NG2_REASON_LIMIT);return 0;}
            p->restart_pending=1;return reserve(p,now,NG2_ACTION_RESTART,0,0,out);}
        if(now>=p->ack_ns&&now-p->ack_ns>=TRANSITION)terminal(p,now,NG2_REASON_RESTART);
        return 0;
    }
    if(p->scene.state!=NG2_FLOOR){finish(p,now,NG2_REASON_SCREEN);return 0;}
    if(p->initial_view_pending||p->initial_candidate_waiting){
        /* Without a candidate the wait ends at the state-transition limit;
         * with one its walk clock runs and the sync budget ends it.  TEST172
         * (FR-172-FIRST-VIEW-LIMIT): so does one reason that has held every
         * picture for that limit (first_view_hold). */
        if(!p->s.walk_started_ns&&now>=p->transition_ns&&now-p->transition_ns>=TRANSITION)
            finish(p,now,NG2_REASON_SCREEN);
        else if(FIRST_VIEW_LIMIT_RULES&&p->first_view_hold172&&now>=p->first_view_hold_ns172
            &&now-p->first_view_hold_ns172>=TRANSITION)
            finish(p,now,NG2_REASON_SCREEN);
        return 0;
    }
    if(p->s.phase!=NG2_PHASE_FLOOR)p->pause_wait_ns177=0; /* a later restart of this level waits anew */
    if(p->s.phase==NG2_PHASE_FLOOR&&(p->scene.gold_state==NG2_GOLD_CLEAR||p->crack_leave164)){
        uint64_t latest;
        /* TEST164: a cracked level is left whatever its gold or passages,
         * gold that no cell explains included. */
        if(p->passage_unlocalized_gold&&!p->crack_leave164){finish(p,now,NG2_REASON_NO_PATH);return 0;}
        if(p->scene.goods!=NG2_GOODS_UNKNOWN){finish(p,now,NG2_REASON_PARTIAL_GOODS);return 0;}
        if(!p->crack_leave164&&!clear_gold_floor(&p->scene)){finish(p,now,NG2_REASON_SCREEN);return 0;}
        if(p->s.restarts>=restart_budget(p)){mint_clear_handoff(p,now);finish(p,now,NG2_REASON_LIMIT);return 0;}
        if(!pause_ui_ready(p,now))return 0;
        if(!p->pause_wait_ns177)p->pause_wait_ns177=now;
        latest=p->pause_wait_ns177+12*SECOND;
        if(initial_recoverable(p))latest=minimum(latest,sync_deadline(p)-SECOND); /* the level's own limit */
        if(pause_waits(p,now,latest))return 0;
        /* restart_intent is the authority of "no candidate here", which a
         * later gold wall or passage withdraws; a crack's is not. */
        memcpy(p->restart_fingerprint,p->scene.fingerprint,48);p->restart_baseline_valid=1;
        p->restart_intent=!p->crack_leave164;
        return reserve(p,now,NG2_ACTION_PAUSE,0,0,out);
    }
    if(p->passage_wait_kind){
        if(now>=p->passage_wait_horizon){finish(p,now,NG2_REASON_BEAT);return 0;}
        if(!p->passage_wait_deadline&&ng2_beat_model_valid(&p->model))
            p->passage_wait_deadline=minimum(now+2*p->model.period_ns,p->passage_wait_horizon);
        if(p->passage_wait_deadline&&now>=p->passage_wait_deadline){
            if(p->passage_wait_kind==PASSAGE_WAIT_GOAL||p->passage_wait_kind==PASSAGE_WAIT_BLOCKED)
                passage_next_candidate(p,&p->scene,now,0);
            else finish(p,now,NG2_REASON_NO_PATH);
        }
        return 0;
    }
    if(!p->s.walk_started_ns){
        if(p->scene.gold_state==NG2_GOLD_CANDIDATE||p->scene.gold_state==NG2_GOLD_EDGE_DOWN)
            start_floor(p,&p->scene,p->s.last_capture_id,now);
        else if(now-p->transition_ns>=TRANSITION)finish(p,now,NG2_REASON_SCREEN);
        return 0;
    }
    if(p->replan_pending&&(!ng2_beat_model_valid(&p->model)||now>p->initial_ticket.deadline_ns)){
        int reason=now>p->initial_ticket.deadline_ns?NG2_REASON_LATE:NG2_REASON_BEAT;
        if(initial_recover(p,reason==NG2_REASON_LATE?NG2_RECOVERY_UNSENT_DEADLINE:NG2_RECOVERY_MODEL_STALE,
            NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id))return 0;
        p->replan_pending=0;finish(p,now,reason);return 0;
    }
    if(p->continuous_pending&&(!ng2_beat_model_valid(&p->model)||now>p->continuous_ticket.deadline_ns
        ||now>continuous_horizon(p))){
        int reason=now>p->continuous_ticket.deadline_ns?NG2_REASON_LATE:NG2_REASON_BEAT;
        /* TEST162: the waiting re-issue's own window passed: the same miss
         * as a reserved step's (unsent_replan162). */
        if(reason==NG2_REASON_LATE&&unsent_withdraw162(p,now,reason,1))return 0;
        p->continuous_pending=0;finish(p,now,reason);return 0;
    }
    if(p->continuous_pending&&p->passage_source.refreshed&&!passage_source_proof(p,&p->scene,now)){
        p->continuous_pending=0;finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(p->passage_release_proof_id&&p->model_capture_id<p->passage_release_proof_id)return 0;
    if(!ng2_beat_model_valid(&p->model)){
        if(p->recovery.mode==NG2_RECOVERY_POST_MOVE){prepare_recovery_slot(p,now);return 0;}
        if(now-p->sync_ns>=12*SECOND)finish(p,now,NG2_REASON_BEAT);
        return 0;
    }
    if(now<p->model.last_ns||now-p->model.last_ns>FRESH){
        if(initial_recover(p,NG2_RECOVERY_MODEL_STALE,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id))return 0;
        if(p->recovery.mode==NG2_RECOVERY_POST_MOVE){prepare_recovery_slot(p,now);return 0;}
        finish(p,now,NG2_REASON_BEAT);return 0;
    }
    if(!prepare_recovery_slot(p,now))return 0;
    if(p->gate_refresh_state
        &&(p->gate_refresh_state==NG2_GATE_REFRESH_OBSERVE||!p->gate_refresh_proof_id
            ||p->gate_refresh_proof_id!=p->s.last_capture_id
            ||p->model_capture_id<p->gate_refresh_proof_id))return 0;
    if(p->stationary_wait_active&&!stationary_wait_proof(p,&p->scene,now)){
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(p->route120.active&&!route120_proof(p,now)){
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(p->s.inputs>=16){finish(p,now,NG2_REASON_LIMIT);return 0;}
    if(p->scene.gold_state==NG2_GOLD_EDGE_DOWN
        &&(p->edge_sent||level_inputs(p)||level_moves(p)||p->s.lead_confirmed||!edge_floor(&p->scene))){
        finish(p,now,NG2_REASON_NO_PATH);return 0;
    }
    /* Refit is not authority to choose another route. Re-prove the original
     * stationary entrance immediately before publishing its sole new ticket. */
    if((p->stationary_gate_retry_waiting==NG2_GATE_RETRY_REFIT&&!stationary_gate_proof(p,&p->scene,now))
        ||(p->stationary_gate_retry_waiting==NG2_GATE_RETRY_ISSUED&&!stationary_gate_scene(p,&p->scene))){
        finish(p,now,NG2_REASON_SCREEN);return 0;
    }
    if(!choose_step(p,&p->scene,&choice)){
        finish(p,now,choice.reason==2?NG2_REASON_PARTIAL_GOODS:NG2_REASON_NO_PATH);return 0;}
    if(p->have_anchor&&!p->s.lead_confirmed&&(!same_gold(&p->retune_anchor,&p->scene)||choice.direction!=p->retune_direction
        ||!safe_step(p,&p->scene,choice.direction))){finish(p,now,NG2_REASON_MOVEMENT);return 0;}
    if(p->recovery.mode==NG2_RECOVERY_POST_MOVE){
        p->s.next_target_ns=p->recovery_slot_target;
    }else if(p->replan_pending){
        uint64_t aligned;
        if(level_inputs(p)||level_moves(p)||p->s.lead_confirmed||choice.direction!=p->initial_ticket.direction
            ||!safe_step(p,&p->scene,choice.direction)||now>p->initial_ticket.deadline_ns
            ||!corrected(p,p->initial_ticket.target_ns,p->initial_period,&aligned)){
            p->replan_pending=0;finish(p,now,NG2_REASON_SCREEN);return 0;
        }
        p->s.next_target_ns=p->initial_ticket.target_ns;
    }else if(p->continuous_pending){
        uint64_t aligned;
        int valid_choice=p->continuous_pending==NG2_CONTINUOUS_FRESH?
            same_step(&choice,&p->continuous_pending_choice):
            same_continuous_action(&choice,&p->command_choice)&&safe_step(p,&p->scene,choice.direction);
        if(!valid_choice
            ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned)){
            p->continuous_pending=0;finish(p,now,NG2_REASON_SCREEN);return 0;
        }
        p->s.next_target_ns=p->continuous_ticket.target_ns;
    }else if(p->s.lead_confirmed){
        if(!p->s.next_target_ns||now>p->next_deadline||next_slot_expired(p,now)){finish(p,now,NG2_REASON_LATE);return 0;}
        p->next_update_deadline=0;
        if(p->s.moves>0&&p->next_nominal&&p->next_period){
            uint64_t not_before;
            if(p->s.next_target_ns<p->s.lead_ns){finish(p,now,NG2_REASON_LATE);return 0;}
            not_before=p->s.next_target_ns-p->s.lead_ns;
            /* Only this unreserved ordinal waits for a recent acquisition.
             * Issued SAME/FRESH tickets above retain their original bounds. */
            if(now<not_before&&not_before-now>CONTINUOUS_PUBLICATION)return 0;
            if(p->s.last_capture_start_ns<not_before&&not_before-p->s.last_capture_start_ns>CONTINUOUS_SOURCE)return 0;
        }
    }else if(!level_inputs(p)&&!level_moves(p)&&!p->initial_ticket_valid){
        uint64_t horizon,tail=p->s.lead_ns+50000000;
        if(!p->initial_slot_target){
            uint64_t next;
            p->s.next_target_ns=ng2_next_target(&p->model,now,p->s.lead_ns+INITIAL_PREPARATION);
            if(!p->s.next_target_ns){finish(p,now,NG2_REASON_BEAT);return 0;}
            if(p->s.next_target_ns>=NS_LIMIT-p->model.period_ns){finish(p,now,NG2_REASON_SESSION);return 0;}
            next=p->s.next_target_ns+p->model.period_ns;
            if(next<p->s.lead_ns||next-p->s.lead_ns>=NS_LIMIT-10000000){finish(p,now,NG2_REASON_SESSION);return 0;}
            horizon=minimum(p->s.last_capture_start_ns+FRESH,p->model.last_ns+FRESH);
            horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);
            horizon=minimum(horizon,session_bound(p));
            if(horizon<tail||p->s.next_target_ns-p->s.lead_ns>horizon-tail){finish(p,now,NG2_REASON_STALE);return 0;}
            p->initial_slot_target=p->s.next_target_ns;
            p->initial_slot_not_before=p->initial_slot_target-p->s.lead_ns;
            p->initial_slot_period=p->model.period_ns;
            p->initial_slot_deadline=minimum(p->initial_slot_not_before+10000000,horizon-tail);
            p->initial_slot_motion_deadline=minimum(next-p->s.lead_ns+10000000,horizon);
            p->initial_slot_visual_deadline=horizon;
        }
        p->s.next_target_ns=p->initial_slot_target;
        if(now>p->initial_slot_not_before-INITIAL_PREPARATION){finish(p,now,NG2_REASON_LATE);return 0;}
        if(p->initial_slot_not_before-now>INITIAL_PUBLICATION)return 0;
    }else p->s.next_target_ns=ng2_next_target(&p->model,now,p->s.lead_ns);
    if(!p->s.next_target_ns){finish(p,now,NG2_REASON_BEAT);return 0;}
    if(idle_band_hold163(p))return 0;  /* TEST163: the next frame decides. */
    p->s.phase=NG2_PHASE_WALK;
    p->command_choice=choice;
    return reserve(p,now,NG2_ACTION_MOVE,choice.direction,p->s.next_target_ns,out);
}
static int impl_begin(NG2Controller *p,uint64_t id,uint64_t now,int32_t front,int32_t locked,int32_t owner){
    int reason;NG2ControllerEvent *e;uint64_t tail,horizon,aligned;
    if(!p||!valid_time(now)||p->s.terminal||p->s.input_state!=1||id!=p->command.id)return 0;
    if(campaign_expired(p,now)){not_sent(p,now,NG2_REASON_SESSION);terminal(p,now,NG2_REASON_SESSION);return 0;}
    if(irregular_active(p))return irregular_begin(p,id,now,front,locked,owner);
    if(p->command.kind==NG2_ACTION_DEATH_CONTINUE)return 0;
    if(p->irregular.enabled&&p->irregular_death_wait)return 0;
    revoke_clear_handoff(p,NULL,now);
    if(p->cycle_enabled&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART
        &&p->command.kind==NG2_ACTION_RESTART&&!p->cycle.intent_ns)return 0;
    reason=guards(front,locked,owner);
    if(!reason)reason=initial_restart_begin_reason(p,now);
    if(!reason&&p->restart_yield.s.pending){
        NG2RestartYield *y=&p->restart_yield;
        if(p->command.kind!=NG2_ACTION_PAUSE)reason=NG2_REASON_SCREEN;
        else if(y->pause==id&&(!restart_yield_basis(p,now)||!y->s.permitted
            ||p->command.source_capture_id!=y->permit_capture||p->command.source_start_ns!=y->permit_start
            ||p->s.last_capture_id!=y->permit_capture||p->s.last_capture_start_ns!=y->permit_start
            ||p->last_observed_prefix!=y->s.restart_command_id||p->cycle.pending||(y->required&~y->done)
            ||!restart_yield_ui_source(p,p->s.last_capture_id,p->s.last_capture_start_ns,now,0)))reason=NG2_REASON_SCREEN;
    }
    if(!reason&&p->cycle_enabled&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART
        &&p->command.kind==NG2_ACTION_RESTART
        &&(p->cycle_storage_error||!p->cycle.durable_ns||p->cycle.restart_command_id!=id
            ||p->scene.state!=NG2_PAUSE||!p->scene.restart_label
            ||p->last_observed_prefix!=p->s.last_completed_id||!fresh(p,now)))reason=NG2_REASON_SCREEN;
    if(!reason&&p->cycle_enabled&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART
        &&p->command.kind==NG2_ACTION_RESTART&&p->s.walk_started_ns
        &&now-p->s.walk_started_ns>=45*SECOND)reason=NG2_REASON_LIMIT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->cycle_partial_credit
        &&(p->s.last_completed_id!=p->cycle_credit_prefix||now>p->cycle.continuation_deadline_ns
            ||!(cycle_partial_relation(p,&p->scene)
                ||(TEST154_RULES&&cycle_doorway_relation(p,&p->scene)))))reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->cycle_full_framing){
        /* TEST149 (FR-149-STILL-VIEW): the send uses the observation's
         * still view; a refusal here stops the run. */
        NG2Motion still={0};
        if(p->cycle_full_framing!=3||p->s.last_completed_id!=p->cycle.prefix
            ||now>p->cycle.continuation_deadline_ns||cycle_full_static_view(p,&p->scene,&still,1)
            ||!same_choice(&p->command_choice,&p->cycle_full_choice))reason=NG2_REASON_SCREEN;
        if(p->cycle_current_active&&(!cycle_current_identity(p)||p->cycle_current_proofs!=2
            ||p->model_capture_id<p->cycle_current_proof_id))reason=NG2_REASON_SCREEN;
    }
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->upper.active){
        NG2Motion still={0};
        if(p->upper.stage!=3||p->upper.inputs>=p->upper.steps||p->command.id!=p->upper.issued
            ||p->command.direction!=upper_direction(p)||now>p->upper.parent
            ||!upper_budget(p,now,p->command.target_ns)||upper_begin_static(p,&p->scene,&still))reason=NG2_REASON_SCREEN;
    }
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->entry.active){
        NG2Motion still={0};
        if(p->entry.stage!=3||p->entry.inputs>=2||p->command.id!=p->entry.issued
            ||p->command.direction!=NG2_UP||now>p->entry.parent||entry_static(p,&p->scene,&still))reason=NG2_REASON_SCREEN;
    }
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->lower.active){
        NG2Motion still={0};
        if(p->lower.stage!=3||p->lower.inputs>=p->lower.steps||p->command.id!=p->lower.issued
            ||p->command.direction!=NG2_DOWN||now>p->lower.parent||lower_static(p,&p->scene,&still))reason=NG2_REASON_SCREEN;
    }
    if(!reason&&p->command.kind==NG2_ACTION_PAUSE&&!pause_ui_ready(p,now))reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->passage_release_proof_id
        &&p->model_capture_id<p->passage_release_proof_id)reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->passage_active&&!p->cycle_full_framing&&!p->entry.active&&!p->lower.active&&!p->upper.active){
        NG2Decision latest;
        if(p->initial_view_pending||p->initial_candidate_waiting
            ||p->passage_wait_kind||!choose_step(p,&p->scene,&latest)
            ||!same_step(&latest,&p->command_choice)||!safe_step(p,&p->scene,p->command.direction))
            reason=NG2_REASON_SCREEN;
    }
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->passage_source.refreshed
        &&now<=p->command.deadline_ns /* TEST153: past it the late recovery or LATE decides */
        &&!passage_source_proof(p,&p->scene,now))reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->refined_data124.stage
        &&!refined_data_ready124(p,now,1))reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->command_choice.reason==9
        &&(p->edge_sent||level_inputs(p)||level_moves(p)||p->s.lead_confirmed
           ||!p->edge_validated_capture_id||p->edge_validated_capture_id!=p->s.last_capture_id))
        reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->stationary_gate_retry_waiting==NG2_GATE_RETRY_ISSUED
        &&(!p->stationary_gate_retry_proof_id||p->stationary_gate_retry_proof_id!=p->s.last_capture_id))
        reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->gate_refresh_state==NG2_GATE_REFRESH_ISSUED
        &&(!p->gate_refresh_proof_id||p->gate_refresh_proof_id!=p->s.last_capture_id))reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->observation_refresh_active
        &&p->model_capture_id<p->gate_refresh_proof_id)reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->stationary_wait_active
        &&now>=stationary_wait_limit(p))reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->stationary_wait_active
        &&(!stationary_wait_proof(p,&p->scene,now)||p->model_capture_id<p->gate_refresh_proof_id))
        reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->route120.active
        &&(!p->route120.issued||!route120_proof(p,now)))reason=NG2_REASON_SCREEN;
    if(!reason&&recover_unsent_continuous(p,now))return 0;
    if(!reason&&p->command_sync_deadline&&now>=p->command_sync_deadline){
        p->last_now=maximum(p->last_now,now);
        recovery_record(p,NG2_RECOVERY_SYNC_BUDGET,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
        finish(p,now,NG2_REASON_BEAT);return 0;
    }
    if(!reason&&initial_recoverable(p)&&now>=sync_deadline(p)){
        p->last_now=maximum(p->last_now,now);
        recovery_record(p,NG2_RECOVERY_SYNC_BUDGET,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);
        finish(p,now,NG2_REASON_BEAT);return 0;
    }
    if(!reason&&now>p->command.deadline_ns&&initial_recoverable(p)){
        p->last_now=maximum(p->last_now,now);
        initial_recover(p,NG2_RECOVERY_UNSENT_DEADLINE,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);return 0;
    }
    tail=p->command.kind==NG2_ACTION_MOVE?p->s.lead_ns+50000000:50000000;
    horizon=minimum(p->command.source_start_ns+FRESH,session_bound(p));
    if(p->command.kind==NG2_ACTION_MOVE){horizon=minimum(horizon,p->command.phase_sample_ns+FRESH);
        horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);}
    if(p->command.kind==NG2_ACTION_MOVE&&p->opened_entry_parent)horizon=minimum(horizon,p->opened_entry_parent);
    if(p->command.kind==NG2_ACTION_MOVE&&p->cycle_full_framing)horizon=minimum(horizon,p->cycle.continuation_deadline_ns);
    if(p->command.kind==NG2_ACTION_MOVE&&p->entry.active)horizon=minimum(horizon,p->entry.parent);
    if(p->command.kind==NG2_ACTION_MOVE&&p->lower.active)horizon=minimum(horizon,p->lower.parent);
    if(p->command.kind==NG2_ACTION_MOVE&&p->upper.active)horizon=minimum(horizon,p->upper.parent);
    if(!reason&&(horizon<tail||now>horizon-tail||now>=NS_LIMIT-tail))reason=NG2_REASON_STALE;
    if(!reason&&(now<p->command.not_before_ns||now>p->command.deadline_ns))reason=NG2_REASON_LATE;
    if(!reason&&(now<p->command.source_start_ns||now-p->command.source_start_ns>FRESH))reason=NG2_REASON_STALE;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&((p->s.goods&&p->cycle_full_framing!=3&&!(p->entry.active&&p->entry.stage==3)&&!(p->lower.active&&p->lower.stage==3)&&!(p->upper.active&&p->upper.stage==3))||p->finish_requested))reason=NG2_REASON_GOODS;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&(now<p->command.phase_sample_ns||now-p->command.phase_sample_ns>FRESH
        ||!ng2_beat_model_valid(&p->model)||p->beat_failed))reason=NG2_REASON_BEAT;
    /* A later HUD-only observation can update the model after reissue. The
     * original target is immutable, and must still name the same live beat. */
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->replan_count>0&&level_inputs(p)==0
        &&!corrected(p,p->initial_ticket.target_ns,p->initial_period,&aligned))reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&initial_slot_active(p)
        &&!corrected(p,p->initial_slot_target,p->initial_slot_period,&aligned))reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->continuous_chain_count>0
        &&!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned))reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->command_sync_deadline
        &&!corrected(p,p->command.target_ns,p->command_period,&aligned))reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->continuous_chain_count>0
        &&(continuous_horizon(p)<tail||now>continuous_horizon(p)-tail))reason=NG2_REASON_STALE;
    if(!reason&&now-p->s.started_ns>=180*SECOND)reason=NG2_REASON_SESSION;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&(p->s.inputs>=16||now-p->s.walk_started_ns>=45*SECOND))reason=NG2_REASON_LIMIT;
    if((reason==NG2_REASON_SCREEN||reason==NG2_REASON_LATE)&&p->command.kind==NG2_ACTION_MOVE
        &&route_withdraw162(p,now,reason)){p->last_now=maximum(p->last_now,now);return 0;}
    if(reason){not_sent(p,now,reason);if(reason==NG2_REASON_FOREGROUND||reason==NG2_REASON_LOCKED||reason==NG2_REASON_OWNER_PAUSED)terminal(p,now,reason);
        else {finish(p,now,reason);}
        return 0;}
    if(p->command.kind==NG2_ACTION_MOVE&&p->motion_reference_valid&&!reference_time_valid(p,now,0))
        p->motion_reference_valid=0;
    if(p->command.kind==NG2_ACTION_MOVE&&p->cycle_partial_credit){
        p->cycle_partial_credit=p->cycle_framing_credit=0;p->cycle_consumed_prefix=p->s.last_completed_id;
    }
    if(p->command.kind==NG2_ACTION_MOVE&&p->cycle_full_framing==3){
        p->cycle_full_framing=4;p->cycle_current_active=0;
        memset(&p->transferred_view124,0,sizeof(p->transferred_view124));
    }
    if(p->command.kind==NG2_ACTION_MOVE&&p->entry.active){++p->entry.inputs;p->entry.stage=4;}
    if(p->command.kind==NG2_ACTION_MOVE&&p->lower.active){++p->lower.inputs;p->lower.stage=4;}
    if(p->command.kind==NG2_ACTION_MOVE&&p->upper.active){
        if(!p->upper.inputs)upper_refreeze158(p);
        p->upper.static_proof.valid=0;++p->upper.inputs;p->upper.stage=4;
    }
    p->preparation_epoch=0;
    if(p->command.kind==NG2_ACTION_MOVE){p->passage_release_proof_id=0;
        p->irregular_lead_before=p->s.lead_confirmed;irregular_clear_first(p);}
    if(p->command.kind==NG2_ACTION_MOVE&&p->command_choice.reason==9)p->edge_sent=1;
    if(TEST162_RULES&&p->command.kind==NG2_ACTION_MOVE&&p->passage_active
        &&p->passage_bit>=0&&p->passage_bit<10){
        /* The press toward a mouth that reads DIRT is this level's one use
         * of the floor-beyond rule for that mouth, whatever it does. */
        int mx,my,d=p->passage_bit<5?NG2_UP:NG2_LEFT;
        passage_mouth(p->passage_bit,&mx,&my);
        if(p->command.direction==d&&p->s.x==mx-dx[d]&&p->s.y==my-dy[d]
            &&tile(&p->scene,dx[d],dy[d])==NG2_TILE_DIRT){
            p->mouth_pressed162|=1u<<p->passage_bit;p->mouth_press162=id;
        }
    }
    p->edge_validated_capture_id=0;
    p->stationary_gate_retry_waiting=NG2_GATE_RETRY_NONE;p->stationary_gate_retry_proof_id=0;
    p->gate_refresh_state=NG2_GATE_REFRESH_NONE;p->gate_refresh_proof_id=0;
    clear_route120(p);
    clear_stationary_wait(p);
    p->terrain_refresh_active=0;
    p->observation_refresh_active=0;
    p->passage_source.active=p->passage_source.refreshed=0;
    p->last_now=maximum(p->last_now,now);p->s.input_state=2;e=event(p);e->begin_ns=now;e->outcome=1;
    if(TEST155_STILL_FRAME&&p->command.kind==NG2_ACTION_MOVE)p->step_unsettled155=id;
    p->still_wait155=0;
    if(p->command.kind==NG2_ACTION_MOVE&&p->have_scene&&p->scene.state==NG2_FLOOR
        &&p->s.last_capture_id!=p->command.source_capture_id){
        p->input_scene165=p->scene;p->input_scene_command165=id;
    }
    return 1;
}
static int impl_complete(NG2Controller *p,uint64_t id,uint64_t now,int32_t outcome){
    NG2ControllerEvent *e;
    if(!p||!valid_time(now)||id!=p->command.id||outcome < -1||outcome>1||p->s.terminal)return 0;
    /* Stale IDs AND already-completed states are inert, including clocks. */
    if(!((outcome==0&&(p->s.input_state==1||p->s.input_state==2))
        ||(outcome!=0&&p->s.input_state==2)))return 0;
    e=event(p);
    p->last_now=maximum(p->last_now,now);
    if(outcome==0&&(p->s.input_state==1||p->s.input_state==2)){
        if(p->irregular.enabled&&p->irregular_death_wait&&!irregular_active(p)){
            e->outcome=3;e->end_ns=now;e->reason=NG2_REASON_CAPTURE;
            p->s.input_state=0;p->s.current_command_id=0;clear_slots(p);clear_model(p);
            return 1;
        }
        if(irregular_active(p)){
            e->outcome=3;e->end_ns=now;e->reason=NG2_REASON_CAPTURE;
            p->s.input_state=0;p->s.current_command_id=0;
            irregular_hold(p,now,NG2_IRREGULAR_CONTROL_INVALID);return 1;
        }
        if(p->s.input_state==1&&recover_unsent_continuous(p,now))return 1;
        if(p->s.input_state==1&&initial_recoverable(p)&&now>p->command.deadline_ns){
            initial_recover(p,NG2_RECOVERY_UNSENT_DEADLINE,NG2_RECOVERY_ACTUAL_TICK,now,p->s.last_capture_id);return 1;
        }
        /* TEST162: the app's ticket guard refuses a late send before BEGIN
         * is asked and reports it here.  A shop route's reserved step past
         * its own deadline is withdrawn like the same miss seen by the tick
         * (contract section 4 keeps a report inside the window outside). */
        if(p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE&&now>p->command.deadline_ns
            &&route_withdraw162(p,now,NG2_REASON_CAPTURE))return 1;
        e->outcome=3;e->end_ns=now;e->reason=NG2_REASON_CAPTURE;
        p->s.input_state=0;p->s.current_command_id=0;finish(p,now,NG2_REASON_CAPTURE);return 1;}
    if(p->s.input_state!=2||now<e->begin_ns)return 0;
    e->end_ns=now;
    if(p->command.kind==NG2_ACTION_MOVE)++p->s.inputs;
    if(outcome==-1){e->outcome=4;e->reason=NG2_REASON_UNKNOWN_INPUT;p->s.input_state=4;
        if(irregular_active(p)){p->irregular.stage=NG2_IRREGULAR_HELD;p->irregular.held_reason=NG2_IRREGULAR_UNKNOWN_INPUT;}
        terminal(p,now,NG2_REASON_UNKNOWN_INPUT);return 1;}
    e->outcome=2;p->ack_ns=now;p->transition_ns=now;p->s.last_completed_id=id;p->s.input_state=3;
    if(p->initial_restart.stage==NG2_INITIAL_FLOOR&&p->initial_restart.restart==id
        &&p->command.kind==NG2_ACTION_RESTART)p->initial_restart.ack=now;
    if(p->command.kind==NG2_ACTION_MOVE){p->motion_wait.active=1;p->recovery.ack_ns=now;}
    if(p->command.kind==NG2_ACTION_MOVE&&p->motion_reference_count<MOTION_REFERENCE_CAP){
        NG2ControllerMotionReference *row=&p->motion_references[p->motion_reference_count++];
        memset(row,0,sizeof(*row));row->command_id=id;
        row->authority_capture_id=row->selected_capture_id=p->command.source_capture_id;
        if(p->motion_reference_present){
            row->reference_capture_id=p->motion_reference_ticket.source_capture_id;
            row->reference_start_ns=p->motion_reference_ticket.source_start_ns;
            row->reference_prefix=p->motion_reference_prefix;
        }
        row->reference_eligible=motion_reference_eligible(p,now);
    }
    p->s.paused=0;
    if(irregular_active(p)){
        p->irregular.prefix=id;p->s.phase=NG2_PHASE_FINISH;
        if(p->irregular.stage==NG2_IRREGULAR_HELD){
            irregular_hold(p,now,p->irregular.held_reason);return 1;
        }
        if(p->command.kind==NG2_ACTION_DEATH_CONTINUE)p->irregular.stage=NG2_IRREGULAR_WAIT_MENU;
        else if(p->command.kind==NG2_ACTION_RESTART)p->irregular.stage=NG2_IRREGULAR_WAIT_RESTART;
        return 1;
    }
    if(p->command.kind==NG2_ACTION_RESUME)p->s.phase=NG2_PHASE_FLOOR;
    else if(p->command.kind==NG2_ACTION_PAUSE)p->s.phase=p->finish_requested?NG2_PHASE_FINISH:NG2_PHASE_PAUSE;
    else if(p->command.kind==NG2_ACTION_RESTART)p->s.phase=NG2_PHASE_RESTART;
    return 1;
}
static void impl_cancel(NG2Controller *p,uint64_t now,int32_t reason){
    NG2ControllerEvent *e;
    if(!p||p->s.terminal||!valid_time(now))return;
    p->last_now=maximum(p->last_now,now);
    if(reason<1||reason>NG2_REASON_GEOMETRY)reason=NG2_REASON_CANCELLED;
    if(irregular_active(p)){
        p->irregular.stage=NG2_IRREGULAR_HELD;
        p->irregular.held_reason=p->s.input_state==2?NG2_IRREGULAR_UNKNOWN_INPUT:NG2_IRREGULAR_CONTROL_INVALID;
    }
    irregular_clear_first(p);
    if(p->s.input_state==2){e=event(p);e->outcome=4;e->reason=NG2_REASON_UNKNOWN_INPUT;e->end_ns=now;
        if(p->command.kind==NG2_ACTION_MOVE)++p->s.inputs;
        p->s.input_state=4;terminal(p,now,NG2_REASON_UNKNOWN_INPUT);return;}
    not_sent(p,now,reason);terminal(p,now,reason);
}
void ng2_controller_status(const NG2Controller *p,NG2ControllerStatus *out){if(out){if(p)*out=p->s;else memset(out,0,sizeof(*out));}}
uint64_t ng2_controller_preparation_epoch(const NG2Controller *p,uint64_t id,uint64_t now){
    uint64_t horizon,tail,aligned;
    if(!p||!id||!valid_time(now)||!p->preparation_epoch||p->s.terminal||p->finish_requested
        ||p->s.input_state!=1||p->s.current_command_id!=id||p->command.id!=id
        ||p->command.kind!=NG2_ACTION_MOVE||p->s.phase!=NG2_PHASE_WALK
        ||!p->s.lead_confirmed||p->s.moves<=0||p->s.goods||!p->have_scene
        ||p->scene.state!=NG2_FLOOR||p->replan_pending||p->continuous_pending
        ||!p->continuous_ticket_valid||p->s.inputs>=16
        ||p->last_observed_prefix!=p->s.last_completed_id)return 0;
    /* Direction/coordinates may change under FRESH. These frozen fields
     * identify the logical beat; optional motion-reference eligibility does
     * not supply or revoke preparation ownership. */
    if(p->command.ordinal!=p->continuous_ticket.ordinal
        ||p->command.target_ns!=p->continuous_ticket.target_ns
        ||p->command.not_before_ns!=p->continuous_ticket.not_before_ns
        ||p->command.deadline_ns!=p->continuous_ticket.deadline_ns
        ||p->command_period!=p->continuous_period)return 0;
    if(now<p->last_now||now<p->s.started_ns||now<p->s.walk_started_ns
        ||now<p->s.last_capture_end_ns||now<p->command.source_start_ns||now<p->command.phase_sample_ns
        ||now<p->continuous_ticket.source_start_ns||now<p->continuous_ticket.phase_sample_ns
        ||now<p->model.last_ns||now>p->command.deadline_ns||now>p->continuous_motion_deadline
        ||(p->command_sync_deadline&&now>=p->command_sync_deadline)
        ||p->command.not_before_ns>p->command.deadline_ns
        ||!ng2_beat_model_valid(&p->model)||p->beat_failed
        ||now-p->model.last_ns>FRESH
        ||!corrected(p,p->continuous_ticket.target_ns,p->continuous_period,&aligned))return 0;
    horizon=minimum(p->command.source_start_ns+FRESH,p->command.phase_sample_ns+FRESH);
    horizon=minimum(horizon,continuous_horizon(p));tail=p->s.lead_ns+50000000;
    if(horizon<tail||now>horizon-tail)return 0;
    return p->preparation_epoch;
}
size_t ng2_controller_events(const NG2Controller *p,NG2ControllerEvent *out,size_t capacity){
    size_t n;if(!p||!out)return 0;n=p->event_count<capacity?p->event_count:capacity;memcpy(out,p->events,n*sizeof(*out));return n;
}
size_t ng2_controller_scene_changes(const NG2Controller *p,NG2ControllerSceneChange *out,size_t capacity){
    size_t n;if(!p||!out)return 0;n=p->scene_change_count<capacity?p->scene_change_count:capacity;
    memcpy(out,p->scene_changes,n*sizeof(*out));return n;
}
size_t ng2_controller_scene_details(const NG2Controller *p,NG2ControllerSceneDetail *out,size_t capacity){
    size_t n;if(!p||!out)return 0;n=p->scene_change_count<capacity?p->scene_change_count:capacity;
    memcpy(out,p->scene_details,n*sizeof(*out));return n;
}
void ng2_controller_motion_wait(const NG2Controller *p,NG2ControllerMotionWait *out){
    if(out){if(p)*out=p->motion_wait;else memset(out,0,sizeof(*out));}
}
void ng2_controller_recovery_status(const NG2Controller *p,NG2ControllerRecoveryStatus *out){
    if(out){if(p)*out=p->recovery;else memset(out,0,sizeof(*out));}
}
size_t ng2_controller_recovery_samples(const NG2Controller *p,size_t index,NG2BeatSample *out,size_t capacity){
    size_t n;
    if(!p||!out||index>=2||index>=p->recovery.record_count)return 0;
    n=(size_t)p->recovery.records[index].sample_count;if(n>capacity)n=capacity;
    memcpy(out,p->recovery_samples[index],n*sizeof(*out));return n;
}
size_t ng2_controller_motion_references(const NG2Controller *p,NG2ControllerMotionReference *out,size_t capacity){
    size_t n;if(!p||!out)return 0;n=p->motion_reference_count<capacity?p->motion_reference_count:capacity;
    memcpy(out,p->motion_references,n*sizeof(*out));return n;
}
const char *ng2_reason_name(int32_t reason){
    static const char *const names[]={"none","goods","cancelled","foreground","locked","owner_paused","capture",
        "stale","beat","late","movement","unknown_input","no_path","partial_goods",
        "limit","session","restart","screen","generation","heartbeat","geometry","crack"};
    return reason>=0&&reason<=NG2_REASON_CRACK?names[reason]:"unknown";
}
/* TEST142 replay trace: public entries. Each runs the unchanged body first and
 * then records the outermost call; nested public calls are not recorded. */
static NG2Controller *trace_created(NG2Controller *p,int kind,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;
    if(!p)return NULL;
    trace_enter(p,&g,0);c=trace_leave(&g,kind,1);
    if(c)c->a[0]=now;
    return p;
}
NG2Controller *ng2_controller_create(uint64_t now){
    return trace_created(impl_create(now),NG2_TRACE_CREATE,now);
}
NG2Controller *ng2_controller_create_cycle(uint64_t now){
    return trace_created(impl_create_cycle(now),NG2_TRACE_CREATE_CYCLE,now);
}
int ng2_controller_enable_irregular(NG2Controller *p){
    NG2TraceGate g;int r;
    trace_enter(p,&g,0);r=impl_enable_irregular(p);trace_leave(&g,NG2_TRACE_ENABLE_IRREGULAR,r);
    return r;
}
void ng2_controller_observe_irregular_at(NG2Controller *p,const NG2Scene *scene,
    const NG2IrregularObservation *observation,uint64_t id,uint64_t start,uint64_t end,
    uint64_t prefix,int32_t stable,uint64_t commit){
    NG2TraceGate g;NG2TraceCall *c;
    trace_enter(p,&g,1);
    impl_observe_irregular_at(p,scene,observation,id,start,end,prefix,stable,commit);
    c=trace_leave(&g,NG2_TRACE_OBSERVE_IRREGULAR_AT,0);
    if(c){c->a[0]=id;c->a[1]=start;c->a[2]=end;c->a[3]=prefix;c->a[4]=trace_signed(stable);c->a[5]=commit;
        trace_scene(p,c,scene,observation);}
}
int ng2_controller_irregular_ring_settled(NG2Controller *p,uint64_t episode,uint64_t job,
    uint64_t capture,uint64_t prefix,const NG2RingResult *r,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int result;
    trace_enter(p,&g,0);result=impl_irregular_ring_settled(p,episode,job,capture,prefix,r,now);
    c=trace_leave(&g,NG2_TRACE_IRREGULAR_RING_SETTLED,result);
    if(c){c->a[0]=episode;c->a[1]=job;c->a[2]=capture;c->a[3]=prefix;c->a[4]=now;trace_blob(p,c,r,sizeof(*r));}
    return result;
}
int ng2_controller_irregular_durable(NG2Controller *p,uint64_t episode,uint64_t capture,
                                     uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_irregular_durable(p,episode,capture,prefix,now);
    c=trace_leave(&g,NG2_TRACE_IRREGULAR_DURABLE,r);
    if(c){c->a[0]=episode;c->a[1]=capture;c->a[2]=prefix;c->a[3]=now;}
    return r;
}
int ng2_controller_irregular_intent_commit(NG2Controller *p,uint64_t episode,uint64_t command,
    uint64_t source,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_irregular_intent_commit(p,episode,command,source,prefix,now);
    c=trace_leave(&g,NG2_TRACE_IRREGULAR_INTENT_COMMIT,r);
    if(c){c->a[0]=episode;c->a[1]=command;c->a[2]=source;c->a[3]=prefix;c->a[4]=now;}
    return r;
}
int ng2_controller_irregular_outcome_commit(NG2Controller *p,uint64_t episode,int32_t kind,
    uint64_t command,uint64_t capture,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_irregular_outcome_commit(p,episode,kind,command,capture,prefix,now);
    c=trace_leave(&g,NG2_TRACE_IRREGULAR_OUTCOME_COMMIT,r);
    if(c){c->a[0]=episode;c->a[1]=trace_signed(kind);c->a[2]=command;c->a[3]=capture;c->a[4]=prefix;c->a[5]=now;}
    return r;
}
int ng2_controller_irregular_storage_failed(NG2Controller *p,uint64_t episode,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_irregular_storage_failed(p,episode,now);
    c=trace_leave(&g,NG2_TRACE_IRREGULAR_STORAGE_FAILED,r);
    if(c){c->a[0]=episode;c->a[1]=now;}
    return r;
}
int ng2_controller_enable_restart_yield(NG2Controller *p){
    NG2TraceGate g;int r;
    trace_enter(p,&g,0);r=impl_enable_restart_yield(p);trace_leave(&g,NG2_TRACE_ENABLE_RESTART_YIELD,r);
    return r;
}
int ng2_controller_restart_yield_goods(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,1);r=impl_restart_yield_goods(p,scene,id,start,end,prefix,now);
    c=trace_leave(&g,NG2_TRACE_RESTART_YIELD_GOODS,r);
    if(c){c->a[0]=id;c->a[1]=start;c->a[2]=end;c->a[3]=prefix;c->a[4]=now;trace_scene(p,c,scene,NULL);}
    return r;
}
int ng2_controller_restart_yield_permit(NG2Controller *p,uint64_t capture,uint64_t start,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_restart_yield_permit(p,capture,start,prefix,now);
    c=trace_leave(&g,NG2_TRACE_RESTART_YIELD_PERMIT,r);
    if(c){c->a[0]=capture;c->a[1]=start;c->a[2]=prefix;c->a[3]=now;}
    return r;
}
int ng2_controller_enable_continuous(NG2Controller *p,int32_t successor,uint64_t deadline){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_enable_continuous(p,successor,deadline);
    c=trace_leave(&g,NG2_TRACE_ENABLE_CONTINUOUS,r);
    if(c){c->a[0]=trace_signed(successor);c->a[1]=deadline;}
    return r;
}
int ng2_controller_enable_initial_restart(NG2Controller *p){
    NG2TraceGate g;int r;
    trace_enter(p,&g,0);r=impl_enable_initial_restart(p);trace_leave(&g,NG2_TRACE_ENABLE_INITIAL_RESTART,r);
    return r;
}
int ng2_controller_continuous_finish(NG2Controller *p,uint64_t capture,uint64_t start,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_continuous_finish(p,capture,start,prefix,now);
    c=trace_leave(&g,NG2_TRACE_CONTINUOUS_FINISH,r);
    if(c){c->a[0]=capture;c->a[1]=start;c->a[2]=prefix;c->a[3]=now;}
    return r;
}
/* TEST164 (FR-163-CRACK-STOP, the user 2026-12-23): the level is left the way
 * a level with no candidate is left (tick, NG2_PHASE_FLOOR: PAUSE, RESTART,
 * the changed floor), with the same waits and bounds.  A step that was only
 * reserved is retired; the walk's plan, waits and beat model go with it.
 * The walk bound (45 s) and the session bound go on as over every restart. */
static void crack_leave(NG2Controller *p,uint64_t now){
    not_sent(p,now,NG2_REASON_CRACK);
    drop_step_waits(p);clear_slots(p);clear_model(p);
    p->proof_deadline=p->proof_capture_id=p->command_sync_deadline=0;
    p->proof_reacquire=p->visual_phase_failed=p->stationary_gate_recovery_pending=0;
    p->recovery.mode=NG2_RECOVERY_NORMAL;p->have_anchor=0;p->motion_wait.active=0;
    p->opened_entry_parent=p->opened_entry_recovery_ns=0;p->idle_band_held163=0;
    p->passage_active=0;p->passage_bit=-1;p->passage_wait_kind=0;p->passage_wait_deadline=0;
    p->passage_pending=0;p->passage_initial_reanchor=0;
    p->passage_unlocalized_gold=p->initial_candidate_unlocalized=0;
    p->initial_view_pending=p->initial_candidate_waiting=p->initial_scene_reacquiring=0;
    p->first_view_hold172=0;p->first_view_hold_ns172=0;p->first_view_sure177=0;p->pause_wait_ns177=0;
    p->restart_intent=p->restart_baseline_valid=p->restart_pending=0;
    memset(&p->command,0,sizeof(p->command));p->s.current_command_id=0;
    p->crack_leave164=1;p->s.phase=NG2_PHASE_FLOOR;
}
/* TEST163 (FR-163-CRACK-STOP): see NG2Controller.h.  The report is about the
 * accepted scene only; a frame the controller did not take (a discarded or
 * unstable one) is not that scene, and the next accepted frame is reported
 * again by the caller. */
static int impl_crack_at(NG2Controller *p,uint64_t capture,uint64_t prefix,int kind,int x,int y,int score,uint64_t now){
    int t;NG2ControllerCrack *taken;
    if(!p||p->s.terminal||p->finish_requested||p->crack_leave164||p->crack_count164>=(TEST164_RULES?CRACK_CAP:1)
        ||(kind!=NG2_CRACK_DIRT&&kind!=NG2_CRACK_BRICK)
        ||x<-11||x>11||y<-5||y>4||(!x&&!y)||score<0||score>1000
        ||!p->have_scene||!capture||capture!=p->s.last_capture_id
        ||prefix!=p->last_observed_prefix||prefix!=p->s.last_completed_id
        ||p->scene.state!=NG2_FLOOR||p->scene.goods!=NG2_GOODS_UNKNOWN
        ||!valid_time(now)||now<p->s.last_capture_end_ns||now<p->last_now)return 0;
    /* The floor a run starts on is left by the designated first restart. */
    if(initial_restart_active(p))return 0;
    t=tile(&p->scene,x,y);
    if(t!=NG2_TILE_DIRT&&t!=NG2_TILE_STONE)return 0;
    if(p->s.phase!=NG2_PHASE_SEARCH&&p->s.phase!=NG2_PHASE_FLOOR
        &&p->s.phase!=NG2_PHASE_SYNC&&p->s.phase!=NG2_PHASE_WALK)return 0;
    /* Only a step that was reserved and never sent is retired by the stop.
     * An input that has begun is resolved first: the cell is reported for
     * the frame it was read on, and the next frames report again. */
    if(p->s.input_state>1||(p->s.input_state==1&&p->command.kind!=NG2_ACTION_MOVE))return 0;
    if(p->s.goods||cycle_holding(p)||p->cycle.pending||p->cycle.candidate_latched
        ||p->upper.active||p->lower.active||p->entry.active||p->cycle_entered.active
        ||p->cycle_full_framing||p->cycle_framing_credit||p->cycle_partial_credit||p->cycle_full_data_active
        ||p->restart_yield.s.pending||irregular_active(p)||(p->irregular.enabled&&p->irregular_death_wait))return 0;
    /* The restart budget of the run is spent: the level is played on. */
    if(TEST164_RULES&&p->s.restarts>=restart_budget(p))return 0;
    taken=&p->crack164[p->crack_count164++];memset(taken,0,sizeof(*taken));
    taken->abi_version=1;taken->struct_size=sizeof(*taken);
    taken->valid=1;taken->kind=kind;taken->x=x;taken->y=y;taken->score=score;
    taken->phase=p->s.phase;taken->capture_id=capture;taken->prefix=prefix;taken->at_ns=now;
    if(TEST164_RULES)crack_leave(p,now);else finish(p,now,NG2_REASON_CRACK);
    return 1;
}
int ng2_controller_crack_at(NG2Controller *p,uint64_t capture,uint64_t prefix,
    int32_t kind,int32_t x,int32_t y,int32_t score,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_crack_at(p,capture,prefix,kind,x,y,score,now);
    c=trace_leave(&g,NG2_TRACE_CRACK_AT,r);
    if(c){c->a[0]=capture;c->a[1]=prefix;c->a[2]=(uint64_t)(int64_t)kind;c->a[3]=(uint64_t)(int64_t)x;
        c->a[4]=(uint64_t)(int64_t)y;c->a[5]=(uint64_t)(int64_t)score;c->a[6]=now;}
    return r;
}
void ng2_controller_crack(const NG2Controller *p,NG2ControllerCrack *out){
    if(!out)return;
    memset(out,0,sizeof(*out));out->abi_version=1;out->struct_size=sizeof(*out);
    if(p&&p->crack_count164)*out=p->crack164[p->crack_count164-1];
}
int ng2_controller_crack_record(const NG2Controller *p,int32_t index,NG2ControllerCrack *out){
    if(!p||!out||index<0||index>=p->crack_count164)return 0;
    *out=p->crack164[index];return 1;
}
int ng2_controller_cycle_worker_begin(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_cycle_worker_begin(p,job,capture,prefix,now);
    c=trace_leave(&g,NG2_TRACE_CYCLE_WORKER_BEGIN,r);
    if(c){c->a[0]=job;c->a[1]=capture;c->a[2]=prefix;c->a[3]=now;}
    return r;
}
int ng2_controller_cycle_assess(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,
    uint64_t now,const NG2RingResult *result){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_cycle_assess(p,job,capture,prefix,now,result);
    c=trace_leave(&g,NG2_TRACE_CYCLE_ASSESS,r);
    if(c){c->a[0]=job;c->a[1]=capture;c->a[2]=prefix;c->a[3]=now;trace_blob(p,c,result,sizeof(*result));}
    return r;
}
int ng2_controller_cycle_durable(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_cycle_durable(p,job,capture,prefix,now);
    c=trace_leave(&g,NG2_TRACE_CYCLE_DURABLE,r);
    if(c){c->a[0]=job;c->a[1]=capture;c->a[2]=prefix;c->a[3]=now;}
    return r;
}
int ng2_controller_cycle_intent_commit(NG2Controller *p,uint64_t job,uint64_t command,
    uint64_t source,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_cycle_intent_commit(p,job,command,source,prefix,now);
    c=trace_leave(&g,NG2_TRACE_CYCLE_INTENT_COMMIT,r);
    if(c){c->a[0]=job;c->a[1]=command;c->a[2]=source;c->a[3]=prefix;c->a[4]=now;}
    return r;
}
int ng2_controller_cycle_outcome_commit(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_cycle_outcome_commit(p,job,capture,prefix,now);
    c=trace_leave(&g,NG2_TRACE_CYCLE_OUTCOME_COMMIT,r);
    if(c){c->a[0]=job;c->a[1]=capture;c->a[2]=prefix;c->a[3]=now;}
    return r;
}
int ng2_controller_cycle_fail(NG2Controller *p,uint64_t job,uint64_t now,int32_t reason){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_cycle_fail(p,job,now,reason);
    c=trace_leave(&g,NG2_TRACE_CYCLE_FAIL,r);
    if(c){c->a[0]=job;c->a[1]=now;c->a[2]=trace_signed(reason);}
    return r;
}
int ng2_controller_cycle_storage_failed(NG2Controller *p,uint64_t job,uint64_t now){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_cycle_storage_failed(p,job,now);
    c=trace_leave(&g,NG2_TRACE_CYCLE_STORAGE_FAILED,r);
    if(c){c->a[0]=job;c->a[1]=now;}
    return r;
}
int ng2_controller_observe_at(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,int32_t stable,uint64_t commit){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,1);r=impl_observe_at(p,scene,id,start,end,prefix,stable,commit);
    if(p)p->observing162=NULL;
    c=trace_leave(&g,NG2_TRACE_OBSERVE_AT,r);
    if(c){c->a[0]=id;c->a[1]=start;c->a[2]=end;c->a[3]=prefix;c->a[4]=trace_signed(stable);c->a[5]=commit;
        trace_scene(p,c,scene,NULL);}
    return r;
}
int ng2_controller_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,int32_t stable){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,1);r=impl_observe(p,scene,id,start,end,prefix,stable);
    c=trace_leave(&g,NG2_TRACE_OBSERVE,r);
    if(c){c->a[0]=id;c->a[1]=start;c->a[2]=end;c->a[3]=prefix;c->a[4]=trace_signed(stable);trace_scene(p,c,scene,NULL);}
    return r;
}
int ng2_controller_tick(NG2Controller *p,uint64_t now,int32_t front,int32_t locked,int32_t owner,NG2Command *out){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_tick(p,now,front,locked,owner,out);
    c=trace_leave(&g,NG2_TRACE_TICK,r);
    if(c){c->a[0]=now;c->a[1]=trace_signed(front);c->a[2]=trace_signed(locked);c->a[3]=trace_signed(owner);
        if(r==1&&out){c->a[4]=out->id;c->a[5]=trace_signed(out->kind);c->a[6]=trace_signed(out->direction);
            c->check=trace_check(out,sizeof(*out));trace_decision(p,c->sequence,out);}}
    return r;
}
int ng2_controller_begin(NG2Controller *p,uint64_t id,uint64_t now,int32_t front,int32_t locked,int32_t owner){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_begin(p,id,now,front,locked,owner);
    c=trace_leave(&g,NG2_TRACE_BEGIN,r);
    if(c){c->a[0]=id;c->a[1]=now;c->a[2]=trace_signed(front);c->a[3]=trace_signed(locked);c->a[4]=trace_signed(owner);}
    return r;
}
int ng2_controller_complete(NG2Controller *p,uint64_t id,uint64_t now,int32_t outcome){
    NG2TraceGate g;NG2TraceCall *c;int r;
    trace_enter(p,&g,0);r=impl_complete(p,id,now,outcome);
    c=trace_leave(&g,NG2_TRACE_COMPLETE,r);
    if(c){c->a[0]=id;c->a[1]=now;c->a[2]=trace_signed(outcome);}
    return r;
}
void ng2_controller_cancel(NG2Controller *p,uint64_t now,int32_t reason){
    NG2TraceGate g;NG2TraceCall *c;
    trace_enter(p,&g,0);impl_cancel(p,now,reason);
    c=trace_leave(&g,NG2_TRACE_CANCEL,0);
    if(c){c->a[0]=now;c->a[1]=trace_signed(reason);}
}
/* Export. A saved image is used only when every later call, Scene, signature
 * and structure input is still held, so a replay from it is complete. */
static void trace_put32(uint8_t *o,uint32_t v){
    o[0]=(uint8_t)v;o[1]=(uint8_t)(v>>8);o[2]=(uint8_t)(v>>16);o[3]=(uint8_t)(v>>24);
}
static void trace_put64(uint8_t *o,uint64_t v){trace_put32(o,(uint32_t)v);trace_put32(o+4,(uint32_t)(v>>32));}
static uint32_t trace_first(uint32_t total,uint32_t capacity){return total>capacity?total-capacity:0;}
static int trace_image_usable(const NG2Trace *t,uint32_t slot){
    uint32_t k,s,first_call=trace_first(t->calls,TRACE_CALLS),first_blob=trace_first(t->blobs,TRACE_BLOBS);
    if(t->images<=slot||t->image_call[slot]<first_call||t->scenes-t->image_scene[slot]>TRACE_SIGNATURES)return 0;
    for(s=t->image_scene[slot];s<t->scenes;s++)
        if(t->signature_owner[s%TRACE_SIGNATURES]!=s+1)return 0;
    for(k=t->image_call[slot];k<t->calls;k++){
        const NG2TraceCall *c=&t->call[k%TRACE_CALLS];
        if(c->blob&&c->blob-1<first_blob)return 0;
    }
    return 1;
}
/* The image a level asks for, and the level the export then holds: 0 the
 * older image, 1 the newest image, 2 none. A level whose image is not usable
 * falls back to the next one, and the header names what was written. */
static int trace_choose(const NG2Trace *t,int32_t level,int32_t *held){
    uint32_t newest,oldest;
    *held=2;
    if(level>=2||!t->images)return -1;
    newest=(t->images-1)%TRACE_IMAGES;
    if(level==0&&t->images>=2){oldest=(t->images-2)%TRACE_IMAGES;if(trace_image_usable(t,oldest)){*held=0;return (int)oldest;}}
    if(!trace_image_usable(t,newest))return -1;
    *held=1;return (int)newest;
}
static void trace_put_scene(uint8_t *o,const NG2TraceScene *s){
    trace_put32(o,s->call);trace_put32(o+4,s->kind);trace_put64(o+8,s->signature_hash);
    memcpy(o+16,s->scene,TRACE_SCENE_BYTES);
    memcpy(o+16+TRACE_SCENE_BYTES,&s->after,sizeof(s->after));
    memcpy(o+16+TRACE_SCENE_BYTES+sizeof(s->after),&s->observation,sizeof(s->observation));
}
/* TEST146 parts. A part: a 96-byte header ("NG2PART", version 1, header
 * size, number, flags (1: the last part of the run), first call and count,
 * first Scene and count, first structure input and count, the sizes of an
 * NG2Scene, the signature offset and size, the status, the call, Scene and
 * structure records, the ABI and irregular observation sizes, the saved
 * image size, the payload size), then each call in order: its 80-byte record
 * as in the export, then, when it has one, its Scene record, a 4-byte flag
 * (0: whole, 1: byte difference from the previous signature of this part)
 * and the signature, then, when it has one, its structure record (call,
 * kind, size, number, NG2RingResult-sized bytes). Nothing the controller
 * reads changes. */
static int part_room(NG2Trace *t,size_t more){
    size_t need,capacity;uint8_t *grown;
    if(t->part_broken)return 0;
    need=t->part_size+more;
    if(need<=t->part_capacity)return 1;
    capacity=t->part_capacity?t->part_capacity:65536u;
    while(capacity<need)capacity*=2;
    grown=(uint8_t *)realloc(t->part,capacity);
    if(!grown){t->part_broken=1;return 0;}
    t->part=grown;t->part_capacity=capacity;return 1;
}
static void part_close(NG2Trace *t,int final){
    NG2TracePart *done;uint8_t *o;
    if(t->part_broken||(!t->part_calls&&!final))return;
    if(!t->part_size){
        /* The last call already closed a full part: the run still ends with
         * a part marked as the last, holding no call. */
        if(!final||!part_room(t,TRACE_PART_HEADER))return;
        t->part_size=TRACE_PART_HEADER;
        t->part_first_call=t->streamed;t->part_first_scene=t->next_scene;t->part_first_blob=t->next_blob;
    }
    o=t->part;memset(o,0,TRACE_PART_HEADER);memcpy(o,"NG2PART",8);
    trace_put32(o+8,1);trace_put32(o+12,TRACE_PART_HEADER);trace_put32(o+16,t->part_number);
    trace_put32(o+20,final?1u:0u);trace_put32(o+24,t->part_first_call);trace_put32(o+28,t->part_calls);
    trace_put32(o+32,t->part_first_scene);trace_put32(o+36,t->part_scenes);
    trace_put32(o+40,t->part_first_blob);trace_put32(o+44,t->part_blobs);
    trace_put32(o+48,(uint32_t)sizeof(NG2Scene));trace_put32(o+52,(uint32_t)TRACE_SIGNATURE_OFFSET);
    trace_put32(o+56,(uint32_t)TRACE_SIGNATURE_BYTES);trace_put32(o+60,(uint32_t)sizeof(NG2ControllerStatus));
    trace_put32(o+64,TRACE_CALL_RECORD);trace_put32(o+68,(uint32_t)TRACE_SCENE_RECORD);
    trace_put32(o+72,(uint32_t)TRACE_BLOB_BYTES);trace_put32(o+76,NG2_ABI_VERSION);
    trace_put32(o+80,(uint32_t)sizeof(NG2IrregularObservation));trace_put32(o+84,(uint32_t)TRACE_IMAGE_BYTES);
    trace_put32(o+88,(uint32_t)(t->part_size-TRACE_PART_HEADER));
    done=(NG2TracePart *)malloc(sizeof(NG2TracePart)+t->part_size);
    if(!done){t->part_broken=1;return;}
    done->next=NULL;done->size=t->part_size;memcpy(done->data,t->part,t->part_size);
    if(t->ready_tail)t->ready_tail->next=done;else t->ready_head=done;
    t->ready_tail=done;t->parts_waiting++;
    t->part_number++;t->part_size=0;t->part_calls=t->part_scenes=t->part_blobs=0;t->part_has_signature=0;
}
static void part_call(NG2Trace *t,uint32_t k){
    const NG2TraceCall *c=&t->call[k%TRACE_CALLS];uint8_t *o;uint32_t i;
    size_t more=TRACE_CALL_RECORD;
    if(c->sequence!=k){t->part_broken=1;return;}
    if(c->scene)more+=TRACE_SCENE_RECORD+4u+TRACE_SIGNATURE_BYTES;
    if(c->blob)more+=TRACE_BLOB_RECORD;
    if(!t->part_size){
        if(!part_room(t,TRACE_PART_HEADER))return;
        t->part_size=TRACE_PART_HEADER;
        t->part_first_call=k;t->part_first_scene=t->next_scene;t->part_first_blob=t->next_blob;
    }
    if(!part_room(t,more))return;
    o=t->part+t->part_size;
    trace_put32(o,c->sequence);o[4]=(uint8_t)c->kind;o[5]=(uint8_t)(c->kind>>8);o[6]=o[7]=0;
    trace_put32(o+8,(uint32_t)c->result);trace_put32(o+12,c->scene);trace_put32(o+16,c->blob);
    trace_put32(o+20,c->check);for(i=0;i<7;i++)trace_put64(o+24+8*i,c->a[i]);
    o+=TRACE_CALL_RECORD;
    if(c->scene){
        uint32_t number=c->scene-1;const uint8_t *sig=t->signature[number%TRACE_SIGNATURES];
        int delta=t->part_has_signature;
        if(number!=t->next_scene||t->signature_owner[number%TRACE_SIGNATURES]!=number+1
            ||t->scene[number%TRACE_SCENES].call!=k){t->part_broken=1;return;}
        trace_put_scene(o,&t->scene[number%TRACE_SCENES]);o+=TRACE_SCENE_RECORD;
        trace_put32(o,(uint32_t)delta);o+=4;
        for(i=0;i<TRACE_SIGNATURE_BYTES;i++)o[i]=delta?(uint8_t)(sig[i]-t->part_signature[i]):sig[i];
        o+=TRACE_SIGNATURE_BYTES;
        memcpy(t->part_signature,sig,TRACE_SIGNATURE_BYTES);t->part_has_signature=1;
        t->part_scenes++;t->next_scene++;
    }
    if(c->blob){
        uint32_t number=c->blob-1,slot=number%TRACE_BLOBS;
        if(number!=t->next_blob||t->blob_call[slot]!=k){t->part_broken=1;return;}
        trace_put32(o,t->blob_call[slot]);trace_put32(o+4,t->blob_kind[slot]);
        trace_put32(o+8,t->blob_size[slot]);trace_put32(o+12,number);
        memcpy(o+16,t->blob[slot],TRACE_BLOB_BYTES);o+=TRACE_BLOB_RECORD;
        t->part_blobs++;t->next_blob++;
    }
    t->part_size=(size_t)(o-t->part);t->part_calls++;
    if(t->part_calls>=TRACE_PART_CALLS||t->part_size>=TRACE_PART_BYTES)part_close(t,0);
}
static void trace_stream(NG2Trace *t){
    while(!t->part_broken&&t->streamed<t->calls){part_call(t,t->streamed);t->streamed++;}
}
/* The next closed part: its size, and its bytes when out holds them (the
 * part then leaves the controller). 0 when no part is waiting. */
size_t ng2_controller_trace_part_take(NG2Controller *p,uint8_t *out,size_t capacity){
    NG2Trace *t;NG2TracePart *head;size_t size;
    if(!p||!p->trace||p->trace->depth)return 0;
    t=p->trace;trace_stream(t);head=t->ready_head;
    if(!head)return 0;
    size=head->size;
    if(!out||capacity<size)return size;
    memcpy(out,head->data,size);
    t->ready_head=head->next;if(!t->ready_head)t->ready_tail=NULL;
    t->parts_waiting--;free(head);
    return size;
}
/* Close the open part as the last of the run (the terminal record is about
 * to be written). Calls recorded later begin a new part. */
void ng2_controller_trace_part_close(NG2Controller *p){
    NG2Trace *t;
    if(!p||!p->trace||p->trace->depth)return;
    t=p->trace;trace_stream(t);part_close(t,1);
}
uint32_t ng2_controller_trace_part_waiting(const NG2Controller *p){
    return p&&p->trace?p->trace->parts_waiting:0;
}
/* Parts handed out so far, the next part's number, and 1 when the stream
 * broke (a lost allocation or a ring that no longer held a call): the parts
 * then do not cover the run and the reader is told so. */
void ng2_controller_trace_part_state(const NG2Controller *p,uint32_t out[3]){
    out[0]=out[1]=out[2]=0;
    if(!p||!p->trace)return;
    out[0]=p->trace->part_number;out[1]=p->trace->streamed;out[2]=p->trace->part_broken?1u:0u;
}
size_t ng2_controller_trace_export(const NG2Controller *p,int32_t level,uint8_t *out,size_t capacity){
    const NG2Trace *t;int image;int32_t held;size_t size,at;uint32_t k,first_call,call_count,first_scene,scene_count;
    uint32_t first_blob,blob_count,signatures=0,first_signature=0,i,first_decision,decision_count;
    if(!p||!p->trace||level<0||level>2)return 0;
    t=p->trace;image=trace_choose(t,level,&held);
    first_call=trace_first(t->calls,TRACE_CALLS);call_count=t->calls-first_call;
    first_scene=trace_first(t->scenes,TRACE_SCENES);scene_count=t->scenes-first_scene;
    first_blob=trace_first(t->blobs,TRACE_BLOBS);blob_count=t->blobs-first_blob;
    if(image>=0){first_signature=t->image_scene[image];signatures=t->scenes-first_signature;}
    first_decision=trace_first(t->decisions,TRACE_DECISIONS);decision_count=t->decisions-first_decision;
    size=TRACE_HEADER_BYTES+(size_t)call_count*TRACE_CALL_RECORD+(size_t)scene_count*TRACE_SCENE_RECORD
        +(size_t)signatures*TRACE_SIGNATURE_RECORD+(size_t)blob_count*TRACE_BLOB_RECORD
        +(size_t)decision_count*TRACE_DECISION_RECORD+(image>=0?TRACE_IMAGE_BYTES:0);
    /* A decision carries its frame unless the signatures written above hold it. */
    for(k=first_decision;k<t->decisions;k++)
        if(t->decision[k%TRACE_DECISIONS].scene-first_signature>=signatures)size+=TRACE_SIGNATURE_BYTES;
    if(!out||capacity<size)return size;
    memset(out,0,TRACE_HEADER_BYTES);memcpy(out,"NG2TRACE",8);
    trace_put32(out+8,2);trace_put32(out+12,TRACE_HEADER_BYTES);trace_put32(out+16,(uint32_t)held);
    trace_put32(out+20,(uint32_t)TRACE_IMAGE_BYTES);trace_put32(out+24,(uint32_t)sizeof(NG2Scene));
    trace_put32(out+28,(uint32_t)TRACE_SIGNATURE_OFFSET);trace_put32(out+32,(uint32_t)TRACE_SIGNATURE_BYTES);
    trace_put32(out+36,(uint32_t)sizeof(NG2ControllerStatus));trace_put32(out+40,TRACE_CALL_RECORD);
    trace_put32(out+44,(uint32_t)TRACE_SCENE_RECORD);trace_put32(out+48,(uint32_t)TRACE_BLOB_BYTES);
    trace_put32(out+52,t->calls);trace_put32(out+56,t->scenes);trace_put32(out+60,t->blobs);trace_put32(out+64,t->images);
    trace_put32(out+68,first_call);trace_put32(out+72,call_count);trace_put32(out+76,first_scene);
    trace_put32(out+80,scene_count);trace_put32(out+84,first_blob);trace_put32(out+88,blob_count);
    trace_put32(out+92,signatures);trace_put32(out+96,image>=0);
    trace_put32(out+100,image>=0?t->image_call[image]:0);trace_put32(out+104,image>=0?t->image_scene[image]:0);
    trace_put32(out+108,NG2_ABI_VERSION);trace_put32(out+112,(uint32_t)sizeof(NG2IrregularObservation));
    trace_put32(out+116,t->decisions);trace_put32(out+120,decision_count);trace_put32(out+124,(uint32_t)TRACE_DECISION_RECORD);
    at=TRACE_HEADER_BYTES;
    for(k=first_call;k<t->calls;k++,at+=TRACE_CALL_RECORD){
        const NG2TraceCall *c=&t->call[k%TRACE_CALLS];
        trace_put32(out+at,c->sequence);out[at+4]=(uint8_t)c->kind;out[at+5]=(uint8_t)(c->kind>>8);
        out[at+6]=out[at+7]=0;trace_put32(out+at+8,(uint32_t)c->result);trace_put32(out+at+12,c->scene);
        trace_put32(out+at+16,c->blob);trace_put32(out+at+20,c->check);
        for(i=0;i<7;i++)trace_put64(out+at+24+8*i,c->a[i]);
    }
    for(k=first_scene;k<t->scenes;k++,at+=TRACE_SCENE_RECORD)trace_put_scene(out+at,&t->scene[k%TRACE_SCENES]);
    for(k=first_signature;k<first_signature+signatures;k++,at+=TRACE_SIGNATURE_RECORD){
        const uint8_t *sig=t->signature[k%TRACE_SIGNATURES],*prior=t->signature[(k+TRACE_SIGNATURES-1)%TRACE_SIGNATURES];
        int delta=k>first_signature;
        trace_put32(out+at,k);trace_put32(out+at+4,(uint32_t)delta);
        for(i=0;i<TRACE_SIGNATURE_BYTES;i++)out[at+8+i]=delta?(uint8_t)(sig[i]-prior[i]):sig[i];
    }
    for(k=first_blob;k<t->blobs;k++,at+=TRACE_BLOB_RECORD){
        uint32_t slot=k%TRACE_BLOBS;
        trace_put32(out+at,t->blob_call[slot]);trace_put32(out+at+4,t->blob_kind[slot]);
        trace_put32(out+at+8,t->blob_size[slot]);trace_put32(out+at+12,k);
        memcpy(out+at+16,t->blob[slot],TRACE_BLOB_BYTES);
    }
    for(k=first_decision;k<t->decisions;k++){
        const NG2TraceDecision *d=&t->decision[k%TRACE_DECISIONS];
        int stored=d->scene-first_signature>=signatures;
        trace_put32(out+at,d->scene);trace_put32(out+at+4,d->call);trace_put64(out+at+8,d->command);
        trace_put32(out+at+16,(uint32_t)d->kind);trace_put32(out+at+20,(uint32_t)d->direction);
        trace_put32(out+at+24,d->restarts);trace_put32(out+at+28,(uint32_t)stored);
        trace_put64(out+at+32,d->source_capture);trace_put64(out+at+40,d->capture);
        trace_put_scene(out+at+TRACE_DECISION_HEAD,&d->record);at+=TRACE_DECISION_RECORD;
        if(stored){memcpy(out+at,d->signature,TRACE_SIGNATURE_BYTES);at+=TRACE_SIGNATURE_BYTES;}
    }
    if(image>=0){memcpy(out+at,t->image[image],TRACE_IMAGE_BYTES);at+=TRACE_IMAGE_BYTES;}
    return at==size?size:0;
}
