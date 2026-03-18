"""Order lookup and tracking chain — integrates with Shopify Admin API."""

import re
from typing import AsyncIterator

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.config import settings
from src.prompts.system_prompt import HC_SYSTEM_PROMPT
from src.prompts.support_prompts import ORDER_STATUS_PROMPT
from src.shopify.admin_api import lookup_order, format_order_status
from src.memory.session import format_history_for_prompt
from src.utils.logger import logger


def _get_llm(temperature: float = 0.2):
    return ChatGoogleGenerativeAI(
        model=settings.PRIMARY_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=temperature,
    )


def _extract_order_number(text: str) -> str | None:
    """Extract order number from text (e.g., #1234, HC-1234, 1234)."""
    patterns = [
        r'#(\d{3,8})',
        r'(?:order\s*(?:number|#|no\.?)?\s*)(\d{3,8})',
        r'HC-?(\d{3,8})',
        r'\b(\d{4,8})\b',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def _extract_email(text: str) -> str | None:
    """Extract email address from text."""
    match = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', text)
    return match.group(0) if match else None


def _find_in_history(history: list[dict], extractor) -> str | None:
    """Search conversation history for a value using an extractor function."""
    for msg in reversed(history):
        result = extractor(msg.get("content", ""))
        if result:
            return result
    return None


async def order_answer(question: str, history: list[dict]) -> str:
    """Order chain (non-streaming): extract order info → Shopify lookup → LLM."""
    # Try to extract order number and email from current message + history
    order_number = _extract_order_number(question) or _find_in_history(history, _extract_order_number)
    email = _extract_email(question) or _find_in_history(history, _extract_email)

    # If missing info, ask for it
    if not order_number and not email:
        return (
            "I'd be happy to help you check on your order! I'll need your "
            "order number and the email address you used when placing the order. "
            "Could you provide those?"
        )
    if not order_number:
        return (
            "Thanks for providing your email! Could you also share your "
            "order number? It usually looks like #1234 and can be found "
            "in your order confirmation email."
        )
    if not email:
        return (
            f"I found order #{order_number}. For security, I'll need to verify "
            "your identity. Could you share the email address you used when "
            "placing this order?"
        )

    # Look up the order
    order = await lookup_order(order_number, email)

    if not order:
        order_data = (
            "No order found matching that order number and email combination. "
            "Please double-check both and try again."
        )
    else:
        order_data = format_order_status(order)

    # Generate response
    prompt = ChatPromptTemplate.from_messages([
        ("system", HC_SYSTEM_PROMPT),
        ("human", ORDER_STATUS_PROMPT),
    ])
    llm = _get_llm()
    chain = prompt | llm | StrOutputParser()

    return await chain.ainvoke({
        "order_data": order_data,
        "history": format_history_for_prompt(history),
        "question": question,
    })


async def order_answer_stream(
    question: str, history: list[dict]
) -> AsyncIterator[str]:
    """Order chain (streaming)."""
    # Same extraction logic
    order_number = _extract_order_number(question) or _find_in_history(history, _extract_order_number)
    email = _extract_email(question) or _find_in_history(history, _extract_email)

    if not order_number and not email:
        msg = (
            "I'd be happy to help you check on your order! I'll need your "
            "order number and the email address you used when placing the order. "
            "Could you provide those?"
        )
        for char in msg:
            yield char
        return

    if not order_number:
        msg = (
            "Thanks for providing your email! Could you also share your "
            "order number? It usually looks like #1234 and can be found "
            "in your order confirmation email."
        )
        for char in msg:
            yield char
        return

    if not email:
        msg = (
            f"I found order #{order_number}. For security, I'll need to verify "
            "your identity. Could you share the email address you used when "
            "placing this order?"
        )
        for char in msg:
            yield char
        return

    order = await lookup_order(order_number, email)

    if not order:
        order_data = (
            "No order found matching that order number and email combination. "
            "Please double-check both and try again."
        )
    else:
        order_data = format_order_status(order)

    prompt = ChatPromptTemplate.from_messages([
        ("system", HC_SYSTEM_PROMPT),
        ("human", ORDER_STATUS_PROMPT),
    ])
    llm = _get_llm()
    chain = prompt | llm | StrOutputParser()

    async for token in chain.astream({
        "order_data": order_data,
        "history": format_history_for_prompt(history),
        "question": question,
    }):
        yield token
