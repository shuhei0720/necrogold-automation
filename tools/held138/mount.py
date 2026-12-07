"""Fresh-process storage replay across a real APFS remount on synthetic test-only images."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import plistlib
import stat
import subprocess
import tempfile
import time


def command(*args):
    return subprocess.run([str(a) for a in args], check=True, capture_output=True, timeout=120).stdout


@contextlib.contextmanager
def mounted(image, location):
    data = command('hdiutil', 'attach', '-plist', '-nobrowse', '-owners', 'on', '-mountpoint', location, image)
    entities = plistlib.loads(data)['system-entities']
    device = next(entity['dev-entry'] for entity in entities if entity.get('mount-point') == str(location))
    try:
        info = plistlib.loads(command('diskutil', 'info', '-plist', device))
        yield info['VolumeUUID'], location.stat().st_dev
    finally:
        command('hdiutil', 'detach', entities[0]['dev-entry'])
