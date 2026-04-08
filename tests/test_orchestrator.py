"""
AetherFlow — Orchestrator Tests
Tests for intent classification and agent routing.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.agents.orchestrator import OrchestratorAgent


class TestRuleBasedClassification:
    """Test the rule-based fallback classifier."""

    def setup_method(self):
        """Create orchestrator with mocked AI."""
        with patch.object(OrchestratorAgent, '_initialize_models'):
            self.orchestrator = OrchestratorAgent.__new__(OrchestratorAgent)
            self.orchestrator.model = None
            self.orchestrator.general_model = None
            self.orchestrator.taskmaster = MagicMock()
            self.orchestrator.chronos = MagicMock()
            self.orchestrator.datavault = MagicMock()

    def test_task_intent_detection(self):
        """Should detect task-related intents."""
        test_cases = [
            "add task buy groceries",
            "show my tasks",
            "create a new task for the project",
            "complete task #3",
            "task summary",
        ]
        for msg in test_cases:
            result = self.orchestrator._rule_based_classify(msg)
            assert result["intent"] == "task", f"Failed for: {msg}"
            assert result["sub_agent"] == "taskmaster"

    def test_calendar_intent_detection(self):
        """Should detect calendar-related intents."""
        test_cases = [
            "schedule a meeting tomorrow",
            "what's on my calendar",
            "book a room for the event",
            "today's schedule",
            "check availability",
        ]
        for msg in test_cases:
            result = self.orchestrator._rule_based_classify(msg)
            assert result["intent"] == "calendar", f"Failed for: {msg}"
            assert result["sub_agent"] == "chronos"

    def test_data_intent_detection(self):
        """Should detect data/note-related intents."""
        test_cases = [
            "save note about the meeting",
            "search for project docs",
            "find my research notes",
            "show analytics dashboard",
        ]
        for msg in test_cases:
            result = self.orchestrator._rule_based_classify(msg)
            assert result["intent"] == "data", f"Failed for: {msg}"
            assert result["sub_agent"] == "datavault"

    def test_general_intent_detection(self):
        """Should detect general/ambiguous intents."""
        test_cases = [
            "hello",
            "how are you",
            "what can you do",
        ]
        for msg in test_cases:
            result = self.orchestrator._rule_based_classify(msg)
            assert result["intent"] == "general", f"Failed for: {msg}"
            assert result["confidence"] < 0.5

    def test_task_param_extraction(self):
        """Should extract task parameters."""
        params = self.orchestrator._extract_task_params("add task with high priority")
        assert params["action"] == "create"
        assert params["priority"] == "high"

    def test_task_id_extraction(self):
        """Should extract task ID from message."""
        params = self.orchestrator._extract_task_params("complete task #42")
        assert params["task_id"] == "42"

    def test_note_id_extraction(self):
        """Should extract note ID from delete-note messages."""
        params = self.orchestrator._extract_data_params("delete note 2")
        assert params["action"] == "delete_note"
        assert params["note_id"] == "2"

    def test_event_id_extraction(self):
        """Should extract event ID from cancel-event messages."""
        params = self.orchestrator._extract_calendar_params("cancel event #7")
        assert params["action"] == "cancel"
        assert params["event_id"] == "7"

    def test_calendar_list_requests_do_not_schedule_events(self):
        """Calendar overview commands should map to list rather than schedule."""
        params = self.orchestrator._extract_calendar_params("give all the events scheduled")
        assert params["action"] == "list"

        params = self.orchestrator._extract_calendar_params("show calendar")
        assert params["action"] == "list"

        result = self.orchestrator._rule_based_classify("show calender")
        assert result["intent"] == "calendar"
        assert result["extracted_params"]["action"] == "list"

    def test_confidence_increases_with_keywords(self):
        """More keywords should increase confidence."""
        result1 = self.orchestrator._rule_based_classify("task")
        result2 = self.orchestrator._rule_based_classify("add task with high priority deadline")
        assert result2["confidence"] > result1["confidence"]


class TestAgentStatus:
    """Test agent status reporting."""

    def test_get_agent_status(self):
        """Should return status of all agents."""
        with patch.object(OrchestratorAgent, '_initialize_models'):
            orchestrator = OrchestratorAgent.__new__(OrchestratorAgent)
            orchestrator.model = None
            orchestrator.taskmaster = MagicMock()
            orchestrator.chronos = MagicMock()
            orchestrator.datavault = MagicMock()

            status = orchestrator.get_agent_status()
            assert status["orchestrator"] == "active"
            assert status["taskmaster"] == "active"
            assert status["chronos"] == "active"
            assert status["datavault"] == "active"
            assert status["ai_enabled"] is False
