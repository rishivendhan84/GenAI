"""Chat endpoints — streaming (SSE) and non-streaming."""

import json
import time
import uuid

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.chains.router_chain import route_and_execute, route_and_execute_stream
from src.memory.session import get_session_history, save_turn
from src.utils.sanitize import sanitize_input, is_injection_attempt
from src.utils.tokens import count_tokens
from src.utils.logger import logger
from src.config import settings

router = APIRouter(tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))


class ChatResponse(BaseModel):
    response: str
    session_id: str


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """SSE streaming endpoint — token-by-token like ChatGPT."""
    # Sanitize input
    sanitized = sanitize_input(req.message)
    if not sanitized:
        raise HTTPException(status_code=400, detail="Empty message after sanitization.")

    # Log injection attempts (but still process the sanitized version)
    if is_injection_attempt(req.message):
        logger.warning(f"Injection attempt detected from session {req.session_id}")

    # Token limit check
    if count_tokens(sanitized) > settings.MAX_INPUT_TOKENS:
        raise HTTPException(status_code=400, detail="Message too long. Please keep it shorter.")

    history = await get_session_history(req.session_id)

    async def generate():
        full_response = ""
        try:
            async for token in route_and_execute_stream(sanitized, history):
                full_response += token
                yield f"data: {json.dumps({'token': token})}\n\n"
            yield "data: [DONE]\n\n"
            await save_turn(req.session_id, sanitized, full_response)
        except Exception as e:
            logger.error(f"Stream error: {e}")
            error_msg = (
                "I'm sorry, I encountered an issue processing your request. "
                "Please try again or contact us at haircompounds.com/pages/contact-hc"
            )
            yield f"data: {json.dumps({'token': error_msg})}\n\n"
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Session-Id": req.session_id,
        },
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Non-streaming endpoint — full response."""
    sanitized = sanitize_input(req.message)
    if not sanitized:
        raise HTTPException(status_code=400, detail="Empty message after sanitization.")

    if is_injection_attempt(req.message):
        logger.warning(f"Injection attempt detected from session {req.session_id}")

    if count_tokens(sanitized) > settings.MAX_INPUT_TOKENS:
        raise HTTPException(status_code=400, detail="Message too long.")

    history = await get_session_history(req.session_id)

    try:
        start = time.time()
        response = await route_and_execute(sanitized, history)
        latency = time.time() - start
        logger.info(f"Chat response in {latency:.2f}s for session {req.session_id}")
        await save_turn(req.session_id, sanitized, response)
        return ChatResponse(response=response, session_id=req.session_id)
    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(
            status_code=500,
            detail="Something went wrong. Please try again.",
        )
