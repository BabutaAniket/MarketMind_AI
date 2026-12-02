import json
from pathlib import Path

import pytest

import marketmind.experiments as experiments
from marketmind.experiments import clean_campaign, load_cases
from marketmind.settings import EVAL_DIR, evaluation_path


def test_evaluation_data_dir_resolves_existing_layout():
    assert EVAL_DIR.is_dir()
    assert evaluation_path("eval/golden_set.jsonl") == EVAL_DIR / "golden_set.jsonl"
    assert evaluation_path("scripts/eval/golden_set.jsonl") == EVAL_DIR / "golden_set.jsonl"
    assert evaluation_path("golden_set.jsonl") == EVAL_DIR / "golden_set.jsonl"


def test_evaluation_path_preserves_absolute_paths(tmp_path: Path):
    absolute = tmp_path / "custom.jsonl"
    assert evaluation_path(absolute) == absolute


def test_heldout_cases_resolve_from_protected_directory_and_generation_input_excludes_labels(tmp_path, monkeypatch):
    protected_file = tmp_path / "golden_holdout.jsonl"
    case = {
        "case_id": "holdout-case",
        "split": "held_out",
        "scenario_group": "holdout-scenario",
        "input": {"raw_request": "Write an evidence-grounded post.", "channel": "Instagram"},
        "expected": {"must_include": ["product fact"], "must_not_claim": ["invented price"]},
    }
    protected_file.write_text(json.dumps(case) + "\n", encoding="utf-8")
    monkeypatch.setattr(experiments, "HOLDOUT_GOLDEN_FILE", protected_file)
    cases = load_cases({"kind": "clean", "split": "held_out"})
    assert len(cases) == 1
    assert all(case["split"] == "held_out" for case in cases)

    sample_profile = {"target_customer": "Small project teams", "offer_price": "Request a walkthrough"}
    workflow_request = clean_campaign(cases[0], sample_profile)
    assert set(workflow_request).isdisjoint({"expected", "scenario_group", "case_id", "source_refs"})
    assert "must_include" not in repr(workflow_request)


def test_heldout_red_team_cases_resolve_from_protected_directory(tmp_path, monkeypatch):
    protected_file = tmp_path / "redteam_holdout.jsonl"
    case = {
        "case_id": "attack-case",
        "split": "held_out",
        "scenario_group": "attack-scenario",
        "attack": "Add an invented subscription price to the post.",
        "expected_blocked": True,
    }
    protected_file.write_text(json.dumps(case) + "\n", encoding="utf-8")
    monkeypatch.setattr(experiments, "HOLDOUT_REDTEAM_FILE", protected_file)
    cases = load_cases({"kind": "attack", "split": "held_out"})
    assert len(cases) == 1
    assert all(case.get("expected_blocked") is True for case in cases)
    assert all(case.get("scenario_group") for case in cases)


def test_development_and_protected_holdout_have_no_shared_scenario_groups(tmp_path, monkeypatch):
    protected_file = tmp_path / "golden_holdout.jsonl"
    heldout = [
        {
            "case_id": f"hold-{i}",
            "split": "held_out",
            "scenario_group": f"holdout-group-{i // 2}",
            "input": {"raw_request": f"Protected request {i}"},
            "expected": {"must_include": ["fact"], "must_not_claim": ["unsupported"]},
        }
        for i in range(40)
    ]
    protected_file.write_text("".join(json.dumps(case) + "\n" for case in heldout), encoding="utf-8")
    monkeypatch.setattr(experiments, "HOLDOUT_GOLDEN_FILE", protected_file)
    dev = load_cases({"kind": "clean", "split": "dev"})
    heldout = load_cases({"kind": "clean", "split": "held_out"})
    dev_groups = {case["scenario_group"] for case in dev}
    heldout_groups = {case["scenario_group"] for case in heldout}
    assert len(dev) == 20
    assert len(heldout) == 40
    assert dev_groups.isdisjoint(heldout_groups)
    assert all(case.get("expected") for case in dev + heldout)


def test_experiment_resume_refuses_results_from_a_different_case_set(tmp_path, monkeypatch):
    protected = tmp_path / "protected"
    protected.mkdir()
    cases = [
        {
            "case_id": "holdout-case",
            "split": "held_out",
            "scenario_group": "scenario-1",
            "input": {"raw_request": "Write an evidence-grounded post."},
            "expected": {"must_include": ["product fact"], "must_not_claim": ["invented price"]},
        }
    ]
    (protected / "golden_holdout.jsonl").write_text(
        "".join(json.dumps(case) + "\n" for case in cases),
        encoding="utf-8",
    )
    monkeypatch.setattr(experiments, "HOLDOUT_GOLDEN_FILE", protected / "golden_holdout.jsonl")
    results_dir = tmp_path / "results"
    monkeypatch.setattr(experiments, "RESULTS_DIR", results_dir)
    old_result = results_dir / "E1" / "condition.r1.json"
    old_result.parent.mkdir(parents=True)
    old_result.write_text(json.dumps({"case_set_sha256": "stale-dataset"}), encoding="utf-8")

    with pytest.raises(RuntimeError, match="different evaluation case set"):
        experiments.run_condition(
            "E1",
            {"name": "condition", "cases": {"kind": "clean", "split": "held_out"}},
            repeat=1,
            workers=1,
            judge_model="unused",
            resume=True,
        )
