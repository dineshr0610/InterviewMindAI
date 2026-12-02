"""Stage 3 coding dataset: load, validate, verify and report.

Source layout (documented in ``data/sources/coding/README.md``)::

    data/sources/coding/
        taxonomy.json            coding topics (linked to the Stage 1 skills catalogue)
        role_blueprints.json     per-role topic weights
        sources.json             dataset sources with licence / redistribution terms
        problems/<id>/problem.json
        problems/<id>/solutions/<language>.<ext>   one or more reference solutions
        verification.json        written by ``scripts/coding_dataset.py verify``

Pipeline: ``load_dataset`` -> ``validate`` (static checks) -> ``verify`` (every reference solution is
executed in the real sandbox against every example and hidden test) -> ``quality_report``.
Only problems that pass validation AND whose current content hash has a passing verification record are
importable; everything else is reported, never silently imported.
"""

from __future__ import annotations

import hashlib
import json
import time
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from app.execution.judge import COMPARISON_MODES
from app.execution.types import check_value, uses_json, validate_signature

ROOT = Path(__file__).resolve().parents[2] / "data" / "sources" / "coding"
SOLUTION_EXT = {"python": "py", "javascript": "js", "typescript": "ts", "java": "java", "cpp": "cpp", "c": "c", "sql": "sql",
                "mongodb": "json", "bash": "sh"}
EXT_LANGUAGE = {v: k for k, v in SOLUTION_EXT.items()}
DIFFICULTIES = ("easy", "medium", "hard")
LEVELS = ("beginner", "intermediate", "advanced", "expert")
KINDS = ("function", "sql", "mongo", "stdio")
# What a problem assesses (independent of how it is executed). Framework/debugging labels are only valid when the
# problem really requires the framework's concepts / really is a fix-the-bug task.
EXERCISE_TYPES = ("dsa", "language_specific", "sql", "mongodb", "framework", "scripting", "debugging", "practical")
CONTENT_TYPES = ("original", "external")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PERMITTED_LICENSES = {"project-internal", "MIT", "CC-BY-4.0", "CC0-1.0", "Apache-2.0", "BSD-3-Clause"}
MINUTES_BY_DIFFICULTY = {"easy": (5, 25), "medium": (10, 45), "hard": (20, 75)}
_ID = re.compile(r"^[a-z][a-z0-9_]{2,79}$")
_WORD = re.compile(r"[a-z0-9]+")


