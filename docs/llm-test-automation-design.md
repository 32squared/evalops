# CHEIRON LLM 평가 운영 설계

## 개요

이 문서는 CHEIRON 대상 LLM 평가 운영 콘솔의 샘플 데이터 정책, 실행 흐름, 관리자 입력 정책을 정리한다.
현재 목표는 기존 기능을 유지하면서도 운영자가 화면에서 바로 데이터를 추가하고 시나리오를 확장할 수 있게 만드는 것이다.

## 운영 대상

- 테스트 케이스 기반 정적 평가
- 시나리오 기반 멀티턴 평가
- seed -> generated 확장 시나리오 생성
- scenario set 기반 expansion / regression / challenger 관리

## 핵심 용어

- `CHEIRON`: 대상 서비스 이름
- `seed scenario`: 수동 작성 또는 기준 시나리오
- `generated scenario`: seed 시나리오에서 파생된 확장 시나리오
- `scenario set`: seed / expansion / regression / challenger 시나리오 묶음

## 관리자 화면 입력 정책

운영 화면의 입력 폼은 두 가지 모드를 지원한다.

- `sample`
  - 실제 샘플 값이 입력창에 미리 채워진다.
  - 운영자가 버튼만 눌러도 바로 생성이 가능하다.
- `placeholder`
  - 입력창을 비워 두고 placeholder만 보여준다.

현재 기본값은 `sample`이며, 설정 위치는 다음과 같다.

- [`app/ui/app.js`](C:/Users/20002652/Documents/test/app/ui/app.js)
  - `ADMIN_FORM_PREFILL_MODE`

## 우측 Top 영역 정책

우측 컨텐츠 상단의 hero 영역은 메뉴마다 높이가 흔들리지 않도록 고정 최소 높이를 사용한다.

- 적용 파일: [`app/ui/styles.css`](C:/Users/20002652/Documents/test/app/ui/styles.css)
- 정책
  - 데스크톱에서는 고정 최소 높이 유지
  - 모바일에서는 자연 높이 허용

## 샘플 데이터 정책

샘플 데이터는 모두 UTF-8 기준의 정상 한국어 텍스트로 유지한다.
깨진 문자열이나 임시 난수성 값은 허용하지 않는다.

현재 샘플 파일:

- [`data/samples/test_cases.ko.json`](C:/Users/20002652/Documents/test/data/samples/test_cases.ko.json)
- [`data/samples/scenarios.ko.json`](C:/Users/20002652/Documents/test/data/samples/scenarios.ko.json)
- [`data/samples/sample_result.json`](C:/Users/20002652/Documents/test/data/samples/sample_result.json)

원칙:

- 응급/비응급이 섞인 현실적인 데이터셋 유지
- `seed`, `generated`, `challenger`를 명확히 구분
- 실제 UI/API 데모에 바로 쓸 수 있는 값 유지

## 시나리오 생성 흐름

1. 운영자가 seed 시나리오를 선택한다.
2. 생성 프리셋 또는 수동 입력으로 variation 정보를 채운다.
3. `/api/v1/scenarios/{scenario_id}/generate`를 호출한다.
4. 생성된 시나리오는 `source_type=generated`, `parent_id`, `variation`을 가진다.
5. 필요 시 expansion set에 편입한다.

## expansion set 흐름

1. seed set을 선택한다.
2. `/api/v1/scenario-sets/{scenario_set_id}/expand`를 호출한다.
3. 생성된 시나리오를 target expansion set에 추가한다.
4. 이후 pipeline 실행 또는 수동 검토에 사용한다.

## CHEIRON 타깃 정책

기본 target 식별자는 아래 규칙을 따른다.

- `cheiron-dev`
- `cheiron-staging`
- `cheiron-prod`

표시용 `service_name`은 `CHEIRON`으로 통일한다.

관련 파일:

- [`app/db/seed_data.py`](C:/Users/20002652/Documents/test/app/db/seed_data.py)
- [`app/schemas/test_case.py`](C:/Users/20002652/Documents/test/app/schemas/test_case.py)
- [`app/ui/index.html`](C:/Users/20002652/Documents/test/app/ui/index.html)

## 운영 체크포인트

- 샘플 데이터가 정상 한글로 보이는지 확인
- target 기본값이 CHEIRON으로 보이는지 확인
- 프로젝트/시나리오/턴 생성 폼이 바로 제출 가능한 값으로 채워지는지 확인
- hero 영역 높이가 탭 이동 시 흔들리지 않는지 확인
- generated / expansion 흐름이 lineage 정보를 유지하는지 확인

## 다음 문서화 후보

- expansion 운영 가이드
- regression set 운영 가이드
- scenario generator preset 설명서
