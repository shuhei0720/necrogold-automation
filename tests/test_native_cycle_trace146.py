"""TEST146 iSH side: collect and check the run's controller trace parts.

User, 2026-12-13: keep a record that replays the whole run and never lose
part of it; a run near the 64 MiB (compressed) limit stops.  The phone stores
the trace as `trace_part` records before the terminal record, in their own
room (88 MiB as base64 with its records), and the terminal record lists them
with their SHA.  Here the iSH client collects such a run through the TEST094
fake server: the old 4 MiB record total must not refuse it, the list must
name exactly the records before it, the numbering must not skip, and a trace
the phone itself reports incomplete is kept and reported, never dropped.

Fake RPC server and synthetic record bytes; no phone and no real parts (the
parts are inflated and replayed on the computer, tools/replay_trace.py).
"""
import base64
import copy
import hashlib
import unittest

from necroprobe import native_cycle as cycle
from necroprobe.validation import ProbeError
import test_native_cycle_client094 as base094

RUN = base094.RUN
MIB = 1024 * 1024


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def noise(seed, size):
    out, counter = bytearray(), 0
    while len(out) < size:
        out += hashlib.sha256(b'%d-%d' % (seed, counter)).digest()
        counter += 1
    return bytes(out[:size])


def trace_payload(first, count, *, final=False, size=1000, seed=0):
    parts = []
    for offset in range(count):
        packed = noise(seed * 1000 + offset, size)
        parts.append(dict(number=first + offset, final=final and offset == count - 1, raw_bytes=size + 96,
                          raw_sha256=sha(packed), compressed_bytes=len(packed),
                          data_base64=base64.b64encode(packed).decode()))
    return dict(schema='ngg2-trace-part-v1', encoding='deflate-raw', first_number=first, count=count, parts=parts)


def record(sequence, kind, previous, payload):
    return cycle.canonical(dict(schema='ngg2-cycle-record-v1', run_id=RUN, sequence=sequence, kind=kind,
                                cycle=1, previous=previous, payload=payload))


class TraceServer(base094.Server):
    """The TEST094 run with trace records 2..n and the terminal after them."""

    def __init__(self, base, payloads, *, summary=None, terminal=True):
        super().__init__(base)
        previous = sha(self.records[1])
        rows = []
        for index, payload in enumerate(payloads):
            sequence = 2 + index
            self.records[sequence] = record(sequence, 'trace_part', previous, payload)
            previous = sha(self.records[sequence])
            rows.append(dict(sequence=sequence, sha256=previous, first_number=payload['first_number'],
                             count=payload['count']))
        count = sum(payload['count'] for payload in payloads)
        listed = dict(schema='ngg2-trace-parts-v1', complete=True, parts=count, taken=count, next_number=count,
                      streamed_calls=10 * count, broken=False, failed=False, limit_stop=False,
                      raw_bytes=0, compressed_bytes=0, limit_bytes=64 * MIB, records=rows)
        if summary is not None:
            listed = summary(listed)
        kinds = {0: 'session', 1: 'assessment', 513: 'frame'}
        self.terminal = None
        if terminal:
            terminal = 2 + len(payloads)
            self.terminal = terminal
            controller = {} if listed is False else {'trace_parts': listed}
            self.records[terminal] = record(terminal, 'terminal', previous, {'controller': controller})
            kinds[terminal] = 'terminal'
        else:
            # The app stopped after the parts and before the terminal: the
            # phone exports it as an interrupted diagnostic run.
            self.manifest.update(complete=False, interrupted=True)
        kinds.update({2 + index: 'trace_part' for index in range(len(payloads))})
        self.manifest['records'] = [dict(sequence=seq, kind=kinds[seq], cycle=1 if seq != 0 and seq != 513 else 0,
                                         bytes=len(self.records[seq]), sha256=sha(self.records[seq]))
                                    for seq in sorted(self.records)]
        self.manifest['total_bytes'] = len(self.image) + sum(map(len, self.records.values()))


