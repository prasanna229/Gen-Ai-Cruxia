# Cruxia Workspace

> A workspace for task planning, scheduling, note capture, and voice-guided Pomodoro focus sessions.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![Gemini](https://img.shields.io/badge/Google_Gemini-2.0_Flash-orange)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)

---

## 🏗️ Architecture

```
User → FastAPI Gateway → 🧠 Orchestrator → ┬→ 📋 TaskMaster → Postgres MCP → DB
                                            ├→ ⏰ Chronos    → Calendar MCP → DB
                                            └→ 🗄️ DataVault  → Notes MCP    → DB
```

**4 AI Agents** | **3 MCP Servers** | **1 Focus Engine** — tuned for live demos on Google Cloud.

## ✨ Features

- 🧠 **Intelligent Orchestration** — Gemini-powered intent classification with JSON mode
- 📋 **Task Management** — Full CRUD with priorities, deadlines, and analytics
- 📅 **Calendar Scheduling** — Event management with conflict detection
- 📝 **Knowledge Base** — Notes with categories, tags, and full-text search
- 📊 **Analytics Dashboard** — Cross-entity productivity insights
- 🍅 **Pomodoro Window** — Checklist-based focus timer with voice start/end cues and execution scoring
- 🔌 **MCP Protocol** — Standardized tool interfaces for agent-to-data communication
- 🛡️ **Graceful Degradation** — Rule-based fallback when AI is unavailable
- 🐳 **Docker Ready** — One command to deploy everything

## 📂 Project Structure

```
aetherflow/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
├── .env.example
├── README.md
│
├── app/
│   ├── main.py                    # FastAPI entry point
│   ├── config.py                  # Environment & settings
│   │
│   ├── agents/
│   │   ├── orchestrator.py        # Primary Agent (Router/Brain)
│   │   ├── chronos.py             # Calendar Sub-Agent
│   │   ├── taskmaster.py          # Task Management Sub-Agent
│   │   └── datavault.py           # Database Sub-Agent
│   │
│   ├── mcp_servers/
│   │   ├── calendar_server.py     # MCP server for Calendar
│   │   ├── postgres_server.py     # MCP server for PostgreSQL
│   │   └── notes_server.py        # MCP server for Notes
│   │
│   ├── models/
│   │   ├── database.py            # SQLAlchemy engine & session
│   │   ├── models.py              # ORM models (Task, Event, Note)
│   │   ├── schemas.py             # Pydantic request/response models
│   │   ├── enums.py               # Status enums, priorities
│   │   └── crud.py                # Async CRUD operations
│   │
│   ├── routers/
│   │   ├── chat.py                # /chat endpoint
│   │   ├── tasks.py               # /tasks CRUD endpoints
│   │   ├── calendar.py            # /calendar endpoints
│   │   └── health.py              # /health check
│   │
│   └── utils/
│       ├── logger.py              # Structured logging
│       └── prompts.py             # System prompt templates
│
├── scripts/
│   ├── init_db.py                 # Database initialization
│   └── seed_data.py               # Demo seed data
│
├── tests/
│   ├── test_orchestrator.py
│   ├── test_agents.py
│   └── test_api.py
│
└── docs/
    ├── architecture.md
    └── demo_script.md
```

## 🚀 Quick Start

### 1. Clone & Setup
```bash
cd aetherflow
cp .env.example .env
# Edit .env with your runtime configuration
```

### 2. Start with Docker
```bash
docker-compose up -d
```

### 3. Or Run Locally
```bash
# Start Postgres
docker-compose up -d db

# Install dependencies
uv sync

# Initialize database
uv run python scripts/init_db.py

# Seed demo data (optional)
uv run python scripts/seed_data.py

# Run the backend API on the same port the frontend expects
uv run uvicorn app.main:app --reload --port 8080
```

### 4. Frontend Demo Shell
```bash
# Serve the static frontend with an explicit API target
CRUXIA_API_BASE=http://localhost:8080 uv run python frontend/server.py
```

### 5. Try It!
```bash
# Health check
curl http://localhost:8080/health

# Chat with the agent
curl -X POST http://localhost:8080/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "add task Buy groceries with high priority"}'

# Swagger UI
open http://localhost:8080/docs
```

## 🧪 Running Tests
```bash
uv run pytest tests/ -v
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Welcome & info |
| GET | `/health` | System health check |
| POST | `/chat/` | Multi-agent chat |
| GET | `/chat/agents` | List agent status |
| POST | `/tasks/` | Create task |
| GET | `/tasks/` | List tasks |
| GET | `/tasks/summary` | Task analytics |
| PUT | `/tasks/{id}` | Update task |
| POST | `/tasks/{id}/complete` | Complete task |
| DELETE | `/tasks/{id}` | Delete task |
| POST | `/calendar/` | Create event |
| GET | `/calendar/` | List events |
| POST | `/calendar/{id}/cancel` | Cancel event |

## 🤖 Agent Chat Examples

```
"add task Prepare demo slides with high priority"    → TaskMaster
"show my tasks"                                       → TaskMaster
"schedule a team meeting tomorrow at 2pm"             → Chronos
"what's my schedule today"                            → Chronos
"save note Architecture uses Gemini for routing"      → DataVault
"search notes about architecture"                     → DataVault
"show me the analytics dashboard"                     → DataVault
"hello"                                               → General
```

## 🛠️ Tech Stack

- **Framework:** FastAPI (async)
- **AI:** Google Gemini 2.0 Flash
- **Database:** PostgreSQL 15 + SQLAlchemy 2.0 (async)
- **Validation:** Pydantic v2
- **Container:** Docker + Docker Compose
- **Voice:** Google Cloud Text-to-Speech
- **Testing:** pytest + httpx (async)

---

Built as a workspace for planning, execution, and focused work sessions on Google Cloud.
