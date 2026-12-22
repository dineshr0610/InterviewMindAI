"""Resume parsing and section structuring engine.

Supports PDF (pypdf) and DOCX (python-docx) files, raw text cleaning,
and robust section/item identification across flexible resume formats.
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("interviewmind.resume_processing.parser")

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
    "text/plain",
}


@dataclass
class ResumeItem:
    """An individual entry inside a section (e.g., one project, one work experience role)."""
    title: str
    organization: Optional[str] = None
    date_range: Optional[str] = None
    description: str = ""
    bullet_points: List[str] = field(default_factory=list)
    raw_text: str = ""


@dataclass
class ResumeSection:
    """A detected logical section of a resume."""
    name: str  # canonical section name: skills, projects, experience, certifications, education, summary, etc.
    header_raw: str
    items: List[ResumeItem] = field(default_factory=list)
    raw_text: str = ""
    lines: List[str] = field(default_factory=list)


@dataclass
class ParsedResume:
    """Structured representation of a parsed resume."""
    raw_text: str
    cleaned_text: str
    sections: Dict[str, ResumeSection] = field(default_factory=dict)
    all_sentences: List[str] = field(default_factory=list)
    filename: Optional[str] = None


SECTION_PATTERNS = {
    "skills": [
        r"technical\s+skills?",
        r"core\s+competencies",
        r"skills?\s*(?:&|and)?\s*(?:abilities|tools|technologies)?",
        r"tech\s*stack",
        r"proficiencies",
        r"technologies",
        r"tools?\s*&?\s*frameworks?",
        r"programming\s+languages?",
    ],
    "projects": [
        r"(?:key|academic|personal|selected|technical)?\s*projects?",
        r"project\s+experience",
        r"featured\s+projects?",
        r"portfolio",
    ],
    "experience": [
        r"(?:work|professional|industry|relevant)?\s*experience",
        r"employment\s+history",
        r"internships?",
        r"work\s+history",
        r"career\s+history",
    ],
    "certifications": [
        r"certifications?",
        r"licenses?\s*(?:&|and)?\s*certifications?",
        r"courses?\s*(?:&|and)?\s*certificates?",
        r"credentials?",
    ],
    "education": [
        r"education(?:al\s+background)?",
        r"academic\s+history",
        r"qualifications?",
        r"degrees?",
    ],
    "summary": [
        r"(?:professional\s+)?summary",
        r"objective",
        r"profile",
        r"about\s+me",
    ],
    "activities": [
        # Volunteering/leadership entries are real evidence, but not project or employment evidence.
        r"volunteer(?:ing)?(?:\s+(?:work|experience))?",
        r"leadership(?:\s+(?:experience|roles?))?",
        r"extra[\s-]?curricular(?:\s+activities)?",
        r"(?:co-?curricular\s+)?activities",
        r"positions?\s+of\s+responsibility",
        r"community\s+(?:service|involvement)",
    ],
    "achievements": [
        r"achievements?",
        r"awards?\s*(?:&|and)?\s*honors?",
        r"awards?",
        r"hono(?:u)?rs?",
        r"publications?",
        r"hackathons?",
    ],
}


def extract_text_from_pdf_bytes(content: bytes) -> str:
    """Extract all text pages from PDF bytes."""
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:  # corrupt / encrypted / not a PDF: report "no text", never crash
        logger.warning("Unreadable PDF: %s", type(exc).__name__)
        return ""
    pages_text: List[str] = []
    for page in reader.pages:
        try:
            txt = page.extract_text() or ""
            if txt:
                pages_text.append(txt)
        except Exception as exc:
            logger.debug("Failed extracting PDF page text: %s", exc)

    return "\n\n".join(pages_text)


def extract_text_from_docx_bytes(content: bytes) -> str:
    """Extract text from DOCX bytes including paragraphs and tables."""
    try:
        import docx

        doc = docx.Document(io.BytesIO(content))
        elements: List[str] = []

        for p in doc.paragraphs:
            text = p.text.strip()
            if text:
                elements.append(text)

        for table in doc.tables:
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_cells:
                    elements.append(" | ".join(row_cells))

        return "\n".join(elements)
    except Exception as exc:
        logger.error("Failed extracting DOCX text: %s", exc)
        return ""


def clean_text(text: str) -> str:
    """Clean extracted resume text while preserving structural paragraphs."""
    if not text:
        return ""
    from app.utils.resume import normalize_unicode

    text = normalize_unicode(text)
    # Remove null and non-printable characters
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    # Normalize bullet points and dashes
    cleaned = re.sub(r"[\u2022\u2023\u25E6\u2043\u2219\u00B7\u25AA\u25AB\u25CF]", "\n• ", cleaned)
    # Replace horizontal tabs and multiple spaces with single space
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    # Remove excessive blank lines
    cleaned = re.sub(r"\n\s*\n\s*\n+", "\n\n", cleaned)
    return cleaned.strip()


def _split_into_sentences(text: str) -> List[str]:
    """Split text into sentence and bullet-point chunks for evidence mapping."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    chunks: List[str] = []
    for line in lines:
        # Strip leading bullet indicators
        cleaned_line = re.sub(r"^[\-\*\u2022\d\.\)]\s*", "", line).strip()
        if not cleaned_line:
            continue
        # Split by periods followed by space or capitalized letter
        parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", cleaned_line)
        for part in parts:
            p = part.strip()
            if len(p) >= 5:
                chunks.append(p)
    return chunks


