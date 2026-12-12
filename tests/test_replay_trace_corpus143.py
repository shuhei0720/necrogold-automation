"""TEST143 trace tools: replay a whole corpus of traces, and explain one call.

``corpus`` replays every received trace with one core and gives, per run,
``same`` or the first call that differs.  ``explain`` names the lines of
NG2Controller.c that one call executed, the lines that set the stop reason
first.  The traces come from the TEST060 synthetic goal world
(tests/test_native_goal_world.py) run through the product controller: a host
run of the production C calls, not an iPhone recording.  The tools are run as
the command line the developer uses.
"""
import base64
import ctypes as C
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
import replay_trace as rt  # noqa: E402
import test_native_goal_world as world  # noqa: E402
from test_native_replay_trace142 import TracedGoalRun  # noqa: E402

TOOL = ROOT / 'tools' / 'replay_trace.py'
CONTROLLER = rt.CORE / 'NG2Controller.c'
BEGIN = 7
RESULT_OFFSET = 8  # sequence (I), kind (H), pad (H), then the result (i)


def trace_entry(raw):
    """The device form of a trace: raw deflate, base64, lengths and hash."""
    deflater = zlib.compressobj(6, zlib.DEFLATED, -15)
    packed = deflater.compress(raw) + deflater.flush()
    return {'schema': rt.SCHEMA, 'level': 0, 'encoding': 'deflate-raw', 'raw_bytes': len(raw),
            'raw_sha256': hashlib.sha256(raw).hexdigest(), 'compressed_bytes': len(packed),
            'limit_bytes': 512 * 1024, 'data_base64': base64.b64encode(packed).decode()}


def run_zip(folder, run_id, raw):
    """A received run ZIP whose terminal record holds the trace (none when raw is None)."""
    controller = {'terminal': 1}
    if raw is not None:
        controller['trace'] = trace_entry(raw)
    record = {'schema': 'ngg2-cycle-record-v1', 'kind': 'terminal', 'sequence': 1,
              'payload': {'controller': controller}}
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ('test-126-%s.zip' % run_id)
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr('test-126/cycle-%s/records/record-0001-terminal.json' % run_id, json.dumps(record))
    return path


def section(out, title):
    """The (line, text) rows printed under a title of the explain output."""
    if title not in out:
        return []
    rows = []
    for line in out.split(title, 1)[1].splitlines()[1:]:
        match = re.match(r'^\s+(\d+)  (.+)$', line)
        if not match:
            break
        rows.append(match.groups())
    return rows


def tool(*args):
    done = subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


class ReplayCorpusAndExplainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='ng2-trace143-')
        root = Path(cls.temp.name)
        (root / 'world').mkdir()
        lib, _, _ = world.compile_world(root / 'world', controller=rt.SHIM)
        run = TracedGoalRun(lib, rt.bind(C.CDLL(lib._name)), 3, 7, 60 * world.MS, 0).run()
        cls.raw = run.exports[0]
        cls.trace = rt.Trace(cls.raw)
        cls.final = rt.status(run.final_bytes)
        # The same run with one recorded result changed: the first BEGIN that
        # succeeded after the saved image now reads as refused.
        h = cls.trace.header
        index = next(i for i, row in enumerate(cls.trace.calls)
                     if row['kind'] == BEGIN and row['result'] == 1 and row['sequence'] >= h['image_call'])
        cls.changed_call = cls.trace.calls[index]['sequence']
        changed = bytearray(cls.raw)
        struct.pack_into('<i', changed, rt.HEADER + index * rt.CALL.size + RESULT_OFFSET, 0)
        cls.corpus = root / 'corpus'
        cls.same = run_zip(cls.corpus / 'a', '0' * 31 + '1', cls.raw)
        cls.changed = run_zip(cls.corpus / 'b', '0' * 31 + '2', bytes(changed))
        cls.empty = run_zip(cls.corpus / 'c', '0' * 31 + '3', None)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def row(self, out, path):
        rows = [line for line in out.splitlines() if str(path) in line]
        self.assertEqual(1, len(rows), out)
        return rows[0]

    def test_corpus_gives_same_for_every_trace_the_recorded_core_replays_alike(self):
        code, out, err = tool('corpus', self.corpus / 'a')
        self.assertEqual(0, code, err)
        replayed = self.trace.header['calls_total'] - self.trace.header['image_call']
        self.assertTrue(self.row(out, self.same).startswith('same'), out)
        self.assertIn('%d calls' % replayed, self.row(out, self.same))
        self.assertEqual('same 1', out.splitlines()[-1])

    def test_corpus_names_the_first_differing_call_and_the_runs_without_a_trace(self):
        code, out, err = tool('corpus', self.corpus)
        self.assertEqual(1, code, err)
        self.assertTrue(self.row(out, self.same).startswith('same'), out)
        changed = self.row(out, self.changed)
        self.assertTrue(changed.startswith('different'), out)
        self.assertIn('first difference at call %d (BEGIN result: recorded 0, replayed 1)' % self.changed_call,
                      changed)
        self.assertTrue(self.row(out, self.empty).startswith('no trace'), out)
        self.assertEqual('different 1, no trace 1, same 1', out.splitlines()[-1])

    def test_corpus_replays_the_runs_a_returned_session_holds_only_as_records(self):
        # Review of 2026-12-13: a returned folder holds the last run of each
        # campaign whole, and every other run as runs/test-126-<id>.records.zip
        # inside session-<id>.zip.  Those runs were skipped without a row.
        folder = self.corpus.parent / 'returned'
        folder.mkdir(exist_ok=True)
        run_id = '0' * 31 + '4'
        session = folder / 'session-20261213-0900.zip'
        with zipfile.ZipFile(session, 'w') as archive:
            archive.writestr('runs/test-126-%s.records.zip' % run_id, self.same.read_bytes())
            archive.writestr('session.json', '{}')
        code, out, err = tool('corpus', folder)
        self.assertEqual(0, code, err)
        row = self.row(out, 'runs/test-126-%s.records.zip' % run_id)
        self.assertTrue(row.startswith('same'), out)
        self.assertEqual('same 1', out.splitlines()[-1])

    def test_explain_gives_the_call_that_set_the_stop_reason_and_the_call_that_ended_the_run(self):
        # The world run sees its goods (reason 1) on one call and ends on a
        # later one, as the TEST143 device runs did with their reasons.
        self.assertEqual((1, 1), (self.final.terminal, self.final.reason))
        code, out, err = tool('explain', self.same)
        self.assertEqual(0, code, err)
        sections = out.rstrip('\n').split('\n\n')
        heads = [part.splitlines()[0] for part in sections]
        self.assertEqual(2, len(heads), out)
        calls = [int(re.match(r'^call (\d+) ', head).group(1)) for head in heads]
        self.assertLess(calls[0], calls[1])
        self.assertIn(') = the call that set its stop reason; stop reason after the call: GOODS (1): ', heads[0])
        self.assertIn(') = the first call after which the controller is terminal; '
                      'stop reason after the call: GOODS (1): ', heads[1])
        source = CONTROLLER.read_text(errors='replace').split('\n')
        named = section(sections[0], 'executed lines that name this reason:')
        self.assertTrue(named, out)
        for part in sections:
            rows = section(part, 'executed lines that name this reason:')
            others = section(part, 'other executed lines that can set a reason')
            for number, text in rows + others:
                self.assertEqual(source[int(number) - 1].strip()[:160], text)
                self.assertRegex(text, rt.REASON_LINE)
            for _, text in rows:
                self.assertIn('NG2_REASON_GOODS', text)
            for _, text in others:
                self.assertNotIn('NG2_REASON_GOODS', text)
        # The ending call passes on the stored reason (or names it).
        ending = (section(sections[1], 'executed lines that name this reason:')
                  + section(sections[1], 'other executed lines that can set a reason'))
        self.assertTrue(any('s.reason' in text or 'NG2_REASON_GOODS' in text for _, text in ending), out)

    def test_explain_of_an_earlier_call_gives_only_that_calls_lines(self):
        h = self.trace.header
        tick = next(row['sequence'] for row in self.trace.calls if row['kind'] == 6 and row['sequence'] > h['image_call'])
        code, out, err = tool('explain', self.same, '--call', tick)
        self.assertEqual(0, code, err)
        self.assertTrue(out.startswith('call %d (TICK): ' % tick), out)
        self.assertNotIn('terminal', out.splitlines()[0])
        functions = re.findall(r'^  (\w+)\s+[\d, -]+$', out, re.M)
        self.assertIn('ng2_controller_tick', functions, out)
        self.assertNotIn('ng2_controller_create', functions, out)

    def test_explain_refuses_a_replay_that_differs_from_the_device_run_unless_asked(self):
        # Review of 2026-12-13: explain builds with gcc for gcov, the phone with
        # clang; an explanation of a replay that went another way is not the
        # device's.  It is refused, or given under a warning when asked for.
        code, _, err = tool('explain', self.changed)
        self.assertNotEqual(0, code)
        self.assertIn('the replay differs from the device run: first difference at call %d (BEGIN result'
                      % self.changed_call, err)
        code, out, err = tool('explain', self.changed, '--even-if-different')
        self.assertEqual(0, code, err)
        self.assertTrue(out.startswith('warning: the replay differs from the device run: first difference at '
                                       'call %d (BEGIN result' % self.changed_call), out)

    def test_explain_refuses_a_call_that_was_not_replayed(self):
        code, _, err = tool('explain', self.same, '--call', self.trace.header['image_call'] - 1)
        self.assertNotEqual(0, code)
        self.assertIn('is not among the replayed calls', err)



