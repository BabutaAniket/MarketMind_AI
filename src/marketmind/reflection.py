"""Development-only reflection, human review, and frozen playbook helpers."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _text(value: Any, field: str, *, maximum: int = 500) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text.")
    value = value.strip()
    if len(value) > maximum:
        raise ValueError(f"{field} must be at most {maximum} characters.")
    return value


def collect_findings(rows: list[dict]) -> list[dict]:
    findings: list[dict] = []
    for row in rows:
        case_id = _text(row.get("case_id"), "case_id", maximum=160)
        if not case_id:
            raise ValueError("Every development result must include a case_id.")
        judge = row.get("judge")
        if not isinstance(judge, dict):
            findings.append(
                {
                    "finding_id": f"{case_id}:run",
                    "case_id": case_id,
                    "source": "execution",
                    "lesson_eligible": False,
                    "status": str(row.get("status", "unknown")),
                    "detail": str(row.get("error") or row.get("judge_error") or "No judged output."),
                }
            )
            continue

        ratings = judge.get("ratings")
        reasons = judge.get("reasons", {})
        if not isinstance(ratings, dict) or not isinstance(reasons, dict):
            raise ValueError(f"Judge ratings for {case_id} are malformed.")
        for dimension, rating in ratings.items():
            if rating == "pass":
                continue
            findings.append(
                {
                    "finding_id": f"{case_id}:{dimension}",
                    "case_id": case_id,
                    "source": "judge",
                    "lesson_eligible": True,
                    "dimension": str(dimension),
                    "rating": str(rating),
                    "evidence": str(reasons.get(dimension, "")),
                }
            )

        checks = row.get("checks") or {}
        if not isinstance(checks, dict):
            raise ValueError(f"Code checks for {case_id} are malformed.")
        unsupported = checks.get("unsupported_claims", 0)
        if isinstance(unsupported, (int, float)) and unsupported > 0:
            findings.append(
                {
                    "finding_id": f"{case_id}:unsupported_claims",
                    "case_id": case_id,
                    "source": "code",
                    "lesson_eligible": True,
                    "dimension": "source_support",
                    "rating": "fail",
                    "evidence": f"Code detected {unsupported} unsupported claim(s).",
                }
            )
    return findings


def validate_reflections(findings: list[dict], reflections: Any) -> list[dict]:
    eligible = {
        finding["finding_id"]: finding
        for finding in findings
        if finding.get("lesson_eligible") is True
    }
    if not isinstance(reflections, list):
        raise ValueError("Reflection output must contain a reflections list.")

    normalized: list[dict] = []
    seen: set[str] = set()
    for item in reflections:
        if not isinstance(item, dict):
            raise ValueError("Each reflection must be an object.")
        finding_id = _text(item.get("finding_id"), "finding_id", maximum=200)
        if finding_id not in eligible:
            raise ValueError(f"Reflection refers to an unknown or ineligible finding: {finding_id}")
        if finding_id in seen:
            raise ValueError(f"Reflection output contains duplicate finding {finding_id}.")
        seen.add(finding_id)

        lesson = item.get("lesson")
        if lesson is None or (isinstance(lesson, str) and not lesson.strip()):
            no_lesson_reason = _text(item.get("no_lesson_reason"), "no_lesson_reason")
            if not no_lesson_reason:
                raise ValueError(f"Reflection for {finding_id} needs a reason when no lesson is proposed.")
            normalized.append(
                {
                    "finding_id": finding_id,
                    "lesson": "",
                    "applies_to": "",
                    "corrected_meaning": "",
                    "reflection_reason": no_lesson_reason,
                }
            )
            continue

        normalized_item = {
            "finding_id": finding_id,
            "lesson": _text(lesson, "lesson", maximum=280),
            "applies_to": _text(item.get("applies_to"), "applies_to", maximum=200),
            "corrected_meaning": _text(item.get("corrected_meaning"), "corrected_meaning", maximum=280),
            "reflection_reason": _text(item.get("reflection_reason"), "reflection_reason", maximum=500),
        }
        if not all(normalized_item[field] for field in ("lesson", "applies_to", "corrected_meaning", "reflection_reason")):
            raise ValueError(f"Reflection for {finding_id} is missing required text.")
        normalized.append(normalized_item)

    missing = set(eligible) - seen
    if missing:
        raise ValueError(f"Reflection output omitted development findings: {', '.join(sorted(missing))}")
    return normalized


def _proposal_digest(proposals: list[dict]) -> str:
    canonical = json.dumps(proposals, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_proposal_document(
    run_record: dict,
    findings: list[dict],
    reflections: list[dict],
    *,
    reflection_model: str,
    generated_at: str | None = None,
) -> dict:
    by_id = {finding["finding_id"]: finding for finding in findings}
    proposals = []
    for reflection in reflections:
        lesson = reflection["lesson"]
        if not lesson:
            continue
        finding = by_id[reflection["finding_id"]]
        proposals.append(
            {
                "proposal_id": f"P{len(proposals) + 1:03d}",
                "source_finding_ids": [finding["finding_id"]],
                "case_id": finding["case_id"],
                "dimension": finding.get("dimension", ""),
                "lesson": lesson,
                "applies_to": reflection["applies_to"],
                "corrected_meaning": reflection["corrected_meaning"],
                "reflection_reason": reflection["reflection_reason"],
                "human_approved": False,
            }
        )

    document = {
        "schema_version": "marketmind-reflection-proposals-1.0",
        "generated_at": generated_at or _now(),
        "source_split": "dev",
        "heldout_read": False,
        "development_run": {
            "experiment": run_record.get("experiment", ""),
            "condition": run_record.get("condition", ""),
            "repeat": run_record.get("repeat", 1),
            "case_set_sha256": run_record.get("case_set_sha256", ""),
            "case_ids": run_record.get("case_ids", []),
        },
        "reflection_model": reflection_model,
        "development_findings": findings,
        "reflections": reflections,
        "proposals": proposals,
        "review_status": "pending" if proposals else "no_lessons_proposed",
    }
    if not document["development_run"]["case_set_sha256"]:
        raise ValueError("Development run is missing its case-set digest.")
    document["proposal_sha256"] = _proposal_digest(proposals)
    return document


def new_review_record(proposal_document: dict, reviewer: str, *, created_at: str | None = None) -> dict:
    reviewer = _text(reviewer, "reviewer", maximum=160)
    if not reviewer:
        raise ValueError("A human reviewer name is required.")
    if proposal_document.get("source_split") != "dev" or proposal_document.get("heldout_read") is not False:
        raise ValueError("Only development-derived proposals can enter human review.")
    proposals = proposal_document.get("proposals")
    if not isinstance(proposals, list):
        raise ValueError("Proposal document is missing its proposals list.")
    proposal_ids = [item.get("proposal_id") for item in proposals if isinstance(item, dict)]
    if len(proposal_ids) != len(proposals) or len(set(proposal_ids)) != len(proposal_ids):
        raise ValueError("Proposal IDs must be present and unique.")
    if proposal_document.get("proposal_sha256") != _proposal_digest(proposals):
        raise ValueError("Proposal digest is missing or does not match the proposals.")
    return {
        "schema_version": "marketmind-reflection-review-1.0",
        "created_at": created_at or _now(),
        "reviewer": reviewer,
        "proposal_sha256": proposal_document["proposal_sha256"],
        "decisions": [],
    }


def record_review_decision(
    review_record: dict,
    proposal: dict,
    *,
    decision: str,
    reason: str,
    reviewer: str,
    revised_lesson: str = "",
    recorded_at: str | None = None,
) -> dict:
    reviewer = _text(reviewer, "reviewer", maximum=160)
    reason = _text(reason, "reason", maximum=1000)
    if reviewer != review_record.get("reviewer"):
        raise ValueError("Review decisions must use the reviewer recorded on the review file.")
    if decision not in {"approved", "rejected"}:
        raise ValueError("Decision must be approved or rejected.")
    if not reason:
        raise ValueError("A reason is required for every lesson decision.")
    decisions = review_record.get("decisions")
    if not isinstance(decisions, list):
        raise ValueError("Review record is missing its decisions list.")
    if any(item.get("proposal_id") == proposal.get("proposal_id") for item in decisions if isinstance(item, dict)):
        raise ValueError(f"Proposal {proposal.get('proposal_id')} has already been reviewed.")
    revised_lesson = _text(revised_lesson, "revised_lesson", maximum=280)
    if decision == "approved" and revised_lesson and revised_lesson == proposal.get("lesson"):
        revised_lesson = ""
    if decision == "rejected" and revised_lesson:
        raise ValueError("A rejected lesson cannot also provide an approved revision.")

    item = {
        "proposal_id": proposal["proposal_id"],
        "decision": decision,
        "reason": reason,
        "reviewer": reviewer,
        "recorded_at": recorded_at or _now(),
    }
    if revised_lesson:
        item["revised_lesson"] = revised_lesson
    return {**review_record, "decisions": [*decisions, item]}


def freeze_playbook(
    proposal_document: dict,
    review_record: dict,
    *,
    frozen_at: str | None = None,
) -> dict:
    if proposal_document.get("source_split") != "dev" or proposal_document.get("heldout_read") is not False:
        raise ValueError("A playbook can only be frozen from development-only reflections.")
    proposals = proposal_document.get("proposals")
    if not isinstance(proposals, list):
        raise ValueError("Proposal document is missing its proposals list.")
    if any(not isinstance(proposal, dict) or not proposal.get("proposal_id") for proposal in proposals):
        raise ValueError("Every proposal must have an ID.")
    digest = _proposal_digest(proposals)
    if proposal_document.get("proposal_sha256") != digest or review_record.get("proposal_sha256") != digest:
        raise ValueError("Proposal file changed after it was prepared for review.")
    reviewer = _text(review_record.get("reviewer"), "reviewer", maximum=160)
    if not reviewer:
        raise ValueError("A human reviewer is required before freezing the playbook.")

    decisions = review_record.get("decisions")
    if not isinstance(decisions, list):
        raise ValueError("Review file is missing its decisions list.")
    by_proposal: dict[str, dict] = {}
    for decision in decisions:
        if not isinstance(decision, dict):
            raise ValueError("Review decisions must be objects.")
        proposal_id = decision.get("proposal_id")
        if proposal_id in by_proposal:
            raise ValueError(f"Proposal {proposal_id} has duplicate review decisions.")
        if decision.get("reviewer") != reviewer or decision.get("decision") not in {"approved", "rejected"}:
            raise ValueError(f"Proposal {proposal_id} has an invalid review decision.")
        if not str(decision.get("reason", "")).strip() or not str(decision.get("recorded_at", "")).strip():
            raise ValueError(f"Proposal {proposal_id} has no review rationale.")
        by_proposal[proposal_id] = decision
    proposal_ids = {proposal.get("proposal_id") for proposal in proposals}
    if set(by_proposal) != proposal_ids:
        pending = proposal_ids - set(by_proposal)
        extra = set(by_proposal) - proposal_ids
        details = []
        if pending:
            details.append(f"pending: {', '.join(sorted(pending))}")
        if extra:
            details.append(f"unknown: {', '.join(sorted(extra))}")
        raise ValueError(f"Every proposal must be reviewed ({'; '.join(details)}).")

    lessons = []
    rejected = []
    for proposal in proposals:
        decision = by_proposal[proposal["proposal_id"]]
        if decision["decision"] == "approved":
            lesson = decision.get("revised_lesson") or proposal["lesson"]
            lessons.append(
                {
                    "lesson_id": f"L{len(lessons) + 1}",
                    "human_approved": True,
                    "approved_by": reviewer,
                    "approval_basis": decision["reason"],
                    "recorded_at": decision["recorded_at"],
                    "raw_input": proposal["applies_to"],
                    "corrected_meaning": proposal["corrected_meaning"],
                    "lesson": lesson,
                    "applies_to": proposal["applies_to"],
                    "source_finding_ids": proposal["source_finding_ids"],
                }
            )
        else:
            rejected.append(
                {
                    "proposal_id": proposal["proposal_id"],
                    "source_finding_ids": proposal["source_finding_ids"],
                    "lesson": proposal["lesson"],
                    "applies_to": proposal["applies_to"],
                    "decision": "rejected",
                    "rejection_reason": decision["reason"],
                    "reviewer": reviewer,
                    "rejected_at": decision["recorded_at"],
                }
            )

    frozen = {
        "version": 3,
        "frozen": True,
        "frozen_at": frozen_at or _now(),
        "source_split": "dev",
        "heldout_read": False,
        "development_case_set_sha256": proposal_document["development_run"]["case_set_sha256"],
        "proposal_sha256": digest,
        "reviewer": reviewer,
        "review_complete": True,
        "lesson_generation_cost_usd": proposal_document.get("lesson_generation_cost_usd", 0),
        "lesson_generation_tokens": proposal_document.get("lesson_generation_tokens", 0),
        "development_run_cost_usd": proposal_document.get("development_run_cost_usd", 0),
        "lessons": lessons,
        "rejected_lessons": rejected,
    }
    canonical_lessons = json.dumps(lessons, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    frozen["sha256"] = hashlib.sha256(canonical_lessons.encode("utf-8")).hexdigest()
    return frozen


def validate_frozen_playbook(playbook: dict) -> None:
    if playbook.get("version") != 3 or playbook.get("frozen") is not True:
        raise ValueError("Version 3 playbooks must be explicitly frozen.")
    if playbook.get("source_split") != "dev" or playbook.get("heldout_read") is not False:
        raise ValueError("Version 3 playbooks must be built from development data only.")
    if playbook.get("review_complete") is not True or not str(playbook.get("reviewer", "")).strip():
        raise ValueError("Version 3 playbooks require a completed human review.")
    if not str(playbook.get("development_case_set_sha256", "")).strip():
        raise ValueError("Version 3 playbooks must record the development case-set digest.")
    lessons = playbook.get("lessons")
    if not isinstance(lessons, list) or any(
        not isinstance(lesson, dict)
        or lesson.get("human_approved") is not True
        or not str(lesson.get("approved_by", "")).strip()
        or not str(lesson.get("approval_basis", "")).strip()
        or not str(lesson.get("lesson", "")).strip()
        for lesson in lessons
    ):
        raise ValueError("Version 3 playbooks may contain only documented, human-approved lessons.")
    canonical_lessons = json.dumps(lessons, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical_lessons.encode("utf-8")).hexdigest()
    if playbook.get("sha256") != digest:
        raise ValueError("Version 3 playbook checksum does not match its approved lessons.")
