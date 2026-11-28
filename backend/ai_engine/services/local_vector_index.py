"""Offline semantic index over the curated canonical question bank.

Used by :class:`QuestionBankService` so semantic retrieval keeps working when
Supabase/pgvector is unavailable. Vectors come from the same Ollama embedding
model as the pgvector store.

The cache file is keyed by embedding model, dimension and the SHA-256 of the
canonical dataset. If any of these change, the cache is ignored and rebuilt,
so vectors from different models or dataset versions are never mixed.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import numpy as np

logger = logging.getLogger("interviewmind.ai_engine.local_vector_index")

CACHE_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "question_bank_v3" / "embedding_cache"


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


class LocalVectorIndex:
    def __init__(self, embedder=None, cache_dir: Path = CACHE_DIR) -> None:
        self._embedder = embedder
        self._cache_dir = cache_dir
        self._lock = threading.Lock()
        self._ids: List[str] = []
        self._row: Dict[str, int] = {}
        self._matrix: Optional[np.ndarray] = None
        self._building = False
        self.last_error: Optional[str] = None

    @property
    def embedder(self):
        if self._embedder is None:
            from ai_engine.embeddings.embedding_provider import embedding_provider

            self._embedder = embedding_provider
        return self._embedder

    @property
    def ready(self) -> bool:
        return self._matrix is not None

    @property
    def size(self) -> int:
        return len(self._ids)

    def _cache_path(self, dataset_sha: str) -> Path:
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", self.embedder.MODEL).strip("_")
        return self._cache_dir / f"{slug}_{self.embedder.DIMENSIONS}_{dataset_sha[:12]}.npz"

    def build(self, records: Sequence[dict], dataset_path: Path, batch_size: int = 64) -> bool:
        """Load the cache or embed all records. Returns True when the index is usable."""
        with self._lock:
            if self._building:
                return self.ready
            self._building = True
        try:
            # A file path (dev tools) or a catalogue fingerprint string keys the cache.
            dataset_sha = (
                _file_sha256(dataset_path) if isinstance(dataset_path, Path)
                else hashlib.sha256(str(dataset_path).encode("utf-8")).hexdigest()
            )
            path = self._cache_path(dataset_sha)
            ids = [str(r.get("id")) for r in records]
            if path.exists():
                data = np.load(path, allow_pickle=False)
                if (
                    str(data["model"]) == self.embedder.MODEL
                    and int(data["dims"]) == self.embedder.DIMENSIONS
                    and list(data["ids"]) == ids
                ):
                    self._install(ids, data["vectors"])
                    logger.info("Local vector index loaded from cache (%d vectors, %s).", len(ids), path.name)
                    return True
                logger.warning("Ignoring stale local vector cache %s (model/dims/ids mismatch).", path.name)

            started = time.time()
            texts = [str(r.get("question") or "") for r in records]
            vectors = np.asarray(self.embedder.embed_documents(texts, batch_size=batch_size), dtype=np.float32)
            if vectors.shape != (len(ids), self.embedder.DIMENSIONS):
                raise ValueError(f"Unexpected embedding matrix shape {vectors.shape}")
            vectors = self._normalize(vectors)
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp.npz")
            np.savez_compressed(
                tmp, ids=np.array(ids), vectors=vectors,
                model=np.array(self.embedder.MODEL), dims=np.array(self.embedder.DIMENSIONS),
            )
            os.replace(tmp, path)
            self._install(ids, vectors)
            logger.info("Local vector index built: %d vectors in %.1fs (%s).", len(ids), time.time() - started, path.name)
            return True
        except Exception as exc:
            self.last_error = str(exc)
            logger.warning("Local vector index unavailable (%s); keyword ranking only.", exc)
            return False
        finally:
            with self._lock:
                self._building = False

    def build_async(self, records: Sequence[dict], dataset_path: Path) -> threading.Thread:
        thread = threading.Thread(target=self.build, args=(list(records), dataset_path), daemon=True, name="local-vector-index")
        thread.start()
        return thread

    def similarities(self, query: str, ids: Sequence[str]) -> Dict[str, float]:
        """Cosine similarity of ``query`` to each requested record id (empty if not ready)."""
        matrix = self._matrix
        if matrix is None or not query.strip():
            return {}
        rows = [(i, self._row[i]) for i in ids if i in self._row]
        if not rows:
            return {}
        q = np.asarray(self.embedder.embed_query(query), dtype=np.float32)
        norm = float(np.linalg.norm(q))
        if norm == 0:
            return {}
        q /= norm
        sims = matrix[[r for _, r in rows]] @ q
        return {rid: float(s) for (rid, _), s in zip(rows, sims)}

    def _install(self, ids: List[str], vectors: np.ndarray) -> None:
        self._ids = ids
        self._row = {rid: i for i, rid in enumerate(ids)}
        self._matrix = vectors.astype(np.float32, copy=False)

    @staticmethod
    def _normalize(vectors: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return vectors / norms
