from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "college-rag-chatbot"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    database_url: str = "sqlite:///./college_rag.db"
    jwt_secret: str = "change_me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    admin_invite_code: str = "ADMIN_CAMPUS_SECRET_2026"

    chroma_persist_directory: str = str(BASE_DIR / "chroma_db")
    chroma_collection_name: str = "college_documents"

    gemini_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""
    default_llm_provider: str = "gemini"
    default_embedding_provider: str = "sentence_transformers"

    rag_top_k: int = 4
    rag_relevance_threshold: float = 0.65
    rag_chunk_size: int = 600
    rag_chunk_overlap: int = 120

    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"), extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
