"""
AegisQL Configuration — centralized settings via environment variables.
"""

from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # LLM Provider
    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    openrouter_api_key: str = ""
    llm_model: str = "openrouter/auto"

    # Database
    database_path: str = str(Path(__file__).parent / "aegisql.db")

    # Pipeline
    max_retries: int = 3
    max_rows: int = 100
    query_timeout_seconds: int = 10
    confidence_threshold: int = 40

    # Redis (session memory)
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0

    # API
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    model_config = {
        "env_file": str(Path(__file__).parent / ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
