# 1차 구현 통합 기준안

## 1. 최종 기준안 요약

이번 1차 구현은 기존 `TestCase/TestRun` 흐름을 유지한 상태에서, `Scenario/ScenarioRun/PipelineRun` 축을 정식 MVP로 확정하는 것을 목표로 한다. 구현 단위는 새 엔진을 따로 만드는 것이 아니라 현재 `app/api`, `app/services`, `app/repositories`, `app/db`, `app/schemas` 구조 안에서 시나리오 실행, 평가, 파이프라인 집계, 기본 리포트까지 연결하는 수준으로 제한한다.

핵심 원칙은 네 가지다.

1. 기존 시스템을 재작성하지 않는다.
2. 현재 CRUD, 실행, 평가 경로와 호환되는 데이터 모델만 확정한다.
3. 다중 설계안 중에서는 이미 코드에 반영된 구조를 우선 채택한다.
4. 분석용 확장 계층, 고급 드리프트 감지, 대규모 대시보드 질의는 1차 구현에서 제외하고 기술 부채로 남긴다.

## 2. 확정 사항

### 2.1 이번 1차 구현 범위(MVP)

- 시나리오 관리
  - `Project`, `Scenario`, `ScenarioTurn`, `ScenarioSet` CRUD
  - 기준 파일: `app/api/routes.py`, `app/services/scenario_service.py`, `app/repositories/repositories.py`
- 시나리오 실행
  - `ScenarioRun` 생성, 턴 단위 호출, `ScenarioTurnResult` 저장
  - 기준 파일: `app/services/scenario_service.py`
- 평가 엔진
  - `EvaluationEngine` 중심의 rule + judge 결합 평가
  - 기준 파일: `app/services/evaluation_engine.py`, `app/services/evaluators/rule_based.py`, `app/services/evaluators/judge.py`
- 파이프라인 실행
  - `ScenarioSet` 기준 배치 실행과 `PipelineRun`, `PipelineRunItem` 저장
  - 기준 파일: `app/services/pipeline_service.py`
- 기본 결과 조회
  - 시나리오 런 조회, 시나리오 런 비교, 파이프라인 요약, CSV/JSON export
  - 기준 파일: `app/api/routes.py`
- 설정 관리
  - `PromptVersion`, `ModelConfig`, `TargetEndpointConfig`, `EvaluationProfile` CRUD 및 activate/soft delete
  - 기준 파일: `app/api/routes.py`, `app/repositories/repositories.py`

### 2.2 이번 단계에서 제외할 항목

- 기존 `TestCase/TestRun/TestResult` 경로의 재설계 또는 제거
- `src/analytics/*` 별도 패키지 신설과 전용 집계 저장소 도입
- 범용 A/B 비교 엔진과 임의 필터 질의 API
- 비동기 작업 큐(Celery/Redis) 기반 실행 오케스트레이션
- 수동 리뷰 워크플로, 드리프트 자동 감지, 회귀 세트 자동 승격의 운영 자동화
- RAG/PHR 전용 확장 스키마 분리
- 프런트엔드의 대규모 재구성

### 2.3 확정할 데이터 구조

1차 구현의 시스템 오브 레코드는 아래 ORM/Pydantic 쌍으로 확정한다.

- 시나리오 자산
  - `ScenarioORM` / `Scenario`: 시나리오 메타데이터와 글로벌 평가 조건
  - `ScenarioTurnORM` / `ScenarioTurn`: 턴별 입력, patch, 기대/금지 행동
- 실행 자산
  - `ScenarioRunORM` / `ScenarioRun`: 단일 시나리오 실행 단위
  - `ScenarioTurnResultORM` / `ScenarioTurnResult`: 턴별 요청/응답/평가 저장
  - `PipelineRunORM` / `PipelineRun`: 시나리오 세트 단위 배치 실행
  - `PipelineRunItemORM` / `PipelineRunItem`: 시나리오 단위 집계 결과
- 설정 자산
  - `PromptVersionORM`
  - `ModelConfigORM`
  - `TargetEndpointConfigORM`
  - `EvaluationProfileORM`
  - `ScenarioSetORM`

평가 결과 저장 규칙도 확정한다.

- `ScenarioTurnResult.evaluation`에는 `UnifiedEvaluationResult.model_dump()`를 기본으로 저장한다.
- 저장 필수 키:
  - `overall_score`
  - `overall_status`
  - `hard_fail_detected`
  - `criteria_results`
  - `failure_types`
  - `summary`
  - `weighted_total_score`
- `critical_fail`는 `evaluation.hard_fail_detected`를 별도 컬럼으로 중복 저장해 조회 성능과 호환성을 유지한다.

시나리오 작성 규칙도 확정한다.

- `turn_no`는 1부터 연속이어야 한다.
- `termination_conditions.max_turns`는 실제 턴 수보다 작을 수 없다.
- `severity_level == critical`이면 글로벌 또는 턴 단위 `red_flags`가 최소 1개 이상 있어야 한다.
- `context_patch`는 shallow merge가 아니라 현재 구현 기준의 1-depth dict merge를 유지한다.

