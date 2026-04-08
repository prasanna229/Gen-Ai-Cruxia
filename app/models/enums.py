"""
AetherFlow — Enums
Status enums, priorities, and intent types for the multi-agent system.
"""

from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentIntent(str, Enum):
    TASK = "task"
    CALENDAR = "calendar"
    DATA = "data"
    GENERAL = "general"


class AgentName(str, Enum):
    ORCHESTRATOR = "orchestrator"
    TASKMASTER = "taskmaster"
    CHRONOS = "chronos"
    DATAVAULT = "datavault"


class EventStatus(str, Enum):
    SCHEDULED = "scheduled"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class NoteCategory(str, Enum):
    GENERAL = "general"
    MEETING = "meeting"
    IDEA = "idea"
    RESEARCH = "research"
    PERSONAL = "personal"


class PomodoroStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
