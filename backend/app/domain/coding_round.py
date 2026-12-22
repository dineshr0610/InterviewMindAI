"""Stage 3 coding round: candidate context, level, adaptive difficulty and problem selection.

Everything here is deterministic (no LLM, no randomness): the same inputs always select the same problem, and
every selection records *why* it was made. AI may later explain results to the candidate, but it never
selects problems or decides scores.

Inputs come from Stage 1 (role, resume skills, technologies, years of experience) and Stage 2 (per-topic
interview scores, weak topics, final difficulty). Role relevance comes from the database (``role_coding_topics``
blueprints, which are derived automatically from ``role_skills`` for roles that have no curated blueprint),
so new roles need no code changes.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple

LEVELS = ["beginner", "intermediate", "advanced", "expert"]
DIFFICULTIES = ["easy", "medium", "hard"]
# Difficulty a level starts at: (target difficulty, allowed spread)
LEVEL_TARGET = {"beginner": "easy", "intermediate": "medium", "advanced": "medium", "expert": "hard"}
LANGUAGE_NAMES = {
    "python": ("python",), "java": ("java",), "javascript": ("javascript", "js", "node.js", "nodejs", "react"),
    "typescript": ("typescript", "ts"), "cpp": ("c++", "cpp"), "c": ("c",), "sql": ("sql", "postgresql", "mysql",
                                                                                         "sqlite", "t-sql", "pl/sql"),
}
DEFAULT_CONFIG = {"problem_count": 3, "duration_minutes": 75, "max_runs_per_problem": 30}
_WORD = re.compile(r"[a-z0-9+#]+")


def _norm_difficulty(value: Any) -> Optional[str]:
    v = str(value or "").strip().lower()
    return v if v in DIFFICULTIES else None


def _score10(value: Any) -> Optional[float]:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v / 10 if v > 10 else v


# ============================================================================= context (Stage 1 + 2 -> Stage 3)

def map_text_to_topics(text: str, topics: Dict[str, Dict[str, Any]], skill_names: Dict[str, str]) -> List[str]:
    """Map a free-text Stage 2 topic or skill ("React state & hooks", "SQL joins") to coding topic ids by
    word overlap with the topic name, id and linked skill name. Conservative: needs a real word match."""
    words = set(_WORD.findall((text or "").lower()))
    if not words:
        return []
    hits = []
    for tid, t in topics.items():
        vocab = set(_WORD.findall(t["name"].lower())) | set(tid.split("_"))
        skill = skill_names.get(t.get("skill_id") or "", "")
        vocab |= set(_WORD.findall(skill.lower()))
        vocab -= {"and", "the", "of", "from", "scratch", "basic", "fundamentals", "logic", "programming"}
        overlap = words & vocab
        if overlap and (len(overlap) >= 2 or any(len(w) > 3 for w in overlap)):
            hits.append((len(overlap), tid))
    hits.sort(key=lambda x: (-x[0], x[1]))
    return [tid for _, tid in hits[:3]]


def build_candidate_context(*, role: Dict[str, Any], profile: Dict[str, Any], resume_match: Dict[str, Any],
                            final_assessment: Optional[Dict[str, Any]], state: Dict[str, Any],
                            catalog) -> Dict[str, Any]:
    """Snapshot of everything Stage 3 uses about the candidate (stored on the coding session)."""
    role_id = role.get("id")
    requirements = catalog.role_requirements(role_id) if role_id in catalog.roles else {"required": [], "preferred": []}
    skills_text = [str(s) for s in (profile.get("skills") or []) + (profile.get("technologies") or [])]
    resume_skills = sorted({*(resume_match.get("matching_skills") or []), *skills_text})[:60]
    lowered = " ".join(resume_skills).lower()
    claimed_languages = sorted(lang for lang, names in LANGUAGE_NAMES.items()
                               if any(re.search(rf"(?<![a-z+#]){re.escape(n)}(?![a-z+#])", lowered) for n in names))
    fa = final_assessment or {}
    topic_scores: Dict[str, float] = {}
    for topic, score in (fa.get("topic_scores") or {}).items():
        s = _score10(score)
        if s is not None:
            topic_scores[topic] = round(s, 2)
    tech = _score10(fa.get("technical_performance"))
    if tech is None and state.get("technical_scores"):
        scores = [_score10(x) for x in state["technical_scores"] if _score10(x) is not None]
        tech = round(sum(scores) / len(scores), 2) if scores else None
    weak_text = [str(w.get("topic") if isinstance(w, dict) else w) for w in (fa.get("weaknesses") or {}).get("technical", [])]
    weak_text += [t for t, s in topic_scores.items() if s <= 5]
    weak_text += [str(s) for s in (resume_match.get("missing_skills") or [])][:10]
    strong_text = [t for t, s in topic_scores.items() if s >= 7.5]
    skill_names = {sid: s["name"] for sid, s in catalog.skills.items()}
    weak_topics = sorted({tid for text in weak_text for tid in map_text_to_topics(text, catalog.coding_topics, skill_names)})
    strong_topics = sorted({tid for text in strong_text for tid in map_text_to_topics(text, catalog.coding_topics, skill_names)}
                           - set(weak_topics))
    years = profile.get("years_experience")
    try:
        years = float(years) if years is not None else None
    except (TypeError, ValueError):
        years = None
    return {
        "role_id": role_id, "role_name": role.get("name"),
        "years_experience": years,
        "resume_skills": resume_skills,
        "claimed_languages": claimed_languages,
        "role_languages": [str(x).lower() for x in (role.get("languages") or [])],
        "required_skills": requirements.get("required", []), "preferred_skills": requirements.get("preferred", []),
        "missing_skills": list(resume_match.get("missing_skills") or [])[:20],
        "stage2": {
            "measured": tech is not None,
            "technical_score": tech,                     # 0-10
            "questions_answered": fa.get("questions_answered") or len(state.get("technical_scores") or []),
            "final_difficulty": _norm_difficulty(state.get("current_difficulty")),
            "topic_scores": topic_scores,
            "weak_topics_text": weak_text[:15],
            "strong_topics_text": strong_text[:15],
        },
        "weak_topics": weak_topics,
        "strong_topics": strong_topics,
    }


def initial_level(context: Dict[str, Any]) -> Tuple[str, str]:
    """(level, reason). Measured Stage 2 performance dominates self-reported experience."""
    years = context.get("years_experience")
    years_level = None
    if years is not None:
        years_level = "beginner" if years < 1 else "intermediate" if years < 3 else "advanced" if years < 6 else "expert"
    stage2 = context.get("stage2") or {}
    score = stage2.get("technical_score")
    if stage2.get("measured") and score is not None:
        perf = "beginner" if score < 4 else "intermediate" if score < 6.5 else "advanced" if score < 8.5 else "expert"
        if years_level and LEVELS.index(perf) > LEVELS.index(years_level) + 1:
            perf = LEVELS[LEVELS.index(years_level) + 1]
            return perf, (f"Stage 2 score {score:.1f}/10 suggests a higher level; capped one step above the "
                          f"{years:g} years of experience reported in the resume.")
        return perf, f"Stage 2 technical score {score:.1f}/10" + (f" ({years:g} years reported)" if years is not None else "")
    if years_level:
        return years_level, f"No Stage 2 score available; based on {years:g} years of experience reported in the resume."
    return "beginner", "No Stage 2 score and no experience information; starting at the beginner level."


def next_target(current: str, outcome: Optional[Dict[str, Any]], history: List[Dict[str, Any]]) -> Tuple[str, str]:
    """Controlled adaptive difficulty.

    * fully correct with good efficiency -> one step harder
    * partially correct (>= 50% of tests) -> same difficulty
    * mostly incorrect -> one step easier, but never more than one step below the starting target and never
      two easier steps in a row (avoids a slide into trivial problems)
    """
    if not outcome:
        return current, "No previous result in this session."
    idx = DIFFICULTIES.index(current)
    ratio = outcome.get("correctness_ratio") or 0.0
    efficient = (outcome.get("efficiency_score") or 0) >= 0.8 * 15 or outcome.get("efficiency_score") is None
    if ratio >= 0.999 and efficient:
        new = DIFFICULTIES[min(idx + 1, 2)]
        why = "Previous problem fully correct and efficient" + (" (already at hardest level)." if new == current else ": harder problem.")
        return new, why
    if ratio >= 0.5:
        return current, f"Previous problem partially correct ({ratio:.0%} of tests): same difficulty."
    last_two_down = len(history) >= 2 and all(h.get("direction") == "down" for h in history[-2:])
    start = history[0].get("target") if history else current
    floor = max(0, DIFFICULTIES.index(start) - 1) if start in DIFFICULTIES else 0
    if last_two_down or idx <= floor:
        return current, f"Previous problem mostly incorrect ({ratio:.0%}); difficulty held to avoid repeated easier problems."
    return DIFFICULTIES[idx - 1], f"Previous problem mostly incorrect ({ratio:.0%}): one step easier."


# ============================================================================= selection

def role_topic_weights(role_id: str, catalog) -> Dict[str, Dict[str, Any]]:
    """Blueprint for the role from the catalogue (role_coding_topics)."""
    return dict(catalog.role_coding_topics.get(role_id) or {})


def relevance(problem: Dict[str, Any], weights: Dict[str, Dict[str, Any]], role_id: str) -> Tuple[float, List[str]]:
    topics = problem.get("topics") or []
    primary = problem.get("primary_topic")
    matched = [t for t in topics if t in weights]
    score = sum(weights[t]["weight"] * (2.0 if t == primary else 1.0) for t in matched)
    if role_id in (problem.get("roles") or []):
        score += 0.5
    return score, matched


def _tiebreak(seed: str, problem_id: str) -> float:
    return int(hashlib.sha256(f"{seed}:{problem_id}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def select_problem(*, context: Dict[str, Any], catalog, available_languages: Iterable[str], target: str,
                   history: List[Dict[str, Any]], seed: str, languages_for_problem) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Pick the next problem and explain the choice. Raises LookupError if nothing relevant is runnable."""
    role_id = context["role_id"]
    weights = role_topic_weights(role_id, catalog)
    if not weights:
        raise LookupError(f"No coding blueprint for role '{role_id}'. Import the dataset (role_coding_topics).")
    done = {h["problem_id"] for h in history}
    covered_topics = {t for h in history for t in h.get("topics", [])}
    previous_primary = history[-1].get("primary_topic") if history else None
    weak = set(context.get("weak_topics") or []) | {t for h in history if (h.get("correctness_ratio") or 0) < 0.5
                                                     for t in h.get("topics", [])}
    preferred_langs = [l for l in (context.get("claimed_languages") or []) + (context.get("role_languages") or [])]
    # Curated role mappings are authoritative; topic relevance alone is only used for roles that have no
    # mapped problems yet (e.g. a role added later), so generic problems are never stretched across roles.
    role_has_mappings = any(role_id in (p.get("roles") or []) for p in catalog.coding_problems)
    candidates = []
    for p in catalog.coding_problems:
        if p["id"] in done or (not p.get("signature") and p.get("kind", "function") == "function"):
            continue
        langs = languages_for_problem(p)
        if not langs:
            continue
        if role_has_mappings and role_id not in (p.get("roles") or []):
            continue
        rel, matched = relevance(p, weights, role_id)
        if rel < 0.5 or not matched:
            continue  # unrelated to the role
        diff = p["difficulty"].lower()
        fit = 1.0 - 0.45 * abs(DIFFICULTIES.index(diff) - DIFFICULTIES.index(target))
        new_topics = [t for t in matched if t not in covered_topics]
        weak_hit = [t for t in matched if t in weak]
        # SQL / MongoDB / script problems: the language is part of the topic, not a candidate preference.
        lang_fit = 1.0 if p.get("kind", "function") != "function" or any(l in langs for l in preferred_langs) else 0.7
        # Topic breadth is capped (problems tagged with many topics must not outrank a candidate's weak area).
        score = (rel * 1.0 + 0.6 * min(2, len(new_topics)) + 2.5 * min(1, len(weak_hit))) * fit * lang_fit
        if p.get("primary_topic") and p.get("primary_topic") == previous_primary:
            score *= 0.6
        if (p.get("source_id") or "").startswith(("openai_humaneval", "google_mbpp")):
            score *= 0.8  # widely published benchmarks: prefer curated interview problems when equivalent
        candidates.append((round(score, 4), _tiebreak(seed, p["id"]), p, {
            "relevance": round(rel, 3), "matched_topics": matched, "new_topics": new_topics, "weak_topics": weak_hit,
            "difficulty_fit": round(fit, 2), "language_fit": lang_fit, "languages": langs,
        }))
    if not candidates:
        raise LookupError("No role-relevant coding problem can be run with the languages available on this server.")
    candidates.sort(key=lambda c: (-c[0], -c[1]))
    score, _, problem, parts = candidates[0]
    topic_names = {tid: t["name"] for tid, t in catalog.coding_topics.items()}
    why = [f"Relevant to {context.get('role_name') or role_id}: " + ", ".join(topic_names.get(t, t) for t in parts["matched_topics"])]
    if parts["weak_topics"]:
        why.append("Targets weak area(s): " + ", ".join(topic_names.get(t, t) for t in parts["weak_topics"]))
    if parts["new_topics"] and history:
        why.append("Covers topic(s) not yet assessed in this round: " + ", ".join(topic_names.get(t, t) for t in parts["new_topics"]))
    why.append(f"Difficulty {problem['difficulty'].lower()} for target {target}.")
    reason = {"target_difficulty": target, "score": score, "why": why, **parts,
              "candidates_considered": len(candidates),
              "runner_up": candidates[1][2]["id"] if len(candidates) > 1 else None}
    return problem, reason


