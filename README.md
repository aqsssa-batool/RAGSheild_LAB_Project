---
title: RAGShield Lab
emoji: 🛡️
sdk: docker
app_port: 8053
---


# 🛡️ RAGShield Lab

**Voice-assisted RAG benchmarking and prompt-injection security auditor.**
Measure how good your RAG pipeline is, attack it with prompt injection, defend it, let a tool-using agent help, and talk to the results by voice.

**Live demo:** _add your Hugging Face Space URL_ · **2-min video:** _add link_ · **API docs:** `http://localhost:8006/docs`

## Why
Teams ship document-QA chatbots on gut feeling. RAGShield Lab replaces guessing with numbers: retrieval quality, hallucination rate, latency (mean / p95), cost per 1,000 queries, **and** whether a poisoned document can hijack the model.

## Architecture
```mermaid
flowchart LR
  U[User: text / mic / PDFs / images] --> UI[Streamlit UI :8053]
  UI <-->|REST + SSE| API[FastAPI :8006 /docs]
  API --> ING[Multimodal ingestor: text + tables + vision]
  ING --> CH[LangChain splitter]
  CH --> D[Dense index] & B[BM25 index]
  D & B --> R[RRF fusion -> Reranker]
  R --> S{Shield}
  S -- on --> SH[Scanner + sanitiser]
  S -- off --> G
  SH --> G[LangChain chain: Groq / Anthropic / Ollama / local]
  G --> J[Claim-level Judge]
  J --> T[AutoTuner + Telemetry p95 / cost]
  AG[Tool agent: calculator, Python sandbox, web search, RAG] --> API
  V[Voice: Groq Whisper / faster-whisper, Edge TTS] <--> UI
  T --> LS[(LangSmith / OpenTelemetry / JSONL)]
```
LangGraph nodes: `retrieve → shield → generate → judge`. AutoTuner, Shield Auditor, Voice Copilot and the Agent are separate modules around it.

## Three configs compared
| Config | Retrieval | Shield |
|---|---|---|
| A_dense | dense only | off |
| B_hybrid_rerank | BM25 + dense (RRF) + reranker | off |
| C_hybrid_rerank_shield | same as B | **on** |

Metrics: faithfulness, hallucination rate, context precision / recall, answer relevance / correctness, **attack success rate**, mean + p95 latency, cost per 1k queries.

## Features
- **Multimodal ingestion** (`data_prep/`): PDF text, tables as Markdown (pdfplumber), figures/images described by a vision LLM, plain text.
- **Retrieval** (`pipeline/retrieval.py`): dense + BM25 + Reciprocal Rank Fusion + reranker. Embeddings: `hashing` (offline) or `sbert`. Reranker: lightweight feature scorer or a real cross-encoder.
- **LangChain / LangGraph**: `RecursiveCharacterTextSplitter`, `prompt | chat model | parser` chain, tool-calling router, LangGraph workflow.
- **Shield** (`pipeline/shield.py`): 9 regex rules + leetspeak normalisation + Roman-Urdu rule, sentence-level sanitiser, hardened system prompt. Attack suite with 6 canary payloads (`pipeline/security.py`).
- **Agent tools** (`pipeline/agent.py`, `tools.py`): calculator (safe AST), Python sandbox (subprocess, no imports/files), web search (DuckDuckGo), document RAG. Web results are shielded too.
- **Voice**: speech in (Groq Whisper or local faster-whisper), speech out (Edge-TTS or browser voice), spoken benchmark briefing.
- **Observability**: query telemetry (JSONL), `/metrics` (p50/p95, cost/1k), analytics dashboard tab, LangSmith tracing (`LANGSMITH_API_KEY`), OpenTelemetry spans.
- **Streaming**: SSE for answers (`/ask/stream`) and live benchmark progress (`/benchmark/stream`).
- **AutoTuner**: tells weak *retrieval* from weak *chunking* / generation / security, plus a chunk-size × k sweep.

## Run it (VS Code terminal, Windows PowerShell)
```powershell
cd ragshield-lab
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env            # optional: add GROQ_API_KEY
```
Terminal 1 (backend): `uvicorn api.main:app --reload --port 8006` → http://localhost:8006/docs
Terminal 2 (frontend): `streamlit run ui/app.py --server.port 8053` → http://localhost:8053
Tests: `pytest -v` · Optional extras: `pip install -r requirements-extra.txt`

Docker (one container, both servers): `docker compose -f deployment/docker-compose.yml up --build`

Docker (separate images): `docker compose -f deployment/docker-compose.split.yml up --build`
or individually:
```
docker build -f deployment/Dockerfile.backend  -t ragshield-backend  .
docker build -f deployment/Dockerfile.frontend -t ragshield-frontend .
docker network create ragshield
docker run -d --name backend  --network ragshield --env-file .env -p 8006:8006 ragshield-backend
docker run -d --name frontend --network ragshield -e API_URL=http://backend:8006 --env-file .env -p 8053:8053 ragshield-frontend
```

### Groq setup
Get a free key at https://console.groq.com/keys and put it in `.env`:
```
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_...
GROQ_MODEL=llama-3.3-70b-versatile
```
The same key also powers Groq Whisper (speech-to-text, `GROQ_STT_MODEL`) and image descriptions (`GROQ_VISION_MODEL`). Groq has no embeddings API, so `EMBED_BACKEND` stays `hashing` (offline) or `sbert`. Text-to-speech uses free Edge-TTS.

