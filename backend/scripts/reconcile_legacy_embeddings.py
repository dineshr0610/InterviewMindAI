"""Reconcile the legacy Supabase ``document_embeddings`` table with the canonical catalogue.

The legacy table (pre-catalogue RAG store, Gemini 1536-d vectors) is kept untouched. This script classifies
every row and, with ``--apply``, adds the records that exist *nowhere else* (not canonical, not in the review
queue, not in any repository dataset, archived or current) to ``dataset_review_queue`` with reason
``legacy_supabase_only`` so they stay traceable for human review. Nothing is published as an active question.

    python scripts/with_supabase_direct.py python scripts/reconcile_legacy_embeddings.py           # report only
    python scripts/with_supabase_direct.py python scripts/reconcile_legacy_embeddings.py --apply   # queue orphans
"""

from __future__ import annotations

import argparse
import asyncio
import glob
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import create_async_engine

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.core.config import settings  # noqa: E402
from app.core.database import get_async_db_url  # noqa: E402
from app.data.bundle import norm_text  # noqa: E402
from app.models import catalog as m  # noqa: E402

HEAD = re.compile(r"^(?:#+\s*technical interview question:\s*|\*\*question\*\*:\s*)", re.I)
NUM = re.compile(r"^#?\s*\d+\.\s*")
REASON = "legacy_supabase_only"
REPORT = BACKEND / "data" / "import_reports" / "legacy_document_embeddings_reconciliation.json"


def question_of(content: str) -> str:
    first = (content or "").strip().split("\n")[0]
    return NUM.sub("", HEAD.sub("", first)).strip()


def repository_texts() -> set:
    texts = set()
    patterns = [str(BACKEND.parent / "archive" / "legacy_datasets" / "**" / "*.jsonl"),
                str(BACKEND / "data" / "sources" / "questions" / "*.jsonl")]
    for path in (f for p in patterns for f in glob.glob(p, recursive=True)):
        for line in open(path, encoding="utf-8"):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for key in ("question", "content", "text", "prompt"):
                if isinstance(rec.get(key), str):
                    texts.add(norm_text(question_of(rec[key]) if key == "content" else rec[key]))
    return texts


async def run(apply: bool) -> int:
    engine = create_async_engine(get_async_db_url(settings.DATABASE_URL))
    async with engine.connect() as conn:
        canon_rows = (await conn.execute(text("select id, question from technical_questions"))).all()
        queued = {r[0] for r in (await conn.execute(text("select record_key from dataset_review_queue"))).all()}
        rows = (await conn.execute(text("select id::text, content, metadata, embedding is not null from document_embeddings"))).all()
    canon_ids = {r[0] for r in canon_rows}
    canon_text = {norm_text(r[1]) for r in canon_rows}
    repo = repository_texts()

    by_source: dict = defaultdict(Counter)
    orphans = []
    for row_id, content, md, embedded in rows:
        md = md or {}
        src = md.get("source") or "none"
        qid = md.get("source_question_id")
        qn = norm_text(question_of(content))
        if qid in canon_ids or qn in canon_text:
            status = "canonical"
        elif qid in queued:
            status = "review_queue"
        elif qn in repo:
            status = "in_repository_dataset"
        else:
            status = "only_in_supabase"
            orphans.append((row_id, content, md))
        by_source[src][status] += 1
        by_source[src]["embedded_1536d"] += bool(embedded)
        by_source[src]["rows"] += 1

    total = Counter()
    for c in by_source.values():
        total.update(c)
    report = {"total": dict(total), "by_source": {k: dict(v) for k, v in by_source.items()},
              "only_in_supabase_by_source": dict(Counter((md.get("source") or "none") for _, _, md in orphans))}
    print(json.dumps(report, indent=1))

    if apply and orphans:
        async with engine.begin() as conn:
            have = {r[0] for r in (await conn.execute(
                select(m.DatasetReviewItem.record_key).where(m.DatasetReviewItem.reason == REASON))).all()}
            new = [{"entity": "technical_question", "record_key": f"document_embeddings:{rid}"[:200], "reason": REASON,
                    "source_file": f"supabase:public.document_embeddings ({(md.get('source') or 'none')[:200]})"[:300],
                    "record": {"content": content, "metadata": md}, "review_status": "pending"}
                   for rid, content, md in orphans if f"document_embeddings:{rid}"[:200] not in have]
            if new:
                await conn.execute(insert(m.DatasetReviewItem.__table__), new)
            report["queued_now"] = len(new)
            print(f"queued {len(new)} legacy-only records for review ({len(orphans) - len(new)} already queued)")
    await engine.dispose()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true")
    sys.exit(asyncio.run(run(ap.parse_args().apply)))
