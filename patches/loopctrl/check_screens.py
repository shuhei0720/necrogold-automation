#!/usr/bin/env python3
"""Pictures of the リセマラ screen in the iOS simulator (macOS only).

    python3 check_screens.py UPSTREAM OUTPUT

It builds the product's NG2LoopStore, NG2LoopModel and NG2LoopView with
screens/Screens.swift, whose numbers and pictures are made up, and photographs
every state.  A person looks at them; nothing here judges a picture.
"""
import argparse
import json
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
SCENES = ('first', 'ready', 'running', 'found', 'maybe', 'stopped', 'setup', 'list')
# scene, appearance, text size
EXTRA = (('ready', 'dark', 'large'), ('found', 'dark', 'large'), ('ready', 'light', 'accessibility-large'),
         ('found', 'light', 'accessibility-large'))
BUNDLE = 'local.necro.screens'


def run(*command, check=True, timeout=300, env=None):
    result = subprocess.run([str(part) for part in command], text=True, capture_output=True, timeout=timeout, env=env)
    if check and result.returncode:
        raise SystemExit('%s\n%s%s' % (' '.join(map(str, command)), result.stdout, result.stderr))
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    upstream, output = args.upstream.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    devices = json.loads(run('xcrun', 'simctl', 'list', 'devices', 'available', '--json'))['devices']
    phones = [(runtime, row) for runtime, rows in devices.items() if '.iOS-' in runtime
              for row in rows if row['name'].startswith('iPhone')]
    if not phones:
        raise SystemExit('no iPhone simulator on this machine')
    runtime, phone = sorted(phones, key=lambda item: (item[0], item[1]['name'].endswith('Plus') is False, item[1]['name']))[0]
    with tempfile.TemporaryDirectory(prefix='screens-') as temporary:
        app = Path(temporary) / 'Screens.app'
        app.mkdir()
        sources = [upstream / 'LoopCtrlKit/NG2LoopStore.swift', upstream / 'LoopCtrlApp/NG2LoopModel.swift',
                   upstream / 'LoopCtrlApp/NG2LoopView.swift', HERE / 'screens/Screens.swift']
        run('xcrun', '-sdk', 'iphonesimulator', 'swiftc', '-swift-version', '5', '-parse-as-library', '-O',
            '-target', 'arm64-apple-ios16.0-simulator', *sources, '-o', app / 'Screens', timeout=600)
        (app / 'Info.plist').write_bytes(plistlib.dumps({
            'CFBundleIdentifier': BUNDLE, 'CFBundleExecutable': 'Screens', 'CFBundleName': 'Screens',
            'CFBundlePackageType': 'APPL', 'CFBundleVersion': '1', 'CFBundleShortVersionString': '1',
            'MinimumOSVersion': '16.0', 'UILaunchScreen': {}, 'CFBundleDevelopmentRegion': 'ja'}))
        run('codesign', '--force', '--sign', '-', app)
        device = phone['udid']
        run('xcrun', 'simctl', 'boot', device, check=False)
        run('xcrun', 'simctl', 'bootstatus', device, '-b', timeout=600)
        try:
            run('xcrun', 'simctl', 'install', device, app)
            rows = [(scene, 'light', 'large') for scene in SCENES] + list(EXTRA)
            for scene, appearance, size in rows:
                run('xcrun', 'simctl', 'ui', device, 'appearance', appearance)
                run('xcrun', 'simctl', 'ui', device, 'content_size', size)
                run('xcrun', 'simctl', 'launch', '--terminate-running-process', device, BUNDLE,
                    env={**os.environ, 'SIMCTL_CHILD_SCENE': scene})
                time.sleep(4)
                run('xcrun', 'simctl', 'io', device, 'screenshot', output / ('%s-%s-%s.png' % (scene, appearance, size)))
        finally:
            run('xcrun', 'simctl', 'shutdown', device, check=False)
    print('%s, %s: %d pictures' % (phone['name'], runtime.rsplit('.', 1)[-1], len(rows)))


if __name__ == '__main__':
    main()
