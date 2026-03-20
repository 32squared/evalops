# EvalOps UI 개편 통합 액션 플랜

## 1. 목적

이 문서는 현재까지 진행된 UI 개편 작업의 상태를 기준으로, 다음 단계에서 실제로 수행해야 할 통합 작업을 우선순위 순서대로 정리한 실행 문서이다.

본 문서는 다음 상황을 전제로 한다.

- 기획 문서 작성 완료
- 5개 스레드별 1차 산출물 작성 완료
- 일부 UI/백엔드 코드 반영 완료
- 공통 파일 충돌 가능성과 데이터 공백이 아직 남아 있음

즉, 현재 단계는 `기획 완료 -> 부분 구현 완료 -> 통합 정리 필요` 상태이다.

## 2. 현재 상태 요약

### 완료된 것

- UI 개편 방향성 문서화 완료
- 저해상도 와이어프레임 작성 완료
- 세부 작업계획, 체크리스트, 병렬 수행계획 작성 완료
- 스레드별 작업 프롬프트와 작업 로그 체계 구축 완료
- IA/카피 정리 문서 작성 완료
- 디자인 토큰/앱 셸 초안 작성 완료
- Home 화면 1차 초안 구현 완료
- Scenario Catalog / Run Detail 1차 초안 구현 완료
- UI 전용 View Model / API 초안 작성 완료

### 아직 남은 것

- 공통 파일 병합 정리
- 상위 메뉴/용어 최종 정렬
- Home 실데이터 연결 마무리
- Run Detail 분석용 필드 보강
- Scenario / Run / Home 간 정합성 점검
- 최종 QA

## 3. 최우선 과제

## 3.1 P0: 공통 구조 통합 정리

### 목적

스레드별로 병렬 작업된 공통 파일을 하나의 기준안으로 정리한다.

### 대상 파일

- `app/ui/index.html`
- `app/ui/styles.css`
- `app/ui/app.js`

### 해야 할 일

1. 상위 메뉴 구조 최종 확정
   - `Home / Assets / Runs / Settings` 기준으로 우선 고정
   - `Insights`는 후속 차수로 분리 여부 결정
   - 임시 `Quick Run` 위치는 유지/흡수 여부 결정

2. 공통 레이아웃 정렬
   - 상단 헤더
   - 좌측 내비게이션
   - 페이지 타이틀 영역
   - 콘텐츠 패널 그리드

3. 공통 스타일 정렬
   - 카드
   - 패널
   - 배지
   - 필터 칩
   - 리스트 행
   - 코드/드로어 영역

4. 화면별 진입 구조 정리
   - Home
   - Scenario Catalog
   - Run Detail
   - Settings

### 담당

- 주 담당: Thread 02
- 협업: Thread 03, Thread 04

### 완료 기준

- 공통 파일의 구조가 하나의 일관된 기준으로 정리되어 있어야 한다.
- 화면별 클래스/스타일 충돌이 없어야 한다.
- 임시 메뉴/임시 라벨이 제거되거나 명시적으로 정리되어 있어야 한다.

## 3.2 P0: 용어/카피 최종 반영

### 목적

Thread 01이 정리한 IA/카피/용어를 실제 UI에 반영한다.

### 해야 할 일

1. 상위 메뉴명 최종 반영
2. 섹션명 최종 반영
3. 버튼명 최종 반영
4. 상태 배지명 최종 반영
5. 깨진 한글 제거

### 담당

- 주 담당: Thread 01
- 적용 협업: Thread 02, Thread 03, Thread 04

### 완료 기준

- UI 내 깨진 텍스트가 없어야 한다.
- 같은 의미의 용어가 화면마다 다르게 쓰이지 않아야 한다.

## 3.3 P0: UI 데이터 계약 정렬

### 목적

Thread 05가 만든 UI API/데이터 계약을 프론트 구현과 맞춘다.

### 해야 할 일

1. Home에서 쓰는 필드 정렬
   - KPI
   - 위험 런
   - 추천 액션
   - 최근 활동

2. Scenario Catalog에서 쓰는 필드 정렬
   - source type
   - latest run summary
   - derived relationship
   - scenario/project 표시명

3. Run Detail에서 쓰는 필드 정렬
   - snapshot
   - comparison summary
   - failure taxonomy
   - inspector detail

4. 프론트 fallback 로직 제거 또는 최소화

### 담당

- 주 담당: Thread 05
- 협업: Thread 03, Thread 04

### 완료 기준

- 프론트가 임시 가공 없이도 주요 화면을 렌더링할 수 있어야 한다.
- 응답 구조가 문서와 실제 코드에서 일치해야 한다.

## 4. 기능별 액션 플랜

## 4.1 Home 마감 작업

### 남은 이슈

- KPI 일부가 임시 집계에 기대고 있음
- Recommended Actions 우선순위 계산 로직이 단순함
- 최근 활동/최신성 데이터가 타임스탬프 공백 영향 받음

### 해야 할 일

1. `/api/v1/ui/home` 응답 최종 정렬
2. KPI 카드 실데이터 연결
3. Attention Board 규칙 정렬
4. Recommended Actions 계산 기준 구체화
5. High-Risk Runs 정렬 기준 확정

### 담당

- 주 담당: Thread 03
- 데이터 협업: Thread 05

### 완료 기준

- Home이 실데이터 기준으로 안정적으로 동작해야 한다.
- 어떤 항목을 먼저 봐야 하는지가 화면에서 분명해야 한다.

