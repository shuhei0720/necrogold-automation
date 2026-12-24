"""TEST140 device stops: clear unit, side beat track and offset UP framing.

Procedural public C and procedural Navigation fields, not device replay.
The received TEST140 ZIPs, PNGs, Scenes and logs stay outside Git.

* Run dc813817 (1st loop): LEFT id16 from source 198 moved one cell while
  the start-room text faded and the room light followed the player. The
  finite raw winner stayed +9px at .46..49 > .45 with a .3 margin, and every
  independent plane agreed, but the old clear-passage units need two old
  STONE anchors and the room exposed one. The unit is proved here from old
  DIRT/STONE/FLOOR labels only when it agrees on >=95% of mutually visible
  known cells and every other 0/1/2-cell translation disagrees on >25%.
* Run 3d4071ca (2nd loop): after the LEFT shop door opened (181), the
  shielded diagonal (-2,-1) DIRT->FLOOR and the bottom-row (2,4)
  UNKNOWN->DIRT under the moving beat markers arrived together (183).
  Each old relation covered one of them, so the static check stopped with
  ROUTE10/SCREEN. Only that remote bottom row of a same-side opening gains
  UNKNOWN->DIRT; UP framing and every other row keep the old domain.
* Run a717cc27 (3rd loop, 3rd run): the UP door opened onto a shop row
  offset to the right (163). The Ring result was empty (signs clipped), and
  the one-input framing credit refused only because its conservative
  envelope reached x742 > 663. An exactly ITEM-explained mask may use the
  formal no-new-HUD-occlusion condition instead; unexplained fringes keep
  the old bounds.
"""
import ctypes as C
from copy import deepcopy
import hashlib
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest

from tests import test_native_controller as native
from tests import test_native_partial_framing097 as framing
from tests import test_native_partial_remote109 as remote
from tests.test_native_controller import Scene
from tests.test_native_motion067 import Motion
from tests.test_native_passage_motion082 import cell, DIRS, pair as passage_pair
from tests.native_layers import without_doorway_empty, without_still_frame

CORE = Path(__file__).resolve().parents[1] / 'patches/loopctrl/ngg2'


def material_pair(direction=3, stones=1, seed=140, density=.4):
    """A procedural clear unit whose STONE anchors are too few for TEST091."""
    scenes = passage_pair(direction, points=17)
    dx, dy = DIRS[direction]
    rng = random.Random(seed)
    before, after = scenes
    before.tiles[:] = [0] * 230
    after.tiles[:] = [0] * 230
    layout = {}
    for y in range(-5, 5):
        for x in range(-11, 12):
            layout[(x, y)] = 4 if rng.random() < density else 1
    for point in ((0, 0), (dx, dy), (2 * dx, 2 * dy)):
        layout[point] = 1
    for point in ((3, -2), (-5, 1))[:stones]:
        layout[point] = 3
    for (x, y), kind in layout.items():
        before.tiles[cell(x, y)] = kind
        if -11 <= x - dx <= 11 and -5 <= y - dy <= 4:
            after.tiles[cell(x - dx, y - dy)] = kind
    return scenes


def hud_hidden(x, y):
    """Python copy of Navigation hud_sample_hidden for test-side selection."""
    if not (-11 <= x <= 11 and -5 <= y <= 4):
        return True
    cx, cy = 448 + 36 * x, 207 + 36 * y
    return any(cx - 12 < x1 and cx + 13 > x0 and cy - 12 < y1 and cy + 13 > y0
               for x0, y0, x1, y1 in ((0, 0, 143, 140), (663, 0, 896, 80), (717, 315, 896, 414),
                                      (0, 380, 896, 414), (429, 0, 465, 45),
                                      (866, 45, 896, 290)))


