"""
AetherFlow — Pydantic Schemas
Request/response models for API validation.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.enums import (
    TaskStatus,
    TaskPriority,
    EventStatus,
    NoteCategory,
    AgentIntent,
    PomodoroStatus,
)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CHAT SCHEMAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="User message")
    session_id: Optional[str] = Field(None, description="Session ID for context continuity")


class AgentRouting(BaseModel):
    intent: AgentIntent
    confidence: float = Field(ge=0.0, le=1.0)
    sub_agent: str
    extracted_params: dict = {}
    reasoning: str = ""


class ChatResponse(BaseModel):
    response: str
    agent_used: str
    intent: str
    confidence: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ConfirmRequest(BaseModel):
    action: str = Field(..., description="Action to confirm (e.g. 'delete_task', 'cancel_event')")
    target_id: int = Field(..., description="The ID of the target to delete/cancel")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TASK SCHEMAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    priority: TaskPriority = TaskPriority.MEDIUM
    deadline: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    deadline: Optional[datetime] = None


class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    priority: TaskPriority
    status: TaskStatus
    deadline: Optional[datetime]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CALENDAR SCHEMAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class EventCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    start_time: datetime
    end_time: datetime
    location: Optional[str] = None


class EventUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    location: Optional[str] = None
    status: Optional[EventStatus] = None


class EventResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    start_time: datetime
    end_time: datetime
    location: Optional[str]
    status: EventStatus
    created_at: datetime

    class Config:
        from_attributes = True


class EventListResponse(BaseModel):
    events: list[EventResponse]
    total: int


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# NOTE SCHEMAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1)
    category: NoteCategory = NoteCategory.GENERAL
    tags: Optional[list[str]] = None


class NoteResponse(BaseModel):
    id: int
    title: str
    content: str
    category: NoteCategory
    tags: Optional[list[str]]
    created_at: datetime

    class Config:
        from_attributes = True


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POMODORO SCHEMAS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PomodoroChecklistItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    done: bool = False


class PomodoroStartRequest(BaseModel):
    title: str = Field(default="Focus Sprint", min_length=1, max_length=200)
    duration_minutes: int = Field(default=25, ge=1, le=90)
    checklist: list[PomodoroChecklistItem] = Field(..., min_length=1, max_length=5)


class PomodoroProgressRequest(BaseModel):
    checklist: list[PomodoroChecklistItem] = Field(..., min_length=1, max_length=5)


class PomodoroFinishRequest(BaseModel):
    checklist: list[PomodoroChecklistItem] = Field(..., min_length=1, max_length=5)


class PomodoroResult(BaseModel):
    completed_items: int
    total_items: int
    rating_score: int
    rating_emoji: str
    rating_headline: str
    feedback_message: str


class PomodoroSessionResponse(BaseModel):
    id: int
    title: str
    duration_minutes: int
    checklist: list[PomodoroChecklistItem]
    status: PomodoroStatus
    started_at: datetime
    ends_at: datetime
    finished_at: Optional[datetime] = None
    remaining_seconds: int
    is_expired: bool
    result: Optional[PomodoroResult] = None


class PomodoroActionResponse(BaseModel):
    session: PomodoroSessionResponse
    announcement: str
    audio_base64: Optional[str] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# HEALTH SCHEMA
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str
    agents: dict[str, str]
    database: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
