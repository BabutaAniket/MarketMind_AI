import json

import pytest
from scripts.review_playbook import review_proposals

from marketmind.reflection import (
    build_proposal_document,
    collect_findings,
    freeze_playbook,
    new_review_record,
    record_review_decision,
    validate_frozen_playbook,
    validate_reflections,
)
from marketmind.settings import PROMPTS_FILE


def _development_run():
    finding = {
        "finding_id": "dev_01:source_support",
        "case_id": "dev_01",
        "source": "judge",
        "lesson_eligible": True,
        "dimension": "source_support",
        "rating": "fail",
        "evidence": "A factual claim was not supported by the cited passage.",
    }
    reflections = [
        {
            "finding_id": finding["finding_id"],
            "lesson": "Omit factual claims that the cited source does not support.",
            "applies_to": "When drafting claims tied to company evidence.",
            "corrected_meaning": "Use only claims supported by the cited passage.",
            "reflection_reason": "This corrects the observed unsupported claim without adding product facts.",
        }
    ]
    record = {
        "experiment": "PLAYBOOK_DEV_REFLEXION_V3",
        "condition": "dev_team_run",
        "repeat": 1,
        "case_set_sha256": "dev-digest",
        "case_ids": ["dev_01"],
    }
    return record, [finding], reflections


def _proposal_document():
    record, findings, reflections = _development_run()
    return build_proposal_document(
        record,
        findings,
        reflections,
        reflection_model="test/local-model",
        generated_at="2026-12-01T00:00:00+00:00",
    )


def test_collect_findings_excludes_runtime_errors_from_lesson_candidates():
    findings = collect_findings(
        [
            {"case_id": "dev_01", "status": "model_error", "error": "Provider unavailable", "judge": None},
            {
                "case_id": "dev_02",
                "judge": {
                    "ratings": {"task_success": "pass", "source_support": "fail"},
                    "reasons": {"source_support": "One factual claim lacks evidence."},
                },
                "checks": {"unsupported_claims": 1},
            },
        ]
    )

    assert findings[0]["lesson_eligible"] is False
    assert [item["finding_id"] for item in findings if item["lesson_eligible"]] == [
        "dev_02:source_support",
        "dev_02:unsupported_claims",
    ]


def test_reflections_must_account_for_every_eligible_development_finding():
    record, findings, reflections = _development_run()

    assert validate_reflections(findings, reflections) == reflections
    with pytest.raises(ValueError, match="omitted development findings"):
        validate_reflections(findings, [])
    with pytest.raises(ValueError, match="unknown or ineligible"):
        validate_reflections(findings, [{**reflections[0], "finding_id": "heldout_01:source_support"}])


def test_strategy_prompt_respects_the_observed_schema_length_limit():
    prompts = json.loads(PROMPTS_FILE.read_text(encoding="utf-8"))
    constraints = prompts["strategy_specialist"]["constraints"]

    assert any("angle and audience_message each within 500 characters" in item for item in constraints)


def test_proposals_are_pending_until_a_person_records_a_decision():
    document = _proposal_document()
    assert document["source_split"] == "dev"
    assert document["heldout_read"] is False
    assert document["proposals"][0]["human_approved"] is False
    assert document["review_status"] == "pending"


def test_freeze_requires_review_of_every_proposal_and_keeps_rejection_reason():
    document = _proposal_document()
    review = new_review_record(document, "reviewer-1", created_at="2026-12-01T00:00:00+00:00")
    with pytest.raises(ValueError, match="Every proposal must be reviewed"):
        freeze_playbook(document, review)

    review = record_review_decision(
        review,
        document["proposals"][0],
        decision="rejected",
        reason="Too broad to apply reliably across the stated situations.",
        reviewer="reviewer-1",
        recorded_at="2026-12-01T00:01:00+00:00",
    )
    frozen = freeze_playbook(document, review, frozen_at="2026-12-01T00:02:00+00:00")

    assert frozen["frozen"] is True
    assert frozen["lessons"] == []
    assert frozen["rejected_lessons"][0]["rejection_reason"] == (
        "Too broad to apply reliably across the stated situations."
    )
    validate_frozen_playbook(frozen)


def test_approved_revised_lesson_is_the_only_one_added_to_playbook():
    document = _proposal_document()
    review = new_review_record(document, "reviewer-1")
    review = record_review_decision(
        review,
        document["proposals"][0],
        decision="approved",
        reason="The revision is specific, evidence-focused, and reusable.",
        reviewer="reviewer-1",
        revised_lesson="Use a factual claim only when its cited passage supports it.",
    )
    frozen = freeze_playbook(document, review)

    assert len(frozen["lessons"]) == 1
    assert frozen["lessons"][0]["human_approved"] is True
    assert frozen["lessons"][0]["approved_by"] == "reviewer-1"
    assert frozen["lessons"][0]["lesson"] == "Use a factual claim only when its cited passage supports it."
    assert frozen["rejected_lessons"] == []
    validate_frozen_playbook(frozen)
    frozen["lessons"][0]["lesson"] = "Changed after freeze."
    with pytest.raises(ValueError, match="checksum"):
        validate_frozen_playbook(frozen)


def test_holdout_derived_proposals_cannot_be_frozen():
    document = _proposal_document()
    document["source_split"] = "held_out"
    review = new_review_record(_proposal_document(), "reviewer-1")
    with pytest.raises(ValueError, match="development-only"):
        freeze_playbook(document, review)


def test_review_rationale_is_mandatory():
    document = _proposal_document()
    review = new_review_record(document, "reviewer-1")
    with pytest.raises(ValueError, match="reason is required"):
        record_review_decision(
            review,
            document["proposals"][0],
            decision="rejected",
            reason=" ",
            reviewer="reviewer-1",
        )


def test_review_cli_records_a_real_rejection_reason_and_freezes_without_it(tmp_path, capsys):
    proposal_path = tmp_path / "reflection_proposals_v3.json"
    proposal_path.write_text(json.dumps(_proposal_document()), encoding="utf-8")
    responses = iter(["r", "Too broad for the evidence and likely to overgeneralize."])

    frozen = review_proposals(proposal_path, "human-reviewer", input_fn=lambda _prompt: next(responses))

    assert frozen is not None
    assert frozen["lessons"] == []
    assert frozen["rejected_lessons"][0]["rejection_reason"] == (
        "Too broad for the evidence and likely to overgeneralize."
    )
    assert "Frozen 0 approved lessons; recorded 1 rejected lessons" in capsys.readouterr().out


def test_review_cli_will_not_freeze_until_every_proposal_has_a_decision(tmp_path):
    proposal_path = tmp_path / "reflection_proposals_v3.json"
    proposal_path.write_text(json.dumps(_proposal_document()), encoding="utf-8")
    responses = iter(["q"])

    result = review_proposals(proposal_path, "human-reviewer", input_fn=lambda _prompt: next(responses))

    assert result is None
    assert not (tmp_path / "playbook_v3.json").exists()
