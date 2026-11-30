"""New retained entry orchestration with child processes, never phone/game UI."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class RetainedEntry131Tests(unittest.TestCase):
    def trial(self, *, args=('--until-target', '--python-crypto'), helpers=(0, 0), game=0):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary); source = directory/'source folder'; source.mkdir()
            binaries = directory/'bin'; binaries.mkdir(); trace = directory/'trace.jsonl'
            location = directory/'location'; location.write_text('fixture')
            text = (ROOT/'test_126_retained.sh').read_text().replace('/dev/location', str(location))
            (source/'test_126_retained.sh').write_text(text)
            (source/'test_126.sh').write_text('exec python3 -m necroprobe.test126 "$@"\n')
            fake = '#!'+sys.executable+'\n'+'''import json,os,sys,signal,time
from pathlib import Path
args=sys.argv[1:]
if args[:2] == ['-m','necroprobe.log_retention'] and args[2:] == ['--check']:
    print('native-storage-retention-v131 / 1.98.16-ngg2'); raise SystemExit(0)
if args[:2] == ['-m','necroprobe.test126'] and args[2:] == ['--check']:
    print('native-device-failures-trial-v126 / 1.98.16-ngg2'); raise SystemExit(0)
if args[:2] == ['-m','necroprobe.evidence_handover']:
    raise AssertionError('full original copying must never be invoked')
kind='helper' if args[:2] == ['-m','necroprobe.log_retention'] else 'game'
with open(os.environ['RETENTION_FIXTURE_TRACE'],'a') as target:
    target.write(json.dumps([kind,args[2:]])+'\\n')
if kind == 'game':
    if os.environ['RETENTION_FIXTURE_GAME'] == 'signal':
        os.kill(os.getppid(),signal.SIGTERM); time.sleep(30)
    raise SystemExit(int(os.environ['RETENTION_FIXTURE_GAME']))
path=Path(os.environ['RETENTION_FIXTURE_COUNTER'])
count=int(path.read_text()) if path.exists() else 0
path.write_text(str(count+1))
values=json.loads(os.environ['RETENTION_FIXTURE_HELPERS'])
code=values[min(count,len(values)-1)]
if code == 4: print('LoopCtrlを完全終了し、再起動してください。')
raise SystemExit(code)
'''
            (binaries/'python3').write_text(fake); (binaries/'python3').chmod(0o700)
            (binaries/'cat').write_text('#!'+sys.executable+'\nimport time\nwhile True: time.sleep(1)\n')
            (binaries/'cat').chmod(0o700)
            environment = dict(os.environ, PATH=str(binaries)+os.pathsep+os.environ['PATH'],
                RETENTION_FIXTURE_TRACE=str(trace), RETENTION_FIXTURE_GAME=str(game),
                RETENTION_FIXTURE_COUNTER=str(directory/'counter'), RETENTION_FIXTURE_HELPERS=json.dumps(helpers))
            result = subprocess.run(['sh', str(source/'test_126_retained.sh'), *args],
                cwd=directory, env=environment, capture_output=True, text=True, timeout=12)
            calls = [json.loads(line) for line in trace.read_text().splitlines()] if trace.exists() else []
            return result, calls

    def test_new_entry_cleans_before_and_keeps_current_after_completed_trial_without_fullcopy(self):
        result, calls = self.trial()
        self.assertEqual(0, result.returncode, result.stdout+result.stderr)
        self.assertEqual([['helper', ['--before', '--until-target', '--python-crypto']],
            ['game', ['--until-target', '--python-crypto']],
            ['helper', ['--after', '--python-crypto']]], calls)

    def test_pending_collection_routes_existing_recovery_then_stops_without_new_game(self):
        result, calls = self.trial(helpers=(3, 0))
        self.assertEqual(0, result.returncode)
        self.assertEqual(['helper', 'game', 'helper'], [kind for kind, _args in calls])
        self.assertEqual(['--recovery', '--python-crypto'], calls[1][1])
        self.assertIn('次回', result.stdout)

    def test_incomplete_recovery_is_not_followed_by_cleanup_or_a_new_start(self):
        result, calls = self.trial(helpers=(3,), game=2)
        self.assertEqual(2, result.returncode)
        self.assertEqual(['helper', 'game'], [kind for kind, _args in calls])
        self.assertEqual(['--recovery', '--python-crypto'], calls[1][1])
        self.assertIn('未回収', result.stdout)

    def test_failed_or_interrupted_cleanup_blocks_game_start(self):
        for code in (2, 130):
            with self.subTest(code=code):
                result, calls = self.trial(helpers=(code,))
                self.assertEqual(code, result.returncode)
                self.assertEqual(['helper'], [kind for kind, _args in calls])

    def test_restart_required_is_reported_without_start_or_reset(self):
        result, calls = self.trial(helpers=(4,))
        self.assertEqual(4, result.returncode)
        self.assertEqual(['helper'], [kind for kind, _args in calls])
        self.assertIn('LoopCtrlを完全終了', result.stdout)
        self.assertNotIn('config', result.stdout+result.stderr)

    def test_failed_trial_or_collection_never_runs_after_cleanup(self):
        result, calls = self.trial(game=2)
        self.assertEqual(2, result.returncode)
        self.assertEqual(['helper', 'game'], [kind for kind, _args in calls])

    def test_failed_final_cleanup_never_reports_overall_success(self):
        result, calls = self.trial(helpers=(0, 2))
        self.assertEqual(2, result.returncode)
        self.assertEqual(['helper', 'game', 'helper'], [kind for kind, _args in calls])

    def test_explicit_recovery_and_finite_arguments_keep_existing_entry_semantics(self):
        for args in (('--recovery', '--python-crypto'), (), ('--python-crypto',)):
            with self.subTest(args=args):
                result, calls = self.trial(args=args)
                self.assertEqual(0, result.returncode)
                self.assertEqual(list(args), calls[1][1])
                expected = ['--before']+(['--recovery'] if '--recovery' in args else [])
                expected += ['--python-crypto'] if '--python-crypto' in args else []
                self.assertEqual(expected, calls[0][1])

    def test_invalid_arguments_never_invoke_cleanup_or_game(self):
        for args in (('--until-target', '--recovery'), ('--unknown',), ('--python-crypto',)*4):
            with self.subTest(args=args):
                result, calls = self.trial(args=args)
                self.assertEqual(2, result.returncode)
                self.assertEqual([], calls)

    def test_termination_during_child_stops_without_post_collection_cleanup(self):
        result, calls = self.trial(game='signal')
        self.assertEqual(130, result.returncode, result.stdout+result.stderr)
        self.assertEqual(['helper', 'game'], [kind for kind, _args in calls])
        self.assertIn('保持', result.stdout)


if __name__ == '__main__':
    unittest.main()
