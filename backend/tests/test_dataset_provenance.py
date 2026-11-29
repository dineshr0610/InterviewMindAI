"""Importer provenance labelling: AI-generated records must always be stored as AI drafts (never 'unverified')."""

from __future__ import annotations

import json
import shutil

from app.data.bundle import SOURCES, build_bundle, is_ai_generated


def test_is_ai_generated_recognises_all_ai_labels():
    assert is_ai_generated("Antigravity_Internal_Knowledge")
    assert is_ai_generated("ai_generated:claude:dataset-expansion-2026-11-29")
    assert not is_ai_generated("external:https://github.com/codeprepdev/codeprep-questions")
    assert not is_ai_generated("knowledge_base")
    assert not is_ai_generated("")


def test_ai_generated_question_is_stored_as_ai_draft(tmp_path):
    root = tmp_path / "sources"
    shutil.copytree(SOURCES, root)
    rows = [
        {"id": "test-ai-1", "role": "backend_developer", "difficulty": "medium", "intent": "behavioral",
         "topic": "Behavioral: teamwork", "question": "Tell me about a disagreement you resolved with a teammate.",
         "provenance": "ai_generated:claude:dataset-expansion-2026-11-29"},
        {"id": "test-pub-1", "role": "backend_developer", "difficulty": "medium", "intent": "concept",
         "topic": "HTTP", "question": "Explain idempotency of HTTP methods with an example of each.",
         "provenance": "external:https://github.com/codeprepdev/codeprep-questions", "license": "CC-BY-4.0"},
    ]
    with open(root / "questions/canonical_questions.jsonl", "a", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    bundle = build_bundle(root)
    by_id = {q["id"]: q for q in bundle.tables["technical_questions"]}
    assert by_id["test-ai-1"]["verification_status"] == "ai_generated_draft"
    assert by_id["test-pub-1"]["verification_status"] == "unverified"       # public, not human-reviewed
    trust = {s["provenance"]: s["trust_level"] for s in bundle.tables["dataset_sources"]}
    assert trust["ai_generated:claude:dataset-expansion-2026-11-29"] == "ai_generated"
