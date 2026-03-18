"""Redis-backed conversation history (per session_id)."""

import json

import redis.asyncio as aioredis

from src.config import settings
from src.utils.logger import logger


_redis_client: aioredis.Redis | None = None


async def _get_redis() -> aioredis.Redis:
    """Get or create Redis connection."""
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
        )
    return _redis_client


async def get_session_history(session_id: str) -> list[dict]:
    """Retrieve conversation history for a session."""
    try:
        redis = await _get_redis()
        raw = await redis.get(f"chat:{session_id}")
        return json.loads(raw) if raw else []
    except Exception as e:
        logger.warning(f"Failed to load session history: {e}")
        return []


async def save_turn(session_id: str, user_msg: str, ai_msg: str) -> None:
    """Save a conversation turn (user + assistant) to session history."""
    try:
        history = await get_session_history(session_id)
        history.append({"role": "user", "content": user_msg})
        history.append({"role": "assistant", "content": ai_msg})
        # Keep last 20 turns max (40 messages) to prevent context overflow
        history = history[-40:]

        redis = await _get_redis()
        await redis.setex(
            f"chat:{session_id}",
            settings.CHAT_SESSION_TTL,
            json.dumps(history),
        )
    except Exception as e:
        logger.error(f"Failed to save session turn: {e}")


async def clear_session(session_id: str) -> None:
    """Clear conversation history for a session."""
    try:
        redis = await _get_redis()
        await redis.delete(f"chat:{session_id}")
    except Exception as e:
        logger.warning(f"Failed to clear session: {e}")


def format_history_for_prompt(history: list[dict], max_turns: int = 10) -> str:
    """Format conversation history as a string for prompt injection."""
    recent = history[-(max_turns * 2):]
    lines = []
    for msg in recent:
        role = "Customer" if msg["role"] == "user" else "Assistant"
        lines.append(f"{role}: {msg['content']}")
    return "\n".join(lines)
