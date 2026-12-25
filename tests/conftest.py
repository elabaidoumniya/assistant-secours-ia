import itertools
from datetime import datetime, timedelta, timezone

import pytest
from qdrant_client import QdrantClient

from backend.app.graph import build_graph
from knowledge_base.ingestion.chunker import chunk_directory
from knowledge_base.ingestion.indexer import HashEmbedder, QdrantStepRetriever, index_chunks


@pytest.fixture(scope="session")
def retriever():
    client, embedder = QdrantClient(":memory:"), HashEmbedder()
    index_chunks(client, chunk_directory("data/protocoles"), embedder)
    return QdrantStepRetriever(client, embedder)


@pytest.fixture
def clock():
    ticks = itertools.count()
    start = datetime(2026, 12, 14, 10, 0, 0, tzinfo=timezone.utc)
    return lambda: start + timedelta(seconds=10 * next(ticks))


@pytest.fixture
def graph(retriever, clock):
    return build_graph(retriever, clock=clock)