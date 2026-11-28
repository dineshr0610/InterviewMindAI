"""Stage 1 regressions found by debugging a real student resume (2026-11-28).

The real resume itself is never used here. Each defect is reproduced with fictional text that has the
same *shape*: icon glyphs before project titles, project titles over 75 characters, live-demo URL lines,
a "Volunteering & Leadership" section, "Vue.js"/"Node.js" next to a JavaScript requirement, "Tailwind"
without "CSS", and a frontend role that wrongly required TypeScript.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixtures"))
from resume_cases import ALL_ROLES, CASES  # noqa: E402

from app.resume_processing.parser import parse_resume_text  # noqa: E402
from tests.test_resume_documents_and_metrics import make_docx, make_pdf  # noqa: E402

FRESHER = next(c for c in CASES if c["id"] == "fresher_mern_projects_only")


def _service():
    from app.resume_processing.service import get_resume_processing_service

    return get_resume_processing_service()


def _ascii(text: str) -> str:
    """Helvetica in the generated PDF is Latin-1 only."""
    return text.replace("—", "-").replace("•", "-")


# ------------------------------------------------------------------ parsing
def test_long_titles_url_lines_and_icon_glyphs_keep_projects_whole():
    text = (
        "Projects\n"
        "♂Pulse — Responsive Music Streaming Web Application With Playlists and Lyrics Sync\n"
        "A music player that streams songs and keeps playlists in sync across devices for students.\n"
        "• Built the player UI with Vue.js and Tailwind\n"
        "• REST API in Express\n"
        "/Shopfront — Admin Dashboard\n"
        "shopfront.example.tech\n"
        "• Admin dashboard\n"
        "• MongoDB database\n"
    )
    projects = parse_resume_text(text).sections["projects"].items
    assert len(projects) == 2, [p.title for p in projects]
    assert projects[0].title.startswith("Pulse") and len(projects[0].bullet_points) == 3
    assert projects[1].title.startswith("Shopfront") and len(projects[1].bullet_points) == 2
    assert all("example.tech" not in p.title for p in projects)   # a link is never a project


def test_volunteering_section_is_not_project_evidence():
    parsed = parse_resume_text(_ascii(FRESHER["text"]).replace("-", "•", 0))
    assert "activities" in parsed.sections
    titles = [i.title for i in parsed.sections["projects"].items]
    assert not any("Coding Club" in t for t in titles)


@pytest.mark.parametrize("heading,kind", [
    ("P R O J E C T S", "projects"), ("Volunteering & Leadership", "activities"),
    ("E X P E R I E N C E", "experience"), ("Awards and Achievements", "achievements"),
])
def test_heading_variants(heading, kind):
    from app.resume_processing.parser import _match_section_header

    assert _match_section_header(heading) == kind


# ------------------------------------------------------------------ evidence
def test_js_inside_library_names_is_not_a_javascript_mention():
    out = _service().process(resume_data="PROJECTS\nPlayer\n- Built with Vue.js and Node.js", role="Frontend Developer")
    js = next(m for m in out.matched_areas + out.partial_matches if m.topic == "JavaScript")
    assert js.evidence_type == "equivalent"           # using a JS framework implies JavaScript...
    assert js.matched_phrase.lower() != "js"          # ...but "js" in "Vue.js" is not a mention


def test_tailwind_alias_and_strongest_evidence_wins():
    text = "PROJECTS\nRecipes\n- Built the UI with Vue.js and Tailwind\n\nSKILLS\nJavaScript"
    out = _service().process(resume_data=text, role="Frontend Developer")
    by = {m.topic: m for m in out.matched_areas + out.partial_matches}
    assert by["Tailwind CSS"].evidence_type == "explicit" and by["Tailwind CSS"].section == "Projects"
    # Project use of Vue.js (0.85) beats a bare skills-list mention of JavaScript (0.75).
    assert by["JavaScript"].section == "Projects" and by["JavaScript"].confidence == 0.85
    # A CSS framework only suggests responsive design.
    rwd = by.get("Responsive Web Design")
    assert rwd is None or rwd.evidence_type == "implied"


def test_activities_do_not_count_as_practical_evidence():
    text = "SKILLS\nPython\n\nVolunteering & Leadership\nClub lead\n- Taught Python workshops"
    out = _service().process(resume_data=text, role="Python Developer")
    py = next(m for m in out.matched_areas if m.topic == "Python")
    assert py.section == "Activities & Leadership"
    assert out.practical_evidence == 0.0


# ------------------------------------------------------------------ role data
def test_frontend_typescript_is_preferred_and_one_framework_is_enough():
    from app.data.catalog import get_catalog

    req = get_catalog().role_requirements("frontend_developer")
    assert "TypeScript" in req["preferred"] and "TypeScript" not in req["required"]
    view = next(r for r in get_catalog().technical_roles_view()["roles"] if r["role_id"] == "frontend_developer")
    assert view["_alternative_groups"]["frameworks"]["min"] == 1
    assert view["_requirements"]["HTML"] == "required" and view["_requirements"]["Redux"] == "preferred"
    out = _service().process(resume_data=FRESHER["text"], role="Frontend Developer")
    assert "TypeScript" not in out.missing_areas or out.required_coverage > 0


# ------------------------------------------------------------------ all 10 roles
def test_all_ten_roles_return_explained_scores_and_rank_sensibly():
    scores = {}
    for role in ALL_ROLES:
        out = _service().process(resume_data=FRESHER["text"], role=role)
        assert 0 <= out.role_match_score <= 100
        assert out.required_coverage is not None and out.practical_evidence is not None
        assert len(out.score_explanation) >= 5 and out.scoring_version == "2.0"
        assert out.has_work_experience is False and "Work experience" in out.missing_sections
        scores[role] = out.role_match_score
    assert len(scores) == 10
    best_relevant = max(scores[r] for r in FRESHER["relevant_roles"])
    worst_gap = best_relevant - max(scores[r] for r in FRESHER["unrelated_roles"])
    assert worst_gap >= 15, scores


def test_scores_are_deterministic_and_repeats_do_not_inflate():
    once = _service().process(resume_data=FRESHER["text"], role="Full Stack Developer")
    again = _service().process(resume_data=FRESHER["text"], role="Full Stack Developer")
    padded = _service().process(resume_data=FRESHER["text"] + "\nSKILLS\nReact React React Node.js Node.js", role="Full Stack Developer")
    assert once.role_match_score == again.role_match_score
    assert padded.role_match_score == once.role_match_score


# ------------------------------------------------------------------ real uploads through the API
@pytest.fixture
async def client():
    from main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def _upload_and_analyze(client, filename, payload, mime, role):
    up = await client.post("/api/interview/resume/upload", files={"file": (filename, payload, mime)})
    assert up.status_code == 200, up.text
    text = up.json()["data"]["resume_text"]
    res = await client.post("/api/interview/resume/analyze", json={"resume_text": text, "role": role})
    assert res.status_code == 200, res.text
    return text, res.json()["data"]


async def test_pdf_and_docx_uploads_reach_the_canonical_analyser(client):
    pdf = make_pdf(_ascii(FRESHER["text"]).splitlines())
    docx_bytes = make_docx(FRESHER["text"].splitlines())
    _, from_pdf = await _upload_and_analyze(client, "cv.pdf", pdf, "application/pdf", "Full Stack Developer")
    text_docx, from_docx = await _upload_and_analyze(
        client, "cv.docx", docx_bytes,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "Full Stack Developer")
    for data in (from_pdf, from_docx):
        topics = {m["topic"] for m in data["matched_areas"]}
        assert {"React", "Node.js", "MongoDB", "Express.js"} <= topics
        assert data["scoring_version"] == "2.0" and data["score_explanation"]
        for m in data["matched_areas"] + data["partial_matches"]:
            assert m["matched_phrase"] and m["reason"] and m["evidence_type"] in ("explicit", "equivalent", "implied")
    # The API returns exactly what the analyser computes (no second scoring path).
    direct = _service().process(resume_data=text_docx, role="Full Stack Developer")
    assert from_docx["role_match_score"] == direct.role_match_score


async def test_analysis_errors_are_explicit(client):
    bad_role = await client.post("/api/interview/resume/analyze", json={"resume_text": "Python", "role": "Astronaut"})
    assert bad_role.status_code == 400
    empty = await client.post("/api/interview/resume/analyze", json={"resume_text": "  ", "role": "Python Developer"})
    assert empty.status_code == 400
