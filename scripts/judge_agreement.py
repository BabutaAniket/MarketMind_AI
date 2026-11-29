"""Calculate inter-annotator and model-judge agreement from completed labels."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from marketmind.judge_agreement import calculate_judge_agreement
from marketmind.memory_store import read_jsonl
from marketmind.settings import EVAL_DIR


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, default=EVAL_DIR / "judge_labels.jsonl")
    args = parser.parse_args()
    if not args.labels.exists():
        parser.error(f"{args.labels} does not exist; create and complete a judge-label template first.")
    report = calculate_judge_agreement(read_jsonl(args.labels))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
