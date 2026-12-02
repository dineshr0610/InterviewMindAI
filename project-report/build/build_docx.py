"""Assemble the final-year project report (DOCX) from build/chapters/*.md, diagrams and references.

python build_docx.py  ->  ../Final_Year_Project_Report.docx
Field codes (TOC, list of figures/tables, page numbers) are updated afterwards by Word (update_fields.ps1).
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

HERE = Path(__file__).parent
ROOT = HERE.parent
CH = HERE / "chapters"
ASSETS = ROOT / "assets"
OUT = ROOT / "Final_Year_Project_Report.docx"
TITLE = "InterviewMind AI: An AI-Powered Four-Stage Interview Preparation Platform"
SHORT = "InterviewMind AI – Final-Year Project Report"
BODY_FONT = "Times New Roman"
CHAPTERS = ["ch01", "ch02", "ch03", "ch04", "ch05", "ch06", "ch07", "ch08", "ch09", "ch10", "ch11", "ch12",
            "ch13", "ch14", "ch15", "ch16"]
APPENDICES = ["appA", "appB", "appC", "appD", "appE"]


# ============================================================================ low-level helpers

def set_cell_shading(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def set_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "begin")
    run._r.append(fld)
    run2 = paragraph.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    run2._r.append(it)
    run3 = paragraph.add_run()
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run3._r.append(sep)
    paragraph.add_run(placeholder)
    run5 = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run5._r.append(end)


def page_number_format(section, fmt, start=None):
    sectPr = section._sectPr
    pg = sectPr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sectPr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))


def continue_numbering(section):
    """A new section copies the previous section's settings; drop the inherited restart so pages run on."""
    for pg in section._sectPr.findall(qn("w:pgNumType")):
        if pg.get(qn("w:start")) is not None:
            del pg.attrib[qn("w:start")]
        pg.set(qn("w:fmt"), "decimal")
    return section


def keep_with_next(p):
    p.paragraph_format.keep_with_next = True


def bottom_border(p, color="1F3864", size=8):
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), str(size))
    b.set(qn("w:space"), "1")
    b.set(qn("w:color"), color)
    pbdr.append(b)
    pPr.append(pbdr)


def shade_paragraph(p, fill="F3F5F8"):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


# ============================================================================ styles

def setup_styles(doc):
    st = doc.styles
    normal = st["Normal"]
    normal.font.name = BODY_FONT
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.font.size = Pt(12)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)

    def heading(name, size, before, after, center=False, upper=False):
        s = st[name]
        s.font.name = BODY_FONT
        s.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.italic = False
        s.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
        s.paragraph_format.space_before = Pt(before)
        s.paragraph_format.space_after = Pt(after)
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.line_spacing = 1.15
        if center:
            s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if upper:
            s.font.all_caps = True
        return s

    heading("Heading 1", 18, 0, 18, center=True)
    heading("Heading 2", 14, 14, 6)
    heading("Heading 3", 12.5, 10, 4)
    heading("Heading 4", 12, 8, 2)
    from docx.enum.style import WD_STYLE_TYPE

    for name, size, italic in (("Figure Caption", 10.5, False), ("Table Caption", 10.5, False)):
        s = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        s.base_style = st["Normal"]
        s.font.size = Pt(size)
        s.font.bold = False
        s.font.italic = italic
        s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        s.paragraph_format.space_before = Pt(3)
        s.paragraph_format.space_after = Pt(10)
        s.paragraph_format.line_spacing = 1.1
    code = st.add_style("Code Block", WD_STYLE_TYPE.PARAGRAPH)
    code.base_style = st["Normal"]
    code.font.name = "Consolas"
    code.element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    code.font.size = Pt(9)
    code.paragraph_format.line_spacing = 1.0
    code.paragraph_format.space_after = Pt(0)
    code.paragraph_format.left_indent = Cm(0.4)
    cell = st.add_style("Table Text", WD_STYLE_TYPE.PARAGRAPH)
    cell.base_style = st["Normal"]
    cell.font.size = Pt(10)
    cell.paragraph_format.line_spacing = 1.0
    cell.paragraph_format.space_after = Pt(0)
    for lvl in ("TOC 1", "TOC 2", "TOC 3"):
        try:
            s = st[lvl]
        except KeyError:
            s = st.add_style(lvl, WD_STYLE_TYPE.PARAGRAPH)
        s.font.name = BODY_FONT
        s.font.size = Pt(12 if lvl == "TOC 1" else 11)
        s.font.bold = lvl == "TOC 1"
        s.paragraph_format.line_spacing = 1.15
        s.paragraph_format.space_after = Pt(2)
        s.paragraph_format.left_indent = Cm({"TOC 1": 0, "TOC 2": 0.6, "TOC 3": 1.2}[lvl])


