"""Stage 3 dataset pipeline: validation, duplicate detection, licence gating, verification gating, idempotent import."""

from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import create_async_engine

from app.data import coding_dataset as cd

DS = cd.load_dataset()
ISSUES = cd.validate(DS)


PENDING = {pid for pid, r in DS.verification["problems"].items() if r.get("status") == "pending_provider_outage"}


def test_dataset_is_valid_and_fully_verified():
    """Every problem is verified, except ones whose remote provider (Judge0) was down: those stay
    ``pending_provider_outage`` - never verified, never importable, never counted as a failure."""
    invalid = {p.id: p.errors for p in DS.problems if p.errors}
    assert not invalid, invalid
    assert not ISSUES["taxonomy"] and not ISSUES["blueprints"]
    not_importable = {p.id: cd.importable(DS, p)[1] for p in DS.problems if not cd.importable(DS, p)[0]}
    assert set(not_importable) == PENDING & {p.id for p in DS.problems}, not_importable
    assert all(reason == "verification pending_provider_outage" for reason in not_importable.values())


def test_every_reference_solution_was_executed_and_passed():
    for p in DS.problems:
        record = DS.verification["problems"][p.id]
        assert record["content_hash"] == p.content_hash
        for lang in p.solutions:
            status = record["languages"][lang]["status"]
            if p.id in PENDING:  # only the provider-routed language may be pending; nothing may have failed
                assert status in ("passed", "skipped", "pending"), (p.id, lang)
                assert status != "pending" or "infrastructure_error" in record["languages"][lang]["reason"]
            else:
                assert status in ("passed", "skipped"), (p.id, lang)
        if p.id in PENDING:
            assert record["infrastructure_pending"] and record["status"] != "verified"
        else:
            assert record["verified_languages"], p.id
            assert record["wrong_submission_rejected"] is True, p.id  # negative control: the starter fails


def test_sources_and_licences_are_recorded():
    for p in DS.problems:
        src = DS.sources[p.data["source"]["id"]]
        assert src["license"] in cd.PERMITTED_LICENSES and src["redistribution"] == "allowed"
        if src.get("requires_attribution"):
            assert p.data["source"].get("attribution") or src.get("attribution")
    for sid in ("leetcode", "hackerrank", "codeforces", "atcoder", "project_euler"):
        assert DS.sources[sid]["redistribution"] == "not_allowed"
        assert not any(p.data["source"]["id"] == sid for p in DS.problems)


def _tmp_dataset(tmp_path: Path, problem_ids):
    root = tmp_path / "coding"
    (root / "problems").mkdir(parents=True)
    for name in ("taxonomy.json", "role_blueprints.json", "sources.json"):
        shutil.copy(cd.ROOT / name, root / name)
    for pid in problem_ids:
        shutil.copytree(cd.ROOT / "problems" / pid, root / "problems" / pid)
    (tmp_path / "roles").mkdir()
    shutil.copy(cd.ROOT.parent / "roles" / "role_catalog.json", tmp_path / "roles" / "role_catalog.json")
    return root


def _edit(root: Path, pid: str, fn):
    path = root / "problems" / pid / "problem.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    fn(data)
    path.write_text(json.dumps(data), encoding="utf-8")


SKILLS = {s["name"] for s in __import__("app.data.bundle", fromlist=["build_bundle"]).build_bundle().tables["skills"]}


@pytest.mark.parametrize("mutation,expected", [
    (lambda d: d.pop("optimal_approach"), "optimal_approach"),
    (lambda d: d.update(difficulty="trivial"), "difficulty"),
    (lambda d: d["tests"].__setitem__(0, copy.deepcopy(d["examples"][0])), "duplicate test"),
    (lambda d: d["tests"][0].update(args=["not", "ints"]), "expected"),
    (lambda d: d["source"].update(id="leetcode"), "redistribution"),
    (lambda d: d.update(topics=["quantum_physics"], primary_topic="quantum_physics"), "unknown topics"),
    (lambda d: d.update(roles=["astronaut"]), "unknown roles"),
    (lambda d: d.update(tests=d["tests"][:2]), "three hidden tests"),
    (lambda d: d["signature"].update(returns="map"), "unknown return type"),
    (lambda d: d.update(time_limit_ms=999999), "time_limit_ms"),
])
def test_invalid_problems_are_rejected(tmp_path, mutation, expected):
    root = _tmp_dataset(tmp_path, ["two_sum"])
    _edit(root, "two_sum", mutation)
    ds = cd.load_dataset(root)
    cd.validate(ds, skill_names=SKILLS)
    errors = " | ".join(ds.problems[0].errors)
    assert expected in errors, errors


def test_duplicate_problems_are_detected(tmp_path):
    root = _tmp_dataset(tmp_path, ["two_sum"])
    shutil.copytree(root / "problems" / "two_sum", root / "problems" / "two_sum_copy")
    _edit(root, "two_sum_copy", lambda d: d.update(id="two_sum_copy"))
    ds = cd.load_dataset(root)
    issues = cd.validate(ds, skill_names=SKILLS)
    assert any(d["reason"] == "identical tests" for d in issues["duplicates"])
    assert any("identical test set" in e for p in ds.problems for e in p.errors)


