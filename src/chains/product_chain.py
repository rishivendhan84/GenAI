"""Product recommendation and details chain — integrates RAG + Shopify Storefront API."""

import asyncio
from typing import AsyncIterator

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.config import settings
from src.prompts.system_prompt import HC_SYSTEM_PROMPT
from src.prompts.product_prompts import (
    FIND_MY_MATCH_PROMPT, PRODUCT_DETAILS_PROMPT, COLOR_MATCHING_PROMPT,
)
from src.vectorstore.store import get_retriever
from src.shopify.storefront import search_products, format_product_card
from src.memory.session import format_history_for_prompt
from src.utils.logger import logger


def _get_llm(temperature: float = 0.3):
    return ChatGoogleGenerativeAI(
        model=settings.PRIMARY_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=temperature,
    )


def _select_prompt(intent: str) -> str:
    """Select the appropriate product prompt based on sub-intent."""
    if intent == "product_recommendation":
        return FIND_MY_MATCH_PROMPT
    elif intent == "color_matching":
        return COLOR_MATCHING_PROMPT
    else:
        return PRODUCT_DETAILS_PROMPT


def _extract_search_query(message: str) -> str:
    """Extract product search terms from the user message."""
    # Remove common filler words to improve Shopify search
    filler = {"can", "you", "help", "me", "find", "looking", "for", "i", "want",
              "need", "what", "is", "the", "a", "do", "have", "any", "about"}
    words = message.lower().split()
    search_words = [w for w in words if w not in filler and len(w) > 2]
    return " ".join(search_words[:6]) if search_words else message[:50]


async def _fetch_context(question: str) -> tuple[str, str]:
    """Fetch RAG context and Shopify products in parallel."""
    search_query = _extract_search_query(question)

    retriever = get_retriever(
        k=5,
        filter_dict={"type": {"$in": ["guide", "reference", "faq"]}},
    )

    # Run RAG retrieval and Shopify search in parallel
    rag_task = retriever.ainvoke(question)
    shopify_task = search_products(search_query, first=5)

    docs, products = await asyncio.gather(rag_task, shopify_task, return_exceptions=True)

    # Handle RAG results
    if isinstance(docs, Exception):
        logger.error(f"RAG retrieval failed: {docs}")
        context = ""
    else:
        context = "\n\n".join(d.page_content for d in docs) if docs else ""

    # Handle Shopify results
    if isinstance(products, Exception):
        logger.error(f"Shopify search failed: {products}")
        products_text = "Product data temporarily unavailable."
    elif products:
        products_text = "\n\n".join(format_product_card(p) for p in products)
    else:
        products_text = "No matching products found."

    return context, products_text


async def product_answer(question: str, history: list[dict], intent: str) -> str:
    """Product chain (non-streaming): RAG + Shopify → LLM."""
    context, products_text = await _fetch_context(question)

    template = _select_prompt(intent)
    prompt = ChatPromptTemplate.from_messages([
        ("system", HC_SYSTEM_PROMPT),
        ("human", template),
    ])

    llm = _get_llm()
    chain = prompt | llm | StrOutputParser()

    return await chain.ainvoke({
        "context": context,
        "products": products_text,
        "history": format_history_for_prompt(history),
        "question": question,
    })


async def product_answer_stream(
    question: str, history: list[dict], intent: str
) -> AsyncIterator[str]:
    """Product chain (streaming): RAG + Shopify → LLM stream."""
    context, products_text = await _fetch_context(question)

    template = _select_prompt(intent)
    prompt = ChatPromptTemplate.from_messages([
        ("system", HC_SYSTEM_PROMPT),
        ("human", template),
    ])

    llm = _get_llm()
    chain = prompt | llm | StrOutputParser()

    async for token in chain.astream({
        "context": context,
        "products": products_text,
        "history": format_history_for_prompt(history),
        "question": question,
    }):
        yield token
