"""
AetherFlow — DataVault Agent (v2.0)
AI-powered data & knowledge management sub-agent using Google Gemini.
Handles: notes, data search, analytics, database queries.
"""

import json
import re
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.utils.ai_client import generate_response

from app.config import get_settings
from app.mcp_servers.postgres_server import postgres_mcp
from app.mcp_servers.notes_server import notes_mcp
from app.utils.logger import get_logger
from app.utils.prompts import DATAVAULT_SYSTEM_PROMPT

log = get_logger(__name__, agent="DataVault")
settings = get_settings()


class DataVaultAgent:
    """
    DataVault — The data and knowledge specialist.
    Manages notes, provides analytics, and handles data queries.
    """

    def __init__(self):
        self.name = "DataVault"
        self.postgres_mcp = postgres_mcp
        self.notes_mcp = notes_mcp
        self.ai_enabled = False
        self._initialize_model()
        log.info("🗄️ DataVault Agent initialized")

    def _initialize_model(self):
        """Check if OpenRouter API is configured."""
        if settings.OPENROUTER_API_KEY:
            self.ai_enabled = True
            log.info("🤖 OpenRouter AI enabled for DataVault")
        else:
            log.warning("⚠️ No OPENROUTER_API_KEY — DataVault running in rule-based mode")

    async def handle(self, db: AsyncSession, message: str, params: Optional[dict] = None, image_base64: str = None, image_mime: str = None) -> str:
        """
        Main entry point for DataVault.
        Routes to appropriate data action.
        """
        log.info(f"📥 DataVault received: '{message}'")
        params = params or {}

        try:
            action = self._detect_action(message, params)
            log.info(f"🎯 Detected action: {action}")

            if action == "save_note":
                return await self._save_note(db, message, params)
            elif action == "search":
                return await self._search_notes(db, message, params)
            elif action == "list_notes":
                return await self._list_notes(db, params)
            elif action == "delete_note":
                return await self._delete_note(db, params)
            elif action == "analytics":
                return await self._analytics(db, message)
            else:
                return await self._smart_response(db, message, image_base64, image_mime)

        except Exception as e:
            log.error(f"❌ DataVault error: {e}")
            return f"❌ Sorry, something went wrong with your data request: {str(e)}"

    def _detect_action(self, message: str, params: dict) -> str:
        """Detect the intended action."""
        msg = message.lower()

        if params.get("action"):
            return params["action"]

        if any(w in msg for w in ["save note", "create note", "write note", "add note", "jot down", "remember"]):
            return "save_note"
        elif any(w in msg for w in ["search", "find", "look up", "look for", "where is"]):
            return "search"
        elif any(w in msg for w in ["list notes", "show notes", "my notes", "all notes", "view notes"]):
            return "list_notes"
        elif any(w in msg for w in ["delete note", "remove note"]):
            return "delete_note"
        elif any(w in msg for w in ["analytics", "summary", "stats", "overview", "dashboard", "report"]):
            return "analytics"

        return "smart"

    async def _save_note(self, db: AsyncSession, message: str, params: dict) -> str:
        """Save a new note."""
        title = params.get("title", "")
        content = params.get("note_content", "") or params.get("content", "")
        category = params.get("category", "general")
        tags = params.get("tags")
        extracted_content = self._extract_note_body(message)

        if not title:
            title = await self._extract_note_title(message) or "Quick Note"
        if not content:
            content = extracted_content or message

        result = await self.notes_mcp.tool_save_note(
            db=db,
            title=title,
            content=content,
            category=category,
            tags=tags,
        )

        if result["success"]:
            note = result["note"]
            lines = [
                "Note saved.",
                f"Title: {note['title']}",
                f"Category: {note['category']}",
            ]
            if note.get("tags"):
                lines.append(f"Tags: {', '.join(note['tags'])}")
            lines.append(f"Note ID: {note['id']}")
            return "\n".join(lines)
        return f"❌ Failed to save note: {result.get('error')}"

    async def _search_notes(self, db: AsyncSession, message: str, params: dict) -> str:
        """Search through notes."""
        query = params.get("search_term", "") or params.get("query", "") or self._extract_search_query(message)
        category = params.get("category")

        result = await self.notes_mcp.tool_search_notes(
            db=db,
            query=query or None,
            category=category,
        )

        if not result["success"]:
            return f"❌ Search failed: {result.get('error')}"

        notes = result["notes"]
        if not notes:
            return f"🔍 No notes found for '{query}'. Try different search terms."

        lines = [f"Search results ({result['total']} found)"]
        for index, n in enumerate(notes, start=1):
            preview = n["content"][:80] + "..." if len(n["content"]) > 80 else n["content"]
            lines.append(
                f"{index}. {n['title']} [{n['category']}]\n"
                f"   {preview}"
            )

        return "\n".join(lines)

    async def _list_notes(self, db: AsyncSession, params: dict) -> str:
        """List all notes."""
        category = params.get("category")
        result = await self.notes_mcp.tool_search_notes(db=db, category=category)

        if not result["success"]:
            return f"❌ Failed to list notes: {result.get('error')}"

        notes = result["notes"]
        if not notes:
            return "📝 No notes found. Start saving some notes!"

        lines = [f"Your notes ({result['total']} total)"]
        for index, n in enumerate(notes, start=1):
            lines.append(f"{index}. {n['title']} [{n['category']}]")

        return "\n".join(lines)

    async def _delete_note(self, db: AsyncSession, params: dict) -> str:
        """Delete a note."""
        note_id = params.get("note_id")
        if not note_id:
            return "❓ Which note should I delete? Please provide a note ID."

        result = await self.notes_mcp.tool_delete_note(db, int(note_id))
        if result["success"]:
            return f"🗑️ Note #{note_id} deleted."
        return f"❌ Could not delete note: {result.get('error')}"

    async def _analytics(self, db: AsyncSession, message: str) -> str:
        """Provide a combined data analytics report."""
        task_summary = await self.postgres_mcp.tool_get_task_summary(db)
        notes_result = await self.notes_mcp.tool_search_notes(db)
        events_result = await self.postgres_mcp.tool_get_events(db)

        ts = task_summary.get("summary", {}) if task_summary["success"] else {}
        note_count = notes_result.get("total", 0) if notes_result["success"] else 0
        event_count = events_result.get("total", 0) if events_result["success"] else 0

        return (
            f"Workspace summary\n"
            f"Tasks: total {ts.get('total', 0)}, pending {ts.get('pending', 0)}, "
            f"in progress {ts.get('in_progress', 0)}, done {ts.get('completed', 0)}\n"
            f"Priority focus: critical {ts.get('critical', 0)}, high {ts.get('high', 0)}\n"
            f"Events scheduled: {event_count}\n"
            f"Notes saved: {note_count}\n"
            f"Use a specific task, event, or note command for more detail."
        )

    async def _smart_response(self, db: AsyncSession, message: str, image_base64: str = None, image_mime: str = None) -> str:
        """Use Gemini for smart responses when action is ambiguous."""
        if self.ai_enabled:
            try:
                result = await self.notes_mcp.tool_search_notes(db=db)
                context = f"Total notes: {result.get('total', 0)}" if result["success"] else "No data"

                prompt = (
                    f"User message: {message}\n"
                    f"Current data stats: {context}\n"
                    f"Respond helpfully about their data. If they assigned you an image, DO NOT mention you cannot see images. Actually analyze it and present structured notes here!"
                )
                text = await generate_response(
                    prompt=prompt,
                    system_prompt=DATAVAULT_SYSTEM_PROMPT,
                    image_base64=image_base64,
                    image_mime=image_mime,
                    search_grounding=settings.USE_VERTEX_AI
                )
                if text:
                    return text
            except Exception as e:
                log.error(f"Gemini error: {e}")

        return (
            "I can help manage notes and workspace data.\n"
            "Try:\n"
            "• Save note [content] — save a new note\n"
            "• Search notes [query] — find notes\n"
            "• Show notes — list all notes\n"
            "• Analytics — show the workspace summary"
        )

    async def _extract_note_title(self, message: str) -> str:
        """Extract note title from natural language."""
        cleaned = self._extract_note_body(message)
        if cleaned:
            return cleaned[:60].strip()

        if self.ai_enabled:
            try:
                prompt = (
                    f"Extract a concise note title from this message. "
                    f"Return ONLY the title, nothing else.\n"
                    f"Message: {message}"
                )
                text = await generate_response(
                    prompt=prompt,
                    system_prompt=DATAVAULT_SYSTEM_PROMPT
                )
                if text:
                    return text.strip().strip('"').strip("'")
            except Exception:
                pass

        return self._sanitize_message(message)[:60].strip()

    def _extract_search_query(self, message: str) -> str:
        """Extract a plain search query from a note-search request."""
        lowered = message.lower()
        prefixes = [
            "search notes for",
            "search notes",
            "search note",
            "find notes for",
            "find notes",
            "find note",
            "look up notes for",
            "look up notes",
            "look up note",
        ]

        for prefix in prefixes:
            if prefix in lowered:
                start = lowered.find(prefix)
                return (message[:start] + message[start + len(prefix):]).strip(" :-")

        return ""

    def _sanitize_message(self, message: str) -> str:
        """Remove appended context blocks before note parsing."""
        return message.split("\n\n[PERSISTENT MEMORY]:", 1)[0].strip()

    def _extract_note_body(self, message: str) -> str:
        """Strip note-command prefixes so title/content come from the actual note."""
        cleaned = self._sanitize_message(message).strip()
        patterns = [
            r"^\s*save(?:\s+a)? note(?:\s+that)?\b",
            r"^\s*create(?:\s+a)? note(?:\s+that)?\b",
            r"^\s*write(?:\s+a)? note(?:\s+that)?\b",
            r"^\s*add(?:\s+a)? note(?:\s+that)?\b",
            r"^\s*jot down\b",
            r"^\s*remember(?:\s+that)?\b",
        ]
        for pattern in patterns:
            cleaned = re.sub(pattern, "", cleaned, count=1, flags=re.IGNORECASE).strip(" :-,")
        return " ".join(cleaned.split())
