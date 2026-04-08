import asyncio
import httpx
import json

BASE_URL = "http://localhost:8000"

async def test_agent_flow():
    print("🚀 AETHERFLOW FULL WORKFLOW DEMO")
    print("="*50)
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # 1. Check Health & Active Agents
        print("\n🩺 1. Checking System Health & Agents...")
        res = await client.get(f"{BASE_URL}/health")
        health = res.json()
        print(f"Status: {health['status']}")
        print(f"AI Enabled: {health['ai_enabled']}")
        print(f"Active Agents: {[agent for agent, state in health['agents'].items() if state == 'active']}")
        
        # 2. Test TaskMaster
        print("\n📋 2. Testing TaskMaster (Task Agent)...")
        res = await client.post(
            f"{BASE_URL}/chat/",
            json={"message": "add task Build the presentation with critical priority"}
        )
        data = res.json()
        print(f"Router Selected Agent: {data['agent_used'].upper()}")
        print(f"Response:\n{data['response']}")
        
        # 3. Test Chronos
        print("\n⏰ 3. Testing Chronos (Calendar Agent)...")
        res = await client.post(
            f"{BASE_URL}/chat/",
            json={"message": "schedule meeting tomorrow at 2pm"}
        )
        data = res.json()
        print(f"Router Selected Agent: {data['agent_used'].upper()}")
        print(f"Response:\n{data['response']}")
        
        # 4. Test DataVault
        print("\n🗄️ 4. Testing DataVault (Notes Agent)...")
        res = await client.post(
            f"{BASE_URL}/chat/",
            json={"message": "save note Use Google ADK for the multi-agent system"}
        )
        data = res.json()
        print(f"Router Selected Agent: {data['agent_used'].upper()}")
        print(f"Response:\n{data['response']}")
        
        # 5. Test Analytics
        print("\n📊 5. Testing Cross-Agent Analytics...")
        res = await client.post(
            f"{BASE_URL}/chat/",
            json={"message": "show analytics dashboard"}
        )
        data = res.json()
        print(f"Router Selected Agent: {data['agent_used'].upper()}")
        print(f"Response:\n{data['response']}")

if __name__ == "__main__":
    asyncio.run(test_agent_flow())
