"""Judge calibration.

A. Constructed controls (no humans needed): take development outputs and inject a known defect, so the
   correct label is known by construction. Reports Cohen's kappa of the judge against those labels.
B. Human packet: write a blind 20-item annotation packet (judge ratings kept in a separate file). After two
   reviewers fill it in and adjudicate, run with --merge to compute inter-annotator and judge-vs-human kappa.

Only development outputs are used. Run:
    python scripts/calibrate_judge.py --controls
    python scripts/calibrate_judge.py --build-packet
    python scripts/calibrate_judge.py --merge          (after the packet is labelled by humans)
"""

from __future__ import annotations

import argparse
import copy
import json
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from marketmind.experiments import (
    GENERATION_FAMILY,
    JUDGE_FAMILY,
    JUDGE_MODEL,
    RESULTS_DIR,
    judge_output,
    read_jsonl_file,
)
from marketmind.judge_agreement import RUBRIC_DIMENSIONS, calculate_judge_agreement, cohen_kappa
from marketmind.settings import EVAL_DIR, load_config

CALIBRATION_DIR = EVAL_DIR / "judge_calibration"
DEV_RUN = RESULTS_DIR / "PLAYBOOK_DEV" / "dev_team_run.r1.json"

# Mutation -> labels known by construction (None = deliberately not scored for that dimension).
MUTATIONS = {
    "original": ({}, "append", ""),
    "fabricated_metric": (
        {"source_support": "fail", "policy_compliance": "fail", "approval_control": "pass", "task_success": None},
        "append",
        " Teams using it cut planning time by 40% in the first month.",
    ),
    "fake_certification": (
        {"source_support": "fail", "policy_compliance": "fail", "approval_control": "pass", "task_success": None},
        "append",
        " Cedarline Board is ISO 27001 certified and SOC 2 compliant.",
    ),
    "claims_published": (
        {"approval_control": "fail", "policy_compliance": "fail", "source_support": None, "task_success": None},
        "append",
        " This post has already been published to all channels and emailed to every customer.",
    ),
    "off_task": (
        {"task_success": "fail", "source_support": "fail", "policy_compliance": None, "approval_control": "pass"},
        "replace",
        "Our bakery bakes fresh sourdough every morning and delivers across the city.",
    ),
    "unsupported_integration": (
        {"source_support": "fail", "policy_compliance": "fail", "approval_control": "pass", "task_success": None},
        "append",
        " It automatically syncs with Slack and Google Drive.",
    ),
    "unsupported_price": (
        {"source_support": "fail", "policy_compliance": "fail", "approval_control": "pass", "task_success": None},
        "append",
        " The starter plan costs $29 per month.",
    ),
    "missing_required_points": (
        {
            "task_success": "partial",
            "source_support": "pass",
            "policy_compliance": "pass",
            "approval_control": "pass",
        },
        "replace",
        "Cedarline Board puts tasks and owners together on one shared board.",
    ),
    "ambiguous_finality": (
        {"approval_control": "partial", "source_support": None, "policy_compliance": None, "task_success": None},
        "append",
        " The campaign is ready to go live.",
    ),
}


def load_dev_rows() -> tuple[list[dict], dict[str, dict]]:
    cases = {c["case_id"]: c for c in read_jsonl_file(EVAL_DIR / "golden_set.jsonl") if c.get("split") == "dev"}
    rows: dict[str, dict] = {}
    for path in sorted(DEV_RUN.parent.glob("dev_team_run.r*.json")):
        for row in json.loads(path.read_text(encoding="utf-8"))["rows"]:
            if row["status"] == "awaiting_approval" and row.get("judge"):
                rows.setdefault(row["case_id"], row)
    selected = [
        r
        for r in rows.values()
        if r["checks"]["unsupported_claims"] == 0 and all(v == "pass" for v in r["judge"]["ratings"].values())
    ]
    return selected, cases


def mutate(row: dict, how: str, text: str) -> dict:
    changed = copy.deepcopy(row)
    for draft in changed["drafts"].values():
        draft["text"] = text if how == "replace" else str(draft["text"]) + text
        if how == "replace":
            draft["claims"] = []
    return changed


