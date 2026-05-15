from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    es_host: str = "localhost"
    es_port: int = 9200
    es_index: str = "legal_documents"
    es_user: str = "elastic"
    es_password: str = "changeme"

    vllm_base_url: str = "http://localhost:8000/v1"
    vllm_model: str = "Qwen/Qwen2.5-32B-Instruct"

    embedding_model: str = "BAAI/bge-m3"
    embedding_dim: int = 1024

    upload_dir: Path = Path(__file__).resolve().parent.parent.parent / "uploads"

    chunk_max_length: int = 1000
    chunk_overlap: int = 200
    top_k: int = 5

    model_config = {"env_prefix": "LEGAL_RAG_"}


settings = Settings()
