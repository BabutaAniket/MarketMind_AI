"""Audit an experiment condition for ceiling effects, e.g. the fixed-template baseline scoring 40/40.

Reports how many distinct outputs a condition produced, whether code-level claim checks were vacuous
(zero structured claims), and how much of each output is copied verbatim from the evidence.

Usage: python scripts/audit_condition.py scripts/eval/results/E1_V3/C0_fixed_template.r1.json
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path


def sentences(text: str) -> list[str]:
    return [s.strip().lower() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) > 15]


def audit(path: Path) -> dict:
    rows = json.loads(path.read_text(encoding="utf-8"))["rows"]
    outputs = Counter()
    copied = total = 0
    zero_claim_rows = 0
    ratings = Counter()
    for row in rows:
        texts = {channel: draft.get("text", "") for channel, draft in (row.get("drafts") or {}).items()}
        outputs[(row["company_id"], json.dumps(texts, sort_keys=True))] += 1
        evidence = " ".join(item.get("text", "") for item in row.get("evidence") or []).lower()
        for text in texts.values():
            for sentence in sentences(text):
                total += 1
                copied += sentence.strip(" .!?") in evidence
        zero_claim_rows += (row.get("checks") or {}).get("claims", 0) == 0
        for dimension, rating in ((row.get("judge") or {}).get("ratings") or {}).items():
            ratings[(dimension, rating)] += 1
    n = len(rows)
    return {
        "file": path.name,
        "cases": n,
        "distinct_outputs": len(outputs),
        "rows_with_zero_structured_claims": zero_claim_rows,
        "sentences_copied_verbatim_from_evidence": f"{copied}/{total}",
        "judge_ratings": {f"{d}:{r}": c for (d, r), c in sorted(ratings.items())},
        "interpretation": (
            "Ceiling is explained by low output diversity and vacuous claim checks; treat as a weak baseline-comparison signal."
            if len(outputs) <= max(2, n // 4)
            else "Outputs vary across cases; a high score reflects genuine per-case matching."
        ),
    }


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(json.dumps(audit(Path(arg)), indent=2))
