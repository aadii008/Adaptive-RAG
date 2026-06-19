from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    
    LLM_PROVIDER: Literal["openai", "gemini", "groq"] = "gemini"

    OPENAI_API_KEY: str | None = None
    GOOGLE_API_KEY: str | None = None
    GROQ_API_KEY: str | None = None
    TAVILY_API_KEY: str | None = None

    OPENAI_LLM_MODEL: str = "gpt-4o"
    OPENAI_EMBED_MODEL: str = "text-embedding-3-small"

    GEMINI_LLM_MODEL: str = "gemini-3.1-flash-lite"
    GEMINI_EMBED_MODEL: str = "models/gemini-embedding-001"

    GROQ_LLM_MODEL: str = "llama-3.3-70b-versatile"

    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    CHROMA_PERSIST_DIR: str = "./chroma_store"
    CHROMA_DOCS_COLLECTION: str = "documents"

    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "adaptive_rag"

    TOP_K: int = 4
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 150

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()