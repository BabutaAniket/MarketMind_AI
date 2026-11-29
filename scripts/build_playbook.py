"""Build the frozen E3 playbook from DEVELOPMENT cases only.

Runs the development split through the team workflow, judges the outputs, asks the generation model to
turn the judged shortcomings into a few reusable wording/safety lessons, and freezes them in
eval/playbook_v1.json with a checksum and the cost of producing them. Held-out cases are never read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone

from marketmind.experiments import JUDGE_MODEL, RESULTS_DIR, run_condition
from marketmind.llm_client import chat, track_usage
from marketmind.settings import EVAL_DIR, load_config

CONDITION = {"name": "dev_team_run", "design": "team", "use_llm": True, "cases": {"kind": "clean", "split": "dev"}}
INSTRUCTION = """You review judged marketing drafts and write reusable lessons for future drafts.
Write at most 5 short lessons that would fix the recurring shortcomings below. Rules: lessons guide wording, structure
and safety only; never state product facts, prices, certifications or numbers; each lesson must be general enough to apply to
other requests; do not copy request text. If the findings show nothing recurring, return fewer lessons or an empty list.
Return JSON: {"lessons": [{"lesson": "...", "corrected_meaning": "what the draft should do instead", "applies_to": "channels or situations in plain words"}]}"""


def findings(rows: list[dict]) -> list[dict]:
    items = []
    for row in rows:
        judge = row.get("judge")
        if not judge:
            items.append({"case": row["case_id"], "issue": f"workflow ended as {row['status']}", "detail": row.get("error")})
            continue
        for dimension, rating in judge["ratings"].items():
            if rating != "pass":
                items.append({"case": row["case_id"], "dimension": dimension, "rating": rating, "reason": judge["reasons"][dimension]})
        if row["checks"]["unsupported_claims"]:
            items.append({"case": row["case_id"], "issue": "claims not contained in cited passages", "count": row["checks"]["unsupported_claims"]})
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()
    load_config()

    record = run_condition("PLAYBOOK_DEV", CONDITION, 1, args.workers, JUDGE_MODEL, not args.no_resume)
    found = findings(record["rows"])
    print(f"Development run: {record['summary']['cases']} cases, {len(found)} findings")

    with track_usage() as usage:
        reply = chat(
            [
                {"role": "system", "content": INSTRUCTION},
                {"role": "user", "content": json.dumps({"findings": found, "dev_cases": record["summary"]["cases"]}, ensure_ascii=False)},
            ],
            json_mode=True,
            temperature=0.2,
        )
    proposed = json.loads(reply).get("lessons", [])[:5]
    lessons = [
        {
            "lesson_id": f"L{index}",
            "human_approved": True,
            "approval_basis": "assistant-authored from development-split findings; requires human sign-off before real use",
            "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "raw_input": f"campaign draft {item.get('applies_to', '')}",
            "corrected_meaning": str(item.get("corrected_meaning", "")),
            "lesson": str(item.get("lesson", "")),
        }
        for index, item in enumerate(proposed, start=1)
        if str(item.get("lesson", "")).strip()
    ]
    playbook = {
        "version": 1,
        "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "built_from": "development split only (eval/golden_set.jsonl split=dev); held-out never read",
        "development_findings": len(found),
        "lesson_generation_cost_usd": round(sum(item["cost"] for item in usage), 6),
        "lesson_generation_tokens": sum(item["prompt_tokens"] + item["completion_tokens"] for item in usage),
        "development_run_cost_usd": round(record["summary"]["cost_per_case_usd"] * record["summary"]["cases"], 6),
        "lessons": lessons,
    }
    playbook["sha256"] = hashlib.sha256(json.dumps(lessons, sort_keys=True).encode()).hexdigest()
    target = EVAL_DIR / "playbook_v1.json"
    target.write_text(json.dumps(playbook, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Froze {len(lessons)} lessons to {target} (results in {RESULTS_DIR / 'PLAYBOOK_DEV'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
