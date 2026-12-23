"""TEST163 (FR-163-CRACK-STOP): the app side of the cracked-wall stop, checked on the source.

The Swift runtime is compiled and host-tested only on macOS (the release
rehearsal).  These checks read ``NG2Runtime.swift`` and pin the wiring the
Python and C tests rely on, so that a change on one side fails here first:

* the reading runs on the pixels and the Scene of a frame that was analysed,
  and only for the cycle profile;
* a found crack is reported right after the controller was given that frame,
  with that frame's capture and prefix, and the judged image is pinned;
* the terminal record carries ``ngg2-crack-v1`` with the fields
  ``necroprobe.field_session.crack_reading`` reads, and the wall kinds in the
  order of the C constants;
* the judged image is kept right after the terminal image.

A host case that drives the Swift path itself is not written yet (review of
TEST163, reading and app P2-5: recorded as remaining).
"""
import re
import unittest
from pathlib import Path

from necroprobe import field_session

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT/'patches'/'loopctrl'/'ngg2'


def flat(text):
    return re.sub(r'\s+', ' ', text)


class CrackWiring163Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.swift = (CORE/'NG2Runtime.swift').read_text(encoding='utf-8')
        cls.flat = flat(cls.swift)
        cls.header = (CORE/'NG2Core.h').read_text(encoding='utf-8')

    def test_the_reading_runs_on_an_analysed_frame_of_the_cycle_profile(self):
        self.assertEqual(1, self.swift.count('ng2_crack_scan_rgba('))
        analyse = self.flat.index('let analyzed = analysisRGBA.withUnsafeBytes { ng2_analyze_rgba(')
        scan = self.flat.index('ng2_crack_scan_rgba(')
        self.assertLess(analyse, scan)
        self.assertIn('if analyzed == 0 && Self.isCycleProfile(run.profile) { _ = analysisRGBA.withUnsafeBytes { '
                      'ng2_crack_scan_rgba($0.bindMemory(to: UInt8.self).baseAddress, analysisRGBA.count, '
                      'NG2Raster.stride, scene, &analysis.crack) } }', self.flat)
        self.assertNotIn('ng2_crack_scan_rgba', self.flat[analyse:scan].replace('ng2_analyze_rgba', ''))

    def test_a_found_crack_is_reported_for_the_frame_the_controller_was_just_given(self):
        self.assertEqual(1, self.swift.count('ng2_controller_crack_at('))
        report = self.flat.index('ng2_controller_crack_at(')
        observe = self.flat.rindex('ng2_controller_observe_at(core, scene, frame.id, frame.start, frame.end, '
                                   'frame.prefix, frame.stable ? 1 : 0, observeStart)', 0, report)
        between = self.flat[observe:report]
        self.assertNotIn('ng2_controller_tick(', between)
        self.assertNotIn('ng2_controller_begin(', between)
        self.assertIn('let crack = frame.analysis.crack let crackTaken = crack.found == 1 && '
                      'Self.isCycleProfile(run.profile) && ng2_controller_crack_at(core, frame.id, frame.prefix, '
                      'crack.kind, crack.x, crack.y, crack.score, Self.now()) == 1', self.flat)
        pin = self.flat.index('if crackTaken { self.pinDispatchSourceLocked(run, frame.id) }')
        self.assertLess(report, pin)
        self.assertLess(self.flat.index('run.images.append(frame)', report), pin,
                        'the frame is among the recent images when it is pinned')

    def test_the_terminal_record_matches_the_reader(self):
        self.assertIn('var crack = NG2ControllerCrack(); ng2_controller_crack(core, &crack)', self.flat)
        record = re.search(r'result\["crack"\] = \.object\(\[(.*?)\]\)', self.flat)
        self.assertIsNotNone(record)
        fields = dict(re.findall(r'"([a-z_]+)": ([^,\]]+(?:\([^)]*\))?)', record.group(1)))
        self.assertEqual({'schema': '.string("ngg2-crack-v1")', 'valid': '.bool(crack.valid == 1)',
                          'x': 'integer(crack.x)', 'y': 'integer(crack.y)', 'score': 'integer(crack.score)',
                          'phase': 'integer(crack.phase)', 'capture_id': 'number(crack.capture_id)',
                          'prefix': 'number(crack.prefix)', 'at_ns': 'number(crack.at_ns)'},
                         {key: value for key, value in fields.items() if key != 'kind'})
        self.assertIn('"kind": .string(crackKinds.indices.contains(crackKind) ? crackKinds[crackKind] : "none")',
                      record.group(1))
        kinds = re.search(r'let crackKinds = \[([^\]]*)\]', self.flat).group(1)
        kinds = [name.strip().strip('"') for name in kinds.split(',')]
        constants = {name.lower(): int(value) for name, value in
                     re.findall(r'\bNG2_CRACK_(NONE|DIRT|BRICK|COBBLE)=(\d+)', self.header)}
        self.assertEqual(0, constants.pop('none'))
        self.assertEqual({'dirt': 1, 'brick': 2, 'cobble': 3}, constants)
        self.assertEqual(['none', 'dirt', 'brick', 'cobble'], kinds)
        self.assertEqual(constants, {name: index for index, name in enumerate(kinds) if index})
        self.assertEqual({'dirt', 'brick'}, set(field_session.CRACK_WALLS),
                         'the reader shows the two kinds a stop can name')
        self.assertIn('"paused": integer(s.paused)', self.flat)
        self.assertIn('String(format: "capture-%06llu.png", frame.id)', self.flat)

    def test_the_judged_image_is_kept_right_after_the_terminal_image(self):
        self.assertIn('for id in [run.terminalCaptureID, run.crackCaptureID, run.found?.id].compactMap({ $0 }) '
                      '+ initial', self.flat)
        self.assertIn('run.crackCaptureID = snapshot.crack.valid == 1 && snapshot.crack.capture_id != 0 ? '
                      'snapshot.crack.capture_id : nil', self.flat)
        self.assertIn('snapshot.crack.valid == 1 ? snapshot.crack.capture_id : 0]', self.flat)


if __name__ == '__main__':
    unittest.main()
