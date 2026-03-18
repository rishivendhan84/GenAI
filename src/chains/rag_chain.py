"""Main RAG chain with Corrective RAG (CRAG) logic."""

from typing import AsyncIterator

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.config import settings
from src.prompts.system_prompt import HC_SYSTEM_PROMPT, RETRIEVAL_EVAL_PROMPT
from src.prompts.support_prompts import (
    RETURNS_PROMPT, PRO_ACCESS_PROMPT, CUSTOM_ORDERS_PROMPT,
    GENERAL_FAQ_PROMPT, 
    # COLOR_MATCHING_PROMPT,
)
from src.vectorstore.store import get_retriever
from src.memory.session import format_history_for_prompt
from src.utils.logger import logger


def _get_llm(temperature: float = 0):
    return ChatGoogleGenerativeAI(
        model=settings.PRIMARY_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=temperature,
    )


async def _retrieve_documents(question: str, metadata_filter: dict | None = None) -> str:
    """Retrieve relevant documents from the vector store."""
    retriever = get_retriever(k=5, filter_dict=metadata_filter)
    docs = await retriever.ainvoke(question)
    return "\n\n".join(d.page_content for d in docs) if docs else ""


async def _evaluate_retrieval(question: str, doc_text: str) -> str:
    """CRAG: Evaluate retrieval quality — returns 'correct', 'ambiguous', or 'incorrect'."""
    llm = _get_llm()
    prompt = ChatPromptTemplate.from_template(RETRIEVAL_EVAL_PROMPT)
    chain = prompt | llm | StrOutputParser()

    try:
        result = await chain.ainvoke({
            "documents": doc_text[:2000],
            "question": question,
        })
        evaluation = result.strip().lower()
        logger.info(f"CRAG evaluation: {evaluation}")
        return evaluation
    except Exception as e:
        logger.error(f"CRAG evaluation failed: {e}")
        return "correct"  # Optimistic fallback


async def _corrective_retrieve(question: str, doc_text: str, evaluation: str) -> str:
    """Apply corrective action based on CRAG evaluation."""
    if "correct" in evaluation:
        return doc_text

    if "ambiguous" in evaluation:
        llm = _get_llm()
        refine_prompt = ChatPromptTemplate.from_template(
            "Extract ONLY the parts relevant to this question: {question}\n\n"
            "Documents:\n{documents}"
        )
        chain = refine_prompt | llm | StrOutputParser()
        return await chain.ainvoke({"question": question, "documents": doc_text})

    # incorrect — broaden search (no metadata filter, increase k)
    broad_retriever = get_retriever(k=8, filter_dict=None)
    broad_docs = await broad_retriever.ainvoke(question)
    if broad_docs:
        return "\n\n".join(d.page_content for d in broad_docs)
    return "No relevant information found in our knowledge base."


def _select_prompt_template(metadata_filter: dict | None) -> str:
    """Select the appropriate prompt template based on the filter/intent."""
    if metadata_filter is None:
        return GENERAL_FAQ_PROMPT

    filter_types = metadata_filter.get("type", {}).get("$in", [])

    if "policy" in filter_types:
        return RETURNS_PROMPT
    if "custom_order" in filter_types:
        return CUSTOM_ORDERS_PROMPT
    # if "reference" in filter_types:
    #     return COLOR_MATCHING_PROMPT

    return GENERAL_FAQ_PROMPT


async def rag_answer(
    question: str,
    history: list[dict],
    metadata_filter: dict | None = None,
) -> str:
    """Full Corrective RAG pipeline (non-streaming)."""
    # Step 1: Retrieve
    doc_text = await _retrieve_documents(question, metadata_filter)

    if not doc_text:
        doc_text = await _retrieve_documents(question, metadata_filter=None)

    # Step 2: CRAG evaluation
    if doc_text:
        evaluation = await _evaluate_retrieval(question, doc_text)
        context = await _corrective_retrieve(question, doc_text, evaluation)
    else:
        context = "No relevant information found in our knowledge base."

    # Step 3: Generate
    template = _select_prompt_template(metadata_filter)
    prompt = ChatPromptTemplate.from_messages([
        ("system", HC_SYSTEM_PROMPT),
        ("human", template),
    ])

    llm = _get_llm(temperature=0.3)
    chain = prompt | llm | StrOutputParser()

    return await chain.ainvoke({
        "context": context,
        "history": format_history_for_prompt(history),
        "question": question,
    })


async def rag_answer_stream(
    question: str,
    history: list[dict],
    metadata_filter: dict | None = None,
) -> AsyncIterator[str]:
    """Full Corrective RAG pipeline (streaming)."""
    # Step 1 & 2: Retrieve + CRAG
    doc_text = await _retrieve_documents(question, metadata_filter)
    if not doc_text:
        doc_text = await _retrieve_documents(question, metadata_filter=None)

    if doc_text:
        evaluation = await _evaluate_retrieval(question, doc_text)
        context = await _corrective_retrieve(question, doc_text, evaluation)
    else:
        context = "No relevant information found in our knowledge base."

    # Step 3: Stream generation
    template = _select_prompt_template(metadata_filter)
    prompt = ChatPromptTemplate.from_messages([
        ("system", HC_SYSTEM_PROMPT),
        ("human", template),
    ])

    llm = _get_llm(temperature=0.3)
    chain = prompt | llm | StrOutputParser()

    async for token in chain.astream({
        "context": context,
        "history": format_history_for_prompt(history),
        "question": question,
    }):
        yield token
