"""The text checks of source_checks.py on the real patch."""
from pathlib import Path
import subprocess
import unittest

import source_checks

HERE = Path(__file__).resolve().parent


class LegacyStorageCouplingTests(unittest.TestCase):
    def sources(self):
        baseline = subprocess.check_output(['git', 'show',
            '2c6830aaf5c4d825784c7a96b14454681e84b6bf:patches/loopctrl/ngg2.patch'], cwd=HERE)
        return (HERE/'ngg2.patch').read_bytes(), (HERE/'ngg2/NG2Runtime.swift').read_bytes(), baseline

    def test_protected_timeout_and_timer_are_bound_to_actual_work_return(self):
        self.assertEqual({'timeout_work_registered_before_dispatch': True,
            'existing_body_preserved': True, 'maintenance_only_timer_guard': True,
            'retained_read_only_exceptions': ['logs','recent_logs','is_locked']}, source_checks.legacy_storage_coupling(*self.sources()))

    def test_missing_registration_timer_guard_or_extra_protected_work_is_rejected(self):
        current, runtime, baseline = self.sources()
        mutations = (
            current.replace(b'method == "is_locked"', b'method == "tap"'),
            current.replace(b'NG2Runtime.shared.registerLegacyStorageWork(nativeStorageWork)', b'true'),
            current.replace(b'NG2Runtime.shared.storageMaintenanceBlocksLegacy', b'false'),
            current.replace(b'+        let nativeStorageWork = DispatchWorkItem {',
                b'+        let nativeStorageWork = DispatchWorkItem {\n+            work()'),
        )
        for mutated in mutations:
            with self.subTest(kind='protected coupling'), self.assertRaises(ValueError):
                source_checks.legacy_storage_coupling(mutated, runtime, baseline)


if __name__ == '__main__':
    unittest.main()
