"""The product's C core for the host checks: its structs, one compile, its answers.

``library()`` compiles the core once per process and gives it with every argument
type set, read from the headers.
"""
import atexit
import ctypes as C
import functools
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / 'patches/loopctrl/ngg2'
KERNEL = ROOT / 'tools/ring_native'


class NativeModel(C.Structure):
    _fields_ = [(name, C.c_uint64) for name in (
        "period_ns", "epoch_ns", "first_ns", "last_ns", "gap_ns", "prediction_span_ns")] + [
        (name, C.c_int32) for name in ("sample_count", "mode", "candidate_count")] + [
        (name, C.c_double) for name in ("residual", "maximum", "alternate", "alias_gap",
                                       "half_width_max_ns", "tracking_error", "extrapolation_budget")]


class Scene(C.Structure):
    _fields_=[('abi_version',C.c_uint32),('struct_size',C.c_uint32),
        *[(k,C.c_int32) for k in ('state','restart_label','gold_state','gold_peak','goods')],
        ('tiles',C.c_uint8*230),('protected_cells',C.c_uint8*230),
        ('signature',C.c_uint8*23296),('fingerprint',C.c_uint8*48),('beat_valid',C.c_int32),
        ('beat_remaining',C.c_double),('beat_spacing',C.c_double),('beat_center',C.c_double)]
class Command(C.Structure):
    _fields_=[*[(k,C.c_uint64) for k in ('id','ordinal','target_ns','not_before_ns','deadline_ns',
                'source_capture_id','source_start_ns','phase_sample_ns')],
              *[(k,C.c_int32) for k in ('kind','direction','x','y')]]
class Status(C.Structure):
    _fields_=[('abi_version',C.c_uint32),('struct_size',C.c_uint32),
        *[(k,C.c_int32) for k in ('phase','reason','terminal','goods','paused','input_state',
                                 'inputs','moves','door_changes','terrain_changes','restarts','x','y','lead_confirmed')],
        *[(k,C.c_uint64) for k in ('started_ns','walk_started_ns','ended_ns','first_move_ns',
                                 'last_capture_id','last_capture_start_ns','last_capture_end_ns','last_completed_id',
                                 'current_command_id','last_ordinal','next_target_ns','lead_ns','capture_count',
                                 'accepted_frames','discarded_frames','beat_period_ns')]]
class Event(C.Structure):
    _fields_=[('command',Command),*[(k,C.c_uint64) for k in ('begin_ns','end_ns','observed_capture_id')],
              *[(k,C.c_int32) for k in ('outcome','reason','motion','dx','dy')]]
class SceneChange(C.Structure):
    _fields_=[*[(k,C.c_uint64) for k in ('command_id','source_capture_id','observed_capture_id','target_ns','deadline_ns')],
              *[(k,C.c_int32) for k in ('change_mask','changed_tiles','changed_protected','state_before','state_after',
                                      'goods_before','goods_after','replan_count','replan_allowed')]]
class CellChange(C.Structure):
    _fields_=[(k,C.c_int32) for k in ('x','y','tile_before','tile_after','protected_before','protected_after')]
class SceneDetail(C.Structure):
    _fields_=[*[(k,C.c_uint64) for k in ('command_id','source_capture_id','observed_capture_id')],
              *[(k,C.c_int32) for k in ('validation','continuous_count','chain_count','cell_count','omitted_cells')],
              ('cells',CellChange*4)]
class MotionWait(C.Structure):
    _fields_=[*[(k,C.c_uint64) for k in ('command_id','source_capture_id','last_capture_id','deadline_ns')],
              *[(k,C.c_int32) for k in ('attempts','last_motion','active')]]
class MotionReference(C.Structure):
    _fields_=[*[(k,C.c_uint64) for k in ('command_id','authority_capture_id','reference_capture_id',
                                      'reference_start_ns','reference_prefix','observed_capture_id')],
              *[(k,C.c_int32) for k in ('reference_eligible','primary_motion','fallback_attempted','fallback_motion')],
              ('selected_capture_id',C.c_uint64),('selected_motion',C.c_int32)]
class RecoveryTrace(C.Structure):
    _fields_=[*[(k,C.c_uint64) for k in ('sequence','episode_id','at_ns','capture_id','command_id',
                                      'abandoned_target_ns','sync_deadline_ns')],
              ('model',NativeModel),*[(k,C.c_int32) for k in ('reason','clock','sample_count')]]
class RecoveryStatus(C.Structure):
    _fields_=[*[(k,C.c_uint64) for k in ('initial_reacquisitions','post_move_reacquisitions','episode_id',
                                      'schedule_deadline_ns','visual_deadline_ns','ack_ns','record_count','dropped_records')],
              ('mode',C.c_int32),('records',RecoveryTrace*2)]