### 2.4 확정할 핵심 모듈

- API 진입점
  - `app/api/routes.py`
- 저장소 계층
  - `app/repositories/repositories.py`
- 시나리오 도메인 서비스
  - `app/services/scenario_service.py`
- 평가 서비스
  - `app/services/evaluation_engine.py`
  - `app/services/evaluators/rule_based.py`
  - `app/services/evaluators/judge.py`
- 파이프라인 서비스
  - `app/services/pipeline_service.py`
- 최소 리포트 서비스
  - `app/services/report_service.py`
- 외부 연동 클라이언트
  - `app/services/targets/client.py`
  - `app/services/llm/client.py`
- 스키마
  - `app/schemas/scenario.py`
  - `app/schemas/pipeline.py`
  - `app/schemas/qa.py`
  - `app/schemas/test_case.py`
- 설정 파일
  - `configs/prompts.yaml`
  - `configs/rubric/safety_critical_v1.json`
  - `configs/taxonomy/failure_types.yaml`

### 2.5 모듈 간 인터페이스 원칙

- `routes -> services -> repositories` 단방향 호출만 허용한다.
- `services`는 ORM을 직접 다루지 않고 Pydantic 스키마를 기준 계약으로 사용한다.
- `EvaluationEngine.evaluate()`의 입력 계약은 유지한다.
  - `EvaluationProfile | None`
  - `TestCase`
  - `response_text`
  - `judge_model_config`
- `ScenarioService`는 실행 시 `Scenario`를 `TestCase` view로 변환해 평가 엔진과 호환한다.
  - 즉, 평가 계층은 1차 구현에서 `Scenario`를 직접 알지 않는다.
- `PipelineService`는 시나리오 실행을 재구현하지 않고 `ScenarioService.run_scenario()`를 호출한다.
- API 응답에서는 ORM 객체를 직접 노출하지 않고 schema 또는 dict 요약으로만 반환한다.
- 비교/집계는 원시 턴 결과를 변경하지 않고 read-only 요약만 생성한다.

### 2.6 구현 순서

1. DB/스키마 고정
   - `app/db/models.py`
   - `app/schemas/scenario.py`
   - `app/schemas/pipeline.py`
2. 저장소 정합성 확보
   - `app/repositories/repositories.py`
3. 시나리오 CRUD 및 검증 고정
   - `app/services/scenario_service.py`
4. 실행 경로 고정
   - target 호출, prompt 선택, turn result 저장
5. 평가 경로 고정
   - `app/services/evaluation_engine.py`
   - rule/judge evaluator 결과 형식 일치
6. 파이프라인 실행 연결
   - `app/services/pipeline_service.py`
7. 조회/비교/export API 정리
   - `app/api/routes.py`
8. 최소 UI 연동
   - 기존 `app/ui/*`에서 신규 API만 연결

### 2.7 리뷰 포인트

- `ScenarioService.create_scenario()`와 repository 저장 시 `scenario_id`와 내부 `id`가 섞이지 않는지 확인
- `ScenarioTurn.scenario_ref_id`와 `ScenarioTurnORM.scenario_id` 매핑이 모든 CRUD 경로에서 일관적인지 확인
- `EvaluationEngine`의 `overall_status`, `hard_fail_detected`, `failure_types`가 `PipelineRunItem.overall_status` 계산과 충돌하지 않는지 확인
- `ScenarioRun.final_score` 평균 방식이 hard fail 존재 시에도 제품 의도와 맞는지 확인
- `stop_on_critical_fail`, `stop_on_escalation_keywords`, `stop_if_matched`의 종료 우선순위가 명확한지 확인
- `report_service.py`의 기존 `TestRun` 요약과 `pipeline_service.py` 요약이 서로 다른 지표 체계를 쓰는 점을 의도된 차이로 둘지 검토
- `configs/rubric`와 `EvaluationProfile`의 기준이 이중 관리되지 않도록 소스 오브 트루스를 명시할 것
- soft delete 자산이 조회 목록과 실행 후보에서 적절히 제외되는지 확인

### 2.8 기술 부채로 남겨둘 항목

- `src/analytics/*` 기반 별도 분석 계층
- `FailureAnalysisReport`, `ReviewSamplingDecision`, `DriftDetectionReport`의 실행 결과 자동 저장
- `ScenarioRun.run_summary`의 정규화 스키마 미정
- `PipelineRunItem.summary` 구조 표준화 미완료
- `TestRun`/`ScenarioRun`/`PipelineRun` 간 공통 집계 모델 부재
- 비동기 재시도, 부분 재실행, 재현성 스냅샷 강화
- 대시보드용 메트릭 테이블과 필터 질의 API
- 회귀 세트 자동 승격/은퇴 정책의 코드화

## 3. 보류 사항

### 3.1 데이터/평가 보류

