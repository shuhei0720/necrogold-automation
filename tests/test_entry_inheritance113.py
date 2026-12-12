"""iSH entries 113-115: what each one inherits, reports and accepts.

Moved from the per-version CI tests (patches/loopctrl/test_device_ci113-115.py,
removed in the TEST143 cleanup) without changing an assertion; only the lines
that read the removed launch scripts test_113.sh-test_115.sh were left out.
"""
from contextlib import redirect_stdout
import io
import unittest
from unittest.mock import patch


class EntryInheritance113Tests(unittest.TestCase):
    def test_new_entry_inherits_same_capabilities_and_keeps_new_label(self):
        from necroprobe import test112, test113
        from necroprobe.native_cycle import IRREGULAR_PROTOCOL
        self.assertTrue(issubclass(test113.DeviceClient113, test112.RestartYieldClient112))
        self.assertIs(test113.DeviceClient113.protocol_spec, IRREGULAR_PROTOCOL)
        self.assertEqual(test112.RestartYieldClient112.required_capabilities, test113.DeviceClient113.required_capabilities)
        self.assertIs(test113.DeviceClient113.yield_after_restart, True)
        self.assertIs(test113.DeviceClient113.allow_restarted_budget, True)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, test113.main(['--check']))
        self.assertEqual('native-device-failures-trial-v113 / 1.98.16-ngg2\n', output.getvalue())
        with patch.object(test113, 'device_main', return_value=7) as main:
            self.assertEqual(7, test113.main(['--recovery']))
        self.assertEqual('113', main.call_args.kwargs['test_number'])
        self.assertIs(main.call_args.kwargs['client_class'], test113.DeviceClient113)

    def test_entry_retains_capabilities_and_bounds_readonly_diagnostics(self):
        from necroprobe import test113, test114
        from necroprobe.native_cycle import IRREGULAR_PROTOCOL
        from necroprobe.validation import ProbeError
        self.assertTrue(issubclass(test114.DeviceClient114, test113.DeviceClient113))
        self.assertIs(test114.DeviceClient114.protocol_spec, IRREGULAR_PROTOCOL)
        self.assertEqual(test113.DeviceClient113.required_capabilities, test114.DeviceClient114.required_capabilities)
        self.assertIs(test114.DeviceClient114.yield_after_restart, True)
        self.assertIs(test114.DeviceClient114.allow_restarted_budget, True)
        self.assertIs(test114.DeviceClient114.diagnostics114, True)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, test114.main(['--check']))
        self.assertEqual('native-device-failures-trial-v114 / 1.98.16-ngg2\n', output.getvalue())
        with patch.object(test114, 'device_main', return_value=7) as main:
            self.assertEqual(7, test114.main(['--recovery']))
        self.assertEqual('114', main.call_args.kwargs['test_number'])
        self.assertIs(main.call_args.kwargs['client_class'], test114.DeviceClient114)
        # Validation has no transport or game side effects.
        client = object.__new__(test114.DeviceClient114)
        client._validate('recent_logs', {'max_elements': 500})
        client._validate('necro_native_status', {'run_id': '1'*32, 'keepalive': False})
        for method, params in (('recent_logs', {'max_elements': True}),
                ('recent_logs', {'max_elements': 501}),
                ('recent_logs', {'max_elements': 500, 'extra': 0}),
                ('necro_native_status', {'run_id': '1'*32, 'keepalive': True}),
                ('necro_native_status', {'run_id': 'x'*32, 'keepalive': False}),
                ('tap', {})):
            with self.assertRaises(ProbeError):
                client._validate(method, params)

    def test_entry_inherits_114_without_new_authority(self):
        from necroprobe import test114, test115
        from necroprobe.native_cycle import IRREGULAR_PROTOCOL
        from necroprobe.validation import ProbeError
        self.assertTrue(issubclass(test115.DeviceClient115, test114.DeviceClient114))
        for key in ('protocol_spec', 'required_capabilities', 'yield_after_restart',
                    'allow_restarted_budget', 'diagnostics114'):
            self.assertIs(getattr(test114.DeviceClient114, key), getattr(test115.DeviceClient115, key))
        self.assertIs(test115.DeviceClient115.protocol_spec, IRREGULAR_PROTOCOL)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, test115.main(['--check']))
        self.assertEqual('native-device-failures-trial-v115 / 1.98.16-ngg2\n', output.getvalue())
        with patch.object(test115, 'device_main', return_value=7) as main:
            self.assertEqual(7, test115.main(['--recovery']))
        self.assertEqual('115', main.call_args.kwargs['test_number'])
        self.assertIs(main.call_args.kwargs['client_class'], test115.DeviceClient115)
        client = object.__new__(test115.DeviceClient115)
        client._validate('recent_logs', {'max_elements': 500})
        client._validate('necro_native_status', {'run_id': '1'*32, 'keepalive': False})
        for method, params in (('recent_logs', {'max_elements': 501}),
                ('necro_native_status', {'run_id': '1'*32, 'keepalive': True}), ('tap', {})):
            with self.assertRaises(ProbeError):
                client._validate(method, params)


if __name__ == '__main__':
    unittest.main()
