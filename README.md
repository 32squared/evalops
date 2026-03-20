# LLM Test Automation MVP

한국어 건강/웰니스 서비스용 LLM 테스트 자동화 시스템의 MVP 초안이다.

## 실행

### 1. 가상환경 활성화

```bash
.venv\Scripts\activate
```

### 2. 의존성 설치

```bash
pip install -r requirements.txt
```

### 3. DB 설정

기본은 PostgreSQL을 기준으로 설계되어 있으며 `DATABASE_URL` 환경변수를 사용한다.

```powershell
$env:DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/wellness_llm_test"
```

개발 환경에서 PostgreSQL이 아직 없으면 SQLite fallback으로도 실행 가능하다.

```powershell
$env:DATABASE_URL="sqlite:///./wellness_llm_test.db"
```

### 4. 서버 실행

```bash
uvicorn app.main:app --reload
```

브라우저 UI:

```text
http://127.0.0.1:8000/admin
```

### 5. Alembic 마이그레이션

초기 테이블 생성 또는 스키마 변경 시 Alembic을 사용할 수 있다.

```bash
alembic upgrade head
```

새 마이그레이션 파일 생성:

```bash
alembic revision -m "add new table"
```

## 포함 내용
- FastAPI API 골격
- 테스트 케이스 스키마
- 테스트 실행 API
- Rule-based evaluator 예시
- LLM Judge 호출 모듈 예시
- 결과 저장 예시
- 한국어 샘플 테스트 케이스 10개
- PostgreSQL/SQLAlchemy 저장소 초안
- Alembic 마이그레이션 설정
- PromptVersion / ModelConfig CRUD API

## 설정 운영 정책

- `DELETE /prompt-versions/{id}`, `DELETE /model-configs/{id}` 는 hard delete가 아니라 `is_active=false` 로 처리되는 soft delete다.
- PromptVersion은 전체에서 활성 1개만 유지된다.
- ModelConfig는 `is_judge_model=false` 그룹에서 활성 1개, `is_judge_model=true` 그룹에서 활성 1개만 유지된다.
- 명시적 활성 전환은 `POST /prompt-versions/{id}/activate`, `POST /model-configs/{id}/activate` 로 수행한다.
## Integration Notes

- Run orchestration design: `docs/run-integration-design.md`