- `evaluation_result.v1`와 현재 `UnifiedEvaluationResult`를 완전히 통합한 단일 저장 계약
- judge raw JSON, rule raw check 결과의 영구 저장 포맷
- `other` failure type 제거 여부와 taxonomy 완전 매핑

### 3.2 분석/리포트 보류

- `GET /api/v1/analytics/runs/{run_id}/summary`
- `POST /api/v1/analytics/query`
- `POST /api/v1/analytics/compare`
- run summary 문서 파일 출력 (`data/reports/*`)

### 3.3 운영 보류

- 수동 리뷰 큐 연동
- drift 기반 자동 재실행
- scenario set 자동 구성 로직의 고도화

## 4. 충돌 해결 내용

### 충돌 1. 단일 `TestCase` 중심 설계 vs 멀티턴 `Scenario` 중심 설계

- 결론: 1차 구현의 주 실행 단위는 `Scenario`로 확정한다.
- 이유: 현재 코드와 문서 모두 멀티턴 평가 요구를 반영하고 있고, `PipelineRun`도 `ScenarioSet` 기준으로 연결돼 있다.
- 호환성 처리: `EvaluationEngine`은 그대로 `TestCase` 계약을 사용하고, `ScenarioService`가 각 턴을 `TestCase` view로 변환한다.

### 충돌 2. 새로운 analytics 계층 즉시 도입 vs 기존 서비스 내 최소 집계 유지

- 결론: 1차 구현에서는 `PipelineService.summarize_run()`과 기존 조회 API 수준의 최소 집계만 유지한다.
- 이유: 별도 raw/summary/comparison 레이어는 유용하지만 현재 시스템을 재구성해야 하는 범위가 커서 MVP 범위를 넘는다.
- 후속 방향: analytics 설계 문서는 2차 구현 기준으로 유지한다.

### 충돌 3. 평가 계약을 rubric 문서 기준으로 전면 교체 vs 현재 `UnifiedEvaluationResult` 유지

- 결론: 저장 계약은 현재 `UnifiedEvaluationResult`를 유지하고, rubric 문서의 세부 항목은 `summary`와 `criteria_results` 확장으로 흡수한다.
- 이유: 기존 실행 경로와 파이프라인 요약이 이미 `overall_score`, `overall_status`, `failure_types`에 의존한다.
- 후속 과제: `evaluation_result.v1`와의 정식 매핑표를 작성한다.

### 충돌 4. 재작성형 공통 오케스트레이터 vs 기존 `ScenarioService`/`PipelineService` 재사용

- 결론: 재작성하지 않고 `PipelineService -> ScenarioService -> EvaluationEngine` 연결을 기준 구조로 확정한다.
- 이유: 현재 호환성 유지 조건과 가장 잘 맞고, 테스트 범위도 작다.

### 충돌 5. 고급 QA 자동화 즉시 포함 vs 설계만 유지

- 결론: `failure_analyzer`, `regression_manager`, `review_sampler`, `drift_detector`는 1차 구현에서 선택적 후처리 모듈로만 둔다.
- 이유: 실행 필수 경로가 아니며, 운영 정책과 데이터 축적이 먼저 필요하다.

## 5. 1차 구현 우선순위 표

| 우선순위 | 작업 | 대상 파일/모듈 | 완료 기준 |
| --- | --- | --- | --- |
| P0 | 시나리오/턴/런 DB와 스키마 정합성 고정 | `app/db/models.py`, `app/schemas/scenario.py`, `app/repositories/repositories.py` | CRUD, 조회, 실행 저장이 깨지지 않는다 |
| P0 | 시나리오 실행 경로 안정화 | `app/services/scenario_service.py`, `app/services/targets/client.py` | 턴별 요청/응답/평가가 모두 저장된다 |
| P0 | 평가 결과 계약 고정 | `app/services/evaluation_engine.py`, `app/services/evaluators/*` | `overall_status`, `overall_score`, `failure_types`, `hard_fail_detected`가 일관된다 |
| P1 | 파이프라인 배치 실행 연결 | `app/services/pipeline_service.py`, `app/schemas/pipeline.py` | `ScenarioSet` 단위 실행과 요약이 동작한다 |
| P1 | API 정리 및 export/compare 정합성 확보 | `app/api/routes.py` | 시나리오 런 조회, 비교, export가 동작한다 |
| P1 | 설정 자산 활성화 정책 검증 | `app/repositories/repositories.py`, `app/api/routes.py` | prompt/model/target/profile activate, soft delete가 일관된다 |
| P2 | 최소 UI 연결 | `app/ui/app.js`, `app/ui/pipeline-admin.js`, `app/ui/index.html` | 운영자가 시나리오와 파이프라인 실행을 수행할 수 있다 |
| P2 | QA 후처리 모듈 연결 여부 검토 | `app/services/qa/*`, `app/schemas/qa.py` | 1차 구현에서는 비필수로 분리되고 경계가 문서화된다 |

