"""AutoTuner sweep: try chunk sizes x k for the shielded hybrid pipeline and recommend the best setting."""
from __future__ import annotations
from data_prep.loader import build_chunks
from .retrieval import Retriever
from .workflow import run_query


def tune_sweep(docs: dict[str, str], items: list[dict], sizes=(200, 350, 500), ks=(2, 4, 6)) -> dict:
    rows = []
    for size in sizes:
        ret = Retriever(build_chunks(docs, size=size, overlap=max(20, size // 6)))
        for k in ks:
            res = [run_query(ret, it["question"], "C_hybrid_rerank_shield", it.get("keywords"), {"k": k}, "tuner") for it in items]

            def avg(key):
                v = [r["metrics"][key] for r in res if r["metrics"].get(key) is not None]
                return round(sum(v) / len(v), 3) if v else 0.0
            quality = round((avg("answer_correctness") + avg("context_precision") + avg("faithfulness")) / 3, 3)
            rows.append({"chunk_size": size, "k": k, "answer_correctness": avg("answer_correctness"),
                         "context_precision": avg("context_precision"), "faithfulness": avg("faithfulness"),
                         "quality_score": quality, "latency_ms": round(sum(r["latency_total_ms"] for r in res) / len(res), 3)})
    best = max(rows, key=lambda r: (r["quality_score"], -r["latency_ms"]))
    return {"table": rows, "best": best,
            "recommendation": f"Use chunk_size={best['chunk_size']} and k={best['k']} (quality score {best['quality_score']})."}
