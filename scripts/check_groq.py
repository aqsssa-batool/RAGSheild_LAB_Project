"""Quick Groq diagnostics: python scripts/check_groq.py
Shows which key/model the app will use, which models your key can access, and the FULL error if a chat call fails."""
import json, os, sys, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except Exception:  # minimal .env parser if python-dotenv is missing
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.split("#")[0].strip())

key = os.getenv("GROQ_API_KEY", "").strip()
model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
print(f"LLM_PROVIDER = {os.getenv('LLM_PROVIDER', 'groq')!r}")
print(f"GROQ_MODEL   = {model!r}")
print(f"GROQ_API_KEY = {'set, starts with ' + key[:4] + '...' if key else 'MISSING'}")
if not key:
    sys.exit("Put GROQ_API_KEY=gsk_... in .env first.")


def call(path, payload=None):
    req = urllib.request.Request("https://api.groq.com/openai/v1" + path,
                                 data=json.dumps(payload).encode() if payload else None,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "ragshield-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"


code, body = call("/models")
if code == 200:
    ids = sorted(m["id"] for m in body["data"])
    print(f"\nModels your key can use ({len(ids)}):"); [print("  -", i) for i in ids]
    print(f"\n{model!r} in list: {model in ids}")
else:
    print("\n/models failed:", code, body)

code, body = call("/chat/completions", {"model": model, "temperature": 0, "max_tokens": 200,
                                       "messages": [{"role": "user", "content": "Reply with the single word: ready"}]})
print("\nChat test:", code)
print(body["choices"][0]["message"] if code == 200 else body)
