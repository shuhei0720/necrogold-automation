/* NG-G2 bounded native controller. All times are device monotonic nanoseconds.
 * One caller serializes core calls; cancellation is also checked by the Swift
 * main ticket before synth. No core pointer is shared with status/cancel RPCs. */
#ifndef NG2_CONTROLLER_H
#define NG2_CONTROLLER_H
#include "NG2Core.h"
#include "NG2Ring.h"
typedef struct NG2Controller NG2Controller;
enum { NG2_ACTION_NONE=0, NG2_ACTION_RESUME=1, NG2_ACTION_PAUSE=2,
       NG2_ACTION_RESTART=3, NG2_ACTION_MOVE=4, NG2_ACTION_DEATH_CONTINUE=5 };
enum { NG2_PHASE_SEARCH=0, NG2_PHASE_FLOOR=1, NG2_PHASE_PAUSE=2,
       NG2_PHASE_RESTART=3, NG2_PHASE_SYNC=4, NG2_PHASE_WALK=5,
       NG2_PHASE_FINISH=6, NG2_PHASE_DONE=7 };
enum { NG2_REASON_NONE=0, NG2_REASON_GOODS=1, NG2_REASON_CANCELLED=2,
       NG2_REASON_FOREGROUND=3, NG2_REASON_LOCKED=4, NG2_REASON_OWNER_PAUSED=5,
       NG2_REASON_CAPTURE=6, NG2_REASON_STALE=7, NG2_REASON_BEAT=8,
       NG2_REASON_LATE=9, NG2_REASON_MOVEMENT=10, NG2_REASON_UNKNOWN_INPUT=11,
       NG2_REASON_NO_PATH=12, NG2_REASON_PARTIAL_GOODS=13, NG2_REASON_LIMIT=14,
       NG2_REASON_SESSION=15, NG2_REASON_RESTART=16, NG2_REASON_SCREEN=17,
       NG2_REASON_GENERATION=18, NG2_REASON_HEARTBEAT=19, NG2_REASON_GEOMETRY=20,
       NG2_REASON_CRACK=21 };
typedef struct {
    uint64_t id, ordinal, target_ns, not_before_ns, deadline_ns;
    uint64_t source_capture_id, source_start_ns, phase_sample_ns;
    int32_t kind, direction, x, y;
} NG2Command;
typedef struct {
    uint32_t abi_version, struct_size;
    int32_t phase, reason, terminal, goods, paused, input_state;
    int32_t inputs, moves, door_changes, terrain_changes, restarts, x, y, lead_confirmed;
    uint64_t started_ns, walk_started_ns, ended_ns, first_move_ns;
    uint64_t last_capture_id, last_capture_start_ns, last_capture_end_ns;
    uint64_t last_completed_id, current_command_id, last_ordinal, next_target_ns, lead_ns;
    uint64_t capture_count, accepted_frames, discarded_frames, beat_period_ns;
} NG2ControllerStatus;
typedef struct {
    NG2Command command;
    uint64_t begin_ns, end_ns, observed_capture_id;
    int32_t outcome, reason, motion, dx, dy;
} NG2ControllerEvent;
/* Bounded TEST045 diagnostics, separate from the existing status/event ABI. */
typedef struct {
    uint64_t command_id, source_capture_id, observed_capture_id, target_ns, deadline_ns;
    int32_t change_mask, changed_tiles, changed_protected, state_before, state_after;
    int32_t goods_before, goods_after, replan_count, replan_allowed;
} NG2ControllerSceneChange;
/* TEST051 bounded companion rows. Both queries retain first1/latest2 in the
 * same order, without changing any existing public struct layout. Cell deltas
 * are the first four distinct row-major changed coordinates: x=-11..11,
 * y=-5..4, tiles=0..6, protected=0..1. cell_count=0..4 and omitted_cells=0..226
 * count their union (sum<=230). Counters include the current allowance and
 * are bounded at continuous_count<=8 / chain_count<=2. */
