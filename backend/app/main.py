import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import engine
from app.core.error_handlers import register_error_handlers
from app.core.redis import get_redis
from app.modules.parcels.router import router as parcels_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="Mini Parcel & Status Tracker API",
    version="1.0.0",
    description="Create parcels and move them through a strict status workflow.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_error_handlers(app)
app.include_router(parcels_router, prefix="/api")


@app.get("/api/health", tags=["Health"], summary="Liveness + dependency check")
def health():
    """200 when the API and database work. Redis being down is reported but doesn't fail the check,
    because the API still works without the cache."""
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    try:
        redis_ok = bool(get_redis().ping())
    except Exception:
        redis_ok = False
    return {"status": "ok", "database": "ok", "redis": "ok" if redis_ok else "unavailable"}
