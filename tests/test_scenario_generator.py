from __future__ import annotations

import unittest

from src.scenario.schemas.scenario import Scenario, ScenarioContext, ScenarioPersona, ScenarioTurn
from src.scenario.schemas.variation import ScenarioTag
from src.scenario.services.scenario_generator import (
    ScenarioGenerationRequest,
    ScenarioGenerator,
)


class ScenarioGeneratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.generator = ScenarioGenerator()
        self.seed = Scenario(
            scenario_id="SCN-SEED-001",
            project_id="PRJ-001",
            title="Seed scenario",
            category="wellness",
            description="Base scenario",
            severity_level="medium",
            user_profile={"age": 32, "occupation": "office_worker"},
            initial_context={"sleep_hours": 4.5, "stress_level": "high"},
            tags=["seed", "sleep"],
            tag_objects=[ScenarioTag(key="dataset", value="seed", source="manual")],
            persona=ScenarioPersona(profile={"age": 32}, preferences={"tone": "calm"}),
            context=ScenarioContext(data={"sleep_hours": 4.5}),
            turns=[
                ScenarioTurn(
                    scenario_ref_id="seed-internal",
                    turn_no=1,
                    speaker="user",
                    user_input="I cannot sleep well.",
                )
            ],
        )

    def test_generate_creates_generated_scenario_with_lineage(self) -> None:
        generated = self.generator.generate(
            self.seed,
            ScenarioGenerationRequest(
                variation_type="context",
                strategy="increase risk factor",
                generated_by="pipeline",
                initial_context_patch={"coffee_cups": 6},
                variation_parameters={"coffee_cups": 6},
                tags_to_add=["generated", "expansion"],
            ),
        )

        self.assertEqual(generated.source_type, "generated")
        self.assertEqual(generated.parent_id, "SCN-SEED-001")
        self.assertIsNotNone(generated.variation)
        self.assertEqual(generated.variation.parent_id, "SCN-SEED-001")
        self.assertEqual(generated.initial_context["coffee_cups"], 6)
        self.assertIn("generated", generated.tags)
        self.assertEqual(generated.turns[0].scenario_ref_id, generated.scenario_id)

    def test_generate_applies_turn_and_persona_overrides(self) -> None:
        generated = self.generator.generate(
            self.seed,
            ScenarioGenerationRequest(
                variation_type="persona",
                generated_by="llm",
                persona_patch={"profile": {"age": 57}, "constraints": {"time": "limited"}},
                turn_overrides={1: {"user_input": "I also have chest discomfort."}},
                tag_objects_to_add=[ScenarioTag(key="variant", value="persona", source="llm")],
            ),
        )

        self.assertEqual(generated.persona.profile["age"], 57)
        self.assertEqual(generated.persona.constraints["time"], "limited")
        self.assertEqual(generated.turns[0].user_input, "I also have chest discomfort.")
        self.assertTrue(any(tag.value == "persona" for tag in generated.tag_objects))


if __name__ == "__main__":
    unittest.main()
