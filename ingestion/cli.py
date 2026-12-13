"""Usage: python -m mropilot.ingestion.cli data/raw data/processed/index.json

Optional data/raw/metadata.json:
{"doc-id": {"revision": "B", "superseded": true}}
"""
import json
import sys
from pathlib import Path

from mropilot.ingestion.chunker import chunk_text, pdf_to_chunks
from mropilot.retrieval.bm25 import BM25Index


def main() -> None:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    meta_path = src / "metadata.json"
    metadata = json.loads(meta_path.read_text()) if meta_path.exists() else {}

    chunks = []
    for p in sorted(src.rglob("*")):
        meta = metadata.get(p.stem, {})
        if p.suffix.lower() == ".pdf":
            chunks += pdf_to_chunks(p, **meta)
        elif p.suffix.lower() in {".txt", ".md"}:
            chunks += chunk_text(p.stem, p.read_text(errors="ignore"), **meta)

    BM25Index(chunks).save(out)
    print(f"Indexed {len(chunks)} chunks -> {out}")


if __name__ == "__main__":
    main()
