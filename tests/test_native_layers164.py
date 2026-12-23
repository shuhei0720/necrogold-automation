"""TEST164: a test that runs on an earlier-rule copy leaves the rest of its class on the product.

``tests/native_layers.py`` runs single named tests of a class on a copy of
the core without one rule.  Their set-up also sets shared state: the
controller tests take the library from a helper class that other modules use
as well.  Until TEST164 that state stayed after the first such test, so every
later test of the class ran on the copy while it was meant for the product.
"""
import ctypes
import sys
import types
import unittest

import tests
from tests import native_layers
from tests import test_native_cycle094 as cycle


class Shared:
    """A helper class of its own module, as the controller tests' owner of the library."""
    lib = 'product'


def example():
    """A class as the partly layered modules are: set-up on a shared owner, one named test."""
    seen = []

    @native_layers.without_doorway_wait('test_b_named')
    class Example(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            Shared.lib = 'copy' if getattr(cls, 'WITHOUT_DOORWAY_WAIT_TWIN', False) else 'product'
            seen.append(('set up', Shared.lib))

        @classmethod
        def tearDownClass(cls):
            seen.append(('torn down', Shared.lib))

        def test_a_before(self): seen.append(('a', Shared.lib))
        def test_b_named(self):
            seen.append(('b', Shared.lib))
            Shared.lazy = Shared.lib  # state made during the test belongs to the copy as well
        def test_c_after(self): seen.append(('c', Shared.lib, getattr(Shared, 'lazy', None)))
    return Example, seen


class NativeLayers164Tests(unittest.TestCase):
    def test_the_state_of_the_copy_ends_with_the_named_test(self):
        cls, seen = example()
        order = ('test_a_before', 'test_b_named', 'test_c_after', 'test_b_named', 'test_a_before')
        result = unittest.TestResult()
        unittest.TestSuite([cls(name) for name in order]).run(result)
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        self.assertEqual([('set up', 'product'), ('a', 'product'), ('set up', 'copy'), ('b', 'copy'),
                          ('c', 'product', None), ('b', 'copy'), ('a', 'product'),
                          ('torn down', 'copy'), ('torn down', 'product')], seen)
        self.assertEqual(('product', False), (Shared.lib, hasattr(Shared, 'lazy')))

    def test_a_failing_named_test_leaves_the_product_too(self):
        cls, seen = example()
        cls.test_b_named = lambda self: self.fail(Shared.lib)
        result = unittest.TestResult()
        unittest.TestSuite([cls('test_b_named'), cls('test_a_before')]).run(result)
        self.assertEqual(1, len(result.failures))
        self.assertIn('copy', result.failures[0][1])
        self.assertIn(('a', 'product'), seen)

    def test_a_module_first_loaded_by_a_named_test_stays_with_the_copy(self):
        # The controller tests import other test modules inside a test.
        name, seen = 'tests.loaded_by_a_named_test', []

        def loaded():
            """Import the module as Python does: once, then from sys.modules."""
            if name not in sys.modules:
                module = types.ModuleType(name)
                module.Row = type('Row', (ctypes.Structure,), {
                    '__module__': name, '_fields_': [('x', ctypes.c_int)], 'read': lambda row: row.x})
                sys.modules[name] = tests.loaded_by_a_named_test = module
            return sys.modules[name]

        @native_layers.without_doorway_wait('test_b_named')
        class Example(unittest.TestCase):
            def use(self):
                module = loaded()
                self.assertEqual(5, module.Row(5).read())
                seen.append((self._testMethodName, module, getattr(module.Row, 'lib', None)))
                module.Row.lib = self._testMethodName

            def test_a_plain(self): self.use()
            def test_b_named(self): self.use()
        result = unittest.TestResult()
        self.addCleanup(lambda: (sys.modules.pop(name, None), vars(tests).pop('loaded_by_a_named_test', None)))
        unittest.TestSuite([Example(test) for test in (
            'test_b_named', 'test_a_plain', 'test_b_named', 'test_a_plain')]).run(result)
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        copy, product = seen[0][1], seen[1][1]
        self.assertIsNot(copy, product)
        self.assertEqual([('test_b_named', copy, None), ('test_a_plain', product, None),
                          ('test_b_named', copy, 'test_b_named'), ('test_a_plain', product, 'test_a_plain')], seen)
        self.assertEqual((product, product), (sys.modules[name], tests.loaded_by_a_named_test))

    def test_the_controller_tests_go_back_to_the_library_of_their_class(self):
        from tests import test_native_partial_entry097 as entry

        class Watched(entry.NativePartialEntry097Tests):
            used = []

            def setUp(self):
                super().setUp()
                type(self).used.append((self._testMethodName, self.h.lib._name, cycle.NativeCycle094Tests.lib._name))
        named = 'test_partial_relation_still_requires_same_decision_and_independent_strict_zero'
        plain = 'test_remote_stone_to_dirt_keeps_observation_credit'
        result = unittest.TestResult()
        unittest.TestSuite([Watched(name) for name in (plain, named, plain)]).run(result)
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        libraries = [(name == named, lib, shared) for name, lib, shared in Watched.used]
        first = libraries[0][1]
        self.assertEqual({(False, first, first)}, {row for row in libraries if not row[0]})
        self.assertNotIn(first, [lib for layered, lib, _ in libraries if layered])


if __name__ == '__main__':
    unittest.main()