# ============================================================================ inline markup

INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)")


def add_inline(p, text, size=None, bold=False):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Consolas")
            r.font.size = Pt((size or 12) - 1.5)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = p.add_run(part[1:-1])
            r.italic = True
        else:
            r = p.add_run(part)
        if size:
            r.font.size = Pt(size) if not (part.startswith("`")) else r.font.size
        if bold:
            r.bold = True


# ============================================================================ reference numbering

ALIAS: dict = {}


def canon(key):
    return ALIAS.get(key, key)


def load_refs():
    refs = {}
    for f in sorted((HERE / "refs").glob("*.md")):
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "|" not in line:
                continue
            parts = [x.strip() for x in line.split("|")]
            key = parts[0].strip("`[]@ ")
            text = parts[1] if len(parts) > 1 else ""
            url = parts[2] if len(parts) > 2 else ""
            if key and key not in refs:
                refs[key] = (text, url)
    # the same source defined under two keys by different authors -> one entry
        first = {}
    for key, (text, url) in list(refs.items()):
        norm = url.rstrip("/").lower()
        if norm and norm in first:
            ALIAS[key] = first[norm]
        elif norm:
            first[norm] = key
    return refs


class Numbering:
    def __init__(self):
        self.labels = {}       # id -> "Figure 4.1" / "Table 4.2" / "Equation (4.1)"
        self.cites = []        # citation keys in first-use order
        self.missing = set()


def scan(files_by_chapter, num: Numbering):
    """First pass: number figures/tables/equations per chapter and order citations."""
    for prefix, text in files_by_chapter:
        f = t = e = 0
        for line in text.splitlines():
            m = re.match(r"\s*\[\[FIG:([^|\]]+)\|", line)
            if m:
                f += 1
                num.labels[m.group(1).strip()] = f"Figure {prefix}.{f}"
            m = re.match(r"\s*\[\[TABLE:([^|\]]+)\|", line)
            if m:
                t += 1
                num.labels[m.group(1).strip()] = f"Table {prefix}.{t}"
            m = re.search(r"\{eq:([A-Za-z0-9_]+)\}\s*$", line)
            if m:
                e += 1
                num.labels[m.group(1)] = f"Equation ({prefix}.{e})"
            for group in re.findall(r"\[(@[^\]]+)\]", line):
                for key in re.findall(r"@([A-Za-z0-9_\-:.]+)", group):
                    key = canon(key)
                    if key not in num.cites:
                        num.cites.append(key)


def resolve(text, num: Numbering, refs):
    def ref(m):
        key = m.group(1)
        if key in num.labels:
            return num.labels[key]
        num.missing.add(key)
        return key

    text = re.sub(r"\{ref:([A-Za-z0-9_]+)\}", ref, text)

    def cite(m):
        keys = [canon(k.strip().lstrip("@")) for k in m.group(0)[1:-1].split(";")]
        nums = []
        for k in keys:
            if k in num.cites and k in refs:
                nums.append(num.cites.index(k) + 1)
            else:
                num.missing.add("cite:" + k)
        return "[" + ", ".join(str(n) for n in sorted(set(nums))) + "]" if nums else ""

    text = re.sub(r"\[@[A-Za-z0-9_\-:.]+(?:;\s*@?[A-Za-z0-9_\-:.]+)*\]", cite, text)
    return text


# ============================================================================ block rendering

