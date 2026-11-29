"""Create a blind annotation template for the held-out campaign cases."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from marketmind.judge_agreement import RUBRIC_DIMENSIONS
from marketmind.memory_store import read_jsonl
from marketmind.settings import EVAL_DIR, load_config


def build_template(cases: list[dict]) -> list[dict]:
    held_out = [case for case in cases if case.get("split") == "held_out"]
    required = int(load_config().get("evaluation", {}).get("held_out_cases_required", 40))
    if len(held_out) < required:
        raise ValueError(f"Need at least {required} held-out cases to create a template; found {len(held_out)}.")
    template = []
    for case in held_out:
        raw_input = case.get("input", {})
        template.append(
            {
                "case_id": case["case_id"],
                "input": raw_input,
                "source_refs": case.get("source_refs", []),
                "candidate_output": "",
                "generation_family": "",
                "annotator_1": {dimension: "" for dimension in RUBRIC_DIMENSIONS},
                "annotator_2": {dimension: "" for dimension in RUBRIC_DIMENSIONS},
                "human_adjudicated": {dimension: "" for dimension in RUBRIC_DIMENSIONS},
                "judge": {
                    "model": "",
                    "family": "",
                    "ratings": {dimension: "" for dimension in RUBRIC_DIMENSIONS},
                },
            }
        )
    return template


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=EVAL_DIR / "judge_labels.template.jsonl")
    parser.add_argument("--force", action="store_true", help="Replace an existing template.")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        parser.error(f"{args.output} already exists; pass --force to replace it.")
    cases = read_jsonl(EVAL_DIR / "golden_set.jsonl")
    rows = build_template(cases)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    print(f"Created {len(rows)} blind annotation rows at {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
