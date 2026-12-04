import re


def sentences(text):
    """Split prose while retaining exact substrings, decimal numbers and common abbreviations."""
    start = 0
    for m in re.finditer(r'[。！？!?]+[”’"\')）]*|[.](?:[”’"\')）]*)(?=\s|$)', text):
        if m.group().startswith(".") and re.search(
                r"(?:\b(?:e\.g|i\.e|vs|Mr|Ms|Dr|Prof|Inc|Ltd|No|Fig|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)|(?:\b[A-Z]\.)+[A-Z])$",
                text[start:m.start()], re.I):
            continue
        value = text[start:m.end()].strip()
        if value:
            yield value
        start = m.end()
    if text[start:].strip():
        yield text[start:].strip()

def sentence_locations(master):
    k = 0
    for si, section in enumerate(master["sections"], 1):
        for ei, entry in enumerate(section["entries"], 1):
            for bi, bullet in enumerate(entry.get("bullets", []), 1):
                offset = 0
                for ni, line in enumerate(sentences(bullet), 1):
                    start = bullet.index(line, offset)
                    yield ({"id": f"{si}.{ei}.{bi}.{ni}", "section": section["title"],
                            "entry": entry.get("title", ""), "quote": line}, k, start)
                    offset = start + len(line)
                k += 1

def sentence_rows(master):
    rows = [row for row, _, _ in sentence_locations(master)]
    if not rows:
        raise ValueError("岗位母稿中没有可送审的正文句子")
    return rows
