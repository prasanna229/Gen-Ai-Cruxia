"""
AetherFlow — API Integration Tests
Tests for all FastAPI endpoints.
"""

import uuid
from datetime import datetime, timedelta
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
async def client():
    """Create an async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def fake_chat_orchestrator(monkeypatch):
    """Replace the chat orchestrator with an in-memory stub for command-flow tests."""
    from app.routers import chat as chat_router

    now = datetime.utcnow()
    state = {"tasks": [], "notes": [], "events": []}

    async def fake_handle(db, message, image_base64=None, image_mime=None):
        text = message.strip()
        lowered = text.lower()

        if lowered == "hello":
            return {
                "response": "This workspace can help with tasks, scheduling, notes, and focused work sessions.",
                "agent_used": "orchestrator",
                "intent": "general",
                "confidence": 0.6,
            }

        if lowered.startswith("add task"):
            title = text[len("add task"):].strip() or "New Task"
            task = {"id": len(state["tasks"]) + 1, "title": title}
            state["tasks"].append(task)
            return {
                "response": f"✅ Task created.\nTitle: {title}\nPriority: 🟡 Medium\nStatus: Pending\nTask ID: #{task['id']}",
                "agent_used": "taskmaster",
                "intent": "task",
                "confidence": 0.9,
            }

        if lowered == "show tasks":
            lines = [f"Your tasks ({len(state['tasks'])} total)"]
            for index, task in enumerate(state["tasks"], start=1):
                lines.append(
                    f"{index}. #{task['id']} {task['title']}\n"
                    f"   Status: ⏳ Pending\n"
                    f"   Priority: 🟡 Medium"
                )
            return {
                "response": "\n".join(lines),
                "agent_used": "taskmaster",
                "intent": "task",
                "confidence": 0.9,
            }

        if lowered.startswith("save note"):
            title = text[len("save note"):].strip() or "Quick Note"
            note = {"id": len(state["notes"]) + 1, "title": title, "category": "general"}
            state["notes"].append(note)
            return {
                "response": f"Note saved.\nTitle: {title}\nCategory: general\nNote ID: {note['id']}",
                "agent_used": "datavault",
                "intent": "data",
                "confidence": 0.9,
            }

        if lowered == "show notes":
            lines = [f"Your notes ({len(state['notes'])} total)"]
            for index, note in enumerate(state["notes"], start=1):
                lines.append(f"{index}. {note['title']} [{note['category']}]")
            return {
                "response": "\n".join(lines),
                "agent_used": "datavault",
                "intent": "data",
                "confidence": 0.9,
            }

        if lowered.startswith("search notes"):
            query = text[len("search notes"):].strip().lower()
            matches = [note for note in state["notes"] if query in note["title"].lower()]
            lines = [f"Search results ({len(matches)} found)"]
            for index, note in enumerate(matches, start=1):
                lines.append(f"{index}. {note['title']} [{note['category']}]\n   {note['title']}")
            return {
                "response": "\n".join(lines),
                "agent_used": "datavault",
                "intent": "data",
                "confidence": 0.9,
            }

        if lowered.startswith("schedule"):
            title = text[len("schedule"):].strip() or "New Event"
            event = {
                "id": len(state["events"]) + 1,
                "title": title,
                "start_time": (now + timedelta(hours=1)).isoformat(),
                "end_time": (now + timedelta(hours=2)).isoformat(),
            }
            state["events"].append(event)
            return {
                "response": (
                    f"Calendar event scheduled.\n"
                    f"Title: {title}\n"
                    f"When: Wed, Apr 8, 1:00 PM to 2:00 PM\n"
                    f"Event ID: {event['id']}"
                ),
                "agent_used": "chronos",
                "intent": "calendar",
                "confidence": 0.9,
            }

        if lowered in {"upcoming events", "show calendar", "show calender", "calendar"}:
            lines = [f"Upcoming events ({len(state['events'])} total)"]
            for index, event in enumerate(state["events"], start=1):
                lines.append(
                    f"{index}. {event['title']}\n"
                    f"   When: Wed, Apr 8, 1:00 PM to 2:00 PM\n"
                    f"   Event ID: {event['id']}"
                )
            return {
                "response": "\n".join(lines),
                "agent_used": "chronos",
                "intent": "calendar",
                "confidence": 0.9,
            }

        return {
            "response": "I can help with tasks, scheduling, notes, and focused work sessions.",
            "agent_used": "orchestrator",
            "intent": "general",
            "confidence": 0.5,
        }

    monkeypatch.setattr(chat_router.orchestrator, "handle", fake_handle)
    return state


@pytest.fixture
def fake_task_crud(monkeypatch):
    """Replace task CRUD calls with an in-memory store."""
    from app.routers import tasks as tasks_router

    now = datetime.utcnow()
    store = []

    async def create_task(db, title, description=None, priority="medium", deadline=None):
        task = {
            "id": len(store) + 1,
            "title": title,
            "description": description,
            "priority": priority,
            "status": "pending",
            "deadline": deadline,
            "created_at": now,
            "updated_at": None,
        }
        store.append(task)
        return task

    async def get_tasks(db, status=None, priority=None):
        return store

    async def get_task_summary(db):
        return {
            "total": len(store),
            "pending": sum(1 for task in store if task["status"] == "pending"),
            "in_progress": 0,
            "completed": 0,
            "cancelled": 0,
            "critical": sum(1 for task in store if task["priority"] == "critical"),
            "high": sum(1 for task in store if task["priority"] == "high"),
        }

    monkeypatch.setattr(tasks_router.crud, "create_task", create_task)
    monkeypatch.setattr(tasks_router.crud, "get_tasks", get_tasks)
    monkeypatch.setattr(tasks_router.crud, "get_task_summary", get_task_summary)
    return store


@pytest.fixture
def fake_calendar_crud(monkeypatch):
    """Replace calendar CRUD calls with an in-memory store."""
    from app.routers import calendar as calendar_router

    now = datetime.utcnow()
    store = []

    async def create_event(db, title, start_time, end_time, description=None, location=None):
        event = {
            "id": len(store) + 1,
            "title": title,
            "description": description,
            "start_time": start_time,
            "end_time": end_time,
            "location": location,
            "status": "scheduled",
            "created_at": now,
        }
        store.append(event)
        return event

    async def get_events(db, start_after=None, start_before=None):
        return store

    monkeypatch.setattr(calendar_router.crud, "create_event", create_event)
    monkeypatch.setattr(calendar_router.crud, "get_events", get_events)
    return store


class TestHealthEndpoints:
    """Test health and root endpoints."""

    @pytest.mark.asyncio
    async def test_root_endpoint(self, client):
        """Root should return welcome message."""
        response = await client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Cruxia Workspace"
        assert "agents" in data
        assert "pomodoro" in data["endpoints"]

    @pytest.mark.asyncio
    async def test_health_endpoint(self, client):
        """Health should return system status."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "agents" in data
        assert "version" in data


