"""Offline semantic index over the canonical bank (fake embedder, temp cache dir)."""

from __future__ import annotations

import json

import numpy as np
import pytest

from ai_engine.services.local_vector_index import LocalVectorIndex

VOCAB = ["index", "react", "docker", "thread", "cache"]


class FakeEmbedder:
    def __init__(self, model="fake-emb", dims=len(VOCAB)):
        self.MODEL, self.DIMENSIONS, self.calls = model, dims, 0

    def _vec(self, text):
        t = text.lower()
        return [float(t.count(w)) + 0.01 for w in VOCAB][: self.DIMENSIONS]

    def embed_documents(self, texts, batch_size=64):
        self.calls += 1
        return [self._vec(t) for t in texts]

    def embed_query(self, text):
        return self._vec(text)


RECORDS = [
    {"id": "1", "question": "How does a database index speed up lookups?"},
    {"id": "2", "question": "Explain React reconciliation and the virtual DOM."},
    {"id": "3", "question": "How do Docker layers affect image cache reuse?"},
]


@pytest.fixture
def dataset(tmp_path):
    path = tmp_path / "canonical.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in RECORDS), encoding="utf-8")
    return path


def test_build_rank_and_reload_from_cache(tmp_path, dataset):
    embedder = FakeEmbedder()
    index = LocalVectorIndex(embedder=embedder, cache_dir=tmp_path / "cache")
    assert index.build(RECORDS, dataset)
    sims = index.similarities("react rendering", ["1", "2", "3"])
    assert max(sims, key=sims.get) == "2"

    again = LocalVectorIndex(embedder=embedder, cache_dir=tmp_path / "cache")
    assert again.build(RECORDS, dataset)
    assert embedder.calls == 1  # second build came from the cache


def test_cache_is_not_reused_for_a_different_model(tmp_path, dataset):
    LocalVectorIndex(embedder=FakeEmbedder("model-a"), cache_dir=tmp_path / "c").build(RECORDS, dataset)
    other = FakeEmbedder("model-b")
    LocalVectorIndex(embedder=other, cache_dir=tmp_path / "c").build(RECORDS, dataset)
    assert other.calls == 1


def test_embedding_failure_leaves_index_unready(tmp_path, dataset):
    class Broken(FakeEmbedder):
        def embed_documents(self, texts, batch_size=64):
            raise RuntimeError("ollama down")

    index = LocalVectorIndex(embedder=Broken(), cache_dir=tmp_path / "c")
    assert index.build(RECORDS, dataset) is False
    assert not index.ready and "ollama down" in index.last_error
    assert index.similarities("anything", ["1"]) == {}


def test_question_bank_uses_semantic_scores_when_ready(tmp_path):
    from ai_engine.services.question_bank_service import QuestionBankService

    path = tmp_path / "bank.jsonl"
    rows = [
        {"id": "a", "question": "How do you tune a slow database index for joins?", "role": "Backend Developer", "difficulty": "medium"},
        {"id": "b", "question": "How do Docker layers affect image cache reuse?", "role": "Backend Developer", "difficulty": "medium"},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    bank = QuestionBankService(data_path=str(path))
    bank.vector_index = LocalVectorIndex(embedder=FakeEmbedder(), cache_dir=tmp_path / "c")
    assert bank.start_semantic_index(background=False)

    results = bank.retrieve_candidates("Backend Developer", search_query="docker cache", difficulty="medium")
    assert results[0]["id"] == "b"
    assert results[0]["retrieval_method"] == "semantic_hybrid"
    assert 0.0 < results[0]["similarity"] <= 1.0


def test_question_bank_without_index_still_works(tmp_path):
    from ai_engine.services.question_bank_service import QuestionBankService

    path = tmp_path / "bank.jsonl"
    path.write_text(json.dumps({"id": "a", "question": "Explain database index selectivity?", "role": "Backend Developer"}), encoding="utf-8")
    results = QuestionBankService(data_path=str(path)).retrieve_candidates("Backend Developer", search_query="index")
    assert results and results[0]["retrieval_method"] == "deterministic_rank"