enum { NG2_REVALIDATE_NONE=0, NG2_REVALIDATE_INITIAL_ALLOWED=1,
       NG2_REVALIDATE_CONTINUOUS_ALLOWED=2, NG2_REVALIDATE_INITIAL_REJECTED=3,
       NG2_REVALIDATE_STATE=4, NG2_REVALIDATE_BUDGET=5,
       NG2_REVALIDATE_TIMING=6, NG2_REVALIDATE_FLOOR=7,
       NG2_REVALIDATE_GOLD=8, NG2_REVALIDATE_PROTECTED=9,
       NG2_REVALIDATE_ROUTE=10, NG2_REVALIDATE_MOTION=11,
       NG2_REVALIDATE_FRESH_ALLOWED=12 };
typedef struct {
    int32_t x, y, tile_before, tile_after, protected_before, protected_after;
} NG2ControllerCellChange;
typedef struct {
    uint64_t command_id, source_capture_id, observed_capture_id;
    int32_t validation, continuous_count, chain_count, cell_count, omitted_cells;
    NG2ControllerCellChange cells[4];
} NG2ControllerSceneDetail;
/* TEST046 visual confirmation, separate from the status/event ABI. The latest
 * MOVE remains queryable after active becomes zero. active is always 0 or 1. */
typedef struct {
    uint64_t command_id, source_capture_id, last_capture_id, deadline_ns;
    int32_t attempts, last_motion, active;
} NG2ControllerMotionWait;
/* TEST054: one row per successful ACK MOVE, at most16. An observed ID of0
 * means no eligible motion assessment yet; selected_capture_id always names
 * a before image, while observed_capture_id names the after image. */
typedef struct {
    uint64_t command_id, authority_capture_id, reference_capture_id;
    uint64_t reference_start_ns, reference_prefix, observed_capture_id;
    int32_t reference_eligible, primary_motion, fallback_attempted, fallback_motion;
    uint64_t selected_capture_id;
    int32_t selected_motion;
} NG2ControllerMotionReference;
enum {
    NG2_RECOVERY_NORMAL=0,
    NG2_RECOVERY_INITIAL=1,
    NG2_RECOVERY_POST_MOVE=2
};
enum {
    NG2_RECOVERY_TRACK=1,
    NG2_RECOVERY_ALIGNMENT=2,
    NG2_RECOVERY_MODEL_STALE=3,
    NG2_RECOVERY_PREPARATION=4,
    NG2_RECOVERY_UNSENT_DEADLINE=5,
    NG2_RECOVERY_VISUAL_SCHEDULE=6,
    NG2_RECOVERY_VISUAL_PHASE=7,
    NG2_RECOVERY_SYNC_BUDGET=8
};
enum {
    NG2_RECOVERY_CAPTURE_END=1,
    NG2_RECOVERY_ACTUAL_TICK=2,
    NG2_RECOVERY_ACTUAL_COMMIT=3
};

/* Immutable diagnostic snapshot taken BEFORE resetting the model/samples.
 * `sample_count` is the raw snapshot count (0..13), not model.sample_count.
 * This POD field guides the separate samples query; it is not a wire key.
 */
typedef struct {
    uint64_t sequence, episode_id, at_ns, capture_id, command_id;
    uint64_t abandoned_target_ns, sync_deadline_ns;
    NG2BeatModel model;
    int32_t reason, clock, sample_count;
} NG2ControllerRecoveryTrace;

/* `record_count` counts ALL records, `dropped_records` counts overwritten
 * snapshots, so retained_count=min(record_count,2) and
 * dropped_records=record_count-retained_count. Initial bytes are all zero.
 * records[0] is the first snapshot. records[1] is latest if record_count>=2.
 * One coherent getter returns both records/model snapshots on controlQueue.
 */
typedef struct {
    uint64_t initial_reacquisitions, post_move_reacquisitions, episode_id;
    uint64_t schedule_deadline_ns, visual_deadline_ns, ack_ns;
    uint64_t record_count, dropped_records;
    int32_t mode;
    NG2ControllerRecoveryTrace records[2];
} NG2ControllerRecoveryStatus;

/* TEST094 companion ABI. Existing Status/Event/Scene layouts are unchanged.
 * These states belong only to normal-1-1-cycle-v1; old finish/terminal latches
 * are never cleared. A classified image is evidence, not a later UI ticket. */
