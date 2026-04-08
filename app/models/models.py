"""
AetherFlow — SQLAlchemy ORM Models
Full data models for Tasks, CalendarEvents, and Notes.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum as SQLEnum, JSON
try:
    from pgvector.sqlalchemy import Vector
except ImportError:
    Vector = None
from app.models.database import Base
from app.models.enums import (
    TaskStatus,
    TaskPriority,
    EventStatus,
    NoteCategory,
    PomodoroStatus,
)


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    priority = Column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False)
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    deadline = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, onupdate=datetime.utcnow, nullable=True)

    def __repr__(self):
        return f"<Task(id={self.id}, title='{self.title}', status={self.status})>"

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value if self.priority else None,
            "status": self.status.value if self.status else None,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    start_time = Column(DateTime, nullable=False, index=True)
    end_time = Column(DateTime, nullable=False)
    location = Column(String(300), nullable=True)
    status = Column(SQLEnum(EventStatus), default=EventStatus.SCHEDULED, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<CalendarEvent(id={self.id}, title='{self.title}', start={self.start_time})>"

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "location": self.location,
            "status": self.status.value if self.status else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    content = Column(Text, nullable=False)
    category = Column(SQLEnum(NoteCategory), default=NoteCategory.GENERAL, nullable=False)
    tags = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Note(id={self.id}, title='{self.title}', category={self.category})>"

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "category": self.category.value if self.category else None,
            "tags": self.tags,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PomodoroSession(Base):
    __tablename__ = "pomodoro_sessions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, default="Focus Sprint")
    duration_minutes = Column(Integer, nullable=False, default=25)
    checklist = Column(JSON, nullable=False, default=list)
    status = Column(SQLEnum(PomodoroStatus), default=PomodoroStatus.ACTIVE, nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    ends_at = Column(DateTime, nullable=False, index=True)
    finished_at = Column(DateTime, nullable=True)
    completed_items = Column(Integer, nullable=False, default=0)
    rating_score = Column(Integer, nullable=True)
    rating_emoji = Column(String(16), nullable=True)
    rating_headline = Column(String(120), nullable=True)
    feedback_message = Column(Text, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "duration_minutes": self.duration_minutes,
            "checklist": self.checklist or [],
            "status": self.status.value if self.status else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ends_at": self.ends_at.isoformat() if self.ends_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "completed_items": self.completed_items,
            "rating_score": self.rating_score,
            "rating_emoji": self.rating_emoji,
            "rating_headline": self.rating_headline,
            "feedback_message": self.feedback_message,
        }


class UserMemory(Base):
    __tablename__ = "user_memory"

    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)
    # text-embedding-004 is 768 dimensions by default
    embedding = Column(Vector(768)) if Vector else Column(JSON) 
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "content": self.content,
            "created_at": self.created_at.isoformat()
        }
