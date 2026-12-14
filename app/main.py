import asyncio
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app import alerts, models
from app.database import Base, SessionLocal, engine
from app.routers import admin, auth, game
from app.seed import seed

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("casezero")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


async def alert_loop():
    """Re-checks the metrics every 30 seconds in the background."""
    while True:
        await asyncio.sleep(30)
        try:
            with SessionLocal() as db:
                alerts.check_and_alert(db)
        except Exception:
            log.exception("alert check failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    task = asyncio.create_task(alert_loop())
    yield
    task.cancel()


app = FastAPI(
    title="CaseZero API",
    description="Backend for the CaseZero AI Mystery Game",
    version="2.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = int((time.perf_counter() - start) * 1000)
    if request.url.path.startswith("/api"):
        try:
            with SessionLocal() as db:
                db.add(
                    models.RequestLog(
                        path=request.url.path,
                        status_code=response.status_code,
                        duration_ms=duration_ms,
                    )
                )
                db.commit()
        except Exception:
            log.exception("could not write request log")
        if response.status_code >= 500:
            log.error("server error %s on %s", response.status_code, request.url.path)
    return response


@app.get("/health", tags=["Monitoring"])
def health():
    """Used by uptime checks: confirms the app is running and the database answers."""
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}
    except Exception:
        log.exception("database health check failed")
        return {"status": "degraded", "database": "unreachable"}


app.include_router(auth.router)
app.include_router(game.router)
app.include_router(admin.router)

# The frontend is served by the same server: open http://127.0.0.1:8000/
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
