# Cruxia Workspace

> A workspace for task planning, scheduling, note capture, and voice-guided Pomodoro focus sessions.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![OpenRouter](https://img.shields.io/badge/OpenRouter-Qwen-blueviolet)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)

---

## 🏗️ Architecture

```
User → Static Frontend (Cloud Run: cruxia-frontend)
     → FastAPI Gateway (Cloud Run: cruxia-api)
     → 🧠 Orchestrator → ┬→ 📋 TaskMaster → Postgres MCP → DB
                         ├→ ⏰ Chronos    → Calendar MCP → DB
                         └→ 🗄️ DataVault  → Notes MCP    → DB
```

**4 AI Agents** | **3 MCP Servers** | **1 Focus Engine** — tuned for live demos on Google Cloud.

## ✨ Features

- 🧠 **Intelligent Orchestration** — AI-powered intent classification with graceful fallback logic
- 📋 **Task Management** — Full CRUD with priorities, deadlines, and analytics
- 📅 **Calendar Scheduling** — Event management with conflict detection
- 📝 **Knowledge Base** — Notes with categories, tags, and full-text search
- 📊 **Analytics Dashboard** — Cross-entity productivity insights
- 🍅 **Pomodoro Window** — Checklist-based focus timer with voice start/end cues and execution scoring
- 🔌 **MCP Protocol** — Standardized tool interfaces for agent-to-data communication
- 🛡️ **Graceful Degradation** — Rule-based fallback when AI is unavailable
- ☁️ **Cloud Run Ready** — Deploy backend and frontend separately without coupling their images

## 📂 Project Structure

```
Gen-AI-Cruxia/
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
├── frontend/
│   ├── index.html                 # Home / command page
│   ├── pomodoro.html              # Focus timer + checklist page
│   ├── how-it-works.html          # Product flow page
│   ├── styles.css                 # Shared frontend styles
│   ├── app.js                     # Frontend behavior
│   ├── server.py                  # Static frontend server
│   └── Dockerfile                 # Frontend Cloud Run image
│
├── scripts/
│   ├── init_db.py                 # Database initialization
│   ├── seed_data.py               # Demo seed data
│   └── smoke_deploy.py            # Read-only deployed smoke checks
│
├── tests/
│   ├── test_orchestrator.py
│   ├── test_agents.py
│   ├── test_api.py
│   └── test_frontend_server.py
│
└── docs/
    ├── architecture.md
    └── demo_script.md
```

## 🚀 Quick Start

### 1. Clone & Setup
```bash
cd /Users/pitchi_reddy@optum.com/Downloads/Gen-AI-Cruxia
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

# Run the backend API
uv run uvicorn app.main:app --reload --port 8000
```

### 4. Frontend Demo Shell
```bash
# Serve the static frontend with an explicit API target
CRUXIA_API_BASE=http://localhost:8000 uv run python frontend/server.py
```

### 5. Try It!
```bash
# Health check
curl http://localhost:8000/health

# Chat with the agent
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"message": "add task Buy groceries with high priority"}'

# Frontend
open http://localhost:8080/

# Swagger UI
open http://localhost:8000/docs
```

## ☁️ Cloud Run Deploy

The backend and frontend must be deployed separately.

### Backend Service: `cruxia-api`

Run backend builds and deploys only from the repository root:

```bash
cd /Users/pitchi_reddy@optum.com/Downloads/Gen-AI-Cruxia

export PROJECT_ID=gen-ai-491408
export REGION=us-central1
export API_SERVICE=cruxia-api
export SA_EMAIL=cruxia-run@gen-ai-491408.iam.gserviceaccount.com
export INSTANCE=gen-ai-491408:us-central1:aetherflow-db
export TAG=$(date +%Y%m%d-%H%M%S)

gcloud builds submit --tag gcr.io/$PROJECT_ID/$API_SERVICE:$TAG .

gcloud run deploy $API_SERVICE \
  --image gcr.io/$PROJECT_ID/$API_SERVICE:$TAG \
  --region $REGION \
  --platform managed \
  --service-account "$SA_EMAIL" \
  --allow-unauthenticated \
  --add-cloudsql-instances "$INSTANCE" \
  --set-env-vars APP_ENV=production,USE_VERTEX_AI=false,GOOGLE_CLOUD_PROJECT=$PROJECT_ID,VERTEX_LOCATION=$REGION \
  --update-secrets DATABASE_URL=database-url:latest
```

### Get The Backend URL

```bash
export API_URL=$(gcloud run services describe cruxia-api \
  --region us-central1 \
  --format='value(status.url)')

echo "$API_URL"
```

Use `echo "$API_URL"`, not `echo API_URL`.

### Frontend Service: `cruxia-frontend`

Deploy the frontend from the repository root with an explicit frontend source path:

```bash
cd /Users/pitchi_reddy@optum.com/Downloads/Gen-AI-Cruxia

export REGION=us-central1
export API_URL=$(gcloud run services describe cruxia-api \
  --region $REGION \
  --format='value(status.url)')

gcloud run deploy cruxia-frontend \
  --source ./frontend \
  --region $REGION \
  --allow-unauthenticated \
  --set-env-vars CRUXIA_API_BASE=$API_URL
```

### Verify Live Services

```bash
export API_URL=$(gcloud run services describe cruxia-api \
  --region us-central1 \
  --format='value(status.url)')

export FRONTEND_URL=$(gcloud run services describe cruxia-frontend \
  --region us-central1 \
  --format='value(status.url)')

curl "$API_URL/health"
curl "$API_URL/chat/agents"
curl -I "$API_URL/docs"
curl "$FRONTEND_URL/config.js"
uv run python scripts/smoke_deploy.py --frontend-url "$FRONTEND_URL" --api-url "$API_URL"
```

### Deployment Guardrails

Do not do these:

- Deploy `cruxia-api` from `frontend/`
- Run `gcloud run deploy cruxia-frontend --source .` from the repo root
- Rebuild the backend if you only changed frontend files

Safe rule:

- `cruxia-api` builds from repo root with backend Dockerfile
- `cruxia-frontend` deploys with `--source ./frontend`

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
- **AI:** OpenRouter Qwen by default, with Vertex AI support
- **Database:** PostgreSQL 15 + SQLAlchemy 2.0 (async)
- **Validation:** Pydantic v2
- **Frontend:** Static multi-page HTML/CSS/JS served by Python
- **Container:** Docker + Docker Compose + Cloud Run
- **Voice:** Google Cloud Text-to-Speech
- **Testing:** pytest + httpx (async)

---

Built as a workspace for planning, execution, and focused work sessions on Google Cloud.
