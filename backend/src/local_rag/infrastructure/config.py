from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOCAL_RAG_", env_file=None)

    data_dir: Path = Path("/data")
    ollama_base_url: str = "http://ollama:11434"
    ollama_embed_model: str = "all-minilm:22m"
    ollama_chat_model: str = "phi3:mini"
    chroma_collection: str = "documents"
    retrieval_top_k: int = 4
    retrieval_min_similarity: float = 0.3

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlite_path(self) -> Path:
        return self.data_dir / "app.db"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def chroma_path(self) -> Path:
        return self.data_dir / "chroma"
