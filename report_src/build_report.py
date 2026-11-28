from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT_DOCX = ROOT.parent / "AudioMind_Project_Report.docx"
OUT_PDF = ROOT.parent / "AudioMind_Project_Report.pdf"
OUT_MD = ROOT.parent / "AudioMind_Project_Report.md"

NAVY = RGBColor(0x1F, 0x38, 0x64)
ORANGE = RGBColor(0xC5, 0x5A, 0x11)
GREEN = RGBColor(0x54, 0x82, 0x35)
GRAY = RGBColor(0x40, 0x40, 0x40)
MID_GRAY = RGBColor(0x7F, 0x7F, 0x7F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

BODY_FONT = "Times New Roman"
CODE_FONT = "Consolas"
TEXT_WIDTH_IN = 6.25
MAX_IMAGE_HEIGHT_IN = 8.25

FRONT_FILES = ["00_front.md"]
MAIN_FILES = [f"ch{n:02d}.md" for n in range(1, 15)] + [
    "appendix_i.md",
    "appendix_ii.md",
    "references.md",
]


# ---------------------------------------------------------------------------
# Small XML helpers
# ---------------------------------------------------------------------------

def set_run_font(run, name=BODY_FONT, size=None, bold=None, italic=None, color=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color


def shade_run(run, fill):
    rpr = run._element.get_or_add_rPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    rpr.append(shd)


def shade_paragraph(paragraph, fill):
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def set_paragraph_border(paragraph, edge="bottom", color="1F3864", size=8, space=4):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    element = OxmlElement(f"w:{edge}")
    element.set(qn("w:val"), "single")
    element.set(qn("w:sz"), str(size))
    element.set(qn("w:space"), str(space))
    element.set(qn("w:color"), color)
    pbdr.append(element)


def set_cell_shading(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def set_table_borders(table, color="B4C6E7", size=4):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)
    tblpr.append(borders)


def set_table_cell_margins(table, top=45, bottom=55, left=80, right=80):
    tblpr = table._tbl.tblPr
    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    tblpr.append(margins)


def repeat_header_row(row):
    trpr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    trpr.append(header)


def prevent_row_split(row):
    trpr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    cant_split.set(qn("w:val"), "true")
    trpr.append(cant_split)


def add_bookmark(paragraph, name, bookmark_id):
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bookmark_id))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bookmark_id))
    ppr = paragraph._p.pPr
    if ppr is not None:
        ppr.addnext(start)
    else:
        paragraph._p.insert(0, start)
    paragraph._p.append(end)


def add_field(paragraph, instruction, placeholder="1", font_size=9, color=GRAY):
    run_begin = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    run_begin._r.append(begin)
    set_run_font(run_begin, BODY_FONT, font_size, color=color)

    run_instr = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    run_instr._r.append(instr)
    set_run_font(run_instr, BODY_FONT, font_size, color=color)

    run_sep = paragraph.add_run()
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run_sep._r.append(sep)
    set_run_font(run_sep, BODY_FONT, font_size, color=color)

    run_text = paragraph.add_run(placeholder)
    set_run_font(run_text, BODY_FONT, font_size, color=color)

    run_end = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run_end._r.append(end)
    set_run_font(run_end, BODY_FONT, font_size, color=color)


def set_page_number_format(section, fmt, start=1):
    sectpr = section._sectPr
    pg = sectpr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        cols = sectpr.find(qn("w:cols"))
        if cols is not None:
            cols.addprevious(pg)
        else:
            sectpr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))


# ---------------------------------------------------------------------------
# Inline markdown
# ---------------------------------------------------------------------------

TOKEN_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*)")


def add_inline(paragraph, text, bold=False, italic=False, size=None, color=None,
               font=BODY_FONT):
    position = 0
    for match in TOKEN_RE.finditer(text):
        if match.start() > position:
            run = paragraph.add_run(text[position:match.start()])
            set_run_font(run, font, size, bold=bold, italic=italic, color=color)
        token = match.group(0)
        if token.startswith("**") and token.endswith("**"):
            add_inline(paragraph, token[2:-2], bold=True, italic=italic, size=size,
                       color=color, font=font)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            code_size = (size - 1.0) if size else 9.2
            set_run_font(run, CODE_FONT, code_size, bold=bold, italic=False, color=color)
            shade_run(run, "F2F2F2")
        elif token.startswith("*") and token.endswith("*"):
            add_inline(paragraph, token[1:-1], bold=bold, italic=True, size=size,
                       color=color, font=font)
        position = match.end()
    if position < len(text):
        run = paragraph.add_run(text[position:])
        set_run_font(run, font, size, bold=bold, italic=italic, color=color)