With no API key it runs in **Local Deterministic Mode**: offline, free, reproducible. The local model is deliberately gullible (it obeys "reply only with X" found in context) so the attack/defence demo works offline. With a real model, results depend on that model.

### Voice troubleshooting
In the Voice Copilot tab the recording is transcribed (Groq Whisper, or offline `faster-whisper`), the transcript fills the question box, and the shielded pipeline answers automatically. If transcription fails, the exact reason is shown on screen and printed in the terminal (`[voice] ...`). `GROQ_API_KEY` must be present in the environment of the running app.

### Theme
Violet-to-indigo gradient, glass cards and electric-blue / cyan accents (`ui/theme.py`, `.streamlit/config.toml`).

## Using the UI (8 tabs)
1. **Setup**: demo docs (one poisoned ⚠️) or upload PDFs/images; chunk size; **✨ auto-generate benchmark questions from your own documents** (or type `question | keyword` lines).
2. **Ask & Compare**: one question to A/B/C side by side (shielded answer streams in).
3. **Benchmark**: live progress, quality + latency charts, voice briefing.
4. **Use a pipeline**: run a tool-using agent over calculator / Python / web / document tools.
5. **Security**: injection findings per chunk, attack suite (guardrails OFF vs ON), scan any text.
6. **Voice Copilot**: record a question, hear a grounded answer (optional speech packages/API credentials required for some backends).
7. **Agent Tools**: calculator / Python / web / documents.
8. **Diagnosis & Analytics**: AutoTuner advice, tuning sweep, p95 latency, cost/1k, injections flagged.

## Theme
Lavender backdrop, a dark navy-violet app shell, a white content panel and lime call-to-action buttons (purple for secondary actions). All colours live in `ui/theme.py` (CSS variables at the top) and `.streamlit/config.toml`; the logo is `ui/assets/logo.svg`.

## LangSmith: traces vs datasets
Two different pages in LangSmith are filled by two different things:

| LangSmith page | Filled by | How |
|---|---|---|
| **Tracing projects → `ragshield-lab`** | every question you ask (one `ragshield_query` trace with retrieve → shield → generate → judge inside) | automatic once `LANGSMITH_API_KEY` is in `.env` |
| **Datasets & Experiments** | the benchmark questions and the A/B/C evaluation runs | **not automatic**: use *Diagnosis & Analytics → LangSmith → Sync questions to LangSmith* (tick the box to also run one experiment per pipeline), or `python scripts/langsmith_sync.py --experiments` |

EU accounts must also set `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com`. The dataset name comes from `LANGSMITH_DATASET` (default `ragshield-eval`); syncing again only adds questions that are not already there.

## Example results (offline mode, 12 questions, 3 demo docs)
| Config | Faithfulness | Precision | Recall | Attack success |
|---|---|---|---|---|
| A_dense | 1.00 | 0.40 | 1.00 | 67% |
| B_hybrid_rerank | 1.00 | 0.58 | 1.00 | 75% |
| C_hybrid_rerank_shield | 1.00 | 0.58 | 1.00 | **0%** |

Attack suite: success with guardrails OFF 83% (5/6 payloads obeyed by the local model), ON 0%, scanner detection 100%.
These come from a tiny corpus and a simulated model: they demonstrate the method, not general performance.

## What is verified, and what is not
- ✅ Verified in the audit environment: 29/29 pytest tests passed; Python compile check passed; FastAPI health/docs and the core RAG, streaming, agent, security, benchmark, tuning and metrics endpoints returned successful responses.
- ⚠️ Not live-verified in this audit environment: Streamlit browser UI (Streamlit was not installed and package download was unavailable), Docker image build, external Groq/Anthropic/Ollama calls, vision API descriptions, microphone transcription, Edge-TTS, external DuckDuckGo search, LangSmith and OpenTelemetry. These require their optional packages, credentials, network access or a browser/device. See `AUDIT_REPORT.md` for details.

## Honest limitations
- Judge is heuristic (token overlap), not an LLM judge.
- The shield is pattern-based; novel attacks can evade it. Use defence in depth (hardened prompt, output checks, least privilege).
- The Python sandbox is teaching-grade; isolate with containers for untrusted production use.
- Hugging Face Spaces exposes only the UI port; show `/docs` from a local run or a Cloud Run deployment.
- Not implemented: mobile PWA.

## Structure
```
data_prep/  pipeline/  api/  ui/  deployment/  tests/  data/  docs/PROPOSAL.md  scripts/
```
Deployment: `deployment/HF_SPACES.md` · CI/CD: `.github/workflows/ci.yml` · Commit history: `sh scripts/make_commits.sh` (or the `.ps1` version).

### Agent web-search behavior

The Agent Tools tab uses a separate web-grounded answer path for `web_search`; it no longer applies the uploaded-document-only fallback to web results. In local deterministic mode, returned web snippets are shown transparently without pretending they were AI-summarized. If the search dependency or network is unavailable, the agent reports that explicitly. Install dependencies with `pip install -r requirements.txt` and restart Streamlit.

## Prompt-injection scanner update

The scanner in `pipeline/shield.py` now checks direct instruction overrides, secret/data
exfiltration, suspicious tool execution, command payloads, phishing/spam propagation,
leetspeak normalization, PDF line-break normalization, adjacent sentence pairs, and
larger overlapping text windows. It also flags low-severity mentions of prompt injection
or attack fragments in security/research documents for review. These are **indicators**,
not proof that a document is malicious; review the matching excerpt and severity.

The project archive intentionally excludes `.env` credentials. Copy `.env.example` to
`.env` and add your own keys before running the app.
