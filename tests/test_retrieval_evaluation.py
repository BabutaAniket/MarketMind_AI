import json
from pathlib import Path

import marketmind.retrieval_evaluation as retrieval_evaluation
from marketmind.retrieval import build_chunks
from marketmind.settings import EVAL_DIR

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_FILE = EVAL_DIR / "retrieval_golden_all_samples.jsonl"


def _golden_rows():
    return [
        json.loads(line)
        for line in GOLDEN_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_all_sample_retrieval_cases_cover_each_fixture_and_valid_passages():
    rows = _golden_rows()
    assert len(rows) == 72
    assert len({row["query_id"] for row in rows}) == len(rows)

    for company_id, filename in retrieval_evaluation.ALL_SAMPLE_COMPANIES.items():
        company_rows = [row for row in rows if row["company_id"] == company_id]
        assert len(company_rows) == 12
        knowledge = json.loads((ROOT / "data" / "sample" / filename).read_text(encoding="utf-8"))
        available_ids = {chunk["chunk_id"] for chunk in build_chunks(knowledge)}
        for row in company_rows:
            assert row["expected_chunk_ids"]
            assert set(row["expected_chunk_ids"]) <= available_ids


def test_all_sample_evaluation_reports_balanced_company_results(monkeypatch):
    monkeypatch.setattr(
        retrieval_evaluation,
        "search_index_baseline",
        lambda index, query, top_k: [{"chunk_id": item["chunk_id"]} for item in index["chunks"][:top_k]],
    )
    monkeypatch.setattr(
        retrieval_evaluation,
        "search_index",
        lambda index, query, top_k: [{"chunk_id": item["chunk_id"]} for item in index["chunks"][:top_k]],
    )

    report = retrieval_evaluation.run_all_samples_retrieval_evaluation()

    assert report["sample_profiles"] == 6
    assert report["query_count"] == 72
    assert set(report["by_company"]) == set(retrieval_evaluation.ALL_SAMPLE_COMPANIES)
    assert all(company["query_count"] == 12 for company in report["by_company"].values())
    assert len(report["before"]["per_query"]) == 72
    assert len(report["after"]["per_query"]) == 72
