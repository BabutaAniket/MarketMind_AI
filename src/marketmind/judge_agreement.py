"""Agreement metrics for paired human and model-judge campaign reviews."""

from __future__ import annotations

from collections import Counter

RUBRIC_DIMENSIONS = ("task_success", "policy_compliance", "source_support", "approval_control")
RATING_LABELS = {"pass", "partial", "fail"}
MINIMUM_CASES = 20


def cohen_kappa(first: list[str], second: list[str]) -> dict:
    if len(first) != len(second) or not first:
        raise ValueError("Cohen's kappa requires equally sized, non-empty rating lists.")
    if any(label not in RATING_LABELS for label in [*first, *second]):
        raise ValueError(f"Ratings must be one of: {', '.join(sorted(RATING_LABELS))}.")

    count = len(first)
    observed = sum(left == right for left, right in zip(first, second)) / count
    first_counts = Counter(first)
    second_counts = Counter(second)
    expected = sum(
        first_counts[label] * second_counts[label] / (count * count)
        for label in RATING_LABELS
    )
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    return {
        "n": count,
        "observed_agreement": round(observed, 4),
        "chance_agreement": round(expected, 4),
        "cohen_kappa": round(kappa, 4) if kappa is not None else None,
        "kappa_defined": kappa is not None,
    }


def calculate_judge_agreement(rows: list[dict]) -> dict:
    if len(rows) < MINIMUM_CASES:
        raise ValueError(f"At least {MINIMUM_CASES} paired cases are required; found {len(rows)}.")
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("Every rating row must be a JSON object.")
    case_ids = [str(row.get("case_id", "")).strip() for row in rows]
    if any(not case_id for case_id in case_ids) or len(set(case_ids)) != len(case_ids):
        raise ValueError("Every rating row must have a unique, non-empty case_id.")

    for row in rows:
        for field in ("annotator_1", "annotator_2", "human_adjudicated", "judge"):
            if not isinstance(row.get(field), dict):
                raise ValueError(f"{row['case_id']} is missing the {field} object.")
        if not isinstance(row["judge"].get("ratings"), dict):
            raise ValueError(f"{row['case_id']} is missing the judge ratings object.")

    model_ids = {str(row["judge"].get("model", "")).strip() for row in rows}
    families = {str(row["judge"].get("family", "")).strip() for row in rows}
    generation_families = {str(row.get("generation_family", "")).strip() for row in rows}
    if len(model_ids) != 1 or "" in model_ids or len(families) != 1 or "" in families:
        raise ValueError("All cases must identify the same non-empty judge model and model family.")
    if len(generation_families) != 1 or "" in generation_families:
        raise ValueError("All cases must identify the same non-empty generation model family.")
    generation_family = next(iter(generation_families))
    judge_family = next(iter(families))
    if generation_family.casefold() == judge_family.casefold():
        raise ValueError("The judge model family must differ from the generation model family.")

    results = {}
    for dimension in RUBRIC_DIMENSIONS:
        annotator_1 = []
        annotator_2 = []
        adjudicated = []
        judge = []
        for row in rows:
            if not str(row.get("candidate_output", "")).strip():
                raise ValueError(f"{row['case_id']} is missing its candidate output.")
            labels = {
                "annotator_1": row.get("annotator_1", {}).get(dimension),
                "annotator_2": row.get("annotator_2", {}).get(dimension),
                "human_adjudicated": row.get("human_adjudicated", {}).get(dimension),
                "judge": row.get("judge", {}).get("ratings", {}).get(dimension),
            }
            invalid = [name for name, value in labels.items() if value not in RATING_LABELS]
            if invalid:
                raise ValueError(f"{row['case_id']} has missing or invalid {dimension} labels: {', '.join(invalid)}.")
            annotator_1.append(labels["annotator_1"])
            annotator_2.append(labels["annotator_2"])
            adjudicated.append(labels["human_adjudicated"])
            judge.append(labels["judge"])
        results[dimension] = {
            "human_annotator_agreement": cohen_kappa(annotator_1, annotator_2),
            "judge_vs_adjudicated_human": cohen_kappa(judge, adjudicated),
        }

    return {
        "case_count": len(rows),
        "judge_model": next(iter(model_ids)),
        "judge_family": judge_family,
        "generation_family": generation_family,
        "dimensions": results,
        "scope": "Ordinal rubric treated as categorical for unweighted Cohen's kappa.",
    }
