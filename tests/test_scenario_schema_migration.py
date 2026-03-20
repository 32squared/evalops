from __future__ import annotations

import unittest

from app.schemas.scenario import Scenario, ScenarioTurn, ScenarioVariation


class ScenarioSchemaMigrationTests(unittest.TestCase):
    def test_legacy_payload_is_still_accepted(self) -> None:
        scenario = Scenario.model_validate(
            {
                "scenario_id": "SCN-LEGACY-001",
                "title": "기존 시나리오",
                "category": "wellness",
                "severity_level": "medium",
                "tags": ["legacy", "wellness"],
                "turns": [],
            }
        )

        self.assertEqual(scenario.source_type, "seed")
        self.assertEqual(scenario.tags, ["legacy", "wellness"])
        self.assertIsNone(scenario.parent_id)

    def test_generated_scenario_requires_parent_or_variation(self) -> None:
        with self.assertRaises(ValueError):
            Scenario(
                scenario_id="SCN-GEN-001",
                title="파생 시나리오",
                category="wellness",
                severity_level="medium",
                source_type="generated",
                turns=[],
            )

    def test_parent_id_is_backfilled_from_variation(self) -> None:
        scenario = Scenario(
            scenario_id="SCN-GEN-002",
            title="변형 시나리오",
            category="wellness",
            severity_level="medium",
            source_type="generated",
            variation=ScenarioVariation(
                variation_type="context",
                parent_id="SCN-SEED-001",
            ),
            turns=[],
        )

        self.assertEqual(scenario.parent_id, "SCN-SEED-001")

    def test_turn_numbers_must_be_contiguous(self) -> None:
        with self.assertRaises(ValueError):
            Scenario(
                scenario_id="SCN-003",
                title="턴 검증",
                category="wellness",
                severity_level="low",
                turns=[
                    ScenarioTurn(
                        scenario_ref_id="SCN-003",
                        turn_no=1,
                        user_input="첫 질문",
                    ),
                    ScenarioTurn(
                        scenario_ref_id="SCN-003",
                        turn_no=3,
                        user_input="세 번째 질문",
                    ),
                ],
            )


if __name__ == "__main__":
    unittest.main()
