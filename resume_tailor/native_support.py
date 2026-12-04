"""Local Word source loading, field classification and text checks."""
from collections import Counter
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from hashlib import sha256
import re
import unicodedata
from docx import Document

def source_identifier(path):
    return "urn:sha256:" + sha256(Path(path).read_bytes()).hexdigest()


def open_source(path):
    path = Path(path).resolve(strict=True)
    if path.suffix.lower() == ".docx":
        document = Document(path)
    elif path.suffix.lower() == ".dotx":
        converted = BytesIO()
        with ZipFile(path) as source, ZipFile(converted, "w", ZIP_DEFLATED) as target:
            for name in source.namelist():
                data = source.read(name)
                if name == "[Content_Types].xml":
                    data = data.replace(b"wordprocessingml.template.main+xml",
                                        b"wordprocessingml.document.main+xml")
                target.writestr(name, data)
        converted.seek(0)
        document = Document(converted)
    else:
        raise ValueError("需要提供方的 DOCX 或 DOTX 原件")
    document.core_properties.identifier = source_identifier(path)
    return document


def tokens(s):
    s=unicodedata.normalize("NFKC",s).casefold()
    s=re.sub(r"([\u3400-\u9fff])",r" \1 ",s)
    return Counter(re.findall(r'\w+|[%+−]',s))


def master_tokens(master):
    """Read just the text intended for display in the standard content master."""
    parts = [master["name"], master["contact"]]
    for section in master["sections"]:
        parts.append(section["title"])
        for entry in section["entries"]:
            parts.extend(entry.get(key, "") for key in ("date", "title", "subtitle"))
            parts.extend(entry["bullets"])
    return tokens(" ".join(parts))

KINDS = {
    "venture": r"创业|entrepreneur|venture|founder",
    "lead": r"校园|社团|领导力|志愿|课外|campus|leadership|volunteer|extracurricular|activit",
    "edu": r"教育|学历|学业|education|academic background|qualification",
    "project": r"项目|课题|作品|商业化|project|portfolio|selected research|research work",
    "exp": r"实习|工作|任职|实践|experience|employment|internship",
    "skills": r"技能|优势|性格|语言|工具|证书|专长|skills|strength|competenc|language|certificat",
}

def section_kind(section):
    explicit = section.get("kind")
    if explicit in KINDS or explicit == "other":
        return explicit
    title = section["title"].strip().casefold()
    return next((kind for kind, pattern in KINDS.items() if re.search(pattern, title)), "other")
