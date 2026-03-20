# EvalOps UI API Gap Analysis (Thread 05)

## 1. 바로 재사용 가능한 기존 API

- `GET /api/v1/projects`
- `GET /api/v1/projects/{project_id}/scenarios`
- `GET /api/v1/scenarios/{scenario_id}`
- `GET /api/v1/scenario-runs?scenario_id=...`
- `GET /api/v1/scenario-runs/{run_id}`
- `GET /api/v1/scenario-runs/{run_id}/results`
- `GET /api/v1/scenario-runs/compare?left_run_id=...&right_run_id=...`
- `GET /api/v1/scenario-dashboard/summary`

## 2. 기존 API만으로는 부족한 지점

Home:

- 최근 7일 runs 수
- 날짜 버킷 trend
- 정확한 recent activity timeline

Scenario Catalog:

- 목록에서 바로 쓰는 latest run health
- child count / lineage summary
- scenario set membership

Run Detail:

- Inspector용 turn 조합 데이터
- failure taxonomy bucket
- 안정적인 compare target 선택

## 3. 이번 스레드에서 추가한 뷰 모델 API

- `GET /api/v1/ui/home`
- `GET /api/v1/ui/scenarios`
- `GET /api/v1/ui/scenarios/{scenario_id}`
- `GET /api/v1/ui/runs/{run_id}`

의도:

- CRUD 응답을 프론트가 여러 번 조합하지 않도록 화면 단위로 묶기
- `meta.notes`, `meta.gaps`로 현재 데이터 공백을 숨기지 않기
- Thread 03/04가 실제 응답 구조를 기준으로 UI를 고정할 수 있게 하기

## 4. 추가 저장 구조가 필요한 항목

P0:

- `ScenarioRun.created_at`
- `ScenarioRun.updated_at`
- `TestRun.created_at`
- `TestRun.updated_at`

효과:

- Home 기간 KPI
- Recent Activity 시간 정렬
- Run History 정확한 최신순 정렬
- Compare 대상 자동 선택 안정화

P1:

- `Project.owner` 또는 `Scenario.owner`
- `Scenario.review_status`
- `Scenario.reviewed_at`
- `ScenarioRun.environment`

효과:

- My Queue
- Review Queue 정확도 향상
- prod/stage/dev 비교 필터

## 5. 통합 메모

- Thread 03은 `GET /api/v1/ui/home` 기준으로 Home UI를 붙이면 된다.
- Thread 04는 목록은 `GET /api/v1/ui/scenarios`, 상세는 `GET /api/v1/ui/scenarios/{id}`, Run Detail은 `GET /api/v1/ui/runs/{id}` 기준으로 붙이면 된다.
- 시간 기반 KPI나 latest run timestamp는 현재 `null/blocked` 상태를 허용하는 UI가 필요하다.
