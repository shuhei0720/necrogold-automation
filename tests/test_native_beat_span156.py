"""TEST156: the first beat model from a 1.25-second HUD span (first step sooner).

Until TEST155 the 1-1 profile fitted the first model once the HUD samples
spanned 2 s, so the first step of a level waited about 2.3 s (TEST152-155:
restart to first move 2.6 s median). The user asked for the first step to
come sooner without more failures ("品質悪くならないように（失敗が増えないように）").

Measured on every received trace (tools offline, the controller's sample
thinning): the real HUD samples of every level, and 4000 levels with the
real residuals (rms .020 cycles) resampled at the real sample times. A track
failure after the first step is a stop. The first draft (a 1-s fit, the
period held in the profile below a 2-s window, refused outside from 2 s on)
stopped 137 of 4000 levels against 52 with the 2-s fit: a held model whose
first 2-s window regresses just outside the profile (530.35 ms in a real
level, d4dade50) fails there. Holding the period at any span removes that
cliff; with a 1-s fit it still stopped 68, with 1.25 s 54, with 1.5 s 50.
The profile is the measured 1-1 tempo, so a regression outside it is the
noise of the HUD reading. General rule:

* the profile's minimum span is 1.25 s (fit, model validity, tracking window);
* in tracking, a regression outside the profile period (.515 to .530 s) is
  limited to the nearer bound and the phase is refitted at that period, at
  any span; the residual and prediction checks are unchanged.

With the rule: first model at 1.27 s instead of 2.02 s (median), stops 54
of 4000 against 52, beat error median 13.2 ms and 99 % 22.0 ms (the 2-s fit:
12.2 and 21.0 ms). A HUD tempo beyond the profile is not refused while the
prediction and residual checks pass (fix check of the review, below).
"""
import ctypes as C
import unittest

from necroprobe import beat_sync
from tests import test_native_beat as beat
from tests import test_native_controller as native

PROFILE = beat_sync.ZONE1_1_PROFILE
EPOCH = 6_000_000_000_000


def samples_at(seconds, period):
    return [beat.sample_at(EPOCH + round(value * 1e9), period, EPOCH) for value in seconds]


def continuous_at(seconds, fitted, period, switch=1.3):
    """The HUD at ``fitted`` until ``switch`` seconds, then at ``period``
    from the same phase (no jump)."""
    switch_ns = EPOCH + round(switch * 1e9)
    at_switch = ((EPOCH - switch_ns) % fitted) / fitted
    out = []
    for value in seconds:
        mid = EPOCH + round(value * 1e9)
        remaining = (((EPOCH - mid) % fitted) / fitted if mid <= switch_ns
                     else (at_switch - (mid - switch_ns) / period) % 1)
        out.append(beat_sync.make_sample({"remaining": remaining, "spacing_px": 104., "center_px": 446.},
                                         mid - 1, mid + 1))
    return out


