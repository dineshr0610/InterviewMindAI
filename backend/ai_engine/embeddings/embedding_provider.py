"""Local embedding provider (Ollama).

Embeddings are used for semantic question retrieval and semantic duplicate
detection. The model and its dimension come from configuration
(``OLLAMA_EMBEDDING_MODEL`` / ``OLLAMA_EMBEDDING_DIMENSIONS``); the client
refuses vectors of any other size so embeddings from different models are
never mixed in one index.

Qwen3-Embedding is instruction-aware: queries get a task instruction, stored
documents do not. For other models the instruction can be disabled with
``OLLAMA_EMBEDDING_QUERY_INSTRUCTION=``.
"""

from __future__ import annotations

import os
import threading
from collections import OrderedDict
from typing import List, Optional

from ai_engine.providers.ollama_client import OllamaClient, get_ollama_client

DEFAULT_QUERY_INSTRUCTION = (
    "Given a technical interview topic, retrieve relevant technical interview questions"
)


class EmbeddingProvider:
    def __init__(self, client: Optional[OllamaClient] = None, cache_size: int = 2048) -> None:
        self._client = client
        self._cache: "OrderedDict[tuple, List[float]]" = OrderedDict()
        self._cache_size = cache_size
        self._lock = threading.Lock()

    @property
    def client(self) -> OllamaClient:
        return self._client or get_ollama_client()

    @property
    def MODEL(self) -> str:  # noqa: N802 - kept for backwards compatibility
        return self.client.config.embedding_model

    @property
    def DIMENSIONS(self) -> int:  # noqa: N802 - kept for backwards compatibility
        return self.client.config.embedding_dimensions

    @staticmethod
    def _query_instruction() -> str:
        return os.getenv("OLLAMA_EMBEDDING_QUERY_INSTRUCTION", DEFAULT_QUERY_INSTRUCTION).strip()

    def _format_query(self, text: str) -> str:
        instruction = self._query_instruction()
        return f"Instruct: {instruction}\nQuery: {text}" if instruction else text

    def _embed_cached(self, texts: List[str], kind: str) -> List[List[float]]:
        model = self.MODEL
        keys = [(model, kind, t) for t in texts]
        results: List[Optional[List[float]]] = []
        missing_idx: List[int] = []
        with self._lock:
            for i, key in enumerate(keys):
                vec = self._cache.get(key)
                if vec is not None:
                    self._cache.move_to_end(key)
                else:
                    missing_idx.append(i)
                results.append(vec)
        if missing_idx:
            vectors = self.client.embed([texts[i] for i in missing_idx])
            with self._lock:
                for i, vec in zip(missing_idx, vectors):
                    results[i] = vec
                    self._cache[keys[i]] = vec
                    while len(self._cache) > self._cache_size:
                        self._cache.popitem(last=False)
        return [r for r in results if r is not None]

    def embed_query(self, text: str) -> List[float]:
        return self._embed_cached([self._format_query(text)], "query")[0]

    def embed_document(self, text: str) -> List[float]:
        return self._embed_cached([text], "document")[0]

    def embed_documents(self, texts: List[str], batch_size: int = 64) -> List[List[float]]:
        out: List[List[float]] = []
        for start in range(0, len(texts), batch_size):
            out.extend(self._embed_cached(list(texts[start : start + batch_size]), "document"))
        return out


embedding_provider = EmbeddingProvider()
