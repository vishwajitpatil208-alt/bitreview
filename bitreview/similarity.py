"""Copy detection by winnowing fingerprints with a per-task threshold.

Code is tokenised with Pygments. Identifiers, strings and numbers become
placeholders and comments are dropped, so renaming variables or rewriting
comments does not hide a copy. Two files are compared by the overlap of their
winnowing fingerprints (Schleimer, Wilkerson & Aiken, 2003; the idea behind MOSS).

"How similar is suspicious?" depends on the assignment. A submission is flagged
against a candidate source only if it is closer to that source than every
known-independent solution of the same task is, and the overlap is at least 60%.
eval/evaluate.py measures this choice against the alternatives.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from functools import lru_cache

from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, Keyword, Name, Number, String, Text

MIN_TOKENS = 40  # shorter code produces too few fingerprints to compare
MIN_REFERENCES = 5  # known-independent solutions needed to set a threshold
MIN_OVERLAP = 0.60  # never flag below this, however unusual the task


@lru_cache(maxsize=4096)
def tokenize(code: str, language: str = "python") -> tuple[str, ...]:
    out = []
    for ttype, value in get_lexer_by_name(language).get_tokens(code):
        value = value.strip()
        if not value or ttype in Comment or ttype in Text or ttype in String.Doc:
            continue
        if ttype in String:
            out.append("STR")
        elif ttype in Number:
            out.append("NUM")
        elif ttype in Keyword or ttype in Name.Builtin:
            out.append(value)
        elif ttype in Name:
            out.append("ID")
        else:
            out.append(value)
    return tuple(out)


@lru_cache(maxsize=4096)
def fingerprints(code: str, language: str = "python", k: int = 5, window: int = 4) -> frozenset:
    tokens = tokenize(code, language)
    hashes = [
        int.from_bytes(
            hashlib.blake2b(" ".join(tokens[i : i + k]).encode(), digest_size=8).digest(), "big"
        )
        for i in range(len(tokens) - k + 1)
    ]
    if len(hashes) <= window:
        return frozenset(hashes)
    return frozenset(min(hashes[i : i + window]) for i in range(len(hashes) - window + 1))


def containment(code_a: str, code_b: str, language: str = "python") -> float:
    """Share of the smaller file's fingerprints that also appear in the other file."""
    a, b = fingerprints(code_a, language), fingerprints(code_b, language)
    smaller = min(len(a), len(b))
    return len(a & b) / smaller if smaller else 0.0


@dataclass
class CopyResult:
    checked: bool
    flagged: bool = False
    source: str | None = None
    similarity: float = 0.0
    threshold: float = 0.0
    note: str = ""


def check_copy(code: str, references: dict[str, str], language: str = "python") -> CopyResult:
    """Compare a submission with known-independent solutions of the same task."""
    if len(references) < MIN_REFERENCES:
        return CopyResult(False, note=f"needs at least {MIN_REFERENCES} reference solutions")
    if len(tokenize(code, language)) < MIN_TOKENS:
        return CopyResult(False, note=f"submission is under {MIN_TOKENS} tokens")

    best = None
    for name, src in references.items():
        sim = containment(code, src, language)
        others = [containment(src, o, language) for n, o in references.items() if n != name]
        limit = max(MIN_OVERLAP, *others)
        cand = CopyResult(True, sim > limit, name, sim, limit)
        if best is None or (cand.flagged, sim - limit) > (best.flagged, best.similarity - best.threshold):
            best = cand
    return best
