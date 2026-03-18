"""Admin endpoints — knowledge base management, status, re-ingestion."""

from fastapi import APIRouter, HTTPException, Depends

from src.vectorstore.ingest import ingest_knowledge_base
from src.shopify.cache import invalidate_cache
from src.utils.logger import logger
from src.config import settings

router = APIRouter(tags=["admin"])


def _require_dev_environment():
    """Simple guard: admin endpoints only accessible in dev/staging."""
    if settings.is_production:
        raise HTTPException(
            status_code=403,
            detail="Admin endpoints disabled in production. Use CI/CD.",
        )


@router.get("/status")
async def status():
    """System status check."""
    return {
        "environment": settings.ENVIRONMENT,
        "primary_model": settings.PRIMARY_MODEL,
        "fallback_model": settings.FALLBACK_MODEL,
    }


@router.post("/ingest")
async def trigger_ingest(env_check=Depends(_require_dev_environment)):
    """Trigger full knowledge base re-ingestion."""
    try:
        logger.info("Admin: Starting knowledge base re-ingestion")
        await ingest_knowledge_base()
        logger.info("Admin: Knowledge base re-ingestion complete")
        return {"status": "ok", "message": "Knowledge base re-ingested successfully"}
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cache/clear")
async def clear_cache(env_check=Depends(_require_dev_environment)):
    """Clear all Redis caches."""
    count = await invalidate_cache("*")
    logger.info(f"Admin: Cleared {count} cache entries")
    return {"status": "ok", "cleared": count}
