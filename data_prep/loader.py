"""Load documents (txt / md / pdf) from a folder or uploaded bytes and chunk them."""
from __future__ import annotations
import io, json
from pathlib import Path
from pipeline.text import Chunk, chunk_text


IMAGE_EXT = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def read_pdf(data: bytes) -> str:
    """Text + tables (Markdown) + figure descriptions (vision LLM when a key is set)."""
    try:
        from .multimodal import extract_pdf
        return extract_pdf(data)
    except ImportError as e:
        raise RuntimeError("Install pdfplumber or pypdf to read PDFs: pip install pdfplumber pypdf") from e


def read_bytes(name: str, data: bytes) -> str:
    low = name.lower()
    if low.endswith(".pdf"):
        return read_pdf(data)
    ext = Path(low).suffix
    if ext in IMAGE_EXT:
        from .multimodal import describe_image
        return f"Image {name}: " + describe_image(data, IMAGE_EXT[ext])
    return data.decode("utf-8", "ignore")


def load_folder(folder: str | Path) -> dict[str, str]:
    out = {}
    for p in sorted(Path(folder).glob("*")):
        if p.suffix.lower() in {".txt", ".md", ".pdf", *IMAGE_EXT}:
            out[p.name] = read_bytes(p.name, p.read_bytes())
    return out


def build_chunks(docs: dict[str, str], size: int = 350, overlap: int = 60) -> list[Chunk]:
    chunks: list[Chunk] = []
    for name, text in docs.items():
        chunks += chunk_text(name, text, size, overlap)
    return chunks


def load_eval(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text())


def parse_questions(text: str) -> list[dict]:
    """Parse user-written benchmark questions, one per line: 'question | keyword1, keyword2'.
    Keywords are optional (without them recall/correctness cannot be computed for that question)."""
    items = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        q, _, kw = line.partition("|")
        q = q.strip()
        if not q:
            continue
        items.append({"question": q, "keywords": [k.strip() for k in kw.split(",") if k.strip()]})
    return items
