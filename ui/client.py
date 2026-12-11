"""Tiny API client so the UI can use the FastAPI backend (and stream live progress) when it is running."""
from __future__ import annotations
import json, os


def api_url() -> str:
    return os.getenv("API_URL", "").rstrip("/")


def api_alive() -> bool:
    if not api_url():
        return False
    try:
        import httpx
        return httpx.get(api_url() + "/health", timeout=1.5).status_code == 200
    except Exception:
        return False


def stream_benchmark(documents: dict[str, str], questions: list[dict]):
    """Yield SSE events from POST /benchmark/stream as dicts (progress..., result)."""
    import httpx
    with httpx.stream("POST", api_url() + "/benchmark/stream", json={"documents": documents, "questions": questions}, timeout=300) as r:
        r.raise_for_status()
        event = None
        for line in r.iter_lines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:") and event in ("progress", "result"):
                yield json.loads(line[5:].strip())
