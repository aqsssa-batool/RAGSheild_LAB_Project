"""Dense (hashing embeddings), BM25, Hybrid (RRF) and a lightweight reranker.

Everything is pure Python so the demo runs with zero downloads. If you set
EMBED_BACKEND=sbert the dense side uses real embeddings (see embeddings.py).
"""
from __future__ import annotations
import math, os
from collections import Counter
from .embeddings import HashingEmbedder, get_embedder
from .text import Chunk, tokenize


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class DenseIndex:
    def __init__(self, chunks: list[Chunk], embedder=None):
        self.chunks = chunks
        self.emb = embedder or get_embedder()
        texts = [c.text for c in chunks]
        self.vecs = self.emb.embed_many(texts) if hasattr(self.emb, "embed_many") else [self.emb.embed(t) for t in texts]

    def search(self, q: str, k: int = 5) -> list[tuple[Chunk, float]]:
        qv = self.emb.embed(q)
        scored = [(c, cosine(qv, v)) for c, v in zip(self.chunks, self.vecs)]
        return sorted(scored, key=lambda x: -x[1])[:k]


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [tokenize(c.text) for c in chunks]
        self.avg = (sum(map(len, self.docs)) / len(self.docs)) if self.docs else 1.0
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, q: str, k: int = 5) -> list[tuple[Chunk, float]]:
        qt = tokenize(q)
        out = []
        for c, d in zip(self.chunks, self.docs):
            tf, s = Counter(d), 0.0
            for t in qt:
                if t in tf:
                    s += self.idf.get(t, 0) * tf[t] * (self.k1 + 1) / (
                        tf[t] + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            out.append((c, s))
        return sorted(out, key=lambda x: -x[1])[:k]


def rrf(rankings: list[list[tuple[Chunk, float]]], k: int = 60, top: int = 10) -> list[tuple[Chunk, float]]:
    """Reciprocal Rank Fusion."""
    score: dict[str, float] = {}
    by_id: dict[str, Chunk] = {}
    for r in rankings:
        for rank, (c, s) in enumerate(r):
            if s <= 0:
                continue
            by_id[c.id] = c
            score[c.id] = score.get(c.id, 0) + 1.0 / (k + rank + 1)
    return [(by_id[i], s) for i, s in sorted(score.items(), key=lambda x: -x[1])[:top]]


_CE = None


def _cross_encoder_rerank(q, cands, k):
    """Real cross-encoder (RERANKER=cross-encoder, needs sentence-transformers)."""
    global _CE
    if _CE is None:
        from sentence_transformers import CrossEncoder
        _CE = CrossEncoder(os.getenv("CROSS_ENCODER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"))
    scores = _CE.predict([(q, c.text) for c, _ in cands])
    return sorted([(c, float(s)) for (c, _), s in zip(cands, scores)], key=lambda x: -x[1])[:k]


def rerank(q: str, cands: list[tuple[Chunk, float]], k: int = 4) -> list[tuple[Chunk, float]]:
    """Reranker. Default: lightweight cross-feature scorer (query coverage + bigram match + RRF prior).
    Set RERANKER=cross-encoder to use a real cross-encoder model instead."""
    if os.getenv("RERANKER", "feature").lower() == "cross-encoder" and cands:
        try:
            return _cross_encoder_rerank(q, cands, k)
        except Exception:
            pass  # fall back to the feature reranker
    qt = tokenize(q)
    qset = set(qt)
    qbi = set(zip(qt, qt[1:]))
    out = []
    for c, prior in cands:
        ct = tokenize(c.text)
        cset = set(ct)
        cov = len(qset & cset) / (len(qset) or 1)
        bi = len(qbi & set(zip(ct, ct[1:]))) / (len(qbi) or 1)
        out.append((c, 0.6 * cov + 0.3 * bi + 0.1 * min(1.0, prior * 30)))
    return sorted(out, key=lambda x: -x[1])[:k]


class Retriever:
    def __init__(self, chunks: list[Chunk], embedder=None):
        self.chunks = chunks
        self.dense = DenseIndex(chunks, embedder)
        self.bm25 = BM25Index(chunks)

    def retrieve(self, q: str, mode: str = "dense", k: int = 4) -> list[tuple[Chunk, float]]:
        """Retrieve a wider candidate pool, then select relevant chunks.

        A small top-k can miss facts when the embedding model is lightweight or
        the question uses different wording from the PDF. Hybrid mode combines
        semantic and lexical rankings; dense mode also gets a larger candidate
        pool and a relevance rerank before returning final contexts.
        """
        candidate_k = max(12, k * 4)
        if mode == "dense":
            candidates = self.dense.search(q, candidate_k)
            return rerank(q, candidates, k)
        fused = rrf([
            self.dense.search(q, candidate_k),
            self.bm25.search(q, candidate_k),
        ], top=max(20, k * 5))
        return rerank(q, fused, k)
