"""
AetherFlow — AI Client (OpenRouter)
Centralized async client for making LLM generation requests.
"""

import json
import os
import httpx
from typing import Optional
from app.config import get_settings
from app.utils.logger import get_logger

try:
    import vertexai
    from vertexai.generative_models import GenerativeModel, Tool, GoogleSearchRetrieval
    from vertexai.language_models import TextEmbeddingModel
    from google.auth import default
except ImportError:
    vertexai = None
    TextEmbeddingModel = None

log = get_logger(__name__)
settings = get_settings()
_VERTEX_READY = False


def _ensure_vertex_initialized() -> bool:
    """Initialize Vertex AI once, inferring project ID from Cloud Run credentials when possible."""
    global _VERTEX_READY

    if _VERTEX_READY:
        return True
    if not (settings.USE_VERTEX_AI and vertexai):
        return False

    try:
        project_id = settings.VERTEX_PROJECT_ID or os.getenv("GOOGLE_CLOUD_PROJECT")
        if not project_id:
            _, discovered_project = default()
            project_id = discovered_project

        if not project_id:
            log.warning("Vertex AI requested but no Google Cloud project could be resolved.")
            return False

        vertexai.init(project=project_id, location=settings.VERTEX_LOCATION)
        _VERTEX_READY = True
        log.info(f"🚀 Vertex AI initialized (Project: {project_id})")
        return True
    except Exception as exc:
        log.warning(f"Vertex AI initialization unavailable, falling back when needed: {exc}")
        return False

async def generate_response(
    prompt: str, 
    system_prompt: Optional[str] = None, 
    json_mode: bool = False,
    temperature: float = settings.AGENT_TEMPERATURE,
    image_base64: Optional[str] = None,
    image_mime: Optional[str] = None,
    search_grounding: bool = False
) -> str:
    """Generate a response using either Vertex AI or OpenRouter."""

    if _ensure_vertex_initialized():
        return await _generate_vertex_response(
            prompt, system_prompt, json_mode, temperature, image_base64, image_mime, search_grounding
        )
    else:
        return await _generate_openrouter_response(
            prompt, system_prompt, json_mode, temperature, image_base64, image_mime
        )

async def get_embeddings(text: str) -> list[float]:
    """Generate text embeddings using Vertex AI."""
    if not (settings.USE_VERTEX_AI and TextEmbeddingModel):
        return []
        
    try:
        model = TextEmbeddingModel.from_pretrained("text-embedding-004")
        embeddings = model.get_embeddings([text])
        return embeddings[0].values
    except Exception as e:
        log.error(f"Embedding failed: {e}")
        return []

async def _generate_vertex_response(
    prompt: str,
    system_prompt: Optional[str] = None,
    json_mode: bool = False,
    temperature: float = 0.3,
    image_base64: Optional[str] = None,
    image_mime: Optional[str] = None,
    search_grounding: bool = False
) -> str:
    """Enterprise-grade generation using Google Vertex AI."""
    try:
        tools = []
        if search_grounding:
            tools.append(Tool.from_google_search_retrieval(GoogleSearchRetrieval()))

        model = GenerativeModel(
            settings.VERTEX_MODEL,
            system_instruction=[system_prompt] if system_prompt else None,
            tools=tools
        )

        content_parts = [prompt]
        if image_base64 and image_mime:
            from vertexai.generative_models import Part
            import base64
            image_part = Part.from_data(data=base64.b64decode(image_base64), mime_type=image_mime)
            content_parts.append(image_part)

        response = await model.generate_content_async(
            content_parts,
            generation_config={
                "temperature": temperature,
                "response_mime_type": "application/json" if json_mode else "text/plain"
            }
        )
        return response.text
    except Exception as e:
        log.error(f"Vertex AI request failed: {e}")
        # Fallback to OpenRouter if Vertex fails and key is present
        if settings.OPENROUTER_API_KEY:
            log.info("Falling back to OpenRouter...")
            return await _generate_openrouter_response(prompt, system_prompt, json_mode, temperature, image_base64, image_mime)
        return ""

async def _generate_openrouter_response(
    prompt: str, 
    system_prompt: Optional[str] = None, 
    json_mode: bool = False,
    temperature: float = 0.3,
    image_base64: Optional[str] = None,
    image_mime: Optional[str] = None
) -> str:
    """Generate a response using OpenRouter."""
    if not settings.OPENROUTER_API_KEY:
        log.warning("OPENROUTER_API_KEY not set. Cannot make AI request.")
        return ""

    messages = []
    if system_prompt:
        if json_mode:
            system_prompt += "\n\nIMPORTANT: Return ONLY valid JSON format. Do not use markdown blocks."
        messages.append({"role": "system", "content": system_prompt})
    else:
        if json_mode:
             messages.append({"role": "system", "content": "Return ONLY valid JSON format. Do not use markdown blocks like ```json."})

    if image_base64 and image_mime:
        messages.append({
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:{image_mime};base64,{image_base64}"}}
            ]
        })
    else:
        messages.append({"role": "user", "content": prompt})

    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "Cruxia Workspace"
    }

    model_to_use = settings.OPENROUTER_MODEL
    if image_base64 and "vl" not in model_to_use.lower() and "vision" not in model_to_use.lower() and "gemini" not in model_to_use.lower():
        log.info(f"Dynamically swapping from {model_to_use} to gemini-2.0-flash-lite for Vision support.")
        model_to_use = "google/gemini-2.0-flash-lite-preview-02-05:free"

    payload = {
        "model": model_to_use,
        "messages": messages,
        "temperature": temperature,
    }

    async with httpx.AsyncClient(timeout=settings.AGENT_TIMEOUT_SECONDS) as client:
        try:
            response = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            if "error" in data:
                log.error(f"OpenRouter error: {data['error']}")
                return ""

            try:
                content = data["choices"][0]["message"]["content"]
                if json_mode:
                    content = content.strip()
                    if content.startswith("```json"):
                        content = content[7:]
                    if content.startswith("```"):
                        content = content[3:]
                    if content.endswith("```"):
                        content = content[:-3]
                    content = content.strip()
                    
                return content
            except KeyError as ke:
                log.error(f"Unexpected response format from OpenRouter: {data} -> {ke}")
                return ""

        except Exception as e:
            log.error(f"AI Generation request failed: {str(e)}")
            return ""
