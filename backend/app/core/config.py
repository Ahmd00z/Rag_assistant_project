from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]  # .../backend


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Vector store (copied from the notebook's data/chroma_db)
    vector_store_dir: str = "data/vector_store"
    collection_name: str = "french_campaign_rag"

    # Models
    embed_model_name: str = "intfloat/multilingual-e5-small"
    llm_model_name: str = "qwen2.5:3b"
    ollama_host: str = "http://localhost:11434"

    # Retrieval
    top_k: int = 3
    candidate_pool_size: int = 15
    chapter_boost_delta: float = 0.03

    # Generation
    temperature: float = 0.1
    repeat_penalty: float = 1.15
    num_ctx: int = 4096

    # App
    frontend_origins: str = "http://localhost:8501,http://localhost:7860"
    log_level: str = "INFO"

    @property
    def vector_store_path(self) -> Path:
        path = Path(self.vector_store_dir)
        return path if path.is_absolute() else BASE_DIR / path

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.frontend_origins.split(",") if o.strip()]


settings = Settings()
