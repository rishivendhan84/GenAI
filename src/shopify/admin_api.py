"""Shopify Admin API — orders, customers, inventory (GraphQL).

SECURITY: This module uses the Admin API key which must NEVER be exposed to clients.
All order lookups require email verification.
"""

import httpx

from src.config import settings
from src.shopify.cache import cached_call
from src.utils.logger import logger


ADMIN_URL = f"https://{settings.SHOPIFY_STORE}.myshopify.com/admin/api/2024-10/graphql.json"
HEADERS = {
    "X-Shopify-Access-Token": settings.ADMIN_API_KEY,
    "Content-Type": "application/json",
}


async def _admin_graphql(query: str, variables: dict | None = None) -> dict:
    """Execute a GraphQL request against the Admin API."""
    payload = {"query": query}
    if variables:
        payload["variables"] = variables

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            ADMIN_URL,
            json=payload,
            headers=HEADERS,
            timeout=10.0,
        )
        resp.raise_for_status()
        data = resp.json()

        if "errors" in data:
            logger.error(f"Admin API errors: {data['errors']}")
            return {}

        return data.get("data", {})


async def lookup_order(order_number: str, email: str) -> dict | None:
    """Order lookup with mandatory email verification.

    Returns order data only if email matches. Never returns order data
    without verification — this is a security requirement.
    """

    async def _fetch():
        graphql = """
        query ($query: String!) {
          orders(first: 1, query: $query) {
            edges { node {
              name, email, createdAt,
              displayFinancialStatus, displayFulfillmentStatus,
              totalPriceSet { shopMoney { amount currencyCode } },
              lineItems(first: 10) { edges { node { title, quantity } } },
              fulfillments(first: 5) {
                trackingInfo { number url company }
                status
              }
            }}
          }
        }
        """
        data = await _admin_graphql(graphql, {"query": f"name:{order_number}"})
        orders = data.get("orders", {}).get("edges", [])
        if not orders:
            return None
        return orders[0]["node"]

    cache_key = f"admin:order:{order_number}"
    order = await cached_call(cache_key, 60, _fetch)  # 1-min cache

    if not order:
        return None

    # SECURITY: email must match before returning ANY order data
    if order.get("email", "").lower() != email.lower():
        logger.warning(f"Order lookup email mismatch for {order_number}")
        return None

    return order


async def check_inventory(product_id: str) -> dict | None:
    """Real-time inventory levels for a product."""

    async def _fetch():
        graphql = """
        query ($id: ID!) {
          product(id: $id) {
            variants(first: 50) { edges { node {
              id, title, inventoryQuantity, availableForSale
            }}}
          }
        }
        """
        data = await _admin_graphql(graphql, {"id": product_id})
        return data.get("product")

    cache_key = f"admin:inventory:{product_id}"
    return await cached_call(cache_key, 30, _fetch)  # 30-sec cache


def format_order_status(order: dict) -> str:
    """Format order data into a human-readable status message."""
    name = order.get("name", "")
    financial = order.get("displayFinancialStatus", "Unknown")
    fulfillment = order.get("displayFulfillmentStatus", "Unknown")
    total = order.get("totalPriceSet", {}).get("shopMoney", {})
    total_str = f"${total.get('amount', 'N/A')} {total.get('currencyCode', '')}"

    items = []
    for edge in order.get("lineItems", {}).get("edges", []):
        node = edge["node"]
        items.append(f"  - {node['title']} (qty: {node['quantity']})")

    tracking_lines = []
    for ful in order.get("fulfillments", []):
        for info in ful.get("trackingInfo", []):
            company = info.get("company", "")
            number = info.get("number", "")
            url = info.get("url", "")
            tracking_lines.append(f"  - {company}: {number}" + (f" ({url})" if url else ""))

    result = (
        f"Order {name}\n"
        f"Status: {financial} / {fulfillment}\n"
        f"Total: {total_str}\n"
        f"Items:\n" + "\n".join(items)
    )
    if tracking_lines:
        result += "\nTracking:\n" + "\n".join(tracking_lines)

    return result