def add_table(doc, rows, caption_label, caption):
    cap = doc.add_paragraph(style="Table Caption")
    r = cap.add_run(f"{caption_label}: ")
    r.bold = True
    add_inline(cap, caption, size=10.5)
    keep_with_next(cap)
    header = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    body = [[c.strip() for c in row.strip().strip("|").split("|")] for row in rows[2:]]
    ncols = len(header)
    table = doc.add_table(rows=1, cols=ncols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = table.rows[0].cells[i]
        c.paragraphs[0].style = "Table Text"
        add_inline(c.paragraphs[0], h, size=10, bold=True)
        set_cell_shading(c, "D9E2F3")
    set_repeat_header(table.rows[0])
    # column widths proportional to content (short ID/number columns stay narrow)
    total_cm = 15.8
    weights = []
    for ci in range(ncols):
        texts = [header[ci]] + [r[ci] if ci < len(r) else "" for r in body]
        avg = sum(len(t) for t in texts) / len(texts)
        longest_word = max((len(w) for t in texts for w in t.split()), default=4)
        weights.append(max(avg, longest_word * 1.15, 4))
    widths = [total_cm * w / sum(weights) for w in weights]
    min_cm = 1.6
    deficit = sum(min_cm - w for w in widths if w < min_cm)
    if deficit > 0:
        big = sum(w for w in widths if w >= min_cm)
        widths = [min_cm if w < min_cm else w - deficit * w / big for w in widths]
    table.autofit = False
    tblW = table._tbl.tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        table._tbl.tblPr.append(tblW)
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(total_cm * 567)))
    grid = table._tbl.tblGrid
    for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
        gc.set(qn("w:w"), str(int(w * 567)))
    pending_widths = widths
    for row in body:
        cells = table.add_row().cells
        for i in range(ncols):
            val = row[i] if i < len(row) else ""
            cells[i].paragraphs[0].style = "Table Text"
            add_inline(cells[i].paragraphs[0], val.replace("<br>", "; "), size=10)
    for row in table.rows:
        for c, w in zip(row.cells, pending_widths):
            c.width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_figure(doc, fid, label, caption, warnings):
    path = ASSETS / f"{fid}.png"
    if not path.exists():
        warnings.append(f"missing image {fid}")
        return
    from PIL import Image

    with Image.open(path) as im:
        w, h = im.size
        dpi = im.info.get("dpi", (220, 220))[0] or 220
    width_in = min(6.1, w / dpi)
    height_in = width_in * h / w
    if height_in > 6.0:  # keep tall flowcharts to about two thirds of a page
        width_in = width_in * 6.0 / height_in
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(path), width=Inches(width_in))
    cap = doc.add_paragraph(style="Figure Caption")
    r = cap.add_run(f"{label}: ")
    r.bold = True
    add_inline(cap, caption, size=10.5)


def add_equation(doc, expr, label):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.tab_stops.add_tab_stop(Cm(8), WD_TAB_ALIGNMENT.CENTER)
    pf.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
    pf.space_before = Pt(4)
    pf.space_after = Pt(8)
    p.add_run("\t")
    r = p.add_run(expr.strip())
    r.italic = True
    r.font.name = "Cambria Math"
    p.add_run("\t" + (label.replace("Equation ", "") if label else ""))


