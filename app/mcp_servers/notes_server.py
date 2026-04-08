"""
AetherFlow — Notes MCP Server
MCP server providing note/knowledge management tools to the DataVault agent.
"""

from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import crud
from app.models.enums import NoteCategory
from app.utils.logger import get_logger

log = get_logger(__name__, agent="MCP:Notes")


class NotesMCPServer:
    """
    MCP-style server for note and knowledge management.
    Provides save, search, and organize tools.
    """

    def __init__(self):
        self.name = "notes_mcp"
        self.version = "2.0.0"
        log.info("📝 NotesMCPServer initialized")

    def list_tools(self) -> list[dict]:
        """Return available note tools."""
        return [
            {
                "name": "save_note",
                "description": "Save a new note",
                "parameters": {
                    "title": "string",
                    "content": "string",
                    "category": "general|meeting|idea|research|personal",
                    "tags": "list of strings (optional)",
                },
            },
            {
                "name": "search_notes",
                "description": "Search through saved notes",
                "parameters": {
                    "query": "string (optional)",
                    "category": "string (optional)",
                },
            },
            {
                "name": "get_note",
                "description": "Get a specific note by ID",
                "parameters": {"note_id": "integer"},
            },
            {
                "name": "delete_note",
                "description": "Delete a note by ID",
                "parameters": {"note_id": "integer"},
            },
            {
                "name": "list_categories",
                "description": "List all available note categories",
                "parameters": {},
            },
        ]

    async def tool_save_note(
        self,
        db: AsyncSession,
        title: str,
        content: str,
        category: str = "general",
        tags: Optional[list[str]] = None,
    ) -> dict:
        """Tool: Save a note to the database."""
        log.info(f"📝 save_note: '{title}' [{category}]")
        try:
            cat_enum = NoteCategory(category.lower())
            note = await crud.create_note(db, title, content, cat_enum, tags)
            return {"success": True, "note": note.to_dict()}
        except Exception as e:
            log.error(f"Failed to save note: {e}")
            return {"success": False, "error": str(e)}

    async def tool_search_notes(
        self,
        db: AsyncSession,
        query: Optional[str] = None,
        category: Optional[str] = None,
    ) -> dict:
        """Tool: Search notes."""
        log.info(f"📝 search_notes: query='{query}', category={category}")
        try:
            cat_enum = NoteCategory(category.lower()) if category else None
            notes = await crud.get_notes(db, category=cat_enum, search=query)
            return {
                "success": True,
                "notes": [n.to_dict() for n in notes],
                "total": len(notes),
            }
        except Exception as e:
            log.error(f"Failed to search notes: {e}")
            return {"success": False, "error": str(e)}

    async def tool_get_note(self, db: AsyncSession, note_id: int) -> dict:
        """Tool: Get a specific note."""
        log.info(f"📝 get_note: id={note_id}")
        try:
            note = await crud.get_note_by_id(db, note_id)
            if note:
                return {"success": True, "note": note.to_dict()}
            return {"success": False, "error": "Note not found"}
        except Exception as e:
            log.error(f"Failed to get note: {e}")
            return {"success": False, "error": str(e)}

    async def tool_delete_note(self, db: AsyncSession, note_id: int) -> dict:
        """Tool: Delete a note."""
        log.info(f"📝 delete_note: id={note_id}")
        try:
            success = await crud.delete_note(db, note_id)
            return {"success": success, "message": "Note deleted" if success else "Note not found"}
        except Exception as e:
            log.error(f"Failed to delete note: {e}")
            return {"success": False, "error": str(e)}

    async def tool_list_categories(self) -> dict:
        """Tool: List all note categories."""
        return {
            "success": True,
            "categories": [c.value for c in NoteCategory],
        }


# Singleton
notes_mcp = NotesMCPServer()
