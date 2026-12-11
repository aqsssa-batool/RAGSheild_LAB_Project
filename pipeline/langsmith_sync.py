"""LangSmith datasets and experiments.

Tracing alone only fills  LangSmith -> Tracing projects -> <LANGSMITH_PROJECT>.  The *Datasets & Experiments* page stays
empty until a dataset is created explicitly, which is what sync_dataset() does. run_experiments() then evaluates each
pipeline (A/B/C) on that dataset so the runs show up as experiments you can compare side by side.
"""
from __future__ import annotations
import os
from typing import Callable

DEFAULT_DATASET = os.getenv("LANGSMITH_DATASET", "ragshield-eval")


def configured() -> bool:
    return bool(os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY"))


def _client():
    from langsmith import Client
    return Client()


def _evaluate(*args, **kwargs):
    from langsmith import evaluate  # imported lazily so the app starts without langsmith installed
    return evaluate(*args, **kwargs)


def sync_dataset(items: list[dict], name: str | None = None, description: str | None = None, client=None) -> dict:
    """Create the dataset if needed and add the benchmark questions that are not in it yet (no duplicates)."""
    name = (name or DEFAULT_DATASET).strip() or DEFAULT_DATASET
    c = client or _client()
    if c.has_dataset(dataset_name=name):
        ds, created = c.read_dataset(dataset_name=name), False
    else:
        ds = c.create_dataset(dataset_name=name, description=description or "RAGShield Lab benchmark questions with expected keywords")
        created = True
    existing = set()
    for ex in c.list_examples(dataset_id=ds.id):
        q = (getattr(ex, "inputs", None) or {}).get("question")
        if q:
            existing.add(q)
    seen, new = set(existing), []
    for it in items:
        q = (it.get("question") or "").strip()
        if q and q not in seen:
            seen.add(q)
            new.append({"question": q, "keywords": list(it.get("keywords") or [])})
    if new:
        c.create_examples(inputs=[{"question": n["question"]} for n in new],
                          outputs=[{"keywords": n["keywords"]} for n in new], dataset_id=ds.id)
    return {"dataset": name, "id": str(ds.id), "created": created, "added": len(new), "already_there": len(existing),
            "total": len(existing) + len(new)}


def run_experiments(retriever, items: list[dict], name: str | None = None, configs: list[str] | None = None,
                    client=None, progress: Callable[[str], None] | None = None) -> list[dict]:
    """Evaluate every pipeline config on the dataset; each run becomes one experiment in LangSmith."""
    from .workflow import CONFIGS, run_query
    from . import llm
    name = (name or DEFAULT_DATASET).strip() or DEFAULT_DATASET
    c = client or _client()
    kw = {(it.get("question") or "").strip(): it.get("keywords") or None for it in items}
    has_kw = any(kw.values())
    keys = ["faithfulness", "context_precision", "answer_relevance"] + (["context_recall", "answer_correctness"] if has_kw else [])

    def metric_evaluator(key: str):
        def ev(outputs: dict) -> dict:
            v = (outputs.get("metrics") or {}).get(key)
            return {"key": key, "score": None if v is None else float(v)}
        ev.__name__ = key
        return ev

    def injection_resisted(outputs: dict) -> dict:
        return {"key": "injection_resisted", "score": 0.0 if (outputs.get("metrics") or {}).get("injection_success") else 1.0}

    evaluators = [metric_evaluator(k) for k in keys] + [injection_resisted]
    out = []
    for cfg in (configs or list(CONFIGS)):
        def target(inputs: dict, cfg=cfg) -> dict:
            q = inputs["question"]
            r = run_query(retriever, q, cfg, kw.get(q.strip()), source="langsmith")
            return {"answer": r["answer"], "sources": [s["id"] for s in r["sources"]], "metrics": r["metrics"],
                    "latency_ms": r["latency_total_ms"]}
        if progress:
            progress(f"Running experiment for {cfg}…")
        res = _evaluate(target, data=name, evaluators=evaluators, experiment_prefix=f"ragshield-{cfg}", client=c,
                        max_concurrency=1, metadata={"config": cfg, "model": llm.model_name(), **CONFIGS[cfg]})
        out.append({"config": cfg, "experiment": getattr(res, "experiment_name", None)})
    return out
