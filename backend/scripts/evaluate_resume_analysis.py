"""Evaluate Stage 1 (deterministic) against the labelled synthetic resumes.

    python scripts/evaluate_resume_analysis.py                 # print summary
    python scripts/evaluate_resume_analysis.py --json out.json # also write full results

Metrics (over labelled skills only; unlabelled skills are not scored):
* recall            = labelled must_detect skills found (matched or partial) / must_detect
* strong precision  = must_detect found as confirmed matches / all labelled skills confirmed
* false positives   = must_not_detect skills reported as confirmed (and, separately, as partial)
* implied violations= implied_only skills reported as confirmed matches
* role separation   = min(relevant role scores) - max(unrelated role scores)
Uses only output fields that exist in older code versions, so it can score a previous commit.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("RESUME_AI_MODE", "off")
BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "tests" / "fixtures"))

from resume_cases import ALL_ROLES, CASES  # noqa: E402

from app.resume_processing.service import get_resume_processing_service  # noqa: E402


def _ensure_catalog() -> None:
    from app.data.catalog import CatalogUnavailable, get_catalog, use_source_bundle_for_tools

    try:
        get_catalog()
    except CatalogUnavailable:
        use_source_bundle_for_tools()  # offline tool: role definitions from data/sources


def evaluate():
    _ensure_catalog()
    service = get_resume_processing_service()
    results = []
    totals = {"must": 0, "found": 0, "strong_tp": 0, "strong_fp": 0, "partial_fp": 0, "implied_violations": 0,
              "role_checks": 0, "role_ok": 0}
    for case in CASES:
        strong, partial, scores = set(), set(), {}
        for role in ALL_ROLES:
            out = service.process(resume_data=case["text"], role=role)
            scores[role] = out.role_match_score
            strong |= {m.topic for m in out.matched_areas}
            partial |= {m.topic for m in (out.partial_matches or [])}
        must = set(case["must_detect"])
        must_not = set(case["must_not_detect"])
        implied = set(case.get("implied_only", []))
        found = must & (strong | partial)
        fp_strong = must_not & strong
        fp_partial = must_not & partial
        implied_bad = implied & strong
        rel = [scores[r] for r in case["relevant_roles"]]
        unrel = [scores[r] for r in case["unrelated_roles"]]
        separation = (min(rel) - max(unrel)) if rel and unrel else None
        role_ok = []
        if rel and unrel:
            role_ok.append(separation >= 15)
        if "max_relevant_score" in case:
            role_ok.append(max(scores.values()) <= case["max_relevant_score"])
        if not rel and unrel:
            role_ok.append(max(unrel) <= 25)
        results.append({
            "id": case["id"],
            "recall": round(len(found) / len(must), 3) if must else None,
            "missed": sorted(must - found),
            "false_positive_confirmed": sorted(fp_strong),
            "false_positive_partial": sorted(fp_partial),
            "implied_reported_as_confirmed": sorted(implied_bad),
            "scores": scores,
            "role_separation": separation,
            "role_checks_passed": all(role_ok) if role_ok else None,
        })
        totals["must"] += len(must)
        totals["found"] += len(found)
        totals["strong_tp"] += len(must & strong)
        totals["strong_fp"] += len(fp_strong)
        totals["partial_fp"] += len(fp_partial)
        totals["implied_violations"] += len(implied_bad)
        totals["role_checks"] += len(role_ok)
        totals["role_ok"] += sum(role_ok)
    summary = {
        "cases": len(CASES),
        "recall": round(totals["found"] / totals["must"], 3),
        "strong_precision": round(totals["strong_tp"] / max(1, totals["strong_tp"] + totals["strong_fp"]), 3),
        "false_positives_confirmed": totals["strong_fp"],
        "false_positives_partial": totals["partial_fp"],
        "implied_reported_as_confirmed": totals["implied_violations"],
        "role_checks_passed": f"{totals['role_ok']}/{totals['role_checks']}",
    }
    return summary, results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", default=None)
    args = parser.parse_args()
    summary, results = evaluate()
    print(json.dumps(summary, indent=2))
    for r in results:
        top = sorted(r["scores"].items(), key=lambda kv: -kv[1])[:2]
        print(f"- {r['id']:18} recall={r['recall']} missed={r['missed']} FP={r['false_positive_confirmed']} "
              f"FP_partial={r['false_positive_partial']} implied_bad={r['implied_reported_as_confirmed']} "
              f"sep={r['role_separation']} ok={r['role_checks_passed']} top={top}")
    if args.json:
        Path(args.json).write_text(json.dumps({"summary": summary, "results": results}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
