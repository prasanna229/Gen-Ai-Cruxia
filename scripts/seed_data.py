"""
AetherFlow — Seed Data Script
Populates the database with demo data for testing.
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.database import engine, Base, AsyncSessionLocal
from app.models.models import Task, CalendarEvent, Note
from app.models.enums import TaskPriority, TaskStatus, NoteCategory


async def seed_data():
    """Insert demo data into all tables."""
    print("🌱 Seeding AetherFlow database...")

    # Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # ── Seed Tasks ─────────────────────────────────────────
        tasks = [
            Task(
                title="Build Orchestrator Agent",
                description="Implement the main brain agent with intent classification",
                priority=TaskPriority.CRITICAL,
                status=TaskStatus.COMPLETED,
            ),
            Task(
                title="Implement MCP Servers",
                description="Create Postgres, Calendar, and Notes MCP servers",
                priority=TaskPriority.HIGH,
                status=TaskStatus.COMPLETED,
            ),
            Task(
                title="Write API Tests",
                description="Create comprehensive tests for all endpoints",
                priority=TaskPriority.HIGH,
                status=TaskStatus.IN_PROGRESS,
            ),
            Task(
                title="Deploy to Google Cloud",
                description="Set up Cloud Run and Cloud SQL for production",
                priority=TaskPriority.MEDIUM,
                status=TaskStatus.PENDING,
                deadline=datetime.utcnow() + timedelta(days=3),
            ),
            Task(
                title="Create Demo Video",
                description="Record a 3-minute demo walkthrough",
                priority=TaskPriority.LOW,
                status=TaskStatus.PENDING,
                deadline=datetime.utcnow() + timedelta(days=5),
            ),
        ]

        for t in tasks:
            db.add(t)
        print(f"   📋 Seeded {len(tasks)} tasks")

        # ── Seed Calendar Events ───────────────────────────────
        now = datetime.utcnow()
        events = [
            CalendarEvent(
                title="Team Standup",
                description="Daily standup meeting",
                start_time=now.replace(hour=9, minute=0) + timedelta(days=1),
                end_time=now.replace(hour=9, minute=30) + timedelta(days=1),
                location="Google Meet",
            ),
            CalendarEvent(
                title="Hackathon Demo Prep",
                description="Prepare for the hackathon demo",
                start_time=now.replace(hour=14, minute=0) + timedelta(days=1),
                end_time=now.replace(hour=16, minute=0) + timedelta(days=1),
                location="Conference Room A",
            ),
            CalendarEvent(
                title="Code Review",
                description="Review PR for agent orchestration module",
                start_time=now.replace(hour=11, minute=0) + timedelta(days=2),
                end_time=now.replace(hour=12, minute=0) + timedelta(days=2),
            ),
        ]

        for e in events:
            db.add(e)
        print(f"   📅 Seeded {len(events)} calendar events")

        # ── Seed Notes ─────────────────────────────────────────
        notes = [
            Note(
                title="Architecture Decision: ADK vs LangChain",
                content="Decided to use Google ADK for agent orchestration due to native Gemini integration and MCP support. LangChain is heavier and doesn't support MCP natively.",
                category=NoteCategory.RESEARCH,
                tags=["architecture", "adk", "decision"],
            ),
            Note(
                title="Demo Script Outline",
                content="1. Show health endpoint\n2. Create a task via chat\n3. Schedule a meeting\n4. Save a note\n5. Show analytics dashboard",
                category=NoteCategory.MEETING,
                tags=["demo", "hackathon"],
            ),
            Note(
                title="Quick Idea: Voice Interface",
                content="Add Whisper API for voice-to-text input to the chat endpoint. Would make the demo much more impressive.",
                category=NoteCategory.IDEA,
                tags=["voice", "future"],
            ),
        ]

        for n in notes:
            db.add(n)
        print(f"   📝 Seeded {len(notes)} notes")

        await db.commit()

    await engine.dispose()
    print("\n✅ Database seeding complete!")


if __name__ == "__main__":
    asyncio.run(seed_data())
