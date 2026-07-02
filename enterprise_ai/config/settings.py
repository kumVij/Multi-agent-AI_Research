# config/settings.py — all config via pydantic settings
import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Centralised application configuration loaded from environment variables."""

    # ── API Keys ──────────────────────────────────────────────────────────────
    groq_api_key: str = ""
    api_secret_key: str = ""

    # ── Model ─────────────────────────────────────────────────────────────────
    default_model: str = "llama-3.3-70b-versatile"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    llm_temperature: float = 0.3

    # ── RAG ───────────────────────────────────────────────────────────────────
    chroma_persist_dir: str = "chroma_db"
    embedding_model: str = "all-MiniLM-L6-v2"
    docs_dir: str = "docs"

    # ── Application ───────────────────────────────────────────────────────────
    log_level: str = "INFO"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_version: str = "1.1.0"
    
    cors_origins: str = "*"  # Comma-separated or "*"
    api_rate_limit: str = "5/minute"
    max_topic_length: int = 500
    
    redis_url: str = "redis://localhost:6379"
    database_url: str = "sqlite:///enterprise_ai.db"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    # ── Derived helpers ───────────────────────────────────────────────────────
    @property
    def groq_llm_config(self) -> dict:
        """AutoGen-compatible LLM config list."""
        return {
            "config_list": [
                {
                    "model": self.default_model,
                    "api_key": self.groq_api_key,
                    "base_url": self.groq_base_url,
                    "api_type": "openai",
                }
            ],
            "temperature": self.llm_temperature,
        }

    def validate_required(self) -> None:
        """Validates that critical configurations/secrets are present."""
        if not self.groq_api_key:
            raise ValueError("GROQ_API_KEY environment variable is not set. Please check your config.")


settings = Settings()