Clock=C.CFUNCTYPE(C.c_uint64,C.c_void_p)
Cancelled=C.CFUNCTYPE(C.c_int,C.c_void_p)
class Options(C.Structure):
    _fields_=[('abi',C.c_uint32),('size',C.c_uint32),('mode',C.c_int32),('reserved',C.c_uint32),
              ('deadline_ns',C.c_uint64),('now_ns',Clock),('cancelled',Cancelled),('context',C.c_void_p),
              ('scene',C.c_void_p),('fast',C.c_uint32)]


class Slot(C.Structure):
    _fields_ = [('cx',C.c_int32),('sy',C.c_int32),('slot',C.c_int32),('word_present',C.c_int32),
                ('icon_score',C.c_double),('word_iou',C.c_double),('word_coverage',C.c_double),
                ('icon_box',C.c_int32*4),('word_box',C.c_int32*4),
                ('icon_score_exact',C.c_uint32),('icon_upper_bound',C.c_double),
                ('outcome',C.c_uint32),('non_target_id',C.c_uint32),
                ('non_target_icon_score',C.c_double),('non_target_name_iou',C.c_double),
                ('non_target_name_coverage',C.c_double),('non_target_icon_box',C.c_int32*4),
                ('non_target_name_box',C.c_int32*4),('non_target_conflict',C.c_uint32),
                ('kind',C.c_uint32),('ignored_container_id',C.c_uint32)]+[
                (name,C.c_double) for name in ('ignored_icon_score','ignored_gold_iou','ignored_gold_coverage',
                                             'ignored_dark_iou','ignored_dark_coverage')]+[('ignored_icon_box',C.c_int32*4)]
class Row(C.Structure):
    _fields_ = [('left',C.c_int32),('sy',C.c_int32),('word_slot',C.c_int32),
                ('outcome',C.c_uint32),('reason',C.c_uint32),('slots',Slot*3)]
class Endcap(C.Structure):
    _fields_=[('box',C.c_int32*4)]+[(name,C.c_int32) for name in (
        'r','g','b','spread','black_count','count','bright_count','price_ink_count',
        'floor_full','floor_upper','floor_lower')]
class Coverage(C.Structure):
    _fields_=[('layout_version',C.c_uint32)]+[(name,C.c_int32) for name in (
        'accepted_rows','observed_items','observed_prices','unmatched_items','unmatched_prices',
        'scene_state','scene_goods','actual_gold_cells')]+[('row',C.c_int32*2),
        ('strip_box',C.c_int32*4),('merchant_box',C.c_int32*4),('sign_boxes',(C.c_int32*4)*2),
        ('merchant_score',C.c_double),('merchant_coverage',C.c_double),
        ('sign_iou',C.c_double*2),('sign_coverage',C.c_double*2),('endcaps',Endcap*2),
        ('item_boxes',(C.c_int32*4)*3),('name_boxes',(C.c_int32*4)*3),('price_boxes',(C.c_int32*4)*3),
        ('policy_version',C.c_uint32),('failure_flags',C.c_uint32)]+[(name,C.c_int32) for name in (
        'row_index','non_target_items','ignored_containers','unmatched_boards')]+[
        ('board_boxes',(C.c_int32*4)*2),('board_counts',C.c_int32*2),
        ('board_edge_counts',(C.c_int32*4)*2),('board_corner_counts',(C.c_int32*4)*2),
        ('board_exterior_count',C.c_int32*2),('board_mode',C.c_uint32)]
class Result(C.Structure):
    _fields_ = [(name,C.c_uint32) for name in ('abi','size','status','outcome','coverage','reason')]+[
        (name,C.c_int32) for name in ('row_count','selected_row','partial_count','selected_partial')]+[
        ('partial_safe_no_positive',C.c_uint32)]+[
        (name,C.c_uint64) for name in ('started_ns','finished_ns','checks')]+[
        ('rows',Row*4),('partial',Slot*12),('certificate',Coverage)]


class Cycle(C.Structure):
    _fields_ = [(name, C.c_uint32) for name in ("abi_version", "struct_size")] + [
        (name, C.c_int32) for name in ("state", "outcome", "status", "coverage", "partial", "pending",
            "completed_shops", "candidate_latched", "full_seen", "reserved")] + [
        (name, C.c_uint64) for name in ("level_id", "job_id", "capture_id", "capture_start_ns", "prefix",
            "deadline_ns", "hold_started_ns", "worker_started_ns", "assessment_ns", "durable_ns",
            "pause_source_capture_id", "pause_capture_id", "restart_command_id", "next_floor_capture_id",
            "intent_ns", "outcome_ns", "release_after_ns", "continuation_deadline_ns",
            "queued_capture_id", "queued_capture_start_ns", "queued_prefix")]


