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

# Generated cache (gitignored). The question bank itself lives in the catalogue database.
CACHE_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "cache" / "embeddings"
# Embeddings run on the CPU (~16 s per 64 questions on a Ryzen 5 5600H, ~13 min for the whole bank).
# Progress is checkpointed every CHECKPOINT_RECORDS so a restart resumes instead of starting over.
CHECKPOINT_RECORDS = int(os.getenv("LOCAL_INDEX_CHECKPOINT_RECORDS", "256"))


# The index is embedded on the CPU, which also runs the layers of the chat model that do not fit on the 4 GB GPU.
# Between batches the build waits (up to INDEX_YIELD_MAX_WAIT seconds per batch) while a chat generation is in
# flight, so building the index never slows down a question, an evaluation or the resume insights.
INDEX_YIELD_MAX_WAIT = float(os.getenv("INDEX_YIELD_MAX_WAIT_SECONDS", "300"))


def _yield_to_chat() -> None:
    try:
        from ai_engine.providers.ollama_client import chats_in_flight, wait_for_chat_idle
    except Exception:  # pragma: no cover - client import problems must not stop the build
        return
    if chats_in_flight():
        waited = time.time()
        wait_for_chat_idle(INDEX_YIELD_MAX_WAIT)
        logger.debug("Local vector index paused %.1fs for a chat generation.", time.time() - waited)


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

    def build(self, records: Sequence[dict], dataset_path: Path, batch_size: int = 32) -> bool:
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
            done = self._load_partial(path, set(ids))
            todo = [i for i, rid in enumerate(ids) if rid not in done]
            if done:
                logger.info("Local vector index: resuming from checkpoint (%d of %d already embedded).", len(done), len(ids))
            for begin in range(0, len(todo), max(1, CHECKPOINT_RECORDS)):
                chunk = todo[begin:begin + CHECKPOINT_RECORDS]
                for b in range(0, len(chunk), max(1, batch_size)):
                    part = chunk[b:b + batch_size]
                    _yield_to_chat()
                    vecs = self.embedder.embed_documents([texts[i] for i in part], batch_size=batch_size)
                    for i, vec in zip(part, vecs):
                        done[ids[i]] = vec
                self._save_partial(path, done)
                logger.info("Local vector index: %d/%d embedded (%.0fs).", len(done), len(ids), time.time() - started)
            vectors = np.asarray([done[rid] for rid in ids], dtype=np.float32)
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
            self._partial_path(path).unlink(missing_ok=True)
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

    @staticmethod
    def _partial_path(path: Path) -> Path:
        return path.with_name(path.stem + ".partial.npz")

    def _load_partial(self, path: Path, wanted: set) -> Dict[str, list]:
        """Vectors from an interrupted build (same model and dimensions only)."""
        partial = self._partial_path(path)
        if not partial.exists():
            return {}
        try:
            data = np.load(partial, allow_pickle=False)
            if str(data["model"]) != self.embedder.MODEL or int(data["dims"]) != self.embedder.DIMENSIONS:
                return {}
            return {str(rid): vec for rid, vec in zip(data["ids"], data["vectors"]) if str(rid) in wanted}
        except Exception as exc:  # a corrupt checkpoint is simply ignored
            logger.warning("Ignoring unreadable index checkpoint %s (%s).", partial.name, type(exc).__name__)
            return {}

    def _save_partial(self, path: Path, done: Dict[str, list]) -> None:
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        partial = self._partial_path(path)
        tmp = partial.with_name(partial.stem + ".tmp.npz")
        rids = list(done)
        np.savez_compressed(tmp, ids=np.array(rids), vectors=np.asarray([done[r] for r in rids], dtype=np.float32),
                            model=np.array(self.embedder.MODEL), dims=np.array(self.embedder.DIMENSIONS))
        os.replace(tmp, partial)

    def _install(self, ids: List[str], vectors: np.ndarray) -> None:
        self._ids = ids
        self._row = {rid: i for i, rid in enumerate(ids)}
        self._matrix = vectors.astype(np.float32, copy=False)

    @staticmethod
    def _normalize(vectors: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return vectors / norms
