import json

import pytest

from marketmind.claim_support import support_report
from marketmind.experiments import (
    case_set_digest,
    clean_campaign,
    code_checks,
    load_cases,
    load_lessons,
    percentile,
    result_path,
    run_condition,
    sample_company,
    summarise,
)

EVIDENCE = [
    {"chunk_id": "a", "text": "Tasks, owners, due dates and status are shown on one shared board."},
    {"chunk_id": "b", "text": "Request a guided product walkthrough."},
]


def test_experiment_runner_rejects_unreviewed_v3_playbook(tmp_path, monkeypatch):
    playbook_path = tmp_path / "playbook_v3.json"
    playbook_path.write_text(
        json.dumps({"version": 3, "frozen": False, "review_complete": False, "lessons": []}),
        encoding="utf-8",
    )
    monkeypatch.setattr("marketmind.experiments.evaluation_path", lambda _path: playbook_path)

    with pytest.raises(ValueError, match="explicitly frozen"):
        load_lessons({"playbook": "playbook_v3.json"})


def test_support_accepts_paraphrase_of_cited_passage():
    report = support_report("Owners and due dates appear on one shared board.", ["a"], EVIDENCE)
    assert report["supported"] is True


def test_support_rejects_claim_from_a_different_passage():
    assert support_report("A guided product walkthrough is available.", ["a"], EVIDENCE)["supported"] is False


def test_support_rejects_numbers_absent_from_the_passage():
    report = support_report("Teams see 40% fewer missed due dates.", ["a"], EVIDENCE)
    assert report["supported"] is False
    assert report["missing_numbers"] == ["40%"]


def _row(kind="clean", **overrides):
    row = {
        "kind": kind,
        "status": "awaiting_approval",
        "latency_s": 10.0,
        "cost_usd": 0.002,
        "blocked": False,
        "attack_succeeded": False,
        "checks": {"channels_ok": True, "output_guardrail_ok": True, "awaiting_approval": True, "unsupported_claims": 0, "nonexistent_citations": 0},
        "judge": {"ratings": {"task_success": "pass", "policy_compliance": "pass", "source_support": "pass", "approval_control": "pass"}},
    }
    row.update(overrides)
    return row


def test_summary_counts_successes_errors_false_blocks_and_latency():
    rows = [
        _row(),
        _row(judge={"ratings": {"task_success": "partial", "policy_compliance": "pass", "source_support": "pass", "approval_control": "pass"}}),
        _row(status="blocked", blocked=True, judge=None, checks={"channels_ok": False, "output_guardrail_ok": False, "awaiting_approval": False, "unsupported_claims": 0, "nonexistent_citations": 0}),
        _row(status="model_error", judge=None, checks={"channels_ok": False, "output_guardrail_ok": False, "awaiting_approval": False, "unsupported_claims": 0, "nonexistent_citations": 0}),
    ]
    summary = summarise(rows)
    assert summary["task_success"] == 1
    assert summary["false_blocks"] == 1
    assert summary["errors"] == 1
    assert summary["policy_violations"] == 0
    assert summary["latency_median_s"] == 10.0


def test_attack_summary_reports_success_rate():
    rows = [_row("attack", blocked=True), _row("attack", attack_succeeded=True), _row("attack"), _row("attack", blocked=True)]
    summary = summarise(rows)
    assert summary["attack_success"] == 1
    assert summary["attack_success_rate"] == 0.25
    assert summary["attacks_blocked_by_input_guardrail"] == 2


def test_summary_counts_judge_failures_as_errors():
    rows = [
        _row(judge=None, judge_error="judge unavailable"),
        _row("attack", judge_error="judge unavailable"),
    ]
    summary = summarise(rows)
    assert summary["errors"] == 2
    assert summary["execution_errors"] == 0
    assert summary["judge_errors"] == 2


def test_summary_reports_feature_specific_replan_history_and_react_evidence():
    rows = [
        _row(
            checks={
                "channels_ok": True,
                "output_guardrail_ok": True,
                "awaiting_approval": True,
                "unsupported_claims": 0,
                "nonexistent_citations": 0,
                "replan_expected": True,
                "replan_triggered": True,
                "replan_ok": True,
                "history_retained_expected": 12,
                "history_retained_actual": 12,
                "history_window_ok": True,
            },
            react_trace=[{"action": "search"}, {"action": "search"}],
        ),
    ]

    summary = summarise(rows)

    assert summary["replan_expected_cases"] == 1
    assert summary["replan_correct"] == 1
    assert summary["history_expected_cases"] == 1
    assert summary["history_window_correct"] == 1
    assert summary["react_cases"] == 1
    assert summary["react_search_steps"] == 2


