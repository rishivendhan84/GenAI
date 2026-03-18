"""Redis caching wrapper for Shopify API responses."""

import json

import redis.asyncio as aioredis

from src.config import settings
from src.utils.logger import logger


_redis_client: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Get or create Redis connection (lazy singleton)."""
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
        )
    return _redis_client


async def cached_call(key: str, ttl_seconds: int, fetch_fn):
    """Generic cache wrapper. Returns cached data or fetches fresh.

    TTL strategy:
      Products / collections → 300s (5 min)
      Orders / fulfillments  →  60s (1 min)
      Inventory levels       →  30s
    """
    try:
        redis = await get_redis()
        cached = await redis.get(key)
        if cached:
            logger.debug(f"Cache HIT: {key}")
            return json.loads(cached)
    except Exception as e:
        logger.warning(f"Redis cache read failed: {e}")

    # Cache miss or error — fetch fresh
    result = await fetch_fn()

    try:
        redis = await get_redis()
        await redis.setex(key, ttl_seconds, json.dumps(result, default=str))
        logger.debug(f"Cache SET: {key} (TTL={ttl_seconds}s)")
    except Exception as e:
        logger.warning(f"Redis cache write failed: {e}")

    return result


async def invalidate_cache(pattern: str) -> int:
    """Invalidate cache entries matching a pattern."""
    try:
        redis = await get_redis()
        keys = []
        async for key in redis.scan_iter(match=pattern):
            keys.append(key)
        if keys:
            await redis.delete(*keys)
        logger.info(f"Invalidated {len(keys)} cache entries matching '{pattern}'")
        return len(keys)
    except Exception as e:
        logger.warning(f"Cache invalidation failed: {e}")
        return 0
