"""Wrapper around Qdrant for storing/querying document chunk embeddings."""

import uuid

from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.core.config import get_settings

settings = get_settings()

_client: QdrantClient | None = None


def get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(url=settings.qdrant_url)
        _ensure_collection(_client)
    return _client


def _ensure_collection(client: QdrantClient) -> None:
    collections = [c.name for c in client.get_collections().collections]
    if settings.qdrant_collection not in collections:
        client.create_collection(
            collection_name=settings.qdrant_collection,
            vectors_config=VectorParams(size=settings.embedding_dim, distance=Distance.COSINE),
        )


def upsert_chunks(
    document_id: str, owner_id: str, filename: str, chunks: list[str], embeddings: list[list[float]]
) -> int:
    client = get_client()
    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding,
            payload={
                "document_id": document_id,
                "owner_id": owner_id,
                "filename": filename,
                "chunk_text": chunk,
            },
        )
        for chunk, embedding in zip(chunks, embeddings)
    ]
    client.upsert(collection_name=settings.qdrant_collection, points=points)
    return len(points)


def search(
    query_embedding: list[float], owner_id: str, document_id: str | None, top_k: int
) -> list[dict]:
    client = get_client()
    must = [FieldCondition(key="owner_id", match=MatchValue(value=owner_id))]
    if document_id:
        must.append(FieldCondition(key="document_id", match=MatchValue(value=document_id)))

    response = client.query_points(
        collection_name=settings.qdrant_collection,
        query=query_embedding,
        query_filter=Filter(must=must),
        limit=top_k,
    )
    return [
        {
            "document_id": r.payload["document_id"],
            "filename": r.payload["filename"],
            "chunk_text": r.payload["chunk_text"],
            "score": r.score,
        }
        for r in response.points
    ]


def delete_document(document_id: str) -> None:
    client = get_client()
    client.delete(
        collection_name=settings.qdrant_collection,
        points_selector=Filter(
            must=[FieldCondition(key="document_id", match=MatchValue(value=document_id))]
        ),
    )
