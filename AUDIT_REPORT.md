# RAGShield Lab — verification report

## Automated checks

- `python -m compileall -q .` — passed.
- `pytest -q` — **29 passed**.
- FastAPI `GET /health` and `GET /` — HTTP 200.
- Smoke-tested: `/configs`, `/documents/reset`, `/ask`, `/ask/stream`, `/agent` (calculator), `/scan`, `/security/corpus`, `/security/attack-suite`, `/benchmark`, `/benchmark/stream`, `/tune`, `/metrics`, and `/metrics/events` — successful responses.

## Environment-dependent checks not completed

- Streamlit UI could not be launched in the audit container because Streamlit was not installed. Installing it was not possible because this environment had no package-index network access. `streamlit>=1.40` is present in `requirements.txt`; install the requirements in the user's local virtual environment before running the UI.
- Live Groq generation was not tested because `GROQ_API_KEY` is empty in the included `.env`. The app correctly reports `local-deterministic` and uses its offline fallback. Add a valid key locally to test real model responses. Never commit a real key to GitHub.
- Voice, vision, external web search, Docker, and hosted deployment require optional packages, credentials, device/browser access, or external services and were not represented as passed.

## Important behavior

The included demo corpus is `data/docs/`. Questions about facts that are only in a separately uploaded PDF must be tested after uploading and indexing that PDF in the Setup tab. The local deterministic model is a lightweight offline demo, not a substitute for a live LLM; for more flexible natural-language answers, configure a valid provider key.
