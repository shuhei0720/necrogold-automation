"""Slowed fixture clock for the host-timed cases of TEST117, TEST118 and TEST120.

A staged copy of the shared fakes whose running clock advances
NG2Fake.slowdown times slower than the host's (1 is the shared behaviour).
The product's time bounds (a 10 ms send window, a worker's 100 ms bound, a
150 ms picture budget) then allow that many times more host time, so a slow
moment of a shared runner no longer fails a case that the same sources pass.
The shared file stays byte-identical: check_runtime120 pins it.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FACTOR = 4  # runtime117Slowdown, runtime118Slowdown and runtime120Slowdown in the Swift fixtures.


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('shared fakes clock boundary changed: ' + old[:100])
    return source.replace(old, new)


def slowed_fakes(stage):
    text = (HERE / 'ngg2_runtime_fakes.swift').read_text()
    text = replace_once(text, '    static var fixedClock: UInt64?\n',
        '    static var fixedClock: UInt64?\n'
        '    static var slowdown: UInt64 = 1, slowdownBase: UInt64 = 0\n')
    text = replace_once(text, 'offset = 0; fixedClock = nil; fixedCaptureAdvance',
        'offset = 0; fixedClock = nil; slowdown = 1; slowdownBase = 0; fixedCaptureAdvance')
    text = replace_once(text,
        'lock.fixtureLocked { fixedClock ?? (DispatchTime.now().uptimeNanoseconds + offset) }',
        'lock.fixtureLocked {\n'
        '            if let value = fixedClock { return value }\n'
        '            let host = DispatchTime.now().uptimeNanoseconds\n'
        '            return (slowdown == 1 ? host : slowdownBase + (host - slowdownBase) / slowdown) + offset\n'
        '        }')
    target = stage / 'ngg2_runtime_fakes.swift'
    target.write_text(text)
    return target


def emitted_factor(path, marker):
    """The factor that the Swift fixture itself printed in a case's output.

    A receipt records this, not the constant above alone: every line that
    starts with ``marker`` has to carry host_clock_slowdown == FACTOR, and
    there has to be at least one.
    """
    values = [json.loads(line.split(marker, 1)[1]).get('host_clock_slowdown')
              for line in Path(path).read_text().splitlines() if line.startswith(marker)]
    if not values or any(value != FACTOR for value in values):
        raise ValueError('slowed clock factor in %s: %r, expected %d' % (Path(path).name, values, FACTOR))
    return FACTOR
