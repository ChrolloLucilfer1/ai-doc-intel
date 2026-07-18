"""RAG orchestration: embed the question, retrieve relevant chunks from
Qdrant, assemble a grounded prompt, and ask the LLM to answer from context."""

from app.core.config import get_settings
from app.services import cache, vector_store
from app.services.llm import get_llm_provider

settings = get_settings()

SYSTEM_INSTRUCTION = (
    "You are a precise assistant that answers questions using ONLY the "
    "provided context. If the context does not contain the answer, say "
    "you don't have enough information rather than guessing."
)


def _build_prompt(question: str, context_chunks: list[dict]) -> str:
    context = "\n\n---\n\n".join(
        f"[Source: {c['filename']}]\n{c['chunk_text']}" for c in context_chunks
    )
    return f"Context:\n{context}\n\nQuestion: {question}\n\nAnswer using only the context above:"


def answer_question(owner_id: str, question: str, document_id: str | None = None) -> dict:
    cached = cache.get_cached_answer(owner_id, document_id, question)
    if cached:
        cached["cached"] = True
        return cached

    provider = get_llm_provider()
    query_embedding = provider.embed(question)

    matches = vector_store.search(
        query_embedding=query_embedding,
        owner_id=owner_id,
        document_id=document_id,
        top_k=settings.top_k_results,
    )

    if not matches:
        payload = {
            "answer": "I couldn't find any relevant content in your documents to answer that.",
            "sources": [],
            "cached": False,
        }
        return payload

    prompt = _build_prompt(question, matches)
    answer_text = provider.generate(prompt, system_instruction=SYSTEM_INSTRUCTION)

    payload = {
        "answer": answer_text,
        "sources": matches,
        "cached": False,
    }
    cache.set_cached_answer(owner_id, document_id, question, payload)
    return payload


def ingest_document(document_id: str, owner_id: str, filename: str, chunks: list[str]) -> int:
    provider = get_llm_provider()
    embeddings = [provider.embed(chunk) for chunk in chunks]
    return vector_store.upsert_chunks(document_id, owner_id, filename, chunks, embeddings)
