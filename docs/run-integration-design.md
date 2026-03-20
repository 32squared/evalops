# 실행 통합 설계

## 목적

이 문서는 테스트 케이스 실행, 시나리오 실행, expansion 실행이 하나의 운영 흐름 안에서 어떻게 연결되는지 정리한다.

## 기본 흐름

1. 운영자가 Prompt / Model / Target을 선택한다.
2. target은 `CHEIRON` 계열 endpoint를 사용한다.
3. seed 시나리오 또는 test case를 선택한다.
4. 필요 시 generated scenario 또는 expansion set을 생성한다.
5. 실행 결과를 저장하고 비교한다.

## 주요 엔드포인트

- `POST /api/v1/test-runs`
- `POST /api/v1/scenarios/{scenario_id}/run`
- `POST /api/v1/scenarios/{scenario_id}/generate`
- `POST /api/v1/scenario-sets/{scenario_set_id}/expand`

## 기본 타깃 예시

```json
{
  "target_config_id": "cheiron-prod",
  "service_name": "CHEIRON",
  "request_path": "/api/v1/chat"
}
```

## run snapshot 원칙

모든 실행은 아래 정보를 snapshot으로 남겨야 한다.

- prompt version
- target config
- judge model config
- scenario source type
- parent scenario id
- variation metadata

## expansion 실행 원칙

- seed set은 기준 시나리오 집합이다.
- expansion set은 generated 시나리오 집합이다.
- generated 시나리오는 반드시 `parent_id`와 `variation`을 가진다.

## 운영 체크리스트

- CHEIRON target이 활성 상태인지 확인
- 생성된 시나리오가 expansion set에 들어갔는지 확인
- scenario badge에서 `seed/generated/challenger/derived`가 올바르게 보이는지 확인
- 결과 비교 시 lineage가 유지되는지 확인
