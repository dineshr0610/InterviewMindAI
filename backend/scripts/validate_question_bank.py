"""Validate the curated canonical question bank (read-only).

Checks
------
* record schema: required fields, types, minimum question length
* unique ids; exact duplicates (normalized text)
* semantic near-duplicates (cosine >= threshold) when the local embedding cache exists
* role consistency against the 10 canonical roles used by QuestionBankService
* difficulty values (easy/medium/hard) and intent values used by the controller
* prompt leakage / non-question artifacts
* manifest consistency (record count and SHA-256)

Usage (from backend/)::

    python scripts/validate_question_bank.py
    python scripts/validate_question_bank.py --report data/sources/questions/validation_report.json

Exit code is 1 when blocking errors (schema, duplicate ids, invalid role or
difficulty, manifest mismatch) are found; warnings do not fail the run.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from ai_engine.services.question_bank_service import CANONICAL_ROLES, normalize_role  # noqa: E402
from ai_engine.services.question_controller import ALL_QUESTION_INTENTS  # noqa: E402

DATASET = BACKEND / "data" / "sources" / "questions" / "canonical_questions.jsonl"
MANIFEST = BACKEND / "data" / "sources" / "questions" / "manifest.json"
REQUIRED = ("id", "question", "role", "difficulty", "intent", "topic")
DIFFICULTIES = {"easy", "medium", "hard"}
# Dataset intents that the controller does not use directly but are curated labels.
KNOWN_DATASET_INTENTS = set(ALL_QUESTION_INTENTS) | {"assessment", "concept"}
LEAKAGE = re.compile(
    # Generator artifacts only. Questions *about* LLMs or containing code are legitimate.
    r"(as an ai (language )?model|here is (a|the|your) (interview )?question|i hope this (question )?helps|<\/?think>|\{\{[a-z_]+\}\})",
    re.IGNORECASE,
)


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower()).split().__str__()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=str(DATASET))
    parser.add_argument("--near-dup-threshold", type=float, default=0.95)
    parser.add_argument("--report", default=None, help="optional path for a JSON report")
    args = parser.parse_args()

    path = Path(args.dataset)
    raw = path.read_bytes()
    errors, warnings = [], []
    records = []
    for line_no, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {line_no}: invalid JSON ({exc})")
            continue
        missing = [k for k in REQUIRED if not str(rec.get(k) or "").strip()]
        if missing:
            errors.append(f"line {line_no}: missing {missing}")
        if len(str(rec.get("question") or "").strip()) < 15:
            errors.append(f"line {line_no}: question too short")
        rec["_line"] = line_no
        records.append(rec)

    ids = collections.Counter(str(r.get("id")) for r in records)
    dup_ids = [i for i, c in ids.items() if c > 1]
    if dup_ids:
        errors.append(f"duplicate ids: {dup_ids[:10]} (total {len(dup_ids)})")

    by_text = collections.defaultdict(list)
    for r in records:
        by_text[norm(r.get("question", ""))].append(r["_line"])
    exact_dups = [lines for lines in by_text.values() if len(lines) > 1]
    if exact_dups:
        warnings.append(f"exact duplicate questions: {len(exact_dups)} groups, e.g. lines {exact_dups[:5]}")

    bad_roles = [(r["_line"], r.get("role")) for r in records if r.get("role") not in CANONICAL_ROLES]
    if bad_roles:
        errors.append(f"roles outside canonical set: {bad_roles[:10]} (total {len(bad_roles)})")
    mismatched_norm = [(r["_line"], r.get("role")) for r in records if normalize_role(r.get("role")) != r.get("role")]
    if mismatched_norm:
        warnings.append(f"roles that do not normalize to themselves: {mismatched_norm[:10]}")

    bad_diff = [(r["_line"], r.get("difficulty")) for r in records if str(r.get("difficulty")).lower() not in DIFFICULTIES]
    if bad_diff:
        errors.append(f"invalid difficulty: {bad_diff[:10]} (total {len(bad_diff)})")

    unknown_intents = collections.Counter(
        r.get("intent") for r in records if str(r.get("intent")).lower() not in KNOWN_DATASET_INTENTS
    )
    if unknown_intents:
        warnings.append(f"intents not known to the controller: {dict(unknown_intents)}")

    leaks = [(r["_line"], r["question"][:80]) for r in records if LEAKAGE.search(r.get("question", ""))]
    if leaks:
        warnings.append(f"possible prompt leakage/artifacts: {len(leaks)}, e.g. {leaks[:3]}")

    no_qmark = sum(
        1 for r in records
        if "?" not in r["question"]
        and not re.match(r"^\s*(explain|describe|compare|walk|design|implement|write|discuss|outline|given|you|a |an |the )", r["question"], re.I)
    )
    generic_topic = sum(1 for r in records if str(r.get("topic")).strip().lower() in ("general", ""))
    if generic_topic:
        warnings.append(f"records with generic topic 'General': {generic_topic}")

    # Semantic near-duplicates from the local embedding cache (if built).
    near_dups = None
    cache_dir = BACKEND / "data" / "question_bank_v3" / "embedding_cache"
    caches = sorted(cache_dir.glob("*.npz")) if cache_dir.exists() else []
    if caches:
        import numpy as np

        data = np.load(caches[-1], allow_pickle=False)
        cache_ids = [str(x) for x in data["ids"]]
        if cache_ids == [str(r.get("id")) for r in records]:
            vec = data["vectors"]
            sims = vec @ vec.T
            np.fill_diagonal(sims, 0)
            pairs = np.argwhere(np.triu(sims) >= args.near_dup_threshold)
            near_dups = [
                {"a": records[i]["_line"], "b": records[j]["_line"], "similarity": round(float(sims[i, j]), 4),
                 "same_role": records[i]["role"] == records[j]["role"]}
                for i, j in pairs
            ]
            if near_dups:
                warnings.append(
                    f"semantic near-duplicates (cosine >= {args.near_dup_threshold}): {len(near_dups)} pairs "
                    f"({sum(p['same_role'] for p in near_dups)} within the same role)"
                )
        else:
            warnings.append(f"embedding cache {caches[-1].name} does not match dataset ids; near-dup check skipped")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    sha = hashlib.sha256(raw).hexdigest()
    if manifest:
        if manifest.get("counts", {}).get("canonical") != len(records):
            errors.append(f"manifest canonical count {manifest.get('counts', {}).get('canonical')} != {len(records)}")
        if manifest.get("canonical_sha256") and manifest["canonical_sha256"] != sha:
            warnings.append("canonical_sha256 in manifest differs from the file (file changed since manifest was written)")

    report = {
        "dataset": str(path.relative_to(BACKEND)) if path.is_relative_to(BACKEND) else str(path),
        "records": len(records),
        "unique_ids": len(ids),
        "unique_questions": len(by_text),
        "sha256": sha,
        "roles": dict(collections.Counter(r.get("role") for r in records).most_common()),
        "difficulty": dict(collections.Counter(str(r.get("difficulty")).lower() for r in records).most_common()),
        "intent": dict(collections.Counter(r.get("intent") for r in records).most_common()),
        "provenance": dict(collections.Counter(r.get("provenance") for r in records).most_common()),
        "questions_without_question_mark_or_imperative": no_qmark,
        "semantic_near_duplicates": near_dups,
        "errors": errors,
        "warnings": warnings,
    }
    summary = {k: v for k, v in report.items() if k != "semantic_near_duplicates"}
    print(json.dumps(summary, indent=2))
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Report written to {args.report}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
