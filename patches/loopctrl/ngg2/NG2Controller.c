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
/* A direct normal-zero fact owns one exact immutable anchor/current pair.
 * It saves no command or clock authority and never chains through a third
 * image. Full copies also cover signatures, HUD fields and every mask byte. */
/* A bounded horizontal entry followed by individually observed DOWN steps.
 * V1 retains four starts/base parent. V2 allocates one extra observed step
 * and one frozen period only at its first admission; neither can renew.
 * TEST158: in the campaign profile the parent is re-frozen once, when the
 * first step is sent, inside upper_limit158 (see the controller's end). */
typedef struct {
    int active,stage,valid,direction,inputs,horizontal,down,rebound,x,y,variant,row,steps;
    uint64_t parent,hold,sync,level,opening,job,capture,prefix,issued,ordinal;
    uint64_t base_parent,allocated_parent,allocation_period;
    NG2Scene world;
} NG2UpperObservation;
/* An actual V2 H1 can reveal two more protected potential origins. The
 * original world and five-step parent stay immutable; pending DATA is not
 * movement authority and no failed unrelated world can be restored. */
typedef struct {
    int used,armed,active,invalid,inputs,moves,restarts;
    uint64_t owner,level,opening,parent,hold,sync,job,capture,start,end,prefix;
    NG2Command unit;
    uint8_t potential[NG2_TILE_COUNT];
} NG2UpperProjection124;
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
    NG2ControllerStatus s;
    NG2Scene scene,before,retune_anchor,initial_scene_previous,stand;
    NG2Entrance entrance;
    NG2BeatModel model;
    NG2BeatSample samples[13];
    NG2ControllerEvent events[EVENT_CAP];
    NG2Command command;
    NG2Command initial_ticket;
    NG2Decision command_choice;
    NG2ControllerSceneChange scene_changes[3];
    NG2ControllerSceneDetail scene_details[3];
    NG2ControllerMotionWait motion_wait;
    NG2ControllerRecoveryStatus recovery;
    NG2BeatSample recovery_samples[2][13];
    uint16_t visits[NG2_VISIT_COUNT];
    uint8_t restart_fingerprint[48];
    uint64_t seen_id,seen_start,seen_end,last_now,transition_ns,sync_ns;
    uint64_t ack_ns,command_period,next_nominal,next_deadline,next_period,last_observed_prefix;
    uint64_t motion_retry_start_ns,motion_retry_last_ns;
    uint64_t latest_verified_ns;
    uint64_t next_update_deadline;
    uint64_t schedule_deadline,initial_visual_deadline;
    uint64_t initial_slot_visual_deadline,proof_deadline,proof_capture_id,model_capture_id;
    uint64_t recovery_slot_target,recovery_slot_not_before,recovery_slot_period;
    uint64_t recovery_slot_deadline,recovery_slot_schedule,recovery_slot_visual;
    uint64_t observe_now;
    uint64_t command_sync_deadline;
    int proof_reacquire,visual_phase_failed;
    uint64_t finish_ns,preparation_epoch;
    size_t sample_count,event_count;
    size_t scene_change_count;
    uint64_t initial_period;
    uint64_t initial_slot_target,initial_slot_not_before,initial_slot_period;
    uint64_t initial_slot_deadline,initial_slot_motion_deadline;
    int initial_ticket_valid,replan_count;
    int continuous_count;
    int have_scene,finish_requested,final_pause_attempted,need_fresh_cleanup;
    int restart_pending,lead_index,retune_direction,have_anchor,beat_failed;
    int level_input_base,level_move_base;
    uint32_t passage_pending,passage_inspected,passage_unresolved,passage_closed;
    int passage_active,passage_bit,passage_wait_kind,restart_baseline_valid,restart_intent;
    uint64_t passage_wait_deadline,passage_wait_horizon,passage_release_proof_id,passage_anchor_id,passage_anchor_start,passage_anchor_end;
    NG2Scene passage_anchor;
    uint64_t initial_view_id,initial_view_start,initial_view_end;
    uint64_t initial_candidate_id,initial_candidate_end,initial_candidate_prefix;
    int initial_view_pending;
    int passage_unlocalized_gold;
    /* New-profile state is appended; no old public layout or latch changes. */
    int cycle_enabled,cycle_pause_attempted,cycle_storage_error,cycle_partial_credit;
    int cycle_queued_valid,cycle_choice_valid,cycle_rejection_recorded;
    int cycle_search_restart,cycle_restart_unproved;
    /* Only an adopted, nonempty normal PARTIAL UNKNOWN may retire stale
     * material evidence for a fresh data job. This grants no MOVE credit. */
    int cycle_refresh_safe;
    /* One local observation after a FULL UNKNOWN does not restore world
     * localization. Spent survives verified movement until a proven level. */
    int cycle_full_framing,cycle_full_spent;
    uint64_t cycle_full_old_ordinal;
    NG2Decision cycle_full_choice;
    int cycle_late_worker,cycle_assessing;
    /* The second look (TEST178): one is asked for, the route's bridge
     * argument of the judgement it repeats, and the looks of this level. */
    int look_again,look_bridge,cycle_looks;
    NG2ControllerIrregularStatus irregular;
    NG2IrregularObservation irregular_observation,irregular_menu;
    NG2Scene irregular_live,irregular_floor,irregular_goods;
    uint64_t irregular_observation_id,irregular_live_id,irregular_first_id;
    uint64_t irregular_first_start,irregular_first_end,irregular_first_command;
    uint64_t irregular_menu_id,irregular_menu_end,irregular_trigger_prefix;
    uint64_t irregular_ring_job,irregular_ring_capture,irregular_ring_prefix,irregular_ring_deadline;
    uint64_t irregular_death_wait_capture;
    uint64_t irregular_floor_start,irregular_floor_end,irregular_floor_prefix;
    uint64_t irregular_goods_id,irregular_goods_start,irregular_goods_prefix;
    uint8_t irregular_baseline[48];
    int irregular_observation_valid,irregular_call,irregular_lead_before;
    int irregular_ring_pending,irregular_menu_ready,irregular_death_wait,irregular_restart_ui;
    NG2UpperObservation upper;
    NG2UpperProjection124 upper_projection124;
    uint64_t cycle_credit_prefix,cycle_consumed_prefix,cycle_sync_deadline;
    NG2ControllerCycleStatus cycle;
    NG2Scene cycle_anchor,cycle_queued_scene;
    NG2Decision cycle_choice;
    NG2ControllerStopDetail first_stop;
    NG2ControllerHandoff handoff;
    NG2Motion diagnostic_motion;
    int diagnostic_validation,handoff_fault,handoff_pause_bound;
    uint64_t diagnostic_capture_id,diagnostic_observed_id;
    uint64_t handoff_pause_command,last_level_restart_id,last_level_restart_capture;
    uint64_t last_level_restart_prefix;
    int last_level_restart_count;
    NG2RestartYield restart_yield;
    NG2ControllerContinuousStatus campaign;
    NG2InitialRestart initial_restart;
    /* TEST144: per world cell of this level, FLOOR and DIRT readings on
     * accepted frames with the player's cell known, and whether the cell is
     * confirmed FLOOR. Owner: start and restart count (one level). */
    uint8_t ground_floor[NG2_VISIT_COUNT],ground_dirt[NG2_VISIT_COUNT],ground_confirmed[NG2_VISIT_COUNT];
    uint8_t ground_last[NG2_VISIT_COUNT],ground_switches[NG2_VISIT_COUNT];
    uint64_t ground_owner;
    int32_t ground_restarts;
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
    /* TEST163/TEST164 (FR-163-CRACK-STOP): the crack reports that were taken,
     * in order (one per level left, so at most CRACK_CAP in a run), and the
     * level is being left for the last of them. */
    NG2ControllerCrack crack164[CRACK_CAP];
    int crack_count164,crack_leave164;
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
    if(p->cycle_partial_credit||p->cycle_full_framing||(p->upper.active&&p->upper.stage<6)||p->cycle.state==NG2_CYCLE_OBSERVE_MORE){
        out->stage=(p->cycle_partial_credit||p->cycle_full_framing>=2||(p->upper.active&&p->upper.stage>=2&&p->upper.stage<=4))?NG2_STOP_CYCLE_CREDIT:NG2_STOP_CYCLE_OBSERVE;
        out->source_capture_id=out->anchor_capture_id=p->cycle.capture_id;
        out->deadline_ns=p->upper.active?p->upper.parent:p->cycle.continuation_deadline_ns;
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
/* The one still-view rule (TEST178): the camera stayed, so the player stands
 * where the earlier picture was taken. What single cells read, the pushed one
 * included, is no part of it. */
static int same_place(const NG2Controller *p,const NG2Scene *a,const NG2Scene *b,int d,NG2Motion *still){
    return view_motion(p,a,b,d,still)&&!still->dx&&!still->dy
        &&(still->kind==NG2_BLOCKED||still->kind==NG2_DOOR_OPENED||still->kind==NG2_TERRAIN_OPENED);
}
static NG2ControllerEvent *event(NG2Controller *p){return p->event_count?&p->events[p->event_count-1]:NULL;}
static void terminal(NG2Controller *p,uint64_t now,int reason){
    if(reason!=NG2_REASON_LIMIT||p->handoff.kind!=NG2_HANDOFF_RESTARTED_BUDGET)restart_yield_invalidate(p);
    if(!p->s.terminal){
        freeze_stop_detail(p,now,reason,NULL);
        if(reason!=NG2_REASON_LIMIT||!p->handoff.kind)p->handoff_fault=1;
    }
    p->preparation_epoch=0;
    p->passage_unlocalized_gold=0;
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
static void drop_step_waits(NG2Controller *p){p->passage_release_proof_id=0;
}
static int unsent_replan162(NG2Controller *p,uint64_t now,int reason);
static void finish(NG2Controller *p,uint64_t now,int reason){
    if(unsent_replan162(p,now,reason))return;
    if(reason!=NG2_REASON_LIMIT||p->handoff.kind!=NG2_HANDOFF_RESTARTED_BUDGET)restart_yield_invalidate(p);
    if(!p->s.terminal&&(reason!=NG2_REASON_LIMIT||!p->handoff.kind))p->handoff_fault=1;
    if(!p->s.terminal&&!p->finish_requested){
        freeze_stop_detail(p,now,reason,NULL);
    }
    p->preparation_epoch=0;
    p->passage_unlocalized_gold=0;p->passage_release_proof_id=0;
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
    if(!p->finish_requested&&!cycle_holding(p)&&(p->initial_view_pending))return 0;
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
    p->initial_slot_target=p->initial_slot_not_before=p->initial_slot_period=0;
    p->initial_slot_deadline=p->initial_slot_motion_deadline=p->initial_slot_visual_deadline=0;
    p->initial_ticket_valid=0;memset(&p->initial_ticket,0,sizeof(p->initial_ticket));
    p->initial_period=p->initial_visual_deadline=0;
    p->next_nominal=p->next_deadline=p->next_period=p->next_update_deadline=0;p->s.next_target_ns=0;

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
        ||p->initial_view_pending
        ||p->passage_active||p->passage_pending||p->passage_wait_kind||p->passage_unresolved
        ||p->passage_unlocalized_gold||p->passage_inspected||p->passage_closed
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
/* A floor picture on which gold cannot be judged (a torch in reach of the
 * gold threshold, or gold still fading in): it says neither that there is gold nor that there is none. */
static int unreadable_gold_floor(const NG2Scene *s){
    return s->state==NG2_FLOOR&&s->goods==NG2_GOODS_UNKNOWN&&s->gold_state==NG2_GOLD_UNKNOWN
        &&!passage_goods_protected(s);
}
/* Such a picture from the same place is dropped while nothing is under way
 * (TEST152, TEST178): it does not become the scene, adds no beat sample and
 * takes nothing back. The readable pictures around it decide. */
static int uncertain_gold_frame(const NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end,uint64_t now){
    NG2Motion still;int d=p->command.direction>=1&&p->command.direction<=4?p->command.direction:NG2_LEFT;
    return p->s.input_state<=1&&unreadable_gold_floor(scene)
        &&id>p->s.last_capture_id&&start>=p->s.last_capture_end_ns
        &&end>=start&&now>=end&&now-start<=FRESH&&same_place(p,&p->scene,scene,d,&still);
}
/* The first view goes on past such a picture, and past gold that neither a
 * cell nor a passage explains. */
static int first_view_blind(const NG2Controller *p,const NG2Scene *scene){
    return p->initial_view_pending&&(unreadable_gold_floor(scene)
        ||(unlocalized_gold_floor(scene)&&!ng2_passage_candidates(scene)));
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
    if(bit<0||scene->state!=NG2_FLOOR||!p->s.lead_confirmed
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
static void remember_initial_candidate(NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t end,uint64_t prefix){
    p->initial_candidate_id=id;p->initial_candidate_end=end;p->initial_candidate_prefix=prefix;
    p->initial_scene_previous=*scene;
}
/* A changed fingerprint proves a restart, not completion of its drawing.
 * This fixed first-floor epoch belongs to the level and is never refreshed. */
static void begin_initial_view(NG2Controller *p,const NG2Scene *scene,
    uint64_t id,uint64_t start,uint64_t end){
    p->initial_view_id=id;p->initial_view_start=start;p->initial_view_end=end;
    p->initial_view_pending=!actual_gold(scene);p->initial_candidate_id=0;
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
    if(p->s.input_state!=0||p->beat_failed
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
        &&p->next_nominal&&p->next_period;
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
            if(p->s.input_state==0){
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
    memset(&p->upper_projection124,0,sizeof(p->upper_projection124));
    p->cycle_late_worker=p->look_again=p->look_bridge=p->cycle_looks=0;
    /* Session counters, all used allowances, trace history, IDs, ordinal and
     * the first walk horizon survive a proven new game level. */
    p->level_input_base=p->s.inputs;p->level_move_base=p->s.moves;
    p->cycle_full_framing=p->cycle_full_spent=0;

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
    p->schedule_deadline=0;
    p->motion_retry_start_ns=p->motion_retry_last_ns=0;memset(&p->motion_wait,0,sizeof(p->motion_wait));
    p->recovery.mode=NG2_RECOVERY_NORMAL;
    p->recovery.schedule_deadline_ns=p->recovery.visual_deadline_ns=p->recovery.ack_ns=0;
    p->passage_active=0;p->passage_bit=-1;p->passage_wait_kind=0;
    p->passage_unlocalized_gold=0;
    p->passage_pending=p->passage_inspected=p->passage_unresolved=p->passage_closed=0;p->mouth_pressed162=0;p->mouth_press162=0;
    p->passage_wait_deadline=p->passage_wait_horizon=p->passage_release_proof_id=p->passage_anchor_id=p->passage_anchor_start=p->passage_anchor_end=0;

    p->initial_view_id=p->initial_view_start=p->initial_view_end=0;
    p->initial_candidate_id=p->initial_candidate_end=p->initial_candidate_prefix=0;
    p->initial_view_pending=0;
    p->pause_wait_ns177=0;
    memset(&p->initial_scene_previous,0,sizeof(p->initial_scene_previous));
    p->crack_leave164=0;
    p->restart_baseline_valid=p->restart_intent=0;p->sync_ns=end;p->transition_ns=end;p->s.phase=NG2_PHASE_SEARCH;
}
/* The walk's clock starts once a run, at the first picture of the level it walks on. */
static void walk_begins(NG2Controller *p,uint64_t end){
    if(!p->s.walk_started_ns)p->s.walk_started_ns=p->initial_view_end?p->initial_view_end:end;
}
static void start_floor(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t end){
    if(scene->state!=NG2_FLOOR)return;
    if(!p->sync_ns)p->sync_ns=end; /* the run's first level */
    if(unlocalized_gold_floor(scene))p->passage_unlocalized_gold=1;
    if((scene->goods==NG2_GOODS_PARTIAL||passage_goods_protected(scene))&&!actual_gold(scene)){
        finish(p,end,NG2_REASON_PARTIAL_GOODS);return;
    }
    if(first_view_blind(p,scene))return;
    if(actual_gold(scene)){
        p->passage_unlocalized_gold=0;
        p->passage_active=0;p->passage_wait_kind=0;p->restart_intent=0;
        walk_begins(p,end);p->s.phase=NG2_PHASE_SYNC;
    }else if(scene->gold_state==NG2_GOLD_CLEAR||unlocalized_gold_floor(scene)){
        if(!passage_floor(scene)){finish(p,end,NG2_REASON_SCREEN);return;}
        if(!p->initial_candidate_id)remember_initial_candidate(p,scene,id,end,p->s.last_completed_id);
        p->passage_pending=ng2_passage_candidates(scene);
        if(p->passage_pending){
            if(unlocalized_gold_floor(scene))p->passage_unlocalized_gold=1;
            p->passage_active=1;p->passage_inspected=p->passage_unresolved=p->passage_closed=0;
            select_passage(p,scene);
            walk_begins(p,end);p->s.phase=NG2_PHASE_SYNC;
        }else if(clear_gold_floor(scene)){p->restart_intent=1;p->s.phase=NG2_PHASE_FLOOR;}
        else finish(p,end,NG2_REASON_NO_PATH);
    }else if(scene->gold_state==NG2_GOLD_CANDIDATE)finish(p,end,NG2_REASON_SCREEN);
}
/* Nothing was sent on this level yet and the picture is no longer the one the
 * first step was planned on (a level still being drawn, a player moved by
 * hand): the level is looked at anew, within its own time. */
static int first_view_again(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t end){
    uint64_t sync=p->sync_ns;
    if(!initial_recoverable(p)||scene->state!=NG2_FLOOR||scene->goods!=NG2_GOODS_UNKNOWN)return 0;
    if(p->recovery.mode!=NG2_RECOVERY_INITIAL){
        ++p->recovery.episode_id;++p->recovery.initial_reacquisitions;
        p->recovery.mode=NG2_RECOVERY_INITIAL;
    }
    recovery_record(p,NG2_RECOVERY_VISUAL_SCHEDULE,NG2_RECOVERY_ACTUAL_COMMIT,p->observe_now,id);
    not_sent(p,end,NG2_REASON_SCREEN);clear_slots(p);clear_model(p);
    memset(&p->command,0,sizeof(p->command));p->s.current_command_id=0;p->motion_wait.active=0;
    p->passage_active=p->restart_intent=0;p->passage_pending=0;p->passage_release_proof_id=0;p->s.phase=NG2_PHASE_SYNC;
    begin_initial_view(p,scene,id,start,end);start_floor(p,scene,id,end);p->sync_ns=sync;
    return 1;
}
/* The passages of `mask` whose mouth this picture reads as a wall. */
static uint32_t walled_mouths(const NG2Scene *scene,uint32_t mask){
    uint32_t walled=0;int bit,x,y;
    for(bit=0;bit<10;++bit)if(mask&(UINT32_C(1)<<bit)){
        passage_mouth(bit,&x,&y);
        if(tile(scene,x,y)==NG2_TILE_DIRT||tile(scene,x,y)==NG2_TILE_STONE)walled|=UINT32_C(1)<<bit;
    }
    return walled;
}
/* The one rule of a level's first view (TEST178; it replaces those of
 * TEST103 to TEST177): until the first input, what two pictures in a row
 * show alike is there - a passage around the start, a
 * wall where one was seen, or no passage at all.  Any other reading decides
 * nothing, nor does gold that neither a cell nor a passage explains.  The first of the two is the level's first picture, which may
 * still be drawn, so the one after it counts from UI_SETTLE_NS on.  The
 * level is left only while the newest picture shows no passage either.
 * 1: the picture was used up here. */
static int recheck_initial_view(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix){
    const NG2Scene *previous=&p->initial_scene_previous;uint32_t mask,known;int blind,agrees,pending=p->initial_view_pending;
    if(p->finish_requested||p->s.goods||level_inputs(p)||level_moves(p)||p->s.lead_confirmed
        ||p->s.x||p->s.y||p->s.input_state>1
        ||p->observe_now<start||p->observe_now-start>FRESH
        ||(!pending&&!p->passage_active&&!p->restart_intent))return 0;
    if(actual_gold(scene)){p->initial_view_pending=0;return 0;}
    if(first_view_blind(p,scene)){p->initial_candidate_id=0;return 1;}
    if(!passage_floor(scene))return 0;
    if(pending&&(start<p->initial_view_end||start-p->initial_view_start<UI_SETTLE_NS))return 1;
    mask=ng2_passage_candidates(scene);
    blind=!mask&&unlocalized_gold_floor(scene);
    agrees=!blind&&p->initial_candidate_id&&id>p->initial_candidate_id&&start>=p->initial_candidate_end
        &&prefix==p->initial_candidate_prefix&&mask==ng2_passage_candidates(previous)
        &&unlocalized_gold_floor(scene)==unlocalized_gold_floor(previous);
    known=p->passage_pending;
    if(agrees)known=(known|(mask&~(p->passage_inspected|p->passage_unresolved|p->passage_closed)))
        &~(walled_mouths(scene,known&~mask)&walled_mouths(previous,known&~mask));
    remember_initial_candidate(p,scene,id,end,prefix);
    if((mask||blind)&&p->restart_intent&&!agrees&&!pending){
        not_sent(p,end,NG2_REASON_SCREEN);clear_slots(p);
        p->initial_view_pending=1;p->initial_view_start=start;p->initial_view_end=end;return 1;
    }
    if(!agrees||(!pending&&known==p->passage_pending))return pending;
    if(!known&&p->passage_unlocalized_gold){finish(p,end,NG2_REASON_NO_PATH);return 1;}
    p->initial_view_pending=0;p->passage_pending=known;
    if(p->passage_active&&(known&(UINT32_C(1)<<p->passage_bit)))return pending;
    /* What the level's walk goes by changed with this picture. */
    not_sent(p,end,NG2_REASON_SCREEN);clear_slots(p);
    p->restart_baseline_valid=p->restart_pending=0;p->passage_wait_kind=0;p->passage_wait_deadline=0;
    p->restart_intent=!known;p->passage_active=known!=0;p->passage_bit=-1;
    if(!known){p->s.phase=NG2_PHASE_FLOOR;return 1;}
    if(unlocalized_gold_floor(scene))p->passage_unlocalized_gold=1;
    select_passage(p,scene);
    walk_begins(p,end);
    p->s.phase=NG2_PHASE_SYNC;p->passage_release_proof_id=id;
    return 1;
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
/* Two plans are the same key press. What stands in that cell and the far
 * goal of the plan may read differently: each picture's plan is its own. */
static int same_press(const NG2Decision *a,const NG2Decision *b){
    return a->direction==b->direction;
}
/* Waiting for new terrain is separate from any sent input. The fixed local
 * candidate and the original budgets survive; no old ticket is resurrected. */
enum { PASSAGE_WAIT_GOAL=1,PASSAGE_WAIT_BLOCKED=2,PASSAGE_WAIT_GOLD=3,PASSAGE_WAIT_ROUTE=4 };
static void post_move_recover(NG2Controller *p,uint64_t now,int reason);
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
        &&now<=p->motion_wait.deadline_ns&&unreadable_gold_floor(scene);
}
static void begin_passage_wait(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now,int kind){
    uint64_t horizon,old_sync=p->command_sync_deadline;
    walk_begins(p,end);
    horizon=sync_deadline(p);
    if(p->s.input_state==1)not_sent(p,end,NG2_REASON_SCREEN);
    if(p->s.lead_confirmed)post_move_recover(p,now,NG2_RECOVERY_VISUAL_SCHEDULE);
    else {clear_slots(p);p->s.phase=NG2_PHASE_SYNC;}
    if(old_sync)horizon=minimum(horizon,old_sync);
    horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);
    horizon=minimum(horizon,session_bound(p));
    p->passage_wait_kind=kind;p->passage_wait_horizon=horizon;
    p->passage_wait_deadline=ng2_beat_model_valid(&p->model)?minimum(now+2*p->model.period_ns,horizon):0;
    p->passage_anchor=*scene;p->passage_anchor_id=id;
    p->passage_anchor_start=start;p->passage_anchor_end=end;
    diagnostic_comparison(p,0,NG2_REVALIDATE_NONE,NULL);
    p->proof_deadline=0;p->proof_reacquire=0;p->proof_capture_id=id;p->motion_wait.active=0;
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
/* The step the passage walk takes on a picture: toward gold in view, or toward
 * the passage. */
static int passage_plan(const NG2Controller *p,const NG2Scene *s,NG2Decision *out){
    if(actual_gold(s))return route_choose(p,s,p->s.x,p->s.y,out)&&safe_floor(s,out->direction);
    return passage_floor(s)&&choose_step(p,s,out)&&safe_step(p,s,out->direction);
}
/* The one rule of the passage walk's waits (TEST178; it replaces one rule per
 * kind of wait): two pictures from the same place that plan the same press end
 * the wait. A picture that plans another one becomes the picture to agree
 * with. One that shows motion, or on which nothing can be planned, only
 * waits, up to the bounds set when the wait began. */
static void update_passage_wait(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2Motion still={0};NG2Decision a,b;int kind=p->passage_wait_kind,gold=actual_gold(scene),x,y,d=p->command.direction;
    if(!kind||p->finish_requested)return;
    if(scene->state!=NG2_FLOOR){finish(p,now,NG2_REASON_SCREEN);return;}
    if(!gold&&(scene->goods==NG2_GOODS_PARTIAL||passage_goods_protected(scene))){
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
    if(start<p->passage_anchor_end||id<=p->passage_anchor_id){
        diagnostic_comparison(p,id,NG2_REVALIDATE_STATE,NULL);return;
    }
    if(!same_place(p,&p->passage_anchor,scene,d,&still)){
        diagnostic_comparison(p,id,NG2_REVALIDATE_MOTION,&still);return;
    }
    if(!gold&&!passage_floor(scene)){diagnostic_comparison(p,id,NG2_REVALIDATE_GOLD,&still);return;}
    if(!gold&&kind==PASSAGE_WAIT_BLOCKED&&closed_passage_mouth(p,scene)){
        passage_next_candidate(p,scene,now,2);p->proof_capture_id=id;return;
    }
    passage_goal(p,&x,&y);
    if(!gold&&kind==PASSAGE_WAIT_GOAL&&p->s.x==x&&p->s.y==y){
        passage_next_candidate(p,scene,now,1);p->proof_capture_id=id;return;
    }
    if(!passage_plan(p,scene,&b)){diagnostic_comparison(p,id,NG2_REVALIDATE_ROUTE,&still);return;}
    if(actual_gold(&p->passage_anchor)==gold&&passage_plan(p,&p->passage_anchor,&a)&&same_press(&a,&b)){
        diagnostic_comparison(p,id,NG2_REVALIDATE_NONE,&still);
        p->passage_wait_kind=0;p->proof_capture_id=p->passage_release_proof_id=id;
        if(gold){p->passage_active=0;p->passage_unlocalized_gold=0;clear_recovery_slot(p);}
        p->s.phase=NG2_PHASE_SYNC;return;
    }
    diagnostic_comparison(p,id,NG2_REVALIDATE_ROUTE,&still);
    p->passage_wait_kind=gold?PASSAGE_WAIT_GOLD:PASSAGE_WAIT_ROUTE;p->passage_anchor=*scene;
    p->passage_anchor_id=id;p->passage_anchor_start=start;p->passage_anchor_end=end;
}
static void update_passage_progress(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t now){
    NG2Decision next;int x,y;
    if(!p->passage_active||p->finish_requested||p->s.input_state||p->passage_wait_kind
        ||p->initial_view_pending)return;
    if(actual_gold(scene)){
        /* A same-frame verified MOVED proof already establishes the new pose.
         * Otherwise wait for independent evidence before changing authority. */
        if(p->latest_verified_ns==now&&level_moves(p)>0){
            p->passage_unlocalized_gold=0;
            p->passage_active=0;return;
        }
        begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_GOLD);return;
    }
    if(scene->goods!=NG2_GOODS_UNKNOWN){finish(p,now,NG2_REASON_PARTIAL_GOODS);return;}
    if(!passage_floor(scene)){
        begin_passage_wait(p,scene,id,start,end,now,PASSAGE_WAIT_ROUTE);return;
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
/* The picture proves that the player is no longer where the reserved step
 * starts. No input was sent, so somebody else moved it. */
static int moved_off(const NG2Controller *p,const NG2Scene *scene){
    NG2Motion seen;
    return view_motion(p,&p->stand,scene,p->command.direction,&seen)&&(seen.kind==NG2_MOVED||seen.dx||seen.dy);
}
/* TEST178, the one rule of a reserved step that is not sent yet (it replaces
 * the ones of TEST065-176, one per kind of changed reading): the step stays
 * as long as the newest picture plans the same press and proves no movement;
 * otherwise it is taken back and planned again from the newest picture
 * (unsent_withdraw162).  It is sent only on a picture that shows the same
 * place (zero image motion against the newest picture of it). */
static int step_stands(const NG2Controller *p,const NG2Scene *scene,NG2Decision *latest){
    return p->before.state==NG2_FLOOR&&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_UNKNOWN
        &&choose_step(p,scene,latest)&&same_press(latest,&p->command_choice)&&!moved_off(p,scene);
}
static int step_planned(const NG2Controller *p,const NG2Scene *scene,NG2Decision *latest){
    NG2Motion still;
    return step_stands(p,scene,latest)&&same_place(p,&p->stand,scene,p->command.direction,&still);
}
static void record_change(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    int mask,int changed_tiles,int changed_protected,int allowed,int validation);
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
    change->replan_count=cycle?0:0+(validation==NG2_REVALIDATE_INITIAL_ALLOWED);
    change->replan_allowed=allowed;
    detail->command_id=change->command_id;detail->source_capture_id=change->source_capture_id;
    detail->observed_capture_id=id;detail->validation=validation;
    detail->continuous_count=cycle?0:allowed;
    detail->chain_count=cycle?0:0+allowed;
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
    uint64_t source=p->command.source_capture_id;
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
    if(p)p->motions=(NG2MotionMemory *)calloc(1,sizeof(NG2MotionMemory));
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
static int credit_unit_move(NG2Controller *p,const NG2Scene *before,const NG2Scene *scene,
    int direction,const NG2Motion *motion,const NG2ControllerEvent *e,uint64_t end){
    NG2Entrance entered;
    if(motion->kind!=NG2_MOVED||motion->dx!=dx[direction]||motion->dy!=dy[direction]){
        finish(p,end,NG2_REASON_MOVEMENT);return 0;
    }
    if(ng2_entered_gate(before,scene,direction,p->s.x,p->s.y,motion->kind,&entered))p->entrance=entered;
    p->s.x+=motion->dx;p->s.y+=motion->dy;++p->s.moves;

    if(p->s.x < -16||p->s.x>16||p->s.y < -16||p->s.y>16){finish(p,end,NG2_REASON_LIMIT);return 0;}
    if(p->visits[(p->s.y+16)*33+p->s.x+16]<UINT16_MAX)++p->visits[(p->s.y+16)*33+p->s.x+16];
    p->s.lead_confirmed=1;p->latest_verified_ns=p->observe_now;
    if(!p->s.first_move_ns&&e)p->s.first_move_ns=e->begin_ns;
    return 1;
}
/* What the sent step did, read against either picture of the place it was
 * sent from: the newest one before the input (`stand`), and the one it was planned on.
 * In either the camera may still have settled, and lights and enemies differ
 * with every beat.  That nothing happened is proven by the first alone.  At
 * the last look, a full beat after the first, the camera has settled; only
 * the sent step itself is taken from the settled reading. */
static void step_motion(const NG2Controller *p,const NG2Scene *scene,int d,int last,NG2Motion *motion){
    const NG2Scene *from[2]={&p->stand,&p->before};int i,settled;
    for(settled=0;settled<=last;++settled)for(i=0;i<2;++i)
        if(settled?ng2_motion_settled(from[i],scene,d,motion)&&motion->kind==NG2_MOVED&&motion->dx==dx[d]&&motion->dy==dy[d]
            :view_motion(p,from[i],scene,d,motion)&&motion->kind!=NG2_MOTION_UNKNOWN&&motion->kind!=NG2_TWEEN
                &&(!i||motion->kind!=NG2_BLOCKED))return;
    motion->kind=NG2_MOTION_UNKNOWN;motion->dx=motion->dy=0;
}
static void resolve_move(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,uint64_t end){
    NG2Motion motion;NG2Decision decision;NG2ControllerEvent *e=event(p);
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
    step_motion(p,scene,direction,p->motion_wait.attempts==MOTION_ASSESSMENTS-1,&motion);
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
    }else if(motion.kind==NG2_DOOR_OPENED||motion.kind==NG2_TERRAIN_OPENED){
        if(motion.kind==NG2_DOOR_OPENED)++p->s.door_changes;else ++p->s.terrain_changes;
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
    }else if(motion.kind==NG2_BLOCKED&&p->mouth_press162&&p->mouth_press162==p->command.id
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
    restart_yield_invalidate(p);
    if(p->cycle.pending&&p->cycle.state==NG2_CYCLE_ASSESS&&!p->cycle_assessing)p->cycle_late_worker=1;
    p->look_again=0;
    freeze_stop_detail(p,now,reason,NULL);p->handoff_fault=1;
    if(p->upper.active){p->upper.stage=6;p->upper.valid=0;}
    if(p->s.input_state==1&&(p->command.kind==NG2_ACTION_MOVE||p->command.kind==NG2_ACTION_RESTART))
        not_sent(p,now,reason);
    p->cycle_partial_credit=p->cycle_full_framing=p->cycle_refresh_safe=0;p->cycle.pending=0;p->cycle.status=status;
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
static int cycle_score(double score,double lower){return isfinite(score)&&score>=lower&&score<=1.000001;}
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
/* Policy3 uses an observed lower gold structure, not glyph or merchant
 * identity. Recompute it from the immutable source Scene; the worker's numeric
 * gold count alone is never authority. The unseen top/corner remains unknown. */
static int cycle_structural_cell(int pixel,int origin,int *cell){
    int delta=pixel-origin,value=delta/36,remainder=delta%36;
    if(remainder==18||remainder==-18)return 0;
    if(remainder>18)++value;else if(remainder<-18)--value;
    *cell=value;return 1;
}
/* Independent own-anchor and numeric verification of the price-unused
 * layout. No old price-dependent policy is normalized into this proof. */
static int cycle_price_independent_word122(const NG2RingSlot *slot){
    if(slot->word_present<0||slot->word_present>1||!cycle_score(slot->word_iou,0.0)
       ||!cycle_score(slot->word_coverage,0.0))return 0;
    if(slot->word_present)return cycle_box(slot->word_box);
    return slot->word_iou==0.0&&slot->word_coverage==0.0&&cycle_zero_box(slot->word_box);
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
static int cycle_exact_item_protection(const NG2Scene *scene);
/* TEST155: the frame the goods are bound on stands for the frame that
 * resolved the step before it. The bind waits for a frame that has not moved
 * since the one before, so it can be a later frame than the step's own. The
 * step is still the bound prefix (no input since), so the player stands
 * where the step's frame showed. One rule for every check that ties a step
 * to the bound frame. Without the still-frame rule (host tests of earlier
 * rules) the bound frame is the step's own frame. */
static int step_frame155(const NG2ControllerEvent *e,uint64_t prefix,uint64_t bound){
    return e->observed_capture_id&&e->command.id==prefix
        &&e->observed_capture_id<=bound;
}
/* The last input before event `before` that was really sent; a reservation
 * that was never begun is not an input. */
static const NG2ControllerEvent *last_sent(const NG2Controller *p,int before){
    while(--before>=0)if(p->events[before].begin_ns)return &p->events[before];
    return NULL;
}
/* The way the player came to the judged view: the step into the shop, the
 * opening of its door, or the step after that opening whose result no
 * picture showed. Where the player stands is proved by the caller from the
 * judged view alone. */
static int cycle_full_history(const NG2Controller *p,int *direction){
    const NG2ControllerEvent *latest=last_sent(p,(int)p->event_count),*opened;int d;
    if(!latest||!p->s.door_changes||!p->s.lead_confirmed||level_moves(p)<=0)return 0;
    d=latest->command.direction;
    if(latest->command.id!=p->s.last_completed_id||latest->outcome!=2||!latest->end_ns
        ||!latest->observed_capture_id||latest->command.kind!=NG2_ACTION_MOVE
        ||(d!=NG2_LEFT&&d!=NG2_RIGHT&&d!=NG2_UP)
        ||latest->end_ns>p->cycle.capture_start_ns||!step_frame155(latest,p->cycle.prefix,p->cycle.capture_id))return 0;
    *direction=d;
    if(latest->motion==NG2_MOVED)return latest->dx==dx[d]&&latest->dy==dy[d];
    if(latest->dx||latest->dy)return 0;
    if(latest->motion==NG2_DOOR_OPENED)return 1;
    if(latest->motion!=NG2_MOTION_UNKNOWN)return 0;
    opened=last_sent(p,(int)(latest-p->events));
    return opened&&opened->outcome==2&&opened->end_ns&&opened->command.kind==NG2_ACTION_MOVE
        &&opened->command.direction==d&&opened->motion==NG2_DOOR_OPENED&&!opened->dx&&!opened->dy
        &&opened->observed_capture_id&&opened->end_ns<=latest->begin_ns
        &&opened->observed_capture_id<=latest->command.source_capture_id;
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
/* The step up through a door toward goods in full view: every good and its
 * surroundings stay inside the picture after the step. */
static int cycle_full_up_layout(const NG2Scene *scene,const NG2RingResult *result){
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
/* The shape of what was read, for the step taken with the row in full view:
 * every row and every single good stays inside the central viewport after
 * the step. A single good may keep an outer margin that the edge already
 * cuts (TEST109). */
static int cycle_full_result_fits(const NG2RingResult *result,int d){
    int r,k;
    for(r=0;r<result->row_count;++r){
        const NG2RingRow *row=&result->rows[r];
        if(row->left<112||row->left>712||row->sy<20||row->sy>299
            ||!cycle_full_roi(row->left-112,row->sy-20,row->left+184,row->sy+52,d))return 0;
        for(k=0;k<3;++k)
            if(row->slots[k].cx!=row->left+36*k||row->slots[k].sy!=row->sy
                ||!cycle_full_slot(&row->slots[k],d))return 0;
    }
    for(k=0;k<result->partial_count;++k)
        if(!cycle_full_slot(&result->partial[k],d)&&!cycle_full_opening_edge_slot(&result->partial[k],d))return 0;
    return 1;
}
/* The holding PAUSE of this judgement, reserved and never begun. */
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
/* Nothing is reserved, or only the holding PAUSE that was never begun. */
static int cycle_unsent(const NG2Controller *p){
    return p->s.input_state?cycle_data_prepared_pause(p):!p->cycle_pause_attempted;
}
/* The judgement needs the live picture again: its unsent PAUSE goes. */
static void cycle_unpause(NG2Controller *p,uint64_t now){
    not_sent(p,now,NG2_REASON_GOODS);p->cycle_pause_attempted=0;
}
/* One step toward goods in full view that could not be read. */
static int cycle_full_admit(const NG2Controller *p,const NG2RingResult *result,NG2Decision *choice){
    int d,k;
    if(p->cycle_full_spent||p->cycle_full_framing||p->cycle.partial||!p->cycle.full_seen||p->upper.active
        ||p->cycle.candidate_latched||p->cycle_restart_unproved||p->cycle_storage_error
        ||!cycle_unsent(p)||p->finish_requested||p->s.terminal||!p->cycle.capture_id
        ||p->cycle.prefix!=p->s.last_completed_id||p->last_observed_prefix!=p->cycle.prefix
        ||!cycle_full_history(p,&d)||!cycle_full_local_proof(&p->cycle_anchor,d)
        ||result->outcome!=NG2_RING_UNKNOWN||result->coverage!=NG2_RING_COVERAGE_INCOMPLETE
        ||result->row_count<1||result->partial_safe_no_positive
        ||!(d==NG2_UP?cycle_full_up_layout(&p->cycle_anchor,result):cycle_full_result_fits(result,d)))return 0;
    /* The step is taken to see the goods better: no offer lies behind the
     * player. With the goods behind (the door cell on the way out) a lit
     * floor ahead is not a reason to walk on. An offer in the player's own
     * column is not behind (the view before the door, TEST108). */
    if(d!=NG2_UP)for(k=0;k<NG2_TILE_COUNT;++k)if(p->cycle_anchor.tiles[k]==NG2_TILE_ITEM){
        int cx=448+36*(k%23-11),cy=207+36*(k/23-5);
        if((k%23-11)*dx[d]<0||!cycle_full_roi(cx-78,cy-86,cx+78,cy+61,d))return 0;
    }
    memset(choice,0,sizeof(*choice));choice->direction=d;choice->reason=5;
    choice->target_x=dx[d];choice->target_y=dy[d];choice->obstacle=NG2_TILE_FLOOR;
    return 1;
}
/* The one rule of that step (TEST178): from the same place (zero image motion
 * against the judged view) it goes on as long as the newest picture shows the
 * same step. A picture that does not only waits; nothing is sent on it. */
static int cycle_full_step_view(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    memset(motion,0,sizeof(*motion));
    if(!cycle_full_local_proof(scene,p->cycle_full_choice.direction))return NG2_REVALIDATE_ROUTE;
    return same_place(p,&p->cycle_anchor,scene,p->cycle_full_choice.direction,motion)?NG2_REVALIDATE_NONE:NG2_REVALIDATE_MOTION;
}
/* The one rule of a step granted toward goods partly in view (FR-154-DOORWAY-STEP,
 * the user 2026-12-15 and 2026-12-17, for every such step since TEST178): from
 * the same place (zero image motion against the judged view) the step goes on
 * as long as the newest picture plans the same step. What else reads
 * differently is no reason to wait: the goods are judged again after the
 * move, from nearer. A FULL row still latches at once. */
static int cycle_partial_comparison(const NG2Controller *p,const NG2Scene *scene,NG2Motion *motion){
    NG2Decision latest;NG2Motion still={0};
    if(motion)memset(motion,0,sizeof(*motion));
    if(!p->cycle_choice_valid||p->cycle.candidate_latched||!cycle_partial_choice(p,scene,&latest)
        ||!same_press(&p->cycle_choice,&latest))return NG2_REVALIDATE_ROUTE;
    if(!view_motion(p,&p->cycle_anchor,scene,latest.direction,&still))return NG2_REVALIDATE_MOTION;
    if(motion)*motion=still;
    return still.kind==NG2_BLOCKED&&!still.dx&&!still.dy?NG2_REVALIDATE_NONE:NG2_REVALIDATE_MOTION;
}
static int cycle_partial_relation(const NG2Controller *p,const NG2Scene *scene){
    return cycle_partial_comparison(p,scene,NULL)==NG2_REVALIDATE_NONE;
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
    return p->cycle.partial&&!p->cycle.full_seen
        &&!p->cycle.candidate_latched&&!p->cycle_restart_unproved&&!p->cycle_pause_attempted
        &&!p->cycle_storage_error&&!p->s.input_state&&p->s.lead_confirmed&&level_moves(p)>0
        &&p->s.last_completed_id==p->cycle.prefix&&p->last_observed_prefix==p->cycle.prefix
        &&p->cycle_choice_valid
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
    if(p->upper.active)horizon=minimum(horizon,p->upper.parent);
    p->cycle.continuation_deadline_ns=horizon;
    if(!p->cycle.partial){memcpy(p->restart_fingerprint,scene->fingerprint,48);p->restart_baseline_valid=1;}
}
static void cycle_latch(NG2Controller *p,const NG2Scene *scene,uint64_t now){
    uint64_t level=p->cycle.level_id,job=p->cycle.job_id+1;
    int completed=p->cycle.completed_shops,sticky=p->cycle.candidate_latched;
    int search_restart=p->cycle.state==NG2_CYCLE_SEARCH&&p->command.kind==NG2_ACTION_RESTART
        &&(p->s.input_state==2||p->s.input_state==3);
    memset(&p->cycle,0,sizeof(p->cycle));p->cycle.abi_version=1;p->cycle.struct_size=sizeof(p->cycle);
    p->cycle.level_id=level;p->cycle.job_id=job;p->cycle.completed_shops=completed;
    p->cycle.candidate_latched=sticky;p->cycle.state=NG2_CYCLE_HOLD;p->cycle.pending=1;
    p->cycle.partial=scene->goods==NG2_GOODS_PARTIAL;p->cycle.full_seen=scene->goods==NG2_GOODS_VISIBLE;
    p->cycle.hold_started_ns=now;p->cycle_pause_attempted=p->cycle_storage_error=0;
    p->cycle_partial_credit=p->cycle_queued_valid=p->cycle_choice_valid=p->cycle_refresh_safe=0;
    p->cycle_rejection_recorded=0;p->cycle_full_framing=0;
    p->look_again=0;
    p->cycle_search_restart=search_restart;p->cycle_restart_unproved=0;
    not_sent(p,now,NG2_REASON_GOODS);clear_slots(p);
    p->passage_wait_kind=0;p->restart_intent=0;
    p->crack_leave164=0; /* TEST164: goods in view are judged first. */
    /* A first goods frame may also be the first visual RESTART response.
     * Keep that original baseline until the current ACK prefix is admitted. */
    if(!search_restart)p->restart_pending=p->restart_baseline_valid=0;
    p->proof_deadline=p->proof_capture_id=0;p->proof_reacquire=p->visual_phase_failed=0;
    p->s.phase=NG2_PHASE_FINISH;p->s.reason=NG2_REASON_GOODS;
    if(p->cycle.full_seen)p->s.goods=1;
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
/* TEST155 (FR-155-STILL-FRAME): after the last MOVE this frame may be a
 * goods source: that step resolved and a still frame has been seen. */
static int still_ready155(const NG2Controller *p,const NG2Scene *scene){
    return !p->step_unsettled155&&!p->finish_requested&&p->s.input_state==0&&scene->state==NG2_FLOOR;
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
        &&same_place(p,&p->cycle_anchor,latest,direction,&still);
}
static void route_retire162(NG2Controller *p,uint64_t now,int reason){
    not_sent(p,now,reason);clear_slots(p);
    memset(&p->command,0,sizeof(p->command));p->s.current_command_id=0;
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
/* The one rule of a second look (TEST178; FR-111, FR-163-LATE-RETAKE,
 * FR-172-RETAKE-WORKER-TIME, TEST118, TEST124): a judgement that ran out of
 * time, or that read "unknown" with nothing positive and no step left toward
 * the goods, says nothing about the goods. The next picture from the same
 * place is judged instead, at most twice in a level and inside the bounds of
 * the first judgement. An unsent PAUSE is given back; a begun one, a
 * candidate, or a decided restart ends the looking.
 * `drained`: no worker holds the old picture any more. */
static int look_wait(NG2Controller *p,uint64_t now,int drained,int status){
    if(p->restart_yield.s.pending||p->initial_restart.stage==NG2_INITIAL_VETO||!p->cycle.capture_id
        ||p->cycle.candidate_latched||p->cycle_restart_unproved||!cycle_unsent(p)
        ||p->cycle_storage_error||p->cycle.durable_ns||p->cycle.intent_ns||p->cycle.pause_capture_id
        ||p->finish_requested||p->s.terminal||(p->upper.active&&p->upper.stage!=5)||p->cycle_full_framing
        ||(p->irregular.enabled&&p->irregular.stage!=NG2_IRREGULAR_IDLE)
        ||p->cycle_looks>=2||now>p->cycle.continuation_deadline_ns||p->upper_projection124.armed
        ||p->cycle.prefix!=p->s.last_completed_id||p->last_observed_prefix!=p->cycle.prefix
        ||p->cycle_anchor.state!=NG2_FLOOR||p->cycle_anchor.goods==NG2_GOODS_UNKNOWN)return 0;
    p->look_again=1;
    if(!drained)return 1; /* The running worker keeps its picture until it returns. */
    cycle_unpause(p,now);
    p->cycle.pending=0;p->cycle.status=status;p->cycle.outcome=NG2_RING_UNKNOWN;
    p->cycle.assessment_ns=now;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;
    p->cycle_queued_valid=0;
    p->cycle.queued_capture_id=p->cycle.queued_capture_start_ns=p->cycle.queued_prefix=0;
    return 1;
}
static int look_unknown(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    return result->outcome==NG2_RING_UNKNOWN&&entry_result_safe(result)
        &&!cycle_result_positive_hint(result)&&look_wait(p,now,1,NG2_RING_OK);
}
static int upper_admit(NG2Controller *p,const NG2RingResult *result,uint64_t now){
    NG2Decision choice;int i,variant;uint64_t base,allocated,period=0,independent,first;
    if(p->upper.active||p->cycle_full_spent||p->cycle_full_framing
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
    NG2Motion still={0};int seen=p->cycle.full_seen,d=upper_direction(p);
    if(!d)d=NG2_DOWN;
    if(!upper_observed_world124(p,scene)||(bridge&&(!same_place(p,&p->cycle_anchor,scene,d,&still)))){
        p->upper.valid=0;if(p->upper_projection124.used)p->upper_projection124.invalid=1;
    }
    cycle_latch(p,scene,now);cycle_bind(p,scene,id,start,prefix);
    p->cycle.hold_started_ns=p->upper.hold;p->cycle_sync_deadline=minimum(p->cycle_sync_deadline,p->upper.sync);
    p->cycle.continuation_deadline_ns=minimum(p->cycle.continuation_deadline_ns,p->upper.parent);
    p->cycle.full_seen|=seen;p->upper.job=p->cycle.job_id;p->upper.capture=id;p->upper.prefix=prefix;
    p->upper.stage=5;p->look_bridge=bridge;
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
        ||now>p->upper.parent||p->upper.inputs>=p->upper.steps){
        if(!look_unknown(p,result,now))upper_hold(p);
        return 1;
    }
    p->upper.stage=1;p->cycle.state=NG2_CYCLE_OBSERVE_MORE;p->cycle.release_after_ns=now;return 1;
}
/* The one rule of a step toward the goods (TEST178), for this route: from the
 * same place (zero image motion against the judged view) the step goes on as
 * long as the newest picture shows its cell as floor in the route's world. */
static int upper_step_view(const NG2Controller *p,const NG2Scene *scene){
    return upper_identity(p)&&upper_floor(p,scene)&&route_zero162(p,scene,upper_direction(p));
}
static int upper_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,uint64_t start,
                          uint64_t end,uint64_t prefix,uint64_t now){
    int d;
    if(!p->upper.active||p->upper.stage>=6)return 0;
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
    if(id<=p->cycle.capture_id)return 1;
    if(!p->upper.rebound&&scene->state==NG2_FLOOR&&scene->goods==NG2_GOODS_VISIBLE
        &&p->cycle_anchor.goods!=NG2_GOODS_VISIBLE){
        /* The goods came into full view: they are judged before any step. */
        if(p->s.input_state==1)not_sent(p,now,NG2_REASON_GOODS);
        clear_slots(p);++p->upper.rebound;upper_bind(p,scene,id,start,prefix,now,1);return 1;
    }
    if(!upper_step_view(p,scene)){
        /* Nothing is sent on this picture; the route's parent ends the wait. */
        if(p->upper.stage==3&&route_unsent162(p,p->upper.issued))route_retire162(p,now,NG2_REASON_SCREEN);
        clear_slots(p);p->upper.stage=1;return 1;
    }
    if(p->upper.stage==1){
        clear_slots(p);p->upper.stage=2;p->proof_capture_id=id;
        p->s.reason=NG2_REASON_NONE;p->s.phase=NG2_PHASE_SYNC;p->recovery.mode=NG2_RECOVERY_POST_MOVE;
        p->sync_ns=p->latest_verified_ns;
        if(p->upper.sync>=12*SECOND)p->sync_ns=minimum(p->sync_ns,p->upper.sync-12*SECOND);
    }
    add_sample(p,scene,id,start,end);return 1;
}

/* A new judgement of the same goods, inside the bounds of the first one. */
static void cycle_rebind(NG2Controller *p,const NG2Scene *source,uint64_t id,uint64_t start,
    uint64_t prefix,uint64_t commit,uint64_t hold,uint64_t sync,uint64_t horizon){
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
        &&same_place(p,&p->still_last155,scene,d,&m))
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
    if(p->cycle_full_framing==4){
        /* The step was sent: its result first, then the first still picture
         * is judged inside the bounds the first judgement had. */
        if(!p->still_wait155){
            NG2ControllerEvent *e=event(p);int d=p->cycle_full_choice.direction;
            uint64_t hold=p->cycle.hold_started_ns,sync=p->cycle_sync_deadline,horizon=p->cycle.continuation_deadline_ns;
            if(p->s.input_state==3&&p->command.kind==NG2_ACTION_MOVE)resolve_move(p,scene,id,start,end);
            if(p->finish_requested||p->s.input_state||!e||e->motion!=NG2_MOVED||e->dx!=dx[d]||e->dy!=dy[d])return 1;
            p->still_wait155=4;p->still_hold155=hold;p->still_sync155=sync;p->still_horizon155=horizon;
        }
        if(still_ready155(p,scene)){
            p->still_wait155=0;
            cycle_rebind(p,scene,id,start,prefix,commit,p->still_hold155,p->still_sync155,p->still_horizon155);
        }
        return 1;
    }
    if(p->cycle_full_framing){
        NG2Motion still;int validation;
        if(commit>p->cycle.continuation_deadline_ns||prefix!=p->cycle.prefix||p->s.input_state>1){
            int late=commit>p->cycle.continuation_deadline_ns;
            diagnostic_comparison(p,id,late?NG2_REVALIDATE_TIMING:NG2_REVALIDATE_STATE,NULL);
            cycle_failure(p,commit,late?NG2_RING_DEADLINE:NG2_RING_KERNEL,late?NG2_REASON_LATE:NG2_REASON_SCREEN);return 1;
        }
        if(id<=p->cycle.capture_id||start<p->cycle.release_after_ns)return 1;
        validation=cycle_full_step_view(p,scene,&still);
        diagnostic_comparison(p,id,validation,&still);
        if(validation){
            cycle_record_rejection(p,scene,id,validation);
            route_retire162(p,commit,NG2_REASON_SCREEN);p->cycle_full_framing=1;return 1;
        }
        if(p->cycle_full_framing==1){
            clear_slots(p);p->cycle_full_framing=2;p->proof_capture_id=id;
            p->s.reason=NG2_REASON_NONE;p->s.phase=NG2_PHASE_SYNC;
            p->recovery.mode=NG2_RECOVERY_POST_MOVE;p->sync_ns=p->latest_verified_ns;
            if(p->cycle_sync_deadline>=12*SECOND)
                p->sync_ns=minimum(p->sync_ns,p->cycle_sync_deadline-12*SECOND);
        }
        add_sample(p,scene,id,start,end);return 1;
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
            event(p)->observed_capture_id=id;
            resolve_move(p,scene,id,start,end);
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
        if(actual_gold(scene))walk_begins(p,end);
        cycle_bind(p,scene,id,start,prefix);
    }
    if(p->cycle.state==NG2_CYCLE_OBSERVE_MORE&&start>=p->cycle.release_after_ns){
        NG2Motion motion;int validation;
        if(p->s.input_state||p->cycle.full_seen||p->cycle.candidate_latched
            ||commit>p->cycle.continuation_deadline_ns
            ||(!p->s.lead_confirmed&&level_inputs(p))){
            diagnostic_comparison(p,id,commit>p->cycle.continuation_deadline_ns?
                NG2_REVALIDATE_TIMING:NG2_REVALIDATE_STATE,NULL);
            cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);
        }else if((validation=cycle_partial_comparison(p,scene,&motion))!=NG2_REVALIDATE_NONE){
            diagnostic_comparison(p,id,validation,&motion);
            cycle_record_rejection(p,scene,id,validation);
            if(!partial_wait162(p,scene,commit,validation))
                cycle_failure(p,commit,NG2_RING_KERNEL,NG2_REASON_SCREEN);
        }else{
            diagnostic_comparison(p,id,NG2_REVALIDATE_NONE,&motion);
            cycle_partial_release(p,scene,id,start,end,prefix);
        }
    }
    if(cycle_holding(p))p->s.phase=NG2_PHASE_FINISH;
    return 1;
}
/* Every picture waits here until one shows the goods from the same place;
 * the bound of the first judgement ends the wait (cycle_tick). */
static int look_observe(NG2Controller *p,const NG2Scene *scene,uint64_t id,
    uint64_t start,uint64_t end,uint64_t prefix,uint64_t now){
    NG2Motion still={0};
    if(!p->look_again||p->cycle.pending)return 0;
    cycle_scene(p,scene,id,start,end,prefix);
    if(p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->s.input_state||prefix!=p->cycle.prefix
        ||now>p->cycle.continuation_deadline_ns){
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 1;
    }
    if(id<=p->cycle.capture_id||start<=p->cycle.capture_start_ns||now>start+CYCLE_CAPTURE_BUDGET
        ||scene->state!=NG2_FLOOR||scene->goods==NG2_GOODS_UNKNOWN
        ||!same_place(p,&p->cycle_anchor,scene,NG2_LEFT,&still))return 1;
    p->look_again=0;++p->cycle_looks;
    if(p->upper.active)upper_bind(p,scene,id,start,prefix,now,p->look_bridge);
    else cycle_rebind(p,scene,id,start,prefix,now,p->cycle.hold_started_ns,p->cycle_sync_deadline,p->cycle.continuation_deadline_ns);
    /* The picture was compared, so its age says nothing (FR-172): the bound
     * of the first judgement and the worker's own time stay. */
    p->cycle.deadline_ns=p->cycle.continuation_deadline_ns;
    return 1;
}
static int impl_cycle_worker_begin(NG2Controller *p,uint64_t job,uint64_t capture,uint64_t prefix,uint64_t now){
    if(p&&p->irregular.enabled&&p->irregular.stage!=NG2_IRREGULAR_IDLE
        &&!(p->irregular.stage==NG2_IRREGULAR_OUTCOME&&p->irregular.outcome_ns))return 0;
    if(!cycle_current(p,job,now)||!p->cycle.pending||p->cycle.state!=NG2_CYCLE_HOLD
        ||!capture||capture!=p->cycle.capture_id||prefix!=p->cycle.prefix)return 0;
    p->last_now=now;
    if(now>p->cycle.deadline_ns){
        if(!look_wait(p,now,1,NG2_RING_DEADLINE))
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
    int late=p&&p->cycle_enabled&&p->cycle_late_worker&&job&&job==p->cycle.job_id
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
            if(look_wait(p,now,1,NG2_RING_DEADLINE))return 1;
        }
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);return 1;
    }
    p->look_again=0;
    if(result->status!=NG2_RING_OK){cycle_failure(p,now,(int)result->status,NG2_REASON_CAPTURE);return 1;}
    if(result->outcome==NG2_RING_NEGATIVE&&!cycle_visible_witness147(p,result)){
        cycle_failure(p,now,NG2_RING_INVALID,NG2_REASON_GEOMETRY);return 1;
    }
    p->cycle.pending=0;p->cycle_refresh_safe=0;p->cycle.status=NG2_RING_OK;p->cycle.outcome=(int)result->outcome;
    p->cycle.coverage=(int)result->coverage;p->cycle.assessment_ns=now;
    if(result->outcome==NG2_RING_TARGET||result->outcome==NG2_RING_CANDIDATE){
        restart_yield_invalidate(p);
        p->cycle.candidate_latched=1;p->cycle_queued_valid=0;
        p->cycle_full_framing=0;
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
    if(upper_assess(p,result,now))return 1;
    if(cycle_full_admit(p,result,&p->cycle_full_choice)){
        cycle_unpause(p,now);p->cycle_full_spent=1;p->cycle_full_framing=1;
        p->cycle_full_old_ordinal=last_sent(p,(int)p->event_count)->command.ordinal;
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
    if(look_unknown(p,result,now))return 1;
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
    p->cycle_pause_attempted=p->cycle_storage_error=p->cycle_partial_credit=p->cycle_queued_valid=0;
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
                                  uint64_t start,uint64_t prefix){
    if(p->irregular_goods_id||scene->state!=NG2_FLOOR||scene->goods==NG2_GOODS_UNKNOWN)return;
    p->irregular_goods=*scene;p->irregular_goods_id=id;p->irregular_goods_start=start;
    p->irregular_goods_prefix=prefix;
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
    p->irregular_goods_id=p->irregular_goods_start=p->irregular_goods_prefix=0;
    p->irregular_restart_ui=0;
    memcpy(p->irregular_baseline,p->irregular_live.fingerprint,48);
    p->irregular_ring_pending=p->cycle.pending!=0;
    p->irregular_ring_job=p->cycle.job_id;p->irregular_ring_capture=p->cycle.capture_id;
    p->irregular_ring_prefix=p->cycle.prefix;p->irregular_ring_deadline=p->cycle.deadline_ns;
    p->irregular.stage=p->irregular_ring_pending?NG2_IRREGULAR_QUIESCE:NG2_IRREGULAR_CHECKPOINT;
    not_sent(p,now,NG2_REASON_SCREEN);if(p->s.input_state==3)end_visual_wait(p);
    clear_slots(p);clear_model(p);
    p->proof_capture_id=p->proof_deadline=p->preparation_epoch=0;p->cycle_partial_credit=0;
    p->cycle_full_framing=0;
    p->passage_wait_kind=0;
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
        p->irregular_first_command=p->command.id;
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
        irregular_keep_goods(p,scene,id,start,prefix);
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
            irregular_keep_goods(p,scene,id,start,prefix);return 1;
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
    NG2Scene skip_view;
    if(!p)return -1;
    if(p->s.terminal)return 0;
    if(!valid_time(commit)||commit<end||commit<p->last_now)return -1;
    p->observe_now=commit;
    ++p->s.capture_count;
    if(!id||!valid_time(start)||!valid_time(end)||end<=start||start<p->s.started_ns||(start<p->last_now&&p->last_now-start>FRESH)||id<=p->seen_id
        ||(p->seen_id&&(start<=p->seen_start||end<=p->seen_end))){++p->s.discarded_frames;return 0;}
    p->seen_id=id;p->seen_start=start;p->seen_end=end;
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
        if(!p->upper.active&&!cycle_holding(p)
            &&!(view_late(p,prefix,stable)&&initial_restart_cleared(p,scene,prefix))&&(scene->goods==NG2_GOODS_VISIBLE
            ||(partial&&!p->cycle_partial_credit&&!draining_partial))){cycle_latch(p,scene,commit);
        }
        if(!p->upper.active&&cycle_holding(p)&&scene->goods==NG2_GOODS_VISIBLE){p->cycle.full_seen=1;p->s.goods=1;}
    }
    if((p->s.input_state==1)&&p->command.kind==NG2_ACTION_MOVE)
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
    if(!p->finish_requested&&look_observe(p,scene,id,start,end,prefix,commit))return 1;
    if(!p->finish_requested&&upper_observe(p,scene,id,start,end,prefix,commit))return 1;
    if(cycle_holding(p)&&!p->finish_requested)
        return cycle_observe_hold(p,scene,id,start,end,prefix,commit);
    if(p->cycle_enabled&&p->cycle_partial_credit&&!p->finish_requested){
        NG2Motion motion={0};int validation;
        if(prefix!=p->cycle_credit_prefix)validation=NG2_REVALIDATE_STATE;
        else if(commit>p->cycle.continuation_deadline_ns)validation=NG2_REVALIDATE_TIMING;
        else validation=cycle_partial_comparison(p,scene,&motion);
        diagnostic_comparison(p,id,validation,&motion);
        if(validation!=NG2_REVALIDATE_NONE){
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
        &&!(p->s.input_state==3&&p->command.kind==NG2_ACTION_RESTART)){
        /* An uncertain floor cannot keep old skip authority. A PAUSE UI's
         * UNKNOWN gold is normal; an ACK-known RESTART keeps its own proof. */
        if(uncertain_gold_frame(p,scene,id,start,end,commit)){
            ++p->s.discarded_frames;return 0;}
        if(first_view_again(p,scene,id,start,end))initial_wait=1;
        else finish(p,end,NG2_REASON_SCREEN);
        mask=0;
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
    if(p->passage_active&&!p->finish_requested){
        if((scene->goods==NG2_GOODS_PARTIAL||passage_goods_protected(scene))&&!actual_gold(scene))
            finish(p,end,NG2_REASON_PARTIAL_GOODS);
        else if(p->passage_wait_kind){update_passage_wait(p,scene,id,start,end,commit);mask=0;}
        else if(p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE){
            NG2Motion still;NG2Decision latest;
            /* Gold in view is a new plan: the passage waits for it below. */
            if(!actual_gold(scene)&&step_stands(p,scene,&latest)){p->command_choice=latest;mask=0;}
            else if(scene->state==NG2_FLOOR
                &&(actual_gold(scene)||passage_floor(scene))
                &&same_place(p,&p->stand,scene,p->command.direction,&still)){
                begin_passage_wait(p,scene,id,start,end,commit,
                    actual_gold(scene)?PASSAGE_WAIT_GOLD:PASSAGE_WAIT_ROUTE);mask=0;
            }else {
                if(!first_view_again(p,scene,id,start,end)){
                    not_sent(p,end,NG2_REASON_SCREEN);finish(p,end,NG2_REASON_SCREEN);
                }
                mask=0;
            }
        }
    }
    if(p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE&&!p->finish_requested&&!p->passage_wait_kind){
        NG2Decision latest;
        if(!step_stands(p,scene,&latest)){
            if(mask)record_change(p,scene,id,mask,changed_tiles,changed_protected,0,NG2_REVALIDATE_ROUTE);
            if(!moved_off(p,scene)||!first_view_again(p,scene,id,start,end)){
                not_sent(p,commit,NG2_REASON_SCREEN);finish(p,commit,NG2_REASON_SCREEN);
            }
        }else p->command_choice=latest;
    }
    /* `stand` is the newest picture of the place a reserved step is sent from. */
    if(p->s.input_state==1&&p->command.kind==NG2_ACTION_MOVE){NG2Motion still;
        if(same_place(p,&p->stand,scene,p->command.direction,&still))p->stand=*scene;}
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
    update_passage_progress(p,scene,id,start,end,commit);
    if(!p->finish_requested&&!p->crack_leave164&&scene->state==NG2_FLOOR
        &&p->s.input_state!=3)add_sample(p,scene,id,start,end);
    if(p->beat_failed&&!p->finish_requested
        &&!(p->s.input_state==3&&p->command.kind==NG2_ACTION_MOVE)&&!p->proof_deadline)
        finish(p,commit,NG2_REASON_BEAT);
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
static int unsent_withdraw162(NG2Controller *p,uint64_t now,int reason){
    const NG2Scene *latest=p->observing162?p->observing162:&p->scene;
    NG2ControllerEvent *e=p->event_count?&p->events[p->event_count-1]:NULL;
    int reserved,retired,partial;
    if((reason!=NG2_REASON_SCREEN&&reason!=NG2_REASON_LATE&&reason!=NG2_REASON_CAPTURE))return 0;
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
        &&(e->reason==reason);
    if((!reserved&&!retired)||(reason==NG2_REASON_CAPTURE&&now<=p->command.deadline_ns))return 0;
    partial=p->cycle_partial_credit&&p->cycle.state==NG2_CYCLE_SEARCH
        &&p->s.last_completed_id==p->cycle_credit_prefix&&now<=p->cycle.continuation_deadline_ns;
    if(p->upper.active||p->cycle_full_framing||(p->cycle_partial_credit&&!partial)||p->cycle.pending||p->passage_wait_kind)return 0;
    if(p->before.state!=NG2_FLOOR||latest->state!=NG2_FLOOR
        ||p->before.goods!=(partial?NG2_GOODS_PARTIAL:NG2_GOODS_UNKNOWN)
        ||(!partial&&latest->goods!=NG2_GOODS_UNKNOWN)
        ||tile(&p->before,0,0)!=NG2_TILE_FLOOR||tile(latest,0,0)!=NG2_TILE_FLOOR
        ||moved_off(p,latest)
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
    return unsent_withdraw162(p,now,reason);
}
/* TEST162, the step toward goods partly in view: a still frame that fails
 * the partial relation is not used.  A reserved step is withdrawn, no step is
 * sent on that frame (BEGIN re-checks the relation on it), and the wait ends
 * with a frame that passes or with the continuation deadline.  The frame
 * must keep the goods evidence of the judged view. */
static int partial_wait162(NG2Controller *p,const NG2Scene *scene,uint64_t now,int validation){
    NG2Motion still;int d=p->cycle_choice.direction;
    memset(&still,0,sizeof(still));
    if(validation==NG2_REVALIDATE_STATE||validation==NG2_REVALIDATE_TIMING
        ||p->s.terminal||p->finish_requested||p->cycle.pending
        ||(p->cycle.state!=NG2_CYCLE_SEARCH&&(p->cycle.state!=NG2_CYCLE_OBSERVE_MORE||p->s.input_state))
        ||p->cycle_full_framing||p->s.input_state>1
        ||!p->cycle_choice_valid||d<1||d>4
        ||p->cycle_anchor.state!=NG2_FLOOR||scene->state!=NG2_FLOOR
        ||p->cycle_anchor.goods!=NG2_GOODS_PARTIAL||!same_place(p,&p->cycle_anchor,scene,d,&still))return 0;
    return p->s.input_state==0||unsent_replan162(p,now,NG2_REASON_SCREEN);
}
static int reserve(NG2Controller *p,uint64_t now,int kind,int direction,uint64_t target,NG2Command *out){
    NG2ControllerEvent *e;uint64_t deadline,horizon,tail;
    uint64_t inherited_sync_deadline=0;
    /* TEST162: a step under the partial-goods credit is reserved only on a
     * frame that passes the relation its send re-checks (impl_begin), so the
     * wait of partial_wait162 issues nothing that could not be sent. */
    if(kind==NG2_ACTION_MOVE&&p->cycle_partial_credit&&!cycle_partial_relation(p,&p->scene))return 0;
    if(p->restart_yield.s.pending&&kind!=NG2_ACTION_PAUSE){restart_yield_invalidate(p);return 0;}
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
    if(kind==NG2_ACTION_MOVE&&(p->cycle_partial_credit||p->cycle_full_framing||p->upper.active))horizon=minimum(horizon,p->cycle.continuation_deadline_ns);
    /* Preserve the original target-plus-50ms and actual-send-plus-lead-plus-
     * 50ms contract. Tighten the main ticket; never spend a 10ms allowance
     * beyond image, phase, walk, or session validity. */
    if(horizon<tail||p->command.not_before_ns>horizon-tail){finish(p,now,NG2_REASON_STALE);return 0;}
    deadline=kind==NG2_ACTION_MOVE?p->command.not_before_ns+10000000:now+SECOND;
    if(kind==NG2_ACTION_MOVE&&initial_slot_active(p))deadline=minimum(deadline,p->initial_slot_deadline);
    if(kind==NG2_ACTION_MOVE&&p->recovery_slot_target)deadline=minimum(deadline,p->recovery_slot_deadline);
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
    if(kind==NG2_ACTION_MOVE&&p->upper.active)
        p->command.ordinal=maximum(p->command.ordinal,p->upper.ordinal+1);
    if(kind==NG2_ACTION_MOVE&&!p->s.lead_confirmed
        &&tile(&p->scene,dx[direction],dy[direction])!=NG2_TILE_FLOOR)p->command.ordinal=0;
    p->command.x=kind==NG2_ACTION_RESUME?297:kind==NG2_ACTION_RESTART?144:kind==NG2_ACTION_PAUSE?390:
        direction==NG2_UP?290:direction==NG2_DOWN?124:207;
    p->command.y=kind==NG2_ACTION_MOVE?(direction==NG2_LEFT?49:838):448;
    p->before=p->stand=p->scene;p->command_period=kind==NG2_ACTION_MOVE&&initial_slot_active(p)?p->initial_slot_period:
        kind==NG2_ACTION_MOVE&&p->recovery_slot_target?p->recovery_slot_period:p->model.period_ns;
    if(kind==NG2_ACTION_MOVE&&!p->initial_ticket_valid){
        p->initial_ticket=p->command;p->initial_period=p->command_period;p->initial_ticket_valid=1;
    }
    if(kind==NG2_ACTION_MOVE){
        uint64_t next,wait_horizon=minimum(p->command.source_start_ns+FRESH,p->command.phase_sample_ns+FRESH);
        if(p->command.target_ns>=NS_LIMIT-p->command_period){finish(p,now,NG2_REASON_SESSION);return 0;}
        next=p->command.target_ns+p->command_period;
        if(next<p->s.lead_ns||next-p->s.lead_ns>=NS_LIMIT-10000000){finish(p,now,NG2_REASON_SESSION);return 0;}
        wait_horizon=minimum(wait_horizon,p->s.walk_started_ns+45*SECOND);
        wait_horizon=minimum(wait_horizon,session_bound(p));
        if(p->cycle_partial_credit||p->cycle_full_framing||p->upper.active)wait_horizon=minimum(wait_horizon,p->cycle.continuation_deadline_ns);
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
        if(!level_inputs(p))p->initial_visual_deadline=p->motion_wait.deadline_ns;
        p->recovery.schedule_deadline_ns=p->schedule_deadline;
        p->recovery.visual_deadline_ns=p->motion_wait.deadline_ns;p->recovery.ack_ns=0;
        p->visual_phase_failed=0;
    }
    /* A command ID is unique within this controller. Only a qualified
     * continuous reissue keeps the opaque identity of its logical MOVE. */
    if(kind==NG2_ACTION_MOVE&&p->s.lead_confirmed&&p->s.moves>0){
        p->preparation_epoch=p->command.id;
    }else p->preparation_epoch=0;
    if(kind==NG2_ACTION_PAUSE)bind_clear_handoff_pause(p,now);
    p->s.input_state=1;p->s.current_command_id=p->command.id;
    e=&p->events[p->event_count++];memset(e,0,sizeof(*e));e->command=p->command;
    if(kind==NG2_ACTION_MOVE){
        p->recovery.mode=NG2_RECOVERY_NORMAL;clear_recovery_slot(p);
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
/* Select and publish one new physical beat after a verified action. This is
 * not a retry of its old issued ticket, and never bypasses preparation. */
static int prepare_recovery_slot(NG2Controller *p,uint64_t now){
    uint64_t aligned,target,next,horizon,tail=p->s.lead_ns+50000000;
    if(p->recovery.mode!=NG2_RECOVERY_POST_MOVE)return 1;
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
        if(!target||target>=NS_LIMIT-p->model.period_ns){finish(p,now,NG2_REASON_SESSION);return 0;}
        next=target+p->model.period_ns;
        if(next<p->s.lead_ns||next-p->s.lead_ns>=NS_LIMIT-10000000){finish(p,now,NG2_REASON_SESSION);return 0;}
        horizon=minimum(p->s.last_capture_start_ns+FRESH,p->model.last_ns+FRESH);
        horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);
        horizon=minimum(horizon,session_bound(p));
        if(horizon<tail||target-p->s.lead_ns>horizon-tail){finish(p,now,NG2_REASON_STALE);return 0;}
        p->recovery_slot_target=target;p->recovery_slot_not_before=target-p->s.lead_ns;
        p->recovery_slot_period=p->model.period_ns;
        p->recovery_slot_deadline=minimum(p->recovery_slot_not_before+10000000,horizon-tail);
        p->recovery_slot_schedule=minimum(next-p->s.lead_ns+10000000,horizon);
        p->recovery_slot_visual=horizon;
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
        ||p->s.input_state||p->s.current_command_id||p->proof_reacquire||p->visual_phase_failed||p->beat_failed
        ||p->passage_wait_kind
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
/* TEST162: the route's reserved step missed its send window or its send
 * was refused.  The newest accepted frame is still the route's place, so the
 * step is withdrawn and the route waits for a passing frame (stage 1). */
static int route_withdraw162(NG2Controller *p,uint64_t now,int reason){
    if(!p->have_scene||p->s.terminal||p->finish_requested||p->cycle.pending)return 0;
    if(p->upper.active&&p->upper.stage==3){
        if(!route_unsent162(p,p->upper.issued)||now>p->upper.parent)return 0;
        route_retire162(p,now,reason);p->upper.stage=1;return 1;
    }
    if(p->cycle_full_framing==3){
        if(!route_unsent162(p,p->command.id)||now>p->cycle.continuation_deadline_ns)return 0;
        route_retire162(p,now,reason);p->cycle_full_framing=1;return 1;
    }
    return 0;
}
static int upper_tick(NG2Controller *p,uint64_t now,NG2Command *out){
    int d;
    if(!p->upper.active||p->upper.stage>=6)return -2;
    /* The frozen parent bounds MOVE, not the normal worker's data budget. */
    if(p->cycle.pending){
        if(now>p->cycle.deadline_ns&&!look_wait(p,now,p->cycle.worker_started_ns==0,NG2_RING_DEADLINE))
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
    if(!prepare_recovery_slot(p,now))return 0;
    if(!upper_budget(p,now,p->recovery_slot_target)){upper_hold(p);return 0;}
    d=upper_direction(p);memset(&p->command_choice,0,sizeof(p->command_choice));
    p->command_choice.direction=d;p->command_choice.reason=5;
    p->command_choice.target_x=dx[d];p->command_choice.target_y=dy[d];p->command_choice.obstacle=NG2_TILE_FLOOR;
    if(reserve(p,now,NG2_ACTION_MOVE,d,p->recovery_slot_target,out)==1){
        p->upper.stage=3;p->upper.issued=out->id;p->upper.ordinal=out->ordinal;return 1;
    }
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
        if(p->cycle.capture_id&&look_wait(p,now,p->cycle.worker_started_ns==0,NG2_RING_DEADLINE))return 0;
        cycle_failure(p,now,p->cycle.capture_id?NG2_RING_DEADLINE:NG2_RING_KERNEL,
            p->cycle.capture_id?NG2_REASON_LATE:NG2_REASON_CAPTURE);
    }
    if(p->cycle.state==NG2_CYCLE_OBSERVE_MORE&&now>p->cycle.continuation_deadline_ns)
        cycle_failure(p,now,NG2_RING_DEADLINE,NG2_REASON_LATE);
    /* A second look keeps the live picture until it is answered. */
    if(p->cycle.pending&&p->cycle_looks)return 0;
    if(p->s.input_state==1){
        if(now<=p->command.deadline_ns||route_withdraw162(p,now,NG2_REASON_LATE))return 0;
        not_sent(p,now,NG2_REASON_LATE);cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_LATE);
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
        if(now>p->cycle.continuation_deadline_ns||p->s.inputs>=16){
            cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_LIMIT);return 0;}
        if(!fresh(p,now)||p->last_observed_prefix!=p->cycle.prefix)return 0;
        if(!prepare_recovery_slot(p,now))return 0;
        p->command_choice=p->cycle_full_choice;
        if(reserve(p,now,NG2_ACTION_MOVE,p->cycle_full_choice.direction,p->recovery_slot_target,out)==1){
            p->cycle_full_framing=3;return 1;}
        return 0;
    }
    if(p->cycle.next_floor_capture_id&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART)return 0;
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
    if(p->restart_yield.s.enabled&&!p->restart_yield.s.initial_pause_seen){
        if(now-p->s.started_ns>=TRANSITION)terminal(p,now,NG2_REASON_SCREEN);
        return 0;
    }
    {int handled=restart_yield_tick(p,now,out);if(handled!=-2)return handled;}
    if(p->restart_yield.s.enabled&&!p->restart_yield.s.invalid&&p->cycle.state==NG2_CYCLE_NEGATIVE_RESTART
        &&p->cycle.next_floor_capture_id)return 0; /* Durable outcome has no UI authority yet. */
    {int handled=irregular_tick(p,now,out);if(handled!=-2)return handled;}
    if(p->s.input_state==2||p->s.input_state==4)return 0;
    {int handled=initial_restart_tick(p,now,out);if(handled!=-2)return handled;}
    if(p->upper.active&&!p->finish_requested){int handled=upper_tick(p,now,out);if(handled!= -2)return handled;}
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
            not_sent(p,now,NG2_REASON_LATE);finish(p,now,NG2_REASON_LATE);
            if(!p->finish_requested)return 0; /* TEST162: withdrawn */
        }
        else return 0;
    }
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
        if(p->proof_reacquire||p->visual_phase_failed||p->beat_failed||!ng2_beat_model_valid(&p->model)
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
    if(p->initial_view_pending){
        /* A first view that does not settle ends at the state-transition limit. */
        if(now>=p->initial_view_start&&now-p->initial_view_start>=TRANSITION)finish(p,now,NG2_REASON_SCREEN);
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
    if(p->s.inputs>=16){finish(p,now,NG2_REASON_LIMIT);return 0;}
    if(p->scene.gold_state==NG2_GOLD_EDGE_DOWN
        &&(level_inputs(p)||level_moves(p)||p->s.lead_confirmed||!edge_floor(&p->scene))){
        finish(p,now,NG2_REASON_NO_PATH);return 0;
    }
    if(!choose_step(p,&p->scene,&choice)){
        finish(p,now,choice.reason==2?NG2_REASON_PARTIAL_GOODS:NG2_REASON_NO_PATH);return 0;}
    if(p->have_anchor&&!p->s.lead_confirmed&&(!same_gold(&p->retune_anchor,&p->scene)||choice.direction!=p->retune_direction
        ||!safe_step(p,&p->scene,choice.direction))){finish(p,now,NG2_REASON_MOVEMENT);return 0;}
    if(p->recovery.mode==NG2_RECOVERY_POST_MOVE){
        p->s.next_target_ns=p->recovery_slot_target;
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
    if(!p->s.next_target_ns){finish(p,now,NG2_REASON_BEAT);return 0;}  /* TEST163: the next frame decides. */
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
            ||!cycle_partial_relation(p,&p->scene)))reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->cycle_full_framing){
        NG2Motion still={0};
        if(p->cycle_full_framing!=3||p->s.last_completed_id!=p->cycle.prefix
            ||now>p->cycle.continuation_deadline_ns||cycle_full_step_view(p,&p->scene,&still)
            ||!same_press(&p->command_choice,&p->cycle_full_choice))reason=NG2_REASON_SCREEN;
    }
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->upper.active){
        if(p->upper.stage!=3||p->upper.inputs>=p->upper.steps||p->command.id!=p->upper.issued
            ||p->command.direction!=upper_direction(p)||now>p->upper.parent
            ||!upper_budget(p,now,p->command.target_ns)||!upper_step_view(p,&p->scene))reason=NG2_REASON_SCREEN;
    }
    if(!reason&&p->command.kind==NG2_ACTION_PAUSE&&!pause_ui_ready(p,now))reason=NG2_REASON_SCREEN;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->passage_release_proof_id
        &&p->model_capture_id<p->passage_release_proof_id)reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&!p->cycle_partial_credit&&!p->cycle_full_framing&&!p->upper.active){
        NG2Decision latest;
        if(p->initial_view_pending||p->passage_wait_kind
            ||!step_planned(p,&p->scene,&latest))reason=NG2_REASON_SCREEN;
    }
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
    if(p->command.kind==NG2_ACTION_MOVE&&p->cycle_full_framing)horizon=minimum(horizon,p->cycle.continuation_deadline_ns);
    if(p->command.kind==NG2_ACTION_MOVE&&p->upper.active)horizon=minimum(horizon,p->upper.parent);
    if(!reason&&(horizon<tail||now>horizon-tail||now>=NS_LIMIT-tail))reason=NG2_REASON_STALE;
    if(!reason&&(now<p->command.not_before_ns||now>p->command.deadline_ns))reason=NG2_REASON_LATE;
    if(!reason&&(now<p->command.source_start_ns||now-p->command.source_start_ns>FRESH))reason=NG2_REASON_STALE;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&((p->s.goods&&p->cycle_full_framing!=3&&!(p->upper.active&&p->upper.stage==3))||p->finish_requested))reason=NG2_REASON_GOODS;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&(now<p->command.phase_sample_ns||now-p->command.phase_sample_ns>FRESH
        ||!ng2_beat_model_valid(&p->model)||p->beat_failed))reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&initial_slot_active(p)
        &&!corrected(p,p->initial_slot_target,p->initial_slot_period,&aligned))reason=NG2_REASON_BEAT;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&p->command_sync_deadline
        &&!corrected(p,p->command.target_ns,p->command_period,&aligned))reason=NG2_REASON_BEAT;
    if(!reason&&now-p->s.started_ns>=180*SECOND)reason=NG2_REASON_SESSION;
    if(!reason&&p->command.kind==NG2_ACTION_MOVE&&(p->s.inputs>=16||now-p->s.walk_started_ns>=45*SECOND))reason=NG2_REASON_LIMIT;
    if((reason==NG2_REASON_SCREEN||reason==NG2_REASON_LATE)&&p->command.kind==NG2_ACTION_MOVE
        &&route_withdraw162(p,now,reason)){p->last_now=maximum(p->last_now,now);return 0;}
    if(reason){not_sent(p,now,reason);if(reason==NG2_REASON_FOREGROUND||reason==NG2_REASON_LOCKED||reason==NG2_REASON_OWNER_PAUSED)terminal(p,now,reason);
        else {finish(p,now,reason);}
        return 0;}
    if(p->command.kind==NG2_ACTION_MOVE&&p->cycle_partial_credit){
        p->cycle_partial_credit=0;p->cycle_consumed_prefix=p->s.last_completed_id;
    }
    if(p->command.kind==NG2_ACTION_MOVE&&p->cycle_full_framing==3){
        p->cycle_full_framing=4;
    }
    if(p->command.kind==NG2_ACTION_MOVE&&p->upper.active){
        if(!p->upper.inputs)upper_refreeze158(p);
        ++p->upper.inputs;p->upper.stage=4;
    }
    p->preparation_epoch=0;
    if(p->command.kind==NG2_ACTION_MOVE){p->passage_release_proof_id=0;
        p->irregular_lead_before=p->s.lead_confirmed;irregular_clear_first(p);}
    if(p->command.kind==NG2_ACTION_MOVE&&p->passage_active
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
    p->last_now=maximum(p->last_now,now);p->s.input_state=2;e=event(p);e->begin_ns=now;e->outcome=1;
    if(p->command.kind==NG2_ACTION_MOVE)p->step_unsettled155=id;
    p->still_wait155=0;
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
        if(unsent_withdraw162(p,now,NG2_REASON_CAPTURE))return 1;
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
        ||p->scene.state!=NG2_FLOOR||p->s.inputs>=16
        ||p->last_observed_prefix!=p->s.last_completed_id)return 0;
    if(now<p->last_now||now<p->s.started_ns||now<p->s.walk_started_ns
        ||now<p->s.last_capture_end_ns||now<p->command.source_start_ns||now<p->command.phase_sample_ns
        ||now<p->model.last_ns||now>p->command.deadline_ns||now>p->motion_wait.deadline_ns
        ||(p->command_sync_deadline&&now>=p->command_sync_deadline)
        ||p->command.not_before_ns>p->command.deadline_ns
        ||!ng2_beat_model_valid(&p->model)||p->beat_failed
        ||now-p->model.last_ns>FRESH
        ||!corrected(p,p->command.target_ns,p->command_period,&aligned))return 0;
    horizon=minimum(p->command.source_start_ns+FRESH,p->command.phase_sample_ns+FRESH);
    horizon=minimum(horizon,p->s.walk_started_ns+45*SECOND);horizon=minimum(horizon,session_bound(p));tail=p->s.lead_ns+50000000;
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
    p->proof_reacquire=p->visual_phase_failed=0;
    p->recovery.mode=NG2_RECOVERY_NORMAL;p->have_anchor=0;p->motion_wait.active=0;
    p->passage_active=0;p->passage_bit=-1;p->passage_wait_kind=0;p->passage_wait_deadline=0;
    p->passage_pending=0;
    p->passage_unlocalized_gold=0;
    p->initial_view_pending=0;
    p->pause_wait_ns177=0;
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
    if(!p||p->s.terminal||p->finish_requested||p->crack_leave164||p->crack_count164>=CRACK_CAP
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
        ||p->upper.active
        ||p->cycle_full_framing||p->cycle_partial_credit
        ||p->restart_yield.s.pending||irregular_active(p)||(p->irregular.enabled&&p->irregular_death_wait))return 0;
    /* The restart budget of the run is spent: the level is played on. */
    if(p->s.restarts>=restart_budget(p))return 0;
    taken=&p->crack164[p->crack_count164++];memset(taken,0,sizeof(*taken));
    taken->abi_version=1;taken->struct_size=sizeof(*taken);
    taken->valid=1;taken->kind=kind;taken->x=x;taken->y=y;taken->score=score;
    taken->phase=p->s.phase;taken->capture_id=capture;taken->prefix=prefix;taken->at_ns=now;
    crack_leave(p,now);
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
