# Thread 02 디자인 토큰 및 앱 셸 초안

## 1. 문서 목적

이 문서는 EvalOps UI 개편의 Thread 02 산출물로서 다음 항목을 정리한다.

- 현재 `app/ui/styles.css` 구조 분석
- 공통 디자인 토큰 초안
- 상단 글로벌 헤더 + 좌측 내비게이션 중심 앱 셸 구조
- 카드, 패널, KPI 카드, 배지, 칩, 리스트 행의 공통 스타일 규칙
- 반응형 동작 기준

이 문서는 Home / Scenario Catalog / Run Detail이 같은 시각 체계 안에서 구현될 수 있도록 공통 기반을 먼저 정의하는 데 목적이 있다.

## 2. 현재 `app/ui/styles.css` 분석

### 2.1 현재 구조 요약

- 기본 토큰은 `:root`에 색상 중심으로만 정의되어 있다.
- 레이아웃은 `220px` 좌측 사이드바 + 우측 콘텐츠의 2열 그리드다.
- 상단 영역은 `hero` 하나에 설명과 액션을 함께 담는 구조다.
- 공통 컴포넌트는 `panel`, `stat-card`, `badge`, `list-item` 수준까지 존재한다.
- 반응형 규칙은 `1080px` 단일 브레이크포인트만 존재한다.

### 2.2 유지할 요소

- 단일 CSS 파일 기반의 단순 구조
- `panel`, `badge`, `list-item`, `code-box` 등 재사용 가능한 공통 클래스
- 기존 JS가 의존하는 `nav-link`, `tab-panel`, `scenario-view`, 주요 ID 구조

### 2.3 교체 또는 확장할 요소

- 색상 토큰이 의미 계층 없이 평면적으로 정의되어 있어 배경, 표면, 상태, 강조 레벨을 분리해야 한다.
- 타이포 토큰이 부재해 페이지 제목, 섹션 제목, 메타 텍스트의 계층이 약하다.
- 간격, 반경, 그림자, 컨트롤 높이 토큰이 없어 화면 간 밀도 일관성이 떨어진다.
- 기존 `hero`는 탭형 admin 소개 배너 성격이 강해 제품형 글로벌 헤더로 대체가 필요하다.
- 좌측 내비게이션이 단순 탭 버튼 나열 구조라 저장 뷰, 보조 라벨, 환경 맥락을 담기 어렵다.
- 반응형 기준이 1개뿐이라 태블릿, 노트북, 모바일 동작 기준이 부족하다.

### 2.4 Thread 02에서 잡는 방향

- 기존 JS 훅은 유지하고 시각 계층만 제품형 셸로 재구성한다.
- 토큰은 `semantic token` 중심으로 재정의하되, 기존 변수명은 호환 alias로 유지한다.
- Home / Assets / Runs / Settings 계열 화면이 같은 패널 언어를 공유하도록 카드와 리스트 규칙을 먼저 통일한다.
- Raw JSON과 긴 폼은 기본 표면이 아니라 보조 표면으로 보이도록 대비를 재조정한다.

## 3. 명칭 가정 및 협업 메모

- Thread 01이 IA와 카피를 확정 중이므로 top-level 명칭은 아직 임시안이다.
- 현재 코드 반영에서는 좌측 주 내비게이션을 `Home / Assets / Quick Run / Runs / Settings`로 둔다.
- 장기 목표 IA는 `Home / Assets / Runs / Insights / Settings`이며, `Quick Run`은 현재 기능 보존을 위한 임시 엔트리로 본다.
- 상태명, 배지명, 화면 카피는 Thread 01 표준 용어집이 나오면 치환 가능한 구조로 유지한다.

## 4. 디자인 토큰 초안

### 4.1 색상 토큰

#### 배경 / 표면

- `--color-bg`: `#F4F7FB`
- `--color-bg-alt`: `#EAF0F6`
- `--color-surface`: `#FFFFFF`
- `--color-surface-muted`: `#EEF3F8`
- `--color-surface-elevated`: `#FCFDFE`
- `--color-surface-strong`: `#16202B`

