# EvalOps UI Integration QA Checkpoints (Thread 05)

## 공통

- `GET /api/v1/ui/home`가 200을 반환한다.
- `GET /api/v1/ui/scenarios`가 200을 반환한다.
- `GET /api/v1/ui/scenarios/{scenario_id}`가 200을 반환한다.
- `GET /api/v1/ui/runs/{run_id}`가 200을 반환한다.
- 모든 응답에 `meta.generated_at`, `meta.screen`, `meta.readiness`가 있다.
- `meta.gaps`가 비어 있지 않아도 UI가 깨지지 않는다.
- `null` 값이 있는 KPI/필드가 placeholder로 렌더링된다.

## Home

- `blocked` KPI가 숫자 `0`으로 잘못 렌더링되지 않는다.
- Attention Board run 항목 클릭 시 Run Detail로 이동할 수 있다.
- Recommended Actions 클릭 시 필터 화면 또는 placeholder 동작을 한다.
- High-Risk Runs가 `critical_count`, `fail_count`, `score_delta`를 모두 표시할 수 있다.
- `occurred_at=null` activity item이 시간 표시 없이도 정상 렌더링된다.

## Scenario Catalog

- 목록이 `project`, `source_type`, `lifecycle_status`, `severity_level`, `latest_run`, `health`를 모두 표시할 수 있다.
- `latest_run.executed_at=null`일 때 “시간 미제공” 상태로 렌더링된다.
- `child_count=0`이어도 Derived/Lineage 영역이 깨지지 않는다.
- Overview / Turns / Criteria / Run History / Derived / Lineage 탭이 모두 같은 응답에서 구성 가능하다.

## Run Detail

- `comparison=null`이어도 비교 카드가 깨지지 않는다.
- Inspector는 `default_selected_turn_no` 기준으로 초기 선택된다.
- turn별 `request_payload`, `response_text`, `response_metadata`, `evaluation`이 Raw Evidence Drawer에서 열린다.
- failure bucket이 비어 있어도 “문제 없음” 상태가 표시된다.
- `critical_fail_count > 0`이면 헤더와 요약 카드가 모두 위험 상태를 표시한다.

## 데이터 정합성

- Scenario Catalog의 `latest_run.run_id`와 Run Detail의 `header.run_id`가 일치한다.
- Run Detail의 `score_summary.fail_count`는 Inspector에서 `passed=false` 또는 `execution_status!=success`인 항목 수와 일치한다.
- Run Detail의 `comparison.failure_delta`는 현재 run fail_count와 비교 대상 fail_count 차이와 일치한다.

## 경계 케이스

- run history가 없는 시나리오도 상세 화면이 열린다.
- generated scenario인데 `parent_id`만 있어도 Lineage가 깨지지 않는다.
- evaluation이 `null`인 failed turn이 있어도 Inspector와 Raw Evidence가 열린다.
- `meta.readiness=partial` 화면에서도 주요 카드/리스트가 렌더링된다.
