# 🏆 AetherFlow Hackathon Sprint Plan

This plan breaks down the exact technical steps needed to elevate AetherFlow from a functional backend into a top 1% Google Cloud-native cognitive system.

## Phase 1: Safety & Reliability Guardrails (1-2 Hours)
*Judges love systems that don't break. This establishes enterprise-readiness.*

### 1A. Implement the 'Reviewer-Critic' Loop in Orchestrator
- **What to do:** Modify `app/agents/orchestrator.py`.
- **How:** Create a wrapper function `_critic_evaluator()`. When a sub-agent like TaskMaster returns a response or a JSON error, the Orchestrator will pass it to the Critic prompt (`"Does this response satisfy the user's request without error?"`). If `False`, it triggers a silent retry with the error log before returning to the user.

### 1B. Human-In-The-Loop (HITL) for Destructive Actions
- **What to do:** Modify `postgres_server.py` and `calendar_server.py`.
- **How:** Add a strict rule for `cancel_event` and `delete_task`. Instead of executing the SQL query directly, the agent returns a schema `{"status": "pending_approval", "action": "delete", "target": "task_id_3"}`. We update the API endpoints to require a separate `POST /chat/confirm/` payload to finalize it.

## Phase 2: The Google-Native Upgrade (2 Hours)
*Anchor the system heavily into the Google Ecosystem to score maximum points.*

### 2A. Vertex AI Integration (Swapping from OpenRouter)
- **What to do:** Revert/expand our `ai_client.py` to support `google-cloud-aiplatform` (Vertex AI) natively alongside OpenRouter.
- **How:** Update the code to use the official Google Cloud Vertex SDK for Gemini deployments, proving enterprise scalability instead of consumer API keys.

### 2B. Google Search Grounding for DataVault
- **What to do:** Modify `datavault.py`.
- **How:** Enable `tools=[{"googleSearchRetrieval": {}}]` in the Gemini/Vertex model config. When a user asks DataVault to generate notes or analytics about real-world topics, the agent will automatically cite live Google Search results in its notes.

## Phase 3: Cross-Modal Intelligence (The 'Wow' Factor) (2-3 Hours)
*This is the killer demo feature that wins hackathons.*

### 3A. Upload Endpoint for Audio/Images
- **What to do:** Create a new FastAPI route in `app/main.py`: `POST /chat/multimodal/`.
- **How:** Accept an image/audio file upload alongside the `message` string. Pass the file's base64 bytes into the Gemini 2.0 Multimodal pipeline inside the Orchestrator.

### 3B. Parallel Agentic Execution
- **What to do:** Modify `orchestrator.py` routing logic.
- **How:** If a user sends a picture of a whiteboard, the Orchestrator prompts Gemini to extract *both* tasks and meetings. It then uses Python's `asyncio.gather()` to simultaneously run `TaskMaster` and `Chronos` in parallel, merging their outputs into one massive success report.

## Phase 4: Long-Term Memory (1 Hour)
*Proving the system learns over time.*

### 4A. Persistent Context (pgvector)
- **What to do:** Install `pgvector` in the local Postgres database.
- **How:** Whenever the Orchestrator runs, embed the user's message using Google's text-embedding models. Store it in a new database table `UserMemory`. When routing to sub-agents, append the top 3 most relevant past memories to their system prompt so they "remember" past context.
