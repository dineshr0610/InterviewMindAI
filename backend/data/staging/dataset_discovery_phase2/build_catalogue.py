"""Build the Phase 2 discovery deliverables from the three verified catalogue CSVs (no downloads, no imports).

Run: python -I build_catalogue.py   (from this folder)
"""

from __future__ import annotations

import collections
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = {"catalogue_stage1_2.csv": "1-2 resume / job matching", "catalogue_stage3.csv": "3 technical interview",
         "catalogue_stage4.csv": "4 answer evaluation"}
# Licences of every "recommended" source re-checked independently on 2026-11-29 (HF API cardData.license, or the
# repository's LICENSE file on raw.githubusercontent.com). All matched the catalogue.
SPOT_CHECKED = {
    "SkillSpan", "TechWolf skill-extraction", "TechWolf anonymous-working-histories", "WorkRB", "Djinni",
    "MIND Tech", "30-seconds-of-interviews", "Fullstack Interview", "Java interview questions", "CodePrep",
    "LLM-Interview", "RAG-Interview", "Amazon Leadership", "Mohler ASAG", "DigiKlausur",
}


def rows():
    out = []
    for fname, group in PARTS.items():
        for r in csv.DictReader(open(HERE / fname, encoding="utf-8-sig")):
            r["stage_group"] = group
            checked = r["verdict"] == "recommended" and any(r["name"].startswith(p) for p in SPOT_CHECKED)
            r["licence_spot_checked"] = "yes" if checked else "no (agent-verified)"
            out.append(r)
    return out


def md_table(items, cols, heads):
    lines = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
    for r in items:
        lines.append("| " + " | ".join(str(r.get(c, "")).replace("|", "/").replace("\n", " ")[:160] for c in cols) + " |")
    return "\n".join(lines)


def main() -> None:
    data = rows()
    fields = list(data[0].keys())
    with open(HERE / "extended_source_catalogue.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(data)

    rejected = [r for r in data if r["verdict"] == "not_suitable"]
    with open(HERE / "rejected_records.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["level", "name", "url", "license", "redistribution_permitted", "reason"])
        for r in rejected:
            w.writerow(["source", r["name"], r["url"], r["license"], r["redistribution_permitted"], r["quality_limitations"]])

    by_verdict = collections.Counter((r["stage_group"], r["verdict"]) for r in data)
    redist = collections.Counter(r["redistribution_permitted"].split()[0].strip(";,.").lower() for r in data)
    rec = [r for r in data if r["verdict"] == "recommended"]
    caveat = [r for r in data if r["verdict"] == "usable_with_caveats"]

    (HERE / "source_license_report.md").write_text("\n".join([
        "# Source licence report (Phase 2 discovery, 2026-11-29)", "",
        f"{len(data)} sources were checked on their own pages by three research passes; nothing was downloaded. "
        "Every 'recommended' source's licence was re-checked independently (HF API or the repository LICENSE file) "
        "and matched. Other rows are as verified by the research pass; 'unverified' means the page did not say.", "",
        f"Redistribution: {redist.get('yes', 0)} yes, {redist.get('unclear', 0)} unclear, {redist.get('no', 0)} no. "
        "Publicly accessible is not the same as redistributable: no licence, NC or ND counts as no/unclear; CC BY-SA "
        "requires share-alike; Kaggle data is also subject to Kaggle's terms; scraped job boards carry ToS risk.", "",
        "## Recommended (licence spot-checked)", "",
        md_table(rec, ["stage_group", "name", "license", "redistribution_permitted", "record_count", "url"],
                 ["Stage", "Source", "Licence", "Redistribution", "Records", "URL"]),
        "", "## Usable with caveats", "",
        md_table(caveat, ["stage_group", "name", "license", "redistribution_permitted", "quality_limitations"],
                 ["Stage", "Source", "Licence", "Redistribution", "Caveat"]),
        "", "## Not suitable", "", "See `rejected_records.csv` (reason per source).", "",
        "## Obligations if collected",
        "- CC BY 4.0 / MIT / Apache-2.0: keep attribution and licence text with every record (`license`, `attribution`, `source_url`).",
        "- MPL-2.0 (DigiKlausur): file-level copyleft; keep modified files under MPL.",
        "- Real-person data (Djinni CVs, working histories): PII scan and privacy review before any use; keep isolated.",
    ]), encoding="utf-8")

    stage_counts = "\n".join(
        f"| {g} | {by_verdict[(g, 'recommended')]} | {by_verdict[(g, 'usable_with_caveats')]} | {by_verdict[(g, 'not_suitable')]} |"
        for g in PARTS.values())
    (HERE / "new_dataset_statistics.md").write_text("\n".join([
        "# New dataset statistics", "",
        "**Records collected in Phase 2: 0.** Collection waits for source approval (no downloads were made).", "",
        "| Stage | Recommended | With caveats | Not suitable |", "|---|---:|---:|---:|", stage_counts, "",
        f"Total sources catalogued: {len(data)} (plus 36 reviewed in Phase 1, listed in "
        "`../dataset_expansion_2026-11-29/README.md`).", "",
        "Record counts below are as stated by each source, not measured by us:", "",
        md_table(rec, ["name", "record_count", "format"], ["Recommended source", "Stated records", "Format"]),
    ]), encoding="utf-8")
    print(f"catalogue rows: {len(data)}, rejected sources: {len(rejected)}, recommended: {len(rec)}")


if __name__ == "__main__":
    main()