@dataclass
class Problem:
    id: str
    data: Dict[str, Any]
    solutions: Dict[str, str]
    path: Path
    content_hash: str = ""
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class Dataset:
    root: Path
    taxonomy: Dict[str, Any]
    blueprints: Dict[str, Any]
    sources: Dict[str, Dict[str, Any]]
    problems: List[Problem]
    verification: Dict[str, Any]
    version: str


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def content_hash(data: Dict[str, Any], solutions: Dict[str, str]) -> str:
    material = json.dumps({"problem": data, "solutions": solutions}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def load_dataset(root: Path = ROOT) -> Dataset:
    taxonomy = _read_json(root / "taxonomy.json")
    blueprints = _read_json(root / "role_blueprints.json")
    sources = {s["id"]: s for s in _read_json(root / "sources.json")["sources"]}
    problems: List[Problem] = []
    for directory in sorted((root / "problems").iterdir()) if (root / "problems").exists() else []:
        if not directory.is_dir():
            continue
        pfile = directory / "problem.json"
        solutions: Dict[str, str] = {}
        sol_dir = directory / "solutions"
        if sol_dir.exists():
            for f in sorted(sol_dir.iterdir()):
                lang = EXT_LANGUAGE.get(f.suffix.lstrip("."))
                if lang and f.stem == lang:
                    solutions[lang] = f.read_text(encoding="utf-8")
        try:
            data = _read_json(pfile)
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(Problem(directory.name, {}, solutions, directory, errors=[f"problem.json unreadable: {exc}"]))
            continue
        problems.append(Problem(directory.name, data, solutions, directory, content_hash(data, solutions)))
    vfile = root / "verification.json"
    verification = _read_json(vfile) if vfile.exists() else {"problems": {}}
    version = _read_json(root / "sources.json").get("dataset_version", "0")
    return Dataset(root, taxonomy, blueprints, sources, problems, verification, version)


# ============================================================================= static validation

def _test_key(test: Dict[str, Any]) -> str:
    for key in ("args", "data", "stdin"):
        if key in test:
            return json.dumps(test[key], sort_keys=True)
    return "null"


def _validate_problem(p: Problem, topics: set, roles: set, sources: Dict[str, Dict[str, Any]],
                      supported_languages: Dict[str, Any], skill_names: Optional[set] = None) -> None:
    d = p.data
    e, w = p.errors, p.warnings
    if not d:
        return
    if d.get("id") != p.id or not _ID.match(p.id):
        e.append("id must be snake_case and equal to the directory name")
    for key in ("title", "statement", "input_format", "output_format", "constraints", "difficulty", "interview_level",
                "estimated_minutes", "time_limit_ms", "memory_limit_mb", "primary_topic", "topics", "comparison",
                "examples", "tests", "reference_time_complexity", "reference_space_complexity", "optimal_approach",
                "common_mistakes", "source"):
        if d.get(key) in (None, "", []):
            e.append(f"missing required field '{key}'")
    for key, limit in (("title", 200), ("reference_time_complexity", 200), ("reference_space_complexity", 200)):
        if isinstance(d.get(key), str) and len(d[key]) > limit:
            e.append(f"{key} is longer than {limit} characters (database column limit)")
    kind = d.get("kind", "function")
    if kind not in KINDS:
        e.append(f"kind must be one of {KINDS}")
    if d.get("difficulty") not in DIFFICULTIES:
        e.append(f"difficulty must be one of {DIFFICULTIES}")
    if d.get("interview_level") not in LEVELS:
        e.append(f"interview_level must be one of {LEVELS}")
    tl, ml = d.get("time_limit_ms"), d.get("memory_limit_mb")
    if not isinstance(tl, int) or not 100 <= tl <= 10000:
        e.append("time_limit_ms must be an integer in [100, 10000]")
    if not isinstance(ml, int) or not 32 <= ml <= 512:
        e.append("memory_limit_mb must be an integer in [32, 512]")
    minutes = d.get("estimated_minutes")
    if isinstance(minutes, int) and d.get("difficulty") in MINUTES_BY_DIFFICULTY:
        lo, hi = MINUTES_BY_DIFFICULTY[d["difficulty"]]
        if not lo <= minutes <= hi:
            w.append(f"estimated_minutes={minutes} is unusual for a {d['difficulty']} problem ({lo}-{hi})")
    unknown_topics = [t for t in (d.get("topics") or []) if t not in topics]
    if unknown_topics:
        e.append(f"unknown topics: {unknown_topics}")
    if d.get("primary_topic") and d.get("primary_topic") not in (d.get("topics") or []):
        e.append("primary_topic must also be listed in topics")
    unknown_roles = [r for r in (d.get("roles") or []) if r not in roles]
    if unknown_roles:
        e.append(f"unknown roles: {unknown_roles}")
    if not isinstance(d.get("common_mistakes"), list):
        e.append("common_mistakes must be a list")
    # Format 2.1 metadata (required for every problem; existing problems were backfilled from the audit)
    if d.get("exercise_type") not in EXERCISE_TYPES:
        e.append(f"exercise_type must be one of {EXERCISE_TYPES}")
    if d.get("content_type") not in CONTENT_TYPES:
        e.append(f"content_type must be one of {CONTENT_TYPES}")
    elif d.get("content_type") == "original" and (d.get("source") or {}).get("id") != "interviewmind_curated":
        e.append("original content must use source.id 'interviewmind_curated'")
    elif d.get("content_type") == "external" and (d.get("source") or {}).get("id") == "interviewmind_curated":
        e.append("external content must reference its external source")
    if not isinstance(d.get("collected_on"), str) or not _DATE.match(d.get("collected_on", "")):
        e.append("collected_on must be a YYYY-MM-DD date")
    skills = d.get("skills")
    if not isinstance(skills, list) or not skills:
        e.append("skills must list the Stage 1 skills this problem directly assesses")
    elif skill_names is not None:
        unknown = [x for x in skills if x not in skill_names]
        if unknown:
            e.append(f"unknown skills (not in the skills catalogue): {unknown}")
    if d.get("content_type") == "external" and not ((d.get("source") or {}).get("url") and (d.get("source") or {}).get("original_id")):
        e.append("external problems need source.url and source.original_id")
    drivers = d.get("drivers")
    if drivers is not None:
        ok_langs = {"python", "javascript", "typescript", "java"}
        if not isinstance(drivers, dict) or not drivers or not set(drivers) <= ok_langs:
            e.append(f"drivers must map languages in {sorted(ok_langs)} to hidden driver code")
        else:
            if sorted(d.get("languages") or []) != sorted(drivers):
                e.append("problems with drivers must set languages to exactly the driver languages")
            if not all(lang in (d.get("starter_overrides") or {}) for lang in drivers):
                e.append("problems with drivers need starter_overrides for every driver language")
            if "java" in drivers and "class Driver" not in drivers["java"]:
                e.append("the Java driver must define 'class Driver' with a static method named like the signature")
    reqs = d.get("runtime_requirements")
    if reqs is not None:
        if not isinstance(reqs, list) or not set(reqs) <= {"numpy", "pandas"}:
            e.append("runtime_requirements may only contain 'numpy' and 'pandas'")
        elif d.get("languages") != ["python"]:
            e.append("problems with runtime_requirements must set languages to ['python']")
    overrides = d.get("starter_overrides")
    if overrides is not None:
        if not isinstance(overrides, dict) or not all(isinstance(v, str) and v.strip() for v in overrides.values()):
            e.append("starter_overrides must map language -> starter code")
    if d.get("exercise_type") == "debugging" and not overrides:
        e.append("debugging exercises must provide the buggy code in starter_overrides")
    sup = d.get("supersedes")
    if sup is not None and (not isinstance(sup, list) or not all(isinstance(x, str) and x for x in sup)):
        e.append("supersedes must be a list of problem ids")

    comparison = d.get("comparison") or {}
    if comparison.get("mode") not in COMPARISON_MODES:
        e.append(f"comparison.mode must be one of {COMPARISON_MODES}")

    src = d.get("source") or {}
    registered = sources.get(src.get("id"))
    if not registered:
        e.append(f"source.id {src.get('id')!r} is not registered in sources.json")
    else:
        if registered.get("license") not in PERMITTED_LICENSES:
            e.append(f"source licence {registered.get('license')!r} is not in the permitted list")
        if registered.get("redistribution") != "allowed":
            e.append("source does not permit redistribution of problem content")
        if registered.get("requires_attribution") and not (src.get("attribution") or registered.get("attribution")):
            e.append("source requires attribution but none is recorded")

    examples, tests = d.get("examples") or [], d.get("tests") or []
    if len(examples) < 1:
        e.append("at least one example is required")
    if len(tests) < 3:
        e.append("at least three hidden tests are required")
    keys = [_test_key(t) for t in examples + tests]
    dupes = [k for k, c in Counter(keys).items() if c > 1]
    if dupes:
        e.append(f"{len(dupes)} duplicate test case(s) (same input)")

    if kind == "function":
        sig = d.get("signature")
        sig_errors = validate_signature(sig) if sig else ["missing signature"]
        e += [f"signature: {x}" for x in sig_errors]
        if not sig_errors:
            n = len(sig["params"])
            for label, cases in (("example", examples), ("test", tests)):
                for i, case in enumerate(cases):
                    args = case.get("args")
                    if not isinstance(args, list) or len(args) != n:
                        e.append(f"{label} {i}: args must be a list of {n} values")
                        continue
                    for param, value in zip(sig["params"], args):
                        e += [f"{label} {i}: {x}" for x in check_value(param["type"], value, param["name"])[:2]]
                    if "expected" not in case:
                        e.append(f"{label} {i}: missing expected")
                    else:
                        e += [f"{label} {i}: {x}" for x in check_value(sig["returns"], case["expected"], "expected")[:2]]
            allowed = d.get("languages")
            compatible = {lang for lang, spec in supported_languages.items() if spec.supports(d)}
            if allowed:
                bad = [lang for lang in allowed if lang not in compatible]
                if bad:
                    e.append(f"languages {bad} cannot express this signature")
            for lang in p.solutions:
                if lang not in compatible or (allowed and lang not in allowed):
                    e.append(f"reference solution in {lang}, which this problem does not support")
            if not compatible:
                e.append("no language can express this signature")
            if uses_json(sig) and not allowed:
                w.append("json-typed signature: only Python/JavaScript/TypeScript are offered")
    elif kind == "mongo":
        if comparison.get("mode") not in ("exact", "unordered"):
            e.append("mongo problems use comparison.mode 'exact' (order matters) or 'unordered'")
        for label, cases in (("example", examples), ("test", tests)):
            for i, case in enumerate(cases):
                data = case.get("data")
                if not isinstance(data, dict) or not all(isinstance(v, list) and all(isinstance(x, dict) for x in v)
                                                         for v in data.values()):
                    e.append(f"{label} {i}: data must map collection names to lists of documents")
                if not isinstance(case.get("expected"), list):
                    e.append(f"{label} {i}: expected must be the list of result documents")
        if set(p.solutions) - {"mongodb"}:
            e.append("mongo problems take a single solutions/mongodb.json reference query")
    elif kind == "stdio":
        if comparison.get("mode") != "text":
            e.append("stdio problems must use comparison.mode 'text'")
        for label, cases in (("example", examples), ("test", tests)):
            for i, case in enumerate(cases):
                if not isinstance(case.get("stdin"), str) or not isinstance(case.get("expected"), str):
                    e.append(f"{label} {i}: stdio tests need string 'stdin' and 'expected'")
        if set(p.solutions) - {"python", "bash"}:
            e.append("stdio problems support python and bash solutions")
        if d.get("languages") and set(d["languages"]) - {"python", "bash"}:
            e.append("stdio problems support only python and bash")
    else:
        sql = d.get("sql") or {}
        if not isinstance(sql.get("schema"), str) or "CREATE TABLE" not in sql.get("schema", "").upper():
            e.append("sql.schema must contain CREATE TABLE statements")
        if comparison.get("mode") != "sql_rows":
            e.append("sql problems must use comparison.mode 'sql_rows'")
        for label, cases in (("example", examples), ("test", tests)):
            for i, case in enumerate(cases):
                if not isinstance(case.get("data"), str):
                    e.append(f"{label} {i}: data must be SQL INSERT statements")
                exp = case.get("expected")
                if not (isinstance(exp, dict) and isinstance(exp.get("columns"), list) and isinstance(exp.get("rows"), list)):
                    e.append(f"{label} {i}: expected must be {{columns, rows}}")
                elif any(len(r) != len(exp["columns"]) for r in exp["rows"]):
                    e.append(f"{label} {i}: every row must have one value per column")
        if set(p.solutions) - {"sql"}:
            e.append("sql problems take a single sql.sql reference solution")

    if not p.solutions:
        e.append("no reference solution")
    for i, ex in enumerate(examples):
        if not ex.get("explanation"):
            w.append(f"example {i} has no explanation")


def _tokens(text: str) -> set:
    return set(_WORD.findall((text or "").lower()))


def _near_duplicates(problems: List[Problem]) -> List[Tuple[str, str, float]]:
    found = []
    items = [(p.id, _tokens(p.data.get("title", "") + " " + p.data.get("statement", ""))) for p in problems if p.data]
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][1], items[j][1]
            if not a or not b:
                continue
            jaccard = len(a & b) / len(a | b)
            if jaccard >= 0.8:
                found.append((items[i][0], items[j][0], round(jaccard, 2)))
    return found


