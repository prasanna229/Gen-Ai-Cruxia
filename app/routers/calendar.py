"""
AetherFlow — Calendar Router
RESTful CRUD endpoints for calendar event management.
"""

from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db
from app.models.schemas import (
    EventCreate, EventUpdate, EventResponse,
    EventListResponse,
)
from app.models import crud
from app.utils.logger import get_logger

log = get_logger(__name__, agent="Router:Calendar")

router = APIRouter(prefix="/calendar", tags=["Calendar"])


@router.post("/", response_model=EventResponse, status_code=201)
async def create_event(event: EventCreate, db: AsyncSession = Depends(get_db)):
    """Create a new calendar event."""
    log.info(f"📅 Creating event: '{event.title}'")
    new_event = await crud.create_event(
        db=db,
        title=event.title,
        start_time=event.start_time,
        end_time=event.end_time,
        description=event.description,
        location=event.location,
    )
    return new_event


@router.get("/", response_model=EventListResponse)
async def list_events(
    start_after: Optional[datetime] = None,
    start_before: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
):
    """List events with optional date range filter."""
    events = await crud.get_events(
        db, start_after=start_after, start_before=start_before
    )
    return EventListResponse(events=events, total=len(events))


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(event_id: int, db: AsyncSession = Depends(get_db)):
    """Get an event by ID."""
    event = await crud.get_event_by_id(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int, event: EventUpdate, db: AsyncSession = Depends(get_db)
):
    """Update an event."""
    existing = await crud.get_event_by_id(db, event_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Event not found")

    updated = await crud.update_event(
        db=db,
        event_id=event_id,
        title=event.title,
        description=event.description,
        start_time=event.start_time,
        end_time=event.end_time,
        location=event.location,
        status=event.status,
    )
    return updated


@router.post("/{event_id}/cancel", response_model=EventResponse)
async def cancel_event(event_id: int, db: AsyncSession = Depends(get_db)):
    """Cancel an event."""
    event = await crud.cancel_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.delete("/{event_id}")
async def delete_event(event_id: int, db: AsyncSession = Depends(get_db)):
    """Delete an event."""
    success = await crud.delete_event(db, event_id)
    if not success:
        raise HTTPException(status_code=404, detail="Event not found")
    return {"message": f"Event #{event_id} deleted", "success": True}
