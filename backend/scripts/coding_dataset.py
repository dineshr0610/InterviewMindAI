"""Stage 3 coding dataset tool.

    python scripts/coding_dataset.py validate                 # static checks (schema, types, licences, duplicates)
    python scripts/coding_dataset.py verify [--only id ...]   # run every reference solution in the sandbox
    python scripts/coding_dataset.py report                   # write quality_report.json (used by the admin API)
    python scripts/coding_dataset.py all                      # validate + verify + report

Importing into the database is done by ``scripts/import_datasets.py`` (dry run by default, ``--apply`` to
write), which imports only problems that are valid and verified at their current content hash.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.data import coding_dataset as cd  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["validate", "verify", "report", "all", "check"],
                        help="check = validate + verify the --only problems WITHOUT writing any file (for authors)")
    parser.add_argument("--only", nargs="*")
    parser.add_argument("--force", action="store_true", help="re-verify even if the content hash is unchanged")
    args = parser.parse_args()

    ds = cd.load_dataset()
    issues = cd.validate(ds)
    invalid = [p for p in ds.problems if p.errors]
    if args.command == "check":
        wanted = set(args.only or [])
        if not wanted:
            parser.error("check needs --only <problem ids>")
        ok = True
        for p in ds.problems:
            if p.id not in wanted:
                continue
            if p.errors:
                ok = False
                print(f"INVALID {p.id}:\n  - " + "\n  - ".join(p.errors))
            for w in p.warnings:
                print(f"warning {p.id}: {w}")
        for d in issues["duplicates"]:
            if d["a"] in wanted or d["b"] in wanted:
                print(f"DUPLICATE? {d}")
        ds.verification = {"problems": {}}
        result = cd.verify(ds, only=wanted - {p.id for p in invalid}, force=True, checkpoint=False)
        for pid, rec in result["problems"].items():
            if rec.get("status") != "verified":
                ok = False
                print(f"NOT VERIFIED {pid}: {json.dumps(rec.get('languages'), indent=1)[:3000]}")
        missing = wanted - {p.id for p in ds.problems}
        if missing:
            ok = False
            print(f"unknown ids: {sorted(missing)}")
        print("CHECK OK" if ok else "CHECK FAILED")
        return 0 if ok else 1
    if args.command in ("validate", "all"):
        print(f"{len(ds.problems)} problems, {len(invalid)} invalid")
        for p in invalid:
            print(f"  {p.id}: " + "; ".join(p.errors[:6]))
        for key in ("taxonomy", "blueprints"):
            for msg in issues[key]:
                print(f"  {key}: {msg}")
        for d in issues["duplicates"]:
            print(f"  duplicate? {d}")
    if args.command in ("verify", "all"):
        cd.verify(ds, only=args.only, force=args.force)
        cd.save_verification(ds)
    if args.command in ("report", "all", "verify"):
        report = cd.quality_report(ds, issues, cd.role_skill_names_from_catalogue())
        (cd.ROOT / "quality_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report["totals"], indent=2))
        print("by_role:", json.dumps(report["by_role"]))
    return 1 if (invalid and args.command == "validate") else 0


if __name__ == "__main__":
    raise SystemExit(main())