# ---------------------------------------------------------------------------
# Markdown parser
# ---------------------------------------------------------------------------

def is_special_line(line):
    stripped = line.strip()
    if not stripped:
        return True
    if stripped.startswith(("#", "```", "FIGURE:", "TABLE:", "TABLE_NOCAP:", "[[", "> ")):
        return True
    if re.match(r"^[-*]\s+", stripped):
        return True
    if re.match(r"^\d+\.\s+", stripped):
        return True
    return False


def read_pipe_table(lines, index):
    while index < len(lines) and not lines[index].strip():
        index += 1
    rows = []
    while index < len(lines) and lines[index].strip().startswith("|"):
        raw = lines[index].strip().strip("|")
        cells = [cell.strip() for cell in raw.split("|")]
        if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            rows.append(cells)
        index += 1
    return rows, index


def parse_markdown(path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    blocks = []
    index = 0
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if not stripped:
            index += 1
            continue

        if stripped.startswith("```"):
            language = stripped[3:].strip()
            index += 1
            code_lines = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index].rstrip())
                index += 1
            index += 1
            blocks.append({"type": "code", "language": language, "lines": code_lines})
            continue

        if stripped.startswith("FIGURE:"):
            parts = [part.strip() for part in stripped[len("FIGURE:"):].split("|", 2)]
            if len(parts) != 3:
                raise ValueError(f"Bad FIGURE line in {path.name}: {stripped}")
            blocks.append({"type": "figure", "id": parts[0], "path": parts[1],
                           "caption": parts[2]})
            index += 1
            continue

        if stripped.startswith("TABLE_NOCAP:"):
            caption = stripped[len("TABLE_NOCAP:"):].strip()
            rows, index = read_pipe_table(lines, index + 1)
            blocks.append({"type": "table_nocap", "caption": caption, "rows": rows})
            continue

        if stripped.startswith("TABLE:"):
            parts = [part.strip() for part in stripped[len("TABLE:"):].split("|", 1)]
            if len(parts) != 2:
                raise ValueError(f"Bad TABLE line in {path.name}: {stripped}")
            rows, index = read_pipe_table(lines, index + 1)
            blocks.append({"type": "table", "id": parts[0], "caption": parts[1],
                           "rows": rows})
            continue

        if stripped.startswith("[[") and stripped.endswith("]]"):
            blocks.append({"type": "marker", "name": stripped[2:-2].strip()})
            index += 1
            continue

        heading = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading:
            blocks.append({"type": "heading", "level": len(heading.group(1)),
                           "text": heading.group(2).strip()})
            index += 1
            continue

        if stripped.startswith("> "):
            quote_lines = []
            while index < len(lines) and lines[index].strip().startswith("> "):
                quote_lines.append(lines[index].strip()[2:].strip())
                index += 1
            blocks.append({"type": "quote", "text": " ".join(quote_lines)})
            continue

        if re.match(r"^[-*]\s+", stripped):
            items = []
            while index < len(lines) and re.match(r"^[-*]\s+", lines[index].strip()):
                items.append(re.sub(r"^[-*]\s+", "", lines[index].strip()))
                index += 1
            blocks.append({"type": "bullets", "items": items})
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while index < len(lines) and re.match(r"^\d+\.\s+", lines[index].strip()):
                match = re.match(r"^(\d+)\.\s+(.*)$", lines[index].strip())
                items.append((int(match.group(1)), match.group(2)))
                index += 1
            blocks.append({"type": "numbers", "items": items})
            continue

        paragraph_lines = [stripped]
        index += 1
        while index < len(lines) and not is_special_line(lines[index]):
            paragraph_lines.append(lines[index].strip())
            index += 1
        blocks.append({"type": "paragraph", "text": " ".join(paragraph_lines)})

    return blocks


