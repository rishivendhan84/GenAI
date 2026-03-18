"""Embedding model setup — switches between dev (local) and prod (OpenAI)."""

from langchain_core.embeddings import Embeddings

from src.config import settings


def get_embeddings() -> Embeddings:
    """Return the appropriate embedding model based on environment."""
    if settings.is_production:
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL_PROD,
            openai_api_key=settings.OPENAI_API_KEY,
        )
    else:
        from langchain_community.embeddings import HuggingFaceEmbeddings
        return HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL_DEV,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
