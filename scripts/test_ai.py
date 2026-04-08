import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import get_settings
from app.utils.ai_client import generate_response

async def test():
    settings = get_settings()
    print(f"Targeting: {settings.OPENROUTER_MODEL} (Key Configured: {bool(settings.OPENROUTER_API_KEY)})")
    print("Testing basic generation...")
    res = await generate_response("Hello, say 'Test successful'.")
    print(f"Response:\n{res}")

if __name__ == "__main__":
    asyncio.run(test())