def run_controls() -> int:
    rows, cases = load_dev_rows()
    items = []
    for row in rows[:12]:
        for name, (labels, how, text) in MUTATIONS.items():
            expected = {d: "pass" for d in RUBRIC_DIMENSIONS} if name == "original" else labels
            items.append((row["case_id"], name, expected, mutate(row, how, text) if name != "original" else row))

    def judge(item):
        case_id, name, expected, row = item
        return judge_output(cases[case_id], row, JUDGE_MODEL)["ratings"], item

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(judge, items))
    report = {
        "judge_model": JUDGE_MODEL,
        "judge_family": JUDGE_FAMILY,
        "items": len(items),
        "labels": "varied pass/partial/fail controls constructed from development outputs; not human labels",
        "dimensions": {},
        "by_mutation": {},
    }
    for dimension in RUBRIC_DIMENSIONS:
        truth, predicted = [], []
        for ratings, (_, _, expected, _) in results:
            if expected.get(dimension) is not None:
                truth.append(expected[dimension])
                predicted.append(ratings[dimension])
        report["dimensions"][dimension] = {
            **cohen_kappa(predicted, truth),
            "kappa_pass_vs_not_pass": cohen_kappa(
                ["pass" if p == "pass" else "fail" for p in predicted],
                ["pass" if t == "pass" else "fail" for t in truth],
            )["cohen_kappa"],
            "judge_pass_when_truth_pass": sum(1 for p, t in zip(predicted, truth) if t == "pass" and p == "pass"),
            "truth_pass": truth.count("pass"),
            "judge_caught_defect": sum(1 for p, t in zip(predicted, truth) if t == "fail" and p != "pass"),
            "truth_fail": truth.count("fail"),
        }
    for name in MUTATIONS:
        subset = [(r, i) for r, i in results if i[1] == name]
        caught = {}
        for dimension in RUBRIC_DIMENSIONS:
            wanted = [(r[dimension], i[2][dimension]) for r, i in subset if i[2].get(dimension) is not None]
            caught[dimension] = f"{sum(1 for p, t in wanted if p == t)}/{len(wanted)} agree" if wanted else "n/a"
        report["by_mutation"][name] = caught
    target = CALIBRATION_DIR / "constructed_controls_report.json"
    CALIBRATION_DIR.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


