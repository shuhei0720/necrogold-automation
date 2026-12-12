"""The numeric block of NG2Ring.c is the one the generator makes from its JSON.

Moved from the per-version CI tests (patches/loopctrl/test_device_ci105-109.py,
removed in the TEST143 cleanup) without changing an assertion.
"""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


class GeneratedConstantsTests(unittest.TestCase):
    def test_closed105_block_in_the_ring_source_matches_its_generator_and_features(self):
        root=HERE.parents[1]
        generator_path=root/'tools/ring_native/generate_closed105.py'
        spec=importlib.util.spec_from_file_location('generated_constants_closed105_numeric_generator',generator_path)
        generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
        self.assertEqual(generator_path.resolve(),Path(generator.__file__).resolve())
        block=generator.generated_block(root/'necroprobe/closed_container_features105.json')
        source=(HERE/'ngg2/NG2Ring.c').read_text()
        self.assertEqual(1,source.count(generator.BEGIN))
        self.assertEqual(1,source.count(generator.END))
        self.assertIn(block,source,'compiled native constants must match the fixed numeric feature source')


if __name__ == '__main__':
    unittest.main()
