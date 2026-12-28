"""Step-by-step checks of the controller: the host tells every picture, time and answer itself.

``tests/native_world.py`` plays whole runs; this is for a single moment of one.
"""
from copy import deepcopy
import ctypes as C
import random
import unittest
from dataclasses import dataclass

from PIL import Image

from tests import native_core as core
from tests.native_core import (CORE, CellChange, Command, Event, MotionWait, RecoveryStatus, RecoveryTrace, Scene, SceneChange,
                               SceneDetail, Status)

SECOND = 1_000_000_000
PERIOD = 520_000_000


@dataclass
class Terrain:
    """What a picture shows, by cell: ``tiles`` maps (x, y) from the player to a kind."""
    tiles: dict
    gold: set
    goods: str
    protected: set
    signature: bytes


KINDS={'floor':1,'gold':2,'stone':3,'dirt':4,'door':5,'item':6}


DIRS={1:(-1,0),2:(1,0),3:(0,-1),4:(0,1)}


INITIAL_REPLAN_CELLS=((1,1),(-1,1),(0,1))


def textured(tiles=None):
    if tiles is None:
        tiles={(0,0):'floor',(0,-1):'floor',(0,-2):'floor',(0,-3):'door',(-1,-3):'gold',(1,-3):'gold',
               (-4,-2):'stone',(5,1):'stone'}
    rng=random.Random(43043)
    return Terrain(dict(tiles),{p for p,k in tiles.items() if k=='gold'},'unknown',set(),
                   bytes(rng.randrange(20,100) for _ in range(23296)))


def translated(scene,direction,amount=9):
    dx,dy=DIRS[direction]
    image=Image.frombytes('L',(224,104),scene.signature)
    out=Image.new('L',image.size);out.paste(image,(-dx*amount,-dy*amount))
    tiles={(x-dx,y-dy):kind for (x,y),kind in scene.tiles.items()}
    return Terrain(tiles,{p for p,k in tiles.items() if k=='gold'},scene.goods,
                   {(x-dx,y-dy) for x,y in scene.protected},out.tobytes())


class StopDetail(C.Structure):
    _fields_ = [('abi_version', C.c_uint32), ('struct_size', C.c_uint32)] + [
        (name, C.c_int32) for name in ('valid', 'stage', 'reason', 'wait_kind', 'passage_bit',
            'passage_unlocalized_gold', 'x', 'y', 'validation', 'motion_kind', 'motion_dx', 'motion_dy')] + [
        ('passage_pending', C.c_uint32), ('passage_unresolved', C.c_uint32)] + [
        (name, C.c_uint64) for name in ('at_ns', 'source_capture_id', 'observed_capture_id',
            'anchor_capture_id', 'prefix', 'deadline_ns', 'last_comparison_capture_id')]


def stop_detail(lib, engine):
    out = StopDetail()
    lib.ng2_controller_stop_detail(engine, C.byref(out))
    return out


class ControllerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib=core.library()

    def setUp(self):
        self.now=SECOND+100_000_000;self.number=0;self.prefix=0;self.engine=self.lib.ng2_controller_create(SECOND)
        self.assertTrue(self.engine);self.addCleanup(self.lib.ng2_controller_destroy,self.engine)

    def scene(self,state=1,gold=0,terrain=None,beat=False):
        s=Scene(abi_version=1,struct_size=C.sizeof(Scene),state=state,gold_state=gold,restart_label=1)
        s.tiles[5*23+11]=1
        if terrain:
            s.goods={'unknown':0,'partial':1,'visible':2}[terrain.goods]
            for (x,y),kind in terrain.tiles.items():
                if -11<=x<=11 and -5<=y<=4:s.tiles[(y+5)*23+x+11]=KINDS[kind]
            for x,y in terrain.protected:
                if -11<=x<=11 and -5<=y<=4:s.protected_cells[(y+5)*23+x+11]=1
            s.signature[:]=terrain.signature
        if beat:
            mid=self.now-1
            s.beat_valid=1;s.beat_remaining=((5*SECOND-mid)%PERIOD)/PERIOD
            s.beat_spacing=104.;s.beat_center=446.
        return s

    def observe(self,s,number=None,prefix=None,stable=1,start=None,end=None):
        self.number+=1
        result=self.lib.ng2_controller_observe(self.engine,C.byref(s),self.number if number is None else number,
            self.now-2 if start is None else start,self.now if end is None else end,self.prefix if prefix is None else prefix,stable)
        if result==1:self._last_fixture_scene=Scene.from_buffer_copy(bytes(s))
        return result

    def tick(self,front=1,locked=0,owner=1):
        c=Command();result=self.lib.ng2_controller_tick(self.engine,self.now,front,locked,owner,C.byref(c));return result,c

    def status(self):
        out=Status();self.lib.ng2_controller_status(self.engine,C.byref(out));return out

    def events(self):
        out=(Event*64)();n=self.lib.ng2_controller_events(self.engine,out,64);return list(out)[:n]

    def motion_wait(self):
        out=MotionWait();self.lib.ng2_controller_motion_wait(self.engine,C.byref(out));return out

    def recovery(self):
        out=RecoveryStatus();self.lib.ng2_controller_recovery_status(self.engine,C.byref(out));return out

    def ack(self,command):
        self.now=max(self.now,command.not_before_ns)
        self.assertEqual(1,self.lib.ng2_controller_begin(self.engine,command.id,self.now,1,0,1))
        self.assertEqual(0,self.lib.ng2_controller_begin(self.engine,command.id,self.now,1,0,1))
        self.now+=50_000_000
        self.assertEqual(1,self.lib.ng2_controller_complete(self.engine,command.id,self.now,1));self.prefix=command.id

    def fit(self,terrain=None):
        terrain=terrain or textured()
        for _ in range(27):
            self.now+=100_000_000
            self.observe(self.scene(2,2,terrain,beat=True))
        self.assertEqual(PERIOD,self.status().beat_period_ns)
        return terrain

    def publish_procedural_candidate(self,terrain,bias=0.):
        """Render a new procedural world observation in the admission window.

        This helper never copies a recorded Scene or changes its timestamps.
        Direct boundary/negative tick tests do not call it.
        """
        status=self.status();not_before=status.next_target_ns-status.lead_ns
        self.now=max(self.now,not_before-100_000_000)
        frame=self.scene(2,2,terrain,beat=True)
        frame.beat_remaining=(frame.beat_remaining+bias)%1
        self.assertEqual(1,self.observe(frame))
        # A HUD update may move the same candidate by a few ns. Wait for its
        # current publication boundary without re-stamping this observation.
        self.now=max(self.now,self.status().next_target_ns-self.status().lead_ns-100_000_000)

    def next_move(self,terrain=None):
        ready,c=self.tick()
        s=self.status()
        if not ready and not s.inputs and not s.moves and not s.lead_confirmed and not s.reason and s.next_target_ns:
            # Positive first-MOVE fixtures explicitly reach the publication
            # window. Direct negative tick/begin tests never use this helper.
            self.now=max(self.now,s.next_target_ns-s.lead_ns-100_000_000)
            ready,c=self.tick()
        elif not ready and terrain is not None and s.lead_confirmed and s.moves and not s.reason and not s.input_state:
            self.publish_procedural_candidate(terrain)
            ready,c=self.tick()
        if not ready and self.status().phase==4 and self.status().inputs and self.status().next_target_ns and not self.status().reason:
            # Positive synthetic retune/opening fixtures explicitly acquire a
            # current HUD in the new slot's publication window.
            state=self.status();self.now=max(self.now,state.next_target_ns-state.lead_ns-100_000_000)
            if terrain is not None:frame=self.scene(2,2,terrain,beat=True)
            else:
                frame=Scene.from_buffer_copy(bytes(self._last_fixture_scene))
                frame.beat_valid=1;frame.beat_remaining=((5*SECOND-(self.now-1))%PERIOD)/PERIOD
                frame.beat_spacing=104.;frame.beat_center=446.
            self.observe(frame);ready,c=self.tick()
        self.assertEqual((ready,c.kind),(1,4));return c

    def armed_initial(self,terrain=None):
        terrain=self.fit(terrain);self.now=3_840_000_000
        self.assertEqual(0,self.tick()[0]);status=self.status()
        self.assertEqual((4_480_000_000,0,0),(status.next_target_ns,status.input_state,len(self.events())))
        return terrain,status.next_target_ns-status.lead_ns

    def observed_result(self,command,terrain,offset=80_000_002):
        self.now=max(self.now+2,command.target_ns+offset)
        self.observe(self.scene(2,2,terrain,beat=True))

    def fresh_engine(self):
        self.now=SECOND+100_000_000;self.number=0;self.prefix=0
        self.engine=self.lib.ng2_controller_create(SECOND)
        self.assertTrue(self.engine);self.addCleanup(self.lib.ng2_controller_destroy,self.engine)

    def scene_changes(self):
        out=(SceneChange*3)();count=self.lib.ng2_controller_scene_changes(self.engine,out,3)
        return list(out)[:count]

    def initial_scene_change(self,terrain=None):
        terrain=self.fit(terrain);old=self.next_move()
        changed=deepcopy(terrain);changed.tiles[INITIAL_REPLAN_CELLS[0]]='stone'
        self.now+=2;self.observe(self.scene(2,2,changed,beat=True))
        ready,new=self.tick();self.assertEqual((1,4),(ready,new.kind))
        return terrain,changed,old,new

    def continuous_walk(self,moves=2,direction=1,terrain=None):
        transforms={1:lambda x,y:(x,y),2:lambda x,y:(-x,-y),3:lambda x,y:(-y,x),4:lambda x,y:(y,-x)}
        length=3 if direction in (3,4) else 8
        tiles={**{(x,0):'floor' for x in range(1-length,1)},
                          (-length,0):'door',(-length,-1):'gold',(-length,1):'gold',
                          (-4,-2):'stone',(5,1):'stone'}
        if terrain is None:terrain=textured({transforms[direction](x,y):kind for (x,y),kind in tiles.items()})
        self.fit(terrain)
        for _ in range(moves):
            command=self.next_move(terrain);self.assertEqual(direction,command.direction);self.ack(command)
            terrain=translated(terrain,direction);self.observed_result(command,terrain)
        self.assertEqual((moves,moves,1),(self.status().inputs,self.status().moves,self.status().lead_confirmed))
        return terrain,self.next_move(terrain)

    def scene_details(self):
        out=(SceneDetail*3)();count=self.lib.ng2_controller_scene_details(self.engine,out,3)
        return list(out)[:count]


