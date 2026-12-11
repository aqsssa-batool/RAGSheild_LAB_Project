"""FastAPI backend. Interactive OpenAPI docs at /docs."""
from __future__ import annotations
import json, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse, Response, StreamingResponse
from pydantic import BaseModel, Field
from data_prep.loader import build_chunks, load_eval, load_folder, read_bytes
from pipeline import agent, llm, telemetry, voice
from pipeline.retrieval import Retriever
from pipeline.security import attack_suite, scan_corpus
from pipeline.shield import scan
from pipeline.tuner import tune_sweep
from pipeline.workflow import CONFIGS, benchmark, iter_benchmark, run_query

DOCS = ROOT / "data" / "docs"
app = FastAPI(title="RAGShield Lab", version="2.0.0",
              description="Benchmark RAG pipelines, audit them for prompt injection, use tool-agents and talk to the results by voice.")
STATE: dict = {"docs": {}, "retriever": None}


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.middleware("http")
async def timing(request: Request, call_next):
    t = time.perf_counter()
    status = 500
    try:
        resp = await call_next(request)
        status = resp.status_code
        return resp
    finally:
        telemetry.record({"kind": "http", "path": request.url.path, "method": request.method, "status": status,
                          "ms": round((time.perf_counter() - t) * 1000, 3)})


def _reindex(docs: dict[str, str]):
    STATE["docs"] = docs
    STATE["retriever"] = Retriever(build_chunks(docs))


def _ret() -> Retriever:
    if STATE["retriever"] is None:
        _reindex(load_folder(DOCS))
    return STATE["retriever"]


def _check(cfg: str):
    if cfg not in CONFIGS:
        raise HTTPException(422, f"config must be one of {list(CONFIGS)}")


class AskIn(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    config: str = "C_hybrid_rerank_shield"


class TextIn(BaseModel):
    text: str = Field(min_length=1, max_length=50000)


class BenchIn(BaseModel):
    questions: list[dict] | None = None
    documents: dict[str, str] | None = Field(default=None, description="Optional {filename: text}; otherwise the indexed corpus is used.")


class TuneIn(BaseModel):
    questions: list[dict] | None = None


@app.get("/health", tags=["system"])
def health():
    _ret()
    return {"status": "ok", "model": llm.model_name(), "provider": llm.provider(), "stt": voice.stt_backend(),
            "documents": list(STATE["docs"]), "langsmith_tracing": telemetry.LANGSMITH_ON}


@app.get("/configs", tags=["system"])
def configs():
    return CONFIGS


@app.post("/documents", tags=["documents"])
async def upload(files: list[UploadFile] = File(...)):
    _ret()
    docs = dict(STATE["docs"])
    for f in files:
        try:
            docs[f.filename] = read_bytes(f.filename, await f.read())
        except RuntimeError as e:
            raise HTTPException(400, str(e))
    _reindex(docs)
    return {"documents": list(docs), "injection_flags": {n: len(scan(t)) for n, t in docs.items()}}


@app.post("/documents/reset", tags=["documents"])
def reset():
    _reindex(load_folder(DOCS))
    return {"documents": list(STATE["docs"])}


@app.post("/ask", tags=["rag"])
def ask(body: AskIn):
    _check(body.config)
    return run_query(_ret(), body.question, body.config)


@app.post("/ask/stream", tags=["rag"])
def ask_stream(body: AskIn):
    """Server-Sent Events: sources first, then the answer word by word, then metrics."""
    _check(body.config)
    res = run_query(_ret(), body.question, body.config)

    def gen():
        yield f"event: sources\ndata: {json.dumps(res['sources'])}\n\n"
        for w in res["answer"].split(" "):
            yield f"data: {json.dumps(w + ' ')}\n\n"
        yield f"event: metrics\ndata: {json.dumps(res['metrics'])}\n\n"
        yield "event: done\ndata: {}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


@app.post("/agent", tags=["agent"])
def run_agent(body: AskIn):
    """Tool-using agent: calculator, sandboxed Python, web search or document RAG."""
    return agent.run_agent(_ret(), body.question)


@app.post("/scan", tags=["security"])
def scan_text(body: TextIn):
    f = scan(body.text)
    return {"flagged": bool(f), "risk": sum(x.severity for x in f), "findings": [x.__dict__ for x in f]}


@app.get("/security/corpus", tags=["security"])
def security_corpus():
    _ret()
    return {"findings": scan_corpus(STATE["docs"])}


@app.post("/security/attack-suite", tags=["security"])
def security_attack_suite():
    """Canary attack suite: attack success rate with guardrails OFF vs ON."""
    _ret()
    return attack_suite(STATE["docs"])


def _items(body):
    return (body.questions if body and body.questions else None) or load_eval(ROOT / "data" / "eval_questions.json")


@app.post("/benchmark", tags=["benchmark"])
def run_benchmark(body: BenchIn | None = None):
    ret = Retriever(build_chunks(body.documents)) if body and body.documents else _ret()
    return benchmark(ret, _items(body))


@app.post("/benchmark/stream", tags=["benchmark"])
def benchmark_stream(body: BenchIn | None = None):
    """SSE with live progress events, then the final result."""
    ret = Retriever(build_chunks(body.documents)) if body and body.documents else _ret()
    items = _items(body)

    def gen():
        for ev in iter_benchmark(ret, items):
            yield f"event: {ev['event']}\ndata: {json.dumps(ev)}\n\n"
        yield "event: done\ndata: {}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


@app.post("/tune", tags=["benchmark"])
def tune(body: TuneIn | None = None):
    _ret()
    return tune_sweep(STATE["docs"], _items(body))


@app.get("/metrics", tags=["observability"])
def metrics():
    """Latency (mean / p50 / p95), cost per 1k queries, security counters, tool usage."""
    return telemetry.summary()


@app.get("/metrics/events", tags=["observability"])
def metrics_events(limit: int = 100):
    return telemetry.events("query", min(limit, 1000))


@app.post("/voice/transcribe", tags=["voice"])
async def transcribe(file: UploadFile = File(...)):
    text, err = voice.transcribe_ex(await file.read(), file.filename or "audio.wav")
    if text is None:
        raise HTTPException(503, f"Speech-to-text failed. {err}")
    return {"text": text}


@app.post("/voice/speak", tags=["voice"])
def speak(body: TextIn):
    audio = voice.speak(body.text)
    if audio is None:
        raise HTTPException(503, "Text-to-speech needs the edge-tts package (the UI falls back to browser speech).")
    return Response(audio, media_type="audio/mpeg")


@app.post("/voice/ask", tags=["voice"])
async def voice_ask(file: UploadFile = File(...)):
    """Speak a question, get a grounded text answer (audio is available via /voice/speak)."""
    q, err = voice.transcribe_ex(await file.read(), file.filename or "audio.wav")
    if q is None:
        raise HTTPException(503, f"Speech-to-text failed. {err}")
    if not q.strip():
        raise HTTPException(422, "No speech detected in the recording.")
    r = run_query(_ret(), q, "C_hybrid_rerank_shield")
    return {"question": q, "answer": r["answer"], "sources": r["sources"]}