class TestChatEndpoint:
    """Test the chat endpoint."""

    @pytest.mark.asyncio
    async def test_chat_endpoint(self, client, fake_chat_orchestrator):
        """Chat should process a message and return a response."""
        response = await client.post("/chat/", json={"message": "hello"})
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "agent_used" in data
        assert "intent" in data

    @pytest.mark.asyncio
    async def test_chat_task_intent(self, client, fake_chat_orchestrator):
        """Chat should route task messages correctly."""
        response = await client.post("/chat/", json={"message": "add task buy groceries"})
        assert response.status_code == 200
        data = response.json()
        assert data["intent"] == "task"

    @pytest.mark.asyncio
    async def test_chat_task_flow_returns_readable_response(self, client, fake_chat_orchestrator):
        """Task chat responses should be readable plain text and support list flow."""
        marker = f"task-flow-{uuid.uuid4().hex[:8]}"

        create_response = await client.post("/chat/", json={"message": f"add task {marker}"})
        assert create_response.status_code == 200
        create_data = create_response.json()
        assert create_data["intent"] == "task"
        assert "Task created." in create_data["response"]
        assert marker in create_data["response"].lower()
        assert "**" not in create_data["response"]

        list_response = await client.post("/chat/", json={"message": "show tasks"})
        assert list_response.status_code == 200
        list_data = list_response.json()
        assert list_data["intent"] == "task"
        assert "Your tasks (" in list_data["response"]
        assert marker in list_data["response"].lower()
        assert "**" not in list_data["response"]

    @pytest.mark.asyncio
    async def test_chat_note_flow_returns_readable_response(self, client, fake_chat_orchestrator):
        """Note chat responses should save, list, and search with readable formatting."""
        marker = f"note-flow-{uuid.uuid4().hex[:8]}"

        save_response = await client.post("/chat/", json={"message": f"save note {marker}"})
        assert save_response.status_code == 200
        save_data = save_response.json()
        assert save_data["intent"] == "data"
        assert "Note saved." in save_data["response"]
        assert marker in save_data["response"]
        assert "**" not in save_data["response"]

        list_response = await client.post("/chat/", json={"message": "show notes"})
        assert list_response.status_code == 200
        list_data = list_response.json()
        assert list_data["intent"] == "data"
        assert "Your notes (" in list_data["response"]
        assert marker in list_data["response"]
        assert "**" not in list_data["response"]

        search_response = await client.post("/chat/", json={"message": f"search notes {marker}"})
        assert search_response.status_code == 200
        search_data = search_response.json()
        assert search_data["intent"] == "data"
        assert "Search results (" in search_data["response"]
        assert marker in search_data["response"]
        assert "**" not in search_data["response"]

    @pytest.mark.asyncio
    async def test_chat_calendar_flow_returns_readable_response(self, client, fake_chat_orchestrator):
        """Calendar chat responses should schedule and list events with readable formatting."""
        marker = f"calendar-flow-{uuid.uuid4().hex[:8]}"

        schedule_response = await client.post("/chat/", json={"message": f"schedule {marker}"})
        assert schedule_response.status_code == 200
        schedule_data = schedule_response.json()
        assert schedule_data["intent"] == "calendar"
        assert "Calendar event scheduled." in schedule_data["response"]
        assert marker in schedule_data["response"].lower()
        assert "**" not in schedule_data["response"]

        list_response = await client.post("/chat/", json={"message": "upcoming events"})
        assert list_response.status_code == 200
        list_data = list_response.json()
        assert list_data["intent"] == "calendar"
        assert "Upcoming events (" in list_data["response"]
        assert marker in list_data["response"].lower()
        assert "**" not in list_data["response"]

    @pytest.mark.asyncio
    async def test_chat_calendar_overview_commands_are_read_only(self, client, fake_chat_orchestrator):
        """Calendar list commands should not create placeholder events."""
        marker = f"calendar-read-{uuid.uuid4().hex[:8]}"

        await client.post("/chat/", json={"message": f"schedule {marker}"})

        list_response = await client.post("/chat/", json={"message": "show calender"})
        assert list_response.status_code == 200
        list_data = list_response.json()

        assert list_data["intent"] == "calendar"
        assert "Upcoming events (1 total)" in list_data["response"]
        assert marker in list_data["response"].lower()

    @pytest.mark.asyncio
    async def test_chat_empty_message(self, client):
        """Chat should reject empty messages."""
        response = await client.post("/chat/", json={"message": ""})
        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_agents_endpoint(self, client):
        """Agents endpoint should list all agents."""
        response = await client.get("/chat/agents")
        assert response.status_code == 200
        data = response.json()
        assert "agents" in data


