from dataclasses import dataclass

MAX_CHARS = 800
OVERLAP = 100


@dataclass
class Chunk:
    source: str
    section: str
    text: str


def _split_sections(md: str):
    lines = md.strip().splitlines()
    title = "Document"
    if lines and lines[0].startswith("# "):
        title = lines[0][2:].strip()
        lines = lines[1:]

    sections, name, current = [], "Introduction", []
    for line in lines:
        if line.startswith("## "):
            body = "\n".join(current).strip()
            if body:
                sections.append((name, body))
            name, current = line[3:].strip(), []
        else:
            current.append(line)
    body = "\n".join(current).strip()
    if body:
        sections.append((name, body))
    return title, sections


def _split_long(body: str, max_chars: int = MAX_CHARS, overlap: int = OVERLAP):
    if len(body) <= max_chars:
        return [body]
    parts, current = [], ""
    for line in body.split("\n"):
        if current and len(current) + len(line) + 1 > max_chars:
            parts.append(current)
            current = current[-overlap:] + "\n" + line
        else:
            current = (current + "\n" + line) if current else line
    if current:
        parts.append(current)
    return parts


def chunk_document(source: str, md: str):
    title, sections = _split_sections(md)
    chunks = []
    for name, body in sections:
        for part in _split_long(body):
            # Le titre du document est répété dans chaque chunk pour garder le contexte
            chunks.append(Chunk(source=source, section=name, text=f"{title} - {name}\n{part}"))
    return chunks