def parse_resume_bytes(content: bytes, filename: Optional[str] = None) -> ParsedResume:
    """Parse resume from raw bytes (PDF, DOCX, or text) into a structured ParsedResume object."""
    lower_fn = (filename or "").lower()
    raw_text = ""

    if lower_fn.endswith(".docx") or lower_fn.endswith(".doc"):
        raw_text = extract_text_from_docx_bytes(content)
    elif lower_fn.endswith(".pdf") or content[:4] == b"%PDF":
        raw_text = extract_text_from_pdf_bytes(content)
    else:
        # Try PDF first, then docx, then utf-8 text
        if content[:4] == b"%PDF":
            raw_text = extract_text_from_pdf_bytes(content)
        elif b"word/document.xml" in content:
            raw_text = extract_text_from_docx_bytes(content)
        else:
            try:
                raw_text = content.decode("utf-8")
            except UnicodeDecodeError:
                raw_text = content.decode("latin-1", errors="ignore")

    return parse_resume_text(raw_text, filename=filename)


def parse_resume_text(raw_text: str, filename: Optional[str] = None) -> ParsedResume:
    """Parse plain or cleaned text into structured sections and candidate items."""
    cleaned = clean_text(raw_text)
    sections = _extract_sections(cleaned)
    sentences = _split_into_sentences(cleaned)

    return ParsedResume(
        raw_text=raw_text,
        cleaned_text=cleaned,
        sections=sections,
        all_sentences=sentences,
        filename=filename,
    )


def _collapse_letter_spacing(line: str) -> str:
    """'P R O J E C T S' -> 'PROJECTS' (letter-spaced headings in designed resumes)."""
    if re.fullmatch(r"(?:[A-Za-z&] ){3,}[A-Za-z]", line):
        return re.sub(r"(?<=\S) (?=\S)", "", line)
    return line


def _single_header(text: str) -> Optional[str]:
    for canonical_name, patterns in SECTION_PATTERNS.items():
        for pat in patterns:
            if re.fullmatch(rf"(?i){pat}", text):
                return canonical_name
    return None


def _match_section_header(line: str) -> Optional[str]:
    """Identify if a line is a section heading and return canonical section name."""
    clean_line = _collapse_letter_spacing(line.strip()).strip(":#-_=*[]()").strip()
    if not clean_line or len(clean_line) > 50:
        return None

    found = _single_header(clean_line)
    if found:
        return found
    # Combined headings: "Volunteering & Leadership", "Awards and Certifications", "Skills / Tools".
    parts = [p.strip() for p in re.split(r"\s*(?:&|\band\b|/|,|\|)\s*", clean_line, flags=re.I) if p.strip()]
    if len(parts) > 1:
        kinds = [_single_header(p) for p in parts]
        if all(kinds):
            return kinds[0]
    return None


_ICON_PREFIX = re.compile(r"^[^\w\s•\-*(\[\"']+\s*")
_URL_LINE = re.compile(
    r"(?i)(?:https?://\S+|www\.\S+|[\w-]+(?:\.[\w-]+)*\.(?:com|io|dev|app|tech|org|net|in|me|co|ai|site|xyz|page)(?:/\S*)?)"
)

def _is_url_line(line: str) -> bool:
    s = line.strip().strip("()<>")
    return " " not in s and bool(_URL_LINE.fullmatch(s))


def _looks_like_item_title(line: str) -> bool:
    """Project/role headings: unpunctuated, short, or mostly capitalised (long titles exist)."""
    if line.endswith((".", ";", ",")) or ":" in line or len(line) > 120:
        return False
    if len(line) < 75:
        return True
    words = re.findall(r"[A-Za-z][\w.+#-]*", line)
    capitalised = sum(1 for w in words if w[0].isupper()) / max(1, len(words))
    return capitalised >= 0.6