#### 텍스트

- `--color-ink`: `#16202B`
- `--color-ink-2`: `#425466`
- `--color-ink-3`: `#6D7B8A`
- `--color-ink-inverse`: `#F8FAFC`

#### 강조 / 상태

- `--color-accent`: `#1565C0`
- `--color-accent-strong`: `#0F4C93`
- `--color-accent-soft`: `#DCEBFA`
- `--color-success`: `#1F8F5F`
- `--color-success-soft`: `#DCF6EA`
- `--color-warning`: `#B7791F`
- `--color-warning-soft`: `#FEF0D8`
- `--color-danger`: `#C53B3B`
- `--color-danger-soft`: `#FCE1E1`

#### 보더 / 디바이더

- `--color-border`: `#D7E0EA`
- `--color-border-strong`: `#BAC7D6`
- `--color-border-contrast`: `rgba(148, 163, 184, 0.22)`

### 4.2 타이포 토큰

- 폰트 스택: `"Pretendard Variable", "Pretendard", "Noto Sans KR", "Malgun Gothic", sans-serif`
- `--font-size-page-title`: `28px`
- `--font-size-section-title`: `20px`
- `--font-size-panel-title`: `16px`
- `--font-size-body`: `14px`
- `--font-size-meta`: `12px`
- `--line-height-tight`: `1.25`
- `--line-height-base`: `1.5`
- `--line-height-relaxed`: `1.65`

### 4.3 간격 토큰

- `--space-1`: `4px`
- `--space-2`: `8px`
- `--space-3`: `12px`
- `--space-4`: `16px`
- `--space-5`: `20px`
- `--space-6`: `24px`
- `--space-7`: `32px`
- `--space-8`: `40px`

### 4.4 반경 토큰

- `--radius-sm`: `8px`
- `--radius-md`: `12px`
- `--radius-lg`: `16px`
- `--radius-xl`: `20px`
- `--radius-pill`: `999px`

### 4.5 그림자 토큰

- `--shadow-soft`: `0 12px 32px rgba(15, 23, 42, 0.08)`
- `--shadow-panel`: `0 18px 40px rgba(15, 23, 42, 0.08)`
- `--shadow-float`: `0 20px 48px rgba(15, 23, 42, 0.14)`

### 4.6 밀도 / 컨트롤 토큰

- `--control-sm`: `32px`
- `--control-md`: `40px`
- `--control-lg`: `48px`
- 기본 패널 패딩: `20px`
- 기본 리스트 행 최소 높이: `72px`
- 기본 카드 간 간격: `16px`

## 5. 앱 셸 구조 초안

### 5.1 글로벌 구조

```text
+--------------------------------------------------------------------------------------+
| Top Header                                                                           |
| [Search...............................] [Env] [Quick Action] [Refresh] [User]       |
+---------------------------+----------------------------------------------------------+
| Left Navigation           | Page Intro / Title Block                                 |
| Home                      +----------------------------------------------------------+
| Assets                    | Page Content                                             |
| Quick Run (temporary)     | - KPI / Card grid                                        |
| Runs                      | - Split panels                                           |
| Settings                  | - Lists / Detail panels                                  |
|                           | - Drawer / Code box                                      |
| Saved Views               |                                                          |
+---------------------------+----------------------------------------------------------+
```

### 5.2 셸 규칙

- 상단 글로벌 헤더는 고정되며 검색, 환경 선택, 빠른 액션, 새로고침을 담는다.
- 좌측 내비게이션은 상위 엔트리와 저장 뷰를 함께 담는 제품형 rail로 설계한다.
- 페이지 소개 영역은 화면 공통의 문맥 블록으로 사용한다.
- 실제 화면 내용은 `panel`, `kpi-card`, `list-row`, `code-box` 조합으로 쌓는다.
- 기존 탭 렌더링 구조는 유지하되, 시각적으로는 “페이지 전환”처럼 보이도록 한다.

## 6. 공통 UI 규칙

### 6.1 카드 / 패널

#### 공통 카드

