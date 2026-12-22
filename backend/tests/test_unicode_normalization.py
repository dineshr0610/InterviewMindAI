"""QA regression: ligatures / exotic whitespace in extracted resumes, across PDF-style, DOCX and TXT inputs."""

import io

from app.resume_processing.parser import parse_resume_bytes
from app.utils.resume import clean_resume_text, normalize_unicode

TECH = "C++ C# .NET Node.js CI/CD TypeScript Go REST GraphQL PostgreSQL scikit-learn"


def test_ligatures_expand():
    assert normalize_unicode("Notiﬁcation ﬂow eﬀect oﬃce ﬄ ﬅﬆ") == "Notification flow effect office ffl stst"


def test_whitespace_and_invisible_characters():
    out = normalize_unicode("Back end dev​eloper­ ")
    assert out == "Back end developer "


def test_programming_terms_are_untouched():
    assert normalize_unicode(TECH) == TECH
    assert clean_resume_text(TECH) == TECH
    assert normalize_unicode("café") == "café"  # NFC composes accents


def test_txt_upload_is_normalised_and_keeps_skills():
    raw = ("Skills\nPython, C++, C#, .NET, Notiﬁcation systems, Workﬂow engines\n").encode("utf-8")
    text = parse_resume_bytes(raw, filename="cv.txt").cleaned_text
    assert "Notification" in text and "Workflow" in text and "ﬁ" not in text
    assert "C++" in text and "C#" in text and ".NET" in text


def test_docx_extraction_is_normalised():
    import docx

    d = docx.Document()
    d.add_paragraph("Skills")
    d.add_paragraph("Eﬃcient Python and TypeScript, C++")
    buf = io.BytesIO()
    d.save(buf)
    text = parse_resume_bytes(buf.getvalue(), filename="cv.docx").cleaned_text
    assert "Efficient Python and TypeScript, C++" in text
