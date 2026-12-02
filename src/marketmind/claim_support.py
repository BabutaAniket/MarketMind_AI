"""Deterministic check that a cited passage actually contains what a claim says.

This is a lexical support test, not semantic entailment: it catches claims whose key terms
or numbers are absent from every passage they cite. Subtle contradictions need a judge or a human.
"""

from __future__ import annotations

import re
from typing import Any

from marketmind.retrieval import tokenize

MIN_SUPPORT = 0.6
_NUMBER = re.compile(r"\d[\d,.]*%?")


# Call-to-action verbs that mean the same thing; derived from development-set false rejections.
_SYNONYMS = {"ask": "request", "asks": "request", "asking": "request", "requests": "request", "requesting": "request"}


def _stem(term: str) -> str:
    term = _SYNONYMS.get(term, term)
    for suffix in ("ing", "ed", "es", "s"):
        if term.endswith(suffix) and len(term) - len(suffix) >= 3:
            term = term[: -len(suffix)]
            break
    return term[:6]


def support_report(claim: str, source_ids: list[str], evidence: list[dict[str, Any]]) -> dict[str, Any]:
    cited_text = " ".join(
        str(item.get("text", "")) for item in evidence if str(item.get("chunk_id", "")) in set(source_ids)
    ).lower()
    cited_stems = {_stem(term) for term in tokenize(cited_text)}
    terms = {_stem(term) for term in tokenize(claim)}
    missing_numbers = [number for number in _NUMBER.findall(claim) if number.rstrip(".,") not in cited_text]
    coverage = 1.0 if not terms else len(terms & cited_stems) / len(terms)
    return {
        "coverage": round(coverage, 3),
        "missing_numbers": missing_numbers,
        "supported": coverage >= MIN_SUPPORT and not missing_numbers,
    }
