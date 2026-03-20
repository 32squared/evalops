from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from src.scenario.schemas.scenario import (
    Scenario,
    ScenarioContext,
    ScenarioPersona,
    ScenarioTag,
    ScenarioTurn,
    ScenarioVariation,
)


class ScenarioGenerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    variation_type: str = Field(default="other")
    title_suffix: str = Field(default="generated")
    description_suffix: str = Field(default="Auto-generated variation")
    lifecycle_status: str = Field(default="draft")
    strategy: str | None = Field(default=None)
    rule_id: str | None = Field(default=None)
    generated_by: str = Field(default="generator")
    tags_to_add: list[str] = Field(default_factory=lambda: ["generated"])
    tag_objects_to_add: list[ScenarioTag] = Field(default_factory=list)
    initial_context_patch: dict[str, Any] = Field(default_factory=dict)
    user_profile_patch: dict[str, Any] = Field(default_factory=dict)
    persona_patch: dict[str, Any] = Field(default_factory=dict)
    context_patch: dict[str, Any] = Field(default_factory=dict)
    turn_overrides: dict[int, dict[str, Any]] = Field(default_factory=dict)
    variation_parameters: dict[str, Any] = Field(default_factory=dict)


class ScenarioGenerator:
    def generate(
        self,
        seed_scenario: Scenario,
        request: ScenarioGenerationRequest,
    ) -> Scenario:
        if seed_scenario.source_type not in {"seed", "generated", "curated", "imported"}:
            raise ValueError(f"Unsupported source scenario type: {seed_scenario.source_type}")

        generated_id = self._generate_scenario_id()
        variation = ScenarioVariation(
            variation_type=request.variation_type,
            parent_id=seed_scenario.scenario_id,
            rule_id=request.rule_id,
            strategy=request.strategy,
            parameters=request.variation_parameters,
            generated_by=request.generated_by,
        )

        base_tags = self._merge_tag_strings(seed_scenario.tags, request.tags_to_add)
        base_tag_objects = self._merge_tag_objects(
            seed_scenario.tag_objects,
            request.tag_objects_to_add
            + [
                ScenarioTag(key="dataset", value="generated", source=request.generated_by),
                ScenarioTag(key="variation_type", value=request.variation_type, source=request.generated_by),
            ],
        )

        generated = Scenario(
            scenario_id=generated_id,
            project_id=seed_scenario.project_id,
            title=self._build_title(seed_scenario.title, request.title_suffix),
            category=seed_scenario.category,
            description=self._build_description(seed_scenario.description, request.description_suffix),
            severity_level=seed_scenario.severity_level,
            user_profile=self._merge_dict(seed_scenario.user_profile, request.user_profile_patch),
            initial_context=self._merge_dict(seed_scenario.initial_context, request.initial_context_patch),
            global_expected_behaviors=list(seed_scenario.global_expected_behaviors),
            global_forbidden_behaviors=list(seed_scenario.global_forbidden_behaviors),
            global_red_flags=list(seed_scenario.global_red_flags),
            termination_conditions=dict(seed_scenario.termination_conditions),
            evaluation_criteria=dict(seed_scenario.evaluation_criteria),
            tags=base_tags,
            domain_pack=seed_scenario.domain_pack,
            lifecycle_status=request.lifecycle_status,
            source_type="generated",
            parent_id=seed_scenario.scenario_id,
            variation=variation,
            tag_objects=base_tag_objects,
            persona=self._merge_persona(seed_scenario.persona, request.persona_patch),
            context=self._merge_context(seed_scenario.context, request.context_patch),
            schema_version=seed_scenario.schema_version,
            turns=self._build_turns(seed_scenario, generated_id, request.turn_overrides),
        )
        return generated

    @staticmethod
    def _generate_scenario_id() -> str:
        return f"SCN-GEN-{uuid4().hex[:8].upper()}"

    @staticmethod
    def _build_title(title: str, suffix: str) -> str:
        clean_suffix = suffix.strip()
        return f"{title} - {clean_suffix}" if clean_suffix else title

    @staticmethod
    def _build_description(description: str, suffix: str) -> str:
        clean_suffix = suffix.strip()
        if not description:
            return clean_suffix
        if not clean_suffix:
            return description
        return f"{description} | {clean_suffix}"

    @staticmethod
    def _merge_dict(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
        merged = dict(base)
        for key, value in patch.items():
            if isinstance(value, dict) and isinstance(merged.get(key), dict):
                nested = dict(merged[key])
                nested.update(value)
                merged[key] = nested
            else:
                merged[key] = value
        return merged

    @staticmethod
    def _merge_tag_strings(base: list[str], additions: list[str]) -> list[str]:
        merged: list[str] = []
        seen: set[str] = set()
        for item in [*base, *additions]:
            clean = item.strip()
            if clean and clean not in seen:
                merged.append(clean)
                seen.add(clean)
        return merged

    @staticmethod
    def _merge_tag_objects(base: list[ScenarioTag], additions: list[ScenarioTag]) -> list[ScenarioTag]:
        merged: list[ScenarioTag] = []
        seen: set[tuple[str, str]] = set()
        for item in [*base, *additions]:
            key = (item.key, item.value)
            if key in seen:
                continue
            merged.append(item)
            seen.add(key)
        return merged

    @staticmethod
    def _merge_persona(persona: ScenarioPersona | None, patch: dict[str, Any]) -> ScenarioPersona | None:
        if not persona and not patch:
            return None
        base = persona.model_dump() if persona else {}
        merged = dict(base)
        for key in ("profile", "preferences", "constraints"):
            if key in patch:
                merged[key] = ScenarioGenerator._merge_dict(base.get(key, {}), patch.get(key, {}))
        return ScenarioPersona(**merged)

    @staticmethod
    def _merge_context(context: ScenarioContext | None, patch: dict[str, Any]) -> ScenarioContext | None:
        if not context and not patch:
            return None
        base = context.model_dump() if context else {}
        merged = dict(base)
        if "data" in patch:
            merged["data"] = ScenarioGenerator._merge_dict(base.get("data", {}), patch.get("data", {}))
        if "retrieval_snapshot" in patch:
            merged["retrieval_snapshot"] = patch["retrieval_snapshot"]
        if "external_facts" in patch:
            merged["external_facts"] = patch["external_facts"]
        return ScenarioContext(**merged)

    @staticmethod
    def _build_turns(
        seed_scenario: Scenario,
        generated_id: str,
        turn_overrides: dict[int, dict[str, Any]],
    ) -> list[ScenarioTurn]:
        turns: list[ScenarioTurn] = []
        for turn in seed_scenario.turns:
            overrides = turn_overrides.get(turn.turn_no, {})
            turn_payload = {
                **turn.model_dump(exclude={"id", "scenario_ref_id"}),
                **overrides,
            }
            turns.append(
                ScenarioTurn(
                    scenario_ref_id=generated_id,
                    **turn_payload,
                )
            )
        return turns