def material_stats(a, b, tx, ty, mask=True):
    """Python copy of material_translation140 used to show which guard decides."""
    known = disagree = dirt = 0
    points = []
    for i in range(230):
        x, y = i % 23 - 11, i // 23 - 5
        old = a.tiles[i]
        if old not in (1, 3, 4) or not (-11 <= x + tx <= 11 and -5 <= y + ty <= 4):
            continue
        if mask and (hud_hidden(x, y) or hud_hidden(x + tx, y + ty)):
            continue
        latest = b.tiles[cell(x + tx, y + ty)]
        if latest not in (1, 3, 4):
            continue
        known += 1
        if latest != old:
            disagree += 1
        elif old == 4:
            dirt += 1
            points.append((x, y))
    noncollinear = any((points[1][0] - points[0][0]) * (q[1] - points[0][1])
                       != (points[1][1] - points[0][1]) * (q[0] - points[0][0]) for q in points[2:])
    return known, disagree, dirt, noncollinear


def block_pair(direction, keep, dirt):
    """Visible cells chosen by keep, DIRT at dirt, FLOOR elsewhere, moved one unit."""
    dx, dy = DIRS[direction]
    scenes = material_pair(direction)
    for scene in scenes:
        scene.tiles[:] = [0] * 230
    for i in range(230):
        x, y = i % 23 - 11, i // 23 - 5
        if keep(x, y) and not hud_hidden(x, y):
            scenes[0].tiles[i] = 4 if (x, y) in dirt else 1
            if not hud_hidden(x - dx, y - dy):
                scenes[1].tiles[cell(x - dx, y - dy)] = scenes[0].tiles[i]
    return scenes


COMPETITORS = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0), (0, -2), (0, 2))


SHIM = r'''
static void test140_candidates(const NG2Scene*a,const NG2Scene*b,View v[2],Candidate c[73]){
    int n=1,amount,d;view(a->signature,v);view(b->signature,v+1);
    c[0].sx=c[0].sy=0;c[0].score=intensity(v,v+1,0,0);
    for(amount=1;amount<=18;++amount)for(d=1;d<=4;++d){
        c[n].sx=amount*ddx[d];c[n].sy=amount*ddy[d];
        c[n].score=intensity(v,v+1,c[n].sx,c[n].sy);++n;
    }
    qsort(c,73,sizeof(*c),ranked);
}
/* Every stage before TEST140, in the public order. */
int test140_previous(const NG2Scene*a,const NG2Scene*b,int d){
    View *v=(View*)malloc(2*sizeof(*v));Candidate c[73];NG2Motion m={0};
    if(!v)return -1;
    test140_candidates(a,b,v,c);
    evaluate_motion(a,b,d,v,c,&m);gate_detail_motion(a,b,d,v,c,&m);
    opening_detail_motion(a,b,d,v,c,&m);passage_detail_motion(a,b,d,v,c,&m);
    opening_gradient_motion(a,b,d,c,&m);static_floor_gradient_motion(a,b,d,c,&m);
    corner_blur_motion(a,b,d,v,c,&m);closed_gate_axis_motion(a,b,d,c,&m);
    revealed_gate_axis_motion(a,b,d,c,&m);sparse_gate_motion(a,b,d,v,c,&m);
    side_gate_motion(a,b,d,v,c,&m);terrain_blur_motion(a,b,d,v,c,&m);
    corner_gradient_blur_motion(a,b,d,v,c,&m);first_gold_terrain_blur_motion(a,b,d,v,c,&m);
    stationary_terrain_motion(a,b,d,v,c,&m);singleton_gold_terrain_blur_motion(a,b,d,v,c,&m);
    terrain_axis_unit_motion(a,b,d,v,c,&m);
    opening_blur_quality_motion(a,b,d,v,c,&m);stationary_gold_axis_motion(a,b,d,v,c,&m);
    revealed_singleton_motion(a,b,d,v,c,&m);preserved_singleton_sparse_motion(a,b,d,v,c,&m);
    first_gold_supported_phase_motion(a,b,d,v,c,&m);revealed_dependency_unit_motion(a,b,d,v,c,&m);
    revealed_domain2_dependency_motion(a,b,d,v,c,&m);singleton_dependency_motion122(a,b,d,v,c,&m);
    free(v);return m.kind;
}
void test140_raw(const NG2Scene*a,const NG2Scene*b,double out[2],int shift[2]){
    View *v=(View*)malloc(2*sizeof(*v));Candidate c[73];
    if(!v)return;
    test140_candidates(a,b,v,c);out[0]=c[0].score;out[1]=c[1].score-c[0].score;
    shift[0]=c[0].sx;shift[1]=c[0].sy;free(v);
}
void test140_proof(const NG2Scene*a,const NG2Scene*b,int d,double score,double gap,
                   int sx,int sy,int other,int blank,NG2Motion*out){
    View *v=(View*)malloc(2*sizeof(*v));Candidate c[73];int k;
    if(!v)return;
    test140_candidates(a,b,v,c);
    for(k=0;k<73;++k)if(c[k].sx==sx&&c[k].sy==sy){Candidate z=c[0];c[0]=c[k];c[k]=z;break;}
    c[0].score=score;for(k=1;k<73;++k)c[k].score=score+gap;
    if(other==1)c[72].score=NAN;
    if(other==2)c[72].score=-INFINITY;
    if(other==3)c[72].score=INFINITY;
    /* Remove one independent image plane while the finite raw winner stays:
     * 1 world blur, 2 normalized phase bands, 3 the after-frame axis signs
     * (views keep the original signature, so only the axis plane changes). */
    if(blank==1){memset(v[0].blur,0,N);memset(v[1].blur,0,N);}
    if(blank==2){memset(v[0].normalized,0,N);memset(v[1].normalized,0,N);}
#if TEST140_PRESENT
    if(blank==3){
        NG2Scene *inverted=(NG2Scene*)malloc(sizeof(*inverted));
        if(inverted){
            *inverted=*b;
            for(k=0;k<NG2_SIGNATURE_LENGTH;++k)inverted->signature[k]=(uint8_t)(255-b->signature[k]);
            clear_material_unit_motion140(a,inverted,d,v,c,out);free(inverted);
        }
    }else clear_material_unit_motion140(a,b,d,v,c,out);
#else
    (void)d;(void)out;
#endif
    free(v);
}
int test140_unique(const NG2Scene*a,const NG2Scene*b,int sx,int sy){
#if TEST140_PRESENT
    return unique_material_translation140(a,b,sx,sy);
#else
    (void)a;(void)b;(void)sx;(void)sy;return 0;
#endif
}
'''


