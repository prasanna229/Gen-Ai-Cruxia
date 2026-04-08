"""
AetherFlow — Chat Router
Primary /chat endpoint that connects to the Orchestrator.
"""

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Form
import base64
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from app.models.database import get_db
from app.models.schemas import ChatRequest, ChatResponse, ConfirmRequest
from app.agents.orchestrator import OrchestratorAgent
from app.utils.logger import get_logger
from app.mcp_servers.postgres_server import postgres_mcp

log = get_logger(__name__, agent="Router:Chat")

router = APIRouter(prefix="/chat", tags=["Chat"])

# Shared orchestrator instance
orchestrator = OrchestratorAgent()


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest, db: AsyncSession = Depends(get_db)):
    """
    Main chat endpoint — sends user message through the multi-agent pipeline.

    Flow: User → Orchestrator → Sub-Agent → Response
    """
    log.info(f"💬 Chat request: '{request.message[:80]}...'")

    try:
        result = await orchestrator.handle(db, request.message)

        return ChatResponse(
            response=result["response"],
            agent_used=result["agent_used"],
            intent=result["intent"],
            confidence=result["confidence"],
            timestamp=datetime.utcnow(),
        )

    except Exception as e:
        log.error(f"❌ Chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail=f"Agent processing error: {str(e)}")


@router.post("/multimodal")
async def chat_multimodal(
    message: str = Form(default="Analyze this image."),
    file: UploadFile = File(default=None),
    db: AsyncSession = Depends(get_db)
):
    """
    Multimodal Chat Endpoint.
    Accepts text + image upload and triggers parallel agentic execution.
    """
    log.info(f"📸 Multimodal request received: {message[:50]}...")
    
    image_base64 = None
    image_mime = None
    
    if file:
        contents = await file.read()
        image_base64 = base64.b64encode(contents).decode("utf-8")
        image_mime = file.content_type
        
    try:
        result = await orchestrator.handle(db, message, image_base64=image_base64, image_mime=image_mime)
        return ChatResponse(
            response=result["response"],
            agent_used=result["agent_used"],
            intent=result["intent"],
            confidence=result["confidence"],
            timestamp=datetime.utcnow(),
        )
    except Exception as e:
        log.error(f"❌ Multimodal error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/confirm", response_model=ChatResponse)
async def chat_confirm(request: ConfirmRequest, db: AsyncSession = Depends(get_db)):
    """
    HITL safety endpoint to finalize destructive actions.
    """
    log.info(f"🛡️ Finalizing confirmed action: {request.action} on target #{request.target_id}")
    
    try:
        if request.action == "delete_task":
            res = await postgres_mcp.tool_delete_task(db, request.target_id, confirm=True)
            response_text = f"🗑️ **Task #{request.target_id} permanently deleted.**" if res['success'] else f"❌ {res.get('error')}"
            agent_used = "taskmaster"
        elif request.action == "cancel_event":
            res = await postgres_mcp.tool_cancel_event(db, request.target_id, confirm=True)
            response_text = f"🗑️ **Event #{request.target_id} permanently cancelled.**" if res['success'] else f"❌ {res.get('error')}"
            agent_used = "chronos"
        else:
            response_text = f"❌ Unknown action {request.action}"
            agent_used = "orchestrator"

        return ChatResponse(
            response=response_text,
            agent_used=agent_used,
            intent="system",
            confidence=1.0,
            timestamp=datetime.utcnow()
        )
    except Exception as e:
        log.error(f"❌ Confirm endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agents")
async def list_agents():
    """List all available agents and their status."""
    return {
        "agents": orchestrator.get_agent_status(),
        "timestamp": datetime.utcnow().isoformat(),
    }