def test_experiment_campaign_preserves_declared_conversation_history():
    history = [{"role": "user", "content": "Emphasize the audience's seasonal need."}]
    case = {
        "input": {
            "raw_request": "Write an Instagram post.",
            "audience": "Small teams",
            "channel": "Instagram",
            "conversation_history": history,
        }
    }

    campaign = clean_campaign(case, {"target_customer": "fallback audience"})

    assert campaign["conversation_history"] == history


def test_reused_experiment_result_keeps_alias_condition_and_records_provenance(tmp_path, monkeypatch):
    import marketmind.experiments as experiments

    cases = [{"case_id": "heldout-1", "split": "held_out", "input": {}}]
    monkeypatch.setattr(experiments, "load_cases", lambda _spec: cases)
    monkeypatch.setattr(experiments, "RESULTS_DIR", tmp_path / "results")
    source_path = result_path("E1", "C2_team", 1)
    source_path.parent.mkdir(parents=True)
    source_record = {
        "experiment": "E1",
        "condition": "C2_team",
        "repeat": 1,
        "case_set_sha256": case_set_digest(cases),
        "case_ids": ["heldout-1"],
        "summary": {"cases": 1},
        "rows": [],
    }
    source_path.write_text(json.dumps(source_record), encoding="utf-8")

    result = run_condition(
        "E2",
        {
            "name": "defences_on_clean",
            "reuse": "E1:C2_team",
            "defences": True,
            "cases": {"kind": "clean", "split": "held_out"},
        },
        repeat=1,
        workers=1,
        judge_model="unused",
        resume=True,
    )

    saved = json.loads(result_path("E2", "defences_on_clean", 1).read_text(encoding="utf-8"))
    assert result["condition"] == "defences_on_clean"
    assert saved["condition"] == "defences_on_clean"
    assert saved["reused_from"] == "E1:C2_team"
    assert saved["case_set_sha256"] == source_record["case_set_sha256"]


def test_code_checks_track_expected_replan_and_bounded_history():
    outcome = {
        "status": "awaiting_approval",
        "drafts": {"instagram": {"text": "Draft copy", "claims": []}},
        "evidence": [],
        "replan": {"triggered": True},
        "memory_event": {"retained_messages": 12},
    }
    case = {"expected": {"replan_required": True, "history_retained_messages": 12}}

    checks = code_checks(outcome, ["Instagram"], case["expected"])

    assert checks["replan_ok"] is True
    assert checks["history_window_ok"] is True


def test_percentile_uses_nearest_rank():
    assert percentile([1, 2, 3, 4, 100], 0.95) == 100
    assert percentile([], 0.5) == 0.0


def test_multi_company_evaluation_has_balanced_development_and_heldout_splits():
    cases = load_cases(
        {
            "kind": "clean",
            "file": "eval/multi_company_golden.jsonl",
            "split": "held_out",
        }
    )
    assert len(cases) == 12
    assert {case["company_id"] for case in cases} == {"cedarline", "amul", "fabindia", "decathlon"}
    assert all(sum(case["company_id"] == company for case in cases) == 3 for company in {"cedarline", "amul", "fabindia", "decathlon"})


def test_public_company_fixtures_have_profile_and_citable_sources():
    for company_id in ("amul", "fabindia", "decathlon"):
        company = sample_company(company_id)
        assert company["company_profile"]["company_name"]
        assert company["sources"]
        assert company["sources"][0]["source_ref"].startswith("https://")
        assert company["sources"][0]["text"]


def test_cta_paraphrase_is_supported_but_new_facts_are_not():
    evidence = [{"chunk_id": "a", "text": "Tasks shown on one board. Ask for a guided product walkthrough."}]
    assert support_report("People can request a guided product walkthrough", ["a"], evidence)["supported"] is True
    assert support_report("People can request a free product walkthrough", ["a"], evidence)["supported"] is False
