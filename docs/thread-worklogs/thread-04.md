# Thread 04 작업 현황

## 기본 정보

- 담당 영역: Scenario Catalog / Run Detail UI
- 현재 상태: 완료
- 담당자: 미정

## 담당 작업

- Scenario Catalog 목록/상세 구조
- Overview / Turns / Criteria / Run History
- Run Detail 분석 레이아웃
- Inspector
- Raw Evidence Drawer

## 초기 작업지시

- Scenario Catalog는 수정 화면이 아니라 탐색 화면으로 먼저 설계한다.
- Run Detail은 로그 출력이 아니라 실패 원인 분석 화면으로 설계한다.
- Scenario와 Run 화면에서 공통으로 쓰일 상세 패널, 헤더, 배지, Inspector 구조를 먼저 정리한다.
- Raw JSON은 기본 노출이 아니라 보조 영역으로 옮기는 방식을 우선 반영한다.

## 첫 번째 액션

1. Scenario Catalog 목록/상세 분할 구조 정의
2. Overview / Turns / Criteria / History 탭 구조 정의
3. Run Detail 상단 요약 + 비교 + 분석 블록 구조 정의
4. Raw Evidence Drawer 위치와 동작 방식 정의

## 선행 확인사항

- Thread 01의 Scenario / Run 카피 초안
- Thread 02의 앱 셸/공통 스타일 초안
- Thread 05의 Scenario / Run 데이터 구조 초안

## 완료 기준 상세

- Scenario Catalog가 읽기 중심 구조로 정리되어 있어야 한다.
- Run Detail이 비교/분석 중심 구조로 정리되어 있어야 한다.
- Inspector와 Raw Evidence 영역이 명확히 분리되어 있어야 한다.

## 진행 기록

- 시작 일시: 2026-03-18 14:04:17 +09:00
- 완료 일시: 2026-03-18 14:34:09 +09:00
- 최근 업데이트: Scenario Catalog 읽기 중심 2단 구조, 상세 탭, Run Detail 분석형 레이아웃, Raw Evidence drawer 초안 구현 및 Thread 04 설계/데이터 요구사항 문서 작성 완료.

## 수정 파일

- `docs/thread-worklogs/thread-04.md`
- `docs/thread-04-scenario-run-ui-design.md`
- `docs/thread-04-data-requirements.md`
- `app/ui/index.html`
- `app/ui/app.js`
- `app/ui/styles.css`

## 이슈 / 차단 사항

- `app/ui/styles.css`는 Thread 02 공통 스타일 파일과 겹친다. 충돌을 줄이기 위해 `catalog-`, `detail-`, `run-`, `aux-` 접두어의 scoped class만 추가했지만 병합 시 토큰/간격 규칙 재정렬이 필요하다.
- 현재 Scenario Run API에는 `started_at`, `completed_at`, `duration_ms`, 집계형 `failure_taxonomy`가 없어 Run Detail 헤더/분석 카드 일부는 fallback 요약으로 렌더링했다. Thread 05와 데이터 필드 정렬이 필요하다.

## 다음 작업

- Thread 02와 공통 패널/배지/드로어 스타일 정합성 확인
- Thread 05와 Run Detail 시간축 필드, failure taxonomy, comparison summary 필드 정렬
- 실제 브라우저 QA에서 모바일/중간 해상도 레이아웃과 drawer 동작 점검

## 협업 필요 스레드

- Thread 01: 섹션명, 상태명, 버튼 카피 정렬
- Thread 02: `catalog-workspace`, `detail-hero`, `aux-drawer`, `metric-strip` 스타일 병합 시 충돌 가능성 확인
- Thread 05: `started_at`, `completed_at`, `duration_ms`, `failure_taxonomy`, `new_failure_types`, `scenario_title`, `project_name` 필드 정렬

## 상태 변경 규칙

- 작업 시작 시: `현재 상태: 작업중` 으로 변경
- 검토 요청 시: `현재 상태: 리뷰대기` 로 변경
- 작업 종료 시: `현재 상태: 완료` 로 변경
