"""Stage 1: document extraction edge cases (generated PDF/DOCX) and evaluation-metric regression guard.

All documents are generated here from the synthetic fixtures; no real CVs are used.
"""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from resume_cases import CASES  # noqa: E402

from app.resume_processing.parser import extract_text_from_pdf_bytes, parse_resume_bytes  # noqa: E402
from app.utils.resume import extract_text_from_file, extract_text_from_pdf  # noqa: E402


def make_pdf(lines: list[str]) -> bytes:
    """Minimal single-page text PDF (Helvetica), one text line per entry."""
    def esc(t: str) -> str:
        return t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    body = "BT /F1 10 Tf 40 800 Td 12 TL " + " ".join(f"({esc(l)}) Tj T*" for l in lines) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1"))
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def make_docx(paragraphs: list[str], table: list[list[str]] | None = None) -> bytes:
    import docx

    document = docx.Document()
    for p in paragraphs:
        document.add_paragraph(p)
    if table:
        t = document.add_table(rows=len(table), cols=len(table[0]))
        for r, row in enumerate(table):
            for c, cell in enumerate(row):
                t.cell(r, c).text = cell
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


BACKEND_CASE = next(c for c in CASES if c["id"] == "strong_backend")


def test_generated_pdf_extracts_and_matches_like_text():
    pdf = make_pdf(BACKEND_CASE["text"].splitlines())
    text = extract_text_from_pdf_bytes(pdf)
    assert "Kafka consumers" in text and "PostgreSQL" in text
    parsed = parse_resume_bytes(pdf, filename="cv.pdf")
    assert "experience" in parsed.sections and "projects" in parsed.sections


def test_pdf_wrapped_bullets_do_not_create_bogus_projects():
    pdf = make_pdf([
        "PROJECTS", "Order Service", "- Built REST APIs with FastAPI and PostgreSQL, adding a caching layer",
        "and reduced p95 latency by 40% across the", "checkout flow.", "Inventory Tracker | 2023",
        "- Kafka consumers for stock events",
    ])
    items = parse_resume_bytes(pdf, filename="cv.pdf").sections["projects"].items
    assert [i.title for i in items] == ["Order Service", "Inventory Tracker | 2023"]
    assert "checkout flow." in items[0].bullet_points[0]


@pytest.mark.parametrize("payload", [b"", b"%PDF-1.4 garbage", b"not a pdf at all", b"%PDF-1.4\n%%EOF"])
def test_corrupt_or_empty_pdf_never_raises(payload):
    assert extract_text_from_pdf_bytes(payload) == ""
    assert not extract_text_from_pdf(payload)


def test_image_only_pdf_yields_no_text():
    # A page with no text operators (what a scanned resume looks like to a text extractor).
    pdf = make_pdf([]).replace(b"BT /F1 10 Tf 40 800 Td 12 TL  ET", b"")
    assert extract_text_from_pdf_bytes(pdf).strip() == ""


def test_docx_paragraphs_and_tables_are_extracted():
    data = make_docx(
        ["Skills", "Python, FastAPI, PostgreSQL"],
        table=[["Company", "Role"], ["Fictional Health", "Python Developer"]],
    )
    text = extract_text_from_file(data, filename="cv.docx")
    assert "FastAPI" in text and "Fictional Health" in text


@pytest.fixture
async def client():
    from main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_upload_endpoint_edge_cases(client):
    ok = await client.post("/api/interview/resume/upload",
                           files={"file": ("cv.pdf", make_pdf(BACKEND_CASE["text"].splitlines()), "application/pdf")})
    assert ok.status_code == 200 and "Kafka" in ok.json()["data"]["resume_text"]

    empty = await client.post("/api/interview/resume/upload", files={"file": ("cv.pdf", b"", "application/pdf")})
    assert empty.status_code == 400

    corrupt = await client.post("/api/interview/resume/upload",
                                files={"file": ("cv.pdf", b"%PDF-1.4 garbage", "application/pdf")})
    assert corrupt.status_code == 400 and "Unable to read" in corrupt.text

    docx_bytes = make_docx(["EXPERIENCE", "Python Developer at Fictional Health", "- Built FastAPI services"])
    docx_ok = await client.post("/api/interview/resume/upload", files={
        "file": ("cv.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert docx_ok.status_code == 200 and "FastAPI" in docx_ok.json()["data"]["resume_text"]


def test_evidence_fields_are_present_and_honest(monkeypatch):
    monkeypatch.setenv("RESUME_AI_MODE", "off")
    from app.resume_processing.service import get_resume_processing_service

    out = get_resume_processing_service().process(resume_data=BACKEND_CASE["text"], role="Backend Developer")
    by_topic = {m.topic: m for m in out.matched_areas + out.partial_matches}
    kafka = by_topic["Message Queues"]
    assert kafka.evidence_type == "equivalent" and kafka.matched_phrase.lower() == "kafka"
    assert kafka.matched_phrase.lower() in kafka.evidence.lower()       # evidence is verbatim resume text
    api = by_topic["API Design"]
    assert api.evidence_type == "implied" and api.confidence < 0.72 and api in out.partial_matches
    go = by_topic["Go"]
    assert go.evidence_type == "explicit" and go.section == "Work Experience"
    for m in out.matched_areas + out.partial_matches:
        assert m.reason and m.matched_phrase
        assert "Demonstrated knowledge of" not in m.evidence             # no invented evidence


def test_synthetic_set_metrics_regression_guard(monkeypatch):
    monkeypatch.setenv("RESUME_AI_MODE", "off")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from evaluate_resume_analysis import evaluate

    summary, _ = evaluate()
    assert summary["recall"] >= 0.95
    assert summary["false_positives_confirmed"] == 0
    assert summary["implied_reported_as_confirmed"] == 0
    assert summary["cases"] >= 18
    passed, total = (int(x) for x in summary["role_checks_passed"].split("/"))
    assert passed >= total - 1, summary["role_checks_passed"]  # 18/19 at scoring v2 (was 12/15)
