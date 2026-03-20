# EvalOps UI 개편 5개 스레드 병렬 수행계획

## 1. 문서 목적

이 문서는 UI 개편 작업을 5개 스레드로 병렬 분업하기 위한 실행 계획서이다.

목표는 다음과 같다.

- 작업 충돌 최소화
- 선행 작업과 병렬 가능 작업 구분
- 스레드별 책임 범위 명확화
- 각 스레드가 스스로 진행 상태를 기록할 수 있도록 운영 방식 정의

## 2. 운영 원칙

### 2.1 공통 원칙

- 모든 스레드는 작업 시작 전 자신의 담당 파일에 `작업중` 상태를 기록한다.
- 모든 스레드는 작업 완료 후 자신의 담당 파일에 `완료` 상태와 완료 일시를 기록한다.
- 다른 스레드의 파일을 직접 수정하지 않는다.
- 공통 파일을 수정해야 할 경우 담당 스레드 또는 통합 스레드와 먼저 정렬한다.
- UI 구조 변경은 가능하면 `작은 단위`로 나누어 병합한다.

### 2.2 상태 표기 규칙

각 스레드는 아래 상태값만 사용한다.

- `대기`
- `작업중`
- `리뷰대기`
- `완료`
- `차단`

### 2.3 기록 규칙

각 스레드 파일에 아래 항목을 남긴다.

- 현재 상태
- 담당 작업
- 시작 일시
- 완료 일시
- 수정 파일
- 이슈/차단 사항
- 다음 작업

## 3. 스레드 구성

## 3.1 Thread 01: 기획/IA/카피 정리

### 역할

- 전체 정보 구조 정리
- 화면 간 흐름 정리
- 텍스트/카피 정비
- UI 의미 체계 정리

### 담당 범위

- 상위 메뉴 구조 확정
- Assets / Runs 내부 구조 확정
- 기존 탭 구조 매핑
- 화면명/섹션명/버튼 문구 정리
- 깨진 한글 및 인코딩 문구 정리

### 주요 산출물

- IA 보정안
- 카피 정리안
- 상태/라벨 명명 규칙

### 병렬 가능 여부

- 즉시 착수 가능

## 3.2 Thread 02: 디자인 토큰/앱 셸/공통 스타일

### 역할

- 시각 규칙과 공통 레이아웃 정의
- 공통 UI 토대 구축

### 담당 범위

- 색상/타이포/간격 토큰
- 상단 헤더
- 좌측 내비게이션
- 공통 카드/패널 스타일
- 배지/칩/리스트 스타일
- 반응형 셸 구조

### 주요 산출물

- 스타일 토큰 초안
- 신규 앱 셸
- 공통 UI 스타일 레이어

### 병렬 가능 여부

- Thread 01의 IA 초안을 참고하되, 기본 구조 작업은 병렬 착수 가능

## 3.3 Thread 03: Home 화면

### 역할

- 운영 대시보드인 Home 화면 구현

### 담당 범위

- KPI 카드
- Attention Board
- Recommended Actions
- Recent Activity Feed
- High-Risk Runs 테이블
- 추이/커버리지 카드

### 주요 산출물

- Home 화면 UI
- Home 렌더링 로직

### 병렬 가능 여부

- Thread 02 셸 구조를 기준으로 진행
- 집계 데이터가 필요하면 Thread 05와 협업

## 3.4 Thread 04: Scenario Catalog + Run Detail UI

### 역할

- 핵심 탐색/분석 화면 구현

### 담당 범위

- Scenario Catalog 목록/상세 구조
- Scenario Overview/Turns/Criteria/History 구조
- Run Detail 헤더/분석/Inspector 구조
- Raw Evidence Drawer UI

### 주요 산출물

- Scenario Catalog UI
- Run Detail UI
- 읽기 중심 정보 구조

### 병렬 가능 여부

- Thread 02 셸/공통 스타일 기반으로 병렬 가능
- 상세 데이터 구조는 Thread 05와 조율 필요

## 3.5 Thread 05: 데이터/API/통합/QA

### 역할

- UI가 필요로 하는 데이터 구조 정리
- 프론트-백 간 연결
- 통합 QA와 병합 관리

### 담당 범위

