from app.api.routes import chat as chat_route


def test_chat_returns_answer(auth_client, monkeypatch):
    monkeypatch.setattr(chat_route, "check_rate_limit", lambda *a, **k: True)
    monkeypatch.setattr(
        chat_route,
        "answer_question",
        lambda **kwargs: {
            "answer": "FastAPI is a Python web framework.",
            "sources": [
                {
                    "document_id": "doc-1",
                    "filename": "notes.txt",
                    "chunk_text": "FastAPI is a modern, fast web framework...",
                    "score": 0.92,
                }
            ],
            "cached": False,
        },
    )

    response = auth_client.post("/chat", json={"question": "What is FastAPI?"})

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "FastAPI is a Python web framework."
    assert len(body["sources"]) == 1
    assert body["sources"][0]["filename"] == "notes.txt"


def test_chat_requires_auth(client):
    response = client.post("/chat", json={"question": "What is FastAPI?"})
    assert response.status_code == 401


def test_chat_rate_limited(auth_client, monkeypatch):
    monkeypatch.setattr(chat_route, "check_rate_limit", lambda *a, **k: False)

    response = auth_client.post("/chat", json={"question": "What is FastAPI?"})

    assert response.status_code == 429
