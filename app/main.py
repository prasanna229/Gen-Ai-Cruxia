"""
AetherFlow — FastAPI Application Entry Point (v2.0)
Advanced Multi-Agent Productivity System.

Includes:
- CORS middleware
- Lifespan events (startup/shutdown)
- Modular router registration
- Request logging middleware
"""

import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.models.database import engine, Base
from app.models.models import (  # noqa: F401 — ensure models registered
    Task,
    CalendarEvent,
    Note,
    UserMemory,
    PomodoroSession,
)
from app.routers import chat, tasks, calendar, health, pomodoro
from app.utils.logger import get_logger

settings = get_settings()
log = get_logger(__name__, agent="Gateway")
AI_ENABLED = bool(settings.OPENROUTER_API_KEY) or settings.USE_VERTEX_AI
AI_MODEL = settings.VERTEX_MODEL if settings.USE_VERTEX_AI else settings.OPENROUTER_MODEL


# ── Lifespan Events ──────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    # ── Startup ──
    log.info("🚀 Cruxia Workspace starting up...")
    log.info(f"   Version: {settings.APP_VERSION}")
    log.info(f"   Environment: {settings.APP_ENV}")
    log.info(f"   AI Model: {AI_MODEL}")
    log.info(f"   AI Enabled: {AI_ENABLED}")

    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    log.info("✅ Database tables created/verified")

    log.info("✅ Cruxia Workspace is ready! 🧠")
    yield

    # ── Shutdown ──
    log.info("🛑 Cruxia Workspace shutting down...")
    await engine.dispose()
    log.info("✅ Database connections closed")


# ── Application Factory ──────────────────────────────────────

app = FastAPI(
    title="Cruxia Workspace",
    description=(
        "A workspace for planning, scheduling, note capture, and focused work sessions.\n\n"
        "The system accepts natural language requests, routes them to the right workflow, "
        "and supports a dedicated Pomodoro Window for focused execution.\n\n"
        "**Workspace Areas:**\n"
        "- 🧠 **Command** — Understands requests and routes actions\n"
        "- 📋 **Tasks** — Create, update, and review work items\n"
        "- ⏰ **Calendar** — Schedule and review events\n"
        "- 🗄️ **Notes** — Save and search information\n"
        "- 🍅 **Pomodoro Window** — Run timed focus sessions with checklist scoring"
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ── Middleware ────────────────────────────────────────────────

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests with timing."""
    start_time = time.time()
    response = await call_next(request)
    duration = round((time.time() - start_time) * 1000, 2)
    log.info(
        f"{'🟢' if response.status_code < 400 else '🔴'} "
        f"{request.method} {request.url.path} → {response.status_code} ({duration}ms)"
    )
    return response


# ── Register Routers ─────────────────────────────────────────

app.include_router(health.router)
app.include_router(chat.router)
app.include_router(tasks.router)
app.include_router(calendar.router)
app.include_router(pomodoro.router)
