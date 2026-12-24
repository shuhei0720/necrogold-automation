"""TEST153: a boundary stop says at once that the loop continues after collection.

TEST152 lap 2 (630116a9): four runs checked the goods (no target) and the
campaign stopped at the storage boundary (``escrow_quota``) before the fifth
restart. iSH printed 「自動周回が停止しました。…回収します」 and collected for
about 5.5 minutes with the game still on the shop screen; only after that did
it say that it would start the next lap by itself. The user read it as a stop.

``sh run.sh`` (field_session) continues by itself after a boundary when its
checks after collection hold. It tells its child so (an environment variable),
and the child's stop notice then names the boundary's whole range, says that
the next lap starts by itself once every run is confirmed (otherwise the scene
is asked after collection) and asks the user not to touch the phone. Other
stops, runs outside field_session, recoveries, cancels, and stops whose input
is not settled or whose screen is frozen keep the earlier notice (the review of
TEST153, P1-2: the notice must not promise what field_session will not do).
"""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from necroprobe import campaign116 as campaign
from necroprobe import field_session


EARLIER = '自動周回が停止しました。ここから全周の画像・記録を回収します。'


def native(reason, children=4, input_state=0, ui_frozen=False):
    return {'stop_reason': reason, 'children': [{'index': i} for i in range(children)],
            'input_state': input_state, 'ui_frozen': ui_frozen}


class BoundaryNotice153Tests(unittest.TestCase):
    def test_TEST153_boundary_stop_under_run_sh_says_it_continues(self):
        for reason in field_session.BOUNDARIES:
            with self.subTest(reason=reason):
                text = campaign.stop_notice(native(reason), continues=True)
                self.assertNotIn('自動周回が停止しました', text)
                self.assertIn(campaign.BOUNDARY_WORDS[reason], text)
                self.assertIn('自動で次の周を始めます', text)
                self.assertIn('確かめられれば', text, 'the next lap is promised only on its condition')
                self.assertIn('お聞きします', text, 'and the other outcome is said')
                self.assertNotIn('不具合ではありません', text, 'a boundary code also covers stuck runs')
                self.assertIn('触らず', text)
                self.assertIn('4回分', text)

    def test_TEST153_escrow_quota_names_both_of_its_conditions(self):
        """The storage boundary is the 16-run cap or the phone's free space."""
        words = campaign.BOUNDARY_WORDS['escrow_quota']
        self.assertIn('16回', words)
        self.assertIn('空き容量', words)

    def test_TEST153_each_boundary_names_its_whole_range(self):
        """native_limit is any controller reason 14 (48 restarts since TEST166
        ends no campaign at 12 any more, 16 inputs,
        45 s of walking, ...); session is the 48 minute lap or one run's 3
        minutes; run_limit is the 128 runs of one LoopCtrl launch or the lap
        time (NG2Runtime continuousStopReason, the continuation reservation)."""
        for reason, parts in (('native_limit', ('リスタート48回', '入力16回', '歩き45秒')),
                              ('session', ('48分', '3分')),
                              ('run_limit', ('128回', '時間')),
                              ('escrow_quota', ('16回', '空き容量'))):
            for part in parts:
                with self.subTest(reason=reason, part=part):
                    self.assertIn(part, campaign.BOUNDARY_WORDS[reason])

    def test_TEST153_unsettled_input_or_frozen_screen_keeps_the_earlier_notice(self):
        """field_session continues only with input state 0 and no frozen
        screen; such a stop is asked about, so nothing is promised."""
        for reason in field_session.BOUNDARIES:
            for state, frozen in ((3, False), (4, False), (0, True), (0, None), (None, False)):
                with self.subTest(reason=reason, input_state=state, ui_frozen=frozen):
                    self.assertEqual(EARLIER, campaign.stop_notice(
                        native(reason, input_state=state, ui_frozen=frozen), continues=True))

    def test_TEST153_other_stops_and_plain_runs_keep_the_earlier_notice(self):
        for reason in ('unknown', 'cancelled', 'storage', 'owner', 'locked', None):
            with self.subTest(reason=reason):
                self.assertEqual(EARLIER, campaign.stop_notice(native(reason), continues=True))
        for reason in field_session.BOUNDARIES:
            with self.subTest(plain=reason):
                self.assertEqual(EARLIER, campaign.stop_notice(native(reason), continues=False))
        self.assertEqual(EARLIER, campaign.stop_notice({}, continues=True))

    def test_TEST153_every_boundary_has_words(self):
        self.assertEqual(set(field_session.BOUNDARIES), set(campaign.BOUNDARY_WORDS))

    def test_TEST153_run_sh_tells_its_child_that_it_continues_at_boundaries(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary)
            relay = open(os.devnull, 'wb')
            try:
                code, interrupted = field_session.run_child(
                    [sys.executable, '-c',
                     'import os;print(os.environ.get(%r))' % campaign.CONTINUES_ENV],
                    work / 'console.txt', relay, cwd=work)
            finally:
                relay.close()
            self.assertEqual((0, False), (code, interrupted))
            self.assertEqual('1', (work / 'console.txt').read_text().strip())

    def test_TEST153_the_continue_flag_is_read_only_as_the_exact_value(self):
        for value, expected in (('1', True), ('0', False), ('', False), ('yes', False)):
            with self.subTest(value=value):
                self.assertIs(expected, campaign.continues_at_boundary({campaign.CONTINUES_ENV: value}))
        self.assertIs(False, campaign.continues_at_boundary({}))



class BoundaryNoticeRun153Tests(unittest.TestCase):
    """The notice that campaign116.run prints at the stop (the TEST116 fake
    phone of test_continuous_client116, stopping with native_limit)."""

    def notices(self, *, flag, server=None, recovery=False):
        from tests import test_continuous_client116 as fake
        with tempfile.TemporaryDirectory() as temporary:
            dest = Path(temporary)
            base = dest / 'spool' / 'test-116'
            base.mkdir(parents=True)
            server = fake.ContinuousClientRun116Tests.unused_qualified_server(None, base, reason='native_limit')
            said = []
            original = fake.cycle.device_lock
            environment = {campaign.CONTINUES_ENV: '1'} if flag else {}

            def run(**options):
                with patch('necroprobe.native_cycle.device_lock',
                           lambda path=None: original(path or dest / 'device.lock')), \
                        patch.dict(os.environ, environment, clear=False):
                    if not flag:
                        os.environ.pop(campaign.CONTINUES_ENV, None)
                    return campaign.run(server, dest, spool=base, notice=said.append,
                                        clock=lambda: 100, sleep=lambda _: None, **options)
            if recovery:
                server.start_failure = True
                self.assertFalse(run()['ledger']['complete'])
                said.clear()
                run(until_target=False, recovery_only=True)
            else:
                run()
            return said

    def test_TEST153_a_started_lap_that_stops_at_a_boundary_says_it_continues(self):
        said = self.notices(flag=True)
        self.assertNotIn(EARLIER, said)
        self.assertTrue(any(campaign.BOUNDARY_WORDS['native_limit'] in text for text in said), said)

    def test_TEST153_a_recovery_never_promises_the_next_lap(self):
        """field_session does not continue after a recovery-only execution."""
        said = self.notices(flag=True, recovery=True)
        self.assertIn(EARLIER, said)
        self.assertFalse(any('自動で次の周' in text for text in said), said)

    def test_TEST153_outside_run_sh_the_earlier_notice_stays(self):
        said = self.notices(flag=False)
        self.assertIn(EARLIER, said)


if __name__ == '__main__':
    unittest.main()
