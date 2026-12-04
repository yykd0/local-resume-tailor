"""Common input and evidence formats."""
import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path
from pypdf import PdfReader


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def normalized(value):
    text = unicodedata.normalize("NFKC", value).casefold()
    return "".join(char for char in text if not char.isspace() and char not in "\u00ad\u200b")


def validate(master):
    if not isinstance(master, dict):
        raise ValueError("The master must be a JSON object")
    for key in ("name", "contact"):
        if not isinstance(master.get(key), str) or not master[key].strip():
            raise ValueError(f"Missing {key}")
    if not isinstance(master.get("sections"), list) or not master["sections"]:
        raise ValueError("Supply at least one section")
    for section in master["sections"]:
        if not isinstance(section, dict) or not isinstance(section.get("title"), str) or not section["title"].strip():
            raise ValueError("A section needs a title")
        if not isinstance(section.get("entries"), list) or not section["entries"]:
            raise ValueError("A section needs entries")
        for entry in section["entries"]:
            if not isinstance(entry, dict) or not isinstance(entry.get("title"), str):
                raise ValueError("An entry needs a title field")
            if any(not isinstance(entry.get(k, ""), str) for k in ("subtitle", "date")):
                raise ValueError("Entry metadata must be text")
            if not isinstance(entry.get("bullets"), list) or not all(isinstance(b, str) and b.strip() for b in entry["bullets"]):
                raise ValueError("Entry bullets must be a list of nonempty strings")
    return master


def pdf_text(path):
    reader = PdfReader(path)
    pages = [page.extract_text() or "" for page in reader.pages]
    if not pages or any(not page.strip() for page in pages):
        raise ValueError("Every page needs a readable text layer")
    return pages


def printable(master):
    yield master["name"]
    yield master["contact"]
    for section in master["sections"]:
        yield section["title"]
        for entry in section["entries"]:
            for key in ("title", "subtitle", "date"):
                if entry.get(key):
                    yield entry[key]
            yield from entry["bullets"]


def verify_text(master, text):
    available = normalized(text)
    for field in printable(master):
        # Native templates can assign contact components to different page regions.
        pieces = re.split(r"\s+[|·/]\s+", field) if field == master["contact"] else [field]
        if any(normalized(piece) not in available for piece in pieces if piece.strip()):
            raise ValueError("A source field could not be recovered from the output: " + field[:60])


def export_pair(folder, writer):
    """Publish a completed artifact directory together and refuse to overwrite a job."""
    import tempfile
    folder = Path(folder).resolve()
    if folder.exists():
        raise ValueError("Use a new output directory")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp) / "result"
        stage.mkdir()
        writer(stage)
        if folder.exists():
            raise ValueError("Output directory already exists")
        os.rename(stage, folder)