enum { NG2_CYCLE_SEARCH=0, NG2_CYCLE_HOLD=1, NG2_CYCLE_ASSESS=2,
       NG2_CYCLE_OBSERVE_MORE=3, NG2_CYCLE_NEGATIVE_PAUSE=4,
       NG2_CYCLE_NEGATIVE_PERSIST=5, NG2_CYCLE_NEGATIVE_RESTART=6,
       NG2_CYCLE_HELD=7, NG2_CYCLE_DONE=8 };
typedef struct {
    uint32_t abi_version, struct_size;
    int32_t state, outcome, status, coverage, partial, pending, completed_shops;
    int32_t candidate_latched, full_seen, reserved;
    uint64_t level_id, job_id, capture_id, capture_start_ns, prefix, deadline_ns;
    uint64_t hold_started_ns, worker_started_ns, assessment_ns, durable_ns;
    uint64_t pause_source_capture_id, pause_capture_id, restart_command_id;
    uint64_t next_floor_capture_id, intent_ns, outcome_ns, release_after_ns;
    uint64_t continuation_deadline_ns;
    uint64_t queued_capture_id, queued_capture_start_ns, queued_prefix;
} NG2ControllerCycleStatus;

/* Explicit opt-in companion. Existing Scene/Status/Event/CycleStatus retain
 * their layouts and old profiles never obtain kind5 authority. */
enum { NG2_IRREGULAR_NONE=0, NG2_IRREGULAR_STALLED=1, NG2_IRREGULAR_DEATH=2 };
enum { NG2_IRREGULAR_IDLE=0, NG2_IRREGULAR_QUIESCE=1, NG2_IRREGULAR_CHECKPOINT=2,
       NG2_IRREGULAR_PAUSE=3, NG2_IRREGULAR_DEATH_CONTINUE=4, NG2_IRREGULAR_WAIT_MENU=5,
       NG2_IRREGULAR_RESTART_READY=6, NG2_IRREGULAR_WAIT_RESTART=7,
       NG2_IRREGULAR_OUTCOME=8, NG2_IRREGULAR_HELD=9 };
enum { NG2_IRREGULAR_HOLD_NONE=0, NG2_IRREGULAR_MENU_UNRECOGNIZED=1,
       NG2_IRREGULAR_DEADLINE=2, NG2_IRREGULAR_STORAGE=3,
       NG2_IRREGULAR_CANDIDATE=4, NG2_IRREGULAR_UNKNOWN_INPUT=5,
       NG2_IRREGULAR_INVALID_UI=6, NG2_IRREGULAR_CLASSIFICATION=7,
       NG2_IRREGULAR_BASELINE_UNAVAILABLE=8, NG2_IRREGULAR_LIMIT=9,
       NG2_IRREGULAR_CONTROL_INVALID=10 };
typedef struct {
    uint32_t abi_version,struct_size;
    int32_t enabled,kind,stage,held_reason,episodes;
    uint64_t episode_id,trigger_capture_id,before_capture_id,live_baseline_capture_id,prefix;
    uint64_t trigger_ns,parent_deadline_ns,proof_capture_id;
    uint64_t continue_command_id,continue_capture_id,pause_capture_id;
    uint64_t restart_command_id,next_floor_capture_id;
    uint64_t durable_ns,continue_intent_ns,continue_outcome_ns;
    uint64_t restart_intent_ns,outcome_ns;
} NG2ControllerIrregularStatus;
int ng2_controller_enable_irregular(NG2Controller *);
void ng2_controller_observe_irregular_at(NG2Controller *,const NG2Scene *,
    const NG2IrregularObservation *,uint64_t id,uint64_t start,uint64_t end,
    uint64_t prefix,int32_t stable,uint64_t commit_ns);
int ng2_controller_irregular_status(const NG2Controller *,NG2ControllerIrregularStatus *);
int ng2_controller_irregular_ring_settled(NG2Controller *,uint64_t episode,
    uint64_t job,uint64_t source_capture,uint64_t prefix,const NG2RingResult *,uint64_t now);
int ng2_controller_irregular_durable(NG2Controller *,uint64_t episode,
    uint64_t trigger_capture,uint64_t prefix,uint64_t now);
