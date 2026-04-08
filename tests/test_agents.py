"""
AetherFlow — Agent Tests
Tests for TaskMaster, Chronos, and DataVault sub-agents.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestTaskMasterAgent:
    """Tests for TaskMaster sub-agent."""

    def test_action_detection_create(self):
        """Should detect create action."""
        from app.agents.taskmaster import TaskMasterAgent

        with patch.object(TaskMasterAgent, '_initialize_model'):
            agent = TaskMasterAgent.__new__(TaskMasterAgent)
            agent.model = None
            agent.mcp = MagicMock()

            assert agent._detect_action("add task buy milk", {}) == "create"
            assert agent._detect_action("create a new task", {}) == "create"

    def test_action_detection_list(self):
        """Should detect list action."""
        from app.agents.taskmaster import TaskMasterAgent

        with patch.object(TaskMasterAgent, '_initialize_model'):
            agent = TaskMasterAgent.__new__(TaskMasterAgent)
            agent.model = None
            agent.mcp = MagicMock()

            assert agent._detect_action("show my tasks", {}) == "list"
            assert agent._detect_action("list all tasks", {}) == "list"

    def test_action_detection_complete(self):
        """Should detect complete action."""
        from app.agents.taskmaster import TaskMasterAgent

        with patch.object(TaskMasterAgent, '_initialize_model'):
            agent = TaskMasterAgent.__new__(TaskMasterAgent)
            agent.model = None
            agent.mcp = MagicMock()

            assert agent._detect_action("complete task #3", {}) == "complete"
            assert agent._detect_action("mark as done", {}) == "complete"

    def test_action_from_params(self):
        """Should prefer params over message analysis."""
        from app.agents.taskmaster import TaskMasterAgent

        with patch.object(TaskMasterAgent, '_initialize_model'):
            agent = TaskMasterAgent.__new__(TaskMasterAgent)
            agent.model = None
            agent.mcp = MagicMock()

            assert agent._detect_action("anything", {"action": "summary"}) == "summary"


class TestChronosAgent:
    """Tests for Chronos sub-agent."""

    def test_action_detection_schedule(self):
        """Should detect schedule action."""
        from app.agents.chronos import ChronosAgent

        with patch.object(ChronosAgent, '_initialize_model'):
            agent = ChronosAgent.__new__(ChronosAgent)
            agent.model = None
            agent.calendar_mcp = MagicMock()
            agent.postgres_mcp = MagicMock()

            assert agent._detect_action("schedule a meeting", {}) == "schedule"
            assert agent._detect_action("book a room", {}) == "schedule"

    def test_action_detection_today(self):
        """Should detect daily schedule action."""
        from app.agents.chronos import ChronosAgent

        with patch.object(ChronosAgent, '_initialize_model'):
            agent = ChronosAgent.__new__(ChronosAgent)
            agent.model = None
            agent.calendar_mcp = MagicMock()
            agent.postgres_mcp = MagicMock()

            assert agent._detect_action("today's schedule", {}) == "today"
            assert agent._detect_action("what's my day look like", {}) == "today"

    def test_action_detection_list_does_not_confuse_scheduled_for_schedule(self):
        """List phrases containing 'scheduled' should not create new events."""
        from app.agents.chronos import ChronosAgent

        with patch.object(ChronosAgent, '_initialize_model'):
            agent = ChronosAgent.__new__(ChronosAgent)
            agent.model = None
            agent.calendar_mcp = MagicMock()
            agent.postgres_mcp = MagicMock()

            assert agent._detect_action("give all the events scheduled", {}) == "list"
            assert agent._detect_action("show calender", {}) == "list"

    @pytest.mark.asyncio
    async def test_schedule_event_response_is_plain_text(self):
        """Scheduled events should return clean plain-text summaries."""
        from app.agents.chronos import ChronosAgent

        with patch.object(ChronosAgent, '_initialize_model'):
            agent = ChronosAgent.__new__(ChronosAgent)
            agent.ai_enabled = False
            agent.calendar_mcp = MagicMock()
            agent.postgres_mcp = MagicMock()
            agent.calendar_mcp.tool_schedule_event = AsyncMock(return_value={
                "success": True,
                "event": {
                    "id": 42,
                    "title": "release sync",
                    "start_time": "2026-04-08T10:00:00",
                    "end_time": "2026-04-08T11:00:00",
                    "location": "Room 4A",
                },
            })

            response = await agent._schedule_event(None, "schedule release sync", {})

            assert "Calendar event scheduled." in response
            assert "Title: release sync" in response
            assert "When: " in response
            assert "Location: Room 4A" in response
            assert "2026-04-08T10:00:00" not in response
            assert "**" not in response

    def test_rule_based_time_extraction_parses_tomorrow_requests(self):
        """Rule-based parsing should handle simple tomorrow/time phrases."""
        from app.agents.chronos import ChronosAgent

        with patch.object(ChronosAgent, '_initialize_model'):
            agent = ChronosAgent.__new__(ChronosAgent)
            agent.model = None
            agent.calendar_mcp = MagicMock()
            agent.postgres_mcp = MagicMock()

            result = agent._extract_time_rule_based("schedule a project review tomorrow at 11 AM")

            assert result is not None
            assert result["title_hint"] == "project review"
            assert result["start_time"] != ""
            assert result["end_time"] != ""


class TestDataVaultAgent:
    """Tests for DataVault sub-agent."""

    def test_action_detection_save_note(self):
        """Should detect save note action."""
        from app.agents.datavault import DataVaultAgent

        with patch.object(DataVaultAgent, '_initialize_model'):
            agent = DataVaultAgent.__new__(DataVaultAgent)
            agent.model = None
            agent.postgres_mcp = MagicMock()
            agent.notes_mcp = MagicMock()

            assert agent._detect_action("save note about meeting", {}) == "save_note"
            assert agent._detect_action("jot down this idea", {}) == "save_note"

    def test_action_detection_search(self):
        """Should detect search action."""
        from app.agents.datavault import DataVaultAgent

        with patch.object(DataVaultAgent, '_initialize_model'):
            agent = DataVaultAgent.__new__(DataVaultAgent)
            agent.model = None
            agent.postgres_mcp = MagicMock()
            agent.notes_mcp = MagicMock()

            assert agent._detect_action("search for project notes", {}) == "search"
            assert agent._detect_action("find meeting docs", {}) == "search"

    def test_action_detection_analytics(self):
        """Should detect analytics action."""
        from app.agents.datavault import DataVaultAgent

        with patch.object(DataVaultAgent, '_initialize_model'):
            agent = DataVaultAgent.__new__(DataVaultAgent)
            agent.model = None
            agent.postgres_mcp = MagicMock()
            agent.notes_mcp = MagicMock()

            assert agent._detect_action("show me analytics", {}) == "analytics"
            assert agent._detect_action("give me a dashboard", {}) == "analytics"

    @pytest.mark.asyncio
    async def test_extract_note_title_preserves_user_casing(self):
        """Fallback note title extraction should preserve natural casing."""
        from app.agents.datavault import DataVaultAgent

        with patch.object(DataVaultAgent, '_initialize_model'):
            agent = DataVaultAgent.__new__(DataVaultAgent)
            agent.ai_enabled = False
            agent.postgres_mcp = MagicMock()
            agent.notes_mcp = MagicMock()

            title = await agent._extract_note_title("save note Hi, my name is Prasanna")
            assert title == "Hi, my name is Prasanna"

    @pytest.mark.asyncio
    async def test_extract_note_title_removes_command_prefix_noise(self):
        """Note titles should come from the note body rather than the full command."""
        from app.agents.datavault import DataVaultAgent

        with patch.object(DataVaultAgent, '_initialize_model'):
            agent = DataVaultAgent.__new__(DataVaultAgent)
            agent.ai_enabled = False
            agent.postgres_mcp = MagicMock()
            agent.notes_mcp = MagicMock()

            title = await agent._extract_note_title("save a note that i am a cloud engineer")
            assert title == "i am a cloud engineer"

    @pytest.mark.asyncio
    async def test_search_notes_uses_query_from_message(self):
        """Search should derive the note query from the message when params are empty."""
        from app.agents.datavault import DataVaultAgent

        with patch.object(DataVaultAgent, '_initialize_model'):
            agent = DataVaultAgent.__new__(DataVaultAgent)
            agent.ai_enabled = False
            agent.postgres_mcp = MagicMock()
            agent.notes_mcp = MagicMock()
            agent.notes_mcp.tool_search_notes = AsyncMock(return_value={
                "success": True,
                "total": 1,
                "notes": [
                    {
                        "id": 7,
                        "title": "Cloud engineer profile",
                        "category": "general",
                        "content": "I am a cloud engineer.",
                    }
                ],
            })

            response = await agent._search_notes(None, "search notes cloud engineer", {})

            agent.notes_mcp.tool_search_notes.assert_awaited_once_with(
                db=None,
                query="cloud engineer",
                category=None,
            )
            assert "Search results (1 found)" in response
            assert "**" not in response
