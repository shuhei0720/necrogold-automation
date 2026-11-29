"""Managed entry orchestration; fake child processes, no phone or game calls.

Before the new entry exists, the unchanged old entry is the behavioral subject.
Only its fixed device-file path is replaced by a local readable fixture.
"""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ManagedHandover128Tests(unittest.TestCase):
    def trial(self, *, args=('--until-target', '--python-crypto'), helpers=(0, 0), game=0):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary); source = directory/'source folder'; source.mkdir()
            binaries = directory/'bin'; binaries.mkdir(); trace = directory/'trace.jsonl'
            device = directory/'location'; device.write_text('fixture')
            candidate = ROOT/'test_126_managed.sh'
            if not candidate.exists():
                candidate = ROOT/'test_126.sh'
            text = candidate.read_text().replace('/dev/location', str(device))
            (source/'test_126_managed.sh').write_text(text)
            (source/'test_126.sh').write_text('exec python3 -m necroprobe.test126 "$@"\n')
            fake = '#!'+sys.executable+'\n'+'''import json,os,sys
from pathlib import Path
args=sys.argv[1:]
if args[:2] == ['-m','necroprobe.evidence_handover'] and args[2:] == ['--check']:
    print('native-storage-handover-v1 / 1.98.16-ngg2'); raise SystemExit(0)
if args[:2] == ['-m','necroprobe.test126'] and args[2:] == ['--check']:
    print('native-device-failures-trial-v126 / 1.98.16-ngg2'); raise SystemExit(0)
kind='helper' if args[:2] == ['-m','necroprobe.evidence_handover'] else 'game'
with open(os.environ['HANDOVER_FIXTURE_TRACE'],'a') as target:
    target.write(json.dumps([kind,args[2:]])+'\\n')
if kind == 'game': raise SystemExit(int(os.environ['HANDOVER_FIXTURE_GAME']))
path=Path(os.environ['HANDOVER_FIXTURE_COUNTER'])
count=int(path.read_text()) if path.exists() else 0
path.write_text(str(count+1))
values=json.loads(os.environ['HANDOVER_FIXTURE_HELPERS'])
code=values[min(count,len(values)-1)]
if code == 4: print('LoopCtrlを完全終了し、再起動してください。')
raise SystemExit(code)
'''
            (binaries/'python3').write_text(fake); (binaries/'python3').chmod(0o700)
            (binaries/'cat').write_text('#!'+sys.executable+'\nimport time\nwhile True: time.sleep(1)\n')
            (binaries/'cat').chmod(0o700)
            environment = dict(os.environ, PATH=str(binaries)+os.pathsep+os.environ['PATH'],
                HANDOVER_FIXTURE_TRACE=str(trace), HANDOVER_FIXTURE_GAME=str(game),
                HANDOVER_FIXTURE_COUNTER=str(directory/'counter'), HANDOVER_FIXTURE_HELPERS=json.dumps(helpers))
            result = subprocess.run(['sh', str(source/'test_126_managed.sh'), *args],
                cwd=directory, env=environment, capture_output=True, text=True, timeout=12)
            calls = [json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
            return result, calls

    def test_managed_entry_hands_over_before_and_only_after_completed_normal_test(self):
        result, calls = self.trial()
        self.assertEqual(0, result.returncode, result.stdout+result.stderr)
        self.assertEqual([['helper', ['--handover-and-reclaim', '--python-crypto']],
            ['game', ['--until-target', '--python-crypto']],
            ['helper', ['--handover-and-reclaim', '--python-crypto']]], calls)

    def test_pending_before_uses_explicit_recovery_then_handover_and_stops(self):
        result, calls = self.trial(helpers=(3, 0))
        self.assertEqual(0, result.returncode)
        self.assertEqual(['helper', 'game', 'helper'], [kind for kind, _args in calls])
        self.assertEqual(['--recovery', '--python-crypto'], calls[1][1])
        self.assertIn('次回', result.stdout)

    def test_pending_recovery_failure_preserves_records_and_never_falls_through_to_normal(self):
        result, calls = self.trial(helpers=(3,), game=2)
        self.assertEqual(2, result.returncode)
        self.assertEqual([['helper', ['--handover-and-reclaim', '--python-crypto']],
            ['game', ['--recovery', '--python-crypto']]], calls)
        self.assertIn('元の試験', result.stdout)

    def test_failed_handover_before_normal_test_blocks_game_start(self):
        result, calls = self.trial(helpers=(2,))
        self.assertEqual(2, result.returncode)
        self.assertEqual(['helper'], [kind for kind, _args in calls])

    def test_restart_required_instructs_full_restart_without_game_or_input_reset(self):
        result, calls = self.trial(helpers=(4,))
        self.assertEqual(4, result.returncode)
        self.assertEqual(['helper'], [kind for kind, _args in calls])
        self.assertIn('LoopCtrlを完全終了', result.stdout)
        self.assertNotIn('config', result.stdout+result.stderr)

    def test_failed_old_collection_is_not_followed_by_handover(self):
        result, calls = self.trial(game=2)
        self.assertEqual(2, result.returncode)
        self.assertEqual(['helper', 'game'], [kind for kind, _args in calls])

    def test_after_handover_failure_is_not_reported_as_overall_success(self):
        result, calls = self.trial(helpers=(0, 2))
        self.assertEqual(2, result.returncode)
        self.assertEqual(['helper', 'game', 'helper'], [kind for kind, _args in calls])

    def test_recovery_and_finite_modes_keep_original_arguments(self):
        for args in (('--recovery', '--python-crypto'), (), ('--python-crypto',)):
            with self.subTest(args=args):
                result, calls = self.trial(args=args)
                self.assertEqual(0, result.returncode)
                self.assertEqual(['helper', 'game', 'helper'], [kind for kind, _args in calls])
                self.assertEqual(list(args), calls[1][1])

    def test_conflicting_or_unknown_arguments_make_no_helper_or_game_calls(self):
        for args in (('--until-target', '--recovery'), ('--unknown',), ('--python-crypto',)*4):
            with self.subTest(args=args):
                result, calls = self.trial(args=args)
                self.assertEqual(2, result.returncode)
                self.assertEqual([], calls)
