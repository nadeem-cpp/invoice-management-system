# Path: main.py
"""
Purpose:
    FastAPI application entrypoint for the Invoice Management System.

What it does:
    - Creates the FastAPI app and disables Swagger/OpenAPI when ENVIRONMENT=production.
    - Adds CORS and mounts the API routes under /api.
    - On startup creates the SQLite tables, and disposes the engine on shutdown.
    - Exposes /health.
    - Serves the React build (FRONTEND_DIST) for every other GET path.
    - With AUTO_BACKUP (desktop app), backs up invoices to Excel on startup and hourly.
"""
import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.config import APP_NAME, AUTO_BACKUP, BACKUP_DIR, ENVIRONMENT, FRONTEND_DIST
from app.db.db import close_db_conn, init_db
from app.logging_config import logger
from app.routers.api_routers import api_router


# /health returns this so the desktop launcher can tell its own server from another program.
HEALTH_APP_ID = "invoice-manager"
BACKUP_INTERVAL_SECONDS = 60 * 60


async def backup_loop() -> None:
    """Excel backup on startup, then every hour. Each run copies only changed invoices."""
    from app.crons.excel_backup import run_backup

    while True:
        try:
            report = await run_backup(BACKUP_DIR)
            if report.added or report.updated:
                logger.info(f"Backup: {report.added} added, {report.updated} updated in {BACKUP_DIR}")
            for error in report.errors:
                logger.warning(f"Backup: {error}")
        except Exception:
            logger.exception("Backup failed")
        await asyncio.sleep(BACKUP_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    backup_task = asyncio.create_task(backup_loop()) if AUTO_BACKUP else None
    yield
    if backup_task is not None:
        backup_task.cancel()
        with suppress(asyncio.CancelledError):
            await backup_task
    await close_db_conn()


_enable_docs = ENVIRONMENT.lower() != "production"

app = FastAPI(
    title=APP_NAME or "API",
    docs_url="/docs" if _enable_docs else None,
    redoc_url="/redoc" if _enable_docs else None,
    openapi_url="/openapi.json" if _enable_docs else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """422 in the same {message, success, data} shape as other errors.

    The rejected input is not echoed back: it may be huge (a logo) or not valid JSON (NaN).
    """
    errors = [
        {"field": ".".join(str(part) for part in e["loc"] if part != "body"), "message": e["msg"]}
        for e in exc.errors()
    ]
    first = errors[0] if errors else {"field": "", "message": "Invalid request"}
    message = f"{first['field']}: {first['message']}" if first["field"] else first["message"]
    return JSONResponse(status_code=422, content={"message": message, "success": 0, "data": None, "errors": errors})


app.include_router(api_router, prefix="/api")


@app.get("/health", include_in_schema=False)
async def health():
    return {"status": "ok", "message": "API is running", "app": HEALTH_APP_ID}


def frontend_file(relative_path: str) -> Path | None:
    root = FRONTEND_DIST.resolve()
    candidate = (root / relative_path).resolve()
    if not candidate.is_relative_to(root):
        return None
    if candidate.is_file():
        return candidate
    index = candidate / "index.html"
    if index.is_file():
        return index
    return None


@app.get("/{full_path:path}", include_in_schema=False)
async def frontend(full_path: str = ""):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not found")
    asset = frontend_file(full_path)
    if asset is not None:
        return FileResponse(asset)
    index = frontend_file("index.html")
    if index is None:
        raise HTTPException(
            status_code=404,
            detail="Frontend build not found. Run npm run build in frontend/",
        )
    return FileResponse(index)
