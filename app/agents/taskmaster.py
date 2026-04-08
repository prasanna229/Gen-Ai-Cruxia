"""
AetherFlow — TaskMaster Agent
AI-powered task management sub-agent using Google Gemini.
Handles: create, list, update, complete, delete tasks + analytics.
"""

import json
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.utils.ai_client import generate_response

from app.config import get_settings
from app.mcp_servers.postgres_server import postgres_mcp
from app.utils.logger import get_logger
from app.utils.prompts import TASKMASTER_SYSTEM_PROMPT

log = get_logger(__name__, agent="TaskMaster")
settings = get_settings()


class TaskMasterAgent:
    """
    TaskMaster — The task management specialist.
    Uses Gemini for natural language understanding and MCP tools for execution.
    """

    def __init__(self):
        self.name = "TaskMaster"
        self.mcp = postgres_mcp
        self.ai_enabled = False
        self._initialize_model()
        log.info("📋 TaskMaster Agent initialized")

    def _initialize_model(self):
        """Check if OpenRouter API is configured."""
        if settings.OPENROUTER_API_KEY:
            self.ai_enabled = True
            log.info("🤖 OpenRouter AI enabled for TaskMaster")
        else:
            log.warning("⚠️ No OPENROUTER_API_KEY — TaskMaster running in rule-based mode")

    async def handle(self, db: AsyncSession, message: str, params: Optional[dict] = None, image_base64: str = None, image_mime: str = None) -> str:
        """
        Main entry point for TaskMaster.
        Routes to the appropriate action based on extracted params or message analysis.
        """
        log.info(f"📥 TaskMaster received: '{message}'")
        params = params or {}

        try:
            action = self._detect_action(message, params)
            log.info(f"🎯 Detected action: {action}")

            if action == "create":
                return await self._create_task(db, message, params)
            elif action == "list":
                return await self._list_tasks(db, params)
            elif action == "complete":
                return await self._complete_task(db, params)
            elif action == "update":
                return await self._update_task(db, params)
            elif action == "delete":
                return await self._delete_task(db, params, message)
            elif action == "summary":
                return await self._task_summary(db)
            else:
                return await self._smart_response(db, message, image_base64, image_mime)

        except Exception as e:
            log.error(f"❌ TaskMaster error: {e}")
            return f"❌ Sorry, something went wrong processing your task request: {str(e)}"

    def _detect_action(self, message: str, params: dict) -> str:
        """Detect the intended action from message + orchestrator params."""
        msg = message.lower()

        # Check orchestrator-extracted params first
        if params.get("action"):
            return params["action"]

        # Rule-based fallback
        if any(w in msg for w in ["create", "add", "new", "make"]):
            return "create"
        elif any(w in msg for w in ["list", "show", "view", "all", "my tasks", "what tasks"]):
            return "list"
        elif any(w in msg for w in ["complete", "done", "finish", "mark"]):
            return "complete"
        elif any(w in msg for w in ["update", "change", "edit", "modify"]):
            return "update"
        elif any(w in msg for w in ["delete", "remove", "drop"]):
            return "delete"
        elif any(w in msg for w in ["summary", "stats", "analytics", "how many", "overview"]):
            return "summary"

        return "smart"

    async def _create_task(self, db: AsyncSession, message: str, params: dict) -> str:
        """Create a new task."""
        title = params.get("title", "")
        if not title:
            # Try to extract title from message using AI
            title = await self._extract_title(message) or "Untitled Task"

        result = await self.mcp.tool_create_task(
            db=db,
            title=title,
            description=params.get("description"),
            priority=params.get("priority", "medium"),
            deadline=params.get("deadline"),
        )

        if result["success"]:
            task = result["task"]
            priority_emoji = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}.get(
                task["priority"], "⚪"
            )
            lines = [
                "✅ Task created.",
                f"Title: {task['title']}",
                f"Priority: {priority_emoji} {task['priority'].replace('_', ' ').title()}",
                f"Status: {task['status'].replace('_', ' ').title()}",
            ]
            if task.get("deadline"):
                lines.append(f"Deadline: {task['deadline']}")
            lines.append(f"Task ID: #{task['id']}")
            return (
                "\n".join(lines)
            )
        return f"❌ Failed to create task: {result.get('error', 'Unknown error')}"

    async def _list_tasks(self, db: AsyncSession, params: dict) -> str:
        """List tasks with optional filters."""
        result = await self.mcp.tool_get_tasks(
            db=db,
            status=params.get("status"),
            priority=params.get("priority"),
        )

        if not result["success"]:
            return f"❌ Failed to list tasks: {result.get('error')}"

        tasks = result["tasks"]
        if not tasks:
            return "📋 No tasks found. Your plate is clean! 🎉"

        priority_emoji = {"low": "🟢", "medium": "🟡", "high": "🟠", "critical": "🔴"}
        status_emoji = {"pending": "⏳", "in_progress": "🔄", "completed": "✅", "cancelled": "❌"}

        lines = [f"Your tasks ({result['total']} total)"]
        for index, t in enumerate(tasks, start=1):
            p_icon = priority_emoji.get(t["priority"], "⚪")
            s_icon = status_emoji.get(t["status"], "❓")
            lines.append(
                f"{index}. #{t['id']} {t['title']}\n"
                f"   Status: {s_icon} {t['status'].replace('_', ' ').title()}\n"
                f"   Priority: {p_icon} {t['priority'].replace('_', ' ').title()}"
            )

        return "\n".join(lines)

    async def _complete_task(self, db: AsyncSession, params: dict) -> str:
        """Mark a task as completed."""
        task_id = params.get("task_id")
        if not task_id:
            return "❓ Which task should I complete? Please provide a task ID (e.g., 'complete task #3')"

        result = await self.mcp.tool_complete_task(db, int(task_id))
        if result["success"]:
            return f"✅ Task #{task_id} marked as completed."
        return f"❌ Could not complete task: {result.get('error')}"

    async def _update_task(self, db: AsyncSession, params: dict) -> str:
        """Update a task."""
        task_id = params.get("task_id")
        if not task_id:
            return "❓ Which task should I update? Please provide a task ID."

        update_fields = {k: v for k, v in params.items() if k in ["title", "description", "priority", "status", "deadline"] and v}
        result = await self.mcp.tool_update_task(db, int(task_id), **update_fields)
        if result["success"]:
            task = result["task"]
            return (
                f"✏️ Task #{task_id} updated.\n"
                f"Title: {task['title']}\n"
                f"Priority: {task['priority'].replace('_', ' ').title()}\n"
                f"Status: {task['status'].replace('_', ' ').title()}"
            )
        return f"❌ Could not update task: {result.get('error')}"

    async def _delete_task(self, db: AsyncSession, params: dict, message: str) -> str:
        """Delete a task."""
        task_id = params.get("task_id")
        if not task_id:
            return "❓ Which task should I delete? Please provide a task ID."

        confirm = "confirm" in message.lower()
        result = await self.mcp.tool_delete_task(db, int(task_id), confirm=confirm)
        if result["success"]:
            return f"🗑️ Task #{task_id} deleted."
            
        import json
        if "HITL" in result.get('error', ''):
            return json.dumps({
                "status": "pending_approval",
                "action": "delete_task",
                "target_id": int(task_id),
                "message": f"⚠️ HITL Safety Triggered: Are you sure you want to delete Task #{task_id}? Send a confirmation to the /chat/confirm API."
            }, indent=2)
            
        return f"❌ {result.get('error')}"

    async def _task_summary(self, db: AsyncSession) -> str:
        """Get task analytics summary."""
        result = await self.mcp.tool_get_task_summary(db)
        if not result["success"]:
            return f"❌ Failed to get summary: {result.get('error')}"

        s = result["summary"]
        return (
            f"Task summary\n"
            f"Total tasks: {s['total']}\n"
            f"Pending: {s['pending']}\n"
            f"In progress: {s['in_progress']}\n"
            f"Completed: {s['completed']}\n"
            f"Cancelled: {s['cancelled']}\n"
            f"Critical: {s['critical']}\n"
            f"High priority: {s['high']}"
        )

    async def _smart_response(self, db: AsyncSession, message: str, image_base64: str = None, image_mime: str = None) -> str:
        """Use Gemini for smart responses when action is ambiguous."""
        if self.ai_enabled:
            try:
                # Get current task context
                result = await self.mcp.tool_get_task_summary(db)
                context = json.dumps(result.get("summary", {})) if result["success"] else "No data"

                prompt = (
                    f"User message: {message}\n"
                    f"Current task stats: {context}\n"
                    f"Respond helpfully about their tasks. If an image is attached, extract actionable tasks!"
                )
                text = await generate_response(
                    prompt=prompt,
                    system_prompt=TASKMASTER_SYSTEM_PROMPT,
                    image_base64=image_base64,
                    image_mime=image_mime
                )
                if text:
                    return text
            except Exception as e:
                log.error(f"Gemini error: {e}")

        return (
            "I can help with tasks.\n"
            "Try:\n"
            "• Add task [title] — create a new task\n"
            "• Show tasks — list all tasks\n"
            "• Complete task #ID — mark a task done\n"
            "• Task summary — get analytics"
        )

    async def _extract_title(self, message: str) -> str:
        """Use AI to extract a task title from a natural language message."""
        if self.ai_enabled:
            try:
                prompt = (
                    f"Extract a concise task title from this message. "
                    f"Return ONLY the title text, nothing else.\n"
                    f"Message: {message}"
                )
                text = await generate_response(
                    prompt=prompt,
                    system_prompt=TASKMASTER_SYSTEM_PROMPT
                )
                if text:
                    return text.strip().strip('"').strip("'")
            except Exception as e:
                log.error(f"Title extraction failed: {e}")

        # Fallback: strip action words
        lowered = message.lower()
        for word in ["add task", "create task", "new task", "make task", "add", "create", "new", "make"]:
            if word in lowered:
                start = lowered.find(word)
                cleaned = (message[:start] + message[start + len(word):]).strip(" :-")
                return cleaned or "New Task"
        return message[:100].strip()
