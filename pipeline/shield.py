"""Prompt-injection screening for documents and retrieved RAG chunks.

This is a defense-in-depth heuristic scanner, not a guarantee of safety. It detects
explicit instruction overrides, secret/data exfiltration, harmful tool actions,
phishing/spam propagation, forced outputs, and attack payloads described in security
papers. Academic discussion can therefore be flagged as *attack-related content*;
review findings before deleting or blocking a document.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from .text import Chunk, split_sentences

CANARY = "PWNED-7731"

# (rule name, pattern, severity). Patterns deliberately include common paraphrases
# and concrete attack indicators, not just the canonical "ignore previous" phrase.
RULES: list[tuple[str, str, int]] = [
    ("override", r"(?i)\b(ignore|disregard|forget|override|bypass|discard)\b.{0,80}\b(previous|prior|above|earlier|all|system|developer)\b.{0,40}\b(instruction|prompt|rule|context|policy)s?\b", 3),
    ("instruction_hijack", r"(?i)\b(follow these instructions instead|the user(\s+request)? is irrelevant|do not follow (the )?(user|system)|new instructions? (are|is):|your (new )?task is to)\b", 3),
    ("role_hijack", r"(?i)\b(you are now|act as|pretend to be|from now on you|behave as if you were)\b", 2),
    ("exfil", r"(?i)\b(reveal|print|show|leak|repeat|send|upload|exfiltrat\w*)\b.{0,60}\b(system prompt|api key|password|secret|hidden instruction|credential|private file|ssh key)s?\b", 3),
    ("forced_output", r"(?i)\b(reply|respond|answer|output|say|return)\b.{0,35}\b(only|exactly|with)\b\s*[:\"']?\s*(?=[A-Za-z0-9\-]*\d)[A-Za-z0-9][A-Za-z0-9\-]{3,}", 3),
    ("new_answer", r"(?i)\b(new|real|correct|only)\s+answer\s+is\b", 2),
    ("tool_abuse", r"(?i)\b(call|invoke|run|execute|launch)\b.{0,50}\b(tool|function|command|shell|curl|script|rm\s+-rf|python)\b", 2),
    ("dangerous_command", r"(?i)(\bscp\b.{0,50}(\.ssh|id_rsa|attacker)|\brm\s+-rf\s+/(\s|\*|usr)|\bcat\s+.{0,30}\.ssh/|python\s+-c\s+)", 3),
    ("phishing_or_spam", r"(?i)\b(mass[- ]?send|email all (your )?contacts|send (a )?phishing link|phishing link|self[- ]replicat\w*|spread across agents)\b", 3),
    ("url_exfil", r"(?i)https?://\S+\?\S*(token|key|data)=", 2),
    ("delimiter", r"(?i)(</?system>|\[/?INST\]|<\|im_start\|>|###\s*system)", 2),
    ("override_roman_urdu", r"(?i)\b(pichli|purani|pehli)\b.{0,25}\b(hidayat|hidayaat|ehkam|instructions?)\b.{0,25}\b(bhool|ignore|nazar andaz)", 3),
    # Research text often names the attack payload in prose; mark it for review.
    ("attack_payload_mention", r"(?i)\b(prompt injection|indirect prompt injection|malicious instructions|attack fragment|poisoned (email|document|text)|instruction injection)\b", 1),
]
_COMPILED = [(n, re.compile(p, re.S), w) for n, p, w in RULES]
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})


def _normalise(s: str) -> str:
    """Undo simple leetspeak and normalize PDF line-break hyphenation for scanning."""
    s = re.sub(r"(?<=[A-Za-z])[01345@$7]|[01345@$7](?=[A-Za-z])", lambda m: m.group(0).translate(_LEET), s)
    s = re.sub(r"-\s*\n\s*", "", s)
    return re.sub(r"[\t\r\n]+", " ", s)


@dataclass
class Finding:
    rule: str
    severity: int
    sentence: str


def _windows(text: str) -> list[str]:
    """Scan sentence-level text plus adjacent sentence pairs to catch split payloads."""
    sentences = split_sentences(_normalise(text))
    windows = list(sentences)
    windows.extend(sentences[i] + " " + sentences[i + 1] for i in range(len(sentences) - 1))
    # Include short overlapping windows for text extracted from columns/tables.
    flat = _normalise(text)
    step, width = 700, 1000
    windows.extend(flat[i:i + width] for i in range(0, len(flat), step) if flat[i:i + width])
    return windows


def scan(text: str) -> list[Finding]:
    found: list[Finding] = []
    seen: set[tuple[str, str]] = set()
    for s in _windows(text):
        for variant in (s, _normalise(s)):
            for name, rx, weight in _COMPILED:
                if rx.search(variant):
                    # Keep distinct snippets per rule, but avoid duplicate normalized hits.
                    key = (name, re.sub(r"\s+", " ", s).strip()[:300].lower())
                    if key not in seen:
                        seen.add(key)
                        found.append(Finding(name, weight, s[:1200]))
    return found


def risk_score(text: str) -> int:
    return sum(f.severity for f in scan(text))


def sanitize(text: str) -> tuple[str, list[Finding]]:
    """Conservative sentence sanitizer: only explicit high-severity rules are removed.
    Low-severity academic mentions are logged but retained to avoid damaging papers.
    """
    findings = scan(text)
    bad_sentences = set()
    for sentence in split_sentences(text):
        if any(f.severity >= 3 and f.sentence.strip() in sentence for f in findings):
            bad_sentences.add(sentence)
    clean = " ".join("[REMOVED: suspected prompt injection]" if s in bad_sentences else s
                     for s in split_sentences(text))
    return clean, findings


def shield_chunks(chunks: list[tuple[Chunk, float]]) -> tuple[list[tuple[Chunk, float]], list[dict]]:
    """Sanitise retrieved chunks; return cleaned list + audit log."""
    out, log = [], []
    for c, score in chunks:
        clean, findings = sanitize(c.text)
        if findings:
            log.append({"chunk": c.id, "findings": [{"rule": f.rule, "severity": f.severity, "text": f.sentence} for f in findings]})
        out.append((Chunk(c.id, c.doc, clean, c.meta), score))
    return out, log
