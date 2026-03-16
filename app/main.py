from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="한국어 건강/웰니스 LLM 테스트 자동화 MVP",
)

app.include_router(router)

ui_dir = Path(__file__).parent / "ui"
app.mount("/admin-assets", StaticFiles(directory=ui_dir), name="admin-assets")


@app.get("/")
def healthcheck() -> dict:
    return {"service": settings.app_name, "version": settings.app_version, "status": "ok"}


@app.get("/admin", include_in_schema=False)
def admin_page() -> FileResponse:
    return FileResponse(ui_dir / "index.html")
