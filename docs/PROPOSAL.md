**Voice-Assisted RAG Benchmarking and Prompt-Injection Security
Auditor** \| End-to-End Generative-AI BootCamp Capstone

## **1. Problem Statement and Target Users**

Teams ship Retrieval-Augmented Generation (RAG) chatbots with two blind
spots. Quality is guesswork: chunk size, search method and reranker are
chosen by intuition, and faithfulness, hallucination, latency and cost
are rarely measured. Security is untested: documents can carry hidden
instructions (indirect prompt injection) that the model may obey.
RAGShield Lab measures both and explains the results by voice.

**Target users:** AI/ML engineers and students building RAG apps,
startup teams validating a document-QA product before launch, and
reviewers who need a quick defensive audit of an LLM pipeline.

## **2. Generative-AI Approach**

|                           |                                                                                                                                                                           |
|---------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Component**             | **What it does (models / tools)**                                                                                                                                         |
| **Multimodal ingestor**   | PDF text, tables as Markdown (pdfplumber), figures and images described by a vision LLM (Llama 4 Scout on Groq); chunked with LangChain's text splitter.                            |
| **Retriever (3 configs)** | A: dense embeddings. B: BM25 + dense merged by Reciprocal Rank Fusion, then reranked. C: B plus the shield. Embeddings: offline hashing or sentence-transformers. |
| **LangGraph workflow**    | retrieve, shield, generate, judge. LangChain chain (prompt \| chat model \| parser) with Groq, Anthropic or Ollama, plus an offline deterministic model.                |
| **Judge**                 | Claim-by-claim check: faithfulness, hallucination rate, context precision/recall, answer relevance/correctness.                                                           |
| **Shield Auditor**        | Regex + leetspeak + Roman-Urdu injection rules, sentence sanitiser, hardened prompt; canary attack suite reports attack success with guardrails OFF vs ON.                |
| **AutoTuner + telemetry** | Mean/p95 latency, cost per 1,000 queries; separates weak retrieval from weak chunking; chunk-size x k sweep. LangSmith and OpenTelemetry hooks.                           |
| **Agent tools**           | Calculator, sandboxed Python, web search and document RAG, routed by LangChain tool-calling (or rules offline).                                                           |
| **Voice Copilot**         | Question by microphone (Groq Whisper or faster-whisper); spoken answers and benchmark briefing (Edge-TTS or browser voice).                                        |

## **3. Modalities**

Text (documents, questions), tables (Markdown), vision (charts, images),
audio (speech in and out), and code (sandboxed Python tool).

## **4. Planned UI and User Journey**

A Streamlit dashboard with seven tabs: Setup (upload PDFs/images or use
presets), Ask & Compare (A/B/C side by side), Benchmark (live progress,
Plotly charts), Security (findings, attack suite), Voice Copilot, Agent
Tools, and Diagnosis & Analytics (p95 latency, cost, tuning). A FastAPI
backend (Pydantic, SSE streaming) serves OpenAPI docs at /docs.

## **5. Cloud Deployment Plan**

- **Platform:** Hugging Face Spaces (Docker SDK); UI on port 8053,
  FastAPI on port 8006 in the same container. Cloud Run is the fallback.

- **Packaging and CI/CD:** multi-stage Dockerfile with health check,
  docker-compose, and GitHub Actions that run pytest, build the image
  and redeploy the Space on every push to main.

- **Repository:** public GitHub repo with the recommended structure
  (data_prep, pipeline, api, ui, deployment, tests), README with
  architecture diagram, and a clear commit history.

## **6. Rubric Coverage and Future Work**

**Data/embeddings:** multimodal ingestion, dense + BM25. **Pipeline:**
LangGraph agent, judge, shield, tuner, tools. **API/Docker:** FastAPI,
pytest, multi-stage image. **UI:** 7 tabs, voice, image/PDF upload.
**Bonus:** SSE streaming, real-time voice, CI/CD, observability,
analytics dashboard, agent tools.

**Future work:** LLM-as-judge, a mobile PWA, and a hardened container
sandbox for code execution.
