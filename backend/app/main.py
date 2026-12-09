"""
CompareBuy — FastAPI Backend Entry Point
"""
import asyncio
import logging
import os
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app.services import price_snapshot, scrape_worker
from app.core.db import is_db_connected, is_fallback_allowed
from app.routers import catalog, scoring, compare, prices, external_reviews
from app.security import RenderSchemeMiddleware

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup/shutdown events."""
    prices.price_cache.open()
    print("🚀 CompareBuy API starting up...")
    try:
        yield
    finally:
        print("👋 CompareBuy API shutting down...")
        await price_snapshot.aclose()
        await prices.price_cache.aclose()
        await asyncio.to_thread(scrape_worker.shutdown_default_supervisor_executor)


app = FastAPI(
    title="CompareBuy API",
    description="Platform Cerdas Perbandingan & Rekomendasi Perangkat Teknologi",
    version="1.0.0",
    lifespan=lifespan,
)

# ──────────────────────────────────────────────
# CORS — Allow frontend origins
# ──────────────────────────────────────────────
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]
# Optional anchored regex for this project's Vercel Preview deployments only.
# Unset/empty or invalid means no regex (exact ALLOWED_ORIGINS matching only).
ALLOWED_ORIGIN_REGEX = os.getenv("ALLOWED_ORIGIN_REGEX", "").strip() or None
if ALLOWED_ORIGIN_REGEX is not None:
    try:
        re.compile(ALLOWED_ORIGIN_REGEX)
    except re.error as exc:
        logger.warning(
            "Ignoring invalid ALLOWED_ORIGIN_REGEX %r: %s", ALLOWED_ORIGIN_REGEX, exc
        )
        ALLOWED_ORIGIN_REGEX = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS + [
        "http://localhost:3000",
        "http://localhost:3001",
    ],
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RenderSchemeMiddleware)

# ──────────────────────────────────────────────
# Register Routers
# ──────────────────────────────────────────────
app.include_router(catalog.router)
app.include_router(scoring.router)
app.include_router(compare.router)
app.include_router(prices.router)
app.include_router(external_reviews.router)


# ──────────────────────────────────────────────
# Health Check
# ──────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "service": "CompareBuy API",
        "version": "1.0.0",
        "status": "healthy",
        "docs": "/docs",
    }


def _price_providers_status() -> dict:
    """Non-secret provider flags so operators can check configuration without exposing any key."""
    from app.services import price_providers, price_snapshot

    return {
        "serpapi_configured": price_providers.get_serpapi_key() is not None,
        "brand_jsonld": True,
        "legacy_html_scraper": price_snapshot.legacy_scraper_enabled(),
        "snapshot_ttl_hours": price_snapshot.get_snapshot_ttl_hours(),
    }


@app.get("/health")
def health_check(response: Response):
    """Health readiness check verifying database connectivity."""
    db_ok = is_db_connected()
    if db_ok:
        return {"status": "ok", "database": "connected", "price_providers": _price_providers_status()}

    if not is_fallback_allowed():
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unavailable", "database": "disconnected"}

    return {"status": "degraded", "database": "disconnected", "fallback": "enabled", "price_providers": _price_providers_status()}
