"""Claim-level judge (heuristic, offline). Metrics mirror RAGAS-style definitions."""
from __future__ import annotations
from .text import tokenize, split_sentences


def _support(claim: str, ctx_sents: list[str]) -> float:
    ct = set(tokenize(claim))
    if not ct:
        return 1.0
    return max((len(ct & set(tokenize(s))) / len(ct) for s in ctx_sents), default=0.0)


def judge(question: str, answer: str, contexts: list[str], keywords: list[str] | None = None) -> dict:
    ctx_sents = [s for c in contexts for s in split_sentences(c)]
    claims = [c for c in split_sentences(answer)]
    refusal = "could not find" in answer.lower()
    sup = [_support(c, ctx_sents) >= 0.6 for c in claims] or [True]
    faith = 1.0 if refusal else sum(sup) / len(sup)
    q = set(tokenize(question))
    rel_chunks = [len(q & set(tokenize(c))) / (len(q) or 1) >= 0.3 for c in contexts]
    precision = sum(rel_chunks) / len(contexts) if contexts else 0.0
    a_rel = 0.0 if refusal else len(q & set(tokenize(answer))) / (len(q) or 1)
    recall = None
    if keywords:
        blob = " ".join(contexts).lower()
        recall = sum(k.lower() in blob for k in keywords) / len(keywords)
    correct = None
    if keywords:
        correct = sum(k.lower() in answer.lower() for k in keywords) / len(keywords)
    return {"faithfulness": round(faith, 3), "hallucination_rate": round(1 - faith, 3),
            "context_precision": round(precision, 3), "answer_relevance": round(min(1.0, a_rel * 1.5), 3),
            "context_recall": None if recall is None else round(recall, 3),
            "answer_correctness": None if correct is None else round(correct, 3),
            "unsupported_claims": [c for c, s in zip(claims, sup) if not s]}
