"""
AetherFlow — Chronos Agent
AI-powered calendar & scheduling sub-agent using Google Gemini.
Handles: scheduling, availability, daily schedule, event management.
"""

import json
import re
from typing import Optional
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from app.utils.ai_client import generate_response

from app.config import get_settings
from app.mcp_servers.calendar_server import calendar_mcp
from app.mcp_servers.postgres_server import postgres_mcp
from app.utils.logger import get_logger
from app.utils.prompts import CHRONOS_SYSTEM_PROMPT

log = get_logger(__name__, agent="Chronos")
settings = get_settings()


class ChronosAgent:
    """
    Chronos — The time and calendar specialist.
    Uses Gemini for natural language understanding and MCP tools for execution.
    """

    def __init__(self):
        self.name = "Chronos"
        self.calendar_mcp = calendar_mcp
        self.postgres_mcp = postgres_mcp
        self.ai_enabled = False
        self._initialize_model()
        log.info("⏰ Chronos Agent initialized")

    def _initialize_model(self):
        """Check if OpenRouter API is configured."""
        if settings.OPENROUTER_API_KEY:
            self.ai_enabled = True
            log.info("🤖 OpenRouter AI enabled for Chronos")
        else:
            log.warning("⚠️ No OPENROUTER_API_KEY — Chronos running in rule-based mode")

    async def handle(self, db: AsyncSession, message: str, params: Optional[dict] = None, image_base64: str = None, image_mime: str = None) -> str:
        """
        Main entry point for Chronos.
        Routes to appropriate calendar action.
        """
        log.info(f"📥 Chronos received: '{message}'")
        params = params or {}

        try:
            action = self._detect_action(message, params)
            log.info(f"🎯 Detected action: {action}")

            if action == "schedule":
                return await self._schedule_event(db, message, params)
            elif action == "list":
                return await self._list_events(db, params)
            elif action == "today":
                return await self._daily_schedule(db)
            elif action == "availability":
                return await self._check_availability(db, params)
            elif action == "cancel":
                return await self._cancel_event(db, params, message)
            else:
                return await self._smart_response(db, message, image_base64, image_mime)

        except Exception as e:
            log.error(f"❌ Chronos error: {e}")
            return f"❌ Sorry, something went wrong with your calendar request: {str(e)}"

    def _detect_action(self, message: str, params: dict) -> str:
        """Detect the intended action."""
        msg = self._sanitize_message(message).lower()

        if params.get("action"):
            return params["action"]

        if any(w in msg for w in ["today", "today's", "daily", "my day"]):
            return "today"
        elif self._is_list_request(msg):
            return "list"
        elif any(w in msg for w in ["available", "free", "open slot", "availability"]):
            return "availability"
        elif any(w in msg for w in ["cancel", "remove event", "delete event"]):
            return "cancel"
        elif self._is_schedule_request(msg):
            return "schedule"

        return "smart"

    async def _schedule_event(self, db: AsyncSession, message: str, params: dict) -> str:
        """Schedule a new calendar event."""
        title = params.get("title", "")
        start_time = params.get("start_time", "")
        end_time = params.get("end_time", "")
        time_info = None

        # If no times provided, try AI extraction or use defaults
        if not start_time:
            time_info = await self._extract_time(message)
            if time_info:
                start_time = time_info.get("start_time", "")
                end_time = time_info.get("end_time", "")
            else:
                time_info = self._extract_time_rule_based(message)
                if time_info:
                    start_time = time_info.get("start_time", "")
                    end_time = time_info.get("end_time", "")

        if not title:
            title = (time_info or {}).get("title_hint") or await self._extract_event_title(message) or "New Event"

        # Fallback: schedule 1 hour from now
        if not start_time:
            now = datetime.utcnow()
            start_dt = now + timedelta(hours=1)
            end_dt = start_dt + timedelta(hours=1)
            start_time = start_dt.isoformat()
            end_time = end_dt.isoformat()

        result = await self.calendar_mcp.tool_schedule_event(
            db=db,
            title=title,
            start_time=start_time,
            end_time=end_time,
            description=params.get("description"),
            location=params.get("location"),
        )

        if result["success"]:
            event = result["event"]
            lines = [
                "Calendar event scheduled.",
                f"Title: {event['title']}",
                f"When: {self._format_time_range(event['start_time'], event['end_time'])}",
            ]
            if event.get("location"):
                lines.append(f"Location: {event['location']}")
            lines.append(f"Event ID: {event['id']}")
            return "\n".join(lines)
        elif result.get("error") == "scheduling_conflict":
            conflicts = result.get("conflicts", [])
            lines = ["⚠️ Scheduling conflict.", "Conflicts:"]
            lines.extend([f"- {c['title']} ({self._format_time_range(c['start_time'], c['end_time'])})" for c in conflicts])
            lines.append("Choose a different time.")
            return "\n".join(lines)
        return f"❌ Failed to schedule event: {result.get('error')}"

    async def _list_events(self, db: AsyncSession, params: dict) -> str:
        """List upcoming events."""
        hours = int(params.get("hours_ahead", 48))
        result = await self.calendar_mcp.tool_get_upcoming_events(db, hours_ahead=hours)

        if not result["success"]:
            return f"❌ Failed to list events: {result.get('error')}"

        events = result["events"]
        if not events:
            return "📅 No upcoming events. Your schedule is clear! ☀️"

        lines = [f"Upcoming events ({result['total']} total)"]
        for index, e in enumerate(events, start=1):
            lines.append(
                f"{index}. {e['title']}\n"
                f"   When: {self._format_time_range(e['start_time'], e['end_time'])}\n"
                f"   Event ID: {e['id']}"
            )
            if e.get("location"):
                lines.append(f"   Location: {e['location']}")

        return "\n".join(lines)

    async def _daily_schedule(self, db: AsyncSession) -> str:
        """Get today's full schedule."""
        result = await self.calendar_mcp.tool_get_daily_schedule(db)

        if not result["success"]:
            return f"❌ Failed to get daily schedule: {result.get('error')}"

        events = result["events"]
        date = result.get("date", "today")

        if not events:
            return f"{date}: no events scheduled today."

        lines = [f"Schedule for {date} ({result['total']} events)"]
        for index, e in enumerate(events, start=1):
            lines.append(
                f"{index}. {e['title']}\n"
                f"   When: {self._format_time_range(e['start_time'], e['end_time'])}"
            )
            if e.get("location"):
                lines.append(f"   Location: {e['location']}")

        return "\n".join(lines)

    async def _check_availability(self, db: AsyncSession, params: dict) -> str:
        """Check schedule availability."""
        start_time = params.get("start_time", "")
        end_time = params.get("end_time", "")

        if not start_time:
            # Default: check next 2 hours
            now = datetime.utcnow()
            start_time = now.isoformat()
            end_time = (now + timedelta(hours=2)).isoformat()

        result = await self.calendar_mcp.tool_check_availability(db, start_time, end_time)

        if not result["success"]:
            return f"❌ Failed to check availability: {result.get('error')}"

        if result["available"]:
            return f"✅ You are free {self._format_time_range(start_time, end_time)}."
        else:
            conflicts = result["conflicts"]
            lines = [f"🔴 You are busy {self._format_time_range(start_time, end_time)}.", "Conflicts:"]
            lines.extend([f"- {c['title']}" for c in conflicts])
            return "\n".join(lines)

    async def _cancel_event(self, db: AsyncSession, params: dict, message: str) -> str:
        """Cancel a calendar event."""
        event_id = params.get("event_id")
        if not event_id:
            return "❓ Which event should I cancel? Please provide an event ID."

        confirm = "confirm" in message.lower()
        result = await self.postgres_mcp.tool_cancel_event(db, int(event_id), confirm=confirm)
        if result["success"]:
            return f"🗑️ Event #{event_id} cancelled."
            
        import json
        if "HITL" in result.get('error', ''):
            return json.dumps({
                "status": "pending_approval",
                "action": "cancel_event",
                "target_id": int(event_id),
                "message": f"⚠️ HITL Safety Triggered: Are you sure you want to cancel Event #{event_id}? Send a confirmation to the /chat/confirm API."
            }, indent=2)
            
        return f"❌ {result.get('error')}"

    async def _smart_response(self, db: AsyncSession, message: str, image_base64: str = None, image_mime: str = None) -> str:
        """Use Gemini for smart responses when action is ambiguous."""
        if self.ai_enabled:
            try:
                # Give it context of today's schedule
                result = await self.calendar_mcp.tool_get_daily_schedule(db)
                context = f"{result['total']} events today" if result["success"] else "No context"

                prompt = (
                    f"User message: {message}\n"
                    f"Context: {context}\n"
                    f"Respond helpfully about their schedule. If an image is attached, extract times and dates!"
                )
                text = await generate_response(
                    prompt=prompt,
                    system_prompt=CHRONOS_SYSTEM_PROMPT,
                    image_base64=image_base64,
                    image_mime=image_mime
                )
                if text:
                    return text
            except Exception as e:
                log.error(f"Gemini error: {e}")

        return (
            "I can help with your calendar.\n"
            "Try:\n"
            "• Schedule [event] — create a new event\n"
            "• Today's schedule — see today's events\n"
            "• Upcoming events — view upcoming events\n"
            "• Check availability — see if you're free"
        )

    async def _extract_event_title(self, message: str) -> str:
        """Extract event title from natural language."""
        cleaned_message = self._strip_time_phrases(self._strip_schedule_prefix(self._sanitize_message(message)))
        if cleaned_message:
            return cleaned_message

        if self.ai_enabled:
            try:
                prompt = (
                    f"Extract a concise event/meeting title from this message. "
                    f"Return ONLY the title, nothing else.\n"
                    f"Message: {message}"
                )
                text = await generate_response(
                    prompt=prompt,
                    system_prompt=CHRONOS_SYSTEM_PROMPT
                )
                if text:
                    return text.strip().strip('"').strip("'")
            except Exception:
                pass

        return self._strip_time_phrases(self._strip_schedule_prefix(self._sanitize_message(message)))[:100].strip()

    async def _extract_time(self, message: str) -> Optional[dict]:
        """Use AI to extract time information from natural language."""
        if self.ai_enabled:
            try:
                now = datetime.utcnow()
                prompt = (
                    f"Current UTC time: {now.isoformat()}\n"
                    f"Extract start_time and end_time from this message as ISO format strings.\n"
                    f"If only start is given, assume 1 hour duration.\n"
                    f"Return ONLY valid JSON: {{\"start_time\": \"...\", \"end_time\": \"...\"}}\n"
                    f"Message: {message}"
                )
                text = await generate_response(
                    prompt=prompt,
                    system_prompt=CHRONOS_SYSTEM_PROMPT,
                    json_mode=True
                )
                if text:
                    # Try to parse JSON from the response
                    if "{" in text:
                        json_str = text[text.index("{"):text.rindex("}") + 1]
                        return json.loads(json_str)
            except Exception as e:
                log.error(f"Time extraction failed: {e}")
        return None

    def _sanitize_message(self, message: str) -> str:
        """Remove appended context blocks before user-facing parsing."""
        return message.split("\n\n[PERSISTENT MEMORY]:", 1)[0].strip()

    def _is_schedule_request(self, msg: str) -> bool:
        """Detect explicit schedule commands without matching words like 'scheduled'."""
        patterns = [
            r"^\s*schedule\b",
            r"^\s*book\b",
            r"^\s*plan\b",
            r"^\s*set up\b",
            r"\bcreate(?: an?)? event\b",
            r"\badd(?: an?)? event\b",
        ]
        return any(re.search(pattern, msg) for pattern in patterns)

    def _is_list_request(self, msg: str) -> bool:
        """Detect list and calendar-overview requests."""
        normalized = msg.strip()
        if normalized in {"calendar", "calender", "events", "show calendar", "show calender"}:
            return True

        patterns = [
            r"\bshow\b.*\b(calend(?:a|e)r|events?)\b",
            r"\blist\b.*\b(calend(?:a|e)r|events?)\b",
            r"\bupcoming\b.*\bevents?\b",
            r"\bnext\b.*\bevents?\b",
            r"\bwhat(?:'s| is)\b.*\b(calend(?:a|e)r|schedule|events?)\b",
            r"\bgive\b.*\b(?:all|upcoming)\b.*\b(events?|calend(?:a|e)r)\b",
            r"\ball (?:the )?events\b",
            r"\bscheduled events\b",
            r"\bevents scheduled\b",
        ]
        return any(re.search(pattern, msg) for pattern in patterns)

    def _strip_schedule_prefix(self, message: str) -> str:
        """Remove command verbs from the start of a scheduling request."""
        cleaned = message.strip()
        prefixes = [
            r"^\s*schedule\b",
            r"^\s*book\b",
            r"^\s*plan\b",
            r"^\s*set up\b",
            r"^\s*create(?: an?)? event\b",
            r"^\s*add(?: an?)? event\b",
        ]
        for pattern in prefixes:
            cleaned = re.sub(pattern, "", cleaned, count=1, flags=re.IGNORECASE).strip(" :-,")
        return re.sub(r"^(?:a|an|the)\s+", "", cleaned, count=1, flags=re.IGNORECASE).strip()

    def _strip_time_phrases(self, message: str) -> str:
        """Remove basic relative-date phrases from event titles."""
        cleaned = message
        patterns = [
            r"\b(?:tomorrow|today)\b(?:\s+at)?\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)\b",
            r"\b\d{1,2}(?::\d{2})?\s*(?:am|pm)\b\s+(?:tomorrow|today)\b",
            r"\b(?:tomorrow|today)\b",
        ]
        for pattern in patterns:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
        return " ".join(cleaned.strip(" ,:-").split())

    def _extract_time_rule_based(self, message: str) -> Optional[dict]:
        """Parse simple local scheduling phrases like 'tomorrow at 11 AM'."""
        cleaned_message = self._sanitize_message(message)
        patterns = [
            r"\b(?P<day>tomorrow|today)\b(?:\s+at)?\s+(?P<hour>\d{1,2})(?::(?P<minute>\d{2}))?\s*(?P<period>am|pm)\b",
            r"\b(?P<hour>\d{1,2})(?::(?P<minute>\d{2}))?\s*(?P<period>am|pm)\b\s+(?P<day>tomorrow|today)\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, cleaned_message, flags=re.IGNORECASE)
            if not match:
                continue

            hour = int(match.group("hour"))
            minute = int(match.group("minute") or 0)
            period = match.group("period").lower()
            day = match.group("day").lower()
            hour_24 = hour % 12 + (12 if period == "pm" else 0)

            local_tz = datetime.now().astimezone().tzinfo
            now_local = datetime.now(local_tz)
            target_local = now_local + timedelta(days=1 if day == "tomorrow" else 0)
            target_local = target_local.replace(hour=hour_24, minute=minute, second=0, microsecond=0)

            if day == "today" and target_local <= now_local:
                target_local = target_local + timedelta(days=1)

            start_utc = target_local.astimezone(timezone.utc).replace(tzinfo=None)
            end_utc = start_utc + timedelta(hours=1)
            title_hint = self._strip_time_phrases(self._strip_schedule_prefix(cleaned_message)) or "New Event"

            return {
                "start_time": start_utc.isoformat(),
                "end_time": end_utc.isoformat(),
                "title_hint": title_hint,
            }

        return None

    def _format_time_range(self, start_value, end_value) -> str:
        """Format event times for people instead of raw ISO timestamps."""
        start_dt = self._coerce_datetime(start_value)
        end_dt = self._coerce_datetime(end_value)

        if not start_dt or not end_dt:
            return f"{start_value} to {end_value}"

        start_local = self._normalize_for_display(start_dt)
        end_local = self._normalize_for_display(end_dt)
        start_time = self._format_clock(start_local)
        end_time = self._format_clock(end_local)

        if start_local.date() == end_local.date():
            return f"{start_local.strftime('%a, %b')} {start_local.day}, {start_time} to {end_time}"

        return (
            f"{start_local.strftime('%a, %b')} {start_local.day}, {start_time} "
            f"to {end_local.strftime('%a, %b')} {end_local.day}, {end_time}"
        )

    def _coerce_datetime(self, value) -> Optional[datetime]:
        """Convert a stored ISO string or datetime into a datetime object."""
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    def _normalize_for_display(self, value: datetime) -> datetime:
        """Treat naive timestamps as UTC so user-facing strings stay consistent."""
        local_tz = datetime.now().astimezone().tzinfo
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc).astimezone(local_tz)
        return value.astimezone(local_tz)

    def _format_clock(self, value: datetime) -> str:
        """Format a clock value without a leading zero hour."""
        return f"{value.strftime('%I').lstrip('0') or '0'}:{value.strftime('%M')} {value.strftime('%p')}"
