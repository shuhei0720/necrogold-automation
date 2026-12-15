"""TEST153: a boundary stop says at once that the loop continues after collection.

TEST152 lap 2 (630116a9): four runs checked the goods (no target) and the
campaign stopped at the storage boundary (``escrow_quota``) before the fifth
restart. iSH printed 「自動周回が停止しました。…回収します」 and collected for
about 5.5 minutes with the game still on the shop screen; only after that did
it say that it would start the next lap by itself. The user read it as a stop.

``sh run.sh`` (field_session) continues by itself after a boundary. It tells
its child so (an environment variable), and the child's stop notice then names
the boundary, says it is not a fault and asks the user not to touch the phone.
Other stops, and runs outside field_session, keep the earlier notice.
"""
import os
from pathlib import Path
import sys
import tempfile
import unittest

from necroprobe import campaign116 as campaign
from necroprobe import field_session


EARLIER = '自動周回が停止しました。ここから全周の画像・記録を回収します。'


def native(reason, children=4):
    return {'stop_reason': reason, 'children': [{'index': i} for i in range(children)]}


class BoundaryNotice153Tests(unittest.TestCase):
    def test_TEST153_boundary_stop_under_run_sh_says_it_continues(self):
        for reason in field_session.BOUNDARIES:
            with self.subTest(reason=reason):
                text = campaign.stop_notice(native(reason), continues=True)
                self.assertNotIn('自動周回が停止しました', text)
                self.assertIn(campaign.BOUNDARY_WORDS[reason], text)
                self.assertIn('自動で次の周を始めます', text)
                self.assertIn('触らず', text)
                self.assertIn('4回分', text)

    def test_TEST153_escrow_quota_names_both_of_its_conditions(self):
        """The storage boundary is the 16-run cap or the phone's free space."""
        words = campaign.BOUNDARY_WORDS['escrow_quota']
        self.assertIn('16回', words)
        self.assertIn('空き容量', words)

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


if __name__ == '__main__':
    unittest.main()