- Home 집계 데이터 정의 및 구현
- Scenario 요약/관계 데이터 정의 및 구현
- Run 비교/분석 데이터 정의 및 구현
- 화면 통합 점검
- QA 체크리스트 운영

### 주요 산출물

- 집계 API 또는 뷰 모델
- 비교 데이터 구조
- 통합 점검 결과

### 병렬 가능 여부

- 전 구간 병렬 지원 가능
- 마지막 병합 단계에서 중심 역할 수행

## 4. 권장 작업 순서

### 1차 착수

- Thread 01
- Thread 02
- Thread 05

### 2차 착수

- Thread 03
- Thread 04

### 이유

- Thread 01은 구조와 카피를 정리해야 한다.
- Thread 02는 공통 셸과 스타일을 먼저 깔아야 한다.
- Thread 05는 집계/API 정의를 먼저 시작해야 UI 구현이 막히지 않는다.
- Thread 03, Thread 04는 셸과 데이터 구조가 어느 정도 정리되면 본격 진행하는 것이 효율적이다.

## 5. 파일 충돌 최소화 전략

### 5.1 문서 담당

- Thread 01
  - 기획 문서
  - 카피 문서

### 5.2 스타일 담당

- Thread 02
  - `app/ui/styles.css`
  - 셸 구조 관련 `index.html`

### 5.3 Home 담당

- Thread 03
  - Home 렌더링 함수
  - Home 전용 섹션 마크업

### 5.4 Scenario/Run 담당

- Thread 04
  - Scenario Catalog 렌더링 함수
  - Run Detail 렌더링 함수
  - Inspector/Drawer UI

### 5.5 통합 담당

- Thread 05
  - API
  - 집계 로직
  - QA 문서
  - 최종 병합 체크

## 6. 선후관계

### 선행 필요

- IA 확정 초안
- 공통 셸 초안
- 데이터 요구사항 초안

### 병렬 가능

- 카피 정리
- 디자인 토큰 정리
- Home 세부 UI 작업
- Scenario/Run 세부 UI 작업
- 집계 API 설계

### 후행 필요

- 최종 QA
- 병합 후 카피/스타일 정합성 점검
- 반응형 보정

## 7. 스레드별 완료 기준

## 7.1 Thread 01 완료 기준

- 화면명/섹션명/버튼명 초안 확정
- IA 관련 오해 요소 제거
- 깨진 텍스트 정리안 완료

## 7.2 Thread 02 완료 기준

- 신규 셸 구조 적용
- 공통 스타일 토큰 반영
- 주요 배지/카드/패널 스타일 반영

## 7.3 Thread 03 완료 기준

- Home 화면 주요 카드/테이블이 동작
- 더미 또는 실데이터와 연결됨
- 운영 우선순위가 화면에 드러남

## 7.4 Thread 04 완료 기준

- Scenario Catalog 읽기 중심 화면 완성
- Run Detail 분석 중심 화면 완성
- Raw Evidence 보조 노출 구조 정리

## 7.5 Thread 05 완료 기준

- 필요한 집계/요약 데이터 구조 제공
- 주요 통합 이슈 정리
- QA 체크리스트 운영 가능 상태

## 8. 병합 전략

### 1단계 병합

- Thread 01 + Thread 02 정합성 확인

### 2단계 병합

- Thread 03 Home 병합
- Thread 04 Scenario/Run 병합

### 3단계 병합

- Thread 05 데이터 연결 및 최종 QA

## 9. 사용 파일

아래 파일을 각 스레드의 작업 현황판으로 사용한다.

- `docs/thread-worklogs/thread-01.md`
- `docs/thread-worklogs/thread-02.md`
- `docs/thread-worklogs/thread-03.md`
- `docs/thread-worklogs/thread-04.md`
- `docs/thread-worklogs/thread-05.md`

## 10. 바로 실행할 초기 지시

### Thread 01

- IA와 카피 정리부터 시작

### Thread 02

- 디자인 토큰과 앱 셸 초안부터 시작

### Thread 03

- Home 화면 블록 분해와 필요한 데이터 목록 정리부터 시작

### Thread 04

- Scenario Catalog와 Run Detail 공통 구조부터 시작

### Thread 05

- Home/Scenario/Run용 데이터 요구사항 정리와 집계 API 초안부터 시작
