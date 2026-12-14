import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

from mropilot.schemas import Chunk, Evidence


def _tok(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


class BM25Index:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self._bm25 = BM25Okapi([_tok(c.text) for c in chunks]) if chunks else None

    def search(self, query: str, k: int = 5, include_superseded: bool = False) -> list[Evidence]:
        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(_tok(query))
        ranked = sorted(zip(self.chunks, scores), key=lambda p: p[1], reverse=True)
        out: list[Evidence] = []
        for chunk, score in ranked:
            if score <= 0:
                break
            if chunk.superseded and not include_superseded:
                continue
            out.append(Evidence(chunk=chunk, score=float(score)))
            if len(out) == k:
                break
        return out

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps([c.model_dump() for c in self.chunks]))

    @classmethod
    def load(cls, path: Path) -> "BM25Index":
        if not path.exists():
            return cls([])  # empty index -> every query abstains, which is the safe default
        return cls([Chunk(**c) for c in json.loads(path.read_text())])
