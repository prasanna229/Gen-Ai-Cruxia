"""
AetherFlow — Calendar MCP Server
MCP server providing calendar scheduling tools to the Chronos agent.
"""

from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import crud
from app.utils.logger import get_logger

log = get_logger(__name__, agent="MCP:Calendar")


class CalendarMCPServer:
    """
    MCP-style server for calendar operations.
    Provides scheduling, availability checking, and daily summaries.
    """

    def __init__(self):
        self.name = "calendar_mcp"
        self.version = "2.0.0"
        log.info("📅 CalendarMCPServer initialized")

    def list_tools(self) -> list[dict]:
        """Return available calendar tools."""
        return [
            {
                "name": "schedule_event",
                "description": "Schedule a new calendar event",
                "parameters": {
                    "title": "string",
                    "start_time": "ISO datetime",
                    "end_time": "ISO datetime",
                    "description": "string (optional)",
                    "location": "string (optional)",
                },
            },
            {
                "name": "get_upcoming_events",
                "description": "Get upcoming events within a time range",
                "parameters": {"hours_ahead": "integer (default: 24)"},
            },
            {
                "name": "get_daily_schedule",
                "description": "Get today's full schedule",
                "parameters": {},
            },
            {
                "name": "check_availability",
                "description": "Check if a time slot is available",
                "parameters": {
                    "start_time": "ISO datetime",
                    "end_time": "ISO datetime",
                },
            },
        ]

    async def tool_schedule_event(
        self,
        db: AsyncSession,
        title: str,
        start_time: str,
        end_time: str,
        description: Optional[str] = None,
        location: Optional[str] = None,
    ) -> dict:
        """Tool: Schedule a calendar event with conflict detection."""
        log.info(f"📅 schedule_event: '{title}'")
        try:
            try:
                start_dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
                end_dt = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
            except ValueError:
                log.warning(f"Invalid ISO format: {start_time}, {end_time}. Using defaults.")
                now = datetime.utcnow()
                start_dt = now + timedelta(hours=1)
                end_dt = start_dt + timedelta(hours=1)

            # Check for conflicts
            existing = await crud.get_events(db, start_after=start_dt, start_before=end_dt)
            conflicts = [e for e in existing if e.start_time < end_dt and e.end_time > start_dt]

            if conflicts:
                conflict_titles = [c.title for c in conflicts]
                log.warning(f"⚠️ Scheduling conflict with: {conflict_titles}")
                return {
                    "success": False,
                    "error": "scheduling_conflict",
                    "conflicts": [c.to_dict() for c in conflicts],
                    "message": f"Conflict with: {', '.join(conflict_titles)}",
                }

            event = await crud.create_event(db, title, start_dt, end_dt, description, location)
            return {"success": True, "event": event.to_dict()}
        except Exception as e:
            log.error(f"Failed to schedule event: {e}")
            return {"success": False, "error": str(e)}

    async def tool_get_upcoming_events(
        self,
        db: AsyncSession,
        hours_ahead: int = 24,
    ) -> dict:
        """Tool: Get upcoming events."""
        log.info(f"📅 get_upcoming_events: next {hours_ahead}h")
        try:
            now = datetime.utcnow()
            end = now + timedelta(hours=hours_ahead)
            events = await crud.get_events(db, start_after=now, start_before=end)
            return {
                "success": True,
                "events": [e.to_dict() for e in events],
                "total": len(events),
                "time_range": f"Next {hours_ahead} hours",
            }
        except Exception as e:
            log.error(f"Failed to get upcoming events: {e}")
            return {"success": False, "error": str(e)}

    async def tool_get_daily_schedule(self, db: AsyncSession) -> dict:
        """Tool: Get today's full schedule."""
        log.info("📅 get_daily_schedule")
        try:
            now = datetime.utcnow()
            start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = start_of_day + timedelta(days=1)
            events = await crud.get_events(db, start_after=start_of_day, start_before=end_of_day)
            return {
                "success": True,
                "date": start_of_day.strftime("%Y-%m-%d"),
                "events": [e.to_dict() for e in events],
                "total": len(events),
            }
        except Exception as e:
            log.error(f"Failed to get daily schedule: {e}")
            return {"success": False, "error": str(e)}

    async def tool_check_availability(
        self,
        db: AsyncSession,
        start_time: str,
        end_time: str,
    ) -> dict:
        """Tool: Check time slot availability."""
        log.info(f"📅 check_availability: {start_time} → {end_time}")
        try:
            try:
                start_dt = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
                end_dt = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
            except ValueError:
                now = datetime.utcnow()
                start_dt = now
                end_dt = now + timedelta(hours=1)
            existing = await crud.get_events(db, start_after=start_dt, start_before=end_dt)
            conflicts = [e for e in existing if e.start_time < end_dt and e.end_time > start_dt]
            is_available = len(conflicts) == 0
            return {
                "success": True,
                "available": is_available,
                "conflicts": [c.to_dict() for c in conflicts],
                "message": "Slot is free!" if is_available else f"{len(conflicts)} conflicting event(s)",
            }
        except Exception as e:
            log.error(f"Failed to check availability: {e}")
            return {"success": False, "error": str(e)}


# Singleton
calendar_mcp = CalendarMCPServer()
