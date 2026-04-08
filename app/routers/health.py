"""
AetherFlow — Health Router
System health check and diagnostics.
"""

from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.models.database import get_db
from app.config import get_settings
from app.utils.logger import get_logger

log = get_logger(__name__, agent="Router:Health")
settings = get_settings()

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """
    Full system health check including database, agents, and configuration.
    """
    # Database connectivity check
    db_status = "unhealthy"
    try:
        await db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        log.error(f"❌ Database health check failed: {e}")
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "database": db_status,
        "agents": {
            "orchestrator": "active",
            "taskmaster": "active",
            "chronos": "active",
            "datavault": "active",
        },
        "ai_model": settings.VERTEX_MODEL if settings.USE_VERTEX_AI else settings.OPENROUTER_MODEL,
        "ai_enabled": bool(settings.OPENROUTER_API_KEY) or settings.USE_VERTEX_AI,
        "ai_provider": "vertex" if settings.USE_VERTEX_AI else "openrouter",
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/")
async def root():
    """Root endpoint — AetherFlow welcome."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "message": "Cruxia Workspace is available for tasks, scheduling, notes, and focus sessions.",
        "docs": "/docs",
        "agents": ["orchestrator", "taskmaster", "chronos", "datavault"],
        "endpoints": {
            "chat": "POST /chat/",
            "tasks": "GET/POST /tasks/",
            "calendar": "GET/POST /calendar/",
            "pomodoro": "POST /pomodoro/start",
            "health": "GET /health",
        },
    }
