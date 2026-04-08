# AetherFlow Demo Script

## Pre-Demo Checklist
- [ ] Docker running with `docker-compose up -d`
- [ ] API running at http://localhost:8000
- [ ] Seed data loaded via `python scripts/seed_data.py`
- [ ] Swagger UI open at http://localhost:8000/docs

---

## Demo Flow (5 minutes)

### 1. Health Check (30s)
```bash
curl http://localhost:8000/health
```
**Show:** All agents active, DB healthy, AI model connected.

### 2. Chat — Task Management (1 min)
```bash
# Create a task via natural language
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "add task Prepare demo slides with high priority"}'

# List tasks
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "show my tasks"}'

# Get analytics
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "task summary"}'
```
**Highlight:** Orchestrator classifies intent → routes to TaskMaster → executes via MCP.

### 3. Chat — Calendar (1 min)
```bash
# Schedule an event
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "schedule a team meeting tomorrow at 2pm"}'

# Check today's schedule
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "what is my schedule today"}'
```
**Highlight:** Chronos handles scheduling with conflict detection.

### 4. Chat — Notes & Data (1 min)
```bash
# Save a note
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "save note Architecture decision: Using Gemini for intent classification because of native JSON mode"}'

# Search
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "search notes about architecture"}'

# Full analytics
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "show me the analytics dashboard"}'
```
**Highlight:** DataVault manages knowledge with search and cross-entity analytics.

### 5. REST API (30s)
```bash
# Direct task CRUD
curl http://localhost:8000/tasks/
curl http://localhost:8000/calendar/
curl http://localhost:8000/tasks/summary
```
**Highlight:** Full REST API alongside chat interface.

### 6. Architecture Walkthrough (1 min)
Show the Swagger UI at `/docs` — all endpoints documented with schemas.
Walk through the agent routing pipeline visually.

---

## Key Talking Points
1. **Multi-agent architecture** — Not a monolith, specialized agents
2. **MCP Protocol** — Standardized tool interfaces between agents and data
3. **Gemini AI** — Intent classification with JSON mode, natural language understanding
4. **Graceful degradation** — Works without AI (rule-based fallback)
5. **Production-ready** — Docker, health checks, structured logging, tests
