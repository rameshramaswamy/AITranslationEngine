import os
from pydantic_settings import BaseSettings
from pydantic import Field, SecretStr
from typing import Literal

class Settings(BaseSettings):
    # Security: SecretStr prevents keys from leaking in logs
    OPENAI_API_KEY: SecretStr = Field(..., env="OPENAI_API_KEY")
    ANTHROPIC_API_KEY: SecretStr | None = Field(default=None, env="ANTHROPIC_API_KEY")

    # Environment Context
    ENV: Literal["development", "production", "testing"] = "development"
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Model Strategy
    MODEL_TRANSLATOR: str = "gpt-4o"
    MODEL_EDITOR: str = "gpt-4o"
    MODEL_EVALUATOR: str = "gpt-4o"

    # Processing Limits
    CHUNK_SIZE: int = 2500
    CHUNK_OVERLAP: int = 200
    MAX_RETRIES: int = 3
    MIN_QUALITY_SCORE: int = 85
    
    # Retry Backoff (Seconds)
    RETRY_MIN_WAIT: int = 2
    RETRY_MAX_WAIT: int = 10

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# Singleton instance
settings = Settings()