"""
AetherFlow — Tasks Router
RESTful CRUD endpoints for direct task management.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db
from app.models.schemas import (
    TaskCreate, TaskUpdate, TaskResponse,
    TaskListResponse,
)
from app.models.enums import TaskStatus, TaskPriority
from app.models import crud
from app.utils.logger import get_logger

log = get_logger(__name__, agent="Router:Tasks")

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post("/", response_model=TaskResponse, status_code=201)
async def create_task(task: TaskCreate, db: AsyncSession = Depends(get_db)):
    """Create a new task."""
    log.info(f"📋 Creating task: '{task.title}'")
    new_task = await crud.create_task(
        db=db,
        title=task.title,
        description=task.description,
        priority=task.priority,
        deadline=task.deadline,
    )
    return new_task


@router.get("/", response_model=TaskListResponse)
async def list_tasks(
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    db: AsyncSession = Depends(get_db),
):
    """List tasks with optional filters."""
    tasks = await crud.get_tasks(db, status=status, priority=priority)
    return TaskListResponse(tasks=tasks, total=len(tasks))


@router.get("/summary")
async def task_summary(db: AsyncSession = Depends(get_db)):
    """Get task analytics summary."""
    summary = await crud.get_task_summary(db)
    return {"summary": summary}


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Get a task by ID."""
    task = await crud.get_task_by_id(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task: TaskUpdate, db: AsyncSession = Depends(get_db)):
    """Update a task."""
    existing = await crud.get_task_by_id(db, task_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Task not found")

    updated = await crud.update_task(
        db=db,
        task_id=task_id,
        title=task.title,
        description=task.description,
        priority=task.priority,
        status=task.status,
        deadline=task.deadline,
    )
    return updated


@router.post("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Mark a task as completed."""
    task = await crud.complete_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.delete("/{task_id}")
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a task."""
    success = await crud.delete_task(db, task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": f"Task #{task_id} deleted", "success": True}