class NativeMaterialUnit140Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='test140-material-unit-')
        directory = Path(cls.temp.name)
        for p in CORE.glob('NG2*'):
            if p.suffix in ('.c', '.h'):
                shutil.copyfile(p, directory / p.name)
        source = Path(os.environ.get('NECRO_TEST140_BASELINE_NAVIGATION', CORE / 'NG2Navigation.c'))
        shutil.copyfile(source, directory / 'NG2Navigation.c')
        cls.navigation_sha256 = hashlib.sha256((directory / 'NG2Navigation.c').read_bytes()).hexdigest()
        present = 'static void clear_material_unit_motion140(' in source.read_text()
        shim = directory / 'proof.c'
        shim.write_text('#define NECROGOLD_HOST_TEST 1\n'
            + f'#define TEST140_PRESENT {int(present)}\n#include "{directory / "NG2Navigation.c"}"\n' + SHIM)
        cls.libraries = {}
        for profile, flags in (('o0', ['-O0']), ('strict_o2', ['-O2', '-fno-fast-math', '-ffp-contract=off'])):
            path = directory / (profile + '.so')
            subprocess.run(['cc', '-std=c99', *flags, '-Wall', '-Wextra', '-Werror', '-pedantic',
                '-fPIC', '-shared', str(shim), '-lm', '-o', str(path)], check=True, capture_output=True)
            cls.libraries[profile] = C.CDLL(str(path))
        for lib in cls.libraries.values():
            ptr = C.POINTER(Scene)
            lib.ng2_motion.argtypes = [ptr, ptr, C.c_int, C.POINTER(Motion)]
            lib.test140_previous.argtypes = [ptr, ptr, C.c_int]
            lib.test140_raw.argtypes = [ptr, ptr, C.POINTER(C.c_double), C.POINTER(C.c_int)]
            lib.test140_proof.argtypes = [ptr, ptr, C.c_int, C.c_double, C.c_double, C.c_int,
                                          C.c_int, C.c_int, C.c_int, C.POINTER(Motion)]
            lib.test140_unique.argtypes = [ptr, ptr, C.c_int, C.c_int]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def motion(self, lib, scenes, direction):
        out = Motion(99, 99, 99)
        self.assertEqual(1, lib.ng2_motion(C.byref(scenes[0]), C.byref(scenes[1]), direction, C.byref(out)))
        return out.kind, out.dx, out.dy

    def proof(self, lib, scenes, direction, score=.6, gap=.2, shift=None, other=0, blank=0, initial=0):
        dx, dy = DIRS[direction]
        sx, sy = shift if shift is not None else (-9 * dx, -9 * dy)
        out = Motion(initial, 0, 0)
        lib.test140_proof(C.byref(scenes[0]), C.byref(scenes[1]), direction, score, gap,
                          sx, sy, other, blank, C.byref(out))
        return out.kind, out.dx, out.dy

    def test_single_stone_unit_above_raw_threshold_needs_material_and_image_planes(self):
        for profile, lib in self.libraries.items():
            for direction, (dx, dy) in DIRS.items():
                for stones in (0, 1):
                    with self.subTest(profile=profile, direction=direction, stones=stones):
                        scenes = material_pair(direction, stones)
                        raw, shift = (C.c_double * 2)(), (C.c_int * 2)()
                        lib.test140_raw(C.byref(scenes[0]), C.byref(scenes[1]), raw, shift)
                        self.assertEqual((-9 * dx, -9 * dy), tuple(shift))
                        self.assertGreater(raw[0], .45, 'the finite raw winner stays above the old unit gate')
                        self.assertGreaterEqual(raw[1], .08)
                        self.assertEqual(0, lib.test140_previous(C.byref(scenes[0]), C.byref(scenes[1]), direction),
                                         'every older stage, including TEST091 axis units, stays UNKNOWN')
                        self.assertEqual((1, dx, dy), self.motion(lib, scenes, direction),
                                         'agreeing old terrain labels and image planes prove the one real unit')

    def test_two_old_stones_stay_with_the_previous_anchor_proof(self):
        for profile, lib in self.libraries.items():
            for direction, (dx, dy) in DIRS.items():
                with self.subTest(profile=profile, direction=direction):
                    scenes = material_pair(direction, stones=2)
                    self.assertEqual(0, lib.test140_unique(C.byref(scenes[0]), C.byref(scenes[1]), -9 * dx, -9 * dy))
                    self.assertEqual((0, 0, 0), self.proof(lib, scenes, direction))
                    self.assertEqual((1, dx, dy), self.motion(lib, scenes, direction),
                                     'the previous STONE-anchored stage keeps its own result')

    def test_material_agreement_and_competitor_disagreement_bounds(self):
        for profile, lib in self.libraries.items():
            direction = 3
            scenes = material_pair(direction)
            self.assertEqual(1, lib.test140_unique(C.byref(scenes[0]), C.byref(scenes[1]), 0, 9))
            self.assertEqual((1, 0, -1), self.proof(lib, scenes, direction))
            # Contradict known moved cells: every mismatch counts against 95%.
            for count, expected in ((1, 1), (12, 0)):
                with self.subTest(profile=profile, contradictions=count):
                    scenes = material_pair(direction)
                    changed = 0
                    for i in range(230):
                        x, y = i % 23 - 11, i // 23 - 5
                        if changed == count or abs(x) > 8 or y < -3 or y > 2 or (x, y) in ((0, 0), (0, 1)):
                            continue
                        kind = scenes[1].tiles[i]
                        if kind in (1, 4):
                            scenes[1].tiles[i] = 4 if kind == 1 else 1
                            changed += 1
                    self.assertEqual(count, changed)
                    self.assertEqual(expected, lib.test140_unique(C.byref(scenes[0]), C.byref(scenes[1]), 0, 9))
                    self.assertEqual((expected, 0, -expected), self.proof(lib, scenes, direction))
            # A periodic layout lets another translation agree as well.
            scenes = material_pair(direction)
            for scene, shift in ((scenes[0], 0), (scenes[1], 1)):
                for i in range(230):
                    x, y = i % 23 - 11, i // 23 - 5
                    if scene.tiles[i] in (1, 4):
                        scene.tiles[i] = 4 if (y + shift) % 2 and x % 3 else 1
                scene.tiles[cell(0, 0)] = scene.tiles[cell(0, -1)] = 1
            scenes[0].tiles[cell(0, -2)] = 1
            self.assertEqual(0, lib.test140_unique(C.byref(scenes[0]), C.byref(scenes[1]), 0, 9),
                             'a competing translation that agrees on >=75% stays ambiguous')
            self.assertEqual((0, 0, 0), self.proof(lib, scenes, direction))
            # Too little or collinear old DIRT cannot anchor a unit.
            scenes = material_pair(direction)
            for scene in scenes:
                scene.tiles[:] = [1 if kind else 0 for kind in scene.tiles]
            for x in range(-4, 5):
                scenes[0].tiles[cell(x, -3)] = 4
                scenes[1].tiles[cell(x, -2)] = 4
            self.assertEqual(0, lib.test140_unique(C.byref(scenes[0]), C.byref(scenes[1]), 0, 9),
                             'one collinear wall line is not an independent anchor')
            self.assertEqual((0, 0, 0), self.proof(lib, scenes, direction))
            # Fixed HUD cells supply no material evidence, whatever they hold.
            scenes = material_pair(direction)
            for scene in scenes:
                for i in range(230):
                    if not hud_hidden(i % 23 - 11, i // 23 - 5):
                        scene.tiles[i] = 0
            self.assertGreaterEqual(sum(kind in (1, 3, 4) for kind in scenes[0].tiles), 24)
            self.assertEqual(0, lib.test140_unique(C.byref(scenes[0]), C.byref(scenes[1]), 0, 9))

    def assert_only(self, scenes, unit, failing):
        """Each label guard except `failing` passes in the Python copy."""
        known, disagree, dirt, noncollinear = material_stats(scenes[0], scenes[1], *unit)
        checks = {'known': known >= 24, 'agree': 20 * disagree <= known,
                  'dirt': dirt >= 9, 'noncollinear': noncollinear}
        for shift in COMPETITORS:
            if shift != unit:
                count, wrong, _, _ = material_stats(scenes[0], scenes[1], *shift)
                checks['competitor%r' % (shift,)] = count >= 24 and 4 * wrong > count
        self.assertEqual({name for name, ok in checks.items() if not ok}, {failing}, checks)

    def test_each_label_guard_alone_refuses_a_unit(self):
        for profile, lib in self.libraries.items():
            # Only the HUD mask keeps the evidence below 95%: the hidden cells
            # agree, so ignoring the mask would accept the visible contradictions.
            scenes = material_pair(1)
            for i in range(230):
                x, y = i % 23 - 11, i // 23 - 5
                if not hud_hidden(x, y) and not (-3 <= x <= 3 and -3 <= y <= 2):
                    scenes[0].tiles[i] = 0
            scenes[1].tiles[:] = [0] * 230
            for i in range(230):
                x, y = i % 23 - 11, i // 23 - 5
                if x + 1 <= 11:
                    scenes[1].tiles[cell(x + 1, y)] = scenes[0].tiles[i]
            for point in ((2, -3), (-1, 0), (3, 2)):
                scenes[1].tiles[cell(*point)] = 4 if scenes[1].tiles[cell(*point)] == 1 else 1
            unmasked = material_stats(scenes[0], scenes[1], 1, 0, mask=False)
            self.assertLessEqual(20 * unmasked[1], unmasked[0], 'hidden pairs would dilute the contradictions')
            cases = [('agree', scenes, (1, 0))]
            # A competitor that overlaps fewer than 24 known cells is not excluded.
            scenes = material_pair(3)
            for i in range(230):
                y = i // 23 - 5
                if not -3 <= y <= 0:
                    scenes[0].tiles[i] = 0
                if not -2 <= y <= 1:
                    scenes[1].tiles[i] = 0
            cases.append(('competitor(0, -2)', scenes, (0, 1)))
            # Eight DIRT cells: every translation is excluded and only DIRT>=9
            # refuses. (A single line of nine DIRT is always kept by one
            # competitor or crosses a HUD cell in this grid, so the collinear
            # guard stays as an extra condition; see the TEST140 plan.)
            dirt = {(-3, 2), (-2, 2), (-1, -1), (-1, 0), (0, -2), (1, -1), (2, -1), (3, -1)}
            cases.append(('dirt', block_pair(3, lambda x, y: -3 <= x <= 3 and -3 <= y <= 3, dirt), (0, 1)))
            for failing, scenes, unit in cases:
                with self.subTest(profile=profile, guard=failing):
                    self.assert_only(scenes, unit, failing)
                    self.assertEqual(0, lib.test140_unique(C.byref(scenes[0]), C.byref(scenes[1]), 9 * unit[0], 9 * unit[1]))

    def test_finite_unit_scope_guards_and_initial_results_are_preserved(self):
        for profile, lib in self.libraries.items():
            direction = 3
            for score, gap, other, expected in ((.45, .2, 0, 0), (.450001, .2, 0, 1), (.6, .079999, 0, 0),
                    (.6, .2, 0, 1), (math.nan, .2, 0, 0), (math.inf, .2, 0, 0), (-math.inf, .2, 0, 0),
                    (.6, .2, 1, 0), (.6, .2, 2, 0), (.6, .2, 3, 0)):
                with self.subTest(profile=profile, score=score, gap=gap, other=other):
                    self.assertEqual((expected, 0, -1 if expected else 0),
                        self.proof(lib, material_pair(direction), direction, score=score, gap=gap, other=other))
            for shift in ((0, 0), (0, 8), (0, 18), (0, -9), (9, 0)):
                self.assertEqual((0, 0, 0), self.proof(lib, material_pair(direction), direction, shift=shift))
            for blank, plane in ((1, 'world blur'), (2, 'phase band'), (3, 'closed gate axis')):
                with self.subTest(profile=profile, plane=plane):
                    self.assertEqual((0, 0, 0), self.proof(lib, material_pair(direction), direction, blank=blank),
                                     'a failing independent image plane cannot be replaced by labels')
            for side in (0, 1):
                for field, values in (('state', (0, 1, 3)), ('gold_state', (0, 2, 3)), ('goods', (1, 2))):
                    for value in values:
                        scenes = material_pair(direction)
                        setattr(scenes[side], field, value)
                        self.assertEqual((0, 0, 0), self.proof(lib, scenes, direction))
                for kind in (2, 5, 6):
                    scenes = material_pair(direction)
                    scenes[side].tiles[cell(7, -3)] = kind
                    self.assertEqual((0, 0, 0), self.proof(lib, scenes, direction))
                scenes = material_pair(direction)
                scenes[side].protected_cells[cell(8, 4)] = 1
                self.assertEqual((0, 0, 0), self.proof(lib, scenes, direction))
            for side, point in ((0, (0, 0)), (0, (0, -1)), (1, (0, 0))):
                for kind in (0, 3, 4):
                    scenes = material_pair(direction)
                    scenes[side].tiles[cell(*point)] = kind
                    self.assertEqual((0, 0, 0), self.proof(lib, scenes, direction))
            for initial in range(1, 8):
                self.assertEqual((initial, 0, 0), self.proof(lib, material_pair(direction), direction, initial=initial))


@without_still_frame
class NativeBeatTrackPalette140Tests(remote.NativePartialRemote109Tests):
    """TEST109 side-opening fixtures with the TEST140 shield + bottom-row pair."""
    # TEST154: the TEST140 bottom-row clause's guards (other rows and
    # materials) run without the TEST154 partial rules, as the parent class
    # does (tests/native_layers.py).
    WITHOUT_TEST154_PARTIAL = True

    def pending(self, **kwargs):
        # TEST109's RIGHT row-2 halo covers the side=1 shield (2,1); RIGHT
        # uses the mirrored side=-1 shield (2,-1), as device LEFT used (-2,-1).
        side = 1 if kwargs.get('direction', 1) == 1 else -1
        original = self.p.pending
        self.p.pending = lambda **values: original(side=side, **values)
        try:
            return super().pending(**kwargs)
        finally:
            self.p.pending = original

    @staticmethod
    def beat_row(direction):
        return (2 if direction == 1 else -2, 4)

    def shielded(self, source, direction, *, row_point=None, material='dirt'):
        latest = deepcopy(source)
        self.assertEqual('dirt', source.tiles[self.p.shield])
        latest.tiles[self.p.shield] = 'floor'
        point = row_point or self.beat_row(direction)
        latest.tiles[point] = material
        return latest

    def test_shielded_diagonal_with_beat_row_dirt_keeps_source_then_enters(self):
        for direction in (1, 2):
            with self.subTest(direction=direction):
                self.fresh()
                source, opening = self.pending(direction=direction)
                point = self.beat_row(direction)
                self.assertNotIn(point, source.tiles, 'the bottom-row cell begins UNKNOWN')
                latest = self.shielded(source, direction)
                old = self.quiet(source, latest)
                command = self.h.next_move(latest)
                self.assertEqual((4, direction), (command.kind, command.direction))
                self.assertGreater(command.id, opening.id)
                self.assertGreater(command.source_capture_id, old.capture_id)
                self.assertLessEqual(command.deadline_ns, old.continuation_deadline_ns)
                before = self.h.status()
                self.h.ack(command)
                self.assertEqual((before.inputs + 1, before.moves),
                                 (self.h.status().inputs, self.h.status().moves), 'ACK is not displacement')
                self.h.observed_result(command, native.translated(latest, direction))
                event = next(e for e in self.h.events() if e.command.id == command.id)
                self.assertEqual((2, 1, *native.DIRS[direction]), (event.outcome, event.motion, event.dx, event.dy))

    def test_other_rows_materials_protection_and_unsafe_results_keep_the_old_stop(self):
        cases = (('row3', {'row_point': (2, 3)}), ('floor_to_dirt', {}),
                 ('stone', {'material': 'stone'}), ('floor', {'material': 'floor'}),
                 ('protected', {}), ('word_positive', {}))
        for name, options in cases:
            with self.subTest(case=name):
                self.fresh()
                def unsafe(value):
                    value.partial[0].word_present = 1
                    value.partial[0].word_iou, value.partial[0].word_coverage = .83, .95
                extra = {(2, 4): 'floor'} if name == 'floor_to_dirt' else None
                if extra:
                    source, _ = self.p.pending(direction=1, extra={**self.base_cells(), **extra},
                        protected=self.base_protection())
                else:
                    source, _ = self.pending(mutate_assessment=unsafe if name == 'word_positive' else None)
                latest = self.shielded(source, 1, **options)
                if name == 'floor':
                    # UNKNOWN->FLOOR on that row is the old refresh relation;
                    # with the shield and no U->D it already stays quiet.
                    self.quiet(source, latest)
                    continue
                if name == 'protected':
                    latest.protected.add((2, 4))
                self.not_quiet(source, latest)

    def base_cells(self):
        items = {(x, 2) for x in range(-7, 0)}
        cells = {point: 'item' for point in items}
        cells.update({(10, 1): 'floor', (4, 2): 'floor'})
        cells.update({(-7, y): 'gold' for y in range(-2, 2)})
        return cells

    def base_protection(self):
        items = {(x, 2) for x in range(-7, 0)}
        return set().union(*(self.cross(point) for point in items))

    def test_up_framing_keeps_the_test125_material_domain(self):
        self.fresh()
        source, _ = self.pending(direction=3)
        latest = deepcopy(source)
        latest.tiles[(2, 4)] = 'dirt'
        self.not_quiet(source, latest)


# TEST167: an empty judgement at a just-opened door now steps in without
# TEST097's own picture (tests/test_native_doorway_empty167.py); these two
# show that picture's refusals on a copy without the rule.
@without_doorway_empty('test_unexplained_low_or_changed_offset_rows_stay_held',
                       'test_test097_witness_and_fringe_refusals_hold_through_an_independent_frame')
@without_still_frame
class NativeExactFraming140Tests(framing.NativePartialFraming097Tests):
    """TEST097 empty UP framing with an offset, exactly explained shop row."""

    @staticmethod
    def offset_items(side):
        xs = range(0, 5) if side > 0 else range(-6, -1)
        return {(x, y) for x in xs for y in (-5, -4)}

    @staticmethod
    def old_bounds(items):
        cells, protected = framing.NativePartialFraming097Tests.envelope(items)
        left, right = 896, 0
        for x, y in protected:
            for dx, dy in ((0, 0), *native.DIRS.values()):
                cx = 448 + 36 * (x + dx)
                left, right = min(left, cx - 78), max(right, cx + 78)
        return left, right

    def test_offset_exact_row_gets_one_framing_input(self):
        for side in (1, -1):
            with self.subTest(side=side):
                self.setUp()
                items = self.offset_items(side)
                left, right = self.old_bounds(items)
                self.assertTrue(left < 143 or right > 663, 'the old sufficient bound refuses this row')
                terrain, _ = self.pending(items=items)
                original = self.admitted()
                self.assertEqual(1, self.p.observe(terrain))
                current = self.q.cycle()
                self.assertEqual((0, 0, 0, 1, 0), (current.state, current.outcome, current.status,
                                                   current.coverage, current.completed_shops))
                self.assertEqual((original.job_id, original.continuation_deadline_ns),
                                 (current.job_id, current.continuation_deadline_ns))
                command = self.h.next_move(terrain)
                self.assertEqual((4, 3), (command.kind, command.direction))
                self.assertGreater(command.id, self.h.prefix)

    def refused(self, terrain):
        # held() alone also passes for an admitted credit (state 3 sends
        # nothing yet). Refusal must hold through an independent frame too.
        self.assertNotIn(self.q.cycle().state, (0, 3), 'no one-input framing credit')
        self.p.observe(terrain)
        self.assertNotEqual(0, self.q.cycle().state)
        ready, command = self.h.tick()
        self.assertFalse(ready and command.kind == 4, 'no framing MOVE after an independent frame')
        self.assertEqual(0, self.h.status().restarts)

    def test_unexplained_low_or_changed_offset_rows_stay_held(self):
        # TEST144 (received 28b37d05): the row without a copy in the very top
        # row, exactly this one, stopped a real run; it is admitted now
        # (tests/test_native_upper_view144.py).
        for fault in ('unexplained', 'low_item', 'low_protection', 'low_exact_item', 'item_change'):
            with self.subTest(fault=fault):
                self.setUp()
                items = self.offset_items(1)
                if fault == 'low_exact_item':
                    # Exactly explained, so only the row limits can refuse it.
                    items = items | {(2, -3)}
                extra = {(2, -3): 'item'} if fault == 'low_item' else None
                protected_extra = {(7, -5)} if fault == 'unexplained' else {(2, -2)} if fault == 'low_protection' else ()
                terrain, _ = self.pending(items=items, extra=extra, protected_extra=protected_extra)
                if fault != 'item_change':
                    self.held()
                    self.refused(terrain)
                    continue
                self.admitted()
                changed = deepcopy(terrain)
                changed.tiles[(4, -5)] = 'dirt'
                self.p.observe(changed)
                self.held()


    def test_test097_witness_and_fringe_refusals_hold_through_an_independent_frame(self):
        # The TEST097 cases with the stronger refusal check. Their own held()
        # asserts stay unchanged in tests/test_native_partial_framing097.py.
        cases = [('no_item', {'items': set()}),
                 ('unprotected_item', {'remove_protected': {(-3, -5)}}),
                 ('low_item', {'extra': {(-3, -3): 'item'}}),
                 ('low_protection', {'protected_extra': {(-3, -2)}}),
                 ('fringe_left', {'protected_extra': {(-6, -5)}}),
                 ('fringe_right', {'protected_extra': {(4, -5)}})]
        for fault, options in cases:
            with self.subTest(fault=fault):
                self.setUp()
                terrain, _ = self.pending(**options)
                self.held()
                self.refused(terrain)


for _name in dir(remote.NativePartialRemote109Tests):
    if _name.startswith('test_'):
        setattr(NativeBeatTrackPalette140Tests, _name, None)
for _name in dir(framing.NativePartialFraming097Tests):
    if _name.startswith('test_'):
        setattr(NativeExactFraming140Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
