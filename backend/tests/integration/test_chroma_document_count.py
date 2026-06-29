from pathlib import Path

from local_rag.infrastructure.vector.chroma_client import ChromaVectorStore


def test_chroma_document_count__count_distinct_source_paths__returns_zero_for_empty_collection(
    tmp_path: Path,
) -> None:
    with ChromaVectorStore(tmp_path / "chroma") as store:
        collection = store.get_or_create_collection(name="documents")

        assert store.count_distinct_source_paths(collection) == 0


def test_chroma_document_count__count_distinct_source_paths__deduplicates_chunk_metadata(
    tmp_path: Path,
) -> None:
    with ChromaVectorStore(tmp_path / "chroma") as store:
        collection = store.get_or_create_collection(name="documents")
        collection.add(
            ids=["a-1", "a-2", "b-1"],
            embeddings=[[1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
            documents=["alpha one", "alpha two", "beta one"],
            metadatas=[
                {"source_path": "/docs/a.txt"},
                {"source_path": "/docs/a.txt"},
                {"source_path": "/docs/b.txt"},
            ],
        )

        assert store.count_distinct_source_paths(collection) == 2