## 4.2 Scenario Catalog 마감 작업

### 남은 이슈

- 목록/상세 구조는 들어갔지만 데이터 정합성이 더 필요함
- Overview / History / Derived / Lineage의 실제 채움 수준 보강 필요
- Edit 진입 방식 최종 정리 필요

### 해야 할 일

1. `/api/v1/ui/scenarios` 응답 기준으로 목록 렌더링 정렬
2. `/api/v1/ui/scenarios/{scenario_id}` 기준으로 상세 렌더링 정렬
3. Overview 탭 정보 보강
4. Run History / Derived Scenarios / Lineage 표현 정리
5. 수정 모드 진입과 읽기 모드 구분 확정

### 담당

- 주 담당: Thread 04
- 데이터 협업: Thread 05
- 카피 협업: Thread 01

### 완료 기준

- 시나리오 탐색과 상태 확인이 수정 전에 우선되는 구조여야 한다.
- 시나리오의 최신 상태와 파생 관계를 쉽게 읽을 수 있어야 한다.

## 4.3 Run Detail 마감 작업

### 남은 이슈

- 일부 비교/분석 카드가 fallback 상태임
- 시간 정보와 실패 taxonomy 정보가 부족함
- Inspector는 들어갔지만 데이터 필드 보강 필요

### 해야 할 일

1. `/api/v1/ui/runs/{run_id}` 응답 구조 최종 정렬
2. Snapshot 카드 실데이터 정렬
3. Comparison 카드 실데이터 정렬
4. Failure taxonomy 연결
5. Inspector 상세 데이터 연결
6. Raw Evidence Drawer 실제 데이터 연결

### 담당

- 주 담당: Thread 04
- 데이터 협업: Thread 05

### 완료 기준

- 사용자가 로그를 직접 읽지 않아도 실패 원인과 변화 지점을 파악할 수 있어야 한다.

## 5. 데이터/백엔드 보강 과제

## 5.1 런 타임스탬프 보강 여부 결정

### 배경

현재 로그상 ScenarioRun / TestRun의 시계열 필드가 부족하여 다음 기능의 정확도가 떨어진다.

- 최근 7일 KPI
- Activity Feed
- 최신 실행 시점 표시
- Duration 계산

### 해야 할 일

1. `created_at`, `updated_at`, `started_at`, `completed_at` 필요 여부 결정
2. 모델/스키마/Alembic 반영 여부 결정
3. 기존 데이터 fallback 정책 정의

### 담당

- 주 담당: Thread 05
- 검토 협업: 전체

### 완료 기준

- 시간 기반 지표의 정확도 확보 방향이 결정되어 있어야 한다.

## 5.2 실패 taxonomy 보강

### 배경

Run Detail 분석 기능을 안정적으로 제공하려면 실패 사유 분류가 더 구조적으로 필요하다.

### 해야 할 일

1. failure taxonomy 응답 구조 확정
2. new failure types 계산 방식 정리
3. comparison summary 필드 정리

### 담당

- 주 담당: Thread 05
- 소비 협업: Thread 04

### 완료 기준

- 실패 분류가 Run Detail에서 일관되게 노출되어야 한다.

## 6. 통합 QA 액션 플랜

## 6.1 화면 점검

1. Home 렌더링 정상 여부
2. Scenario Catalog 목록/상세 전환 정상 여부
3. Run Detail 비교/Inspector/Drawer 동작 여부
4. Settings 기본 동작 여부

## 6.2 데이터 점검

1. KPI 숫자 노출 여부
2. 추천 액션 노출 여부
3. 최신 런 요약 노출 여부
4. 실패 taxonomy 노출 여부
5. 비교 요약 노출 여부

## 6.3 품질 점검

1. 텍스트 깨짐 여부
2. 콘솔 에러 여부
3. 빈 상태 처리 여부
4. 반응형 레이아웃 정상 여부
5. 중복 스타일 충돌 여부

### 담당

- 주 담당: Thread 05
- 전체 협업

### 완료 기준

- 주요 사용자 플로우에 치명적인 막힘이 없어야 한다.

## 7. 권장 실행 순서

### Step 1

- Thread 02가 공통 파일 통합 정리
- Thread 01이 용어/카피 최종 반영 포인트 정리

### Step 2

- Thread 05가 UI 데이터 계약 확정
- Thread 03, Thread 04가 해당 계약 기준으로 화면 정리

### Step 3

- Home 실데이터 연결 마감
- Scenario Catalog / Run Detail 데이터 연결 마감

### Step 4

- 타임스탬프/실패 taxonomy 보강 여부 결정 및 반영

### Step 5

- 통합 QA
- 잔여 이슈 정리
- 후속 차수 백로그 정리

## 8. 이번 차수에서 반드시 끝내야 할 것

- 공통 셸 정리
- Home 실동작 가능 상태
- Scenario Catalog 실동작 가능 상태
- Run Detail 실동작 가능 상태
- UI API 계약 정렬
- 텍스트/카피 정리
- 기본 QA 완료

## 9. 이번 차수에서 미뤄도 되는 것

- Insights 전면 구현
- 고급 Lineage 그래프
- 저장 필터/개인화 큐
- 고급 추천 로직
- 리더십용 리포팅 뷰

## 10. 최종 한 줄 요약

다음 단계의 핵심은 `기획 보강`이 아니라 `공통 파일 통합 -> 데이터 계약 정렬 -> 핵심 3개 화면 실데이터 마감 -> QA`이다.
