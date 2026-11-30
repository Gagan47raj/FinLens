"""Application configuration.

All configuration is loaded from environment variables via pydantic-settings.
Never hardcode secrets. Defaults are safe for local development only.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings.

    Environment variables are read from a `.env` file if present, otherwise
    from the OS environment. Values set in the environment take precedence.
    """

    # ---- Application ----
    APP_NAME: str = "FinLens AI"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = Field(default="development", description="deployment environment")
    DEBUG: bool = Field(default=True, description="enable debug mode")
    API_V1_STR: str = "/api/v1"

    # ---- Server ----
    HOST: str = Field(default="0.0.0.0", description="bind host")
    PORT: int = Field(default=8000, description="bind port")

    # ---- CORS ----
    BACKEND_CORS_ORIGINS: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        description="comma-separated list of allowed CORS origins",
    )

    # ---- MongoDB ----
    MONGODB_URL: str = Field(
        default="mongodb://localhost:27017",
        description="MongoDB connection URI",
    )
    MONGODB_DB_NAME: str = Field(
        default="finlens_ai",
        description="MongoDB database name",
    )

    # ---- ChromaDB (vector DB) ----
    CHROMA_HOST: str = Field(default="localhost", description="ChromaDB host")
    CHROMA_PORT: int = Field(default=8001, description="ChromaDB port")

    # ---- LLM Provider ----
    LLM_PROVIDER: str = Field(
        default="ollama",
        description="LLM provider: ollama or cloud",
    )
    LLM_MODEL: str = Field(default="llama3.2", description="default LLM model")
    OLLAMA_BASE_URL: str = Field(
        default="http://localhost:11434",
        description="Ollama base URL",
    )
    CLOUD_LLM_API_KEY: str | None = Field(
        default=None,
        description="cloud LLM API key (never logged)",
    )
    CLOUD_LLM_BASE_URL: str | None = Field(
        default=None,
        description="cloud LLM base URL",
    )

    # ---- Embeddings ----
    EMBEDDING_MODEL: str = Field(
        default="nomic-embed-text",
        description="embedding model name",
    )
    EMBEDDING_PROVIDER: str = Field(
        default="ollama",
        description="embedding provider: ollama or cloud",
    )

    # ---- Security ----
    SECRET_KEY: str = Field(
        default="dev-secret-change-in-production",
        description="application secret key",
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30,
        description="access token expiry in minutes",
    )

    # ---- Rate limiting ----
    RATE_LIMIT_ENABLED: bool = Field(default=False, description="enable rate limiting")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()


settings = get_settings()
