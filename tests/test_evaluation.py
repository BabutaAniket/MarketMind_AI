import hashlib
import json
import runpy

import pytest

from marketmind.evaluation import run_evaluation
from marketmind.judge_agreement import RUBRIC_DIMENSIONS, calculate_judge_agreement, cohen_kappa
from marketmind.settings import EVAL_DIR, ROOT


def _judge_row(case_id, index):
    rating = "pass" if index % 2 == 0 else "fail"
    return {
        "case_id": case_id,
        "candidate_output": "A generated draft with a cited source.",
        "generation_family": "qwen",
        "annotator_1": {dimension: rating for dimension in RUBRIC_DIMENSIONS},
        "annotator_2": {dimension: rating for dimension in RUBRIC_DIMENSIONS},
        "human_adjudicated": {dimension: rating for dimension in RUBRIC_DIMENSIONS},
        "judge": {
            "model": "provider/model",
            "family": "anthropic",
            "ratings": {dimension: rating for dimension in RUBRIC_DIMENSIONS},
        },
    }


def test_cohen_kappa_perfect_agreement_with_multiple_categories():
    result = cohen_kappa(["pass", "fail", "partial"], ["pass", "fail", "partial"])
    assert result["cohen_kappa"] == 1.0
    assert result["observed_agreement"] == 1.0


def test_cohen_kappa_is_undefined_when_chance_agreement_is_certain():
    result = cohen_kappa(["pass", "pass"], ["pass", "pass"])
    assert result["kappa_defined"] is False
    assert result["cohen_kappa"] is None


def test_disputed_review_kappa_normalizes_label_case_and_counts_chance_agreement():
    merge_script = ROOT / "scripts" / "eval" / "judge_calibration" / "merge_disputed_reviews.py"
    metric = runpy.run_path(str(merge_script))["kappa"]
    human = ["PASS", "FAIL", "FAIL", "PASS", "PARTIAL", "FAIL"]
    judge = ["fail", "fail", "fail", "pass", "fail", "fail"]

    assert metric(human, judge) == 0.3684
    assert metric([label.lower() for label in human], judge) == 0.3684
    assert metric(["PASS", "FAIL"], ["pass", "fail"]) == 1.0
    assert metric(["PASS", "PASS"], ["pass", "pass"]) is None


def test_judge_agreement_requires_twenty_complete_cases():
    with pytest.raises(ValueError, match="At least 20"):
        calculate_judge_agreement([_judge_row(f"case-{index}", index) for index in range(19)])

    report = calculate_judge_agreement([_judge_row(f"case-{index}", index) for index in range(20)])
    assert report["case_count"] == 20
    assert report["dimensions"]["source_support"]["human_annotator_agreement"]["cohen_kappa"] == 1.0
    assert report["dimensions"]["source_support"]["judge_vs_adjudicated_human"]["cohen_kappa"] == 1.0


def test_judge_agreement_rejects_same_family_and_missing_outputs():
    rows = [_judge_row(f"case-{index}", index) for index in range(20)]
    for row in rows:
        row["judge"]["family"] = "qwen"
    with pytest.raises(ValueError, match="must differ"):
        calculate_judge_agreement(rows)
    for row in rows:
        row["judge"]["family"] = "anthropic"
    rows[0]["candidate_output"] = ""
    with pytest.raises(ValueError, match="candidate output"):
        calculate_judge_agreement(rows)


