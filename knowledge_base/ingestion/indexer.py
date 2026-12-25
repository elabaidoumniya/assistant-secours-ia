"""Indexation des étapes dans Qdrant et accès déterministe aux étapes (RAG).

- index_chunks : écrit les étapes avec leurs métadonnées dans Qdrant ;
- QdrantStepRetriever : lit une étape précise (filtre urgence/âge/ordre) pour le graphe,
  ou fait une recherche sémantique filtrée (search).
Le texte renvoyé est TOUJOURS celui de la base : jamais reformulé par un LLM.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import re
import warnings
from typing import Protocol

from qdrant_client import QdrantClient
from qdrant_client.models import (Distance, FieldCondition, Filter, MatchValue,
                                  PayloadSchemaType, PointStruct, VectorParams)

from .chunker import Chunk, chunk_directory

DEFAULT_COLLECTION = "protocoles"


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class BgeM3Embedder:
    """Embeddings multilingues (français / arabe) pour la production.
    Nécessite : pip install sentence-transformers (modèle de ~2 Go, GPU recommandé)."""
    dim = 1024

    def __init__(self, model_name: str = "BAAI/bge-m3"):
        from sentence_transformers import SentenceTransformer
        self._model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self._model.encode(texts, normalize_embeddings=True).tolist()


class HashEmbedder:
    """Embedding déterministe sans modèle : pour les tests et le développement sans GPU."""

    def __init__(self, dim: int = 256):
        self.dim = dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for text in texts:
            vec = [0.0] * self.dim
            for token in re.findall(r"\w+", text.lower()):
                h = int(hashlib.sha1(token.encode("utf-8")).hexdigest(), 16)
                vec[h % self.dim] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


def ensure_collection(client: QdrantClient, collection: str, dim: int) -> None:
    if not client.collection_exists(collection):
        client.create_collection(collection, vectors_config=VectorParams(size=dim, distance=Distance.COSINE))
    with warnings.catch_warnings():  # le mode local ignore les index : sans effet, sans bruit
        warnings.simplefilter("ignore", UserWarning)
        for field, schema in (("urgence_type", PayloadSchemaType.KEYWORD),
                              ("age_group", PayloadSchemaType.KEYWORD),
                              ("step_order", PayloadSchemaType.INTEGER)):
            client.create_payload_index(collection, field_name=field, field_schema=schema)


def index_chunks(client: QdrantClient, chunks: list[Chunk], embedder: Embedder,
                 collection: str = DEFAULT_COLLECTION) -> int:
    ensure_collection(client, collection, embedder.dim)
    vectors = embedder.embed([c.text for c in chunks])
    points = [PointStruct(id=c.id, vector=v, payload=c.payload()) for c, v in zip(chunks, vectors)]
    client.upsert(collection, points=points)
    return len(points)


def _filter(urgence_type: str, age_group: str, step_order: int | None = None) -> Filter:
    must = [FieldCondition(key="urgence_type", match=MatchValue(value=urgence_type)),
            FieldCondition(key="age_group", match=MatchValue(value=age_group))]
    if step_order is not None:
        must.append(FieldCondition(key="step_order", match=MatchValue(value=step_order)))
    return Filter(must=must)


class QdrantStepRetriever:
    def __init__(self, client: QdrantClient, embedder: Embedder, collection: str = DEFAULT_COLLECTION):
        self.client, self.embedder, self.collection = client, embedder, collection

    def get_step(self, urgence_type: str, age_group: str, step_order: int) -> dict | None:
        """Lecture exacte d'une étape (filtre sur les métadonnées, sans similarité)."""
        points, _ = self.client.scroll(self.collection,
                                       scroll_filter=_filter(urgence_type, age_group, step_order),
                                       limit=1, with_payload=True)
        return points[0].payload if points else None

    def search(self, query: str, urgence_type: str, age_group: str, limit: int = 3) -> list[dict]:
        """Recherche sémantique filtrée par type d'urgence et tranche d'âge."""
        vector = self.embedder.embed([query])[0]
        res = self.client.query_points(self.collection, query=vector,
                                       query_filter=_filter(urgence_type, age_group),
                                       limit=limit, with_payload=True)
        return [p.payload for p in res.points]


def main() -> None:
    ap = argparse.ArgumentParser(description="Indexe les protocoles dans Qdrant.")
    ap.add_argument("directory", nargs="?", default="data/protocoles")
    ap.add_argument("--qdrant-url", default="http://localhost:6333")
    ap.add_argument("--collection", default=DEFAULT_COLLECTION)
    ap.add_argument("--embedder", choices=["bge-m3", "hash"], default="bge-m3")
    args = ap.parse_args()
    embedder: Embedder = BgeM3Embedder() if args.embedder == "bge-m3" else HashEmbedder()
    n = index_chunks(QdrantClient(url=args.qdrant_url), chunk_directory(args.directory),
                     embedder, args.collection)
    print(f"{n} étapes indexées dans '{args.collection}'.")


if __name__ == "__main__":
    main()