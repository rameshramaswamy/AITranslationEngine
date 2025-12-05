import os
from pydantic_settings import BaseSettings
from pydantic import Field, SecretStr

class BackendSettings(BaseSettings):
    # App Config
    APP_NAME: str = "PolyScribe Enterprise"
    ENV: str = Field(default="production", env="ENV")
    
    # Security
    API_AUTH_TOKEN: SecretStr = Field(..., env="API_AUTH_TOKEN") # Required for API access
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_MIME_TYPES: list[str] = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]

    # Redis (Queue)
    REDIS_URL: str = Field(..., env="REDIS_URL")

    # Storage (S3 / MinIO)
    S3_ENDPOINT_URL: str = Field(..., env="S3_ENDPOINT_URL")
    AWS_ACCESS_KEY_ID: str = Field(..., env="AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY: SecretStr = Field(..., env="AWS_SECRET_ACCESS_KEY")
    S3_BUCKET_NAME: str = "polyscribe-uploads"

    # Worker Config
    TASK_QUEUE_NAME: str = "translations"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = BackendSettings()