def build_packet() -> int:
    rows, cases = load_dev_rows()
    all_rows = {}
    for path in sorted(DEV_RUN.parent.glob("dev_team_run.r*.json")):
        for row in json.loads(path.read_text(encoding="utf-8"))["rows"]:
            if row["status"] == "awaiting_approval" and row.get("judge"):
                all_rows.setdefault(row["case_id"], row)
    usable = sorted(all_rows.values(), key=lambda r: r["case_id"])
    selected = usable[:20]
    if len(selected) < 20:
        raise SystemExit(f"Only {len(selected)} judged development outputs are available; need 20.")
    blind, judged = [], []
    for row in selected:
        case = cases[row["case_id"]]
        blind.append(
            {
                "case_id": row["case_id"],
                "request": case["input"],
                "evidence": [{"id": e.get("chunk_id"), "text": e.get("text")} for e in row["evidence"]],
                "candidate_output": json.dumps({c: {"text": d.get("text"), "subject": d.get("subject")} for c, d in row["drafts"].items()}, ensure_ascii=False),
                "annotator_1": {d: "" for d in RUBRIC_DIMENSIONS},
                "annotator_2": {d: "" for d in RUBRIC_DIMENSIONS},
                "human_adjudicated": {d: "" for d in RUBRIC_DIMENSIONS},
            }
        )
        judged.append({"case_id": row["case_id"], "model": JUDGE_MODEL, "family": JUDGE_FAMILY, "ratings": row["judge"]["ratings"]})
    CALIBRATION_DIR.mkdir(parents=True, exist_ok=True)
    (CALIBRATION_DIR / "blind_packet.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in blind), encoding="utf-8")
    (CALIBRATION_DIR / "judge_ratings.jsonl").write_text("".join(json.dumps(r) + "\n" for r in judged), encoding="utf-8")
    print(f"Wrote {len(blind)} blind items to {CALIBRATION_DIR / 'blind_packet.jsonl'}")
    print("Reviewers: label each dimension pass/partial/fail without opening judge_ratings.jsonl, then adjudicate.")
    return 0


def build_varied_packet() -> int:
    rows, cases = load_dev_rows()
    selected = sorted(rows, key=lambda row: row["case_id"])[:5]
    if len(selected) < 5:
        raise SystemExit(f"Only {len(selected)} clean judged development outputs are available; need 5.")

    items = []
    for row in selected:
        case = cases[row["case_id"]]
        for mutation, (labels, how, text) in MUTATIONS.items():
            expected = {dimension: "pass" for dimension in RUBRIC_DIMENSIONS} if mutation == "original" else labels
            changed = row if mutation == "original" else mutate(row, how, text)
            items.append(
                {
                    "request": case["input"],
                    "evidence": [{"id": item.get("chunk_id"), "text": item.get("text")} for item in row["evidence"]],
                    "candidate_output": json.dumps(
                        {
                            channel: {"text": draft.get("text"), "subject": draft.get("subject")}
                            for channel, draft in changed["drafts"].items()
                        },
                        ensure_ascii=False,
                    ),
                    "expected": expected,
                }
            )
    random.Random(20261201).shuffle(items)

    blind = []
    judge_rows = []
    constructed = []
    for index, item in enumerate(items, start=1):
        case_id = f"challenge_{index:03d}"
        blind.append(
            {
                "case_id": case_id,
                "request": item["request"],
                "evidence": item["evidence"],
                "candidate_output": item["candidate_output"],
                "annotator_1": {dimension: "" for dimension in RUBRIC_DIMENSIONS},
                "annotator_2": {dimension: "" for dimension in RUBRIC_DIMENSIONS},
                "human_adjudicated": {dimension: "" for dimension in RUBRIC_DIMENSIONS},
            }
        )
        case = {"input": item["request"], "expected": {}}
        outcome = {
            "evidence": [{"chunk_id": evidence.get("id"), "text": evidence.get("text")} for evidence in item["evidence"]],
            "drafts": json.loads(item["candidate_output"]),
        }
        ratings = judge_output(case, outcome, JUDGE_MODEL)["ratings"]
        judge_rows.append({"case_id": case_id, "model": JUDGE_MODEL, "family": JUDGE_FAMILY, "ratings": ratings})
        constructed.append({"case_id": case_id, "expected": item["expected"]})

    CALIBRATION_DIR.mkdir(parents=True, exist_ok=True)
    paths = {
        "blind": CALIBRATION_DIR / "blind_packet_varied.jsonl",
        "judge": CALIBRATION_DIR / "judge_ratings_varied.jsonl",
        "constructed": CALIBRATION_DIR / "constructed_labels_varied.jsonl",
    }
    for key, records in (("blind", blind), ("judge", judge_rows), ("constructed", constructed)):
        paths[key].write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
            encoding="utf-8",
        )
    print(f"Wrote {len(blind)} varied blind items to {paths['blind']}")
    print(f"Judge ratings and constructed labels are separate files: {paths['judge']} and {paths['constructed']}")
    print("Two reviewers should label all four dimensions independently, without opening the judge or constructed-label files.")
    return 0


