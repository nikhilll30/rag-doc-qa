from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str = ""

    # Chunking
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Embedding
    embedding_model: str = "all-MiniLM-L6-v2"

    # Vector store
    chroma_persist_dir: str = "./chroma_db"
    chroma_collection_name: str = "documents"

    # Retrieval
    max_retrieval_k: int = 5
    semantic_weight: float = 0.7
    keyword_weight: float = 0.3

    # LLM
    llm_model: str = "claude-sonnet-4-20250514"
    llm_temperature: float = 0

    # File storage
    upload_dir: str = "./data"

    model_config = {"env_file": ".env"}


settings = Settings()
