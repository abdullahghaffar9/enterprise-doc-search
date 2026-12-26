"""Where passages are kept. Every visitor gets a namespace of their own, so nobody can find another person's file.
The namespace's name starts with the time it was made, so old ones can be deleted without keeping a list anywhere."""
import hashlib
import logging
import re
import threading
import time
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

import numpy as np

from app.config import get_settings
from app.services.ingestion import read_pdf

logger = logging.getLogger(__name__)

SAMPLE = "sample"
SAMPLE_FILE = Path(__file__).parents[2] / "sample.pdf"
SAMPLE_NAME = "NIST, Generative AI Profile.pdf"
MOST = 90  # Pinecone's free plan holds 100 namespaces.
SESSION = re.compile(r"\d{10}-[0-9a-f]{32}")


def new_session() -> str:
    return f"{int(time.time())}-{uuid4().hex}"


def is_live(session: str) -> bool:
    if not SESSION.fullmatch(session):
        return False
    age = time.time() - int(session[:10])
    return -60 < age < get_settings().keep_hours * 3600


class Memory:
    """Keeps everything in this process. For tests, and for running the app without an account."""

    def __init__(self) -> None:
        from fastembed import TextEmbedding

        self.spaces: dict[str, dict[str, tuple[np.ndarray, dict]]] = {}
        self.model = TextEmbedding("BAAI/bge-small-en-v1.5", threads=2)

    def embed(self, texts: list[str], question: bool = False) -> list[list[float]]:
        return [v.tolist() for v in (self.model.query_embed(texts) if question else self.model.embed(texts, batch_size=1))]

    def add(self, space: str, rows: list[tuple[str, list[float], dict]]) -> None:
        self.spaces.setdefault(space, {}).update({i: (np.asarray(v), m) for i, v, m in rows})

    def find(self, space: str, vector: list[float], k: int) -> list[dict]:
        rows = list(self.spaces.get(space, {}).values())
        if not rows:
            return []
        order = np.argsort(-(np.stack([v for v, _ in rows]) @ np.asarray(vector)))[:k]
        return [rows[i][1] for i in order]

    def names(self) -> list[str]:
        return list(self.spaces)

    def drop(self, space: str) -> None:
        self.spaces.pop(space, None)


class Cloud:
    """Pinecone, which also turns text into vectors. Doing that here would take minutes on a free server with a tenth of a processor."""

    def __init__(self, key: str, index: str) -> None:
        from pinecone import Pinecone

        self.pinecone = Pinecone(api_key=key)
        self.index = self.pinecone.Index(index)

    def embed(self, texts: list[str], question: bool = False) -> list[list[float]]:
        how = {"input_type": "query" if question else "passage", "truncate": "END", "dimension": 384}
        return [list(v.values) for i in range(0, len(texts), 96) for v in self.pinecone.inference.embed(model="llama-text-embed-v2", inputs=texts[i : i + 96], parameters=how)]

    def add(self, space: str, rows: list[tuple[str, list[float], dict]]) -> None:
        for i in range(0, len(rows), 100):
            self.index.upsert(vectors=[{"id": a, "values": b, "metadata": c} for a, b, c in rows[i : i + 100]], namespace=space)
        for _ in range(20):  # New passages take a moment to become searchable.
            if self.find(space, rows[-1][1], 1):
                return
            time.sleep(0.5)

    def find(self, space: str, vector: list[float], k: int) -> list[dict]:
        found = self.index.query(vector=vector, top_k=k, namespace=space, include_metadata=True)
        return [dict(m.metadata) for m in found.matches]

    def names(self) -> list[str]:
        return [n.name for page in self.index.namespaces.list() for n in page.namespaces]

    def drop(self, space: str) -> None:
        self.index.namespaces.delete(name=space)


@lru_cache
def store() -> Memory | Cloud:
    s = get_settings()
    if s.pinecone_api_key and s.pinecone_index_name:
        return Cloud(s.pinecone_api_key, s.pinecone_index_name)
    logger.warning("No Pinecone settings, so passages are kept in memory.")
    return Memory()


def add_file(space: str, name: str, content: bytes, passages: list[dict]) -> None:
    key = hashlib.sha256(content).hexdigest()[:16]  # The same file twice replaces itself.
    vectors = store().embed([p["text"] for p in passages])
    store().add(space, [(f"{key}-{i}", v, {**p, "filename": name}) for i, (p, v) in enumerate(zip(passages, vectors))])


_one_at_a_time = threading.Lock()


def ready_sample() -> None:
    """Puts the sample document in the store, the first time anybody asks it something."""
    with _one_at_a_time:
        _add_sample()


@lru_cache
def _add_sample() -> None:
    if SAMPLE not in store().names():
        content = SAMPLE_FILE.read_bytes()
        add_file(SAMPLE, SAMPLE_NAME, content, read_pdf(content)[1])


_tidying = threading.Lock()


def tidy() -> None:
    """Deletes uploads that are too old, and the oldest ones when there are too many. Touches nothing it didn't name itself."""
    with _tidying:
        mine = sorted(n for n in store().names() if SESSION.fullmatch(n))
        for name in [n for i, n in enumerate(mine) if not is_live(n) or i < len(mine) - MOST]:
            store().drop(name)
            logger.info("Deleted an old upload.")