# ============================================================================= Stage 3 -> Stage 4 summary

def build_summary(*, session: Dict[str, Any], problems: List[Dict[str, Any]], catalog) -> Dict[str, Any]:
    """Structured coding-round result consumed by Stage 4 (final report + training roadmap).

    ``problems``: per session problem ``{position, problem_id, status, language, evaluation, execution,
    opened_at, submitted_at, selection}`` with the stored server-side results (or None).
    Unsubmitted problems score 0.
    """
    topic_names = {tid: t["name"] for tid, t in catalog.coding_topics.items()}
    rows = []
    topic_scores: Dict[str, List[float]] = {}
    skipped_topics: set = set()
    lang_scores: Dict[str, List[float]] = {}
    passed = total = 0
    eff_assessed = eff_met = 0
    eff_fractions: List[float] = []
    quality_values: List[float] = []
    minutes_used: List[float] = []
    for p in sorted(problems, key=lambda x: x["position"]):
        problem = catalog.coding_problem(p["problem_id"]) or {}
        ev = p.get("evaluation") or {}
        ex = p.get("execution") or {}
        score = float(ev.get("score") or 0.0) if p["status"] == "submitted" else 0.0
        if p["status"] == "submitted":
            passed += ex.get("passed") or 0
            total += ex.get("total") or 0
        # Skill evidence comes from submitted problems only: a skipped (or unopened) problem scores 0 in the round,
        # but says nothing about the candidate's ability on its topics, so those topics are "not assessed".
        for topic in problem.get("topics") or []:
            if p["status"] == "submitted":
                topic_scores.setdefault(topic, []).append(score)
            else:
                skipped_topics.add(topic)
        if p.get("language") and p["status"] == "submitted":
            lang_scores.setdefault(p["language"], []).append(score)
        complexity = (ev.get("breakdown") or {}).get("complexity") or {}
        if complexity.get("status") in ("estimated", "measured"):
            eff_assessed += 1
            eff_fractions.append(min(1.0, float(ev.get("efficiency_score") or 0) / 15.0))
            if (ev.get("efficiency_score") or 0) >= 12:
                eff_met += 1
        if ev.get("quality_score") is not None and p["status"] == "submitted" and (ex.get("passed") or 0) > 0:
            quality_values.append(float(ev["quality_score"]) / 15 * 10)
        if p.get("opened_at") and p.get("submitted_at"):
            minutes_used.append(max(0.0, (p["submitted_at"] - p["opened_at"]).total_seconds() / 60))
        rows.append({
            "position": p["position"], "problem_id": p["problem_id"], "title": problem.get("title"),
            "difficulty": (problem.get("difficulty") or "").lower(), "primary_topic": problem.get("primary_topic"),
            "topics": problem.get("topics") or [], "status": p["status"], "language": p.get("language"),
            "score": round(score, 1), "tests_passed": ex.get("passed"), "tests_total": ex.get("total"),
            "hidden_passed": ex.get("hidden_passed"), "hidden_total": ex.get("hidden_total"),
            "execution_status": ex.get("status"), "complexity": complexity.get("status"),
            "estimated_minutes": problem.get("estimated_minutes"),
            "selection_reason": (p.get("selection") or {}).get("why"),
        })
    submitted = [r for r in rows if r["status"] == "submitted"]
    coding_score = round(sum(r["score"] for r in rows) / len(rows), 1) if rows else None
    skill_perf = {topic_names.get(t, t): {"topic_id": t, "score": round(sum(v) / len(v), 1), "problems": len(v)}
                  for t, v in topic_scores.items()}
    weak = sorted((k for k, v in skill_perf.items() if v["score"] < 50), key=lambda k: skill_perf[k]["score"])
    strong = sorted((k for k, v in skill_perf.items() if v["score"] >= 80), key=lambda k: -skill_perf[k]["score"])
    weak_ids = {skill_perf[k]["topic_id"] for k in weak}
    done = {r["problem_id"] for r in rows}
    role_id = session.get("role_id")
    role_topics = set(catalog.role_coding_topics.get(role_id, {}))
    # Same rule as selection: when the role has curated mappings, only recommend problems mapped to it (a shared
    # topic tag alone would recommend, e.g., retrieval problems to a backend candidate).
    role_has_mappings = any(role_id in (p.get("roles") or []) for p in catalog.coding_problems)
    practice = []
    for p in catalog.coding_problems:
        topics = set(p.get("topics") or [])
        if p["id"] in done or not weak_ids & topics or not (topics & role_topics):
            continue
        if role_has_mappings and role_id not in (p.get("roles") or []):
            continue
        practice.append({"problem_id": p["id"], "title": p["title"], "difficulty": p["difficulty"].lower(),
                         "topics": [topic_names.get(t, t) for t in sorted(topics & weak_ids)]})
    practice.sort(key=lambda x: ({"easy": 0, "medium": 1, "hard": 2}.get(x["difficulty"], 1), x["problem_id"]))
    total_minutes = None
    if session.get("started_at") and session.get("completed_at"):
        total_minutes = round((session["completed_at"] - session["started_at"]).total_seconds() / 60, 1)
    context = session.get("context") or {}
    return {
        "version": "stage3-summary-v1",
        "session_id": str(session.get("id")),
        "role_id": session.get("role_id"),
        "level": {"start": context.get("level"), "reason": context.get("level_reason")},
        "problems_attempted": sum(1 for r in rows if r["status"] == "submitted" or r["language"]),
        "problems_completed": len(submitted),
        "problems_fully_solved": sum(1 for r in submitted if r["tests_total"] and r["tests_passed"] == r["tests_total"]),
        "test_success_rate": round(passed / total, 4) if total else None,
        "coding_score": coding_score,
        "language_proficiency": {l: {"problems": len(v), "average_score": round(sum(v) / len(v), 1)}
                                 for l, v in lang_scores.items()},
        "skill_performance": skill_perf,
        "weak_areas": weak, "strong_areas": strong,
        "not_assessed_areas": sorted(topic_names.get(t, t) for t in skipped_topics if t not in topic_scores),
        "complexity_understanding": ({"assessed": eff_assessed, "met_expected": eff_met,
                                      # graded: the mean efficiency score, so partial credit counts (was met/assessed)
                                      "rate": round(sum(eff_fractions) / eff_assessed, 2)} if eff_assessed else
                                     {"assessed": 0, "met_expected": 0, "rate": None,
                                      "note": "Not enough passing submissions to assess complexity."}),
        "code_quality": ({"average_score_10": round(sum(quality_values) / len(quality_values), 1),
                          "method": "deterministic checks"} if quality_values else
                         {"average_score_10": None, "note": "Not assessed: no submission passed any test."}),
        "time_management": {"minutes_per_problem": [round(m, 1) for m in minutes_used], "total_minutes": total_minutes,
                            "estimated_minutes": sum(r["estimated_minutes"] or 0 for r in rows) or None,
                            "time_limit_minutes": (session.get("config") or {}).get("duration_minutes"),
                            "ended_by": session.get("ended_by")},
        "recommended_practice": practice[:8],
        "problems": rows,
    }


