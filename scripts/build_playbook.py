"""Run development-only evaluation and write human-reviewable lesson proposals.

This script never approves lessons or freezes a playbook. Use review_playbook.py to record a person's
approval or rejection for every proposal before creating a frozen playbook.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from marketmind.experiments import JUDGE_MODEL, load_cases, run_condition
from marketmind.llm_client import chat, track_usage
from marketmind.reflection import build_proposal_document, collect_findings, validate_reflections
from marketmind.settings import EVAL_DIR, PROMPTS_FILE, load_config

CONDITION = {"name": "dev_team_run", "design": "team", "use_llm": True, "cases": {"kind": "clean", "split": "dev"}}


def _attach_development_context(findings: list[dict], record: dict, cases: list[dict]) -> None:
    cases_by_id = {case["case_id"]: case for case in cases}
    rows_by_id = {row["case_id"]: row for row in record["rows"]}
    for finding in findings:
        if finding.get("lesson_eligible") is not True:
            continue
        case_id = finding["case_id"]
        case = cases_by_id.get(case_id)
        row = rows_by_id.get(case_id)
        if case is None or row is None:
            raise ValueError(f"Development finding {finding['finding_id']} has no matching case or result.")

        cited_ids = {
            source_id
            for draft in (row.get("drafts") or {}).values()
            if isinstance(draft, dict)
            for claim in draft.get("claims", [])
            if isinstance(claim, dict)
            for source_id in claim.get("source_ids", [])
            if isinstance(source_id, str)
        }
        passages = [
            {"chunk_id": item.get("chunk_id", ""), "text": str(item.get("text", ""))[:700]}
            for item in row.get("evidence", [])
            if not cited_ids or item.get("chunk_id") in cited_ids
        ][:5]
        finding["request"] = case.get("input", {})
        finding["drafts"] = {
            channel: {
                "text": str(draft.get("text", ""))[:1200],
                "claims": draft.get("claims", []),
            }
            for channel, draft in (row.get("drafts") or {}).items()
            if isinstance(draft, dict)
        }
        finding["evidence_passages"] = passages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--no-resume", action="store_true")
    parser.add_argument("--run-id", default="PLAYBOOK_DEV_REFLEXION_V3")
    parser.add_argument("--output", type=Path, help="Proposal file path; defaults to scripts/eval/reflection_proposals_v3.json.")
    args = parser.parse_args()
    config = load_config()
    prompt_config = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))["development_reflection"]
    reflection_system = "\n".join(
        [
            f"Role: {prompt_config['role']}",
            f"Context: {prompt_config['context']}",
            f"Task: {prompt_config['task']}",
            "Constraints:",
            *[f"- {item}" for item in prompt_config["constraints"]],
            f"Format: {prompt_config['format']}",
            f"Examples: {json.dumps(prompt_config.get('examples', []), ensure_ascii=False)}",
        ]
    )

    record = run_condition(args.run_id, CONDITION, 1, args.workers, JUDGE_MODEL, not args.no_resume)
    found = collect_findings(record["rows"])
    eligible = [finding for finding in found if finding["lesson_eligible"]]
    development_cases = load_cases(CONDITION["cases"])
    _attach_development_context(eligible, record, development_cases)
    print(f"Development run: {record['summary']['cases']} cases, {len(eligible)} lesson-eligible findings")

    reflections = []
    generation_usage = []
    if eligible:
        with track_usage() as generation_usage:
            reply = chat(
                [
                    {"role": "system", "content": reflection_system},
                    {
                        "role": "user",
                        "content": json.dumps({"findings": eligible}, ensure_ascii=False),
                    },
                ],
                json_mode=True,
                temperature=0.2,
            )
        response = json.loads(reply)
        reflections = validate_reflections(found, response.get("reflections"))

    llm = config["llm"]
    reflection_model = llm.get("openrouter_model") if llm["provider"] == "openrouter" else llm.get("ollama_model", "")
    proposal_document = build_proposal_document(
        record,
        found,
        reflections,
        reflection_model=f"{llm['provider']}/{reflection_model}",
    )
    proposal_document.update(
        {
            "lesson_generation_cost_usd": round(sum(item["cost"] for item in generation_usage), 6),
            "lesson_generation_tokens": sum(
                item["prompt_tokens"] + item["completion_tokens"] for item in generation_usage
            ),
            "development_run_cost_usd": round(
                record["summary"]["cost_per_case_usd"] * record["summary"]["cases"], 6
            ),
            "reflection_prompt_version": prompt_config["version"],
        }
    )
    target = args.output or EVAL_DIR / "reflection_proposals_v3.json"
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite reflection record {target}; choose a new --output path.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(proposal_document, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Saved {len(proposal_document['proposals'])} pending proposals to {target}. "
        "No lesson was approved or frozen."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