class TestTaskEndpoints:
    """Test task CRUD endpoints."""

    @pytest.mark.asyncio
    async def test_create_task(self, client, fake_task_crud):
        """Should create a new task."""
        response = await client.post(
            "/tasks/",
            json={"title": "Test Task", "priority": "high"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Task"
        assert data["priority"] == "high"

    @pytest.mark.asyncio
    async def test_list_tasks(self, client, fake_task_crud):
        """Should list tasks."""
        fake_task_crud.append(
            {
                "id": 1,
                "title": "Queued Task",
                "description": None,
                "priority": "medium",
                "status": "pending",
                "deadline": None,
                "created_at": datetime.utcnow(),
                "updated_at": None,
            }
        )
        response = await client.get("/tasks/")
        assert response.status_code == 200
        data = response.json()
        assert "tasks" in data
        assert "total" in data

    @pytest.mark.asyncio
    async def test_task_summary(self, client, fake_task_crud):
        """Should return task analytics."""
        fake_task_crud.append(
            {
                "id": 1,
                "title": "Summary Task",
                "description": None,
                "priority": "high",
                "status": "pending",
                "deadline": None,
                "created_at": datetime.utcnow(),
                "updated_at": None,
            }
        )
        response = await client.get("/tasks/summary")
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data


class TestCalendarEndpoints:
    """Test calendar CRUD endpoints."""

    @pytest.mark.asyncio
    async def test_create_event(self, client, fake_calendar_crud):
        """Should create a new event."""
        response = await client.post(
            "/calendar/",
            json={
                "title": "Test Meeting",
                "start_time": "2026-04-05T10:00:00",
                "end_time": "2026-04-05T11:00:00",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Meeting"

    @pytest.mark.asyncio
    async def test_list_events(self, client, fake_calendar_crud):
        """Should list events."""
        fake_calendar_crud.append(
            {
                "id": 1,
                "title": "Queued Event",
                "description": None,
                "start_time": datetime(2026, 4, 5, 10, 0, 0),
                "end_time": datetime(2026, 4, 5, 11, 0, 0),
                "location": None,
                "status": "scheduled",
                "created_at": datetime.utcnow(),
            }
        )
        response = await client.get("/calendar/")
        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        assert "total" in data
