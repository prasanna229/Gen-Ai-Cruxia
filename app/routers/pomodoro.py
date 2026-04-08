"""
Pomodoro router for focus sprint sessions and checklist scoring.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import crud
from app.models.database import get_db
from app.models.enums import PomodoroStatus
from app.models.schemas import (
    PomodoroActionResponse,
    PomodoroFinishRequest,
    PomodoroProgressRequest,
    PomodoroSessionResponse,
    PomodoroStartRequest,
)
from app.utils.logger import get_logger
from app.utils.pomodoro import build_pomodoro_result, normalize_checklist
from app.utils.tts import synthesize_speech_mp3_base64

log = get_logger(__name__, agent="Router:Pomodoro")

router = APIRouter(prefix="/pomodoro", tags=["Pomodoro"])


def _serialize_pomodoro_session(session) -> PomodoroSessionResponse:
    now = datetime.utcnow()
    remaining_seconds = 0

    if session.status == PomodoroStatus.ACTIVE:
        remaining_seconds = max(0, int((session.ends_at - now).total_seconds()))

    result = None
    if session.status == PomodoroStatus.COMPLETED and session.rating_score is not None:
        result = {
            "completed_items": session.completed_items,
            "total_items": len(session.checklist or []),
            "rating_score": session.rating_score,
            "rating_emoji": session.rating_emoji,
            "rating_headline": session.rating_headline,
            "feedback_message": session.feedback_message,
        }

    return PomodoroSessionResponse(
        id=session.id,
        title=session.title,
        duration_minutes=session.duration_minutes,
        checklist=session.checklist or [],
        status=session.status,
        started_at=session.started_at,
        ends_at=session.ends_at,
        finished_at=session.finished_at,
        remaining_seconds=remaining_seconds,
        is_expired=session.status == PomodoroStatus.ACTIVE and remaining_seconds == 0,
        result=result,
    )


@router.post("/start", response_model=PomodoroActionResponse, status_code=201)
async def start_pomodoro(request: PomodoroStartRequest, db: AsyncSession = Depends(get_db)):
    """Start a new Pomodoro session with a short checklist."""
    checklist = normalize_checklist([item.model_dump() for item in request.checklist])
    session = await crud.create_pomodoro_session(
        db=db,
        title=request.title,
        duration_minutes=request.duration_minutes,
        checklist=checklist,
    )

    announcement = f"Your Pomodoro window has started for {request.duration_minutes} minutes."
    audio_base64 = synthesize_speech_mp3_base64(announcement)
    log.info(f"🍅 Started Pomodoro session #{session.id}")

    return PomodoroActionResponse(
        session=_serialize_pomodoro_session(session),
        announcement=announcement,
        audio_base64=audio_base64,
    )


@router.get("/active")
async def get_active_pomodoro(db: AsyncSession = Depends(get_db)):
    """Return the latest active Pomodoro session, if any."""
    session = await crud.get_active_pomodoro_session(db)
    return {"session": _serialize_pomodoro_session(session) if session else None}


@router.get("/{session_id}", response_model=PomodoroSessionResponse)
async def get_pomodoro_session(session_id: int, db: AsyncSession = Depends(get_db)):
    """Fetch a Pomodoro session by ID."""
    session = await crud.get_pomodoro_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Pomodoro session not found")
    return _serialize_pomodoro_session(session)


@router.put("/{session_id}/progress", response_model=PomodoroSessionResponse)
async def update_pomodoro_progress(
    session_id: int,
    request: PomodoroProgressRequest,
    db: AsyncSession = Depends(get_db),
):
    """Persist checklist progress for a Pomodoro session."""
    session = await crud.get_pomodoro_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Pomodoro session not found")
    if session.status != PomodoroStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Pomodoro session is already closed")

    checklist = normalize_checklist([item.model_dump() for item in request.checklist])
    updated = await crud.update_pomodoro_checklist(db, session_id, checklist)
    return _serialize_pomodoro_session(updated)


@router.post("/{session_id}/finish", response_model=PomodoroActionResponse)
async def finish_pomodoro(
    session_id: int,
    request: PomodoroFinishRequest,
    db: AsyncSession = Depends(get_db),
):
    """Finalize a Pomodoro session, compute rating, and return end-of-session audio."""
    session = await crud.get_pomodoro_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Pomodoro session not found")

    if session.status == PomodoroStatus.COMPLETED:
        return PomodoroActionResponse(
            session=_serialize_pomodoro_session(session),
            announcement="Your Pomodoro window is already closed.",
            audio_base64=None,
        )

    checklist = normalize_checklist([item.model_dump() for item in request.checklist])
    result = build_pomodoro_result(checklist)
    finished = await crud.finish_pomodoro_session(db, session_id, checklist, result)

    announcement = f"Your Pomodoro window has ended. {result['rating_headline']}."
    audio_base64 = synthesize_speech_mp3_base64(announcement)
    log.info(f"✅ Finished Pomodoro session #{session_id}")

    return PomodoroActionResponse(
        session=_serialize_pomodoro_session(finished),
        announcement=announcement,
        audio_base64=audio_base64,
    )