# ---------------------------------------------------------------------------
# Document setup
# ---------------------------------------------------------------------------

def add_style(document, name, base="Normal", font=BODY_FONT, size=11, bold=False,
              italic=False, color=None, space_before=0, space_after=6,
              line_spacing=1.15, alignment=None):
    style = document.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = document.styles[base]
    style.font.name = font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    if color is not None:
        style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), font)
    paragraph_format = style.paragraph_format
    paragraph_format.space_before = Pt(space_before)
    paragraph_format.space_after = Pt(space_after)
    paragraph_format.line_spacing = line_spacing
    if alignment is not None:
        paragraph_format.alignment = alignment
    return style


def setup_document():
    document = Document()
    section = document.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)

    normal = document.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(11)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), BODY_FONT)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.widow_control = True

    for level, size, color, before, after in (
        (1, 18, NAVY, 0, 12),
        (2, 13.5, NAVY, 14, 6),
        (3, 11.5, RGBColor(0x33, 0x33, 0x33), 10, 4),
    ):
        style = document.styles[f"Heading {level}"]
        style.font.name = BODY_FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.italic = False
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.line_spacing = 1.05
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        srpr = style.element.get_or_add_rPr()
        srfonts = srpr.get_or_add_rFonts()
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            srfonts.set(qn(attr), BODY_FONT)

    add_style(document, "Front Heading", size=17, bold=True, color=NAVY,
              space_before=0, space_after=18, line_spacing=1.0,
              alignment=WD_ALIGN_PARAGRAPH.CENTER)
    add_style(document, "Figure Caption", size=9.5, italic=True, color=GRAY,
              space_before=3, space_after=10, line_spacing=1.0,
              alignment=WD_ALIGN_PARAGRAPH.CENTER)
    add_style(document, "Table Caption", size=9.5, bold=True, color=NAVY,
              space_before=8, space_after=4, line_spacing=1.0,
              alignment=WD_ALIGN_PARAGRAPH.LEFT)
    add_style(document, "Table Text", size=8.8, space_before=0, space_after=0,
              line_spacing=1.0, alignment=WD_ALIGN_PARAGRAPH.LEFT)
    add_style(document, "Code Block", font=CODE_FONT, size=8.0, space_before=0,
              space_after=0, line_spacing=1.0, alignment=WD_ALIGN_PARAGRAPH.LEFT)
    add_style(document, "Block Quote", size=10.5, italic=True, color=RGBColor(0x33, 0x33, 0x33),
              space_before=6, space_after=10, line_spacing=1.1,
              alignment=WD_ALIGN_PARAGRAPH.LEFT)
    add_style(document, "Reference", size=10, space_before=0, space_after=4,
              line_spacing=1.0, alignment=WD_ALIGN_PARAGRAPH.LEFT)
    add_style(document, "List Text", size=11, space_before=0, space_after=3,
              line_spacing=1.1, alignment=WD_ALIGN_PARAGRAPH.LEFT)
    add_style(document, "LOF Entry", size=9.5, space_before=0, space_after=3,
              line_spacing=1.0, alignment=WD_ALIGN_PARAGRAPH.LEFT)
    return document


def configure_header_footer(section, roman=False, with_header=True):
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)
    set_page_number_format(section, "lowerRoman" if roman else "decimal", 1)

    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if with_header:
        run = hp.add_run("AudioMind  |  Project Report")
        set_run_font(run, BODY_FONT, 8.5, color=MID_GRAY)
        run.font.small_caps = True
        set_paragraph_border(hp, "bottom", "BFBFBF", 4, 4)

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if with_header:
        add_field(fp, " PAGE ", "1", 9, MID_GRAY)


# ---------------------------------------------------------------------------
# Title page
# ---------------------------------------------------------------------------

