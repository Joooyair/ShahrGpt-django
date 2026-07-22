"""Lexical overlap helper for FAQ logging (Persian-aware)."""

from __future__ import annotations

import re

from ai.RAG.rag_services import FaqHit

# Spoken/formal variants so "گویا چیه" matches "گویا چیست؟".
_TOKEN_ALIASES = {
    "چیه": "چیست",
    "چییه": "چیست",
    "چیه؟": "چیست",
    "چی": "چیست",
}

_PUNCT_RE = re.compile(r"[؟?!.،,;؛:\"'()\[\]{}«»\u200c]+")


def _normalize_token(token: str) -> str:
    token = token.strip().lower()
    token = token.replace("ي", "ی").replace("ك", "ک")
    token = _PUNCT_RE.sub("", token)
    return _TOKEN_ALIASES.get(token, token)


def _tokenize(text: str) -> set[str]:
    if not text:
        return set()
    return {
        normalized
        for raw in text.split()
        if (normalized := _normalize_token(raw))
    }


def lexical_score(query: str, hit: FaqHit) -> float:
    """Fraction of query tokens found in the FAQ question/keywords."""
    query_tokens = _tokenize(query)
    if not query_tokens:
        return 0.0

    doc_tokens = _tokenize(hit.question)
    for keyword in hit.keywords:
        doc_tokens |= _tokenize(keyword)

    if not doc_tokens:
        return 0.0

    matched = sum(1 for token in query_tokens if token in doc_tokens)
    return matched / len(query_tokens)
