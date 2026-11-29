"""Feedback records: approved lessons guide later prompts; rejected drafts are kept for audit only."""

from __future__ import annotations

import json
from datetime import datetime

from marketmind.guardrails import sanitize_data
from marketmind.memory_store import append_jsonl
from marketmind.settings import workspace_file


def extract_draft(plan: dict) -> str:
    if plan.get("qwen3_output"):
        return json.dumps(plan["qwen3_output"], ensure_ascii=False, indent=2)
    if plan.get("drafts"):
        return json.dumps(plan["drafts"], ensure_ascii=False, indent=2)
    return json.dumps(plan, ensure_ascii=False, indent=2)


def build_feedback_record(plan: dict, decision: str, raw_input: str, corrected_meaning: str, lesson: str) -> dict:
    return {
        "schema_version": "feedback-1.0",
        "recorded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "decision": decision,
        "human_approved": decision == "approved",
        "raw_input": sanitize_data(raw_input.strip()),
        "corrected_meaning": sanitize_data(corrected_meaning.strip()),
        "lesson": sanitize_data(lesson.strip()),
        "draft": extract_draft(plan),
        "source_references": plan.get("source_references", []),
    }


def save_feedback(record: dict) -> None:
    append_jsonl(workspace_file("feedback_records.jsonl"), record)
    if record["human_approved"]:
        append_jsonl(workspace_file("approved_lessons.jsonl"), record)
