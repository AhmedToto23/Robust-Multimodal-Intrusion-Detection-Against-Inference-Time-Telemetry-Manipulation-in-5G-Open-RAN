import sys
import importlib.util
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from evaluation_harness import EvaluationHarness, HarnessConfig
if importlib.util.find_spec("evaluator_interface") is None:
    raise unittest.SkipTest("evaluator_interface.py was never committed to this repository (see docs/KNOWN_GAPS.md)")

from evaluator_interface import (
    EXPECTED_CHECKPOINT_COUNT,
    EXPECTED_MODEL_RUN_COUNT,
    StaticCheckpointEvaluator,
    StubModelEvaluator,
    inspect_checkpoint_inventory,
)


class EvaluatorInterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = EvaluationHarness(config=HarnessConfig())
        cls.cases = cls.harness.expand_cases()
        cls.inspection = inspect_checkpoint_inventory()

    def test_checkpoint_inventory_is_statically_verified_without_loading_tensors(self):
        self.assertTrue(self.inspection.ok)
        self.assertTrue(all(self.inspection.checks.values()))
        self.assertEqual(len(self.inspection.checkpoints), EXPECTED_CHECKPOINT_COUNT)
        self.assertEqual(self.inspection.metadata["combined_model_run_count"], EXPECTED_MODEL_RUN_COUNT)
        self.assertFalse(self.inspection.metadata["checkpoint_loading_performed"])
        self.assertFalse(self.inspection.metadata["inference_performed"])
        self.assertNotIn("torch", sys.modules)
        self.assertNotIn("tensorflow", sys.modules)

    def test_static_evaluator_resolves_case_to_expected_checkpoint_and_blocks_inference(self):
        evaluator = StaticCheckpointEvaluator(self.inspection)
        case = next(
            case
            for case in self.cases
            if case.modality == "multimodal" and case.architecture == "ft_transformer"
        )
        descriptor = evaluator.resolve_checkpoint(case)
        self.assertEqual(descriptor.modality, "multimodal")
        self.assertEqual(descriptor.architecture, "ft_transformer")
        self.assertIn(case.model_seed, descriptor.seeds)
        with self.assertRaises(RuntimeError):
            evaluator.predict_proba(case, np.zeros((2, descriptor.feature_count)))

    def test_stub_evaluator_is_deterministic_and_sensitive_to_case_identity(self):
        case = next(case for case in self.cases if case.config_id == "C01")
        other = next(
            candidate
            for candidate in self.cases
            if candidate.config_id == "C01" and candidate.model_seed != case.model_seed
        )
        evaluator = StubModelEvaluator()
        features = np.ones((3, 4))
        first = evaluator.predict_proba(case, features)
        second = evaluator.predict_proba(case, features)
        third = evaluator.predict_proba(other, features)
        self.assertEqual(first.shape, (3,))
        self.assertTrue(np.array_equal(first, second))
        self.assertFalse(np.array_equal(first, third))
        self.assertTrue(np.all(first >= 0.0))
        self.assertTrue(np.all(first <= 1.0))


if __name__ == "__main__":
    unittest.main()
