"""Small local vector database for the approved maintenance knowledge base.

The store is intentionally local and dependency-free: SQLite stores each passage
and a deterministic hashed text vector, while cosine similarity performs the
retrieval. It is a real persistent vector index without sending source text to
an embedding provider or requiring a separate database service.
"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from math import sqrt

from genai.kb import Guidance, KNOWLEDGE_BASE

DIMENSIONS = 256
TOKEN_RE = re.compile(r"[a-z0-9]+")
DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "rag" / "solar_knowledge.sqlite3"


def _vector(text: str) -> tuple[float, ...]:
    values = [0.0] * DIMENSIONS
    for token in TOKEN_RE.findall(text.lower()):
        digest = sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:4], "big") % DIMENSIONS
        values[index] += -1.0 if digest[4] & 1 else 1.0
    length = sqrt(sum(value * value for value in values))
    return tuple(value / length for value in values) if length else tuple(values)


def _cosine(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    return sum(a * b for a, b in zip(left, right))


class VectorKnowledgeBase:
    def __init__(self, path: Path = DEFAULT_PATH, passages: tuple[Guidance, ...] = KNOWLEDGE_BASE):
        self.path = Path(path)
        self.passages = passages
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        try:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS passages (id TEXT PRIMARY KEY, title TEXT NOT NULL, text TEXT NOT NULL, source_url TEXT NOT NULL, tags TEXT NOT NULL, vector TEXT NOT NULL)"
            )
            for passage in passages:
                vector = _vector(f"{passage.title} {passage.text} {' '.join(sorted(passage.tags))}")
                connection.execute(
                    "INSERT OR REPLACE INTO passages (id, title, text, source_url, tags, vector) VALUES (?, ?, ?, ?, ?, ?)",
                    (passage.id, passage.title, passage.text, passage.source_url, " ".join(sorted(passage.tags)), json.dumps(vector)),
                )
            connection.commit()
        finally:
            connection.close()

    def search(self, query: str, *, limit: int = 3) -> tuple[Guidance, ...]:
        query_vector = _vector(query)
        scored: list[tuple[float, Guidance]] = []
        connection = sqlite3.connect(self.path)
        try:
            rows = connection.execute("SELECT id, title, text, source_url, tags, vector FROM passages").fetchall()
        finally:
            connection.close()
        for identifier, title, text, source_url, tags, encoded_vector in rows:
            score = _cosine(query_vector, tuple(json.loads(encoded_vector)))
            scored.append((score, Guidance(identifier, title, text, source_url, frozenset(tags.split()))))
        scored.sort(key=lambda item: (-item[0], item[1].id))
        return tuple(item[1] for item in scored[:limit])

