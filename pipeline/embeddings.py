"""Embedding backends. Choose with EMBED_BACKEND = hashing (default, offline) | sbert."""
from __future__ import annotations
import math, os, zlib
from collections import Counter
from .text import tokenize


class HashingEmbedder:
    """Deterministic offline embedding: hashed unigrams+bigrams, sublinear TF, L2-normalised."""
    name = "hashing"

    def __init__(self, dim: int = 512):
        self.dim = dim

    def embed(self, text: str) -> list[float]:
        toks = tokenize(text)
        feats = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
        v = [0.0] * self.dim
        for f, c in Counter(feats).items():
            h = zlib.crc32(f.encode())
            v[h % self.dim] += (1.0 if (h >> 31) & 1 else -1.0) * (1 + math.log(c))
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]


class SBertEmbedder:
    """Local sentence-transformers model (pip install sentence-transformers)."""
    name = "sbert"

    def __init__(self, model: str | None = None):
        from sentence_transformers import SentenceTransformer
        self.m = SentenceTransformer(model or os.getenv("SBERT_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self.m.encode(texts, normalize_embeddings=True)]

    def embed(self, text: str) -> list[float]:
        return self.embed_many([text])[0]


def get_embedder():
    """Return the configured embedder; silently fall back to hashing if a backend is unavailable."""
    backend = os.getenv("EMBED_BACKEND", "hashing").lower()
    try:
        if backend == "sbert":
            return SBertEmbedder()
    except Exception:
        pass
    return HashingEmbedder()