def validate(ds: Dataset, skill_names: Optional[set] = None, role_ids: Optional[set] = None) -> Dict[str, Any]:
    """Static validation. ``skill_names``/``role_ids`` come from the catalogue being built; when omitted
    (stand-alone CLI use) they are read from the canonical catalogue sources."""
    from app.execution.languages import LANGUAGES

    topics = {t["id"] for t in ds.taxonomy["topics"]}
    if role_ids is None:
        role_catalog = _read_json(ds.root.parent / "roles" / "role_catalog.json")
        role_ids = {r["id"] for r in role_catalog["roles"]}
    roles = role_ids
    issues: Dict[str, Any] = {"taxonomy": [], "blueprints": [], "duplicates": []}
    if skill_names is None:
        from app.data.bundle import build_bundle  # Stage 1 skills, for topic -> skill links

        skill_names = {s["name"] for s in build_bundle().tables["skills"]}
    for t in ds.taxonomy["topics"]:
        if t.get("skill") and t["skill"] not in skill_names:
            issues["taxonomy"].append(f"topic {t['id']}: skill {t['skill']!r} is not in the skills catalogue")
        if t.get("category") not in ds.taxonomy["categories"]:
            issues["taxonomy"].append(f"topic {t['id']}: unknown category {t.get('category')!r}")
    for rid, bp in ds.blueprints["roles"].items():
        if rid not in roles:
            issues["blueprints"].append(f"blueprint for unknown role {rid}")
        for entry in bp["topics"]:
            if entry["topic"] not in topics:
                issues["blueprints"].append(f"{rid}: unknown topic {entry['topic']}")
            if entry.get("requirement") not in ("required", "preferred"):
                issues["blueprints"].append(f"{rid}: requirement must be required/preferred")
            if entry.get("proficiency") not in LEVELS:
                issues["blueprints"].append(f"{rid}: proficiency must be one of {LEVELS}")

    ids = Counter(p.id for p in ds.problems)
    for p in ds.problems:
        _validate_problem(p, topics, roles, ds.sources, LANGUAGES, skill_names)
        if ids[p.id] > 1:
            p.errors.append("duplicate problem id")
    test_sets: Dict[str, str] = {}
    for p in ds.problems:
        if not p.data:
            continue
        fingerprint = hashlib.sha256(json.dumps(
            sorted(_test_key(t) for t in (p.data.get("examples") or []) + (p.data.get("tests") or []))).encode()).hexdigest()
        if fingerprint in test_sets:
            p.errors.append(f"identical test set to problem {test_sets[fingerprint]}")
            issues["duplicates"].append({"a": test_sets[fingerprint], "b": p.id, "reason": "identical tests"})
        test_sets[fingerprint] = p.id
    for a, b, score in _near_duplicates(ds.problems):
        issues["duplicates"].append({"a": a, "b": b, "reason": f"statement similarity {score}"})
        next(p for p in ds.problems if p.id == b).warnings.append(f"statement is very similar to {a} ({score})")
    return issues


