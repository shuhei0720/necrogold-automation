"""TEST113: uncertain initial GOLD before any MOVE ticket withdraws data only.

Procedural public C frames test a settled candidate before dispatch. No old
clock, pending input or scene authority is recreated from a recorded frame.

TEST152 premise change: the FR-113 prefirst reacquisition (a band frame
revoked the fit and froze the candidate) was replaced by the general band
rule (tests/test_native_gold_band152.py): a proper new band frame on the
passage walk before any begun input is discarded. Two subtests flip and are
restated, with every other assertion unchanged:
- old_valid_fit=True: the fit made on CLEAR frames stays (was revoked); the
  first move comes from the next CLEAR frame.
- empty: the frames after the band frame decide exactly as they do without
  it (a stable pair without the passage gives the normal no-passage PAUSE).
"""
from copy import deepcopy
import unittest

from tests import test_native_controller as native
from tests import test_native_passage072 as passage
from tests import test_native_view074 as view


class NativeInitialUncertain113Tests(unittest.TestCase):
    setUpClass = classmethod(view.NativeView074Tests.setUpClass.__func__)
    tearDownClass = classmethod(view.NativeView074Tests.tearDownClass.__func__)

    def settled(self, fitted=False):
        self.new_uptime()
        terrain = passage.passage_room((-3, 0))
        self.observe(terrain)
        self.now += 250_000_000
        self.observe(terrain)
        if fitted: self.fit_clear(terrain)
        self.assertEqual((0, 0, 0, 0, 0), (self.status().reason,
            self.status().inputs, self.status().moves, self.status().input_state,
            self.status().current_command_id))
        self.assertEqual([], self.events())
        return terrain

    def uncertain(self, terrain):
        frame = self.scene(terrain, gold=0)
        frame.gold_peak = 100
        return frame

    def later(self, frame, amount=20_000_000, **kwargs):
        self.now += amount
        return self.observe(frame, **kwargs)

    def test_settled_prefirst_ticket_uncertainty_waits_for_new_pair_and_entirely_fresh_fit(self):
        for fitted in (False, True):
            with self.subTest(old_valid_fit=fitted):
                terrain = self.settled(fitted)
                epoch, started = self.status().walk_started_ns, self.status().started_ns
                if fitted: self.assertEqual(native.PERIOD, self.status().beat_period_ns)
                self.later(self.uncertain(terrain))
                self.assertEqual((0, 0, native.PERIOD if fitted else 0), (self.status().reason,
                    self.status().input_state, self.status().beat_period_ns),
                    'settled no-ticket uncertainty grants nothing and, since TEST152,'
                    ' revokes nothing either: the fit made on CLEAR frames stays')
                self.assertEqual([], self.events(), 'no nonexistent MOVE may be retired or credited')
                if fitted:  # TEST152 premise flip: the next CLEAR frame is the source
                    self.later(terrain)
                    proof = self.number
                else:
                    self.assertEqual(0, self.tick()[0])
                    self.later(terrain)
                    first = self.number
                    self.assertEqual(0, self.tick()[0], 'one new frame grants no authority')
                    self.later(terrain)
                    proof = self.number
                    self.assertGreater(proof, first)
                    self.assertEqual(0, self.tick()[0], 'no fit appears from the pair alone')
                    # TEST156: the normal span is 1.25 s (it was 2 s); the
                    # samples begin at the first settled frame, 1.01 s before
                    # the seventh frame here, 1.21 s before the ninth.
                    for _ in range(8):
                        self.later(terrain, amount=100_000_000)
                        self.assertEqual(0, self.tick()[0], 'fresh fit still requires its normal sample span')
                    self.fit_clear(terrain)
                command = self.next_move(terrain)
                self.assertEqual(4, command.kind)
                self.assertGreaterEqual(command.source_capture_id, proof)
                self.assertEqual((0, 0, 0, epoch, started), (self.status().inputs,
                    self.status().moves, self.status().restarts,
                    self.status().walk_started_ns, self.status().started_ns))
                self.moved(terrain, command)
                self.assertEqual((0, 1, 1), (self.status().reason,
                    self.status().inputs, self.status().moves))

    def changed_frames(self, fault, band):
        """The settled passage, an optional band frame, then four changed frames."""
        self.fresh_engine()
        terrain = self.settled()
        if band:
            self.later(self.uncertain(terrain))
            self.assertEqual(0, self.status().reason)
        changed = deepcopy(terrain)
        if fault == 'empty': changed.tiles[(-3, 0)] = 'stone'
        elif fault == 'changed_mask':
            changed = passage.passage_room((0, -3))
        else: changed.tiles[(-3, -1)] = 'stone'
        trace = []
        for _ in range(4):
            self.later(changed)
            ready, command = self.tick()
            trace.append((self.status().reason, ready, command.kind, self.status().input_state,
                          self.status().phase, len(self.events())))
        self.now = self.status().walk_started_ns+12*native.SECOND
        self.tick()
        trace.append((self.status().reason, self.status().inputs, self.status().moves))
        return trace

    def test_band_frames_with_changed_or_missing_support_have_no_authority_and_empty_is_the_normal_pause(self):
        for fault in ('empty', 'changed_mask', 'support'):
            with self.subTest(fault=fault):
                trace = self.changed_frames(fault, band=True)
                if fault == 'empty':
                    # TEST152 premise flip: the band frame adds nothing, so a
                    # stable pair without the passage is the normal no-passage
                    # case, as without the band frame (FR-113 had frozen it).
                    self.assertEqual(self.changed_frames(fault, band=False), trace)
                    self.assertEqual((0, 1, 2), trace[1][:3], 'the normal PAUSE, no MOVE')
                    self.assertEqual((0, 0), trace[-1][1:], 'no MOVE and no RESTART was sent')
                    continue
                for reason, ready, _, _, _, events in trace[:4]:
                    self.assertEqual((0, 0), (reason, ready))
                    self.assertEqual(0, events)
                self.assertEqual((8, 0, 0), trace[-1])

    def test_overlapping_or_wrong_prefix_trigger_has_no_new_authority(self):
        for fault in ('overlap', 'prefix', 'unstable'):
            with self.subTest(fault=fault):
                terrain = self.settled()
                previous_end = self.status().last_capture_end_ns
                options = ({'start': previous_end-1} if fault == 'overlap' else
                           {'prefix': self.prefix+1} if fault == 'prefix' else {'stable': 0})
                self.later(self.uncertain(terrain), **options)
                self.assertEqual([], self.events())
                self.assertEqual((0, 0), (self.status().inputs, self.status().moves))
                if fault == 'overlap': self.assertEqual(17, self.status().reason)
                else: self.assertEqual(0, self.status().reason)


for _name in ('setUp', 'status', 'events', 'tick', 'ack', 'fresh_engine', 'scene',
              'observe', 'fit_clear', 'next_operation', 'next_move', 'moved',
              'recovery', 'recovery_samples', 'all_public_bytes',
              'reject_old_callbacks_without_mutation', 'new_uptime'):
    setattr(NativeInitialUncertain113Tests, _name, getattr(view.NativeView074Tests, _name))


if __name__ == '__main__':
    unittest.main()
