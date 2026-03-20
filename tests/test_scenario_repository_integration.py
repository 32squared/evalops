from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.repositories.repositories import (
    SQLAlchemyPipelineRepository,
    SQLAlchemyScenarioRepository,
)
from app.schemas.pipeline import ScenarioSet
from app.schemas.scenario import (
    Project,
    Scenario,
    ScenarioContext,
    ScenarioPersona,
    ScenarioTag,
    ScenarioTurn,
    ScenarioVariation,
)
from app.services.pipeline_service import PipelineService
from src.scenario.services.scenario_generator import ScenarioGenerationRequest


class FakeConfigRepo:
    pass


class ScenarioRepositoryIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "scenario_integration.db"
        self.engine = create_engine(
            f"sqlite:///{self.db_path}",
            future=True,
            connect_args={"check_same_thread": False},
        )
        self.session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
            class_=Session,
        )
        Base.metadata.create_all(bind=self.engine)

    def tearDown(self) -> None:
        self.engine.dispose()
        self.tempdir.cleanup()

    def test_repository_round_trip_preserves_generated_metadata(self) -> None:
        with self.session_factory() as db:
            repo = SQLAlchemyScenarioRepository(db)
            repo.create_project(
                Project(
                    project_id="PRJ-INT-001",
                    name="Integration Project",
                    domain_pack="wellness_ko",
                    tags=["integration"],
                )
            )

            created = repo.create_scenario(
                Scenario(
                    id="SCN-INTERNAL-001",
                    scenario_id="SCN-GEN-INT-001",
                    project_id="PRJ-INT-001",
                    title="Generated integration scenario",
                    category="wellness",
                    severity_level="medium",
                    source_type="generated",
                    parent_id="SCN-SEED-BASE-001",
                    variation=ScenarioVariation(
                        variation_type="context",
                        parent_id="SCN-SEED-BASE-001",
                        rule_id="context-intensify-v1",
                        generated_by="integration-test",
                        parameters={"coffee_cups": 5},
                    ),
                    tags=["generated", "integration"],
                    tag_objects=[
                        ScenarioTag(key="dataset", value="generated", source="integration-test"),
                    ],
                    persona=ScenarioPersona(profile={"age": 31}, constraints={"time": "short"}),
                    context=ScenarioContext(
                        data={"sleep_hours": 4},
                        external_facts=[{"type": "lab", "value": "normal"}],
                    ),
                    turns=[
                        ScenarioTurn(
                            scenario_ref_id="SCN-GEN-INT-001",
                            turn_no=1,
                            user_input="잠이 부족해요.",
                        )
                    ],
                )
            )

            fetched = repo.get_scenario("SCN-GEN-INT-001")

        self.assertIsNotNone(fetched)
        self.assertEqual(created.source_type, "generated")
        self.assertEqual(fetched.parent_id, "SCN-SEED-BASE-001")
        self.assertEqual(fetched.variation.variation_type, "context")
        self.assertEqual(fetched.variation.parameters["coffee_cups"], 5)
        self.assertEqual(fetched.tag_objects[0].value, "generated")
        self.assertEqual(fetched.persona.profile["age"], 31)
        self.assertEqual(fetched.context.data["sleep_hours"], 4)
        self.assertEqual(len(fetched.turns), 1)
        self.assertEqual(fetched.turns[0].turn_no, 1)
        self.assertEqual(fetched.turns[0].user_input, "잠이 부족해요.")

    def test_pipeline_expansion_round_trip_updates_target_set(self) -> None:
        with self.session_factory() as db:
            scenario_repo = SQLAlchemyScenarioRepository(db)
            pipeline_repo = SQLAlchemyPipelineRepository(db)

            scenario_repo.create_project(
                Project(
                    project_id="PRJ-INT-002",
                    name="Expansion Project",
                    domain_pack="wellness_ko",
                    tags=["integration"],
                )
            )
            scenario_repo.create_scenario(
                Scenario(
                    id="SCN-INTERNAL-SEED-002",
                    scenario_id="SCN-SEED-INT-002",
                    project_id="PRJ-INT-002",
                    title="Seed integration scenario",
                    category="wellness",
                    severity_level="medium",
                    source_type="seed",
                    tags=["seed"],
                    turns=[
                        ScenarioTurn(
                            scenario_ref_id="SCN-SEED-INT-002",
                            turn_no=1,
                            user_input="원본 시드 질문",
                        )
                    ],
                )
            )
            scenario_repo.create_scenario_set(
                ScenarioSet(
                    scenario_set_id="seed-set-int",
                    name="Seed Set",
                    set_type="seed",
                    scenario_ids=["SCN-SEED-INT-002"],
                    tags=["seed"],
                )
            )
            scenario_repo.create_scenario_set(
                ScenarioSet(
                    scenario_set_id="expansion-set-int",
                    name="Expansion Set",
                    set_type="expansion",
                    scenario_ids=[],
                    tags=["expansion"],
                )
            )

            service = PipelineService(
                scenario_repo=scenario_repo,
                pipeline_repo=pipeline_repo,
                config_repo=FakeConfigRepo(),
            )
            result = service.generate_expansion_set(
                source_scenario_set_id="seed-set-int",
                target_scenario_set_id="expansion-set-int",
                generation_request=ScenarioGenerationRequest(
                    variation_type="persona",
                    generated_by="integration-test",
                    tags_to_add=["generated", "expansion"],
                    persona_patch={"profile": {"age": 45}},
                    variation_parameters={"age": 45},
                ),
            )

            updated_set = scenario_repo.get_scenario_set("expansion-set-int")
            generated_id = result["generated_scenarios"][0]["scenario_id"]
            generated = scenario_repo.get_scenario(generated_id)

        self.assertEqual(result["generated_count"], 1)
        self.assertIsNotNone(updated_set)
        self.assertIn(generated_id, updated_set.scenario_ids)
        self.assertIsNotNone(generated)
        self.assertEqual(generated.source_type, "generated")
        self.assertEqual(generated.parent_id, "SCN-SEED-INT-002")
        self.assertEqual(generated.variation.generated_by, "integration-test")
        self.assertEqual(generated.persona.profile["age"], 45)
        self.assertEqual(len(generated.turns), 1)
        self.assertEqual(generated.turns[0].user_input, "원본 시드 질문")


if __name__ == "__main__":
    unittest.main()
