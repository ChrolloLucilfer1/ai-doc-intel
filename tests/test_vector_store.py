"""Exercises the real qdrant-client calls (upsert, search, delete) against
Qdrant's in-memory mode. This is what catches API drift between the pinned
qdrant-client version and the query methods we actually call — the earlier
test suite mocked vector_store entirely at the route level, which is why a
client/server API mismatch (.search() removed in newer client versions)
went undetected until it broke against a real server."""

import pytest
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

from app.services import vector_store


@pytest.fixture(autouse=True)
def _in_memory_qdrant(monkeypatch):
    client = QdrantClient(":memory:")
    client.create_collection(
        collection_name=vector_store.settings.qdrant_collection,
        vectors_config=VectorParams(size=4, distance=Distance.COSINE),
    )
    monkeypatch.setattr(vector_store, "_client", client)
    monkeypatch.setattr(vector_store, "get_client", lambda: client)
    yield client


def test_upsert_then_search_returns_owners_chunk():
    vector_store.upsert_chunks(
        document_id="doc-1",
        owner_id="user-a",
        filename="notes.txt",
        chunks=["hello world"],
        embeddings=[[0.1, 0.2, 0.3, 0.4]],
    )

    results = vector_store.search(
        query_embedding=[0.1, 0.2, 0.3, 0.4], owner_id="user-a", document_id=None, top_k=4
    )

    assert len(results) == 1
    assert results[0]["chunk_text"] == "hello world"
    assert results[0]["filename"] == "notes.txt"


def test_search_excludes_other_owners_points():
    vector_store.upsert_chunks(
        document_id="doc-1",
        owner_id="user-a",
        filename="notes.txt",
        chunks=["hello world"],
        embeddings=[[0.1, 0.2, 0.3, 0.4]],
    )

    results = vector_store.search(
        query_embedding=[0.1, 0.2, 0.3, 0.4], owner_id="user-b", document_id=None, top_k=4
    )

    assert results == []


def test_search_filters_by_document_id_when_given():
    vector_store.upsert_chunks("doc-1", "user-a", "a.txt", ["chunk a"], [[0.1, 0.2, 0.3, 0.4]])
    vector_store.upsert_chunks("doc-2", "user-a", "b.txt", ["chunk b"], [[0.4, 0.3, 0.2, 0.1]])

    results = vector_store.search(
        query_embedding=[0.1, 0.2, 0.3, 0.4], owner_id="user-a", document_id="doc-2", top_k=4
    )

    assert len(results) == 1
    assert results[0]["document_id"] == "doc-2"


def test_delete_document_removes_its_points():
    vector_store.upsert_chunks("doc-1", "user-a", "a.txt", ["chunk a"], [[0.1, 0.2, 0.3, 0.4]])

    vector_store.delete_document("doc-1")

    results = vector_store.search(
        query_embedding=[0.1, 0.2, 0.3, 0.4], owner_id="user-a", document_id=None, top_k=4
    )
    assert results == []
