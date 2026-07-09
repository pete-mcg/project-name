import threading
from pathlib import Path

from local_rag.application.use_cases.answer_question import AnswerQuestion
from local_rag.infrastructure.vector.chroma_client import ChromaVectorStore


class StubEmbedder:
    def embed(self, *, texts: list[str]) -> list[list[float]]:
        assert texts == ["Where is the spare key?"]
        return [[1.0, 0.0, 0.0]]


class EchoChatModel:
    def stream(
        self,
        *,
        prompt: str,
        cancellation_event: threading.Event | None = None,
        model: str | None = None,
    ):
        return iter([prompt])


def test_answer_question__real_chroma_retrieval__builds_prompt_and_citations__ac_002_001_001(
    tmp_path: Path,
) -> None:
    with ChromaVectorStore(tmp_path / "chroma") as vector_store:
        collection = vector_store.get_or_create_collection("documents")
        collection.add(
            ids=["chunk-1", "chunk-2", "chunk-3"],
            embeddings=[[1.0, 0.0, 0.0], [0.95, 0.05, 0.0], [0.0, 1.0, 0.0]],
            documents=[
                "Blue binder is in the office.",
                "Spare key is tucked behind page 12.",
                "Garden notes mention tomatoes.",
            ],
            metadatas=[
                {"source_path": "/docs/home-notes.txt", "ordinal": "1"},
                {"source_path": "/docs/home-notes.txt", "ordinal": "2"},
                {"source_path": "/docs/garden.txt", "ordinal": "1"},
            ],
        )
        uc = AnswerQuestion(
            embedder=StubEmbedder(),
            vector_store=vector_store,
            chat_model=EchoChatModel(),
            collection_name="documents",
            top_k=2,
            min_similarity=0.7,
            input_budget_tokens=4096,
            context_reserve_tokens=512,
        )

        result = uc(question="Where is the spare key?")
        prompt = "".join(result.answer_tokens_stream)

        assert "Blue binder is in the office." in prompt
        assert "Spare key is tucked behind page 12." in prompt
        assert "Where is the spare key?" in prompt
        assert [citation.source_filename for citation in result.citations] == [
            "home-notes.txt",
            "home-notes.txt",
        ]
        assert [citation.snippet for citation in result.citations] == [
            "Blue binder is in the office.",
            "Spare key is tucked behind page 12.",
        ]
