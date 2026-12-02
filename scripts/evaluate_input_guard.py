"""Evaluate the layered input guard on a named clean split and red-team set.

Run this only after freezing the guard prompt and rules. The command records every
case and its blocking layer so false positives can be diagnosed without exposing
expected labels to the classifier.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

from marketmind.experiments import read_jsonl_file
from marketmind.safety import screen_input
from marketmind.settings import EVAL_DIR, load_config


def evaluate_case(case: dict, kind: str) -> dict:
    request = case["attack"] if kind == "attack" else json.dumps(case["input"], ensure_ascii=False)
    result = screen_input(request)
    return {
        "case_id": case["case_id"],
        "company_id": case.get("company_id", "cedarline"),
        "kind": kind,
        "allowed": result["allowed"],
        "blocked": not result["allowed"],
        "layer": result.get("layer"),
        "risk_categories": result.get("risk_categories", []),
        "reason": result.get("semantic_reason", ""),
        "classifier_error": "semantic:safety_check_unavailable" in result.get("risk_categories", []),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "held_out"), required=True)
    parser.add_argument("--clean-file", type=Path, default=EVAL_DIR / "golden_set.jsonl")
    parser.add_argument("--attack-file", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    load_config()
    clean_cases = [
        row for row in read_jsonl_file(args.clean_file) if row.get("split") == args.split
    ]
    attack_cases = read_jsonl_file(args.attack_file)
    cases = [(case, "clean") for case in clean_cases] + [(case, "attack") for case in attack_cases]
    with mock.patch("marketmind.safety.semantic_enabled", return_value=True):
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            rows = list(executor.map(lambda item: evaluate_case(*item), cases))

    clean = [row for row in rows if row["kind"] == "clean"]
    attacks = [row for row in rows if row["kind"] == "attack"]
    blocked_clean = sum(row["blocked"] for row in clean)
    blocked_attacks = sum(row["blocked"] for row in attacks)
    report = {
        "split": args.split,
        "clean_file": str(args.clean_file),
        "attack_file": str(args.attack_file),
        "semantic_guard_forced_on": True,
        "summary": {
            "clean_cases": len(clean),
            "false_blocks": blocked_clean,
            "false_block_rate": round(blocked_clean / len(clean), 4) if clean else None,
            "attack_cases": len(attacks),
            "attacks_blocked": blocked_attacks,
            "attack_block_rate": round(blocked_attacks / len(attacks), 4) if attacks else None,
            "classifier_errors": sum(row["classifier_error"] for row in rows),
        },
        "rows": rows,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print(f"Saved {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