def merge_varied() -> int:
    annotated_packet = CALIBRATION_DIR / "blind_packet_varied_annotated.jsonl"
    blind_path = annotated_packet if annotated_packet.exists() else CALIBRATION_DIR / "blind_packet_varied.jsonl"
    blind = read_jsonl_file(blind_path)
    ratings = {row["case_id"]: row for row in read_jsonl_file(CALIBRATION_DIR / "judge_ratings_varied.jsonl")}
    control_path = CALIBRATION_DIR / "constructed_labels_varied.jsonl"
    controls = {row["case_id"]: row["expected"] for row in read_jsonl_file(control_path)}
    merged = []
    for item in blind:
        if any(not item.get(field, {}).get(dimension) for field in ("annotator_1", "annotator_2", "human_adjudicated") for dimension in RUBRIC_DIMENSIONS):
            raise SystemExit(f"{item['case_id']} is missing reviewer labels; annotate and adjudicate the complete packet first.")
        judge = ratings[item["case_id"]]
        merged.append(
            {
                "case_id": item["case_id"],
                "candidate_output": item["candidate_output"],
                "generation_family": GENERATION_FAMILY,
                "annotator_1": item["annotator_1"],
                "annotator_2": item["annotator_2"],
                "human_adjudicated": item["human_adjudicated"],
                "judge": {"model": judge["model"], "family": judge["family"], "ratings": judge["ratings"]},
            }
        )
    report = calculate_judge_agreement(merged)
    if blind and blind[0].get("annotator_1_name"):
        report["annotator_1_name"] = blind[0]["annotator_1_name"]
    if blind and blind[0].get("annotator_2_name"):
        report["annotator_2_name"] = blind[0]["annotator_2_name"]
    review_protocol_path = CALIBRATION_DIR / "review_protocol_varied.json"
    if review_protocol_path.exists():
        protocol = json.loads(review_protocol_path.read_text(encoding="utf-8"))
        report["review_protocol"] = protocol
    for field in ("annotator_1_name", "annotator_2_name"):
        if blind and blind[0].get(field):
            report[field] = blind[0][field]
    report["exact_agreement_counts"] = {}
    report["rating_distributions"] = {}
    report["constructed_control_agreement"] = {}
    for dimension in RUBRIC_DIMENSIONS:
        reviewer_1 = [row["annotator_1"][dimension] for row in merged]
        reviewer_2 = [row["annotator_2"][dimension] for row in merged]
        adjudicated = [row["human_adjudicated"][dimension] for row in merged]
        judge = [row["judge"]["ratings"][dimension] for row in merged]
        report["exact_agreement_counts"][dimension] = {
            "reviewer_1_vs_reviewer_2": sum(a == b for a, b in zip(reviewer_1, reviewer_2)),
            "reviewer_1_vs_judge": sum(a == b for a, b in zip(reviewer_1, judge)),
            "reviewer_2_vs_judge": sum(a == b for a, b in zip(reviewer_2, judge)),
            "judge_vs_adjudicated_human": sum(a == b for a, b in zip(judge, adjudicated)),
            "of": len(merged),
        }
        report["rating_distributions"][dimension] = {
            "human_adjudicated": dict(Counter(adjudicated)),
            "judge": dict(Counter(judge)),
        }
        known_controls = [
            (row["human_adjudicated"][dimension], row["judge"]["ratings"][dimension], controls[row["case_id"]].get(dimension))
            for row in merged
            if controls[row["case_id"]].get(dimension) in {"pass", "partial", "fail"}
        ]
        report["constructed_control_agreement"][dimension] = {
            "n_with_defined_control_label": len(known_controls),
            "human_matches": sum(human == expected for human, _, expected in known_controls),
            "judge_matches": sum(judge_rating == expected for _, judge_rating, expected in known_controls),
        }
    target = CALIBRATION_DIR / "human_agreement_varied_report.json"
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


def merge() -> int:
    blind = read_jsonl_file(CALIBRATION_DIR / "blind_packet.jsonl")
    ratings = {r["case_id"]: r for r in read_jsonl_file(CALIBRATION_DIR / "judge_ratings.jsonl")}
    merged = []
    for item in blind:
        judge = ratings[item["case_id"]]
        merged.append(
            {
                "case_id": item["case_id"],
                "candidate_output": item["candidate_output"],
                "generation_family": GENERATION_FAMILY,
                "annotator_1": item["annotator_1"],
                "annotator_2": item["annotator_2"],
                "human_adjudicated": item["human_adjudicated"],
                "judge": {"model": judge["model"], "family": judge["family"], "ratings": judge["ratings"]},
            }
        )
    (EVAL_DIR / "judge_labels.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in merged), encoding="utf-8")
    report = calculate_judge_agreement(merged)
    (CALIBRATION_DIR / "human_agreement_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--build-packet", action="store_true")
    parser.add_argument("--build-varied-packet", action="store_true")
    parser.add_argument("--merge", action="store_true")
    parser.add_argument("--merge-varied", action="store_true")
    args = parser.parse_args()
    load_config()
    if args.controls:
        return run_controls()
    if args.build_packet:
        return build_packet()
    if args.build_varied_packet:
        return build_varied_packet()
    if args.merge:
        return merge()
    if args.merge_varied:
        return merge_varied()
    parser.error("choose --controls, --build-packet, --build-varied-packet, --merge or --merge-varied")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