class NativeBeatSpan156Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        beat.NativeBeatTests.setUpClass()
        cls.native = beat.NativeBeatTests.native

    @classmethod
    def tearDownClass(cls):
        beat.NativeBeatTests.tearDownClass()

    fit = beat.NativeBeatTests.fit
    track = beat.NativeBeatTests.track
    assert_model = beat.NativeBeatTests.assert_model

    def test_TEST156_the_profile_fits_from_a_one_and_a_quarter_second_span(self):
        for span, accepted in ((999_999_999, False), (1_249_999_999, False), (1_250_000_000, True),
                               (1_500_000_000, True), (1_999_999_999, True), (2_000_000_000, True)):
            values = [beat.sample_at(EPOCH + int(span * ratio)) for ratio in (0, .19, .57, 1)]
            with self.subTest(span=span):
                expected = beat_sync.fit(values, profile=PROFILE)
                self.assertEqual(accepted, expected is not None)
                self.assert_model(expected, self.fit(values))

    def test_TEST156_a_model_spanning_one_and_a_quarter_seconds_is_valid(self):
        base = beat_sync.fit(samples_at((0, .3, .7, 1.25), 520_000_000), profile=PROFILE)
        self.assertIsNotNone(base)
        for span, valid in ((1_249_999_999, False), (1_250_000_000, True), (20_000_000_000, True),
                            (20_000_000_001, False)):
            model = dict(base, first_sample_ns=base['last_sample_ns'] - span)
            with self.subTest(span=span):
                self.assertEqual(valid, beat_sync._model_valid(model, required_profile=PROFILE))
                self.assertEqual(valid, bool(self.native.ng2_beat_model_valid(C.byref(beat.native_model(model)))))

    def short_window(self, fitted, period, seconds):
        """A model fitted over the first 1.3 s at ``fitted``; the HUD runs at ``period``."""
        model = beat_sync.fit(samples_at(seconds[:5], fitted), profile=PROFILE)
        self.assertIsNotNone(model)
        self.assertEqual(fitted, model['period_ns'])
        return model, samples_at(seconds, period)

    def test_TEST156_a_short_window_outside_the_profile_is_held_at_the_nearer_bound(self):
        seconds = (0, .3, .65, 1., 1.3, 1.6, 1.9)
        for fitted, period, bound in ((529_000_000, 536_000_000, 530_000_000),
                                      (520_000_000, 511_000_000, 515_000_000)):
            model, values = self.short_window(fitted, period, seconds)
            with self.subTest(period=period):
                expected = beat_sync.track(model, values)
                self.assertIsNotNone(expected)
                self.assertEqual(bound, expected['period_ns'])
                self.assert_model(expected, self.track(model, values))

    def test_TEST156_a_short_window_inside_the_profile_keeps_its_regression(self):
        model, values = self.short_window(529_000_000, 524_000_000, (0, .3, .65, 1., 1.3, 1.6, 1.9))
        expected = beat_sync.track(model, values)
        self.assertIsNotNone(expected)
        self.assertTrue(515_000_000 < expected['period_ns'] < 529_000_000)
        self.assert_model(expected, self.track(model, values))

    def chain(self, fitted, period, until, continuous=False):
        """Track sample by sample (every 0.3 s from 1.6 s) after a 1.3-s fit at
        ``fitted``, the HUD at ``period`` (its phase jumps at 1.3 s, or with
        ``continuous`` it does not); C and Python agree on every step.
        Returns the periods of the models, None where tracking failed."""
        seconds = [0, .3, .65, 1., 1.3]
        model, _ = self.short_window(fitted, period, tuple(seconds))
        native_model = self.fit(samples_at(seconds, fitted))
        self.assert_model(model, native_model)
        periods = []
        while seconds[-1] + .3 <= until + 1e-9:
            seconds.append(round(seconds[-1] + .3, 2))
            values = (continuous_at(seconds, fitted, period) if continuous else samples_at(seconds, period))[-12:]
            expected = beat_sync.track(model, values)
            self.assert_model(expected, self.track(model, values))
            periods.append(None if expected is None else expected['period_ns'])
            if expected is None:
                break
            model = expected
        return periods

    def test_TEST156_a_window_of_two_seconds_or_more_outside_the_profile_is_held_too(self):
        """No cliff at 2 s: the first draft refused these (d4dade50, 530.35 ms at 2.11 s)."""
        for fitted, period, bound in ((529_000_000, 536_000_000, 530_000_000),
                                      (520_000_000, 511_000_000, 515_000_000)):
            with self.subTest(period=period):
                self.assertEqual([bound] * 9, self.chain(fitted, period, 4.0))

    def test_TEST156_held_tracking_keeps_the_prediction_check(self):
        """A HUD whose phase jumps fails at once: the new samples leave the
        model's prediction (2.8 % and 13 % beyond .530 s)."""
        for period in (545_000_000, 600_000_000):
            with self.subTest(period=period):
                self.assertEqual([None], self.chain(529_000_000, period, 6.0))

    def test_TEST156_a_continuous_tempo_beyond_the_profile_is_held_until_the_checks_fail(self):
        """Fix check of the review: without a jump the phase is refitted on
        every window, so a tempo up to about 3 % beyond the profile stays
        tracked at the bound (the beat it schedules errs by up to about 60
        ms at .545 s, measured to 12 s); farther tempos fail within about a second. The
        1-1 tempo is measured inside the profile (.5207 s)."""
        self.assertEqual([530_000_000] * 15, self.chain(529_000_000, 545_000_000, 6.0, continuous=True))
        self.assertEqual([530_000_000] * 3 + [None], self.chain(529_000_000, 560_000_000, 6.0, continuous=True))
        self.assertEqual([530_000_000, None], self.chain(529_000_000, 600_000_000, 6.0, continuous=True))
        slower = self.chain(520_000_000, 505_000_000, 6.0, continuous=True)
        self.assertEqual(15, len(slower))
        self.assertTrue(all(515_000_000 <= period < 520_000_000 for period in slower), slower)
        self.assertEqual([515_000_000] * 13, slower[2:])


class NativeBeatSpanController156Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native.NativeControllerTests.setUpClass()

    @classmethod
    def tearDownClass(cls):
        native.NativeControllerTests.tearDownClass()

    def setUp(self):
        self.h = native.NativeControllerTests(methodName='runTest')
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)

    def test_TEST156_the_controller_has_the_beat_once_the_hud_spans_one_and_a_quarter_seconds(self):
        h, terrain = self.h, native.textured()
        for frame in range(14):
            h.now += 100_000_000
            self.assertEqual(1, h.observe(h.scene(2, 2, terrain, beat=True)))
            # Frame 13 is the first whose midpoint is 1.25 s after the first one.
            self.assertEqual(native.PERIOD if frame == 13 else 0, h.status().beat_period_ns, frame)


if __name__ == '__main__':
    unittest.main()