class TraceCollection146Tests(base094.CycleClient094Tests):
    """Only the TEST146 cases; the TEST094 cases run in their own module."""

    def use(self, payloads, **options):
        self.server = TraceServer(self.base, payloads, **options)
        return self.server

    def large(self, records=4, *, final=True):
        # About 1.33 MB each as base64: four are over the old 4 MiB record total.
        return [trace_payload(index, 1, final=final and index == records - 1, size=1_000_000, seed=index)
                for index in range(records)]

    def test_trace_records_past_the_old_record_total_are_collected_and_reported_complete(self):
        self.use(self.large())
        self.assertGreater(cycle.trace_bytes(self.server.manifest), 4 * MIB)
        record = self.collect()
        self.assertTrue(record['resolved'])
        self.assertEqual(self.server.manifest, cycle.verify_evidence(self.base, record))
        for sequence in range(2, 6):
            item = next(row for row in self.server.manifest['records'] if row['sequence'] == sequence)
            path = self.base / ('cycle-' + RUN) / 'records' / cycle.record_name(item)
            self.assertEqual(self.server.records[sequence], path.read_bytes())
        self.assertIn('制御の記録（全体）: 完全。区切り4件', '\n'.join(self.notices))

    def test_trace_records_past_their_own_room_are_refused(self):
        self.use([trace_payload(0, 1, final=True)])
        manifest = self.server.manifest
        rows = [dict(sequence=2 + index, kind='trace_part', cycle=1, bytes=2 * MIB, sha256='e' * 64)
                for index in range(45)]
        manifest['records'] = [row for row in manifest['records'] if row['kind'] != 'trace_part'] + rows
        manifest['records'].sort(key=lambda row: row['sequence'])
        manifest['total_bytes'] = len(self.server.image) + sum(row['bytes'] for row in manifest['records'])
        self.assertGreater(cycle.trace_bytes(manifest), cycle.MAX_TRACE_TOTAL)
        with self.assertRaises(ProbeError):
            cycle.read_manifest(self.server.call('necro_native_cycle', {'mode': 'manifest'}), RUN)

    def test_other_records_keep_their_4_mib_total(self):
        self.use([trace_payload(0, 1, final=True)])
        manifest = self.server.manifest
        manifest['records'][1]['bytes'] = 4 * MIB
        manifest['total_bytes'] = len(self.server.image) + sum(row['bytes'] for row in manifest['records'])
        with self.assertRaises(ProbeError):
            cycle.read_manifest(self.server.call('necro_native_cycle', {'mode': 'manifest'}), RUN)

    def test_a_terminal_list_naming_other_records_is_refused(self):
        def wrong(listed):
            listed['records'][1]['sha256'] = 'f' * 64
            return listed
        self.use(self.large(2), summary=wrong)
        record = self.seed()
        with self.assertRaisesRegex(ProbeError, 'cycle_trace_part'):
            self.collect(record)
        self.assertFalse(record['resolved'])

    def test_trace_records_without_a_terminal_list_are_refused(self):
        self.use(self.large(2), summary=lambda listed: False)
        with self.assertRaisesRegex(ProbeError, 'cycle_trace_part'):
            self.collect()

    def test_a_gap_in_the_part_numbers_is_refused(self):
        payloads = [trace_payload(0, 2), trace_payload(3, 1, final=True)]
        self.use(payloads)
        with self.assertRaisesRegex(ProbeError, 'cycle_trace_part'):
            self.collect()

    def test_a_complete_list_without_its_last_part_is_refused(self):
        self.use(self.large(2, final=False))
        with self.assertRaisesRegex(ProbeError, 'cycle_trace_part'):
            self.collect()

    def test_a_trace_the_phone_reports_incomplete_is_kept_and_reported(self):
        def incomplete(listed):
            listed.update(complete=False, failure='trace_no_room')
            return listed
        self.use(self.large(2, final=False), summary=incomplete)
        record = self.collect()
        self.assertTrue(record['resolved'])
        self.assertIn('制御の記録（全体）: 不完全（trace_no_room）', '\n'.join(self.notices))

    def test_a_part_record_after_the_terminal_is_refused(self):
        self.use([trace_payload(0, 1, final=True)])
        server = self.server
        late = record(server.terminal + 1, 'trace_part', sha(server.records[server.terminal]),
                      trace_payload(1, 1, final=True))
        server.records[server.terminal + 1] = late
        server.manifest['records'].insert(-1, dict(sequence=server.terminal + 1, kind='trace_part', cycle=1,
                                                   bytes=len(late), sha256=sha(late)))
        server.manifest['total_bytes'] += len(late)
        with self.assertRaisesRegex(ProbeError, 'cycle_trace_part'):
            self.collect()

    def test_trace_records_lengthen_the_collection_time(self):
        # The usual 300 s starts before the manifest. Here 301 s have passed
        # once it is read; the trace's own allowance (0.5 s per 64 KiB, about
        # 20 s for these two records) lets the collection finish.
        self.use(self.large(2))
        self.assertLess(cycle.trace_bytes(self.server.manifest), 4 * MIB)
        calls = []

        def clock():
            calls.append(1)
            return 0 if len(calls) <= 3 else 301_000_000_000
        record = self.seed()
        cycle.collect(self.server, self.base, record, notice=self.notices.append, clock=clock)
        self.assertTrue(record['resolved'])

    def test_a_caller_deadline_is_not_lengthened(self):
        self.use(self.large(2))
        calls = []

        def clock():
            calls.append(1)
            return 0 if len(calls) <= 3 else 301_000_000_000
        record = self.seed()
        with self.assertRaisesRegex(ProbeError, 'host_deadline'):
            cycle.collect(self.server, self.base, record, notice=self.notices.append, clock=clock,
                          deadline=300_000_000_000)

    def test_parts_without_a_terminal_record_are_collected_and_reported_incomplete(self):
        # Review P0-2: a run that lost its terminal record stays collectable,
        # as before TEST146; its parts are kept and called incomplete.
        self.use(self.large(2, final=False), terminal=False)
        record = self.collect()
        self.assertTrue(record['resolved'])
        self.assertIn('制御の記録（全体）: 不完全（終了記録なし）', '\n'.join(self.notices))

    def test_parts_without_a_terminal_record_must_still_follow_each_other(self):
        self.use([trace_payload(0, 1), trace_payload(2, 1)], terminal=False)
        with self.assertRaisesRegex(ProbeError, 'cycle_trace_part'):
            self.collect()

    def test_a_run_without_trace_records_is_unchanged(self):
        self.server = base094.Server(self.base)
        record = self.collect()
        self.assertTrue(record['resolved'])
        self.assertEqual(0, cycle.trace_bytes(self.server.manifest))


for _name in dir(base094.CycleClient094Tests):
    if _name.startswith('test_') and _name not in vars(TraceCollection146Tests):
        setattr(TraceCollection146Tests, _name, None)


if __name__ == '__main__':
    unittest.main()
