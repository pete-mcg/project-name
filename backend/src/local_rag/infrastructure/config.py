from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LOCAL_RAG_", env_file=None)

    data_dir: Path = Path("/data")
    ollama_base_url: str = "http://ollama:11434"
    ollama_embed_model: str = "all-minilm:22m"
    chroma_collection: str = "documents"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlite_path(self) -> Path:
        return self.data_dir / "app.db"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def chroma_path(self) -> Path:
        return self.data_dir / "chroma"
