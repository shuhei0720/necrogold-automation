"""TEST157: a passage step onto remembered floor is one press, read FLOOR or DIRT.

TEST156 lap 2 run 5 (ab185e04, call 706-1003): in the top-left corner of the
start room the passage approach (reason 10) reserved LEFT toward the side
passage.  The level's ground memory (TEST144) already took the destination,
world (-3,-2), as FLOOR (its reading had gone back and forth between FLOOR
and DIRT); the pre-send frame read it DIRT.  The quiet gate and the passage
wait both kept only a destination read FLOOR (safe_step), so the ticket was
withdrawn, the ROUTE wait never saw FLOOR, and after two beats the run
stopped with `no_path`.  The user, from the screen: the cell is floor.

General rule (FR-151 one press, extended to the passage step): walking onto
FLOOR and digging DIRT toward the same cell are the same press of the same
key; the displacement after the ACK tells which happened (a walk is a move,
a dig is counted as an opened cell).  A passage step whose destination the
route chooser takes as FLOOR (read FLOOR, or DIRT that the ground memory of
this level makes FLOOR) is safe with the destination read FLOOR or DIRT.  A
DIRT reading the ground memory does not hold, STONE, DOOR, UNKNOWN, a
protected cell around the player or the destination, new gold and a moved
view are not.

Procedural Scenes through the public C callbacks; not a replay of the phone
run and not phone acceptance.
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as fixture
from tests import test_native_ground_memory144 as ground144
from tests import test_native_passage072 as passage


# (direction, side passage mouth): LEFT out of the left wall, UP out of the top.
WAYS = ((1, (-3, 0)), (3, (0, -3)))


class _Passage157:
    """The TEST072 passage room fixture, borrowed without its own tests."""

    setUpClass = classmethod(passage.NativePassage072Tests.setUpClass.__func__)
    tearDownClass = classmethod(passage.NativePassage072Tests.tearDownClass.__func__)
    T = passage.NativePassage072Tests
    setUp = T.setUp
    status = T.status
    events = T.events
    tick = T.tick
    ack = T.ack
    fresh_engine = T.fresh_engine
    scene = T.scene
    observe = T.observe
    moved = T.moved
    del T

    def later(self, terrain):
        self.now += 2
        return self.observe(terrain)

    def reserve(self, terrain, budget=60):
        """Ticks and frames until a ticket is ready or the run states a stop."""
        for _ in range(budget):
            ready, command = self.tick()
            status = self.status()
            if ready or status.reason or status.terminal:
                return ready, command
            if status.next_target_ns and status.next_target_ns >= status.lead_ns+100_000_000:
                self.now = max(self.now, status.next_target_ns-status.lead_ns-100_000_000)
            else:
                self.now += 10_000_000
            self.later(terrain)
        return 0, command

    def first_step(self, direction, mouth, remembered=True):
        """The room with its side passage; the cell between the player and the
        mouth reads DIRT on every third start frame (the ground memory takes it
        as FLOOR) or never.  Returns the frame after the first passage step."""
        self.fresh_engine()
        dx, dy = fixture.DIRS[direction]
        room = passage.passage_room(mouth)
        flicker = (2*dx, 2*dy)
        self.assertEqual('floor', room.tiles[flicker])
        dirt = ground144.read_as(room, 'dirt', point=flicker)
        for k in range(27):
            self.now += 100_000_000
            self.observe(room if k % 3 or not remembered else dirt)
        ready, command = self.reserve(room)
        self.assertEqual((1, 4, direction), (ready, command.kind, command.direction))
        return self.moved(room, command)

    def kept(self, command):
        return (self.status().reason, self.status().input_state,
                self.status().current_command_id) == (0, 1, command.id)

    def refused(self, command):
        """The pre-send frame does not keep the ticket, and it is never sent."""
        self.assertFalse(self.kept(command))
        self.assertEqual(0, self.lib.ng2_controller_begin(
            self.engine, command.id, command.not_before_ns, 1, 0, 1))


class PassageGround157Tests(_Passage157, unittest.TestCase):
    def test_a_remembered_floor_read_dirt_keeps_the_passage_press(self):
        # ab185e04: the reserved passage step meets a pre-send frame that
        # reads its destination DIRT.  Pressed, the key walks onto the cell
        # (the move is counted) or digs it (the opening is counted).
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            for reserved_on, result in (('floor', 'moved'), ('dirt', 'moved'), ('dirt', 'dug')):
                with self.subTest(direction=direction, reserved_on=reserved_on, result=result):
                    view = self.first_step(direction, mouth)
                    dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
                    ready, command = self.reserve(view if reserved_on == 'floor' else dirt)
                    self.assertEqual((1, 4, direction, 0),
                        (ready, command.kind, command.direction, self.status().reason))
                    old = self.status()
                    self.later(dirt)
                    self.assertTrue(self.kept(command),
                        'the same press keeps its ticket when the remembered floor reads DIRT')
                    self.ack(command)
                    self.assertEqual(command.not_before_ns, self.events()[-1].begin_ns)
                    self.now = max(self.now, command.target_ns+80_000_002)
                    if result == 'moved':
                        self.observe(fixture.translated(dirt, direction))
                        expected = (0, old.moves+1, old.terrain_changes, old.x+dx, old.y+dy)
                    else:
                        self.observe(ground144.read_as(dirt, 'floor', point=(dx, dy)))
                        expected = (0, old.moves, old.terrain_changes+1, old.x, old.y)
                    self.assertEqual(expected, (self.status().reason, self.status().moves,
                        self.status().terrain_changes, self.status().x, self.status().y))
                    ready, following = self.reserve(self.later_view(dirt, direction, result))
                    self.assertEqual((1, 4), (ready, following.kind), 'the passage goes on')

    def later_view(self, dirt, direction, result):
        if result == 'moved':
            return fixture.translated(dirt, direction)
        dx, dy = fixture.DIRS[direction]
        return ground144.read_as(dirt, 'floor', point=(dx, dy))

    def test_an_unremembered_dirt_is_not_a_passage_walk(self):
        # Without the ground memory the chooser does not take a DIRT reading
        # as a floor to walk onto: no passage ticket goes toward it.
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            with self.subTest(direction=direction):
                view = self.first_step(direction, mouth, remembered=False)
                ready, command = self.reserve(ground144.read_as(view, 'dirt', point=(dx, dy)))
                self.assertFalse(ready and command.kind == 4 and command.direction == direction,
                    'an unremembered DIRT is not walked onto as a passage step')

    def test_other_changes_of_the_pre_send_frame_withdraw_the_passage_press(self):
        # Only the FLOOR/DIRT reading of the remembered destination is the same
        # press; everything else the safe step and the quiet gate refused
        # before still withdraws the ticket.
        for direction, mouth in WAYS:
            dx, dy = fixture.DIRS[direction]
            changes = {
                'stone': lambda v: ground144.read_as(v, 'stone', point=(dx, dy)),
                'door': lambda v: ground144.read_as(v, 'door', point=(dx, dy)),
                'unknown': lambda v: ground144.read_as(v, 'unknown', point=(dx, dy)),
                'gold': lambda v: ground144.read_as(v, 'gold', point=(4, 3)),
                'protected destination': lambda v: self.protect(v, (dx, dy)),
                'protected beside': lambda v: self.protect(v, (2*dx, 2*dy)),
                'protected player': lambda v: self.protect(v, (0, 0)),
                'moved view': lambda v: fixture.translated(v, 2 if direction == 1 else 4),
            }
            for name, change in changes.items():
                for reading in ('floor', 'dirt'):
                    with self.subTest(direction=direction, change=name, reading=reading):
                        view = self.first_step(direction, mouth)
                        dirt = ground144.read_as(view, 'dirt', point=(dx, dy))
                        ready, command = self.reserve(view)
                        self.assertEqual((1, 4, direction), (ready, command.kind, command.direction))
                        self.later(change(view if reading == 'floor' else dirt))
                        self.refused(command)

    @staticmethod
    def protect(terrain, point):
        out = deepcopy(terrain)
        out.protected = set(out.protected) | {point}
        return out


if __name__ == '__main__':
    unittest.main()
