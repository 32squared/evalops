# Thread 02 작업 현황

## 기본 정보

- 담당 영역: 디자인 토큰 / 앱 셸 / 공통 스타일
- 현재 상태: 완료
- 담당자: 미정

## 담당 작업

- 색상/타이포/간격 토큰 정의
- 상단 글로벌 헤더 구조
- 좌측 내비게이션 구조
- 공통 카드/패널/배지 스타일
- 반응형 셸 구조

## 초기 작업지시

- 신규 앱 셸의 전체 골격을 먼저 설계한다.
- Home, Scenario Catalog, Run Detail에서 공통으로 쓰일 토큰과 컴포넌트를 우선 정의한다.
- 기존 `styles.css`를 분석해 유지할 것과 교체할 것을 구분한다.
- 좌측 내비게이션과 상단 헤더의 반응형 규칙을 먼저 정한다.

## 첫 번째 액션

1. 공통 색상 토큰 초안 작성
2. 타이포/간격/반경 토큰 초안 작성
3. 상단 헤더 + 좌측 내비 골격 설계
4. 공통 카드/배지/칩 스타일 기준 정리

## 선행 확인사항

- Thread 01의 메뉴 구조/용어 초안
- `docs/datumo-ui-replan.md`
- `docs/datumo-wireframes.md`

## 완료 기준 상세

- 전역 셸 구조가 정의되어 있어야 한다.
- 공통 색상/타이포/간격 규칙이 정리되어 있어야 한다.
- 카드/패널/배지 스타일 기준이 정리되어 있어야 한다.

## 진행 기록

- 시작 일시: 2026-03-18 14:01:16 +09:00
- 완료 일시: 2026-03-18 14:10:48 +09:00
- 최근 업데이트: 디자인 토큰 문서 작성 완료. `app/ui/styles.css`에 토큰/공통 컴포넌트/반응형 셸 초안을 반영했고, `app/ui/index.html`에 글로벌 헤더 + 좌측 rail 구조를 적용했다.

## 수정 파일

- `docs/thread-worklogs/thread-02.md`
- `docs/thread-02-design-foundation.md`
- `app/ui/styles.css`
- `app/ui/index.html`

## 이슈 / 차단 사항

- 상위 메뉴 라벨은 Thread 01 IA 확정 전까지 임시안(`Home / Assets / Quick Run / Runs / Settings`)으로 유지했다.
- `app/ui/styles.css`, `app/ui/index.html`는 공통 기반 파일이라 Thread 03, Thread 04가 병행 수정 시 충돌 가능성이 있다. 카드/배지/리스트 규칙은 재사용하고 레이아웃 본문만 확장하는 방식으로 병합 권장.

## 다음 작업

- Thread 01 확정 용어집 기준으로 상위 메뉴명, 상태명, 배지 텍스트를 최종 정렬한다.
- Thread 03, Thread 04가 Home / Scenario Catalog / Run Detail 구현 시 공통 카드, 패널, 배지, 리스트 행 클래스를 그대로 활용하도록 공유한다.

## 협업 메모

- Thread 01: 상위 IA가 `Runs / Insights`로 최종 확정되면 현재 `Quick Run` 임시 엔트리 치환이 필요하다.
- Thread 03: Home KPI 카드와 Attention Board는 `stat-card`, `panel`, `badge`, `filter-chip` 토큰 위에서 확장하는 것을 권장한다.
- Thread 04: Scenario Catalog / Run Detail은 새 셸을 유지하고, 상세 패널/리스트 행은 `panel`, `list-item`, `result-card`, `code-box` 조합으로 맞추는 것이 충돌이 적다.

## 협업 필요 스레드

- Thread 01: 메뉴명/상태명/카피 정합성 확인
- Thread 03: Home 레이아웃 요구사항 반영
- Thread 04: Scenario/Run 화면 공통 스타일 공유

## 상태 변경 규칙

- 작업 시작 시: `현재 상태: 작업중` 으로 변경
- 검토 요청 시: `현재 상태: 리뷰대기` 로 변경
- 작업 종료 시: `현재 상태: 완료` 로 변경
