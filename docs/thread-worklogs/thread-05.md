# Thread 05 작업 현황

## 기본 정보

- 담당 영역: 데이터 / API / 통합 / QA
- 현재 상태: 완료
- 담당자: 미정

## 담당 작업

- Home용 집계 데이터 정의
- Scenario 요약/관계 데이터 정의
- Run 비교/분석 데이터 정의
- 통합 QA
- 병합 체크

## 초기 작업지시

- UI가 필요로 하는 데이터 구조를 먼저 정리하고, 기존 API로 가능한 부분과 추가 구현이 필요한 부분을 구분한다.
- Home, Scenario Catalog, Run Detail 화면이 요구하는 최소 View Model을 정의한다.
- 프론트 병렬 작업이 막히지 않도록 더미 응답 형태라도 먼저 문서화한다.
- 마지막에는 통합 QA와 병합 체크의 기준 스레드 역할을 수행한다.

## 첫 번째 액션

1. Home용 집계 데이터 스키마 초안 작성
2. Scenario 목록/상세 요약 데이터 스키마 초안 작성
3. Run 비교/분석 데이터 스키마 초안 작성
4. 기존 API 재사용 가능 항목과 신규 필요 항목 구분

## 선행 확인사항

- `docs/datumo-wireframes.md`
- `docs/ui-개편-세부-작업계획.md`
- Thread 03, Thread 04의 화면 요구사항

## 완료 기준 상세

- Home / Scenario / Run에 필요한 데이터 구조가 정의되어 있어야 한다.
- 프론트 작업이 가능한 수준의 응답 형식이 정리되어 있어야 한다.
- 통합 QA 체크 기준이 준비되어 있어야 한다.

## 진행 기록

- 시작 일시: 2026-03-18 14:03:34 +09:00
- 완료 일시: 2026-03-18 14:28:48 +09:00
- 최근 업데이트: Home / Scenario / Run용 View Model API 초안, 데이터 계약 문서, QA 체크포인트 문서를 추가하고 검증까지 완료.

## 수정 파일

- docs/thread-worklogs/thread-05.md
- app/schemas/ui.py
- app/services/ui_view_service.py
- app/api/routes.py
- tests/test_ui_view_service.py
- docs/ui-data-contracts-thread-05.md
- docs/ui-api-gap-analysis-thread-05.md
- docs/ui-qa-checkpoints-thread-05.md

## 이슈 / 차단 사항

- ScenarioRun / TestRun에 created_at, updated_at가 없어 최근 7일 KPI, 정확한 activity timeline, latest run timestamp는 현재 `null` 또는 `blocked` 처리해야 한다.
- Home v1 집계는 scenario runs 중심이다. test-runs를 Home 메인 집계에 합치려면 시간 축과 공통 risk 정렬 기준을 추가로 맞춰야 한다.

## 다음 작업

- Thread 03은 `/api/v1/ui/home`, Thread 04는 `/api/v1/ui/scenarios`, `/api/v1/ui/scenarios/{id}`, `/api/v1/ui/runs/{id}` 기준으로 UI를 연결한다.
- P0 후속으로 ScenarioRun / TestRun timestamp 컬럼 추가 여부를 통합 스레드에서 결정한다.

## 통합 메모

- UI 스레드가 바로 사용할 수 있도록 화면 단위 View Model API를 추가했다.
- 응답 계약과 API 공백은 `docs/ui-data-contracts-thread-05.md`, `docs/ui-api-gap-analysis-thread-05.md`, `docs/ui-qa-checkpoints-thread-05.md`에 정리했다.
- 신규 엔드포인트는 `GET /api/v1/ui/home`, `GET /api/v1/ui/scenarios`, `GET /api/v1/ui/scenarios/{scenario_id}`, `GET /api/v1/ui/runs/{run_id}` 이다.
- 시간 기반 값이 필요한 곳은 임의 추정 대신 `meta.gaps`, `status=blocked`, `executed_at=null`로 명시했다.

## 협업 필요 스레드

- Thread 03: Home 화면 데이터 요구사항 조율
- Thread 04: Scenario/Run 상세 데이터 조율
- Thread 02: 상태/배지/표현용 필드 정렬

## 상태 변경 규칙

- 작업 시작 시: `현재 상태: 작업중` 으로 변경
- 검토 요청 시: `현재 상태: 리뷰대기` 로 변경
- 작업 종료 시: `현재 상태: 완료` 로 변경
