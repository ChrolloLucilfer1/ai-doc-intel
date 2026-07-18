# AI Document Intelligence API

A FastAPI backend where users upload documents and ask grounded questions
over them using RAG (retrieval-augmented generation). Built to cover the
core stack of an "AI Backend Intern" JD: REST APIs, LLM integration,
RAG/embeddings, SQL + NoSQL data layers, auth, testing, logging, Docker,
and CI.

## Features

- JWT authentication (register/login, bcrypt password hashing)
- Document upload (PDF/text) with chunking and embedding via Gemini
- RAG chat endpoint: retrieves relevant chunks from Qdrant, generates a
  grounded answer with Gemini, returns typed sources alongside the answer
- Redis-backed response caching and per-user rate limiting
- Structured, validated responses via Pydantic — no raw LLM text returned
- Dockerized: Postgres, Redis, and Qdrant all run via `docker-compose up`
- CI on GitHub Actions (lint + full test suite, no secrets required)
- 21 automated tests, including integration tests against a real Qdrant
  instance (in-memory mode), not just mocks

## Architecture

```
 +-----------+        +-------------------+        +----------------+
 |  Client   | -----> |     FastAPI       | -----> |  Gemini API    |
 | (Swagger/ |  REST  |  (JWT auth,       |  calls | (chat +        |
 |  React)   | <----- |  routers,         | <----- |  embeddings)   |
 +-----------+  JSON  |  logging,         |        +----------------+
                       |  error handling)  |
                       +---------+---------+
                                 |
                  +--------------+---------------+
                  |              |                |
            +-----v-----+  +-----v-----+   +------v------+
            |PostgreSQL |  |   Redis    |   |   Qdrant    |
            |(users,    |  |(chat cache,|   |(chunk       |
            | doc meta) |  | rate-limit)|   | embeddings) |
            +-----------+  +-----------+   +-------------+
```

**Request flow for `POST /chat`:** check Redis cache -> embed the question
with Gemini -> search Qdrant for the top-k relevant chunks (scoped to the
user, optionally to one document) -> build a grounded prompt -> ask Gemini
to answer from context only -> cache and return the answer with sources.

**Request flow for `POST /documents/upload`:** extract text (PDF or plain
text) -> chunk on word boundaries with overlap -> embed each chunk via
Gemini -> upsert into Qdrant with owner/document metadata -> record status
in Postgres.

## Project layout

```
app/
  core/       config, JWT + password hashing, logging middleware
  db/         SQLAlchemy engine/session, models (User, Document, ChatMessage)
  schemas/    Pydantic request/response models
  services/   llm.py, vector_store.py, cache.py, document_processor.py, rag.py
  api/routes/ auth, documents, chat, health
tests/        pytest suite (auth, documents, chat, chunking, vector store)
```

## Running it locally

1. Copy `.env.example` to `.env` and fill in `GEMINI_API_KEY` (get one from
   [Google AI Studio](https://aistudio.google.com/apikey)) and a real
   `JWT_SECRET`.
2. Start everything:
   ```
   docker compose up --build
   ```
   This brings up the API plus Postgres, Redis, and Qdrant.
3. Open `http://localhost:8000/docs` for interactive Swagger docs.
4. Try it: `POST /auth/register` -> `POST /auth/login` (copy the token) ->
   authorize in Swagger -> `POST /documents/upload` a `.txt` or `.pdf` ->
   `POST /chat` with a question about it.

### Running without Docker

```
pip install -r requirements-dev.txt
# start Postgres, Redis, Qdrant yourself, point .env at them
uvicorn app.main:app --reload
```

### Tests

```
pip install -r requirements-dev.txt
pytest -v
ruff check .
```

Tests use an in-memory SQLite database. Gemini calls are mocked; the
vector store tests run against Qdrant's real `:memory:` mode (real
upsert/search/delete calls, not mocks), so they run with no external
services or API keys.

## Design choices

- **Pluggable LLM layer** (`app/services/llm.py`): an `LLMProvider`
  abstract base class with a `GeminiProvider` implementation. Adding
  OpenAI or Claude later means writing one more class, not touching
  callers.
- **Qdrant over Pinecone**: self-hosted via Docker, no external account or
  cost, and it's what a lot of production RAG stacks actually run.
- **Redis does double duty**: response caching (same question against the
  same document set skips a second LLM call) and a basic per-user rate
  limiter on the chat endpoint.
- **Structured outputs**: every API response is a typed Pydantic model
  (`ChatResponse`, `DocumentOut`, etc.), not raw LLM text — FastAPI
  validates and documents the shape automatically via `/docs`.

## Notes and known limitations

- Schema is created via `Base.metadata.create_all` on startup rather than
  Alembic migrations — fine for a project this size, would add Alembic
  before running this against a schema that needs versioned changes.
- No frontend yet — `/docs` (Swagger UI) is the current interface. A
  minimal chat UI is a natural next addition.
- Gemini model names are pinned in `.env.example` but Google retires
  model names frequently. If a 400/404 shows up on a Gemini call, check
  which models your key currently supports:
  `curl "https://generativelanguage.googleapis.com/v1beta/models?key=YOUR_KEY"`
  and update `GEMINI_CHAT_MODEL` / `GEMINI_EMBEDDING_MODEL` accordingly.
- One bug worth mentioning if it comes up: an early version pinned
  `qdrant-client` several minor versions behind the `qdrant` server image,
  which caused `.search()` to silently return zero results with a
  `200 OK` instead of erroring. Fixed by pinning both to compatible
  versions and migrating to the current `.query_points()` API, and added
  integration tests against a real Qdrant instance so this class of bug
  gets caught by CI going forward.