int ng2_controller_irregular_intent_commit(NG2Controller *,uint64_t episode,
    uint64_t command,uint64_t source_capture,uint64_t prefix,uint64_t now);
int ng2_controller_irregular_outcome_commit(NG2Controller *,uint64_t episode,
    int32_t action_kind,uint64_t command,uint64_t capture,uint64_t prefix,uint64_t now);
int ng2_controller_irregular_storage_failed(NG2Controller *,uint64_t episode,uint64_t now);

/* TEST099 read-only companions. No existing public layout or input contract
 * changes. A live stop snapshot may name a wait anchor before valid becomes1. */
enum { NG2_STOP_NONE=0, NG2_STOP_GENERIC=1, NG2_STOP_PASSAGE_WAIT=2,
       NG2_STOP_CYCLE_OBSERVE=3, NG2_STOP_CYCLE_CREDIT=4 };
typedef struct {
    uint32_t abi_version, struct_size;
    int32_t valid, stage, reason, wait_kind, passage_bit, passage_unlocalized_gold;
    int32_t x, y, validation, motion_kind, motion_dx, motion_dy;
    uint32_t passage_pending, passage_unresolved;
    uint64_t at_ns, source_capture_id, observed_capture_id, anchor_capture_id;
    uint64_t prefix, deadline_ns, last_comparison_capture_id;
} NG2ControllerStopDetail;
enum { NG2_HANDOFF_NONE=0, NG2_HANDOFF_NEGATIVE_LIMIT=1, NG2_HANDOFF_CLEAR_SEARCH_LIMIT=2,
       NG2_HANDOFF_RESTARTED_BUDGET=3 };
typedef struct {
    uint32_t abi_version, struct_size;
    int32_t kind, allowed, reason, reserved;
    uint64_t qualified_ns, source_capture_id, source_prefix, pause_capture_id, completed_prefix;
} NG2ControllerHandoff;
void ng2_controller_stop_detail(const NG2Controller *, NG2ControllerStopDetail *out);
void ng2_controller_handoff(const NG2Controller *, NG2ControllerHandoff *out);

/* Explicit TEST112 opt-in. Existing POD layouts and cumulative budgets stay
 * unchanged. Runtime's real capture/worker drain is separate from C readiness.
 * Only controlQueue may call these after its owner/generation gate. */
typedef struct {
    uint32_t abi_version, struct_size;
    int32_t enabled, pending, invalid, ready;
    int32_t goods_processed, needs_goods, permitted, initial_pause_seen;
    uint64_t old_job_id, restart_command_id, new_floor_capture_id, new_floor_start_ns;
    uint64_t prefix, level_id, parent_deadline_ns, goods_capture_id, goods_start_ns;
    uint64_t source_capture_id, source_start_ns, source_prefix;
} NG2ControllerRestartYieldStatus;
int ng2_controller_enable_restart_yield(NG2Controller *);
void ng2_controller_restart_yield_status(const NG2Controller *, uint64_t now,
    NG2ControllerRestartYieldStatus *out);
int ng2_controller_restart_yield_ready(const NG2Controller *, uint64_t now);
/* DATA-only original goods; never install an older scene as a UI source. */
int ng2_controller_restart_yield_goods(NG2Controller *, const NG2Scene *,
    uint64_t capture_id, uint64_t start_ns, uint64_t end_ns, uint64_t prefix, uint64_t now);
/* A one-source quiescence permit. Any later FLOOR observation revokes it;
 * independent PAUSE confirmation instead completes the held boundary. */
int ng2_controller_restart_yield_permit(NG2Controller *, uint64_t capture_id,
    uint64_t start_ns, uint64_t prefix, uint64_t now);

/* TEST116 trusted native campaign boundary. Existing POD layouts and old
 * paused handoff authority remain unchanged. Runtime alone supplies a child
 * FLOOR bootstrap after its sealed predecessor and real callback drains. */
