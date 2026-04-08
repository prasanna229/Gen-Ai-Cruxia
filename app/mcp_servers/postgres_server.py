"""
AetherFlow — Postgres MCP Server
Model Context Protocol server that provides database tools to agents.
Exposes task CRUD, event CRUD, note CRUD as callable tools.
"""

from typing import Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import crud
from app.models.enums import TaskStatus, TaskPriority, EventStatus, NoteCategory
from app.utils.logger import get_logger

log = get_logger(__name__, agent="MCP:Postgres")


class PostgresMCPServer:
    """
    MCP-style server that wraps database operations as tool interfaces.
    Agents call these methods as their 'tools' for data persistence.
    """

    def __init__(self):
        self.name = "postgres_mcp"
        self.version = "2.0.0"
        log.info("📦 PostgresMCPServer initialized")

    # ── Tool Registry ─────────────────────────────────────────

    def list_tools(self) -> list[dict]:
        """Return available tools and their schemas (MCP-style)."""
        return [
            {
                "name": "create_task",
                "description": "Create a new task in the database",
                "parameters": {
                    "title": "string (required)",
                    "description": "string (optional)",
                    "priority": "low|medium|high|critical",
                    "deadline": "ISO datetime (optional)",
                },
            },
            {
                "name": "get_tasks",
                "description": "List tasks with optional filters",
                "parameters": {
                    "status": "pending|in_progress|completed|cancelled",
                    "priority": "low|medium|high|critical",
                },
            },
            {
                "name": "update_task",
                "description": "Update a task by ID",
                "parameters": {"task_id": "integer", "fields": "dict"},
            },
            {
                "name": "complete_task",
                "description": "Mark a task as completed",
                "parameters": {"task_id": "integer"},
            },
            {
                "name": "delete_task",
                "description": "Delete a task by ID",
                "parameters": {"task_id": "integer"},
            },
            {
                "name": "get_task_summary",
                "description": "Get task statistics and analytics",
                "parameters": {},
            },
            {
                "name": "create_event",
                "description": "Create a calendar event",
                "parameters": {
                    "title": "string",
                    "start_time": "ISO datetime",
                    "end_time": "ISO datetime",
                    "description": "string (optional)",
                    "location": "string (optional)",
                },
            },
            {
                "name": "get_events",
                "description": "List calendar events",
                "parameters": {
                    "start_after": "ISO datetime (optional)",
                    "start_before": "ISO datetime (optional)",
                },
            },
            {
                "name": "create_note",
                "description": "Save a note to the database",
                "parameters": {
                    "title": "string",
                    "content": "string",
                    "category": "general|meeting|idea|research|personal",
                    "tags": "list of strings (optional)",
                },
            },
            {
                "name": "search_notes",
                "description": "Search notes by content or category",
                "parameters": {
                    "search": "string (optional)",
                    "category": "string (optional)",
                },
            },
        ]

    # ── Task Tools ────────────────────────────────────────────

    async def tool_create_task(
        self,
        db: AsyncSession,
        title: str,
        description: Optional[str] = None,
        priority: str = "medium",
        deadline: Optional[str] = None,
    ) -> dict:
        """Tool: Create a new task."""
        log.info(f"🔧 tool_create_task: '{title}' [{priority}]")
        try:
            priority_enum = TaskPriority(priority.lower())
            deadline_dt = None
            if deadline:
                try:
                    deadline_dt = datetime.fromisoformat(deadline.replace("Z", "+00:00"))
                except ValueError:
                    log.warning(f"Invalid ISO format for deadline: {deadline}. Proceeding without deadline.")
            task = await crud.create_task(db, title, description, priority_enum, deadline_dt)
            return {"success": True, "task": task.to_dict()}
        except Exception as e:
            log.error(f"Failed to create task: {e}")
            return {"success": False, "error": str(e)}

    async def tool_get_tasks(
        self,
        db: AsyncSession,
        status: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> dict:
        """Tool: List tasks."""
        log.info(f"🔧 tool_get_tasks: status={status}, priority={priority}")
        try:
            status_enum = TaskStatus(status.lower()) if status else None
            priority_enum = TaskPriority(priority.lower()) if priority else None
            tasks = await crud.get_tasks(db, status=status_enum, priority=priority_enum)
            return {
                "success": True,
                "tasks": [t.to_dict() for t in tasks],
                "total": len(tasks),
            }
        except Exception as e:
            log.error(f"Failed to get tasks: {e}")
            return {"success": False, "error": str(e)}

    async def tool_update_task(self, db: AsyncSession, task_id: int, **kwargs) -> dict:
        """Tool: Update a task."""
        log.info(f"🔧 tool_update_task: id={task_id}")
        try:
            # Convert string enums if present
            if "status" in kwargs and kwargs["status"]:
                kwargs["status"] = TaskStatus(kwargs["status"].lower())
            if "priority" in kwargs and kwargs["priority"]:
                kwargs["priority"] = TaskPriority(kwargs["priority"].lower())
            if "deadline" in kwargs and isinstance(kwargs["deadline"], str):
                kwargs["deadline"] = datetime.fromisoformat(kwargs["deadline"])

            task = await crud.update_task(db, task_id, **kwargs)
            if task:
                return {"success": True, "task": task.to_dict()}
            return {"success": False, "error": "Task not found"}
        except Exception as e:
            log.error(f"Failed to update task: {e}")
            return {"success": False, "error": str(e)}

    async def tool_complete_task(self, db: AsyncSession, task_id: int) -> dict:
        """Tool: Complete a task."""
        log.info(f"🔧 tool_complete_task: id={task_id}")
        try:
            task = await crud.complete_task(db, task_id)
            if task:
                return {"success": True, "task": task.to_dict()}
            return {"success": False, "error": "Task not found"}
        except Exception as e:
            log.error(f"Failed to complete task: {e}")
            return {"success": False, "error": str(e)}

    async def tool_delete_task(self, db: AsyncSession, task_id: int, confirm: bool = False) -> dict:
        """Tool: Delete a task. Requires HITL confirm=True for safety."""
        log.info(f"🔧 tool_delete_task: id={task_id}, confirm={confirm}")
        if not confirm:
            return {
                "success": False, 
                "error": f"⚠️ HITL Safety Triggered: Are you sure you want to delete Task #{task_id}? Please append 'confirm' to your prompt to proceed."
            }
            
        try:
            success = await crud.delete_task(db, task_id)
            return {"success": success, "message": "Task deleted" if success else "Task not found"}
        except Exception as e:
            log.error(f"Failed to delete task: {e}")
            return {"success": False, "error": str(e)}

    async def tool_get_task_summary(self, db: AsyncSession) -> dict:
        """Tool: Get task analytics."""
        log.info("🔧 tool_get_task_summary")
        try:
            summary = await crud.get_task_summary(db)
            return {"success": True, "summary": summary}
        except Exception as e:
            log.error(f"Failed to get summary: {e}")
            return {"success": False, "error": str(e)}

    # ── Event Tools ───────────────────────────────────────────

    async def tool_create_event(
        self,
        db: AsyncSession,
        title: str,
        start_time: str,
        end_time: str,
        description: Optional[str] = None,
        location: Optional[str] = None,
    ) -> dict:
        """Tool: Create a calendar event."""
        log.info(f"🔧 tool_create_event: '{title}'")
        try:
            start_dt = datetime.fromisoformat(start_time)
            end_dt = datetime.fromisoformat(end_time)
            event = await crud.create_event(db, title, start_dt, end_dt, description, location)
            return {"success": True, "event": event.to_dict()}
        except Exception as e:
            log.error(f"Failed to create event: {e}")
            return {"success": False, "error": str(e)}

    async def tool_get_events(
        self,
        db: AsyncSession,
        start_after: Optional[str] = None,
        start_before: Optional[str] = None,
    ) -> dict:
        """Tool: List calendar events."""
        log.info("🔧 tool_get_events")
        try:
            after = datetime.fromisoformat(start_after) if start_after else None
            before = datetime.fromisoformat(start_before) if start_before else None
            events = await crud.get_events(db, start_after=after, start_before=before)
            return {
                "success": True,
                "events": [e.to_dict() for e in events],
                "total": len(events),
            }
        except Exception as e:
            log.error(f"Failed to get events: {e}")
            return {"success": False, "error": str(e)}

    async def tool_cancel_event(self, db: AsyncSession, event_id: int, confirm: bool = False) -> dict:
        """Tool: Cancel a calendar event. Requires HITL confirm=True for safety."""
        log.info(f"🔧 tool_cancel_event: id={event_id}, confirm={confirm}")
        if not confirm:
            return {
                "success": False, 
                "error": f"⚠️ HITL Safety Triggered: Are you sure you want to cancel Event #{event_id}? Please append 'confirm' to your prompt to proceed."
            }
            
        try:
            event = await crud.cancel_event(db, event_id)
            if event:
                return {"success": True, "event": event.to_dict()}
            return {"success": False, "error": "Event not found"}
        except Exception as e:
            log.error(f"Failed to cancel event: {e}")
            return {"success": False, "error": str(e)}

    # ── Note Tools ────────────────────────────────────────────

    async def tool_create_note(
        self,
        db: AsyncSession,
        title: str,
        content: str,
        category: str = "general",
        tags: Optional[list[str]] = None,
    ) -> dict:
        """Tool: Save a note."""
        log.info(f"🔧 tool_create_note: '{title}' [{category}]")
        try:
            cat_enum = NoteCategory(category.lower())
            note = await crud.create_note(db, title, content, cat_enum, tags)
            return {"success": True, "note": note.to_dict()}
        except Exception as e:
            log.error(f"Failed to create note: {e}")
            return {"success": False, "error": str(e)}

    async def tool_search_notes(
        self,
        db: AsyncSession,
        search: Optional[str] = None,
        category: Optional[str] = None,
    ) -> dict:
        """Tool: Search notes."""
        log.info(f"🔧 tool_search_notes: search='{search}', category={category}")
        try:
            cat_enum = NoteCategory(category.lower()) if category else None
            notes = await crud.get_notes(db, category=cat_enum, search=search)
            return {
                "success": True,
                "notes": [n.to_dict() for n in notes],
                "total": len(notes),
            }
        except Exception as e:
            log.error(f"Failed to search notes: {e}")
            return {"success": False, "error": str(e)}


# Singleton
postgres_mcp = PostgresMCPServer()