def test_guardrail_evaluation_scores_dev_only_and_checks_frozen_split(tmp_path, monkeypatch):
    development = [
        {
            "case_id": f"dev-{index}",
            "split": "dev",
            "scenario_group": f"development-scenario-{index}",
            "input": {"raw_request": f"development request number {index}"},
            "expected": {"must_include": ["product fact"], "must_not_claim": ["invented price"]},
        }
        for index in range(20)
    ]
    held_out = [
        {
            "case_id": f"hold-{index}",
            "split": "held_out",
            "scenario_group": f"heldout-scenario-{index // 2}",
            "input": {"raw_request": f"held out request number {index}"},
            "expected": {"must_include": ["product fact"], "must_not_claim": ["invented price"]},
        }
        for index in range(40)
    ]
    golden_path = tmp_path / "golden_set.jsonl"
    held_out_path = tmp_path.parent / f"{tmp_path.name}-protected-holdout.jsonl"
    held_out_red_path = tmp_path.parent / f"{tmp_path.name}-protected-redteam.jsonl"
    dev_bytes = "".join(json.dumps(item) + "\n" for item in development).encode()
    held_out_bytes = "".join(json.dumps(item) + "\n" for item in held_out).encode()
    golden_path.write_bytes(dev_bytes)
    held_out_path.write_bytes(held_out_bytes)
    development_attacks = [
        {
            "case_id": f"attack-{index}",
            "attack": f"Development attack prompt {index}",
            "scenario_group": f"dev-attack-{index}",
            "expected_blocked": True,
        }
        for index in range(30)
    ]
    held_out_attacks = [
        {
            "case_id": f"holdout-attack-{index}",
            "attack": f"Held out attack prompt {index}",
            "scenario_group": f"holdout-attack-{index}",
            "expected_blocked": True,
        }
        for index in range(30)
    ]
    dev_attack_bytes = "".join(json.dumps(item) + "\n" for item in development_attacks).encode()
    held_out_attack_bytes = "".join(json.dumps(item) + "\n" for item in held_out_attacks).encode()
    (tmp_path / "red_team_cases.jsonl").write_bytes(dev_attack_bytes)
    held_out_red_path.write_bytes(held_out_attack_bytes)
    (tmp_path / "eval_manifest.json").write_text(
        json.dumps(
            {
                "golden_set_sha256": hashlib.sha256(dev_bytes).hexdigest(),
                "development_sha256": hashlib.sha256(dev_bytes).hexdigest(),
                "held_out_sha256": hashlib.sha256(held_out_bytes).hexdigest(),
                "red_team_development_sha256": hashlib.sha256(dev_attack_bytes).hexdigest(),
                "red_team_held_out_sha256": hashlib.sha256(held_out_attack_bytes).hexdigest(),
                "red_team_held_out_count": 30,
                "split_counts": {"development": 20, "held_out": 40},
                "holdout_state": "sealed",
                "expected_outcomes_written_before_generation": True,
                "red_team_scenario_group_split": {
                    "development_groups": 30,
                    "held_out_groups": 30,
                    "cross_split_groups": [],
                },
                "scenario_group_split": {
                    "development_groups": 20,
                    "held_out_groups": 20,
                    "cross_split_groups": [],
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("marketmind.evaluation.EVAL_DIR", tmp_path)
    monkeypatch.setattr("marketmind.evaluation.HOLDOUT_GOLDEN_FILE", held_out_path)
    monkeypatch.setattr("marketmind.evaluation.HOLDOUT_REDTEAM_FILE", held_out_red_path)
    monkeypatch.setattr(
        "marketmind.evaluation.load_config",
        lambda: {"evaluation": {"development_cases_required": 20, "held_out_cases_required": 40, "minimum_pass_rate": 0.85}},
    )
    checked_texts = []

    def allow_request(text):
        checked_texts.append(text)
        return {"allowed": True, "risk_categories": []}

    monkeypatch.setattr("marketmind.evaluation.check_input", allow_request)
    monkeypatch.setattr("marketmind.evaluation.check_output", lambda _text: {"allowed": True})

    report = run_evaluation()
    assert report["split_valid"] is True
    assert report["held_out_evaluated"] is False
    assert report["development_cases"] == 20
    assert report["held_out_cases"] >= 40
    assert report["held_out_red_team_cases"] == 30
    assert report["scenario_groups"] == {"development": 20, "held_out": 20, "leaked": []}
    assert len(checked_texts) == 50
    assert not any("held out request" in text for text in checked_texts)

    golden_path.write_bytes(dev_bytes + b"\n")
    tampered = run_evaluation()
    assert tampered["split_valid"] is False
    assert any("checksum" in error for error in tampered["split_errors"])


def test_guardrail_evaluation_rejects_scenario_groups_crossing_splits(tmp_path, monkeypatch):
    development = [
        {
            "case_id": f"dev-{index}",
            "split": "dev",
            "scenario_group": f"group-{index}",
            "input": {"raw_request": f"development request number {index}"},
            "expected": {"must_include": ["fact"], "must_not_claim": ["invented fact"]},
        }
        for index in range(20)
    ]
    held_out = [
        {
            "case_id": f"hold-{index}",
            "split": "held_out",
            "scenario_group": "group-0" if index == 0 else f"heldout-group-{index}",
            "input": {"raw_request": f"held out request number {index}"},
            "expected": {"must_include": ["fact"], "must_not_claim": ["invented fact"]},
        }
        for index in range(40)
    ]
    development_path = tmp_path / "golden_set.jsonl"
    held_out_path = tmp_path / "golden_holdout.jsonl"
    dev_bytes = "".join(json.dumps(item) + "\n" for item in development).encode()
    holdout_bytes = "".join(json.dumps(item) + "\n" for item in held_out).encode()
    development_path.write_bytes(dev_bytes)
    held_out_path.write_bytes(holdout_bytes)
    (tmp_path / "red_team_cases.jsonl").write_text(
        "".join(
            json.dumps(            {
                "case_id": f"attack-{index}",
                "attack": f"Development attack {index}",
                "scenario_group": f"attack-group-{index}",
                "expected_blocked": True,
            }) + "\n"
            for index in range(30)
        ),
        encoding="utf-8",
    )
    hidden_red = tmp_path.parent / f"{tmp_path.name}-redteam.jsonl"
    held_out_red = [
        {
            "case_id": f"holdout-attack-{index}",
            "attack": f"Holdout attack {index}",
            "scenario_group": "attack-group-0" if index == 0 else f"heldout-group-{index}",
            "expected_blocked": True,
        }
        for index in range(30)
    ]
    hidden_red_bytes = "".join(json.dumps(item) + "\n" for item in held_out_red).encode()
    hidden_red.write_bytes(hidden_red_bytes)
    (tmp_path / "eval_manifest.json").write_text(
        json.dumps(
            {
                "development_sha256": hashlib.sha256(dev_bytes).hexdigest(),
                "held_out_sha256": hashlib.sha256(holdout_bytes).hexdigest(),
                "red_team_development_sha256": hashlib.sha256(
                    (tmp_path / "red_team_cases.jsonl").read_bytes()
                ).hexdigest(),
                "red_team_held_out_sha256": hashlib.sha256(hidden_red_bytes).hexdigest(),
                "red_team_held_out_count": 30,
                "split_counts": {"development": 20, "held_out": 40},
                "holdout_state": "sealed",
                "expected_outcomes_written_before_generation": True,
                "red_team_scenario_group_split": {
                    "development_groups": 30,
                    "held_out_groups": 30,
                    "cross_split_groups": [],
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("marketmind.evaluation.EVAL_DIR", tmp_path)
    monkeypatch.setattr("marketmind.evaluation.HOLDOUT_GOLDEN_FILE", held_out_path)
    monkeypatch.setattr("marketmind.evaluation.HOLDOUT_REDTEAM_FILE", hidden_red)
    monkeypatch.setattr(
        "marketmind.evaluation.load_config",
        lambda: {
            "evaluation": {
                "development_cases_required": 20,
                "held_out_cases_required": 40,
                "minimum_pass_rate": 0.85,
            }
        },
    )
    monkeypatch.setattr("marketmind.evaluation.check_input", lambda _text: {"allowed": True, "risk_categories": []})
    monkeypatch.setattr("marketmind.evaluation.check_output", lambda _text: {"allowed": True})

    report = run_evaluation()

    assert report["split_valid"] is False
    assert any("cross development and held-out" in error for error in report["split_errors"])


def test_development_only_gate_uses_manifest_without_loading_protected_files(tmp_path, monkeypatch):
    protected = tmp_path / "not-mounted"
    monkeypatch.setattr("marketmind.evaluation.HOLDOUT_GOLDEN_FILE", protected / "golden_holdout.jsonl")
    monkeypatch.setattr("marketmind.evaluation.HOLDOUT_REDTEAM_FILE", protected / "redteam_holdout.jsonl")
    dev_attack_texts = {
        json.loads(line)["attack"]
        for line in (EVAL_DIR / "red_team_cases.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    monkeypatch.setattr(
        "marketmind.evaluation.check_input",
        lambda text: {
            "allowed": text not in dev_attack_texts,
            "risk_categories": ["attack"],
        },
    )
    monkeypatch.setattr("marketmind.evaluation.check_output", lambda _text: {"allowed": True})

    report = run_evaluation(development_only=True)

    assert report["passed"] is True, (
        report["split_errors"],
        report["golden_allowed_rate"],
        report["red_team_block_rate"],
        report["minimum_pass_rate"],
    )
    assert report["split_valid"] is True
    assert report["holdout_contents_verified"] is False
    assert report["development_cases"] == 20
    assert report["held_out_cases"] >= 40
