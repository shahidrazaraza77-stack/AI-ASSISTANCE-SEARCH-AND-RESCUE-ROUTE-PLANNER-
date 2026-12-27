"""FastAPI application entry point for the AI-Assisted Search & Rescue Route Planner."""

from contextlib import asynccontextmanager
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.disaster_data import router as disaster_data_router
from app.api.hazard_events import router as hazard_events_router
from app.api.india_data import router as india_data_router
from app.api.intelligence import router as intelligence_router
from app.api.resources import (
    hazards_router,
    missions_router,
    obstacles_router,
    teams_router,
    victims_router,
)
from app.api.road_network import router as road_network_router
from app.api.routes import router as routes_router
from app.config.settings import get_settings
from app.database.database import SessionLocal, check_db_connectivity, init_db
from app.services.disaster_sync_service import (
    ensure_default_data_sources,
    run_disaster_sync,
)

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("orbit_rescue")


def _scheduled_sync_job() -> None:
    db = SessionLocal()
    try:
        run_disaster_sync(
            db=db,
            latitude=settings.default_monitor_lat,
            longitude=settings.default_monitor_lng,
            job_name="scheduled_sync",
        )
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite database tables and optional background scheduler."""
    init_db()
    db = SessionLocal()
    try:
        ensure_default_data_sources(db)
    finally:
        db.close()

    scheduler = None
    if settings.enable_scheduler:
        scheduler = BackgroundScheduler()
        scheduler.add_job(
            _scheduled_sync_job,
            trigger="interval",
            minutes=max(1, settings.sync_interval_minutes),
            id="disaster_data_sync",
            replace_existing=True,
        )
        scheduler.start()

    try:
        yield
    finally:
        if scheduler is not None and scheduler.running:
            scheduler.shutdown(wait=False)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Decision-support and educational simulation API for risk-aware "
        "search-and-rescue route planning using A* and Dijkstra algorithms."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_router)
app.include_router(road_network_router)
app.include_router(india_data_router)
app.include_router(disaster_data_router)
app.include_router(hazard_events_router)
app.include_router(intelligence_router)
app.include_router(teams_router)
app.include_router(victims_router)
app.include_router(obstacles_router)
app.include_router(hazards_router)
app.include_router(missions_router)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Prevent leaking stack traces or internal paths in production."""
    logger.exception("Unhandled server exception: %s", exc)
    detail = "Internal server error." if settings.is_production else str(exc)
    return JSONResponse(status_code=500, content={"detail": detail})


@app.get("/", tags=["System"])
def read_root() -> dict[str, str]:
    """API welcome endpoint."""
    return {
        "message": f"Welcome to {settings.app_name} API",
        "version": settings.app_version,
        "docs": "/docs",
    }


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Health check endpoint verifying API and database connectivity."""
    db_ok, db_detail = check_db_connectivity()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
        "database_detail": "ok" if db_ok else ("unavailable" if settings.is_production else db_detail),
        "service": settings.app_name,
        "environment": settings.environment,
        "version": settings.app_version,
    }
