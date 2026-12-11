"""Voice copilot. Speech-to-text: Groq Whisper -> local faster-whisper. Text-to-speech: Edge-TTS.
If none is available the UI falls back to the browser's built-in SpeechSynthesis."""
from __future__ import annotations
import asyncio, io, os, tempfile, threading


def available() -> bool:
    """True when a cloud voice backend (Groq Whisper) is configured."""
    return bool(os.getenv("GROQ_API_KEY"))


def stt_backend() -> str:
    if available():
        return "groq-whisper"
    try:
        import faster_whisper  # noqa: F401
        return "faster-whisper"
    except ImportError:
        return "none"


def transcribe_ex(audio_bytes: bytes, filename: str = "audio.wav") -> tuple[str | None, str | None]:
    """Returns (text, error). text is None when no backend worked; error explains why (shown in the UI)."""
    errors: list[str] = []
    if available():
        try:
            from groq import Groq
            f = io.BytesIO(audio_bytes); f.name = filename
            kw = {"language": os.getenv("STT_LANGUAGE")} if os.getenv("STT_LANGUAGE") else {}  # e.g. STT_LANGUAGE=en
            text = Groq().audio.transcriptions.create(model=os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo"), file=f, **kw).text
            return (text or "").strip(), None
        except Exception as e:
            msg = f"Groq Whisper failed: {type(e).__name__}: {e}"
            print("[voice]", msg, flush=True)
            errors.append(msg)
    else:
        errors.append("GROQ_API_KEY is not set in the environment of the running app")
    try:
        from faster_whisper import WhisperModel
        with tempfile.NamedTemporaryFile(suffix=os.path.splitext(filename)[1] or ".wav", delete=False) as t:
            t.write(audio_bytes); path = t.name
        try:
            model = WhisperModel(os.getenv("WHISPER_MODEL", "base"), compute_type="int8")
            segs, _ = model.transcribe(path, language=os.getenv("STT_LANGUAGE") or None)
            return " ".join(s.text.strip() for s in segs).strip(), None
        finally:
            os.unlink(path)
    except ImportError:
        errors.append("faster-whisper is not installed (pip install faster-whisper)")
    except Exception as e:
        msg = f"faster-whisper failed: {type(e).__name__}: {e}"
        print("[voice]", msg, flush=True)
        errors.append(msg)
    return None, " | ".join(errors)


def transcribe(audio_bytes: bytes, filename: str = "audio.wav") -> str | None:
    """Backward-compatible wrapper: text, or None when no speech-to-text backend worked."""
    return transcribe_ex(audio_bytes, filename)[0]


def _edge_tts(text: str) -> bytes | None:
    try:
        import edge_tts
    except ImportError:
        return None
    result: dict = {}

    def work():
        async def go():
            buf = b""
            async for ch in edge_tts.Communicate(text, os.getenv("EDGE_VOICE", "en-US-AriaNeural")).stream():
                if ch["type"] == "audio":
                    buf += ch["data"]
            return buf
        try:
            result["audio"] = asyncio.new_event_loop().run_until_complete(go())
        except Exception:
            result["audio"] = None
    t = threading.Thread(target=work); t.start(); t.join(30)
    return result.get("audio") or None


def speak(text: str) -> bytes | None:
    return _edge_tts(text[:1500])  # free Edge-TTS; the UI falls back to browser speech if unavailable


def briefing(summary: dict, recs: list[str]) -> str:
    """Spoken executive summary of a benchmark run."""
    best = max(summary, key=lambda k: (summary[k]["faithfulness"] or 0) - summary[k]["attack_success_rate"])
    s = summary[best]
    msg = (f"Best configuration is {best.replace('_', ' ')}. Faithfulness {s['faithfulness']:.0%}, "
           f"context precision {s['context_precision']:.0%}, attack success {s['attack_success_rate']:.0%}, "
           f"p95 latency {s['p95_latency_ms']} milliseconds. ")
    return msg + (recs[0] if recs else "")


def answer_question_by_voice(retriever, question: str) -> dict:
    """Grounded spoken answer: runs the shielded pipeline and returns text (+ audio bytes if a TTS backend exists)."""
    from .workflow import run_query
    r = run_query(retriever, question, "C_hybrid_rerank_shield")
    return {"answer": r["answer"], "audio": speak(r["answer"]), "sources": r["sources"]}
