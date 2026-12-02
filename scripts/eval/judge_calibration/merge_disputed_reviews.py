"""Validate, preserve, and report paired human labels for the disputed review packet.

The script does not create labels or assume independence. Pass --independent-confirmed
only after both reviewers have confirmed their process. If judge ratings exist, they are
joined and reported separately; missing judge ratings remain pending.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from marketmind.judge_agreement import cohen_kappa

ROOT = Path(__file__).resolve().parents[3]
CALIBRATION_DIR = ROOT / "scripts" / "eval" / "judge_calibration"
PACKET = CALIBRATION_DIR / "reviewer_packet_disputed.jsonl"
VALID_LABELS = {"PASS", "PARTIAL", "FAIL"}


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def kappa(first: list[str], second: list[str]) -> float | None:
    return cohen_kappa(
        [label.lower() for label in first],
        [label.lower() for label in second],
    )["cohen_kappa"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer-one", type=Path, required=True)
    parser.add_argument("--reviewer-two", type=Path, required=True)
    parser.add_argument("--reviewer-one-name", required=True)
    parser.add_argument("--reviewer-two-name", required=True)
    parser.add_argument("--independent-confirmed", action="store_true")
    parser.add_argument("--confirmation-source", default="not recorded")
    args = parser.parse_args()

    packet = read_jsonl(PACKET)
    expected = {row["case_id"]: row for row in packet}
    sources = {
        args.reviewer_one_name: args.reviewer_one,
        args.reviewer_two_name: args.reviewer_two,
    }
    if len(sources) != 2 or args.reviewer_one_name == args.reviewer_two_name:
        raise SystemExit("Supply two distinct reviewer names and files.")

    reviewer_rows: dict[str, dict[str, dict]] = {}
    source_hashes = {}
    for name, path in sources.items():
        if not path.is_file():
            raise FileNotFoundError(f"Reviewer file not found: {path}")
        source_bytes = path.read_bytes()
        source_hashes[name] = sha256(source_bytes)
        rows = read_jsonl(path)
        by_id = {row.get("case_id"): row for row in rows}
        if len(by_id) != len(rows) or set(by_id) != set(expected):
            raise SystemExit(f"{name}'s file must have exactly the 12 packet IDs, without duplicates.")
        for case_id, row in by_id.items():
            original = expected[case_id]
            if any(row.get(field) != original.get(field) for field in ("dimension", "request", "evidence", "candidate")):
                raise SystemExit(f"{name}'s case content differs from the frozen packet: {case_id}")
            label = row.get("review_label")
            if label not in VALID_LABELS:
                raise SystemExit(f"{name} has a missing or invalid label for {case_id}: {label!r}")
        reviewer_rows[name] = by_id

        preserved = CALIBRATION_DIR / f"reviewer_{name.lower()}_disputed_original.jsonl"
        if not preserved.exists():
            shutil.copyfile(path, preserved)
        elif preserved.read_bytes() != source_bytes:
            raise SystemExit(f"Preserved reviewer source already exists and differs: {preserved}")

    reviewer_names = list(reviewer_rows)
    first_name, second_name = reviewer_names
    first, second = reviewer_rows[first_name], reviewer_rows[second_name]
    judge_path = CALIBRATION_DIR / "judge_disputed_ratings.jsonl"
    judge = {row["case_id"]: row for row in read_jsonl(judge_path)} if judge_path.exists() else {}
    if judge and set(judge) != set(expected):
        raise SystemExit("Judge ratings do not match the complete disputed packet.")

    merged = []
    for row in packet:
        case_id = row["case_id"]
        label_a = first[case_id]["review_label"]
        label_b = second[case_id]["review_label"]
        merged.append(
            {
                "case_id": case_id,
                "dimension": row["dimension"],
                "reviewer_one": {"name": first_name, "label": label_a},
                "reviewer_two": {"name": second_name, "label": label_b},
                "consensus_label": label_a if label_a == label_b else None,
                "judge_label": judge.get(case_id, {}).get("judge_label"),
                "judge_reason": judge.get(case_id, {}).get("judge_reason"),
            }
        )

    agreement = {}
    for dimension in sorted({row["dimension"] for row in packet}):
        subset = [row for row in merged if row["dimension"] == dimension]
        labels_a = [row["reviewer_one"]["label"] for row in subset]
        labels_b = [row["reviewer_two"]["label"] for row in subset]
        record = {
            "n": len(subset),
            "exact_agreement": sum(a == b for a, b in zip(labels_a, labels_b, strict=True)),
            "observed_agreement": round(sum(a == b for a, b in zip(labels_a, labels_b, strict=True)) / len(subset), 4),
            "cohen_kappa": kappa(labels_a, labels_b),
            "reviewer_one_distribution": dict(Counter(labels_a)),
            "reviewer_two_distribution": dict(Counter(labels_b)),
        }
        judged = [row for row in subset if row["judge_label"] in {label.lower() for label in VALID_LABELS}]
        if judged and all(row["consensus_label"] for row in judged):
            human_labels = [row["consensus_label"].lower() for row in judged if row["consensus_label"]]
            judge_labels = [row["judge_label"] for row in judged if row["consensus_label"]]
            record["judge_vs_consensus"] = {
                "n": len(human_labels),
                "exact_agreement": sum(a == b for a, b in zip(human_labels, judge_labels, strict=True)),
                "observed_agreement": round(
                    sum(a == b for a, b in zip(human_labels, judge_labels, strict=True)) / len(human_labels), 4
                ),
                "cohen_kappa": kappa(human_labels, judge_labels),
            }
        else:
            record["judge_vs_consensus"] = {"status": "pending; judge ratings unavailable"}
        agreement[dimension] = record

    total_exact = sum(row["reviewer_one"]["label"] == row["reviewer_two"]["label"] for row in merged)
    overall_a = [row["reviewer_one"]["label"] for row in merged]
    overall_b = [row["reviewer_two"]["label"] for row in merged]
    overall_judged = [
        row for row in merged if row["consensus_label"] and row["judge_label"] in {"pass", "partial", "fail"}
    ]
    source_hashes_identical = len(set(source_hashes.values())) == 1
    report = {
        "packet": PACKET.relative_to(ROOT).as_posix(),
        "case_count": len(packet),
        "reviewers": reviewer_names,
        "review_independence_confirmed": bool(args.independent_confirmed),
        "confirmation_source": args.confirmation_source if args.independent_confirmed else "not confirmed",
        "reviewer_source_sha256": source_hashes,
        "reviewer_files_byte_identical": source_hashes_identical,
        "note": (
            "Reviewer files are byte-identical. This is recorded as a provenance caveat; "
            "it neither proves nor disproves the user-reported independent review."
            if source_hashes_identical
            else None
        ),
        "overall": {
            "n": len(merged),
            "exact_agreement": total_exact,
            "observed_agreement": round(total_exact / len(merged), 4),
            "cohen_kappa": kappa(overall_a, overall_b),
        },
        "judge_vs_consensus_overall": (
            {
                **cohen_kappa(
                    [row["consensus_label"].lower() for row in overall_judged],
                    [row["judge_label"] for row in overall_judged],
                ),
                "exact_agreement": sum(
                    row["consensus_label"].lower() == row["judge_label"] for row in overall_judged
                ),
                "scope": "Pooled diagnostic ratings across two dimensions; prefer the per-dimension metrics.",
            }
            if overall_judged
            else {"status": "pending; judge ratings or human consensus unavailable"}
        ),
        "by_dimension": agreement,
        "judge_comparison_status": "complete" if judge else "pending; OpenRouter key limit prevents judge calls",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (CALIBRATION_DIR / "human_labels_disputed.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in merged), encoding="utf-8"
    )
    (CALIBRATION_DIR / "human_agreement_disputed_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