class CycleCase(unittest.TestCase):
    """The run up to the goods and past them; ``h`` is the plain case on the same engine."""
    @classmethod
    def setUpClass(cls):
        ControllerCase.setUpClass()
        cls.lib = ControllerCase.lib

    def setUp(self):
        self.h = ControllerCase(methodName="run")
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.h.engine = self.lib.ng2_controller_create_cycle(SECOND)
        self.h.addCleanup(self.lib.ng2_controller_destroy, self.h.engine)

    def cycle(self):
        value = core.Cycle()
        self.lib.ng2_controller_cycle_status(self.h.engine, C.byref(value))
        return value

    def goods(self, partial=False):
        h = self.h
        value = h.scene(state=2, gold=2, terrain=textured())
        value.goods = 1 if partial else 2
        value.tiles[3 * 23 + 8] = 2
        core.offers(value)
        self.assertEqual(1, h.observe(value))
        return value

    def assess(self, outcome=0, coverage=0, mutate=None):
        h = self.h
        source = self.cycle()
        self.assertEqual(1, self.lib.ng2_controller_cycle_worker_begin(h.engine, source.job_id,
            source.capture_id, source.prefix, h.now))
        value = core.Result(abi=1, size=C.sizeof(core.Result), outcome=outcome, coverage=coverage,
                       selected_row=-1, selected_partial=-1,
                       started_ns=h.now, finished_ns=h.now + 1)
        if outcome == 3:
            core.absence_proof(value, h._last_fixture_scene)
        if mutate:
            mutate(value)
        h.now += 1
        self.assertEqual(1, self.lib.ng2_controller_cycle_assess(h.engine, source.job_id,
            source.capture_id, source.prefix, h.now, C.byref(value)))
        return value

    def pause_observed(self):
        h = self.h
        ready, pause = h.tick()
        self.assertEqual((1, 2), (ready, pause.kind))
        h.ack(pause)
        h.now += 210_000_000
        self.assertEqual(1, h.observe(h.scene(state=1)))
        self.assertEqual(0, h.status().terminal)
        return pause

    def durable(self):
        h = self.h
        source = self.cycle()
        return self.lib.ng2_controller_cycle_durable(h.engine, source.job_id,
            source.capture_id, source.prefix, h.now)

    def negative_restart(self):
        self.goods()
        self.assess(3, 2)
        self.pause_observed()
        self.assertEqual(1, self.durable())
        ready, restart = self.h.tick()
        self.assertEqual((1, 3), (ready, restart.kind))
        return restart

    def intent(self, restart):
        return self.lib.ng2_controller_cycle_intent_commit(self.h.engine, self.cycle().job_id,
            restart.id, restart.source_capture_id, self.h.prefix, self.h.now)

    def next_floor(self, restart, changed=True):
        h = self.h
        h.ack(restart)
        h.now += 210_000_000
        floor = h.scene(state=2, gold=2, terrain=textured(), beat=True)
        floor.fingerprint[:] = bytes([80 if changed else 0] * 48)
        self.assertEqual(1, h.observe(floor))
        return floor
