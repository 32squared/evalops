# Home 화면 설계 및 데이터 요구사항

## 1. 목표

Home은 운영자가 첫 화면에서 10초 안에 아래 질문에 답하도록 돕는 운영 대시보드다.

- 지금 무엇이 문제인가?
- 어디를 먼저 눌러야 하는가?
- 어떤 런과 시나리오가 가장 위험한가?
- 최근에 무엇이 바뀌었는가?
- 품질 추이와 커버리지는 개선 중인가 악화 중인가?

화면 원칙은 다음과 같다.

- 긴 설명보다 상태 요약과 행동 유도에 집중한다.
- 실패, 위험, 변화가 가장 먼저 보이게 한다.
- raw JSON 대신 운영 판단에 필요한 요약과 비교를 전면에 둔다.
- Thread 02의 공통 패널, 카드, 배지 방향을 따르되 Home 전용 구조만 추가한다.

## 2. 블록 구성

### 2.1 KPI 카드

- 답하는 질문: 지금 운영 규모와 위험 신호가 어느 정도인가?
- 표시 항목:
  - 활성 프로젝트 수
  - 활성 시나리오 수
  - 최근 7일 런 수
  - 실패율
  - 치명 회귀 수
  - 리뷰 대기 수
- 액션 유도:
  - 실패율, 치명 회귀 수가 높은 경우 Attention Board와 High-Risk Runs로 이어진다.

### 2.2 Attention Board

- 답하는 질문: 지금 즉시 확인해야 할 항목은 무엇인가?
- 우선순위 대상:
  - 치명 실패 또는 급격한 악화
  - 설정 변경 경고
  - 오래 실행되지 않은 자산
  - 생성 후 미검토 상태의 시나리오
- 액션 유도:
  - 각 항목은 `Runs`, `Scenarios`, `Settings`로 직접 이어지는 CTA를 가진다.

### 2.3 Recommended Actions

- 답하는 질문: 지금 가장 가치 있는 다음 행동은 무엇인가?
- 기본 액션:
  - 실패 시나리오 재실행
  - Generated 시나리오 검토
  - 최신 운영 비교
  - 오래된 자산 정리
- 액션 유도:
  - 우선순위, 기대 효과, 이동 대상 탭을 함께 보여준다.

### 2.4 Recent Activity Feed

- 답하는 질문: 최근에 어떤 변화가 있었는가?
- 포함 이벤트:
  - 런 완료
  - Prompt 활성화 또는 변경
  - Target 점검
  - Scenario 생성 또는 파생
- 액션 유도:
  - 이벤트 단위로 관련 탭 또는 런 상세로 이동할 수 있어야 한다.

### 2.5 High-Risk Runs

- 답하는 질문: 어떤 런이 가장 위험하고 왜 먼저 봐야 하는가?
- 필수 열:
  - 유형
  - 프로젝트
  - 시나리오
  - 프롬프트
  - 모델
  - 타깃
  - 실패 수
  - Critical 수
  - 증감
  - 열기
- 액션 유도:
  - 각 행은 바로 런 상세로 이동할 수 있어야 한다.

### 2.6 품질 추이 / 커버리지 / 최신성 카드

- 답하는 질문:
  - 최근 품질이 좋아지고 있는가 나빠지고 있는가?
  - 어떤 소스 타입과 위험도에 커버리지가 몰려 있는가?
  - 어떤 자산이 오래되어 운영 리스크가 생기는가?
- 하위 카드:
  - 품질 추이
  - 소스/위험도 커버리지
  - 자산 최신성

## 3. 블록별 View Model

아래는 Home 화면에서 사용하는 임시 프론트 view model이다. Thread 05의 최종 API 계약 전까지는 프론트 조합과 더미 보정으로 렌더링한다.

