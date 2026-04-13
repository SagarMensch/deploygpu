"""
PharmaOps Intelligence -- Configuration
Loads settings from .env file with validation.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    # --- App ---
    app_env: str = Field(default="production", alias="APP_ENV")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    # --- PostgreSQL ---
    database_url: str = Field(..., alias="DATABASE_URL")

    # --- Neo4j ---
    neo4j_uri: str = Field(..., alias="NEO4J_URI")
    neo4j_username: str = Field(..., alias="NEO4J_USERNAME")
    neo4j_password: str = Field(..., alias="NEO4J_PASSWORD")
    neo4j_database: str = Field(default="neo4j", alias="NEO4J_DATABASE")

    # --- LLM (Qwen3 via llama.cpp) ---
    llamacpp_url: str = Field(..., alias="LLAMACPP_URL")
    llm_model: str = Field(default="qwen3-14b", alias="LLM_MODEL")
    llm_temperature: float = Field(default=0.1, alias="LLM_TEMPERATURE")
    llm_max_tokens: int = Field(default=2000, alias="LLM_MAX_TOKENS")

    # --- OpenSearch ---
    opensearch_url: str = Field(..., alias="OPENSEARCH_URL")
    opensearch_user: str = Field(default="admin", alias="OPENSEARCH_USER")
    opensearch_password: str = Field(default="admin", alias="OPENSEARCH_PASSWORD")
    opensearch_index_chunks: str = Field(default="pharmaops-chunks", alias="OPENSEARCH_INDEX_CHUNKS")
    opensearch_index_meta: str = Field(default="pharmaops-metadata", alias="OPENSEARCH_INDEX_META")

    # --- Ollama (Embeddings) ---
    ollama_url: str = Field(..., alias="OLLAMA_URL")
    embedding_model: str = Field(default="nomic-embed-text", alias="EMBEDDING_MODEL")
    embedding_dim: int = Field(default=768, alias="EMBEDDING_DIM")

    # --- Auth ---
    api_key: str = Field(..., alias="API_KEY")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
