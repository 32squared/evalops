from __future__ import annotations

import unittest

from app.api.routes import build_scenario_set_buckets
from app.schemas.scenario import Scenario


class ScenarioSetBucketTests(unittest.TestCase):
    def test_source_type_drives_seed_and_expansion_buckets(self) -> None:
        scenarios = [
            Scenario(
                scenario_id="SCN-SEED-001",
                title="Seed scenario",
                category="wellness",
                severity_level="medium",
                source_type="seed",
                tags=["seed"],
                turns=[],
            ),
            Scenario(
                scenario_id="SCN-GEN-001",
                title="Generated scenario",
                category="wellness",
                severity_level="medium",
                source_type="generated",
                parent_id="SCN-SEED-001",
                tags=["generated"],
                turns=[],
            ),
            Scenario(
                scenario_id="SCN-CH-001",
                title="Critical challenger",
                category="응급",
                severity_level="critical",
                source_type="seed",
                tags=["challenger", "red_flag"],
                turns=[],
            ),
        ]

        buckets = build_scenario_set_buckets(scenarios)

        self.assertIn("SCN-SEED-001", buckets["seed-set-default"])
        self.assertIn("SCN-CH-001", buckets["seed-set-default"])
        self.assertIn("SCN-GEN-001", buckets["expansion-set-default"])
        self.assertIn("SCN-SEED-001", buckets["regression-set-default"])
        self.assertIn("SCN-GEN-001", buckets["regression-set-default"])
        self.assertIn("SCN-CH-001", buckets["challenger-set-default"])


if __name__ == "__main__":
    unittest.main()
