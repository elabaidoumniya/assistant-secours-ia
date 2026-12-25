import pytest
from qdrant_client import QdrantClient

from knowledge_base.ingestion.chunker import chunk_directory
from knowledge_base.ingestion.indexer import HashEmbedder, QdrantStepRetriever, index_chunks


@pytest.fixture(scope="module")
def retriever():
    client, embedder = QdrantClient(":memory:"), HashEmbedder()
    index_chunks(client, chunk_directory("data/protocoles"), embedder)
    return QdrantStepRetriever(client, embedder)


def test_index_returns_number_of_steps():
    n = index_chunks(QdrantClient(":memory:"), chunk_directory("data/protocoles"), HashEmbedder())
    assert n == 25


def test_exact_lookup_returns_database_text(retriever):
    step = retriever.get_step("arret_cardiaque", "adulte", 7)
    assert "talon" in step["text"]
    assert step["step_order"] == 7 and step["urgence_type"] == "arret_cardiaque"


def test_unknown_step_returns_none(retriever):
    assert retriever.get_step("arret_cardiaque", "adulte", 99) is None
    assert retriever.get_step("arret_cardiaque", "nourrisson", 1) is None


def test_semantic_search_is_filtered(retriever):
    hits = retriever.search("apporter un défibrillateur", "arret_cardiaque", "adulte", limit=1)
    assert hits[0]["step_order"] == 6
    assert retriever.search("défibrillateur", "arret_cardiaque", "nourrisson") == []


def test_reindexing_does_not_duplicate():
    client, embedder = QdrantClient(":memory:"), HashEmbedder()
    for _ in range(2):
        index_chunks(client, chunk_directory("data/protocoles"), embedder)
    assert client.count("protocoles").count == 25