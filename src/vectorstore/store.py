"""Vector store setup — ChromaDB (dev) or pgvector (prod)."""

from langchain_core.vectorstores import VectorStore

from src.config import settings
from src.vectorstore.embeddings import get_embeddings
from src.utils.logger import logger


_vectorstore: VectorStore | None = None


def get_vectorstore() -> VectorStore:
    """Return the vector store singleton (lazy initialized)."""
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore

    embeddings = get_embeddings()

    if settings.is_production:
        from langchain_community.vectorstores import PGVector
        _vectorstore = PGVector(
            connection_string=settings.DATABASE_URL,
            embedding_function=embeddings,
            collection_name="hc_knowledge",
        )
        logger.info("Initialized PGVector (production)")
    else:
        from langchain_community.vectorstores import Chroma
        _vectorstore = Chroma(
            persist_directory="./chroma_db",
            embedding_function=embeddings,
            collection_name="hc_knowledge",
        )
        logger.info("Initialized ChromaDB (development)")

    return _vectorstore


def get_retriever(search_type: str = "similarity", k: int = 5, filter_dict: dict | None = None):
    """Get a retriever from the vector store with optional metadata filtering."""
    store = get_vectorstore()
    search_kwargs = {"k": k}
    if filter_dict:
        search_kwargs["filter"] = filter_dict
    return store.as_retriever(search_type=search_type, search_kwargs=search_kwargs)
