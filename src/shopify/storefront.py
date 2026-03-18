"""Shopify Storefront API — products, collections, cart (GraphQL)."""

import httpx

from src.config import settings
from src.shopify.cache import cached_call
from src.utils.logger import logger


STOREFRONT_URL = f"https://{settings.SHOPIFY_STORE}.myshopify.com/api/2024-10/graphql.json"
HEADERS = {
    "X-Shopify-Storefront-Access-Token": settings.STOREFRONT_ACCESS_TOKEN,
    "Content-Type": "application/json",
}


async def _graphql_request(query: str, variables: dict | None = None) -> dict:
    """Execute a GraphQL request against the Storefront API."""
    payload = {"query": query}
    if variables:
        payload["variables"] = variables

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            STOREFRONT_URL,
            json=payload,
            headers=HEADERS,
            timeout=10.0,
        )
        resp.raise_for_status()
        data = resp.json()

        if "errors" in data:
            logger.error(f"Storefront API errors: {data['errors']}")
            return {}

        return data.get("data", {})


async def search_products(query: str, first: int = 5) -> list[dict]:
    """Search products by query string. Returns formatted product list."""

    async def _fetch():
        graphql = """
        query ($query: String!, $first: Int!) {
          products(first: $first, query: $query) {
            edges { node {
              id, title, description, handle,
              priceRange { minVariantPrice { amount currencyCode } },
              images(first: 1) { edges { node { url altText } } },
              availableForSale, tags,
              collections(first: 3) { edges { node { title } } }
            }}
          }
        }
        """
        data = await _graphql_request(graphql, {"query": query, "first": first})
        if not data:
            return []
        return [edge["node"] for edge in data.get("products", {}).get("edges", [])]

    cache_key = f"storefront:products:{query}:{first}"
    return await cached_call(cache_key, 300, _fetch)  # 5-min cache


async def get_product_by_handle(handle: str) -> dict | None:
    """Get a single product by its URL handle."""

    async def _fetch():
        graphql = """
        query ($handle: String!) {
          productByHandle(handle: $handle) {
            id, title, description, handle,
            priceRange { minVariantPrice { amount currencyCode } },
            images(first: 5) { edges { node { url altText } } },
            availableForSale, tags,
            variants(first: 20) { edges { node {
              id, title, price { amount currencyCode },
              availableForSale
            }}},
            collections(first: 3) { edges { node { title } } }
          }
        }
        """
        data = await _graphql_request(graphql, {"handle": handle})
        return data.get("productByHandle")

    cache_key = f"storefront:product:{handle}"
    return await cached_call(cache_key, 300, _fetch)


async def get_collections() -> list[dict]:
    """Get all store collections."""

    async def _fetch():
        graphql = """
        query { collections(first: 20) {
          edges { node { id, title, handle, description,
            image { url altText } } }
        }}
        """
        data = await _graphql_request(graphql)
        return [edge["node"] for edge in data.get("collections", {}).get("edges", [])]

    cache_key = "storefront:collections"
    return await cached_call(cache_key, 300, _fetch)


def format_product_card(product: dict) -> str:
    """Format a product into a readable card for LLM context."""
    title = product.get("title", "Unknown")
    price_info = product.get("priceRange", {}).get("minVariantPrice", {})
    price = f"${price_info.get('amount', 'N/A')} {price_info.get('currencyCode', '')}"
    handle = product.get("handle", "")
    available = "In Stock" if product.get("availableForSale") else "Out of Stock"
    description = product.get("description", "")[:200]

    image_url = ""
    images = product.get("images", {}).get("edges", [])
    if images:
        image_url = images[0]["node"].get("url", "")

    return (
        f"**{title}** — {price} ({available})\n"
        f"{description}\n"
        f"View: https://www.haircompounds.com/products/{handle}\n"
        f"{'Image: ' + image_url if image_url else ''}"
    ).strip()
