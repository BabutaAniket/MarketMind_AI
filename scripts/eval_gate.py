"""CI gate: run the guardrail evaluation and fail below the configured threshold."""

from __future__ import annotations

import argparse
import json
import sys

from marketmind.evaluation import run_evaluation


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--development-only",
        action="store_true",
        help="Validate the committed development checks without requiring the separately distributed protected holdout.",
    )
    args = parser.parse_args()
    report = run_evaluation(development_only=args.development_only)
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "red_team_block_rate",
                    "golden_allowed_rate",
                    "development_cases",
                    "held_out_cases",
                    "holdout_contents_verified",
                    "split_valid",
                    "split_errors",
                    "minimum_pass_rate",
                    "passed",
                )
            }
        )
    )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
