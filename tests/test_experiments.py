from marketmind.claim_support import support_report
from marketmind.experiments import percentile, summarise

EVIDENCE = [
    {"chunk_id": "a", "text": "Tasks, owners, due dates and status are shown on one shared board."},
    {"chunk_id": "b", "text": "Request a guided product walkthrough."},
]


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


def test_percentile_uses_nearest_rank():
    assert percentile([1, 2, 3, 4, 100], 0.95) == 100
    assert percentile([], 0.5) == 0.0