# ============================================================================= verification (executes code)

def runtime_problem(data: Dict[str, Any]) -> Dict[str, Any]:
    """The subset of a problem the execution engine needs."""
    out = {"id": data["id"], "kind": data.get("kind", "function"), "time_limit_ms": data["time_limit_ms"],
           "memory_limit_mb": data["memory_limit_mb"], "comparison": data["comparison"],
           "languages": data.get("languages"), "runtime_requirements": data.get("runtime_requirements"),
           "drivers": data.get("drivers")}
    if out["kind"] == "sql":
        out["sql"] = data["sql"]
    elif out["kind"] == "function":
        out["signature"] = data["signature"]
    return out


def runtime_tests(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    key = {"sql": "data", "mongo": "data", "stdio": "stdin"}.get(data.get("kind"), "args")
    tests = [{key: t[key], "expected": t["expected"], "visibility": "example"} for t in data["examples"]]
    tests += [{key: t[key], "expected": t["expected"], "visibility": "hidden"} for t in data["tests"]]
    return tests


def verify(ds: Dataset, only: Optional[Iterable[str]] = None, force: bool = False, log=print,
           checkpoint: bool = True) -> Dict[str, Any]:
    """Execute every reference solution against every test in the sandbox and check that a wrong submission (the
    starter code) is rejected; record results by content hash.

    A provider outage (e.g. Judge0 HTTP 5xx/429/530 after the provider's own retries) is retried with bounded backoff
    and, if it persists, recorded as ``pending_provider_outage`` - never as a problem failure and never as
    verified. Progress is saved after every problem so an interrupted run resumes where it stopped."""
    from app.execution import engine
    from app.execution.languages import starter_for

    available = set(engine.available_language_ids())
    records = ds.verification.setdefault("problems", {})
    wanted = set(only) if only is not None else None

    def run(rp, lang, source, tests):
        reason = ""
        for attempt in range(4):
            try:
                return engine.execute(rp, lang, source, tests, mode="submit"), ""
            except engine.ExecutionUnavailable as exc:
                reason = str(exc)
                if "cannot be solved in" in reason:
                    return None, reason
                if attempt < 3:
                    time.sleep(min(60, 5 * 3 ** attempt))
        return None, "infrastructure_error: " + reason

    for p in ds.problems:
        if wanted and p.id not in wanted:
            continue
        if p.errors:
            records[p.id] = {"content_hash": p.content_hash, "status": "invalid", "errors": p.errors[:10]}
            if checkpoint:
                save_verification(ds)
            continue
        prev = records.get(p.id)
        if (prev and prev.get("content_hash") == p.content_hash and prev.get("status") == "verified"
                and prev.get("wrong_submission_rejected") is not None and not force):
            continue
        rp, tests = runtime_problem(p.data), runtime_tests(p.data)
        declared = set(p.data.get("languages") or [])
        results, infra = {}, []
        for lang, source in p.solutions.items():
            if declared and lang not in declared:
                results[lang] = {"status": "failed", "reason": f"reference solution language {lang!r} is not a declared language"}
                continue
            if lang not in available:
                results[lang] = {"status": "skipped", "reason": "language unavailable on the verification host"}
                continue
            report, reason = run(rp, lang, source, tests)
            if report is None:
                if reason.startswith("infrastructure_error"):
                    infra.append(lang)
                    results[lang] = {"status": "pending", "reason": reason}
                else:
                    results[lang] = {"status": "failed", "reason": reason}
                continue
            failures = [t["index"] for t in report["tests"] if not t["passed"]]
            per_test_ms = (report["wall_ms"] or 0) / max(1, len(tests))
            results[lang] = {
                "status": "passed" if report["status"] == "completed" and not failures else "failed",
                "engine_status": report["status"], "passed": report["passed"], "total": report["total"],
                "failed_tests": failures[:20], "wall_ms": report["wall_ms"], "peak_memory_kb": report["peak_memory_kb"],
                "compile_output": (report["compile"] or {}).get("output") if report["status"] != "completed" else None,
                "within_time_limit": per_test_ms <= p.data["time_limit_ms"] * 0.5,
            }
        passed = [lang for lang, r in results.items() if r["status"] == "passed"]
        failed = [lang for lang, r in results.items() if r["status"] == "failed"]
        # negative control: the unsolved starter (or, for debugging exercises, the buggy starter) must not pass
        wrong_rejected = None
        if passed and not failed:
            lang = next((l for l in ("python", "javascript", "sql", "mongodb", "java", "bash") if l in passed), passed[0])
            starter_src = starter_for(lang, {**rp, "starter_overrides": p.data.get("starter_overrides"),
                                             "starter_hint": p.data.get("starter_hint")})
            report, reason = run(rp, lang, starter_src or "", tests)
            if report is not None:
                wrong_rejected = report["passed"] < report["total"]
            elif reason.startswith("infrastructure_error"):
                infra.append(lang + ":starter")
        if failed or wrong_rejected is False:
            status = "failed"
        elif infra:
            status = "pending_provider_outage"  # never verified, never a failure: re-run verify when the provider is back
        elif passed:
            status = "verified"
        else:
            status = "unverified"
        records[p.id] = {
            "content_hash": p.content_hash, "status": status, "languages": results,
            "verified_languages": passed, "cross_checked": len(passed) >= 2,
            "wrong_submission_rejected": wrong_rejected, "infrastructure_pending": infra or None,
            "verified_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        ds.verification["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if checkpoint:
            save_verification(ds)  # checkpoint after every problem
        extra = (" FAILED " + str(failed)) if failed else ""
        extra += " STARTER-PASSES" if wrong_rejected is False else ""
        extra += (" PENDING " + str(infra)) if infra else ""
        log(f"{p.id}: {status} {passed}{extra}")
    ds.verification["generated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return ds.verification


def save_verification(ds: Dataset) -> None:
    (ds.root / "verification.json").write_text(json.dumps(ds.verification, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def importable(ds: Dataset, p: Problem) -> Tuple[bool, str]:
    if p.errors:
        return False, "invalid: " + "; ".join(p.errors[:3])
    record = ds.verification.get("problems", {}).get(p.id)
    if not record:
        return False, "not verified (run scripts/coding_dataset.py verify)"
    if record.get("content_hash") != p.content_hash:
        return False, "changed since verification (re-run verify)"
    if record.get("status") != "verified":
        return False, f"verification {record.get('status')}"
    return True, "verified"


# ============================================================================= derived role mapping

def role_topic_weights(ds: Dataset, role_skills: Dict[str, List[Dict[str, Any]]] | None = None,
                       skills: Dict[str, Dict[str, Any]] | None = None) -> Dict[str, Dict[str, Dict[str, Any]]]:
    """Blueprint topics per role; roles without a blueprint are derived from their role_skills."""
    out: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for rid, bp in ds.blueprints["roles"].items():
        out[rid] = {t["topic"]: {"weight": t["weight"], "requirement": t["requirement"], "proficiency": t["proficiency"],
                                 "source": "role_blueprints.json"} for t in bp["topics"]}
    if role_skills and skills:
        by_skill: Dict[str, List[str]] = defaultdict(list)
        for t in ds.taxonomy["topics"]:
            if t.get("skill"):
                by_skill[t["skill"].lower()].append(t["id"])
        for rid, links in role_skills.items():
            if rid in out:
                continue
            derived: Dict[str, Dict[str, Any]] = {}
            for link in links:
                name = skills.get(link["skill_id"], {}).get("name", "").lower()
                for topic in by_skill.get(name, []):
                    weight = 1.0 if link["requirement"] == "required" else 0.5
                    if weight > derived.get(topic, {}).get("weight", 0):
                        derived[topic] = {"weight": weight, "requirement": link["requirement"],
                                          "proficiency": "intermediate", "source": "derived:role_skills"}
            for topic in ("arrays", "strings", "hashing"):
                derived.setdefault(topic, {"weight": 0.3, "requirement": "preferred", "proficiency": "intermediate",
                                           "source": "derived:baseline"})
            out[rid] = derived
    return out


def problem_roles(ds: Dataset, p: Problem, weights: Dict[str, Dict[str, Dict[str, Any]]], threshold: float = 0.5,
                  role_skill_names: Optional[Dict[str, set]] = None) -> List[str]:
    """Role mapping, most specific first:
    1. explicit ``roles`` (curated);
    2. ``skills``: a role gets the problem only if the problem directly assesses one of the role's REQUIRED or
       PREFERRED skills (no inflation through generic topics);
    3. legacy fallback for problems without ``skills``: blueprint topic weights."""
    if p.data.get("roles"):
        return sorted(set(p.data["roles"]))
    if p.data.get("skills") and role_skill_names is not None:
        wanted = set(p.data["skills"])
        return sorted(rid for rid, names in role_skill_names.items() if names & wanted)
    topics = p.data.get("topics") or []
    primary = p.data.get("primary_topic")
    roles = []
    for rid, w in weights.items():
        score = sum(w.get(t, {}).get("weight", 0) * (2 if t == primary else 1) for t in topics)
        if score >= threshold and primary in w:
            roles.append(rid)
    return sorted(roles)


# ============================================================================= report

def role_skill_names_from_catalogue() -> Dict[str, set]:
    """role id -> names of its required + preferred Stage 1 skills (from the canonical sources)."""
    from app.data.bundle import build_bundle

    t = build_bundle().tables
    names = {s["id"]: s["name"] for s in t["skills"]}
    out: Dict[str, set] = defaultdict(set)
    for rs in t["role_skills"]:
        out[rs["role_id"]].add(names[rs["skill_id"]])
    return dict(out)


def quality_report(ds: Dataset, issues: Dict[str, Any], role_skill_names: Optional[Dict[str, set]] = None) -> Dict[str, Any]:
    from app.execution.languages import LANGUAGES

    weights = role_topic_weights(ds)
    topic_names = {t["id"]: t["name"] for t in ds.taxonomy["topics"]}
    topic_category = {t["id"]: t["category"] for t in ds.taxonomy["topics"]}
    rows = []
    for p in ds.problems:
        ok, reason = importable(ds, p)
        record = ds.verification.get("problems", {}).get(p.id, {})
        langs = sorted(l for l, spec in LANGUAGES.items() if p.data and spec.supports(p.data)
                       and (not p.data.get("languages") or l in p.data["languages"]))
        rows.append({
            "id": p.id, "importable": ok, "reason": reason, "difficulty": p.data.get("difficulty"),
            "kind": p.data.get("kind", "function"), "primary_topic": p.data.get("primary_topic"),
            "topics": p.data.get("topics") or [], "roles": problem_roles(ds, p, weights, role_skill_names=role_skill_names) if p.data else [],
            "exercise_type": p.data.get("exercise_type"), "content_type": p.data.get("content_type"),
            "skills": p.data.get("skills") or [],
            "source": (p.data.get("source") or {}).get("id"), "languages": langs,
            "reference_languages": sorted(p.solutions), "verified_languages": record.get("verified_languages", []),
            "cross_checked": record.get("cross_checked", False),
            "examples": len(p.data.get("examples") or []), "hidden_tests": len(p.data.get("tests") or []),
            "errors": p.errors, "warnings": p.warnings,
        })
    good = [r for r in rows if r["importable"]]

    def count(key_fn, items):
        c: Counter = Counter()
        for r in items:
            for k in key_fn(r):
                c[k] += 1
        return dict(sorted(c.items(), key=lambda kv: (-kv[1], str(kv[0]))))

    license_issues = []
    for sid, s in ds.sources.items():
        if s.get("license") not in PERMITTED_LICENSES or s.get("redistribution") != "allowed":
            license_issues.append({"source": sid, "license": s.get("license"), "redistribution": s.get("redistribution"),
                                   "handling": "metadata/reference only; no content imported"})
    return {
        "dataset_version": ds.version,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "totals": {
            "problems_collected": len(rows),
            "verified_importable": len(good),
            "failed_or_invalid": sum(1 for r in rows if not r["importable"]),
            "cross_checked_in_2plus_languages": sum(1 for r in good if r["cross_checked"]),
            "duplicates_flagged": len(issues["duplicates"]),
            "missing_hidden_tests": sum(1 for r in rows if r["hidden_tests"] < 3),
            "missing_reference_solutions": sum(1 for r in rows if not r["reference_languages"]),
        },
        "by_role": count(lambda r: r["roles"], good),
        "by_primary_topic": count(lambda r: [topic_names.get(r["primary_topic"], r["primary_topic"])], good),
        "by_topic": count(lambda r: [topic_names.get(t, t) for t in r["topics"]], good),
        "by_category": count(lambda r: sorted({topic_category.get(t) for t in r["topics"]}), good),
        "by_difficulty": count(lambda r: [r["difficulty"]], good),
        "by_kind": count(lambda r: [r["kind"]], good),
        "by_exercise_type": count(lambda r: [r["exercise_type"]], good),
        "by_content_type": count(lambda r: [r["content_type"]], good),
        "by_skill": count(lambda r: r["skills"], good),
        "by_source": count(lambda r: [r["source"]], good),
        "by_language_offered": count(lambda r: r["languages"], good),
        "by_reference_language": count(lambda r: r["verified_languages"], good),
        "license_or_provenance_issues": license_issues,
        "taxonomy_issues": issues["taxonomy"], "blueprint_issues": issues["blueprints"],
        "duplicates": issues["duplicates"],
        "not_importable": [{"id": r["id"], "reason": r["reason"]} for r in rows if not r["importable"]],
        "warnings": {r["id"]: r["warnings"] for r in rows if r["warnings"]},
        "problems": rows,
    }


def report_markdown(report: Dict[str, Any]) -> str:
    t = report["totals"]
    lines = [f"# Coding dataset quality report (version {report['dataset_version']})", "",
             f"Generated {report['generated_at']} by `scripts/coding_dataset.py report`.", "", "## Totals", ""]
    lines += [f"- {k.replace('_', ' ')}: **{v}**" for k, v in t.items()]
    for key, title in (("by_role", "Problems by role"), ("by_category", "Problems by category"),
                       ("by_primary_topic", "Problems by primary topic"), ("by_difficulty", "Problems by difficulty"),
                       ("by_kind", "Problems by kind"), ("by_source", "Problems by source"),
                       ("by_language_offered", "Problems by language offered"),
                       ("by_reference_language", "Verified reference solutions by language")):
        lines += ["", f"## {title}", "", "| | count |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in report[key].items()]
    lines += ["", "## Not importable", ""]
    lines += [f"- `{x['id']}`: {x['reason']}" for x in report["not_importable"]] or ["- none"]
    lines += ["", "## Licence / provenance issues", ""]
    lines += [f"- `{x['source']}` ({x['license']}, redistribution={x['redistribution']}): {x['handling']}"
              for x in report["license_or_provenance_issues"]] or ["- none"]
    lines += ["", "## Duplicates flagged", ""]
    lines += [f"- `{d['a']}` / `{d['b']}`: {d['reason']}" for d in report["duplicates"]] or ["- none"]
    lines += ["", "## Taxonomy / blueprint issues", ""]
    lines += [f"- {x}" for x in report["taxonomy_issues"] + report["blueprint_issues"]] or ["- none"]
    return "\n".join(lines) + "\n"
