from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import audit, auth, dashboard, records, users

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="FinTrack API",
    description="Role-gated REST API for financial records, analytics, and audit logging. Open the **web app** at [/](/) (same origin as the API).",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"

app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(records.router, prefix=API_PREFIX)
app.include_router(dashboard.router, prefix=API_PREFIX)
app.include_router(audit.router, prefix=API_PREFIX)

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="frontend_static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def serve_fintrack_app() -> FileResponse:
    index = STATIC_DIR / "index.html"
    if not index.is_file():
        raise HTTPException(status_code=404, detail="Frontend not found. Ensure static/index.html exists.")
    return FileResponse(index)


@app.get("/dashboard")
def serve_fintrack_app_dashboard_alias() -> FileResponse:
    """Bookmark-friendly URL; same SPA as `/`."""
    return serve_fintrack_app()
