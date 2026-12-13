import re
from pathlib import Path

from mropilot.schemas import Chunk

HEADING = re.compile(r"^(\d+(\.\d+)*\.?\s+\S.*|[A-Z][A-Z0-9 ,\-/]{6,})$")


def _windows(text: str, max_chars: int, overlap: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    step = max_chars - overlap
    return [text[i : i + max_chars] for i in range(0, len(text), step)]


def chunk_text(
    doc_id: str,
    text: str,
    page: int | None = None,
    max_chars: int = 1200,
    overlap: int = 150,
    revision: str | None = None,
    superseded: bool = False,
) -> list[Chunk]:
    """Section-aware chunking: headings start new chunks, long paragraphs are windowed."""
    section = "UNSPECIFIED"
    pieces: list[tuple[str, str]] = []
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block:
            continue
        first_line = block.splitlines()[0].strip()
        if len(first_line) < 100 and HEADING.match(first_line):
            section = first_line
        for w in _windows(block, max_chars, overlap):
            pieces.append((section, w))

    chunks: list[Chunk] = []
    buf, buf_sec = "", "UNSPECIFIED"

    def flush() -> None:
        nonlocal buf
        if buf.strip():
            chunks.append(
                Chunk(
                    chunk_id=f"{doc_id}:p{page or 0}:c{len(chunks)}",
                    doc_id=doc_id,
                    section=buf_sec,
                    page=page,
                    text=buf.strip(),
                    revision=revision,
                    superseded=superseded,
                )
            )
        buf = ""

    for sec, piece in pieces:
        if buf and (sec != buf_sec or len(buf) + len(piece) + 2 > max_chars):
            flush()
        buf = f"{buf}\n\n{piece}" if buf else piece
        buf_sec = sec
    flush()
    return chunks


def pdf_to_chunks(path: Path, **meta) -> list[Chunk]:
    import fitz  # pymupdf

    out: list[Chunk] = []
    with fitz.open(path) as doc:
        for page_no, page in enumerate(doc, start=1):
            out.extend(chunk_text(path.stem, page.get_text(), page=page_no, **meta))
    return out
