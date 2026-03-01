from __future__ import annotations

from openai import OpenAI

from .config import Settings


class EmbeddingClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = OpenAI(
            base_url=settings.embedding_base_url,
            api_key=settings.embedding_api_key,
            timeout=settings.embedding_timeout_seconds,
        )

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        resp = self._client.embeddings.create(
            model=self._settings.embedding_model,
            input=texts,
        )
        return [item.embedding for item in resp.data]

    def probe_dimension(self) -> int:
        vectors = self.embed_texts(["dimension probe"])
        if not vectors or not vectors[0]:
            raise RuntimeError("Embedding provider returned empty vector")
        return len(vectors[0])