def _extract_sections(text: str) -> Dict[str, ResumeSection]:
    """Segment resume text into structured sections with child items."""
    lines = text.split("\n")
    sections: Dict[str, ResumeSection] = {}
    current_sec_name = "summary"
    current_header = "Summary / Header"
    current_lines: List[str] = []

    def flush_section():
        nonlocal current_sec_name, current_header, current_lines
        if current_lines:
            sec_text = "\n".join(current_lines).strip()
            items = _parse_section_items(current_sec_name, current_lines)
            if current_sec_name not in sections:
                sections[current_sec_name] = ResumeSection(
                    name=current_sec_name,
                    header_raw=current_header,
                    items=items,
                    raw_text=sec_text,
                    lines=list(current_lines),
                )
            else:
                # Merge into existing section
                existing = sections[current_sec_name]
                existing.raw_text += "\n" + sec_text
                existing.lines.extend(current_lines)
                existing.items.extend(items)
        current_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        detected_sec = _match_section_header(stripped)
        if detected_sec:
            flush_section()
            current_sec_name = detected_sec
            current_header = stripped
        else:
            current_lines.append(stripped)

    flush_section()
    return sections


def _is_continuation(previous: str, line: str) -> bool:
    """True when ``line`` is the wrapped remainder of ``previous`` rather than a new heading."""
    if not line:
        return False
    if previous.rstrip().endswith((".", "!", "?", ":")):
        return False
    # A heading with a separator ("Name — Subtitle", "Role | Company", a year) starts a new item,
    # even when the PDF puts a stray icon glyph ("/", "♂") in front of it.
    if re.search(r"\||–|—|\b(19|20)\d{2}\b", line):
        return False
    first = line[0]
    if first.islower() or first in "(&,%/+;)":
        return True
    # Title-like lines (most words capitalised, or containing separators/dates) start a new item.
    words = [w for w in re.findall(r"[A-Za-z][\w.+#-]*", line)]
    if not words:
        return True
    capitalised = sum(1 for w in words if w[0].isupper()) / len(words)
    looks_like_title = capitalised >= 0.6 or re.search(r"\||\u2013|\u2014|\b(19|20)\d{2}\b", line)
    return not looks_like_title


def _parse_section_items(section_name: str, lines: List[str]) -> List[ResumeItem]:
    """Parse section lines into individual project, experience, or skill blocks."""
    items: List[ResumeItem] = []
    if not lines:
        return items

    if section_name in ("projects", "experience"):
        current_title = ""
        current_bullets: List[str] = []
        current_text_lines: List[str] = []

        def flush_item():
            nonlocal current_title, current_bullets, current_text_lines
            if current_title or current_bullets or current_text_lines:
                title = current_title or (current_text_lines[0] if current_text_lines else "Project Entry")
                items.append(
                    ResumeItem(
                        title=title[:100],
                        description=" ".join(current_bullets or current_text_lines),
                        bullet_points=list(current_bullets),
                        raw_text="\n".join(current_text_lines),
                    )
                )
            current_title = ""
            current_bullets = []
            current_text_lines = []

        for line in lines:
            # Icon fonts decode to stray symbols ("♂", "¶", "/") in front of titles and links.
            stripped = _ICON_PREFIX.sub("", line.strip()).strip() or line.strip()
            is_bullet = stripped.startswith("•") or stripped.startswith("-") or stripped.startswith("*")
            cleaned_bullet = re.sub(r"^[\-\*\u2022\d\.\)]\s*", "", stripped).strip()

            # A link (live demo / repository) belongs to the item above it, never starts a new one and is
            # never glued onto a bullet (a repository URL is not evidence of a skill).
            if not is_bullet and _is_url_line(stripped):
                current_text_lines.append(stripped)
                continue

            # PDF text extraction wraps long bullets across lines. A non-bullet line that continues
            # an unfinished bullet belongs to that bullet, not to a new project/role.
            if not is_bullet and current_bullets and _is_continuation(current_bullets[-1], stripped):
                current_bullets[-1] = f"{current_bullets[-1]} {stripped}".strip()
                current_text_lines.append(stripped)
                continue

            # A long description line directly under a title (no bullets yet) belongs to that item.
            if not is_bullet and current_title and not current_bullets and len(stripped) >= 75 \
                    and not _looks_like_item_title(stripped):
                current_bullets.append(cleaned_bullet)
                current_text_lines.append(stripped)
                continue

            # Check if this line looks like a project/role title (no bullet, heading-like)
            if not is_bullet and _looks_like_item_title(stripped):
                flush_item()
                current_title = stripped
                current_text_lines.append(stripped)
            else:
                if is_bullet or len(cleaned_bullet) >= 20:
                    current_bullets.append(cleaned_bullet)
                current_text_lines.append(stripped)

        flush_item()
    else:
        # Generic single item containing all lines
        full_text = "\n".join(lines)
        items.append(
            ResumeItem(
                title=section_name.title(),
                description=full_text,
                bullet_points=[re.sub(r"^[\-\*\u2022]\s*", "", l).strip() for l in lines],
                raw_text=full_text,
            )
        )

    return items
