# AetherFlow Architecture

## System Overview

AetherFlow is an advanced multi-agent AI productivity system that uses Google Gemini
for natural language understanding and specialized sub-agents for task execution.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    👤 User Interface                        │
│                 (API / Chat / Frontend)                      │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                 🌐 FastAPI Gateway                           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  /chat   │ │  /tasks  │ │/calendar │ │ /health  │       │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └──────────┘       │
│       │            │            │                            │
│  ┌────▼────────────▼────────────▼────────────────────┐      │
│  │         🧠 Orchestrator Agent (The Brain)          │      │
│  │                                                    │      │
│  │  1. Intent Classification (Gemini AI)              │      │
│  │  2. Parameter Extraction                           │      │
│  │  3. Sub-Agent Routing                              │      │
│  │  4. Response Aggregation                           │      │
│  └────┬──────────────┬──────────────┬────────────────┘      │
│       │              │              │                        │
│  ┌────▼─────┐  ┌─────▼─────┐  ┌────▼──────┐                │
│  │📋TaskMas │  │⏰ Chronos │  │🗄️DataVault│                │
│  │  ter     │  │           │  │           │                 │
│  └────┬─────┘  └─────┬─────┘  └────┬──────┘                │
│       │              │              │                        │
│  ┌────▼──────────────▼──────────────▼────────────────┐      │
│  │              MCP Server Layer                      │      │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐           │      │
│  │  │Postgres  │ │Calendar  │ │ Notes    │           │      │
│  │  │MCP       │ │MCP       │ │ MCP      │           │      │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘           │      │
│  └───────┼─────────────┼────────────┼────────────────┘      │
└──────────┼─────────────┼────────────┼────────────────────────┘
           │             │            │
     ┌─────▼─────────────▼────────────▼─────┐
     │           🐘 PostgreSQL               │
     │     (Tasks, Events, Notes tables)     │
     └───────────────────────────────────────┘
```

## Agent Pipeline Flow

```
User Message
    │
    ▼
┌─────────────────┐
│  Orchestrator    │──── Gemini AI ────► Intent Classification
│  (The Brain)     │                    {intent, confidence,
└────────┬────────┘                     sub_agent, params}
         │
         ├── intent: "task"      ─────► TaskMaster Agent
         ├── intent: "calendar"  ─────► Chronos Agent
         ├── intent: "data"      ─────► DataVault Agent
         └── intent: "general"   ─────► General Response
                                            │
                                            ▼
                                    ┌──────────────┐
                                    │  Sub-Agent   │
                                    │  1. Detect   │
                                    │     Action   │
                                    │  2. Execute  │
                                    │     via MCP  │
                                    │  3. Format   │
                                    │     Response │
                                    └──────┬───────┘
                                           │
                                           ▼
                                    Formatted Response
                                    to User
```

## Technology Stack

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI |
| AI Model | Google Gemini 2.0 Flash |
| Database | PostgreSQL 15 (async) |
| ORM | SQLAlchemy 2.0 (async) |
| Validation | Pydantic v2 |
| Container | Docker + Docker Compose |
| Testing | pytest + httpx |

## Agent Responsibilities

### Orchestrator
- Intent classification using Gemini AI (JSON mode)
- Rule-based fallback when AI is unavailable
- Parameter extraction from natural language
- Sub-agent routing with confidence scoring

### TaskMaster
- Task CRUD via Postgres MCP Server
- Priority management (low/medium/high/critical)
- Status tracking (pending/in_progress/completed/cancelled)
- Task analytics and summaries

### Chronos
- Event scheduling with conflict detection
- Daily schedule summaries
- Availability checking
- Time extraction from natural language

### DataVault
- Note management with categories and tags
- Full-text search across notes
- Cross-entity analytics dashboard
- Data organization and retrieval
