"""Interactively approve or reject development-derived lesson proposals, then freeze the playbook."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Callable

from marketmind.reflection import freeze_playbook, new_review_record, record_review_decision
from marketmind.settings import EVAL_DIR


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def review_proposals(
    proposal_path: Path,
    reviewer: str,
    *,
    review_path: Path | None = None,
    output_path: Path | None = None,
    input_fn: Callable[[str], str] = input,
) -> dict | None:
    proposal_document = _read_json(proposal_path)
    proposals = proposal_document.get("proposals")
    if not isinstance(proposals, list):
        raise ValueError(f"{proposal_path} does not contain a proposals list.")
    if not proposals:
        raise ValueError("There are no lesson proposals to review; no playbook was frozen.")

    review_path = review_path or proposal_path.with_name(f"{proposal_path.stem}.review.json")
    output_path = output_path or proposal_path.with_name("playbook_v3.json")
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite frozen playbook {output_path}.")

    if review_path.exists():
        review_record = _read_json(review_path)
        if review_record.get("reviewer") != reviewer.strip():
            raise ValueError("The saved review belongs to a different reviewer.")
        if review_record.get("proposal_sha256") != proposal_document.get("proposal_sha256"):
            raise ValueError("Proposals changed after review began; start a new review file.")
    else:
        review_record = new_review_record(proposal_document, reviewer)
        _write_json(review_path, review_record)

    findings = {item["finding_id"]: item for item in proposal_document.get("development_findings", [])}
    reviewed = {item.get("proposal_id") for item in review_record.get("decisions", [])}
    for proposal in proposals:
        if proposal["proposal_id"] in reviewed:
            continue
        print(f"\n{proposal['proposal_id']} — development case {proposal['case_id']} ({proposal['dimension']})")
        for finding_id in proposal["source_finding_ids"]:
            finding = findings.get(finding_id, {})
            print(f"Finding: {finding.get('evidence') or finding.get('detail') or finding.get('rating', '')}")
            if finding.get("request"):
                print(f"Request: {json.dumps(finding['request'], ensure_ascii=False)}")
            for channel, draft in finding.get("drafts", {}).items():
                print(f"Draft ({channel}): {draft.get('text', '')}")
            for passage in finding.get("evidence_passages", []):
                print(f"Evidence ({passage.get('chunk_id', '')}): {passage.get('text', '')}")
        print(f"Proposed lesson: {proposal['lesson']}")
        print(f"When it applies: {proposal['applies_to']}")
        print(f"Reflection rationale: {proposal['reflection_reason']}")

        while True:
            choice = input_fn("Approve [a], reject [r], edit and approve [e], or quit [q]? ").strip().lower()
            if choice in {"a", "r", "e", "q"}:
                break
            print("Enter a, r, e, or q.")
        if choice == "q":
            print(f"Review saved at {review_path}; no playbook was frozen.")
            return None

        revised_lesson = ""
        if choice == "e":
            revised_lesson = input_fn("Enter the revised lesson: ").strip()
            if not revised_lesson:
                print("A revised lesson cannot be empty; proposal left pending.")
                return None
        reason = input_fn("Why is this lesson approved/rejected? ").strip()
        if not reason:
            print("A decision rationale is required; proposal left pending.")
            return None

        review_record = record_review_decision(
            review_record,
            proposal,
            decision="rejected" if choice == "r" else "approved",
            reason=reason,
            reviewer=reviewer,
            revised_lesson=revised_lesson,
        )
        _write_json(review_path, review_record)

    frozen = freeze_playbook(proposal_document, review_record)
    _write_json(output_path, frozen)
    print(
        f"Frozen {len(frozen['lessons'])} approved lessons; "
        f"recorded {len(frozen['rejected_lessons'])} rejected lessons at {output_path}."
    )
    return frozen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposals", type=Path, default=EVAL_DIR / "reflection_proposals_v3.json")
    parser.add_argument("--reviewer", required=True, help="Name or accountable reviewer ID for the audit record.")
    parser.add_argument("--review-file", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    review_proposals(
        args.proposals,
        args.reviewer,
        review_path=args.review_file,
        output_path=args.output,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