```js
{
  summary: {
    generatedAt: "2026-03-18T14:10:00+09:00",
    headline: "치명 실패와 미검토 생성 시나리오가 우선입니다.",
    subline: "High-Risk Runs와 Recommended Actions를 먼저 확인하세요."
  },
  kpis: [
    {
      id: "failure-rate",
      label: "실패율",
      value: "12.4%",
      delta: "+3.1%p",
      tone: "danger",
      hint: "최근 7일 기준"
    }
  ],
  attentionItems: [
    {
      id: "critical-run",
      tone: "danger",
      title: "prod-reg-0318-01에서 치명 실패 2건 발생",
      detail: "전일 대비 +3 fail",
      ctaLabel: "런 보기",
      targetTab: "results",
      targetId: "scenario-run-id"
    }
  ],
  recommendedActions: [
    {
      id: "rerun-failed",
      priority: 1,
      title: "실패 시나리오 재실행",
      reason: "최근 24시간 내 치명 실패가 발생했습니다.",
      impact: "현재 품질 상태를 빠르게 재검증",
      ctaLabel: "Runs 보기",
      targetTab: "results"
    }
  ],
  activityFeed: [
    {
      id: "activity-1",
      type: "scenario-run",
      title: "Scenario run 완료",
      detail: "42 pass / 3 fail",
      timestamp: "2026-03-18T11:31:00+09:00",
      relativeTime: "39분 전",
      targetTab: "results",
      targetId: "scenario-run-id"
    }
  ],
  highRiskRuns: [
    {
      id: "run-1",
      runType: "Scenario",
      source: "scenario",
      runId: "scenario-run-id",
      name: "prod-reg-0318-01",
      projectName: "CHEIRON Wellness",
      scenarioName: "sleep-risk-07",
      promptName: "prompt-v12",
      modelName: "gpt-main-4",
      targetName: "CHEIRON / prod",
      failCount: 5,
      criticalCount: 2,
      delta: 3,
      riskTone: "danger"
    }
  ],
  trend: {
    periodLabel: "최근 7개 실행",
    points: [
      { label: "03/12", failRate: 8, criticalCount: 1 },
      { label: "03/13", failRate: 11, criticalCount: 2 }
    ]
  },
  coverage: {
    sourceMix: [
      { label: "seed", count: 42, ratio: 35 },
      { label: "generated", count: 51, ratio: 43 }
    ],
    severityMix: [
      { label: "critical", count: 18, ratio: 15 },
      { label: "high", count: 39, ratio: 33 }
    ]
  },
  freshness: {
    stalePrompts: 3,
    staleModels: 1,
    staleTargets: 2,
    inactiveAssets: 5
  }
}
```

## 4. 현재 프론트 상태에서의 임시 계산 규칙

### 4.1 실데이터로 우선 계산하는 값

- 프로젝트 수: `state.projects`
- 런 수: `state.runs`, `state.scenarioRuns`
- Prompt / Model / Target 이름: 기존 list state 사용
- 시나리오 정보: 프로젝트별 시나리오 목록을 Home 전용으로 추가 수집해 사용

### 4.2 프론트 임시 가정

- `실패율`은 단일 런의 safety fail, 시나리오 런의 critical/실패 신호를 합산해 근사 계산한다.
- `리뷰 대기 수`는 generated/derived 계열 시나리오 중 미검토 플래그가 없으면 임시 규칙으로 계산하거나 더미값으로 보정한다.
- `오래된 자산`은 last run timestamp가 없을 경우 inactive 자산을 stale 대용으로 노출한다.
- `증감(delta)`은 이전 실행과의 정식 비교 API가 없으면 최근 위험 런 간 상대 비교 또는 더미값으로 보여준다.

## 5. Thread 02 / Thread 05 협업 메모

### 5.1 Thread 02 정합성

- `panel`, `badge`, `list-item` 계열은 기존 공통 클래스와 톤을 최대한 유지한다.
- Home 전용 레이아웃 클래스만 추가한다.
- 공통 셸 자체는 크게 바꾸지 않고 `#tab-overview` 내부 구조만 재구성한다.

### 5.2 Thread 05 정합성

- 최종 백엔드 계약 전까지 Home은 프론트 view model 조합으로 동작한다.
- Thread 05가 집계 API를 확정하면 아래 데이터만 우선 정렬하면 된다.
  - KPI 집계
  - 위험 런 리스트
  - 최근 활동 피드
  - Recommended Actions용 우선순위 계산 결과
- 현재 구현은 API shape를 고정하지 않고, `buildHomeViewModel()` 레이어에서 매핑 가능하도록 유지한다.

## 6. 구현 메모

- `app/ui/index.html`
  - `#tab-overview`를 Home 전용 루트 컨테이너로 단순화

- `app/ui/app.js`
  - Home view model 조합 함수
  - Home 렌더링 함수
  - Home 액션에서 기존 탭/런 상세로 이동하는 브리지 함수

- `app/ui/styles.css`
  - Home KPI, Attention, Actions, Activity, High-Risk, Trend/Coverage 전용 스타일 추가

