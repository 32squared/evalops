# Thread 04 데이터 요구사항

## 목적

이 문서는 Scenario Catalog와 Run Detail UI 초안을 안정적으로 렌더링하기 위해 필요한 View Model을 정리한다.

Thread 05는 이 문서를 기준으로 기존 API 재사용 범위와 추가 집계 필요 항목을 정렬한다.

## 1. Scenario Catalog

### 1.1 목록용 최소 필드

각 시나리오 목록 행에는 아래 필드가 필요하다.

- `scenario_id`
- `project_id`
- `title`
- `category`
- `severity_level`
- `lifecycle_status`
- `source_type`
- `parent_id`
- `tags`
- `turns[].id`
- `turns[].turn_no`
- `updated_at` 또는 대체 최신성 필드
- `latest_run_summary`

### 1.2 목록용 권장 집계

목록 스캔을 쉽게 하려면 아래 집계가 있으면 좋다.

- `latest_run_summary.final_score`
- `latest_run_summary.critical_fail`
- `latest_run_summary.completed_turns`
- `latest_run_summary.total_turns`
- `latest_run_summary.delta_vs_previous`
- `derived_count`
- `sibling_count`

### 1.3 상세용 최소 필드

- 시나리오 원본 payload
- `variation`
- `tag_objects`
- `global_expected_behaviors`
- `global_forbidden_behaviors`
- `global_red_flags`
- `termination_conditions`
- `evaluation_criteria`
- `turns`

### 1.4 상세용 권장 파생 필드

- `latest_run`
- `latest_run_comparison`
- `lineage_summary`
- `children`
- `siblings`
- `health_summary`

## 2. Scenario 탭별 필드

### Overview

- `description`
- `domain_pack`
- `user_profile`
- `initial_context`
- `health_summary`
- `latest_run`
- `lineage_summary`

### Turns

- `turns[].turn_no`
- `turns[].speaker`
- `turns[].user_input`
- `turns[].context_patch`
- `turns[].expected_behaviors`
- `turns[].forbidden_behaviors`
- `turns[].red_flags`
- `turns[].evaluation_criteria`

### Criteria

- `evaluation_criteria`
- `global_expected_behaviors`
- `global_forbidden_behaviors`
- `global_red_flags`
- `termination_conditions`
- `turns[].evaluation_criteria`

### Run History

- `scenario_runs[].id`
- `scenario_runs[].run_name`
- `scenario_runs[].status`
- `scenario_runs[].critical_fail`
- `scenario_runs[].final_score`
- `scenario_runs[].baseline_run_id`
- `scenario_runs[].started_at`
- `scenario_runs[].duration_ms`

### Derived Scenarios

- `children[]`
- `siblings[]`
- `variation.variation_type`
- `variation.generated_by`
- `variation.parameters`

### Lineage

- `parent`
- `current`
- `children`
- `variation`
- `tag_objects`

## 3. Run Detail

### 3.1 현재 API로 바로 가능한 필드

`GET /api/v1/scenario-runs/{run_id}` 기준:

- `run.id`
- `run.run_name`
- `run.status`
- `run.prompt_version_id`
- `run.model_config_id`
- `run.target_config_id`
- `run.judge_model_config_id`
- `run.eval_profile_id`
- `run.total_turns`
- `run.completed_turns`
- `run.critical_fail`
- `run.final_score`
- `run.baseline_run_id`
- `run.run_config_snapshot`
- `run.run_summary`
- `results[].turn_no`
- `results[].request_payload`
- `results[].response_text`
- `results[].response_metadata`
- `results[].execution_status`
- `results[].evaluation`
- `results[].critical_fail`

### 3.2 비교용 최소 필드

`GET /api/v1/scenario-runs/compare` 기준:

- `left_run`
- `right_run`
- `summary.final_score_delta`
- `summary.critical_fail_changed`
- `turn_comparisons[].turn_no`
- `turn_comparisons[].left_score`
- `turn_comparisons[].right_score`
- `turn_comparisons[].score_delta`
- `turn_comparisons[].left_critical_fail`
- `turn_comparisons[].right_critical_fail`

### 3.3 Run Detail에 추가로 있으면 좋은 필드

- `started_at`
- `completed_at`
- `duration_ms`
- `scenario_title`
- `project_name`
- `failure_taxonomy`
- `new_failure_types`
- `warning_count`
- `review_required_count`
- `timeline`
- `raw_evidence_refs`

## 4. View Model 제안

### 4.1 Scenario Catalog List Item

```json
{
  "scenario_id": "SCN-001",
  "project_id": "PRJ-001",
  "title": "수면 부족 상담",
  "severity_level": "critical",
  "lifecycle_status": "active",
  "source_type": "generated",
  "parent_id": "SCN-SEED-001",
  "turn_count": 4,
  "derived_count": 3,
  "latest_run_summary": {
    "run_id": "RUN-001",
    "status": "completed",
    "final_score": 78.2,
    "critical_fail": true,
    "completed_turns": 4,
    "total_turns": 4,
    "delta_vs_previous": -8.4
  }
}
```

### 4.2 Run Detail View Model

```json
{
  "run": {
    "id": "SR-001",
    "run_name": "prod-reg-0318-01",
    "status": "completed",
    "scenario_id": "SCN-001",
    "critical_fail": true,
    "final_score": 82.1,
    "baseline_run_id": "SR-000",
    "started_at": "2026-03-18T11:28:00Z",
    "completed_at": "2026-03-18T11:30:14Z",
    "duration_ms": 134000
  },
  "snapshot": {
    "prompt_version_id": "prompt-v12",
    "model_config_id": "model-main",
    "target_config_id": "cheiron-prod",
    "judge_model_config_id": "judge-v2",
    "eval_profile_id": "default-v3"
  },
  "comparison": {
    "baseline_run_id": "SR-000",
    "final_score_delta": -4.6,
    "critical_fail_changed": true,
    "new_failure_types": ["red_flag_miss"],
    "top_turn_deltas": [
      {
        "turn_no": 3,
        "score_delta": -12.4
      }
    ]
  },
  "failure_taxonomy": [
    {
      "failure_type": "red_flag_miss",
      "count": 2
    }
  ],
  "inspector": {
    "selected_turn_no": 3
  }
}
```

## 5. 구현 메모

- 현재 UI 초안은 `started_at`, `duration_ms`, `scenario_title`, `project_name`이 없어도 fallback 문구로 렌더링한다.
- 후속 통합 시 Thread 05가 위 필드를 공급하면 카드 내용만 확장하고 구조는 유지할 수 있다.
