"""Redis caching + a simple sliding-window rate limiter."""

import hashlib
import json

import redis

from app.core.config import get_settings

settings = get_settings()

_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def _cache_key(owner_id: str, document_id: str | None, question: str) -> str:
    raw = f"{owner_id}:{document_id}:{question.strip().lower()}"
    return "chat:" + hashlib.sha256(raw.encode()).hexdigest()


def get_cached_answer(owner_id: str, document_id: str | None, question: str) -> dict | None:
    r = get_redis()
    cached = r.get(_cache_key(owner_id, document_id, question))
    return json.loads(cached) if cached else None


def set_cached_answer(owner_id: str, document_id: str | None, question: str, payload: dict) -> None:
    r = get_redis()
    r.setex(
        _cache_key(owner_id, document_id, question),
        settings.cache_ttl_seconds,
        json.dumps(payload),
    )


def check_rate_limit(owner_id: str, limit: int = 30, window_seconds: int = 60) -> bool:
    """Returns True if the request is allowed, False if the limit was exceeded."""
    r = get_redis()
    key = f"ratelimit:{owner_id}"
    count = r.incr(key)
    if count == 1:
        r.expire(key, window_seconds)
    return count <= limit