typedef struct {
    uint32_t abi_version, struct_size;
    int32_t enabled, successor_floor, qualified, reserved;
    uint64_t root_deadline_ns, qualified_ns, parent_deadline_ns, old_job_id;
    uint64_t restart_command_id, new_floor_capture_id;
    uint64_t source_capture_id, source_start_ns, source_prefix;
} NG2ControllerContinuousStatus;
int ng2_controller_enable_continuous(NG2Controller *, int32_t successor_floor,
    uint64_t root_deadline_ns);
/* Fresh irregular root only, configured after continuous/finite-yield mode.
 * One explicit first UI restart; no changed-world or negative-shop credit. */
int ng2_controller_enable_initial_restart(NG2Controller *);
/* DATA-only end, never a UI command or a reusable old handoff. */
int ng2_controller_continuous_finish(NG2Controller *, uint64_t capture_id,
    uint64_t start_ns, uint64_t prefix, uint64_t now);
void ng2_controller_continuous_status(const NG2Controller *, NG2ControllerContinuousStatus *out);

/* Defaults: 16 directions, 12 restarts (48 in the campaign profile, TEST166),
 * 45s walking, 180s session. */
NG2Controller *ng2_controller_create(uint64_t now);
NG2Controller *ng2_controller_create_cycle(uint64_t now);
void ng2_controller_destroy(NG2Controller *controller);
void ng2_controller_cycle_status(const NG2Controller *, NG2ControllerCycleStatus *out);
/* Admission tightens the adoption deadline to min(capture+150ms, now+100ms).
 * Caller checks owner/run/generation/SHA at the same serial cancellation gate. */
int ng2_controller_cycle_worker_begin(NG2Controller *, uint64_t job_id,
    uint64_t capture_id, uint64_t prefix, uint64_t now);
int ng2_controller_cycle_assess(NG2Controller *, uint64_t job_id,
    uint64_t capture_id, uint64_t prefix, uint64_t now, const NG2RingResult *);
/* The writer commits raw evidence and canonical records before granting
 * checkpoint/intent/outcome durability. None of these methods sends input. */
int ng2_controller_cycle_durable(NG2Controller *, uint64_t job_id,
    uint64_t capture_id, uint64_t prefix, uint64_t now);
int ng2_controller_cycle_intent_commit(NG2Controller *, uint64_t job_id,
    uint64_t command_id, uint64_t source_capture_id, uint64_t prefix, uint64_t now);
int ng2_controller_cycle_outcome_commit(NG2Controller *, uint64_t job_id,
    uint64_t floor_capture_id, uint64_t prefix, uint64_t now);
int ng2_controller_cycle_fail(NG2Controller *, uint64_t job_id, uint64_t now, int32_t reason);
/* Storage failure cannot truthfully become durable. It permanently forbids
 * RESTART and permits stopping only after the holding PAUSE (or old guards). */
int ng2_controller_cycle_storage_failed(NG2Controller *, uint64_t job_id, uint64_t now);
/* stable=1 only if capture saw the same completed prefix and no inflight UI
 * command at both boundaries. Scene bytes are copied before returning. */
int ng2_controller_observe(NG2Controller *, const NG2Scene *, uint64_t capture_id,
    uint64_t start_ns, uint64_t end_ns, uint64_t completed_prefix, int32_t stable);
/* Runtime supplies the real C-call commit clock; legacy observe uses
 * max(capture end,last known controller clock). Neither may backdate proof. */
int ng2_controller_observe_at(NG2Controller *, const NG2Scene *, uint64_t capture_id,
    uint64_t start_ns, uint64_t end_ns, uint64_t completed_prefix, int32_t stable, uint64_t commit_ns);
/* Tick reserves at most one immutable ticket. 1=ticket,0=none,-1=invalid. */
int ng2_controller_tick(NG2Controller *, uint64_t now, int32_t foreground,
    int32_t locked, int32_t owner_active, NG2Command *out);
/* Called on main immediately before synth while the control caller is blocked.
 * Rechecks the original ticket/deadline and current guards. 1 permits ONE synth.
 * A late queued ticket is never silently rescheduled. */
int ng2_controller_begin(NG2Controller *, uint64_t command_id, uint64_t now,
    int32_t foreground, int32_t locked, int32_t owner_active);
