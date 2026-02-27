"""FastAPI application entry point."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api import resources, search, agents, content

# ── Logging ───────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s │ %(levelname)-8s │ %(name)s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("mcqueen")


# ── Lifespan ──────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🏎️  McQueen Research Intelligence Hub starting up …")
    yield
    logger.info("🏎️  McQueen shutting down …")


# ── App ───────────────────────────────────────────────────────
app = FastAPI(
    title="McQueen — Research Intelligence Hub",
    description="AI-powered dashboard for tracking, summarizing, and categorizing AI/ML resources.",
    version="0.1.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────
app.include_router(resources.router, prefix="/api/resources", tags=["Resources"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(agents.router, prefix="/api/agents", tags=["Agents"])
app.include_router(content.router, prefix="/api/content", tags=["Content"])


# ── Health check ──────────────────────────────────────────────
@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "service": "mcqueen-api", "version": "0.1.0"}
