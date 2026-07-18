from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central app configuration, loaded from environment variables / .env"""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AI Document Intelligence API"
    environment: str = "development"

    jwt_secret: str = "insecure-dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    database_url: str = "postgresql://postgres:postgres@localhost:5432/ai_doc_intel"

    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 3600

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "documents"

    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dim: int = 768

    chunk_size: int = 800
    chunk_overlap: int = 100
    top_k_results: int = 4


@lru_cache
def get_settings() -> Settings:
    return Settings()
