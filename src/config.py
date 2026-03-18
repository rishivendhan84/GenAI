"""Application configuration using Pydantic BaseSettings."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """All application settings loaded from environment variables."""

    # LLM APIs
    GOOGLE_API_KEY: str = Field(default="", description="Google Gemini API key")
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key for embeddings")
    ANTHROPIC_API_KEY: str = Field(default="", description="Anthropic API key (fallback LLM)")

    # Shopify
    SHOPIFY_STORE: str = Field(default="hair-compounds")
    STOREFRONT_ACCESS_TOKEN: str = Field(default="")
    ADMIN_API_KEY: str = Field(default="")

    # Database
    DATABASE_URL: str = Field(default="postgresql://user:pass@localhost:5432/hc_chatbot")
    REDIS_URL: str = Field(default="redis://localhost:6379")

    # Observability
    LANGCHAIN_TRACING_V2: bool = Field(default=False)
    LANGCHAIN_API_KEY: str = Field(default="")
    SENTRY_DSN: str = Field(default="")

    # App
    ENVIRONMENT: str = Field(default="development")
    LOG_LEVEL: str = Field(default="INFO")
    CHAT_SESSION_TTL: int = Field(default=1800, description="Session TTL in seconds (30 min)")

    # LLM Config
    PRIMARY_MODEL: str = Field(default="gemini-2.0-flash")
    FALLBACK_MODEL: str = Field(default="claude-haiku-4-5-20251001")
    EMBEDDING_MODEL_DEV: str = Field(default="all-MiniLM-L6-v2")
    EMBEDDING_MODEL_PROD: str = Field(default="text-embedding-3-small")

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = Field(default=20)
    MAX_INPUT_TOKENS: int = Field(default=1000)

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


settings = Settings()