def test_unverified_or_changed_problems_are_not_importable(tmp_path):
    root = _tmp_dataset(tmp_path, ["two_sum"])
    ds = cd.load_dataset(root)
    cd.validate(ds, skill_names=SKILLS)
    assert cd.importable(ds, ds.problems[0]) == (False, "not verified (run scripts/coding_dataset.py verify)")
    ds.verification = {"problems": {"two_sum": {"content_hash": "stale", "status": "verified"}}}
    assert "changed since verification" in cd.importable(ds, ds.problems[0])[1]


def test_wrong_reference_solution_fails_verification(tmp_path):
    root = _tmp_dataset(tmp_path, ["two_sum"])
    (root / "problems" / "two_sum" / "solutions" / "python.py").write_text(
        "def two_sum(nums, target):\n    return [0, 1]\n", encoding="utf-8")
    ds = cd.load_dataset(root)
    cd.validate(ds, skill_names=SKILLS)
    record = cd.verify(ds, only=["two_sum"], log=lambda *_: None)["problems"]["two_sum"]
    assert record["status"] == "failed" and record["languages"]["python"]["failed_tests"]


def test_quality_report_has_required_sections():
    report = cd.quality_report(DS, ISSUES)
    for key in ("totals", "by_role", "by_topic", "by_difficulty", "by_source", "by_language_offered",
                "license_or_provenance_issues", "duplicates", "not_importable"):
        assert key in report
    assert report["totals"]["verified_importable"] == len(DS.problems) - len(PENDING & {p.id for p in DS.problems})
    assert len(report["by_role"]) == 10


async def test_import_is_idempotent_prunes_stale_tests_and_retires_superseded(tmp_path):
    from app.data.bundle import build_bundle
    from app.data.importer import import_bundle
    from app.models import catalog as m

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'cat.db'}")
    bundle = build_bundle()
    assert bundle.tables["coding_problems"] and bundle.tables["coding_reference_solutions"]
    first = await import_bundle(engine, bundle, create_tables=True)
    assert first["coding_problems"]["inserted"] == len(bundle.tables["coding_problems"])
    again = await import_bundle(engine, bundle, create_tables=True)
    assert again["coding_problems"]["inserted"] == 0 and again["coding_problems"]["updated"] == 0
    assert again["coding_test_cases"]["inserted"] == 0 and again["coding_test_cases"].get("deleted", 0) == 0

    # a problem loses a hidden test -> the stale row is deleted, not left to be judged
    pid = bundle.tables["coding_problems"][0]["id"]
    rows = [t for t in bundle.tables["coding_test_cases"] if t["problem_id"] == pid]
    bundle.tables["coding_test_cases"] = [t for t in bundle.tables["coding_test_cases"]
                                          if not (t["problem_id"] == pid and t["ordinal"] == rows[-1]["ordinal"])]
    third = await import_bundle(engine, bundle, create_tables=True)
    assert third["coding_test_cases"]["deleted"] == 1

    # legacy row superseded by a v2 problem is retired
    async with engine.begin() as conn:
        legacy = {c.name: None for c in m.CodingProblem.__table__.c}
        legacy.update(id="legacy_old_id", title="Old", statement="s", input_spec="i", output_spec="o", constraints="c",
                      difficulty="easy", language="python", function_name="f", starter_code="def f(): pass",
                      reference_solution="def f(): pass", reference_time_complexity="O(1)",
                      reference_space_complexity="O(1)", coding_topic="t", provenance="p", verification_status="verified",
                      status="active", record_hash="x", time_limit_ms=2000, memory_limit_mb=256,
                      source_category="HUMAN_CURATED", kind="function", format_version=1)
        await conn.execute(m.CodingProblem.__table__.insert().values(**{k: v for k, v in legacy.items() if v is not None}))
    bundle.retired_coding_problems = ["legacy_old_id"]
    fourth = await import_bundle(engine, bundle, create_tables=True)
    assert fourth["coding_problems_retired"] == 1
    async with engine.connect() as conn:
        status = (await conn.execute(select(m.CodingProblem.__table__.c.status)
                                     .where(m.CodingProblem.__table__.c.id == "legacy_old_id"))).scalar_one()
        assert status == "inactive"
        n_solutions = (await conn.execute(select(func.count()).select_from(m.CodingReferenceSolution.__table__))).scalar_one()
        assert n_solutions == len(bundle.tables["coding_reference_solutions"])
    # the database-loaded catalogue exposes v2 problems and blueprints, never reference solutions
    from app.data.catalog import load_catalog

    catalog = await load_catalog(engine, "local_sqlite")
    assert len(catalog.coding_problems) == len(bundle.tables["coding_problems"])
    assert catalog.role_coding_topics and catalog.coding_topics
    assert all(p["signature"] or p["kind"] != "function" for p in catalog.coding_problems)
    await engine.dispose()
