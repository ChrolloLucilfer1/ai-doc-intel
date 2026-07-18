"""LLM provider layer. Gemini is the default/primary provider; this thin
interface keeps the rest of the app decoupled from any single vendor so
OpenAI/Claude could be dropped in later without touching callers."""

from abc import ABC, abstractmethod

from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings

settings = get_settings()


class LLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, system_instruction: str | None = None) -> str: ...

    @abstractmethod
    def embed(self, text: str) -> list[float]: ...


class GeminiProvider(LLMProvider):
    def __init__(self) -> None:
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model_name = settings.gemini_chat_model
        self._embedding_model = settings.gemini_embedding_model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def generate(self, prompt: str, system_instruction: str | None = None) -> str:
        config = (
            types.GenerateContentConfig(system_instruction=system_instruction)
            if system_instruction
            else None
        )
        response = self._client.models.generate_content(
            model=self._model_name, contents=prompt, config=config
        )
        return response.text

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def embed(self, text: str) -> list[float]:
        result = self._client.models.embed_content(
            model=self._embedding_model,
            contents=text,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=settings.embedding_dim,
            ),
        )
        return result.embeddings[0].values


_provider: LLMProvider | None = None


def get_llm_provider() -> LLMProvider:
    global _provider
    if _provider is None:
        _provider = GeminiProvider()
    return _provider
