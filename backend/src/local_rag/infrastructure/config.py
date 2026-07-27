"""Environment-based configuration for the local RAG application."""

from pathlib import Path

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_prefix="LOCAL_RAG_", env_file=None)

    data_dir: Path = Path("/data")
    ollama_base_url: str = "http://ollama:11434"
    ollama_embed_model: str = "all-minilm:22m"
    ollama_chat_model: str = "phi3:mini"
    # Why: shown to the user in the ollama_unreachable hint so they can start Ollama themselves.
    ollama_start_command: str = "ollama serve"
    chroma_collection: str = "documents"
    retrieval_top_k: int = 4
    retrieval_min_similarity: float = 0.01
    # Why: phi3:mini context window is 4096 tokens — total prompt budget.
    chat_input_budget_tokens: int = 4096
    # Why: reserve for retrieved snippets, system prompt scaffold, and answer headroom.
    chat_context_reserve_tokens: int = 1500
    # Why: bound Ollama generate calls so a wedged model surfaces as ModelNotAvailableError
    # rather than holding the SSE stream open indefinitely.
    chat_model_timeout_s: float = 120.0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlite_path(self) -> Path:
        """Path to the SQLite database file."""
        return self.data_dir / "app.db"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def chroma_path(self) -> Path:
        """Path to the Chroma vector database directory."""
        return self.data_dir / "chroma"