def build_title_page(document):
    section = document.sections[0]
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False

    top = document.add_paragraph()
    top.paragraph_format.space_before = Pt(24)
    top.paragraph_format.space_after = Pt(26)
    set_paragraph_border(top, "bottom", "C55A11", 18, 0)

    label = document.add_paragraph()
    label.alignment = WD_ALIGN_PARAGRAPH.LEFT
    label.paragraph_format.space_after = Pt(10)
    run = label.add_run("ACADEMIC PROJECT REPORT")
    set_run_font(run, BODY_FONT, 11, bold=True, color=ORANGE)
    run.font.small_caps = True

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title.paragraph_format.space_before = Pt(0)
    title.paragraph_format.space_after = Pt(2)
    title.paragraph_format.line_spacing = 0.95
    run = title.add_run("AudioMind")
    set_run_font(run, BODY_FONT, 46, bold=True, color=NAVY)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.LEFT
    subtitle.paragraph_format.space_before = Pt(0)
    subtitle.paragraph_format.space_after = Pt(18)
    subtitle.paragraph_format.line_spacing = 1.05
    run = subtitle.add_run(
        "A Deep-Learning-Based Audio Intelligence and Emergency Detection System"
    )
    set_run_font(run, BODY_FONT, 17, bold=False, color=GRAY)

    rule = document.add_paragraph()
    rule.paragraph_format.space_before = Pt(0)
    rule.paragraph_format.space_after = Pt(18)
    set_paragraph_border(rule, "bottom", "1F3864", 8, 0)

    description = document.add_paragraph()
    description.alignment = WD_ALIGN_PARAGRAPH.LEFT
    description.paragraph_format.space_before = Pt(0)
    description.paragraph_format.space_after = Pt(0)
    description.paragraph_format.line_spacing = 1.25
    run = description.add_run(
        "Integrating speech recognition, speaker analysis, sound event detection, "
        "music analysis, source separation, contextual understanding, explainable "
        "risk assessment, and multi-channel notification in a single workflow."
    )
    set_run_font(run, BODY_FONT, 11, italic=True, color=GRAY)

    for _ in range(7):
        spacer = document.add_paragraph()
        spacer.paragraph_format.space_before = Pt(0)
        spacer.paragraph_format.space_after = Pt(0)

    date = document.add_paragraph()
    date.alignment = WD_ALIGN_PARAGRAPH.LEFT
    date.paragraph_format.space_before = Pt(0)
    date.paragraph_format.space_after = Pt(4)
    run = date.add_run("November 2026")
    set_run_font(run, BODY_FONT, 12, bold=True, color=NAVY)

    basis = document.add_paragraph()
    basis.alignment = WD_ALIGN_PARAGRAPH.LEFT
    basis.paragraph_format.space_before = Pt(0)
    basis.paragraph_format.space_after = Pt(0)
    run = basis.add_run("Prepared from the AudioMind project documentation")
    set_run_font(run, BODY_FONT, 9.5, color=MID_GRAY)


# ---------------------------------------------------------------------------
# Rendering helpers
# ---------------------------------------------------------------------------

def add_front_heading(document, text, first):
    p = document.add_paragraph(style="Front Heading")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(18)
    p.paragraph_format.keep_with_next = True
    if not first:
        p.paragraph_format.page_break_before = True
    run = p.add_run(text)
    set_run_font(run, BODY_FONT, 17, bold=True, color=NAVY)
    set_paragraph_border(p, "bottom", "C55A11", 8, 6)
    return p


def add_heading(document, text, level, first):
    p = document.add_paragraph(style=f"Heading {level}")
    if level == 1:
        p.paragraph_format.page_break_before = not first
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(12)
        run = p.add_run(text)
        set_run_font(run, BODY_FONT, 18, bold=True, color=NAVY)
        set_paragraph_border(p, "bottom", "C55A11", 8, 5)
    elif level == 2:
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        run = p.add_run(text)
        set_run_font(run, BODY_FONT, 13.5, bold=True, color=NAVY)
    else:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        set_run_font(run, BODY_FONT, 11.5, bold=True, color=RGBColor(0x33, 0x33, 0x33))
    return p


def add_body(document, text, space_before=None):
    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if space_before is not None:
        p.paragraph_format.space_before = Pt(space_before)
    add_inline(p, text)
    return p


def add_bullets(document, items):
    for item in items:
        p = document.add_paragraph(style="List Text")
        p.paragraph_format.left_indent = Inches(0.32)
        p.paragraph_format.first_line_indent = Inches(-0.20)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.32))
        run = p.add_run("\u2022\t")
        set_run_font(run, BODY_FONT, 11, color=ORANGE)
        add_inline(p, item)


