"""
AetherFlow — Orchestrator Agent (The Brain)
Primary AI agent that classifies intent and routes to specialized sub-agents.
Uses Google Gemini for intelligent intent classification.
"""

import json
import re
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.utils.ai_client import generate_response, get_embeddings
from app.models import crud

from app.config import get_settings
from app.agents.taskmaster import TaskMasterAgent
from app.agents.chronos import ChronosAgent
from app.agents.datavault import DataVaultAgent
from app.models.enums import AgentIntent
from app.utils.logger import get_logger
from app.utils.prompts import ORCHESTRATOR_SYSTEM_PROMPT, GENERAL_RESPONSE_PROMPT

log = get_logger(__name__, agent="Orchestrator")
settings = get_settings()


class OrchestratorAgent:
    """
    The Orchestrator — AetherFlow's Brain.

    Workflow:
    1. Receive user message
    2. Classify intent using Gemini AI
    3. Extract parameters
    4. Route to the correct sub-agent
    5. Return unified response
    """

    def __init__(self):
        self.name = "Orchestrator"
        self.ai_enabled = False

        # Initialize sub-agents
        self.taskmaster = TaskMasterAgent()
        self.chronos = ChronosAgent()
        self.datavault = DataVaultAgent()

        self._initialize_models()
        log.info("🧠 Orchestrator Agent initialized with all sub-agents")

    def _initialize_models(self):
        """Check if OpenRouter API is configured."""
        if settings.OPENROUTER_API_KEY:
            self.ai_enabled = True
            log.info("🤖 OpenRouter AI enabled for Orchestrator")
        else:
            log.warning("⚠️ No OPENROUTER_API_KEY — Orchestrator running in rule-based mode")

    async def handle(self, db: AsyncSession, message: str, image_base64: str = None, image_mime: str = None) -> dict:
        """
        Main entry point. Classifies intent, routes to sub-agent(s), returns response.
        """
        import asyncio
        log.info(f"📥 Orchestrator received message... (Image Attached: {bool(image_base64)})")

        # Step 0: Long-Term Memory Retrieval
        embedding = await get_embeddings(message)
        memories = await crud.get_relevant_memories(db, embedding)
        memory_context = "\n".join([f"- {m.content}" for m in memories])
        
        # Step 1: Classify intent
        routing = await self._classify_intent(message, image_base64, image_mime, memory_context)
        
        if routing["intent"] == "parallel":
            log.info("🔀 Parallel execution triggered for multi-modal context!")
            tasks = []
            for sub_route in routing.get("parallel_routing", []):
                tasks.append(self._route_to_agent(db, message, sub_route, image_base64, image_mime, memory_context))
            
            responses = await asyncio.gather(*tasks)
            final_response = "\n\n".join(responses)
            
            # Critic Review across parallel responses
            final_response = await self._critic_review(db, message, routing, final_response)
            
            # Store memory
            await crud.add_user_memory(db, f"User: {message} -> Responded about multiple tasks.", embedding)
            
            return {
                "response": final_response,
                "agent_used": "parallel (all)",
                "intent": "parallel",
                "confidence": 1.0
            }
        log.info(
            f"🎯 Classification: intent={routing['intent']}, "
            f"agent={routing['sub_agent']}, "
            f"confidence={routing['confidence']:.2f}"
        )

        # Step 2: Route to sub-agent
        response = await self._route_to_agent(
            db=db,
            message=message,
            routing=routing,
            image_base64=image_base64,
            image_mime=image_mime,
            memory_context=memory_context
        )

        # Step 2.5: Critic Reviewer Loop (Intercept Failures)
        response = await self._critic_review(db, message, routing, response)

        # Step 3: Build unified response
        # Store interaction in memory
        await crud.add_user_memory(db, f"User asked for {routing['intent']}: {message}", embedding)
        return {
            "response": response,
            "agent_used": routing["sub_agent"],
            "intent": routing["intent"],
            "confidence": routing["confidence"],
        }

    async def _classify_intent(self, message: str, image_base64: str = None, image_mime: str = None, memory_context: str = "") -> dict:
        """
        Classify the user's intent using OpenRouter AI.
        If multiple actions detected (especially in multi-modal inputs), returns 'parallel' intent.
        """
        # Try AI classification first
        if self.ai_enabled:
            try:
                prompt_text = message
                if image_base64:
                    prompt_text += "\n\n[USER PROVIDED AN IMAGE]. You must extract ALL actionable items (tasks, events, notes) from this context. Output parallel_routing list if more than one distinct domain is found."
                    
                text = await generate_response(
                    prompt=prompt_text,
                    system_prompt=ORCHESTRATOR_SYSTEM_PROMPT + f"\n\nPAST USER CONTEXT:\n{memory_context}\n\nSUPPORT PARALLEL ROUTING. If multiple domains found, return JSON: {{\"intent\": \"parallel\", \"sub_agent\": \"parallel\", \"parallel_routing\": [{{\"intent\": \"task\", \"sub_agent\": \"taskmaster\", \"extracted_params\": }}}}, ...]}}",
                    json_mode=True,
                    temperature=settings.ORCHESTRATOR_TEMPERATURE,
                    image_base64=image_base64,
                    image_mime=image_mime
                )

                # Parse JSON response
                if "{" in text:
                    json_str = text[text.index("{"):text.rindex("}") + 1]
                    result = json.loads(json_str)
                    return {
                        "intent": result.get("intent", "general"),
                        "confidence": float(result.get("confidence", 0.5)),
                        "sub_agent": result.get("sub_agent", "none"),
                        "extracted_params": result.get("extracted_params", {}),
                        "parallel_routing": result.get("parallel_routing", []),
                        "reasoning": result.get("reasoning", ""),
                    }
            except Exception as e:
                log.error(f"AI classification failed: {e}")

        # Rule-based fallback
        return self._rule_based_classify(message)

    def _rule_based_classify(self, message: str) -> dict:
        """Rule-based intent classification fallback."""
        msg = message.lower()

        # Task keywords
        task_keywords = [
            "task", "todo", "add task", "create task", "show tasks",
            "my tasks", "complete task", "delete task", "priority",
            "deadline", "to-do", "action item", "task summary",
        ]

        # Calendar keywords
        calendar_keywords = [
            "calendar", "calender", "event", "events", "schedule", "meeting", "appointment",
            "book", "availability", "free slot", "today's schedule",
            "upcoming", "scheduled events", "events scheduled", "remind", "reminder",
        ]

        # Data keywords
        data_keywords = [
            "note", "save", "search", "find", "data", "analytics",
            "summary", "dashboard", "report", "jot down", "remember",
            "look up", "stored",
        ]

        # Score each category
        task_score = sum(1 for k in task_keywords if k in msg)
        cal_score = sum(1 for k in calendar_keywords if k in msg)
        data_score = sum(1 for k in data_keywords if k in msg)

        max_score = max(task_score, cal_score, data_score)

        if max_score == 0:
            return {
                "intent": "general",
                "confidence": 0.3,
                "sub_agent": "none",
                "extracted_params": {},
                "reasoning": "No specific keywords detected",
            }

        if task_score == max_score:
            return {
                "intent": "task",
                "confidence": min(0.9, 0.5 + task_score * 0.15),
                "sub_agent": "taskmaster",
                "extracted_params": self._extract_task_params(msg),
                "reasoning": f"Task keywords detected (score: {task_score})",
            }
        elif cal_score == max_score:
            return {
                "intent": "calendar",
                "confidence": min(0.9, 0.5 + cal_score * 0.15),
                "sub_agent": "chronos",
                "extracted_params": self._extract_calendar_params(msg),
                "reasoning": f"Calendar keywords detected (score: {cal_score})",
            }
        else:
            return {
                "intent": "data",
                "confidence": min(0.9, 0.5 + data_score * 0.15),
                "sub_agent": "datavault",
                "extracted_params": self._extract_data_params(msg),
                "reasoning": f"Data keywords detected (score: {data_score})",
            }

    def _extract_task_params(self, msg: str) -> dict:
        """Extract task parameters from the message using rules."""
        params = {}
        if any(w in msg for w in ["add", "create", "new", "make"]):
            params["action"] = "create"
        elif any(w in msg for w in ["list", "show", "view", "all"]):
            params["action"] = "list"
        elif any(w in msg for w in ["complete", "done", "finish"]):
            params["action"] = "complete"
        elif any(w in msg for w in ["delete", "remove"]):
            params["action"] = "delete"
        elif any(w in msg for w in ["summary", "stats", "analytics"]):
            params["action"] = "summary"

        # Priority detection
        for p in ["critical", "high", "medium", "low"]:
            if p in msg:
                params["priority"] = p
                break

        task_id = self._extract_numeric_id(msg)
        if task_id:
            params["task_id"] = task_id

        return params

    def _extract_calendar_params(self, msg: str) -> dict:
        """Extract calendar parameters from the message using rules."""
        params = {}
        if any(w in msg for w in ["cancel", "remove event", "delete event"]):
            params["action"] = "cancel"
            event_id = self._extract_numeric_id(msg)
            if event_id:
                params["event_id"] = event_id
        elif any(w in msg for w in ["today", "daily"]):
            params["action"] = "today"
        elif any(w in msg for w in ["available", "free"]):
            params["action"] = "availability"
        elif self._is_calendar_list_request(msg):
            params["action"] = "list"
        elif self._is_calendar_schedule_request(msg):
            params["action"] = "schedule"
        return params

    def _extract_data_params(self, msg: str) -> dict:
        """Extract data parameters from the message using rules."""
        params = {}
        if any(w in msg for w in ["save note", "create note", "write", "jot", "remember"]):
            params["action"] = "save_note"
        elif any(w in msg for w in ["search", "find", "look up"]):
            params["action"] = "search"
        elif any(w in msg for w in ["list notes", "show notes", "my notes"]):
            params["action"] = "list_notes"
        elif any(w in msg for w in ["delete note", "remove note"]):
            params["action"] = "delete_note"
            note_id = self._extract_numeric_id(msg)
            if note_id:
                params["note_id"] = note_id
        elif any(w in msg for w in ["analytics", "dashboard", "report"]):
            params["action"] = "analytics"
        return params

    def _extract_numeric_id(self, msg: str) -> str | None:
        """Extract numeric IDs from natural requests like '#12', 'id 12', or 'note 12'."""
        import re

        patterns = [
            r"#(\d+)",
            r"\bid\s*(\d+)\b",
            r"\b(?:task|note|event)\s+#?(\d+)\b",
            r"\b(\d+)\b$",
        ]
        for pattern in patterns:
            match = re.search(pattern, msg)
            if match:
                return match.group(1)
        return None

    def _is_calendar_schedule_request(self, msg: str) -> bool:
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

    def _is_calendar_list_request(self, msg: str) -> bool:
        """Detect requests to view the calendar or list scheduled events."""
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

    async def _route_to_agent(self, db: AsyncSession, message: str, routing: dict, image_base64: str = None, image_mime: str = None, memory_context: str = "") -> str:
        """Route the message to the appropriate sub-agent."""
        intent = routing["intent"]
        params = routing.get("extracted_params", {})
        
        # Inject memory into prompt context
        combined_message = f"{message}\n\n[PERSISTENT MEMORY]:\n{memory_context}" if memory_context else message

        try:
            if intent == "task":
                log.info("📋 Routing to TaskMaster")
                return await self.taskmaster.handle(db, combined_message, params, image_base64, image_mime)

            elif intent == "calendar":
                log.info("⏰ Routing to Chronos")
                return await self.chronos.handle(db, combined_message, params, image_base64, image_mime)

            elif intent == "data":
                log.info("🗄️ Routing to DataVault")
                return await self.datavault.handle(db, combined_message, params, image_base64, image_mime)

            else:
                log.info("💬 Handling general response")
                return await self._general_response(message)

        except Exception as e:
            log.error(f"❌ Agent routing error: {e}")
            return f"❌ An error occurred while processing your request: {str(e)}"

    async def _critic_review(self, db: AsyncSession, original_message: str, routing: dict, agent_response: str) -> str:
        """
        Phase 1A: The Reviewer-Critic Loop.
        Automatically intercepts failed responses (e.g. ❌ Failed to create task)
        and attempts to auto-correct the parsing silently before returning to the user.
        """
        if "❌" not in agent_response and "Failed" not in agent_response:
            return agent_response # No issues detected, pass through

        log.warning(f"🛡️ Critic Loop Activated: Intercepted a failing response from {routing['sub_agent']}.")
        if self.ai_enabled:
            # Let the AI try to self-heal by retrying the routing with explicit failure context
            prompt = (
                f"Your previous attempt to process the user's message FAILED.\n"
                f"User Message: {original_message}\n"
                f"Error Encountered: {agent_response}\n"
                f"Acknowledge the specific error, apologize, and politely ask the user to provide the missing or malformed parameter clearly."
            )
            try:
                text = await generate_response(prompt=prompt, system_prompt=GENERAL_RESPONSE_PROMPT, temperature=0.5)
                if text:
                    return f"🔄 **Self-Correction Triggered:**\n{text}"
            except Exception:
                pass
        
        return agent_response # Fallback to original failure if Critic fails

    async def _general_response(self, message: str) -> str:
        """Generate a friendly general response."""
        if self.ai_enabled:
            try:
                text = await generate_response(
                    prompt=message,
                    system_prompt=GENERAL_RESPONSE_PROMPT,
                    temperature=0.7
                )
                if text:
                    return text
            except Exception as e:
                log.error(f"General response error: {e}")

        return (
            "👋 **Hello! I'm Cruxia Workspace** — your planning and focus assistant.\n\n"
            "Here's what I can help you with:\n\n"
            "📋 **Tasks** — `add task Buy groceries`, `show tasks`, `task summary`\n"
            "📅 **Calendar** — `schedule meeting tomorrow`, `today's schedule`\n"
            "📝 **Notes** — `save note Meeting highlights...`, `search notes`\n"
            "📊 **Analytics** — `analytics`, `dashboard`\n"
            "🍅 **Pomodoro** — use the Pomodoro Window to launch a focused checklist session\n\n"
            "Just type naturally — I'll figure out what you need! 🚀"
        )

    def get_agent_status(self) -> dict:
        """Return the status of all agents."""
        return {
            "orchestrator": "active",
            "taskmaster": "active" if self.taskmaster else "inactive",
            "chronos": "active" if self.chronos else "inactive",
            "datavault": "active" if self.datavault else "inactive",
            "ai_enabled": getattr(self, "ai_enabled", False),
        }
