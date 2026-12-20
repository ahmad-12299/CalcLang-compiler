"""Builds docs/CalcLang_Project_Report.docx (A4, with a Contents page) from docs/project_report.md.

    python tools/build_report_docx.py

Run it again after you fill in your name, roll number, instructor and the Windows test result
in docs/project_report.md.

Needs:  pandoc  and  the python-docx package (pip install python-docx).
Optional: LibreOffice ('soffice') and 'pdftotext' (poppler) so the Contents page can show real
page numbers; without them the Contents page lists the sections without page numbers.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SOURCE = DOCS / "project_report.md"
OUTPUT = DOCS / "CalcLang_Project_Report.docx"

TEXT_WIDTH_CM = 16.4                       # A4 width 21 cm minus 2 x 2.3 cm margins
BLUE = RGBColor(0x1F, 0x3A, 0x7A)
PAGE_BREAK = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```'


# ---------------------------------------------------------------- markdown preparation
def headings_of(markdown: str):
    """(level, text) for every '#' and '##' heading outside code blocks."""
    result, in_code = [], False
    for line in markdown.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        elif not in_code:
            m = re.match(r"(#{1,2}) (.+)", line)
            if m:
                result.append((len(m.group(1)), m.group(2).strip()))
    return result


def prepare_markdown(markdown: str) -> str:
    """Replace the first \\newpage (after the cover) by: page break, Contents title, TOC placeholder."""
    first = markdown.index("\\newpage")
    markdown = (markdown[:first] + PAGE_BREAK + "\n\nContents\n\n[[TOC]]\n\n" + PAGE_BREAK
                + markdown[first + len("\\newpage"):])
    return markdown.replace("\\newpage", PAGE_BREAK)


# ---------------------------------------------------------------- docx polishing
def _style_map(doc):
    return {s.name: s for s in doc.styles}


def _set_font(style, name, size=None, bold=None, color=None):
    style.font.name = name
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    if size:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color


def _shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def _grid_borders(table):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "9AA5C8")
        borders.append(e)
    table._tbl.tblPr.append(borders)


def _fit_columns(table):
    """Give each column a width that fits its content (words are never broken mid-word)."""
    n = len(table.columns)
    weights = []
    for i in range(n):
        texts = [row.cells[i].text for row in table.rows]
        longest_word = max((len(w) for t in texts for w in t.split()), default=1)
        longest_text = max((len(t) for t in texts), default=1)
        weights.append(max(longest_word + 2, min(longest_text, 45) * 0.55))
    total = sum(weights)
    widths = [Cm(TEXT_WIDTH_CM * w / total) for w in weights]

    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)
    for i, width in enumerate(widths):
        table.columns[i].width = width
        for row in table.rows:
            row.cells[i].width = width


def _keep_together(table):
    """Small tables stay on one page; no row is split across pages."""
    for row in table.rows:
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
    if len(table.rows) <= 12:
        for row in table.rows[:-1]:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True


def _add_page_number_footer(doc):
    for section in doc.sections:
        p = section.footer.paragraphs[0] if section.footer.paragraphs else section.footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
            if tag:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tag)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = text
            run._r.append(el)
        run.font.size = Pt(9)


def _fill_contents(doc, entries, pages):
    """Replace the [[TOC]] placeholder by one line per heading with dot leaders and page numbers."""
    placeholder = next(p for p in doc.paragraphs if p.text.strip() == "[[TOC]]")
    for level, text in entries:
        para = placeholder.insert_paragraph_before()
        pf = para.paragraph_format
        pf.left_indent = Cm(0 if level == 1 else 0.8)
        pf.space_after = Pt(1)
        pf.space_before = Pt(3 if level == 1 else 0)
        pf.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        number = pages.get(text)
        run = para.add_run(text + ("\t" + str(number) if number else ""))
        run.font.size = Pt(11 if level == 1 else 10)
        run.font.bold = level == 1
    placeholder._element.getparent().remove(placeholder._element)
    # Style the "Contents" title paragraph
    for p in doc.paragraphs:
        if p.text.strip() == "Contents":
            for r in p.runs:
                r.font.size = Pt(18)
                r.font.bold = True
                r.font.color.rgb = BLUE
            break


def polish(raw: Path, out: Path, entries, pages) -> None:
    doc = Document(str(raw))
    for section in doc.sections:
        section.page_width, section.page_height = Cm(21.0), Cm(29.7)       # A4
        section.left_margin = section.right_margin = Cm(2.3)
        section.top_margin = section.bottom_margin = Cm(2.2)

    styles = _style_map(doc)
    for name in ("Normal", "Body Text", "First Paragraph", "Compact"):
        if name in styles:
            _set_font(styles[name], "Calibri", 11)
    for name, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        if name in styles:
            _set_font(styles[name], "Calibri", size, True, BLUE)
    if "Title" in styles:
        _set_font(styles["Title"], "Calibri", 26, True, BLUE)
    if "Subtitle" in styles:
        _set_font(styles["Subtitle"], "Calibri", 14, False, RGBColor(0x55, 0x55, 0x55))
    for name in ("Source Code", "Verbatim Char"):
        if name in styles:
            _set_font(styles[name], "Consolas", 9)

    for index, table in enumerate(doc.tables):
        _grid_borders(table)
        _fit_columns(table)
        for r, row in enumerate(table.rows):
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = Pt(1)
                    p.paragraph_format.space_after = Pt(1)
                    for run in p.runs:
                        run.font.size = Pt(9.5)
                        if r == 0 and index != 0:
                            run.font.bold = True
                if r == 0 and index != 0:
                    _shade(cell, "E4E9F7")
        _keep_together(table)

    _add_page_number_footer(doc)
    _fill_contents(doc, entries, pages)
    doc.save(str(out))


# ---------------------------------------------------------------- page numbers via a PDF render
def find_pages(docx_path: Path, entries) -> dict:
    """Render to PDF and find the page of every heading. Returns {} if the tools are missing."""
    if not (shutil.which("soffice") and shutil.which("pdftotext")):
        return {}
    work = docx_path.parent
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(work), str(docx_path)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pdf = docx_path.with_suffix(".pdf")
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True,
                          text=True).stdout
    pages = text.split("\f")
    found = {}
    for level, title in entries:
        for number, page in enumerate(pages, start=1):
            if number < 3:                      # skip the cover and the Contents page
                continue
            if any(line.strip() == title or (len(title) > 30 and line.strip().startswith(title[:30]))
                   for line in page.splitlines()):
                found[title] = number
                break
    return found


def main() -> int:
    if not shutil.which("pandoc"):
        print("pandoc is required (https://pandoc.org/installing.html)")
        return 1
    markdown = SOURCE.read_text(encoding="utf-8")
    entries = [(lvl, txt) for lvl, txt in headings_of(markdown)]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        prepared = tmp / "report.md"
        prepared.write_text(prepare_markdown(markdown), encoding="utf-8")
        raw = tmp / "raw.docx"
        subprocess.run(["pandoc", str(prepared), "-f", "markdown", "-o", str(raw),
                        f"--resource-path={DOCS}"], check=True)
        # Pass 1: no page numbers yet; measure where each heading lands. Pass 2: write them in.
        first = tmp / "pass1.docx"
        polish(raw, first, entries, {})
        pages = find_pages(first, entries)
        polish(raw, OUTPUT, entries, pages)
        if pages:                                # confirm the numbers did not move
            check = tmp / "check.docx"
            shutil.copy(OUTPUT, check)
            again = find_pages(check, entries)
            if again != pages:
                polish(raw, OUTPUT, entries, again)
                pages = again
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({len(entries)} contents entries, "
          f"{'with' if pages else 'without'} page numbers)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
