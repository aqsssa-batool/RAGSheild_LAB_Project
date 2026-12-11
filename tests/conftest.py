import os, sys
from pathlib import Path
os.environ.setdefault("TELEMETRY_FILE", "")      # keep tests from writing log files
os.environ.setdefault("CHUNKER", "builtin")      # deterministic chunking regardless of installed extras
for k in ("GROQ_API_KEY", "ANTHROPIC_API_KEY"):
    os.environ.pop(k, None)                      # tests always run in offline local mode
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
