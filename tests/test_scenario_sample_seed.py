from __future__ import annotations

import json
import unittest
from pathlib import Path

from app.schemas.scenario import Scenario


class ScenarioSampleSeedTests(unittest.TestCase):
    def test_sample_scenarios_file_contains_seed_and_generated_examples(self) -> None:
        sample_path = Path("data/samples/scenarios.ko.json")
        self.assertTrue(sample_path.exists())

        payload = json.loads(sample_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(payload), 2)

        scenarios = [Scenario.model_validate(item) for item in payload]
        source_types = {item.source_type for item in scenarios}

        self.assertIn("seed", source_types)
        self.assertIn("generated", source_types)

        generated = next(item for item in scenarios if item.source_type == "generated")
        self.assertIsNotNone(generated.parent_id)
        self.assertIsNotNone(generated.variation)


if __name__ == "__main__":
    unittest.main()
