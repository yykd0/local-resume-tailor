"""Editable Word layouts and PDF conversion."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from .core import digest, export_pair, pdf_text, save, validate, verify_text
from .native_support import section_kind

CATALOG = json.loads(Path(__file__).with_name("native_catalog.json").read_text(encoding="utf-8"))
BUILTINS = ("editorial", "chronicle", "portfolio")


def line(parent, text, size=10, *, face="Carlito", color="27343A", bold=False, after=3):
    p = parent.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = 1.13
    r = p.add_run(text)
    r.font.name, r.font.size, r.font.bold = face, Pt(size), bold
    r.font.color.rgb = RGBColor.from_string(color)
    r._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Noto Serif CJK SC" if face == "Liberation Serif" else "Noto Sans CJK SC")
    return p


def fill(cell, color):
    shade = OxmlElement("w:shd")
    shade.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(shade)


def sections(parent, rows, accent, compact=False):
    for section in rows:
        p = line(parent, section["title"], 13, face="Liberation Serif", color=accent, after=4)
        p.paragraph_format.keep_with_next = True
        for entry in section["entries"]:
            if entry["title"]:
                p = line(parent, entry["title"], 10, bold=True, after=1)
                p.paragraph_format.keep_with_next = bool(entry["bullets"] or entry.get("subtitle") or entry.get("date"))
            meta = "   ·   ".join(v for v in (entry.get("subtitle"), entry.get("date")) if v)
            if meta:
                line(parent, meta, 9, color=accent, after=2)
            for bullet in entry["bullets"]:
                line(parent, bullet, 9 if compact else 10, after=3)


def original(master, style, photo, output):
    doc = Document()
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21)
    section.left_margin = section.right_margin = Cm(1.8)
    section.top_margin = section.bottom_margin = Cm(1.65)
    accent = {"editorial": "622940", "chronicle": "21524E", "portfolio": "23456F"}[style]
    if photo:
        section.header.paragraphs[0].add_run().add_picture(str(photo), height=Cm(1.6))
    line(doc, master["name"], 26, face="Liberation Serif", color=accent, after=2)
    line(doc, master["contact"], 9, after=12)
    rows = master["sections"]
    if style == "editorial":
        sidebar = [s for s in rows if section_kind(s) in ("edu", "skills", "lead")]
        main = [s for s in rows if s not in sidebar]
        if main and sidebar:
            table = doc.add_table(rows=1, cols=2)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.autofit = False
            for i, width in enumerate((11.2, 6.2)):
                table.columns[i].width = table.cell(0, i).width = Cm(width)
            fill(table.cell(0, 1), "F0EDEF")
            sections(table.cell(0, 0), main, accent)
            sections(table.cell(0, 1), sidebar, accent, True)
        else:
            sections(doc, rows, accent)
    elif style == "portfolio":
        for row in rows:
            band = doc.add_table(rows=1, cols=1).cell(0, 0)
            fill(band, "E4ECF6")
            line(band, row["title"], 13, color=accent, bold=True)
            for entry in row["entries"]:
                line(doc, entry["title"], 12, face="Liberation Serif", after=1)
                if entry.get("subtitle") or entry.get("date"):
                    line(doc, "   ·   ".join(filter(None, (entry.get("subtitle"), entry.get("date")))), 9, color=accent)
                for bullet in entry["bullets"]:
                    line(doc, bullet)
    else:
        sections(doc, rows, accent)
    doc.core_properties.author = master["name"]
    doc.core_properties.title = master["name"]
    doc.core_properties.comments = ""
    doc.save(output)


def convert(word, stage):
    exe = os.environ.get("SOFFICE") or shutil.which("soffice") or shutil.which("libreoffice")
    if not exe and os.name == "nt":
        exe = str(Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "LibreOffice/program/soffice.com")
    if not exe:
        raise ValueError("Install LibreOffice or set SOFFICE to its executable")
    with tempfile.TemporaryDirectory(dir=stage) as tmp:
        profile = Path(tmp).resolve() / "profile"
        result = subprocess.run([exe, "-env:UserInstallation=" + profile.as_uri(), "--headless", "--convert-to", "pdf",
                                 "--outdir", str(stage), str(word)], capture_output=True, timeout=120,
                                env=dict(os.environ, TMP=tmp, TEMP=tmp, SAL_DISABLE_OPENCL="1"))
        if result.returncode or not word.with_suffix(".pdf").is_file():
            raise ValueError("LibreOffice could not export a PDF")


def build(master_path, master, template, source, photo, out, max_pages, config=None):
    validate(master)
    if max_pages < 1:
        raise ValueError("max-pages must be positive")
    config = config or {}
    if template not in BUILTINS and template not in CATALOG and template != "placeholder" and template not in config.get("templates", {}):
        raise ValueError("Unknown layout")
    if template in CATALOG and (not source or digest(source) != CATALOG[template]["sha256"]):
        raise ValueError("Supply the matching local template original; see templates")
    if source and template in BUILTINS:
        raise ValueError("--source is only used with a native layout")
    def write(stage):
        word = stage / "resume.docx"
        if template in BUILTINS:
            original(master, template, photo, word)
        elif template in CATALOG:
            from .native_word_binding import fill_native
            fill_native(source, template, master, word, photo)
        else:
            from .template_adapters import render_external
            render_external(config, template, master, source, photo, word)
        convert(word, stage)
        pdf = word.with_suffix(".pdf")
        pages = pdf_text(pdf)
        if len(pages) > max_pages:
            raise ValueError(f"Draft uses {len(pages)} pages; adjust the text, layout or --max-pages")
        verify_text(master, "\n".join(pages))
        save(stage / "build.json", {"template": template, "pages": len(pages), "master":digest(master_path),
                                    "docx":digest(word), "pdf":digest(pdf)})
    export_pair(out, write)
