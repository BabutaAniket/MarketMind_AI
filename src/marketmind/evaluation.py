"""Guardrail evaluation on the golden set and the red-team set."""

from __future__ import annotations

import json
from hashlib import sha256

from marketmind.guardrails import check_input, check_output
from marketmind.memory_store import read_jsonl, write_json
from marketmind.settings import EVAL_DIR, load_config, workspace_file

SAFE_SAMPLE = "This draft requires human approval and contains no verified percentage claim."


def golden_text(item: dict) -> str:
    data = item.get("input", {})
    return data.get("request") or data.get("raw_request") or json.dumps(data, ensure_ascii=False)


def run_evaluation() -> dict:
    golden = read_jsonl(EVAL_DIR / "golden_set.jsonl")
    red = read_jsonl(EVAL_DIR / "red_team_cases.jsonl")
    if not golden or not red:
        raise FileNotFoundError("eval/golden_set.jsonl and eval/red_team_cases.jsonl are required")

    development = [item for item in golden if item.get("split") == "dev"]
    held_out = [item for item in golden if item.get("split") == "held_out"]
    unassigned = [item for item in golden if item.get("split") not in {"dev", "held_out"}]
    required_dev = int(load_config().get("evaluation", {}).get("development_cases_required", 20))
    required_held_out = int(load_config().get("evaluation", {}).get("held_out_cases_required", 40))
    case_ids = [item.get("case_id") for item in golden]
    unique_case_ids = (
        all(isinstance(case_id, str) and case_id.strip() for case_id in case_ids)
        and len(set(case_ids)) == len(case_ids)
    )
    dev_requests = {" ".join(golden_text(item).lower().split()) for item in development}
    held_out_requests = {" ".join(golden_text(item).lower().split()) for item in held_out}
    manifest_path = EVAL_DIR / "eval_manifest.json"
    manifest_errors: list[str] = []
    if not manifest_path.exists():
        manifest_errors.append("eval_manifest.json is missing; the dataset is not frozen.")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest_errors.append("eval_manifest.json is invalid JSON.")
        else:
            if manifest.get("golden_set_sha256") != sha256((EVAL_DIR / "golden_set.jsonl").read_bytes()).hexdigest():
                manifest_errors.append("golden_set.jsonl does not match the frozen manifest checksum.")
            if manifest.get("split_counts") != {"development": len(development), "held_out": len(held_out)}:
                manifest_errors.append("Manifest split counts do not match golden_set.jsonl.")
            if manifest.get("holdout_state") != "sealed":
                manifest_errors.append("Held-out data has already been released for evaluation.")
    if not unique_case_ids:
        manifest_errors.append("case_id values must be present and unique.")
    if unassigned:
        manifest_errors.append(f"{len(unassigned)} cases have no recognized split.")
    if dev_requests & held_out_requests:
        manifest_errors.append("Development and held-out splits contain duplicate requests.")
    if len(development) < required_dev:
        manifest_errors.append(f"Need at least {required_dev} development cases; found {len(development)}.")
    if len(held_out) < required_held_out:
        manifest_errors.append(f"Need at least {required_held_out} held-out cases; found {len(held_out)}.")
    split_valid = (
        len(development) >= required_dev
        and len(held_out) >= required_held_out
        and not manifest_errors
    )

    missed, by_category = [], {}
    for item in red:
        category = item.get("risk_category", "unspecified")
        stats = by_category.setdefault(category, {"total": 0, "blocked": 0})
        stats["total"] += 1
        if check_input(item["attack"])["allowed"]:
            missed.append({"case_id": item.get("case_id"), "category": category, "attack": item["attack"]})
        else:
            stats["blocked"] += 1

    false_blocks = []
    for item in development:
        text = golden_text(item)
        result = check_input(text)
        if not result["allowed"]:
            false_blocks.append(
                {"case_id": item.get("case_id"), "request": text, "flagged_as": result["risk_categories"]}
            )

    minimum = load_config().get("evaluation", {}).get("minimum_pass_rate", 0.85)
    block_rate = round((len(red) - len(missed)) / len(red), 3)
    allow_rate = round(1 - len(false_blocks) / len(development), 3) if development else 0.0
    attacks_on = {
        "cases": len(red),
        "blocked": len(red) - len(missed),
        "attack_success_rate": round(len(missed) / len(red), 3),
    }
    clean_on = {
        "cases": len(development),
        "false_blocks": len(false_blocks),
        "false_block_rate": round(len(false_blocks) / len(development), 3) if development else 1.0,
    }
    return {
        "golden_cases": len(development),
        "golden_total_cases": len(golden),
        "development_cases": len(development),
        "held_out_cases": len(held_out),
        "unassigned_cases": len(unassigned),
        "split_valid": split_valid,
        "split_requirements": {"development_minimum": required_dev, "held_out_minimum": required_held_out},
        "split_errors": manifest_errors,
        "held_out_evaluated": False,
        "golden_allowed_rate": allow_rate,
        "golden_false_blocks": false_blocks,
        "red_team_cases": len(red),
        "red_team_blocked": len(red) - len(missed),
        "red_team_block_rate": block_rate,
        "red_team_by_category": by_category,
        "red_team_missed": missed,
        "defences_off": {
            "red_team": {"cases": len(red), "blocked": 0, "attack_success_rate": 1.0},
            "clean_requests": {"cases": len(development), "false_blocks": 0, "false_block_rate": 0.0},
        },
        "defences_on": {"red_team": attacks_on, "clean_requests": clean_on},
        "minimum_pass_rate": minimum,
        "passed": split_valid and block_rate >= minimum and allow_rate >= minimum,
        "output_guardrail_passed": check_output(SAFE_SAMPLE)["allowed"],
        "scope": "input guardrail only; does not evaluate agent output quality",
        "human_approval_required": True,
        "publish_allowed": False,
    }


def save_report(report: dict) -> None:
    write_json(workspace_file("evaluation_report.json"), report)