/* outcome: 1=synth returned success; 0=definitely not started; -1=started unknown.
 * completed synth is still not proof of gameplay movement. Never resend. */
int ng2_controller_complete(NG2Controller *, uint64_t command_id, uint64_t now, int32_t outcome);
void ng2_controller_cancel(NG2Controller *, uint64_t now, int32_t reason);
void ng2_controller_status(const NG2Controller *, NG2ControllerStatus *out);
/* Opaque preparation identity for the current eligible unsent logical MOVE.
 * Read-only, run-local, and usable before not_before for early preparation.
 * Zero means no reusable preparation. This query grants no input authority;
 * the latest command still requires begin() and all adapter guards. */
uint64_t ng2_controller_preparation_epoch(const NG2Controller *, uint64_t command_id, uint64_t now);
size_t ng2_controller_events(const NG2Controller *, NG2ControllerEvent *out, size_t capacity);
size_t ng2_controller_scene_changes(const NG2Controller *, NG2ControllerSceneChange *out, size_t capacity);
size_t ng2_controller_scene_details(const NG2Controller *, NG2ControllerSceneDetail *out, size_t capacity);
void ng2_controller_motion_wait(const NG2Controller *, NG2ControllerMotionWait *out);
void ng2_controller_recovery_status(const NG2Controller *, NG2ControllerRecoveryStatus *out);
size_t ng2_controller_recovery_samples(const NG2Controller *, size_t record_index,
    NG2BeatSample *out, size_t capacity);
size_t ng2_controller_motion_references(const NG2Controller *, NG2ControllerMotionReference *out, size_t capacity);
const char *ng2_reason_name(int32_t reason);

/* TEST163/TEST164 (FR-163-CRACK-STOP, the user 2026-12-23): a cracked dirt
 * wall or a cracked hardest wall ends the level.  A report that is taken
 * leaves the level as one with no candidate is left (PAUSE, then RESTART),
 * whatever the gold wall and the passages say; the report itself sends no
 * input and gives no stop reason.  (TEST163 stopped the run with
 * NG2_REASON_CRACK so that the reading could be checked; the code remains
 * for those records.)
 *   The caller reads the crack from the pixels of a frame
 * (ng2_crack_scan_rgba) and reports a restart-class reading right after that
 * frame's observe call.  The report is taken (1) only when that frame is the
 * accepted scene: the same capture and prefix, a FLOOR with no goods in
 * view, a wall reading at the cell, the level in play (SEARCH, FLOOR, SYNC
 * or WALK) with nothing sent that is not resolved, no goods judgement, shop
 * route, held candidate or irregular handling, and (3) a restart is left in
 * the run's budget (12, or 48 in the campaign profile).  Goods in view keep their priority: the goods
 * judgement is not interrupted, and goods that come into view before the
 * PAUSE are judged first.
 * Otherwise 0 and nothing changes; a later frame may be reported again.
 * kind is NG2_CRACK_DIRT or NG2_CRACK_BRICK; x,y is the cell relative to
 * the player; score is per mille.  ng2_controller_crack is the read-only
 * record of the latest report that was taken (valid 0 when none);
 * ng2_controller_crack_record gives each in order (1, or 0 past the last). */
typedef struct {
    uint32_t abi_version, struct_size;
    int32_t valid, kind, x, y, score, phase;
    uint64_t capture_id, prefix, at_ns;
} NG2ControllerCrack;
int ng2_controller_crack_at(NG2Controller *, uint64_t capture_id, uint64_t prefix,
    int32_t kind, int32_t x, int32_t y, int32_t score, uint64_t now);
void ng2_controller_crack(const NG2Controller *, NG2ControllerCrack *out);
int ng2_controller_crack_record(const NG2Controller *, int32_t index, NG2ControllerCrack *out);

