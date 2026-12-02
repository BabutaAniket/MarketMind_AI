"""Recall@5 comparison for the labeled synthetic retrieval query set."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from marketmind.memory_store import read_json, read_jsonl
from marketmind.retrieval import build_index, search_index, search_index_baseline
from marketmind.settings import EVAL_DIR, ROOT, SAMPLE_FILE, workspace_scope

ALL_SAMPLE_COMPANIES = {
    "cedarline": "sample_company.json",
    "amul": "sample_company_amul.json",
    "decathlon": "sample_company_decathlon.json",
    "fabindia": "sample_company_fabindia.json",
    "riverbend": "sample_company_riverbend.json",
    "wildfern": "sample_company_wildfern.json",
}


def _recall_at_k(rows: list[dict], queries: list[dict], k: int) -> dict:
    found = 0
    relevant = 0
    per_query = []
    for query in queries:
        expected = set(query["expected_chunk_ids"])
        retrieved = {row["chunk_id"] for row in rows if row["query_id"] == query["query_id"]}
        hits = len(expected & retrieved)
        found += hits
        relevant += len(expected)
        per_query.append(
            {
                "query_id": query["query_id"],
                "relevant": len(expected),
                "retrieved_relevant": hits,
                "recall": round(hits / len(expected), 4) if expected else 1.0,
            }
        )
    return {
        "k": k,
        "retrieved_relevant": found,
        "relevant_total": relevant,
        "recall": round(found / relevant, 4) if relevant else 0.0,
        "per_query": per_query,
    }


def run_retrieval_evaluation() -> dict:
    queries = read_jsonl(EVAL_DIR / "retrieval_golden.jsonl")
    if len(queries) < 30:
        raise ValueError(f"At least 30 labeled retrieval queries are required; found {len(queries)}.")
    knowledge = read_json(SAMPLE_FILE)
    knowledge["saved_at"] = "synthetic-demo-profile-v1"
    index = build_index(knowledge)

    baseline_rows = []
    updated_rows = []
    for query in queries:
        for result in search_index_baseline(index, query["query"], top_k=5):
            baseline_rows.append({"query_id": query["query_id"], **result})
        for result in search_index(index, query["query"], top_k=5):
            updated_rows.append({"query_id": query["query_id"], **result})

    baseline = _recall_at_k(baseline_rows, queries, 5)
    updated = _recall_at_k(updated_rows, queries, 5)
    return {
        "dataset": (EVAL_DIR / "retrieval_golden.jsonl").relative_to(ROOT).as_posix(),
        "profile": "data/sample/sample_company.json",
        "query_count": len(queries),
        "labeled_passages": sum(len(item["expected_chunk_ids"]) for item in queries),
        "before": {"method": "0.60 normalized BM25 + 0.40 normalized TF-IDF cosine", **baseline},
        "after": {
            "method": "FastEmbed vectors in persistent workspace-scoped Qdrant + BM25 RRF + FastEmbed cross-encoder",
            **updated,
        },
        "change": round(updated["recall"] - baseline["recall"], 4),
        "limitations": [
            "Labels cover the included fictional Cedarline sample profile only.",
            "The original ranking is reimplemented from the prior code, not a contemporaneous saved run.",
            "Qdrant vectors persist per workspace and rebuild when the evidence or embedding model changes.",
            "Embedded local Qdrant storage supports one process at a time; multi-process deployments should use a shared Qdrant service.",
            "The cross-encoder ranks only the configured RRF candidate pool; the benchmark does not establish quality for other companies.",
        ],
    }


def run_all_samples_retrieval_evaluation(
    queries_path: Path = EVAL_DIR / "retrieval_golden_all_samples.jsonl",
) -> dict:
    """Run the same Recall@5 comparison separately on every checked-in sample profile."""
    queries = read_jsonl(queries_path)
    if len(queries) < 30:
        raise ValueError(f"At least 30 labeled retrieval queries are required; found {len(queries)}.")

    queries_by_company: dict[str, list[dict]] = defaultdict(list)
    for query in queries:
        company_id = query.get("company_id")
        if company_id not in ALL_SAMPLE_COMPANIES:
            raise ValueError(f"Unknown company_id in retrieval query {query.get('query_id')}: {company_id!r}")
        if not query.get("expected_chunk_ids"):
            raise ValueError(f"Retrieval query has no expected chunk IDs: {query.get('query_id')}")
        queries_by_company[company_id].append(query)

    if set(queries_by_company) != set(ALL_SAMPLE_COMPANIES):
        missing = sorted(set(ALL_SAMPLE_COMPANIES) - set(queries_by_company))
        raise ValueError(f"Retrieval queries do not cover every sample company: {', '.join(missing)}")

    company_reports = {}
    all_baseline_rows = []
    all_updated_rows = []
    all_queries = []
    for company_id, filename in ALL_SAMPLE_COMPANIES.items():
        knowledge = read_json(SAMPLE_FILE.parent / filename)
        knowledge["saved_at"] = f"retrieval-benchmark-{company_id}-v1"
        company_queries = queries_by_company[company_id]
        index = build_index(knowledge)
        available_ids = {chunk["chunk_id"] for chunk in index["chunks"]}
        for query in company_queries:
            unknown_ids = set(query["expected_chunk_ids"]) - available_ids
            if unknown_ids:
                raise ValueError(
                    f"Query {query['query_id']} references unknown passages for {company_id}: "
                    f"{', '.join(sorted(unknown_ids))}"
                )

        baseline_rows = []
        updated_rows = []
        with workspace_scope(uuid5(NAMESPACE_URL, f"marketmind-retrieval-benchmark:{company_id}").hex):
            for query in company_queries:
                baseline_rows.extend(
                    {"query_id": query["query_id"], **result}
                    for result in search_index_baseline(index, query["query"], top_k=5)
                )
                updated_rows.extend(
                    {"query_id": query["query_id"], **result}
                    for result in search_index(index, query["query"], top_k=5)
                )

        baseline = _recall_at_k(baseline_rows, company_queries, 5)
        updated = _recall_at_k(updated_rows, company_queries, 5)
        company_reports[company_id] = {
            "profile": f"data/sample/{filename}",
            "query_count": len(company_queries),
            "labeled_passages": sum(len(row["expected_chunk_ids"]) for row in company_queries),
            "before": baseline,
            "after": updated,
            "change": round(updated["recall"] - baseline["recall"], 4),
        }
        all_baseline_rows.extend(baseline_rows)
        all_updated_rows.extend(updated_rows)
        all_queries.extend(company_queries)

    before = _recall_at_k(all_baseline_rows, all_queries, 5)
    after = _recall_at_k(all_updated_rows, all_queries, 5)
    return {
        "dataset": queries_path.relative_to(ROOT).as_posix(),
        "sample_profiles": len(company_reports),
        "query_count": len(all_queries),
        "labeled_passages": sum(len(row["expected_chunk_ids"]) for row in all_queries),
        "before": {
            "method": "0.60 normalized BM25 + 0.40 normalized TF-IDF cosine",
            **before,
        },
        "after": {
            "method": "FastEmbed vectors in persistent workspace-scoped Qdrant + BM25 RRF + FastEmbed cross-encoder",
            **after,
        },
        "change": round(after["recall"] - before["recall"], 4),
        "by_company": company_reports,
        "limitations": [
            "Each checked-in sample profile has 12 manually labeled queries; per-company results are exploratory.",
            "The set covers six demo profiles, not a representative sample of real customer corpora.",
            "Three profiles are synthetic and three are public-fact summaries; the public-company profiles do not imply endorsement.",
            "The previous ranking is reimplemented from prior code, not taken from a contemporaneous saved run.",
            "The benchmark labels are author-created and have not been independently reviewed.",
        ],
    }
