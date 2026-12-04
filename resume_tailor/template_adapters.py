"""Template providers and arbitrary editable Word placeholder templates."""
from pathlib import Path
from docx import Document
from .providers import callable_from
from .native_support import section_kind


def paragraphs(container):
    yield from container.paragraphs
    for table in container.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from paragraphs(cell)


def placeholder(master, source, photo, output):
    if not source:
        raise ValueError("A placeholder template requires --source")
    doc = Document(source)
    blocks = {}
    for section in master["sections"]:
        lines = [section["title"]]
        for entry in section["entries"]:
            lines.append(" · ".join(filter(None,(entry["title"],entry.get("subtitle"),entry.get("date")))))
            lines.extend(entry["bullets"])
        blocks.setdefault(section_kind(section), []).extend(lines)
    values = {"name":master["name"],"contact":master["contact"],
              **{kind:"\n".join(blocks.get(kind,[])) for kind in ("edu","exp","venture","project","lead","skills","other")}}
    containers = [doc]
    for section in doc.sections:
        containers.extend([section.header,section.footer])
    used = set()
    photo_found = False
    for container in containers:
        for p in paragraphs(container):
            for run in p.runs:
                for name,value in values.items():
                    token = "{{"+name+"}}"
                    if token in run.text:
                        run.text = run.text.replace(token,value)
                        used.add(name)
                if "{{photo}}" in run.text:
                    run.text = run.text.replace("{{photo}}","")
                    if photo and not photo_found:
                        from docx.shared import Cm
                        run.add_picture(str(photo),height=Cm(1.6))
                        photo_found = True
    if not {"name","contact",*blocks} <= used:
        raise ValueError("Missing placeholders: place each required token in a single Word run")
    if photo and not photo_found:
        raise ValueError("Template lacks a photo placeholder")
    doc.core_properties.author = master["name"]
    doc.save(output)


def render_external(config, template, master, source, photo, output):
    if template == "placeholder":
        placeholder(master, source, photo, output)
        return
    settings = config.get("templates", {}).get(template)
    if not settings:
        raise ValueError("Unknown layout")
    callable_from(settings["adapter"])(master, source, photo, output, settings)
    if not Path(output).is_file():
        raise ValueError("Template adapter did not produce a Word document")
