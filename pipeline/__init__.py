"""RAGShield Lab pipeline package. Importing it loads a local .env file (if present) into os.environ."""
import os
from pathlib import Path


def load_env(path: str | Path | None = None) -> dict:
    """Minimal .env loader (no extra dependency). Existing environment variables are never overridden.
    Supports KEY=value, quotes and trailing ' # comments'. Empty values are skipped."""
    p = Path(path) if path else Path(__file__).resolve().parent.parent / ".env"
    loaded: dict = {}
    if not p.is_file():
        return loaded
    for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if " #" in v and not v.startswith(("'", '"')):
            v = v.split(" #", 1)[0].strip()
        v = v.strip("'\"")
        if k and v and k not in os.environ:
            os.environ[k] = v
            loaded[k] = v
    return loaded


load_env()