class ExplainRuleTests(unittest.TestCase):
    """The parts of explain that need no compiled core."""

    def test_the_call_that_set_the_reason_is_found_when_a_later_call_ends_the_run(self):
        # TEST143 device runs: the reason was stored by one call and a later
        # pause made the run terminal with terminal(p,now,p->s.reason).
        rows = [(10, 0, 0), (11, 0, 17), (12, 0, 17), (13, 1, 17), (14, 1, 17)]
        self.assertEqual((11, 13), rt.stop_calls(rows))
        self.assertEqual((13, 13), rt.stop_calls([(12, 0, 0), (13, 1, 1)]))
        # The last change before the end counts.
        self.assertEqual((12, 13), rt.stop_calls([(10, 0, 6), (11, 0, 0), (12, 0, 17), (13, 1, 17)]))
        self.assertEqual((None, None), rt.stop_calls([(10, 0, 0), (11, 0, 0)]))

    def test_a_reason_line_stores_a_reason_or_passes_one_to_a_call(self):
        stores = ['if(!p->s.terminal){p->motion_wait.active=0;p->s.reason=reason;p->s.terminal=1;',
                  'if(p->s.walk_started_ns&&now-p->s.walk_started_ns>=45*SECOND)finish(p,now,NG2_REASON_LIMIT);',
                  'terminal(p,now,p->s.reason);',
                  'cycle_failure(p,now,NG2_RING_KERNEL,NG2_REASON_LATE);',
                  'if(guard){ng2_controller_cancel(p,now,NG2_REASON_SESSION);return 0;}']
        others = ['if(reason!=NG2_REASON_LIMIT||p->handoff.kind!=NG2_HANDOFF_RESTARTED_BUDGET)'
                  'restart_yield_invalidate(p);',
                  'if(reason!=NG2_REASON_LIMIT||!p->handoff.kind)p->handoff_fault=1;',
                  'freeze_stop_detail(p,now,reason,NULL);',
                  'if(p->s.input_state==3&&p->command.kind==NG2_ACTION_MOVE&&reason!=NG2_REASON_GOODS)'
                  'end_visual_wait(p);',
                  'if(p->s.terminal)return 0;']
        for text in stores:
            self.assertRegex(text, rt.REASON_LINE)
        for text in others:
            self.assertNotRegex(text, rt.REASON_LINE)


if __name__ == '__main__':
    unittest.main()