/* TEST142 replay trace (diagnostic only; the controller never reads it).
 * Every call that may change the controller is recorded once, at its
 * outermost entry; the arguments are kept in declaration order in a[0..6]
 * (int32 values sign-extended), and TICK adds the issued command's id, kind
 * and direction in a[4..6] and an FNV-1a 32 check of the whole command. Scene
 * inputs (with an irregular frame's NG2IrregularObservation) and NG2RingResult
 * inputs are kept beside the call.
 *
 * ng2_controller_trace_export returns the bytes the export needs and writes
 * them only when out is not NULL and capacity is enough. Level 0 adds the
 * older saved state image and every later signature, level 1 the newer one,
 * level 2 neither; a level whose image is no longer complete falls back to
 * the next, and the header names the level written. Each level holds every
 * retained call, Scene and structure input, and the decisions: the latest
 * Scene at the first command of each level (one value of restarts) and at
 * each PAUSE, kept for the whole run (the newest 32). Little-endian layout: a
 * 128-byte header ("NG2TRACE", version 2, level, struct sizes, the signature
 * offset, totals, the exported ranges, the image's first call and Scene, and
 * at 116 the decisions made, those written and their record size), then
 * 80-byte calls, Scene records (call, kind, signature FNV-1a 64, the NG2Scene
 * bytes without its signature, the NG2ControllerStatus after the call, the
 * NG2IrregularObservation or zeros), signatures (Scene number, delta
 * flag, bytes; a delta is the byte difference from the previous Scene's),
 * structure inputs (call, kind, size, number, NG2RingResult-sized bytes),
 * decisions (Scene number, TICK sequence, u64 command id, kind, direction,
 * restarts, stored, u64 command source capture, u64 Scene capture or 0, the
 * Scene record, and the signature bytes when stored is 1: a frame among the
 * signatures above is not written twice) and the image (the controller bytes
 * before its trace member). */
enum { NG2_TRACE_CREATE=1, NG2_TRACE_CREATE_CYCLE=2, NG2_TRACE_OBSERVE=3, NG2_TRACE_OBSERVE_AT=4,
       NG2_TRACE_OBSERVE_IRREGULAR_AT=5, NG2_TRACE_TICK=6, NG2_TRACE_BEGIN=7, NG2_TRACE_COMPLETE=8,
       NG2_TRACE_CANCEL=9, NG2_TRACE_CYCLE_WORKER_BEGIN=10, NG2_TRACE_CYCLE_ASSESS=11,
       NG2_TRACE_CYCLE_DURABLE=12, NG2_TRACE_CYCLE_INTENT_COMMIT=13, NG2_TRACE_CYCLE_OUTCOME_COMMIT=14,
       NG2_TRACE_CYCLE_FAIL=15, NG2_TRACE_CYCLE_STORAGE_FAILED=16, NG2_TRACE_IRREGULAR_RING_SETTLED=17,
       NG2_TRACE_IRREGULAR_DURABLE=18, NG2_TRACE_IRREGULAR_INTENT_COMMIT=19,
       NG2_TRACE_IRREGULAR_OUTCOME_COMMIT=20, NG2_TRACE_IRREGULAR_STORAGE_FAILED=21,
       NG2_TRACE_ENABLE_IRREGULAR=22, NG2_TRACE_ENABLE_RESTART_YIELD=23, NG2_TRACE_RESTART_YIELD_GOODS=24,
       NG2_TRACE_RESTART_YIELD_PERMIT=25, NG2_TRACE_ENABLE_CONTINUOUS=26,
       NG2_TRACE_ENABLE_INITIAL_RESTART=27, NG2_TRACE_CONTINUOUS_FINISH=28, NG2_TRACE_CRACK_AT=29 };
size_t ng2_controller_trace_export(const NG2Controller *, int32_t level, uint8_t *out, size_t capacity);
/* TEST146: the whole run in numbered parts, from the creation call (every
 * 4096 calls or once a part holds 1 MiB, about 43 Scenes). take returns the next closed part's size and
 * writes it (removing it from the controller) when out holds it; 0 when none
 * is waiting. close ends the open part as the run's last. state: parts handed
 * out, calls streamed, 1 when the stream broke. Diagnostic only. */
size_t ng2_controller_trace_part_take(NG2Controller *, uint8_t *out, size_t capacity);
void ng2_controller_trace_part_close(NG2Controller *);
uint32_t ng2_controller_trace_part_waiting(const NG2Controller *);
void ng2_controller_trace_part_state(const NG2Controller *, uint32_t out[3]);
#endif
