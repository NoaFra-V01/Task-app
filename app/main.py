from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.auth.routers import router as auth_router
from app.database import Base, engine
from app.routers.tasks import router as tasks_router

STATIC_DIR = Path(__file__).parent / "static"

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Task Management API",
    description="API CRUD de gestion de tâches avec authentification JWT",
    version="2.0.0",
)

app.include_router(auth_router)
app.include_router(tasks_router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def serve_ui() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
