"""Rate the 12 disputed human-review examples with the configured LLM judge.

Run only after the OpenRouter API key limit has been raised. Successful cases are
appended as they finish; rerunning skips completed case IDs. The script never sees
the human labels, so the model judge remains blind to reviewer decisions.
"""

from __future__ import annotations

import json
from pathlib import Path

import truststore

truststore.inject_into_ssl()

from marketmind.experiments import JUDGE_FAMILY, JUDGE_MODEL, judge_output  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
CALIBRATION_DIR = ROOT / "scripts" / "eval" / "judge_calibration"
PACKET = CALIBRATION_DIR / "reviewer_packet_disputed.jsonl"
OUTPUT = CALIBRATION_DIR / "judge_disputed_ratings.jsonl"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    cases = read_jsonl(PACKET)
    complete = {row["case_id"]: row for row in read_jsonl(OUTPUT)} if OUTPUT.exists() else {}
    with OUTPUT.open("a", encoding="utf-8") as stream:
        for item in cases:
            if item["case_id"] in complete:
                continue
            case = {"input": {"raw_request": item["request"]}, "expected": {}}
            outcome = {
                "evidence": [
                    {"chunk_id": f"review:{index}", "text": passage}
                    for index, passage in enumerate(item["evidence"].splitlines() or [item["evidence"]], start=1)
                ],
                "drafts": {"review": {"text": item["candidate"], "subject": None}},
            }
            judgment = judge_output(case, outcome, JUDGE_MODEL)
            row = {
                "case_id": item["case_id"],
                "dimension": item["dimension"],
                "model": JUDGE_MODEL,
                "family": JUDGE_FAMILY,
                "judge_label": judgment["ratings"][item["dimension"]],
                "judge_reason": judgment["reasons"][item["dimension"]],
                "judge_cost_usd": judgment["judge_cost_usd"],
            }
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            print(json.dumps(row, ensure_ascii=False))
    print(f"Judge ratings saved to {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