def render_markdown(doc, text, num, refs, chapter_title_prefix, warnings, numbered=True, chap_no=None):
    lines = text.splitlines()
    i = 0
    h2 = h3 = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i].rstrip())
                i += 1
            i += 1
            for k, bl in enumerate(block):
                p = doc.add_paragraph(style="Code Block")
                p.add_run(bl if bl else " ")
                shade_paragraph(p)
                if k < len(block) - 1:
                    p.paragraph_format.keep_with_next = len(block) < 30
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
            continue
        if s.startswith("# "):
            title = s[2:].strip()
            p = doc.add_paragraph(style="Heading 1")
            p.add_run(f"{chapter_title_prefix}{title}")
            i += 1
            continue
        if s.startswith("## "):
            h2 += 1
            h3 = 0
            p = doc.add_paragraph(style="Heading 2")
            p.add_run((f"{chap_no}.{h2}  " if numbered and chap_no else "") + resolve(s[3:].strip(), num, refs))
            i += 1
            continue
        if s.startswith("### "):
            h3 += 1
            p = doc.add_paragraph(style="Heading 3")
            p.add_run((f"{chap_no}.{h2}.{h3}  " if numbered and chap_no else "") + resolve(s[4:].strip(), num, refs))
            i += 1
            continue
        if s.startswith("#### "):
            p = doc.add_paragraph(style="Heading 4")
            p.add_run(resolve(s[5:].strip(), num, refs))
            i += 1
            continue
        m = re.match(r"\[\[FIG:([^|\]]+)\|(.*)\]\]$", s)
        if m:
            fid = m.group(1).strip()
            add_figure(doc, fid, num.labels.get(fid, fid), resolve(m.group(2).strip(), num, refs), warnings)
            i += 1
            continue
        m = re.match(r"\[\[TABLE:([^|\]]+)\|(.*)\]\]$", s)
        if m:
            tid = m.group(1).strip()
            rows = []
            i += 1
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(resolve(lines[i], num, refs))
                i += 1
            if len(rows) >= 2:
                add_table(doc, rows, num.labels.get(tid, tid), resolve(m.group(2).strip(), num, refs))
            else:
                warnings.append(f"table without rows {tid}")
            continue
        if s.startswith("|"):  # stray table without marker
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(resolve(lines[i], num, refs))
                i += 1
            if len(rows) >= 2:
                add_table(doc, rows, "Table", "")
            continue
        m = re.match(r"\$\$(.*)\$\$\s*(\{eq:([A-Za-z0-9_]+)\})?\s*$", s)
        if m:
            add_equation(doc, resolve(m.group(1), num, refs), num.labels.get(m.group(3) or "", ""))
            i += 1
            continue
        if s.startswith("- ") or s.startswith("* "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.3
            add_inline(p, resolve(s[2:], num, refs))
            i += 1
            continue
        m = re.match(r"(\d+)\.\s+(.*)", s)
        if m:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.3
            p.add_run(f"{m.group(1)}. ")
            add_inline(p, resolve(m.group(2), num, refs))
            i += 1
            continue
        # paragraph: join consecutive plain lines
        buf = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"(#|```|\[\[|\||- |\* |\d+\.\s|\$\$)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_inline(p, resolve(" ".join(buf), num, refs))


# ============================================================================ front matter

def parse_front():
    f = CH / "front.md"
    sections = {}
    if not f.exists():
        return sections
    cur = None
    for line in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"==\s*([A-Z_ ]+?)\s*==", line.strip())
        if m:
            cur = m.group(1).strip()
            sections[cur] = []
            continue
        if cur:
            sections[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def centered(doc, text, size=12, bold=False, space_after=6, italic=False, color=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    return p


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def front_heading(doc, text):
    p = doc.add_paragraph(style="Heading 1")
    p.add_run(text)


def cover_pages(doc):
    for _ in range(3):
        doc.add_paragraph()
    centered(doc, "A PROJECT REPORT ON", 13, True, 12)
    centered(doc, TITLE, 20, True, 18, color="1F3864")
    centered(doc, "Submitted in partial fulfilment of the requirements for the award of the degree of", 12, False, 4,
             italic=True)
    centered(doc, "INTEGRATED MASTER OF TECHNOLOGY (5 YEARS)", 13, True, 2)
    centered(doc, "in", 12, False, 2, italic=True)
    centered(doc, "COMPUTER SCIENCE AND ENGINEERING", 13, True, 24)
    centered(doc, "Submitted by", 12, False, 2, italic=True)
    centered(doc, "[Student Name]  ([Register Number])", 13, True, 24)
    centered(doc, "Under the guidance of", 12, False, 2, italic=True)
    centered(doc, "[Supervisor Name], [Designation]", 13, True, 36)
    centered(doc, "[Department of Computer Science and Engineering]", 12, True, 2)
    centered(doc, "[Institution Name]", 14, True, 2)
    centered(doc, "[City, State]", 12, False, 2)
    centered(doc, "[Academic Year]", 12, True, 2)
    page_break(doc)
    # title page
    for _ in range(4):
        doc.add_paragraph()
    centered(doc, TITLE, 18, True, 24, color="1F3864")
    centered(doc, "A project report submitted by", 12, False, 4, italic=True)
    centered(doc, "[Student Name]", 14, True, 2)
    centered(doc, "[Register Number]", 12, False, 24)
    centered(doc, "in partial fulfilment of the requirements for the degree of", 12, False, 2, italic=True)
    centered(doc, "Integrated Master of Technology in Computer Science and Engineering", 13, True, 40)
    centered(doc, "[Department of Computer Science and Engineering]", 12, True, 2)
    centered(doc, "[Institution Name], [City]", 12, True, 2)
    centered(doc, "[Month Year]", 12, False, 2)
    page_break(doc)


def certificate(doc):
    front_heading(doc, "Bonafide Certificate")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run("This is to certify that the project report titled ")
    r = p.add_run(f"“{TITLE}”")
    r.bold = True
    p.add_run(" is the bonafide work of [Student Name] ([Register Number]), who carried out the project work under "
              "my supervision in partial fulfilment of the requirements for the award of the degree of Integrated "
              "Master of Technology in Computer Science and Engineering at [Institution Name] during the academic "
              "year [Academic Year].")
    for _ in range(4):
        doc.add_paragraph()
    t = doc.add_table(rows=1, cols=2)
    left, right = t.rows[0].cells
    for cell, lines in ((left, ["[Signature]", "[Supervisor Name]", "SUPERVISOR", "[Designation]",
                                "[Department]", "[Institution Name]"]),
                        (right, ["[Signature]", "[Head of Department]", "HEAD OF THE DEPARTMENT", "[Designation]",
                                 "[Department]", "[Institution Name]"])):
        cell.paragraphs[0].add_run(lines[0])
        for ln in lines[1:]:
            q = cell.add_paragraph()
            r = q.add_run(ln)
            r.bold = ln.isupper()
    for _ in range(3):
        doc.add_paragraph()
    doc.add_paragraph("Submitted for the project viva-voce examination held on [Date].")
    for _ in range(3):
        doc.add_paragraph()
    t2 = doc.add_table(rows=1, cols=2)
    t2.rows[0].cells[0].paragraphs[0].add_run("[Internal Examiner]").bold = True
    t2.rows[0].cells[1].paragraphs[0].add_run("[External Examiner]").bold = True
    page_break(doc)


def text_section(doc, title, text, num, refs, warnings):
    front_heading(doc, title)
    render_markdown(doc, text, num, refs, "", warnings, numbered=False)
    page_break(doc)


def lists(doc):
    front_heading(doc, "Table of Contents")
    p = doc.add_paragraph()
    add_field(p, 'TOC \\o "1-2" \\h \\z \\u', "Right-click and choose Update Field to build the table of contents.")
    page_break(doc)
    front_heading(doc, "List of Figures")
    p = doc.add_paragraph()
    add_field(p, 'TOC \\h \\z \\t "Figure Caption,3"', "Update field to build the list of figures.")
    page_break(doc)
    front_heading(doc, "List of Tables")
    p = doc.add_paragraph()
    add_field(p, 'TOC \\h \\z \\t "Table Caption,3"', "Update field to build the list of tables.")
    page_break(doc)


def abbreviations(doc, text):
    front_heading(doc, "List of Abbreviations")
    rows = []
    for line in text.splitlines():
        if "|" in line and not line.strip().startswith("|---"):
            a, b = [x.strip() for x in line.strip().strip("|").split("|", 1)]
            if a and b and a.lower() not in ("term", "abbreviation"):
                rows.append((a, b))
    rows.sort(key=lambda x: x[0].lower())
    t = doc.add_table(rows=1, cols=2)
    t.style = "Table Grid"
    for c, h in zip(t.rows[0].cells, ("Abbreviation", "Expansion")):
        c.paragraphs[0].style = "Table Text"
        c.paragraphs[0].add_run(h).bold = True
        set_cell_shading(c, "D9E2F3")
    for a, b in rows:
        cells = t.add_row().cells
        cells[0].paragraphs[0].style = "Table Text"
        cells[0].paragraphs[0].add_run(a).bold = True
        cells[1].paragraphs[0].style = "Table Text"
        cells[1].paragraphs[0].add_run(b)
    for row in t.rows:
        row.cells[0].width = Cm(3.5)
        row.cells[1].width = Cm(12.5)


# ============================================================================ main

def header_footer(section, text):
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    hp = section.header.paragraphs[0]
    hp.text = ""
    r = hp.add_run(text)
    r.font.size = Pt(9)
    r.italic = True
    r.font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    bottom_border(hp, "A6A6A6", 4)
    fp = section.footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(fp, "PAGE", "1")


def build():
    doc = Document()
    setup_styles(doc)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.2)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.3)
    sec.header_distance = Cm(1.2)
    sec.footer_distance = Cm(1.1)
    sec.different_first_page_header_footer = True
    warnings = []
    refs = load_refs()
    num = Numbering()
    front = parse_front()

    chapter_texts = []
    for idx, name in enumerate(CHAPTERS, start=1):
        f = CH / f"{name}.md"
        if f.exists():
            chapter_texts.append((str(idx), name, f.read_text(encoding="utf-8")))
        else:
            warnings.append(f"missing chapter {name}")
    app_texts = []
    for name in APPENDICES:
        f = CH / f"{name}.md"
        if f.exists():
            app_texts.append((name[-1], name, f.read_text(encoding="utf-8")))
    scan([(p, t) for p, _, t in chapter_texts] + [(p, t) for p, _, t in app_texts], num)

    # ---- front matter (roman page numbers)
    cover_pages(doc)
    certificate(doc)
    if "DECLARATION" in front:
        text_section(doc, "Declaration", front["DECLARATION"], num, refs, warnings)
    if "ACKNOWLEDGEMENT" in front:
        text_section(doc, "Acknowledgement", front["ACKNOWLEDGEMENT"], num, refs, warnings)
    if "ABSTRACT" in front:
        text_section(doc, "Abstract", front["ABSTRACT"], num, refs, warnings)
    lists(doc)
    if "ABBREVIATIONS" in front:
        abbreviations(doc, front["ABBREVIATIONS"])
    page_number_format(sec, "lowerRoman", 1)
    header_footer(sec, SHORT)

    # ---- chapters (arabic page numbers, each chapter on a new page)
    first = True
    for prefix, name, text in chapter_texts:
        new = doc.add_section(WD_SECTION.NEW_PAGE)
        if first:
            page_number_format(new, "decimal", 1)
            header_footer(new, SHORT)
            new.different_first_page_header_footer = False
            first = False
        else:
            continue_numbering(new)
        render_markdown(doc, text, num, refs, f"Chapter {prefix}: ", warnings, numbered=True, chap_no=prefix)

    # ---- references
    continue_numbering(doc.add_section(WD_SECTION.NEW_PAGE))
    front_heading(doc, "References")
    for n, key in enumerate(num.cites, start=1):
        if key not in refs:
            continue
        text_, url = refs[key]
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(4)
        p.add_run(f"[{n}]\t")
        add_inline(p, text_.rstrip(". ") + ".")
        if url and url not in text_:
            r = p.add_run(f" Available: {url}")
            r.font.size = Pt(11)

    # ---- appendices
    for prefix, name, text in app_texts:
        continue_numbering(doc.add_section(WD_SECTION.NEW_PAGE))
        render_markdown(doc, text, num, refs, "", warnings, numbered=True, chap_no=prefix)

    # update fields on open as a fallback (Word asks the user)
    settings = doc.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)
    doc.save(OUT)
    unused = [k for k in num.cites if k not in refs]
    print("saved", OUT)
    print("figures", sum(1 for v in num.labels.values() if v.startswith("Figure")),
          "tables", sum(1 for v in num.labels.values() if v.startswith("Table")),
          "equations", sum(1 for v in num.labels.values() if v.startswith("Equation")),
          "references", len([k for k in num.cites if k in refs]))
    if unused:
        print("UNDEFINED CITATIONS", unused)
    if num.missing:
        print("UNRESOLVED", sorted(num.missing))
    for w in warnings:
        print("WARN", w)


if __name__ == "__main__":
    build()