class Observation(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('kind', 'glyph_intersection', 'glyph_union',
            'hud_mask', 'empty_hearts', 'matches', 'left', 'top', 'width', 'height')] + [
        (name, C.c_int32 * 3) for name in ('heart_inter', 'heart_union', 'heart_red',
            'heart_dark', 'heart_bright')] + [('enemy_mask', C.c_uint32)] + [
        (name, C.c_int32 * 4) for name in ('enemy_matches', 'enemy_inter', 'enemy_union',
            'enemy_left', 'enemy_top', 'enemy_body_luma', 'enemy_body_saturation',
            'enemy_red_outside', 'enemy_heart_count', 'enemy_width', 'enemy_height')]


class Entrance(C.Structure):
    _fields_ = [(name, C.c_int32) for name in ('valid', 'x', 'y', 'direction')]


class Decision(C.Structure):
    _fields_ = [(name, C.c_int32) for name in ('direction', 'reason', 'target_x', 'target_y', 'obstacle')]


class Motion(C.Structure):
    _fields_ = [(name, C.c_int32) for name in ('kind', 'dx', 'dy')]


class Irregular(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('enabled', 'kind', 'stage', 'held_reason', 'episodes')] + [
        (name, C.c_uint64) for name in ('episode_id', 'trigger_capture_id', 'before_capture_id',
            'live_baseline_capture_id', 'prefix', 'trigger_ns', 'parent_deadline_ns',
            'proof_capture_id', 'continue_command_id', 'continue_capture_id', 'pause_capture_id',
            'restart_command_id', 'next_floor_capture_id', 'durable_ns', 'continue_intent_ns',
            'continue_outcome_ns', 'restart_intent_ns', 'outcome_ns')]


class Continuous(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('enabled', 'successor_floor', 'qualified', 'reserved')] + [
        (name, C.c_uint64) for name in ('root_deadline_ns', 'qualified_ns', 'parent_deadline_ns', 'old_job_id',
            'restart_command_id', 'new_floor_capture_id', 'source_capture_id', 'source_start_ns', 'source_prefix')]


def none():
    return Observation(abi_version=1, struct_size=C.sizeof(Observation))


def enemy(direction=1):
    value = none()
    value.kind, value.hud_mask = 3, 15
    d = direction - 1
    dx, dy = {1: (-1, 0), 2: (1, 0), 3: (0, -1), 4: (0, 1)}[direction]
    cx, cy = 448 + 36 * dx, 207 + 36 * dy
    value.enemy_mask = 1 << d
    for name, number in (('enemy_matches', 1), ('enemy_inter', 137), ('enemy_union', 137),
                         ('enemy_left', cx - 7), ('enemy_top', cy - 25),
                         ('enemy_body_luma', 60), ('enemy_body_saturation', 110),
                         ('enemy_red_outside', 0), ('enemy_heart_count', 1),
                         ('enemy_width', 15), ('enemy_height', 13)):
        getattr(value, name)[d] = number
    return value


def death():
    value = none()
    value.kind, value.glyph_intersection, value.glyph_union = 1, 476, 727
    value.hud_mask, value.empty_hearts, value.matches = 15, 3, 1
    value.left, value.top, value.width, value.height = 312, 312, 270, 24
    for i in range(3):
        value.heart_inter[i], value.heart_union[i] = 374, 397
        value.heart_red[i], value.heart_dark[i], value.heart_bright[i] = 244, 220, 24
    return value


def menu(left=357, top=256):
    value = none()
    value.kind, value.glyph_intersection, value.glyph_union = 2, 223, 223
    value.matches, value.left, value.top, value.width, value.height = 1, left, top, 181, 28
    return value


def offers(scene, left=-1, row=-2):
    """Three offers in one row with the cells they protect, on ``scene``."""
    def index(x, y):
        return (y + 5) * 23 + x + 11
    for x in range(left - 1, left + 4):
        scene.protected_cells[index(x, row)] = 1
        if left <= x < left + 3:
            scene.tiles[index(x, row)] = 6
            scene.protected_cells[index(x, row - 1)] = scene.protected_cells[index(x, row + 1)] = 1
    return scene


