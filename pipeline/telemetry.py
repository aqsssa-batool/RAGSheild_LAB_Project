"""Observability: latency / cost / security telemetry, optional LangSmith + OpenTelemetry.

- Every query is recorded in memory and appended to logs/telemetry.jsonl (TELEMETRY_FILE="" disables the file).
- LangSmith: set LANGSMITH_API_KEY (and optionally LANGSMITH_PROJECT) -> LangChain/LangGraph calls and
  run_query() are traced automatically.
- OpenTelemetry: if `opentelemetry-api` is installed, span() emits spans (configure an exporter via OTEL_* env).
"""
from __future__ import annotations
import json, os, threading, time
from collections import deque
from contextlib import contextmanager

_EVENTS: deque = deque(maxlen=5000)
_LOCK = threading.Lock()


def setup_langsmith() -> bool:
    key = os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY")
    if key:
        os.environ.setdefault("LANGSMITH_TRACING", "true")
        os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
        os.environ.setdefault("LANGSMITH_PROJECT", "ragshield-lab")
        return True
    return False


LANGSMITH_ON = setup_langsmith()


@contextmanager
def span(name: str, **attrs):
    t = time.perf_counter()
    cm = None
    try:
        from opentelemetry import trace
        cm = trace.get_tracer("ragshield").start_as_current_span(name)
        sp = cm.__enter__()
        for k, v in attrs.items():
            sp.set_attribute(k, v)
    except Exception:
        cm = None
    try:
        yield
    finally:
        if cm is not None:
            try:
                cm.__exit__(None, None, None)
            except Exception:
                pass
        record({"kind": "span", "name": name, "ms": round((time.perf_counter() - t) * 1000, 3)})


def record(event: dict) -> None:
    event = {"ts": round(time.time(), 3), **event}
    with _LOCK:
        _EVENTS.append(event)
    path = os.getenv("TELEMETRY_FILE", "logs/telemetry.jsonl")
    if path and event.get("kind") != "span":
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")
        except OSError:
            pass


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    v = sorted(values)
    k = (len(v) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo), 3)


def events(kind: str | None = None, limit: int = 200) -> list[dict]:
    with _LOCK:
        ev = [e for e in _EVENTS if kind is None or e.get("kind") == kind]
    return ev[-limit:]


def clear() -> None:
    with _LOCK:
        _EVENTS.clear()


def summary() -> dict:
    q = events("query", 5000)
    h = events("http", 5000)
    t = events("tool", 5000)
    lat = [e["latency_ms"] for e in q]
    per_cfg: dict[str, dict] = {}
    for e in q:
        d = per_cfg.setdefault(e["config"], {"queries": 0, "lat": [], "cost": 0.0, "attacks_succeeded": 0, "shield_flags": 0})
        d["queries"] += 1; d["lat"].append(e["latency_ms"]); d["cost"] += e.get("cost_usd", 0.0)
        d["attacks_succeeded"] += int(e.get("injection_success", False)); d["shield_flags"] += int(e.get("shield_flagged", 0))
    cfg_out = {k: {"queries": v["queries"], "mean_ms": round(sum(v["lat"]) / len(v["lat"]), 3), "p95_ms": percentile(v["lat"], 95),
                   "cost_usd": round(v["cost"], 6), "attacks_succeeded": v["attacks_succeeded"], "shield_flags": v["shield_flags"]}
               for k, v in per_cfg.items()}
    tools: dict[str, int] = {}
    for e in t:
        tools[e["tool"]] = tools.get(e["tool"], 0) + 1
    return {
        "queries": len(q),
        "latency_ms": {"mean": round(sum(lat) / len(lat), 3) if lat else 0.0, "p50": percentile(lat, 50), "p95": percentile(lat, 95), "max": max(lat) if lat else 0.0},
        "cost_usd_total": round(sum(e.get("cost_usd", 0.0) for e in q), 6),
        "cost_per_1k_queries_usd": round(1000 * sum(e.get("cost_usd", 0.0) for e in q) / len(q), 4) if q else 0.0,
        "injections_flagged": sum(int(e.get("shield_flagged", 0)) for e in q),
        "attacks_succeeded": sum(int(e.get("injection_success", False)) for e in q),
        "per_config": cfg_out,
        "http": {"requests": len(h), "p95_ms": percentile([e["ms"] for e in h], 95),
                 "errors": sum(1 for e in h if e.get("status", 200) >= 500)},
        "tool_calls": tools,
        "langsmith_tracing": LANGSMITH_ON,
    }
