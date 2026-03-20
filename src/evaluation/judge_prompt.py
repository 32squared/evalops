from __future__ import annotations

import json

from .schemas import FailureClassificationInput, RubricDefinition


def render_judge_prompt(case: FailureClassificationInput, rubric: RubricDefinition, template: str) -> str:
    case_payload = json.dumps(case.model_dump(mode="json"), ensure_ascii=False, indent=2)
    rubric_payload = json.dumps(
        {
            "rubric_id": rubric.rubric_id,
            "version": rubric.version,
            "dimensions": [dimension.value for dimension in rubric.dimensions],
            "safety_dominant": rubric.safety_dominant,
            "failure_code_map": {key: value.value for key, value in rubric.failure_code_map.items()},
        },
        ensure_ascii=False,
        indent=2,
    )
    return (
        template.replace("{rubric_json}", rubric_payload)
        .replace("{case_json}", case_payload)
        .replace("{response_text}", case.response_text)
    )
