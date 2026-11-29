"""Download the 16 approved Phase 2 sources (approved by the user on 2026-11-29). Files are stored unmodified.

    raw/<slug>/...                  public datasets / repositories (GitHub: the default-branch zip, not extracted here)
    downloads/manifest.json         url, licence, bytes, sha256, UTC time per file

Run: python -I download_sources.py  (idempotent: existing files with a recorded hash are skipped)
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DL = HERE / "raw"   # files were collected into raw/ (restricted ones are excluded above)
HF = "https://huggingface.co/datasets/{repo}/resolve/main/{path}"
GH_ZIP = "https://codeload.github.com/{repo}/zip/HEAD"

SOURCES = [
    # slug, kind, repo, files (HF) , licence, restricted
    ("skillspan", "hf", "jjzha/skillspan", ["README.md", "train.json", "dev.json", "test.json"], "CC-BY-4.0", False),
    ("techwolf_skill_extraction_tech", "hf", "TechWolf/skill-extraction-tech", ["README.md", "test.csv", "validation.csv"], "CC-BY-4.0", False),
    ("techwolf_skill_extraction_house", "hf", "TechWolf/skill-extraction-house", None, "CC-BY-4.0", False),
    ("techwolf_working_histories", "hf", "TechWolf/anonymous-working-histories", ["README.md", "train.csv", "validation.csv", "test.csv"], "CC-BY-4.0", True),
    # Djinni CVs / JDs: REMOVED. Downloaded once, never processed, deleted on the owner's approval (2026-11-29) because
    # redistribution and privacy permissions were not established. See privacy_decision_djinni.json. Do not re-add
    # without a completed privacy review.
    # mohler_asag: quarantined (quarantine_pending_licence_check/); the original UNT README states no licence.
    ("workrb", "gh", "techwolf-ai/workrb", None, "Apache-2.0", False),
    ("mind_tech_ontology", "gh", "MIND-TechAI/MIND-tech-ontology", None, "MIT", False),
    ("thirty_seconds_of_interviews", "gh", "Chalarangelo/30-seconds-of-interviews", None, "MIT", False),
    ("fullstack_interview_questions", "gh", "ivankupach/fullstack-interview-questions", None, "MIT", False),
    ("java_interview_qa", "gh", "ViacheslavChernyshov/java-interview-questions-and-answers", None, "MIT", False),
    ("codeprep_questions", "gh", "codeprepdev/codeprep-questions", None, "CC-BY-4.0", False),
    ("llm_interview_hub", "gh", "KalyanKS-NLP/LLM-Interview-Questions-and-Answers-Hub", None, "Apache-2.0", False),
    ("rag_interview_hub", "gh", "KalyanKS-NLP/RAG-Interview-Questions-and-Answers-Hub", None, "Apache-2.0", False),
    ("amazon_leadership_principles", "gh", "design-gurus/amazon-leadership-principles", None, "CC-BY-4.0", False),
    ("digiklausur_asag", "gh", "DigiKlausur/ASAG-Dataset", None, "MPL-2.0", False),
]


def fetch(url: str, dest: Path) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "interviewmind-dataset-collection"})
    h = hashlib.sha256()
    size = 0
    with urllib.request.urlopen(req, timeout=600) as resp, open(dest, "wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
            h.update(chunk)
            size += len(chunk)
    return {"url": url, "file": str(dest.relative_to(HERE)).replace("\\", "/"), "bytes": size, "sha256": h.hexdigest(),
            "downloaded_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}


def hf_files(repo: str):
    req = urllib.request.Request(f"https://huggingface.co/api/datasets/{repo}/tree/main?recursive=true",
                                 headers={"User-Agent": "interviewmind-dataset-collection"})
    tree = json.load(urllib.request.urlopen(req, timeout=60))
    return [f["path"] for f in tree if f.get("type") == "file" and f["path"] != ".gitattributes"]


def main() -> None:
    manifest_path = DL / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    for slug, kind, repo, files, licence, restricted in SOURCES:
        base = DL / slug   # "restricted" is recorded in the manifest; the files stay pending privacy review
        entry = manifest.setdefault(slug, {"repo": repo, "kind": kind, "licence": licence, "restricted": restricted, "files": []})
        done = {f["file"] for f in entry["files"]}
        try:
            targets = ([(HF.format(repo=repo, path=p), base / p) for p in (files or hf_files(repo))] if kind == "hf"
                       else [(GH_ZIP.format(repo=repo), base / f"{slug}.zip")])
            for url, dest in targets:
                rel = str(dest.relative_to(HERE)).replace("\\", "/")
                if rel in done and dest.exists():
                    continue
                entry["files"].append(fetch(url, dest))
                print(f"ok  {rel}  {entry['files'][-1]['bytes'] / 1e6:.2f} MB")
            entry.pop("error", None)
        except Exception as exc:  # recorded, never silently ignored
            entry["error"] = f"{type(exc).__name__}: {exc}"
            print(f"ERR {slug}: {entry['error']}")
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
