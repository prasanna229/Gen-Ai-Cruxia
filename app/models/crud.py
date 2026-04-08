"""
AetherFlow — CRUD Operations
Full async CRUD for Tasks, CalendarEvents, and Notes.
"""

from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from app.models.models import Task, CalendarEvent, Note, UserMemory, PomodoroSession
from app.models.enums import (
    TaskStatus,
    TaskPriority,
    EventStatus,
    NoteCategory,
    PomodoroStatus,
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TASK CRUD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_task(
    db: AsyncSession,
    title: str,
    description: Optional[str] = None,
    priority: TaskPriority = TaskPriority.MEDIUM,
    deadline: Optional[datetime] = None,
) -> Task:
    """Create a new task."""
    new_task = Task(
        title=title,
        description=description,
        priority=priority,
        deadline=deadline,
    )
    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)
    return new_task


async def get_tasks(
    db: AsyncSession,
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    limit: int = 50,
) -> list[Task]:
    """Get tasks with optional filters."""
    query = select(Task)
    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    query = query.order_by(Task.created_at.desc()).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_task_by_id(db: AsyncSession, task_id: int) -> Optional[Task]:
    """Get a single task by ID."""
    result = await db.execute(select(Task).where(Task.id == task_id))
    return result.scalar_one_or_none()


async def update_task(
    db: AsyncSession,
    task_id: int,
    **kwargs,
) -> Optional[Task]:
    """Update a task's fields."""
    # Filter out None values
    update_data = {k: v for k, v in kwargs.items() if v is not None}
    if not update_data:
        return await get_task_by_id(db, task_id)

    update_data["updated_at"] = datetime.utcnow()
    await db.execute(update(Task).where(Task.id == task_id).values(**update_data))
    await db.commit()
    return await get_task_by_id(db, task_id)


async def complete_task(db: AsyncSession, task_id: int) -> Optional[Task]:
    """Mark a task as completed."""
    return await update_task(db, task_id, status=TaskStatus.COMPLETED)


async def delete_task(db: AsyncSession, task_id: int) -> bool:
    """Delete a task by ID."""
    result = await db.execute(delete(Task).where(Task.id == task_id))
    await db.commit()
    return result.rowcount > 0


async def get_task_summary(db: AsyncSession) -> dict:
    """Get task statistics."""
    all_tasks = await get_tasks(db, limit=1000)
    summary = {
        "total": len(all_tasks),
        "pending": sum(1 for t in all_tasks if t.status == TaskStatus.PENDING),
        "in_progress": sum(1 for t in all_tasks if t.status == TaskStatus.IN_PROGRESS),
        "completed": sum(1 for t in all_tasks if t.status == TaskStatus.COMPLETED),
        "cancelled": sum(1 for t in all_tasks if t.status == TaskStatus.CANCELLED),
        "critical": sum(1 for t in all_tasks if t.priority == TaskPriority.CRITICAL),
        "high": sum(1 for t in all_tasks if t.priority == TaskPriority.HIGH),
    }
    return summary


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CALENDAR EVENT CRUD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_event(
    db: AsyncSession,
    title: str,
    start_time: datetime,
    end_time: datetime,
    description: Optional[str] = None,
    location: Optional[str] = None,
) -> CalendarEvent:
    """Create a new calendar event."""
    new_event = CalendarEvent(
        title=title,
        description=description,
        start_time=start_time,
        end_time=end_time,
        location=location,
    )
    db.add(new_event)
    await db.commit()
    await db.refresh(new_event)
    return new_event


async def get_events(
    db: AsyncSession,
    start_after: Optional[datetime] = None,
    start_before: Optional[datetime] = None,
    limit: int = 50,
) -> list[CalendarEvent]:
    """Get events with optional date range filter."""
    query = select(CalendarEvent).where(CalendarEvent.status == EventStatus.SCHEDULED)
    if start_after:
        query = query.where(CalendarEvent.start_time >= start_after)
    if start_before:
        query = query.where(CalendarEvent.start_time <= start_before)
    query = query.order_by(CalendarEvent.start_time.asc()).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_event_by_id(db: AsyncSession, event_id: int) -> Optional[CalendarEvent]:
    """Get a single event by ID."""
    result = await db.execute(select(CalendarEvent).where(CalendarEvent.id == event_id))
    return result.scalar_one_or_none()


async def update_event(
    db: AsyncSession,
    event_id: int,
    **kwargs,
) -> Optional[CalendarEvent]:
    """Update an event's fields."""
    update_data = {k: v for k, v in kwargs.items() if v is not None}
    if not update_data:
        return await get_event_by_id(db, event_id)

    await db.execute(update(CalendarEvent).where(CalendarEvent.id == event_id).values(**update_data))
    await db.commit()
    return await get_event_by_id(db, event_id)


async def cancel_event(db: AsyncSession, event_id: int) -> Optional[CalendarEvent]:
    """Cancel a calendar event."""
    return await update_event(db, event_id, status=EventStatus.CANCELLED)


