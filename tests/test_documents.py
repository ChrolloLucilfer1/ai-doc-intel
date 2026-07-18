import io

from app.api.routes import documents as documents_route


def test_upload_document_success(auth_client, monkeypatch):
    monkeypatch.setattr(documents_route, "ingest_document", lambda *a, **k: 3)

    file_content = b"This is a small test document about FastAPI and RAG pipelines."
    response = auth_client.post(
        "/documents/upload",
        files={"file": ("notes.txt", io.BytesIO(file_content), "text/plain")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "notes.txt"
    assert body["status"] == "ready"
    assert body["chunk_count"] == 3


def test_upload_rejects_unsupported_extension(auth_client):
    response = auth_client.post(
        "/documents/upload",
        files={"file": ("image.png", io.BytesIO(b"binarydata"), "image/png")},
    )
    assert response.status_code == 400


def test_upload_marks_document_failed_on_ingest_error(auth_client, monkeypatch):
    def _boom(*args, **kwargs):
        raise RuntimeError("embedding service unavailable")

    monkeypatch.setattr(documents_route, "ingest_document", _boom)

    file_content = b"Some content that will fail to ingest."
    response = auth_client.post(
        "/documents/upload",
        files={"file": ("notes.txt", io.BytesIO(file_content), "text/plain")},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "failed"


def test_list_documents_empty_for_new_user(auth_client):
    response = auth_client.get("/documents")
    assert response.status_code == 200
    assert response.json() == []


def test_delete_nonexistent_document_returns_404(auth_client):
    response = auth_client.delete("/documents/does-not-exist")
    assert response.status_code == 404
