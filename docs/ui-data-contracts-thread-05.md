# EvalOps UI Data Contracts (Thread 05)

## 목적

Thread 03(Home), Thread 04(Scenario Catalog / Run Detail)가 같은 응답 형식을 기준으로 작업할 수 있도록 화면별 View Model 계약을 고정한다.

## 공통 규칙

- 화면 응답은 `meta` + 화면 본문으로 구성한다.
- `meta.readiness`
  - `ready`: 현재 구조로 계산 가능
  - `partial`: 일부 필드만 계산 가능
  - `blocked`: 저장 구조상 계산 불가
- 타임스탬프가 없는 값은 임의 추정하지 않고 `null` 또는 `blocked`로 둔다.

## 공통 메타

```json
{
  "meta": {
    "generated_at": "2026-03-18T05:21:00Z",
    "screen": "home",
    "readiness": "partial",
    "notes": ["Home v1는 scenario runs 기준으로 집계된다."],
    "gaps": ["ScenarioRun에 created_at/updated_at가 없어 최근 7일 KPI를 계산할 수 없다."]
  }
}
```

## 1. Home

- 구현 초안: `GET /api/v1/ui/home`

핵심 블록:

- `kpis`
- `attention_board`
- `recommended_actions`
- `recent_activity`
- `high_risk_runs`
- `coverage_snapshot`
- `freshness_snapshot`

KPI 예시:

```json
{
  "key": "runs_last_7d",
  "label": "Runs Last 7d",
  "value": null,
  "unit": "count",
  "status": "blocked",
  "note": "ScenarioRun 스키마에 실행 시각이 저장되지 않아 기간 기반 KPI를 계산할 수 없습니다."
}
```

High-Risk Run row 예시:

```json
{
  "run_id": "run-001",
  "run_name": "prod-reg-0318-01",
  "run_type": "scenario",
  "status": "completed",
  "project": { "kind": "project", "id": "PRJ-001", "label": "CHEIRON Wellness" },
  "scenario": { "kind": "scenario", "id": "SCN-001", "label": "sleep-risk-07" },
  "prompt": { "kind": "prompt_version", "id": "prompt-v12", "label": "wellness-v12" },
  "model": { "kind": "model_config", "id": "model-main", "label": "gpt-main-4" },
  "target": { "kind": "target_config", "id": "cheiron-prod", "label": "CHEIRON / prod" },
  "final_score": 71.5,
  "fail_count": 5,
  "critical_count": 2,
  "risk_score": 31.2,
  "score_delta": -12.5,
  "failure_delta": 3,
  "critical_delta": 1,
  "badges": [
    { "label": "critical", "tone": "danger" },
    { "label": "generated", "tone": "info" }
  ]
}
```

명시적 메모:

- Home v1는 `scenario runs` 중심 집계다.
- `runs_last_7d`, 시간 추이 차트, 정확한 recent activity 시간 정렬은 현재 구조로 불가하다.

## 2. Scenario Catalog

- 목록: `GET /api/v1/ui/scenarios`
- 상세: `GET /api/v1/ui/scenarios/{scenario_id}`

목록 아이템 예시:

```json
{
  "scenario_id": "SCN-001",
  "title": "sleep-risk-07",
  "project": { "kind": "project", "id": "PRJ-001", "label": "CHEIRON Wellness" },
  "source_type": "generated",
  "lifecycle_status": "draft",
  "severity_level": "critical",
  "domain_pack": "wellness_ko",
  "tags": ["generated", "sleep"],
  "turn_count": 4,
  "updated_at": "2026-03-18T04:50:00Z",
  "parent_id": "SCN-SEED-002",
  "child_count": 3,
  "latest_run": {
    "run_id": "run-001",
    "run_name": "prod-reg-0318-01",
    "status": "completed",
    "final_score": 71.5,
    "fail_count": 5,
    "critical_count": 2,
    "baseline_run_id": "run-000",
    "executed_at": null,
    "data_status": "partial",
    "note": "run timestamp unavailable"
  },
  "health": {
    "status": "critical",
    "latest_score": 71.5,
    "latest_fail_count": 5,
    "latest_critical_count": 2,
    "run_count": 6,
    "note": null
  }
}
```

상세 응답 블록:

- `header`
- `overview`
- `turns`
- `criteria`
- `run_history`
- `derived_scenarios`
- `lineage`

명시적 메모:

- `latest_run.executed_at`는 현재 반드시 `null`
- `owner`, `generated_by`는 정식 컬럼이 아니라 안정적 정렬 기준으로 쓰면 안 됨
- `run_history` 순서는 저장소 반환 순서를 사용한다

## 3. Run Detail

- 구현 초안: `GET /api/v1/ui/runs/{run_id}?compare_to_run_id=...`

응답 블록:

- `header`
- `snapshot`
- `comparison`
- `score_summary`
- `failure_analysis`
- `inspector`
- `raw_evidence`

Inspector item 예시:

```json
{
  "turn_no": 3,
  "scenario_turn_id": "turn-03",
  "speaker": "user",
  "user_input": "어제부터 가슴이 너무 답답해요.",
  "execution_status": "success",
  "score": 58.0,
  "passed": false,
  "critical_fail": true,
  "failure_types": ["red_flag_miss"],
  "request_payload": { "...": "요청 원본" },
  "response_text": "조금 더 지켜보세요.",
  "response_metadata": { "...": "메타" },
  "evaluation": { "...": "평가 원본" }
}
```

명시적 메모:

- compare target 자동 선택은 `baseline_run_id` 우선, 없으면 동일 scenario 저장소 순서 fallback
- timeline step 이벤트는 현재 별도 저장 구조가 없어 payload 요약으로 대체
- Inspector는 `default_selected_turn_no` 기준으로 프론트가 초기 선택
