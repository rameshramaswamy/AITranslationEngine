import os
from pydantic_settings import BaseSettings
from pydantic import Field, SecretStr

class PersistenceSettings(BaseSettings):
    # SQL Database (PostgreSQL)
    DATABASE_URL: str = Field(..., env="DATABASE_URL") # postgresql://user:pass@localhost:5432/polyscribe
    
    # Vector Database (Pinecone / PGVector)
    VECTOR_STORE_TYPE: str = "pgvector" # or "pinecone"
    OPENAI_API_KEY: SecretStr = Field(..., env="OPENAI_API_KEY")
    # "openai" or "local"
    EMBEDDING_PROVIDER: str = "openai" 
    # Path to local model (or HuggingFace ID)
    LOCAL_EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
        
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = PersistenceSettings()