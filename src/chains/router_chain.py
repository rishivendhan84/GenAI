"""Intent classification and routing to specialized chains."""

import asyncio
from typing import AsyncIterator

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.config import settings
from src.prompts.system_prompt import ROUTER_SYSTEM_PROMPT, HC_SYSTEM_PROMPT
from src.prompts.support_prompts import GREETING_PROMPT, ESCALATION_RESPONSE
from src.chains.rag_chain import rag_answer, rag_answer_stream
from src.chains.product_chain import product_answer, product_answer_stream
from src.chains.order_chain import order_answer, order_answer_stream
from src.memory.session import format_history_for_prompt
from src.utils.logger import logger


# Intent → metadata filter mapping for RAG pre-filtering
INTENT_TO_FILTER = {
    "returns_exchanges": {"type": {"$in": ["policy", "faq"]}},
    "pro_access": {"type": {"$in": ["faq", "general"]}},
    "custom_orders": {"type": {"$in": ["custom_order", "guide"]}},
    "color_matching": {"type": {"$in": ["reference", "guide"]}},
    "general_faq": None,  # No filter — search everything
}

# Intents that use the product chain
PRODUCT_INTENTS = {"product_recommendation", "product_details", "checkout_help"}
# Intents that use the order chain
ORDER_INTENTS = {"order_status"}
# Intents that use the RAG chain
RAG_INTENTS = {"returns_exchanges", "pro_access", "custom_orders", "color_matching", "general_faq"}


def _get_router_llm():
    return ChatGoogleGenerativeAI(
        model=settings.PRIMARY_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
        max_output_tokens=20,
    )


async def classify_intent(message: str, history: list[dict]) -> str:
    """Classify user message into one of the defined intents."""
    llm = _get_router_llm()
    prompt = ChatPromptTemplate.from_messages([
        ("system", ROUTER_SYSTEM_PROMPT),
        ("human", "Recent conversation:\n{history}\n\nCustomer message: {message}"),
    ])
    chain = prompt | llm | StrOutputParser()

    try:
        result = await chain.ainvoke({
            "message": message,
            "history": format_history_for_prompt(history, max_turns=3),
        })
        intent = result.strip().lower().replace(" ", "_")
        logger.info(f"Intent classified: '{message[:50]}...' → {intent}")
        return intent
    except Exception as e:
        logger.error(f"Intent classification failed: {e}")
        return "general_faq"  # Safe fallback


async def route_and_execute(message: str, history: list[dict]) -> str:
    """Classify intent and route to the appropriate chain (non-streaming)."""
    intent = await classify_intent(message, history)

    if intent == "greeting_chitchat":
        return await _greeting_response(message)

    if intent == "escalate":
        return ESCALATION_RESPONSE

    if intent in PRODUCT_INTENTS:
        return await product_answer(message, history, intent)

    if intent in ORDER_INTENTS:
        return await order_answer(message, history)

    # Default: RAG chain with optional metadata filter
    metadata_filter = INTENT_TO_FILTER.get(intent)
    return await rag_answer(message, history, metadata_filter=metadata_filter)


async def route_and_execute_stream(
    message: str, history: list[dict]
) -> AsyncIterator[str]:
    """Classify intent and route to the appropriate chain (streaming)."""
    intent = await classify_intent(message, history)

    if intent == "greeting_chitchat":
        response = await _greeting_response(message)
        for char in response:
            yield char
        return

    if intent == "escalate":
        for char in ESCALATION_RESPONSE:
            yield char
        return

    if intent in PRODUCT_INTENTS:
        async for token in product_answer_stream(message, history, intent):
            yield token
        return

    if intent in ORDER_INTENTS:
        async for token in order_answer_stream(message, history):
            yield token
        return

    # Default: RAG chain
    metadata_filter = INTENT_TO_FILTER.get(intent)
    async for token in rag_answer_stream(message, history, metadata_filter=metadata_filter):
        yield token


async def _greeting_response(message: str) -> str:
    """Generate a friendly greeting response (no RAG needed)."""
    llm = ChatGoogleGenerativeAI(
        model=settings.PRIMARY_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0.7,
    )
    prompt = ChatPromptTemplate.from_messages([
        ("system", HC_SYSTEM_PROMPT + "\n\n" + GREETING_PROMPT),
        ("human", "{message}"),
    ])
    chain = prompt | llm | StrOutputParser()
    return await chain.ainvoke({"message": message})