def add_numbers(document, items):
    for position, entry in enumerate(items, start=1):
        if isinstance(entry, tuple):
            number, item = entry
        else:
            number, item = position, entry
        p = document.add_paragraph(style="List Text")
        p.paragraph_format.left_indent = Inches(0.40)
        p.paragraph_format.first_line_indent = Inches(-0.30)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.40))
        run = p.add_run(f"{number}.\t")
        set_run_font(run, BODY_FONT, 11, bold=True, color=NAVY)
        add_inline(p, item)


def add_quote(document, text):
    p = document.add_paragraph(style="Block Quote")
    p.paragraph_format.left_indent = Inches(0.35)
    p.paragraph_format.right_indent = Inches(0.35)
    shade_paragraph(p, "F7F9FC")
    set_paragraph_border(p, "left", "C55A11", 18, 8)
    add_inline(p, text, italic=True, size=10.5, color=RGBColor(0x33, 0x33, 0x33))


def add_code_block(document, lines, language):
    cleaned = lines if lines else [""]
    for index, line in enumerate(cleaned):
        p = document.add_paragraph(style="Code Block")
        p.paragraph_format.left_indent = Inches(0.12)
        p.paragraph_format.right_indent = Inches(0.02)
        p.paragraph_format.space_before = Pt(6 if index == 0 else 0)
        p.paragraph_format.space_after = Pt(10 if index == len(cleaned) - 1 else 0)
        p.paragraph_format.line_spacing = 1.0
        shade_paragraph(p, "F6F8FA")
        set_paragraph_border(p, "left", "1F3864", 12, 6)
        run = p.add_run(line if line else " ")
        set_run_font(run, CODE_FONT, 8.0, color=RGBColor(0x1A, 0x1A, 0x1A))
        for text_element in run._r.findall(qn("w:t")):
            text_element.set(qn("xml:space"), "preserve")


def add_caption(document, text, kind, bookmark_name=None, bookmark_id=None):
    style = "Figure Caption" if kind == "figure" else "Table Caption"
    p = document.add_paragraph(style=style)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if kind == "figure" else WD_ALIGN_PARAGRAPH.LEFT
    if kind == "table":
        p.paragraph_format.keep_with_next = True
    add_inline(p, text, size=9.5, bold=(kind == "table"),
               italic=(kind == "figure"), color=(NAVY if kind == "table" else GRAY))
    if bookmark_name and bookmark_id is not None:
        add_bookmark(p, bookmark_name, bookmark_id)
    return p


def add_figure(document, block, bookmark_id):
    image_path = ROOT / block["path"]
    if not image_path.exists():
        raise FileNotFoundError(f"Figure image not found: {image_path}")
    with Image.open(image_path) as image:
        pixel_width, pixel_height = image.size
    if block["id"] == "14.1":
        width = 3.2
        height = 3.2
    else:
        width = TEXT_WIDTH_IN
        height = width * pixel_height / pixel_width
        if height > MAX_IMAGE_HEIGHT_IN:
            height = MAX_IMAGE_HEIGHT_IN
            width = height * pixel_width / pixel_height

    p = document.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(str(image_path), width=Inches(width))
    add_caption(document, f"Figure {block['id']}: {block['caption']}", "figure",
                f"_Fig_{block['id'].replace('.', '_')}", bookmark_id)


def compute_column_widths(rows, total_in=TEXT_WIDTH_IN):
    column_count = max(len(row) for row in rows)
    weights = []
    for column in range(column_count):
        lengths = []
        for row in rows:
            value = row[column] if column < len(row) else ""
            plain = re.sub(r"[*`]", "", value)
            lengths.append(len(plain))
        longest = max(6, max(lengths) if lengths else 6)
        weights.append(max(7.0, min(42.0, longest ** 0.78)))
    total_weight = sum(weights)
    widths = [total_in * weight / total_weight for weight in weights]
    minimum = 0.55
    deficit = sum(max(0.0, minimum - width) for width in widths)
    if deficit > 0:
        widths = [max(minimum, width) for width in widths]
        excess = sum(widths) - total_in
        flexible = [index for index, width in enumerate(widths) if width > minimum + 0.01]
        while excess > 0 and flexible:
            share = excess / len(flexible)
            for index in flexible:
                reduction = min(share, widths[index] - minimum)
                widths[index] -= reduction
                excess -= reduction
            flexible = [index for index in flexible if widths[index] > minimum + 0.01]
    return [Inches(width) for width in widths]


