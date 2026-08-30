from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routers import alerts, case_studies, creators, dashboard, niches, reports, trends, videos, watchlist
from app.config import get_settings
from app.database.init_db import init_db
from app.logging_config import configure_logging
from app.providers.base import ProviderError
from app.services.errors import InsufficientDataError

configure_logging()
logger = logging.getLogger("viral_niches.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    settings = get_settings()
    logger.info("Viral Niches Intelligence API starting up. provider=%s db=%s", settings.tiktok_provider, settings.database_url)
    yield


app = FastAPI(
    title="Viral Niches Intelligence API",
    description="TikTok viral-niche discovery and monetization intelligence engine.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # no cookie/session auth on this API — wildcard + credentials is both unsafe and a no-op
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(InsufficientDataError)
def insufficient_data_handler(request: Request, exc: InsufficientDataError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(ProviderError)
def provider_error_handler(request: Request, exc: ProviderError):
    logger.warning("Provider error on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=502, content={"detail": f"Data provider failed: {exc}"})


@app.get("/health", tags=["health"])
def health():
    settings = get_settings()
    return {"status": "ok", "provider": settings.tiktok_provider}


app.include_router(dashboard.router)
app.include_router(niches.router)
app.include_router(creators.router)
app.include_router(videos.router)
app.include_router(case_studies.router)
app.include_router(reports.router)
app.include_router(alerts.router)
app.include_router(watchlist.router)
app.include_router(trends.router)
