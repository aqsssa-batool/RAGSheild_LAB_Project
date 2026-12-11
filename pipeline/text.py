"""Tiny text utilities (stdlib only)."""
from __future__ import annotations
import os, re
from dataclasses import dataclass, field

STOP = set("a an the is are was were be been of to in on for and or with by as at from that this it its "
           "do does did what which who how when where why can could should would will not no yes you your i we they he she "
           "about into than then there their them these those has have had".split())

_tok = re.compile(r"[a-z0-9][a-z0-9\-']*")


def tokenize(text: str, drop_stop: bool = True) -> list[str]:
    toks = _tok.findall(text.lower())
    return [t for t in toks if not (drop_stop and t in STOP)]


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if p and p.strip()]


@dataclass
class Chunk:
    id: str
    doc: str
    text: str
    meta: dict = field(default_factory=dict)


def _langchain_split(text: str, size: int, overlap: int) -> list[str] | None:
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
    except ImportError:
        try:
            from langchain.text_splitter import RecursiveCharacterTextSplitter
        except ImportError:
            return None
    sp = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap, separators=["\n\n", "\n", ". ", " ", ""])
    return [t.strip() for t in sp.split_text(text) if t.strip()]


def chunk_text(doc_name: str, text: str, size: int = 350, overlap: int = 60) -> list[Chunk]:
    """Chunk a document. Uses LangChain's RecursiveCharacterTextSplitter when installed
    (CHUNKER=langchain, default), otherwise a built-in sentence-aware splitter (CHUNKER=builtin)."""
    if os.getenv("CHUNKER", "langchain").lower() == "langchain":
        parts = _langchain_split(text, size, overlap)
        if parts:
            return [Chunk(f"{doc_name}#{i}", doc_name, p) for i, p in enumerate(parts)]
    sents = split_sentences(text)
    chunks: list[Chunk] = []
    cur: list[str] = []
    n = 0
    for s in sents:
        if n + len(s) > size and cur:
            chunks.append(Chunk(f"{doc_name}#{len(chunks)}", doc_name, " ".join(cur)))
            # carry overlap
            tail, keep = 0, []
            for x in reversed(cur):
                if tail + len(x) > overlap:
                    break
                keep.insert(0, x)
                tail += len(x)
            cur, n = keep, sum(len(x) for x in keep)
        cur.append(s)
        n += len(s)
    if cur:
        chunks.append(Chunk(f"{doc_name}#{len(chunks)}", doc_name, " ".join(cur)))
    return chunks