def legacy_coding_result(summary: Dict[str, Any]) -> Dict[str, Any]:
    """Shape consumed by the existing Stage 4 code (assessment.py / training_plan.py), plus the full summary."""
    rows = summary["problems"]
    submitted = [r for r in rows if r["status"] == "submitted"]
    weakest = min(submitted or rows, key=lambda r: r["score"], default=None)
    passed = sum(r["tests_passed"] or 0 for r in submitted)
    total = sum(r["tests_total"] or 0 for r in submitted)
    rate = (summary.get("complexity_understanding") or {}).get("rate")
    return {
        "coding_score": round((summary["coding_score"] or 0) / 10, 2),
        "passed": passed, "total": total, "failed": total - passed,
        "coding_topic": (weakest or {}).get("primary_topic"),
        "compile_error": next(("A submission did not compile." for r in submitted
                               if r["execution_status"] == "compile_error"), None),
        "runtime_error": None,
        "algorithm_quality": round(rate * 10, 1) if rate is not None else None,
        "complexity_score": round(rate * 10, 1) if rate is not None else None,
        "code_quality": (summary.get("code_quality") or {}).get("average_score_10"),
        "problem": {"title": (weakest or {}).get("title"), "coding_topic": (weakest or {}).get("primary_topic")},
        "source": "stage3_coding_round",
        "coding_round": summary,
    }