- 흰색 표면 + 약한 보더 + 중간 그림자를 기본으로 한다.
- 패딩은 `20px`, 반경은 `16px`를 기본값으로 사용한다.
- 카드 안 정보는 제목, 보조 설명, 본문 순으로 계층을 명확히 둔다.

#### 패널

- 표 형태, 리스트, 폼, 코드 박스 모두 `panel` 표면 위에 배치한다.
- 패널 헤더는 제목과 보조 설명 또는 액션을 한 줄 안에서 정렬한다.
- 패널 헤더와 본문 사이 간격은 `16px`를 기본으로 둔다.

### 6.2 KPI 카드

- 숫자 중심 계층을 사용하고 제목은 메타 색상으로 둔다.
- 델타 또는 상태 보조값을 하단 혹은 우측에 둔다.
- 위험성 높은 KPI만 위험 배경을 약하게 틴트한다.
- 카드 최소 높이는 `128px` 이상으로 확보한다.

### 6.3 상태 배지

- 높이 `24px`, 좌우 패딩 `10px`, pill 반경을 사용한다.
- 상태 표현은 `neutral / accent / success / warning / danger` 5계열로 통일한다.
- source type은 별도 색 계열을 사용하되 카드 내부 보조 신호로만 쓴다.
- 텍스트는 되도록 단수 명사 또는 상태 형용사로 짧게 유지한다.

### 6.4 필터 칩

- 배지보다 한 단계 큰 클릭 표면으로 설계한다.
- 비선택 상태는 `surface-muted`, 선택 상태는 `accent-soft`를 사용한다.
- hover 시 경계선 대비만 약하게 높이고 과한 그림자는 쓰지 않는다.

### 6.5 리스트 행

- 최소 높이 `72px`, 패딩 `14~16px`
- 제목, 메타, 상태를 3영역으로 분리한다.
- hover 시 보더와 배경 톤만 미세하게 강조한다.
- 선택 상태는 파란 면 채우기보다 부드러운 accent tint + inset outline을 사용한다.

### 6.6 코드 박스 / 보조 표면

- Raw JSON, 응답 payload, 비교 결과는 기본 화면보다 한 단계 낮은 보조 표면에 둔다.
- 다크 코드 박스는 유지하되 보더 대비를 높여 패널 맥락 안에서 분리한다.
- 기본 화면에서 “로그가 주인공”처럼 보이지 않도록 높이와 위치를 제어한다.

## 7. 반응형 기준

### 7.1 Desktop XL `1440px+`

- 좌측 rail `280px`
- KPI 4~5열
- 메인 패널은 2~3열 그리드 허용

### 7.2 Desktop / Laptop `1024px ~ 1439px`

- 좌측 rail `256px`
- KPI 3~4열
- 일반 패널은 2열

### 7.3 Tablet `768px ~ 1023px`

- 사이드바는 상단 보조 영역처럼 접히거나 가로 스크롤 가능한 nav strip으로 전환
- 글로벌 헤더는 2행 구성 허용
- 주요 그리드는 1열 또는 2열 혼합

### 7.4 Mobile `767px 이하`

- 헤더 액션은 줄바꿈 허용
- 좌측 내비는 상단 스택 또는 스크롤 가능한 버튼 그룹으로 전환
- 카드, 패널, 리스트는 모두 1열
- 긴 액션 버튼은 전체 폭을 허용

## 8. 코드 반영 원칙

- `app/ui/styles.css`
  - 의미 기반 토큰 계층 추가
  - 기존 변수는 alias로 유지
  - 카드, 배지, 칩, 리스트 행의 공통 규칙 추가

- `app/ui/index.html`
  - 상단 글로벌 헤더 추가
  - 좌측 내비게이션을 제품형 rail로 재구성
  - 기존 탭 ID와 폼 ID는 유지

## 9. Thread 02 완료 기준 체크

- 디자인 토큰 문서: 이 문서로 충족
- 앱 셸 구조 초안: 이 문서와 `app/ui/index.html` 코드 초안으로 충족
- 공통 UI 규칙: 이 문서와 `app/ui/styles.css` 반영 초안으로 충족
