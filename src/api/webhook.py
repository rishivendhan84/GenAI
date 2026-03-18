"""Shopify webhook handlers for real-time content updates."""

import hmac
import hashlib

from fastapi import APIRouter, Request, HTTPException

from src.shopify.cache import invalidate_cache
from src.utils.logger import logger
from src.config import settings

router = APIRouter(tags=["webhooks"])


async def _verify_shopify_webhook(request: Request) -> bool:
    """Verify Shopify webhook HMAC signature."""
    hmac_header = request.headers.get("X-Shopify-Hmac-Sha256", "")
    if not hmac_header or not settings.ADMIN_API_KEY:
        return False

    body = await request.body()
    computed = hmac.new(
        settings.ADMIN_API_KEY.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(computed, hmac_header)


@router.post("/products/update")
async def product_update(request: Request):
    """Handle Shopify product update webhook — invalidate product cache."""
    if not await _verify_shopify_webhook(request):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    body = await request.json()
    product_id = body.get("id", "unknown")
    handle = body.get("handle", "unknown")

    # Invalidate cached product data
    await invalidate_cache(f"storefront:product:{handle}")
    await invalidate_cache("storefront:products:*")
    await invalidate_cache("storefront:collections")

    logger.info(f"Product cache invalidated for {handle} (ID: {product_id})")
    return {"status": "ok"}


@router.post("/products/create")
async def product_create(request: Request):
    """Handle new product creation — invalidate collection caches."""
    if not await _verify_shopify_webhook(request):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    await invalidate_cache("storefront:products:*")
    await invalidate_cache("storefront:collections")
    logger.info("Product caches invalidated (new product created)")
    return {"status": "ok"}


@router.post("/orders/updated")
async def order_update(request: Request):
    """Handle order update webhook — invalidate order cache."""
    if not await _verify_shopify_webhook(request):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    body = await request.json()
    order_name = body.get("name", "unknown")

    await invalidate_cache(f"admin:order:{order_name}")
    logger.info(f"Order cache invalidated for {order_name}")
    return {"status": "ok"}