def absence_proof(value, scene):
    """The numbers the image judgement writes when it proves, on the picture
    ``scene`` was read from, that none of the three offers is the ring."""
    items = [i for i in range(230) if scene.tiles[i] == 6] or [3 * 23 + 10]
    x, y = items[0] % 23 - 11, items[0] // 23 - 5
    left, sy = 448 + 36 * x, 207 + 36 * y - 48
    value.row_count, value.selected_row, value.selected_partial, value.partial_count = 1, 0, -1, 2
    row, proof = value.rows[0], value.certificate
    row.left, row.sy, row.word_slot, row.outcome = left, sy, -1, 3
    for index, slot in enumerate([*row.slots, value.partial[0], value.partial[1]]):
        place = index if index < 3 else (-1, 3)[index - 3]
        slot.cx, slot.sy, slot.slot = left + 36 * place, sy, index if index < 3 else 0
        slot.icon_score = slot.icon_upper_bound = .1
        slot.outcome, slot.kind = 3, 3
        slot.icon_box[:] = (slot.cx - 16, sy + 30, 32, 28)
        slot.non_target_icon_box[:] = (slot.cx - 18, sy + 24, 36, 67)
    proof.layout_version, proof.policy_version, proof.board_mode, proof.accepted_rows = 7, 24, 24, 1
    proof.scene_state, proof.scene_goods = scene.state, scene.goods
    proof.actual_gold_cells = sum(tile == 2 for tile in scene.tiles)
    proof.observed_items = proof.observed_prices = proof.non_target_items = 3
    proof.row[:] = (left, sy)
    proof.strip_box[:] = (left - 54, sy + 24, 180, 67)
    proof.board_boxes[0][:] = (left - 15, sy - 15, 30, 30)
    proof.sign_boxes[0][:] = (left - 11, sy - 4, 22, 7)
    proof.board_counts[0] = 500
    proof.sign_iou[0] = proof.sign_coverage[0] = 1
    for side in range(2):
        end = proof.endcaps[side]
        end.box[:] = (left + 144 * side - 48, sy + 36, 25, 25)
        end.r, end.g, end.b, end.spread, end.count = 25, 15, 14, 1, 625
    for index in range(3):
        proof.item_boxes[index][:] = row.slots[index].non_target_icon_box[:]
        proof.price_boxes[index][:] = (row.slots[index].cx - 4, sy + 75, 9, 8)
    return value


def declare(lib, core=CORE):
    """Every function of the core's headers with its argument and result types."""
    plain = {'uint64_t': C.c_uint64, 'uint32_t': C.c_uint32, 'int32_t': C.c_int32, 'int': C.c_int,
             'size_t': C.c_size_t, 'double': C.c_double, 'void': None}
    kinds = lambda text: C.c_void_p if '*' in text or '[' in text else plain[re.findall(r'\w+', text.replace('const', ''))[0]]
    for header in ('NG2Core.h', 'NG2Controller.h', 'NG2Ring.h'):
        text = re.sub(r'/\*.*?\*/|^#.*?$', ' ', (core / header).read_text(), flags=re.S | re.M)
        for result, name, given in re.findall(r'^\s*((?:const\s+)?\w+\s*\*?)\s*(ng2_\w+)\(([^;{]*?)\);', text, re.M):
            function = getattr(lib, name, None)
            if function is not None:
                function.restype = C.c_char_p if 'char' in result else kinds(result)
                function.argtypes = [] if given.strip() == 'void' else [kinds(part) for part in given.split(',')]
    return lib


def build(folder, core=CORE, kernel=None):
    """The controller, the picture reading and the walk; with ``kernel`` also the judgement of the goods."""
    folder.mkdir(parents=True, exist_ok=True)
    sources = [core / name for name in ('NG2Controller.c', 'NG2Perception.c', 'NG2Navigation.c', 'NG2Beat.c')]
    if kernel:
        sources += [core / 'NG2Ring.c', *(kernel / name for name in ('observe.c', 'icon.c', 'word.c'))]
    objects, running = [], []
    for source in sources:
        objects.append(str(folder / (source.stem + '.o')))
        running.append(subprocess.Popen(['cc', '-std=c11', '-O2', '-fno-fast-math', '-ffp-contract=off', '-frounding-math',
                                         '-Wall', '-Wextra', '-Werror', '-fPIC', '-c', str(source), '-o', objects[-1]],
                                        stderr=subprocess.PIPE, text=True))
    for process, source in zip(running, sources):
        complaint = process.communicate()[1]
        if process.returncode:
            raise RuntimeError(f'{source.name}: {complaint}')
    library = folder / 'core.so'
    subprocess.run(['cc', '-shared', *objects, '-lm', '-o', str(library)], check=True)
    return declare(C.CDLL(str(library)), core)


@functools.lru_cache(maxsize=None)
def library(core=None, kernel=None):
    """The product's core, or the one kept at ``core``; built once per process."""
    folder = Path(tempfile.mkdtemp(prefix='native-core-'))
    atexit.register(shutil.rmtree, folder, True)
    return build(folder, *((Path(core), Path(kernel) if kernel else None) if core else (CORE, KERNEL)))
