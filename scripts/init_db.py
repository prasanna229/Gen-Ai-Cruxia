"""
AetherFlow — Database Initialization Script
Creates all tables and verifies connectivity.
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.database import engine, Base
from app.models.models import Task, CalendarEvent, Note  # noqa: F401


async def init_db():
    """Create all database tables."""
    print("🔄 Initializing AetherFlow database...")

    async with engine.begin() as conn:
        # Drop all tables (for dev reset — comment out in production)
        # await conn.run_sync(Base.metadata.drop_all)
        # print("🗑️ Old tables dropped")

        await conn.run_sync(Base.metadata.create_all)
        print("✅ Tables created successfully!")

    print("\n📋 Tables created:")
    for table_name in Base.metadata.tables:
        print(f"   • {table_name}")

    await engine.dispose()
    print("\n✅ Database initialization complete!")


if __name__ == "__main__":
    asyncio.run(init_db())