async def delete_event(db: AsyncSession, event_id: int) -> bool:
    """Delete an event by ID."""
    result = await db.execute(delete(CalendarEvent).where(CalendarEvent.id == event_id))
    await db.commit()
    return result.rowcount > 0


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# NOTE CRUD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_note(
    db: AsyncSession,
    title: str,
    content: str,
    category: NoteCategory = NoteCategory.GENERAL,
    tags: Optional[list[str]] = None,
) -> Note:
    """Create a new note."""
    new_note = Note(
        title=title,
        content=content,
        category=category,
        tags=tags,
    )
    db.add(new_note)
    await db.commit()
    await db.refresh(new_note)
    return new_note


async def get_notes(
    db: AsyncSession,
    category: Optional[NoteCategory] = None,
    search: Optional[str] = None,
    limit: int = 50,
) -> list[Note]:
    """Get notes with optional filters."""
    query = select(Note)
    if category:
        query = query.where(Note.category == category)
    if search:
        query = query.where(Note.content.ilike(f"%{search}%"))
    query = query.order_by(Note.created_at.desc()).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_note_by_id(db: AsyncSession, note_id: int) -> Optional[Note]:
    """Get a single note by ID."""
    result = await db.execute(select(Note).where(Note.id == note_id))
    return result.scalar_one_or_none()


async def delete_note(db: AsyncSession, note_id: int) -> bool:
    """Delete a note by ID."""
    result = await db.execute(delete(Note).where(Note.id == note_id))
    await db.commit()
    return result.rowcount > 0


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POMODORO CRUD
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def create_pomodoro_session(
    db: AsyncSession,
    title: str,
    duration_minutes: int,
    checklist: list[dict],
) -> PomodoroSession:
    """Create and persist a new Pomodoro session."""
    started_at = datetime.utcnow()
    new_session = PomodoroSession(
        title=title,
        duration_minutes=duration_minutes,
        checklist=checklist,
        started_at=started_at,
        ends_at=started_at + timedelta(minutes=duration_minutes),
        status=PomodoroStatus.ACTIVE,
    )
    db.add(new_session)
    await db.commit()
    await db.refresh(new_session)
    return new_session


async def get_pomodoro_session(db: AsyncSession, session_id: int) -> Optional[PomodoroSession]:
    """Get a Pomodoro session by ID."""
    result = await db.execute(select(PomodoroSession).where(PomodoroSession.id == session_id))
    return result.scalar_one_or_none()


async def get_active_pomodoro_session(db: AsyncSession) -> Optional[PomodoroSession]:
    """Get the latest active Pomodoro session."""
    result = await db.execute(
        select(PomodoroSession)
        .where(PomodoroSession.status == PomodoroStatus.ACTIVE)
        .order_by(PomodoroSession.started_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def update_pomodoro_checklist(
    db: AsyncSession,
    session_id: int,
    checklist: list[dict],
) -> Optional[PomodoroSession]:
    """Update persisted checklist progress for an active Pomodoro session."""
    completed_items = sum(1 for item in checklist if item.get("done"))
    await db.execute(
        update(PomodoroSession)
        .where(PomodoroSession.id == session_id)
        .values(checklist=checklist, completed_items=completed_items)
    )
    await db.commit()
    return await get_pomodoro_session(db, session_id)


async def finish_pomodoro_session(
    db: AsyncSession,
    session_id: int,
    checklist: list[dict],
    result: dict,
) -> Optional[PomodoroSession]:
    """Finalize a Pomodoro session with its score payload."""
    await db.execute(
        update(PomodoroSession)
        .where(PomodoroSession.id == session_id)
        .values(
            checklist=checklist,
            status=PomodoroStatus.COMPLETED,
            finished_at=datetime.utcnow(),
            completed_items=result["completed_items"],
            rating_score=result["rating_score"],
            rating_emoji=result["rating_emoji"],
            rating_headline=result["rating_headline"],
            feedback_message=result["feedback_message"],
        )
    )
    await db.commit()
    return await get_pomodoro_session(db, session_id)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# USER MEMORY CRUD (Stateful Memory)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

async def add_user_memory(db: AsyncSession, content: str, embedding: list[float]) -> UserMemory:
    """Store a user interaction/memory with its embedding."""
    new_mem = UserMemory(content=content, embedding=embedding)
    db.add(new_mem)
    await db.commit()
    await db.refresh(new_mem)
    return new_mem

async def get_relevant_memories(db: AsyncSession, embedding: list[float], limit: int = 3) -> list[UserMemory]:
    """Retrieve the most relevant past memories using vector similarity."""
    if not embedding:
        return []
        
    try:
        # Use pgvector cosine distance if available
        # UserMemory.embedding.cosine_distance(embedding)
        query = select(UserMemory).order_by(UserMemory.embedding.cosine_distance(embedding)).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
    except Exception:
        # Fallback to simple keyword search or just latest if vector fails
        query = select(UserMemory).order_by(UserMemory.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return result.scalars().all()