def add_table(document, rows, caption, bookmark_id=None, bookmark_name=None):
    if not rows:
        return
    if caption:
        add_caption(document, caption, "table", bookmark_name, bookmark_id)

    column_count = max(len(row) for row in rows)
    normalized = []
    for row in rows:
        padded = list(row) + [""] * (column_count - len(row))
        normalized.append(padded)

    table = document.add_table(rows=len(normalized), cols=column_count)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False
    set_table_borders(table, "B4C6E7", 4)
    set_table_cell_margins(table)

    widths = compute_column_widths(normalized)
    keep_table_together = len(normalized) <= 18
    for row_index, row in enumerate(normalized):
        table_row = table.rows[row_index]
        prevent_row_split(table_row)
        if row_index == 0:
            repeat_header_row(table_row)
        for column_index, value in enumerate(row):
            cell = table_row.cells[column_index]
            cell.width = widths[column_index]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if row_index == 0:
                set_cell_shading(cell, "1F3864")
            elif row_index % 2 == 0:
                set_cell_shading(cell, "EEF3FA")
            paragraph = cell.paragraphs[0]
            paragraph.style = document.styles["Table Text"]
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if row_index < len(normalized) - 1 and (
                keep_table_together or row_index < 3
            ):
                paragraph.paragraph_format.keep_with_next = True
            add_inline(
                paragraph,
                value,
                bold=(row_index == 0),
                color=(WHITE if row_index == 0 else RGBColor(0x1A, 0x1A, 0x1A)),
                size=8.8,
            )

    for column_index, width in enumerate(widths):
        for cell in table.columns[column_index].cells:
            cell.width = width


def add_lof_entries(document, entries, kind):
    if not entries:
        p = document.add_paragraph("No entries are available.")
        add_inline(p, "No entries are available.")
        return
    label = "Figure" if kind == "figure" else "Table"
    for entry in entries:
        p = document.add_paragraph(style="LOF Entry")
        p.paragraph_format.tab_stops.add_tab_stop(
            Inches(TEXT_WIDTH_IN), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
        )
        p.paragraph_format.left_indent = Inches(0.0)
        p.paragraph_format.first_line_indent = Inches(0.0)
        text = f"{label} {entry['id']}: {entry['caption']}"
        add_inline(p, text, size=9.5)
        run = p.add_run("\t")
        set_run_font(run, BODY_FONT, 9.5)
        bookmark = f"_Fig_{entry['id'].replace('.', '_')}" if kind == "figure" \
            else f"_Tab_{entry['id'].replace('.', '_')}"
        add_field(p, f" PAGEREF {bookmark} \\h ", "0", 9.5, GRAY)


# ---------------------------------------------------------------------------
# Front matter rendering
# ---------------------------------------------------------------------------

def render_front(document, blocks, figures, tables):
    first_heading = True
    next_bookmark = 1000
    for block in blocks:
        kind = block["type"]
        if kind == "heading":
            if block["level"] == 1:
                add_front_heading(document, block["text"], first_heading)
                first_heading = False
            else:
                add_heading(document, block["text"], block["level"], False)
        elif kind == "paragraph":
            add_body(document, block["text"])
        elif kind == "bullets":
            add_bullets(document, block["items"])
        elif kind == "numbers":
            add_numbers(document, block["items"])
        elif kind == "quote":
            add_quote(document, block["text"])
        elif kind == "code":
            add_code_block(document, block["lines"], block["language"])
        elif kind == "figure":
            add_figure(document, block, next_bookmark)
            next_bookmark += 1
        elif kind == "table":
            add_table(document, block["rows"], f"Table {block['id']}: {block['caption']}",
                      bookmark_id=next_bookmark,
                      bookmark_name=f"_Tab_{block['id'].replace('.', '_')}")
            next_bookmark += 1
        elif kind == "table_nocap":
            add_table(document, block["rows"], block["caption"])
        elif kind == "marker":
            name = block["name"]
            if name == "TOC":
                p = document.add_paragraph()
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(4)
                add_field(
                    p,
                    ' TOC \\o "1-2" \\h \\z \\u ',
                    "The table of contents will be generated when the document fields are updated.",
                    10,
                    GRAY,
                )
            elif name == "LOF":
                add_lof_entries(document, figures, "figure")
            elif name == "LOT":
                add_lof_entries(document, tables, "table")
            elif name == "PAGEBREAK":
                pass


# ---------------------------------------------------------------------------
# Main matter rendering
# ---------------------------------------------------------------------------

def render_main(document, blocks, figures, tables):
    first_block = True
    previous_type = None
    next_bookmark = 5000
    for block in blocks:
        kind = block["type"]
        if kind == "heading":
            if block["level"] == 1:
                add_heading(document, block["text"], 1, first_block)
            else:
                add_heading(document, block["text"], block["level"], False)
        elif kind == "paragraph":
            text = block["text"]
            if re.match(r"^\[\d+\]\s", text):
                p = document.add_paragraph(style="Reference")
                p.paragraph_format.left_indent = Inches(0.38)
                p.paragraph_format.first_line_indent = Inches(-0.38)
                add_inline(p, text, size=10)
            else:
                space_before = 8 if previous_type in ("table", "code") else None
                add_body(document, text, space_before)
        elif kind == "bullets":
            add_bullets(document, block["items"])
        elif kind == "numbers":
            add_numbers(document, block["items"])
        elif kind == "quote":
            add_quote(document, block["text"])
        elif kind == "code":
            add_code_block(document, block["lines"], block["language"])
        elif kind == "figure":
            add_figure(document, block, next_bookmark)
            next_bookmark += 1
        elif kind == "table":
            add_table(document, block["rows"], f"Table {block['id']}: {block['caption']}",
                      bookmark_id=next_bookmark,
                      bookmark_name=f"_Tab_{block['id'].replace('.', '_')}")
            next_bookmark += 1
        elif kind == "table_nocap":
            add_table(document, block["rows"], block["caption"])
        elif kind == "marker":
            pass
        previous_type = kind
        first_block = False


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def main():
    missing = [name for name in FRONT_FILES + MAIN_FILES if not (CONTENT / name).exists()]
    if missing:
        raise FileNotFoundError("Missing content files: " + ", ".join(missing))

    front_blocks = []
    for name in FRONT_FILES:
        front_blocks.extend(parse_markdown(CONTENT / name))
    main_blocks = []
    for name in MAIN_FILES:
        main_blocks.extend(parse_markdown(CONTENT / name))

    figures = [
        {"id": block["id"], "caption": block["caption"]}
        for block in main_blocks if block["type"] == "figure"
    ]
    tables = [
        {"id": block["id"], "caption": block["caption"]}
        for block in main_blocks if block["type"] == "table"
    ]

    document = setup_document()
    build_title_page(document)

    front_section = document.add_section(WD_SECTION.NEW_PAGE)
    configure_header_footer(front_section, roman=True, with_header=True)
    render_front(document, front_blocks, figures, tables)

    main_section = document.add_section(WD_SECTION.NEW_PAGE)
    configure_header_footer(main_section, roman=False, with_header=True)
    render_main(document, main_blocks, figures, tables)

    properties = document.core_properties
    properties.title = "AudioMind Project Report"
    properties.subject = "Audio Intelligence and Emergency Detection System"
    properties.author = "AudioMind Project Documentation"
    properties.comments = "Prepared from the AudioMind project documentation."
    properties.keywords = "AudioMind, audio intelligence, emergency detection, Whisper, AST, Demucs, Gemini, FastAPI, React"

    document.save(OUT_DOCX)

    combined = ["# AudioMind Project Report", ""]
    for name in FRONT_FILES + MAIN_FILES:
        combined.append((CONTENT / name).read_text(encoding="utf-8").strip())
        combined.append("")
        combined.append("[[PAGEBREAK]]")
        combined.append("")
    OUT_MD.write_text("\n".join(combined), encoding="utf-8")

    print(f"Wrote {OUT_DOCX}")
    print(f"Wrote {OUT_MD}")
    print(f"Figures: {len(figures)}; numbered tables: {len(tables)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
