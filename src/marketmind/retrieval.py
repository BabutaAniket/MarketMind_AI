"""Source-aware BM25 and FastEmbed vector retrieval with Reciprocal Rank Fusion."""

from __future__ import annotations

import json
import math
import os
import re
from collections import Counter, OrderedDict
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from threading import RLock

from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder
from qdrant_client import QdrantClient, models
from rank_bm25 import BM25Okapi

from marketmind.settings import OUTPUT_DIR, load_config, workspace_file, workspace_output_dir

STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "was",
    "were",
    "will",
    "with",
    "you",
    "your",
    "our",
    "we",
}

QUERY_EXPANSIONS = {
    "benefit": ["unique", "selling", "point", "key"],
    "benefits": ["unique", "selling", "point", "key"],
    "advantage": ["unique", "selling", "point"],
    "advantages": ["unique", "selling", "point"],
    "offer": ["price", "recommendation"],
    "offers": ["price", "recommendation"],
    "audience": ["customer", "market"],
}
_VECTOR_STORES: OrderedDict[str, tuple[str, QdrantClient]] = OrderedDict()
_VECTOR_STORE_LOCK = RLock()
_MAX_VECTOR_STORES = 8


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9'-]{1,}", text.lower())
    return [word for word in words if word not in STOP_WORDS]


def expand_query(query: str) -> list[str]:
    original = tokenize(query)
    expanded = list(original)
    for term in original:
        expanded.extend(QUERY_EXPANSIONS.get(term, []))
    return expanded


def split_text(text: str, max_chars: int = 420, overlap: int = 70) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]

    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(start + max_chars, len(clean))
        if end < len(clean):
            boundary = clean.rfind(". ", start, end)
            if boundary > start + 120:
                end = boundary + 1
        part = clean[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(clean):
            break
        start = max(end - overlap, start + 1)
        if clean[start - 1] != " ":
            # Begin the overlap on a word boundary so passages never start mid-word.
            next_space = clean.find(" ", start, end)
            if next_space != -1:
                start = next_space + 1
    return chunks


def build_chunks(knowledge: dict) -> list[dict]:
    profile = knowledge.get("company_profile", {})
    saved_at = knowledge.get("saved_at", "unknown")
    chunks: list[dict] = []

    labels = {
        "company_name": "Company name",
        "brand_name": "Brand or product name",
        "products": "Products or services",
        "target_customer": "Target customer",
        "customer_problem": "Customer problem",
        "usp": "Unique selling point",
        "offer_price": "Offer or price",
        "location": "Location or market",
        "tone": "Communication tone",
        "restrictions": "Words or claims to avoid",
    }
    for key, label in labels.items():
        text = str(profile.get(key, "")).strip()
        if text:
            chunks.append(
                {
                    "chunk_id": f"profile:{key}",
                    "text": f"{label}: {text}",
                    "source_type": "company_profile",
                    "source_ref": f"company_profile.{key}",
                    "source_date": saved_at,
                }
            )

    for index, part in enumerate(split_text(knowledge.get("source_text", ""))):
        chunks.append(
            {
                "chunk_id": f"source_text:{index + 1}",
                "text": part,
                "source_type": "source_text",
                "source_ref": f"knowledge_base.source_text[{index + 1}]",
                "source_date": saved_at,
            }
        )

    for source_index, source in enumerate(knowledge.get("sources", []), start=1):
        source_ref = str(source.get("source_ref", f"source_{source_index}")).strip()
        source_date = str(source.get("source_date", "")).strip() or saved_at
        source_text = str(source.get("text", ""))
        source_hash = sha256(
            f"{source_index}\0{source_ref}\0{source_date}\0{source_text}".encode("utf-8")
        ).hexdigest()[:12]
        for part_index, part in enumerate(split_text(source_text), start=1):
            chunks.append(
                {
                    "chunk_id": f"document:{source_hash}:{part_index}",
                    "text": part,
                    "source_type": "document",
                    "source_ref": source_ref,
                    "source_date": source_date,
                }
            )

    if not chunks:
        raise ValueError("The knowledge base does not contain usable text.")
    return chunks


def build_index(knowledge: dict) -> dict:
    chunks = build_chunks(knowledge)
    token_lists = [tokenize(item["text"]) for item in chunks]
    document_frequency: Counter[str] = Counter()
    for tokens in token_lists:
        document_frequency.update(set(tokens))

    return {
        "schema_version": "retrieval-index-1.0",
        "built_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "source_knowledge_file": str(workspace_file("knowledge_base.json")),
        "retrieval": {
            "method": "bm25_qdrant_rrf_cross_encoder",
            "vector_method": load_config()
            .get("retrieval", {})
            .get("embedding_model", "sentence-transformers/all-MiniLM-L6-v2"),
            "reranker": load_config().get("retrieval", {}).get(
                "reranker_model", "Xenova/ms-marco-MiniLM-L-6-v2"
            ),
        },
        "stats": {
            "document_count": len(chunks),
            "average_token_length": sum(map(len, token_lists)) / len(token_lists),
            "document_frequency": dict(document_frequency),
        },
        "chunks": [{**item, "tokens": tokens} for item, tokens in zip(chunks, token_lists)],
    }


def bm25_score(query_tokens: list[str], doc_tokens: list[str], index: dict) -> float:
    stats = index["stats"]
    n_docs = stats["document_count"]
    avgdl = max(float(stats["average_token_length"]), 1.0)
    df = stats["document_frequency"]
    counts = Counter(doc_tokens)
    doc_len = len(doc_tokens)
    score = 0.0
    k1, b = 1.5, 0.75
    for term in query_tokens:
        if term not in counts:
            continue
        term_df = df.get(term, 0)
        idf = math.log(1 + (n_docs - term_df + 0.5) / (term_df + 0.5))
        frequency = counts[term]
        denominator = frequency + k1 * (1 - b + b * doc_len / avgdl)
        score += idf * (frequency * (k1 + 1) / denominator)
    return score


def tfidf_cosine(query_tokens: list[str], doc_tokens: list[str], index: dict) -> float:
    df = index["stats"]["document_frequency"]
    n_docs = index["stats"]["document_count"]
    query_counts = Counter(query_tokens)
    doc_counts = Counter(doc_tokens)
    terms = set(query_counts) | set(doc_counts)
    if not terms:
        return 0.0

    def weight(term: str, counts: Counter[str]) -> float:
        if not counts.get(term):
            return 0.0
        idf = math.log((n_docs + 1) / (df.get(term, 0) + 1)) + 1
        return counts[term] * idf

    q_vector = {term: weight(term, query_counts) for term in terms}
    d_vector = {term: weight(term, doc_counts) for term in terms}
    dot = sum(q_vector[t] * d_vector[t] for t in terms)
    q_norm = math.sqrt(sum(value * value for value in q_vector.values()))
    d_norm = math.sqrt(sum(value * value for value in d_vector.values()))
    if not q_norm or not d_norm:
        return 0.0
    return dot / (q_norm * d_norm)


def normalise(values: list[float]) -> list[float]:
    if not values:
        return []
    low, high = min(values), max(values)
    if high == low:
        return [1.0 if high > 0 else 0.0 for _ in values]
    return [(value - low) / (high - low) for value in values]


def search_index(index: dict, query: str, top_k: int = 5) -> list[dict]:
    query_tokens = expand_query(query)
    if not query_tokens:
        return []

    chunks = index["chunks"]
    bm25_scores = BM25Okapi([item["tokens"] for item in chunks]).get_scores(query_tokens).tolist()
    bm25_order = sorted(range(len(chunks)), key=lambda position: bm25_scores[position], reverse=True)
    vector_order, vector_scores = _qdrant_vector_search(chunks, query)
    rrf_k = int(load_config().get("retrieval", {}).get("rrf_k", 60))
    vector_threshold = float(load_config().get("retrieval", {}).get("vector_score_threshold", 0.18))
    bm25_ranks = {position: rank for rank, position in enumerate(bm25_order, start=1)}
    vector_ranks = {position: rank for rank, position in enumerate(vector_order, start=1)}
    rrf_scores = {
        position: (1 / (rrf_k + bm25_ranks[position])) + (1 / (rrf_k + vector_ranks[position]))
        for position in range(len(chunks))
    }

    retrieval_config = load_config().get("retrieval", {})
    candidate_count = max(top_k, int(retrieval_config.get("reranker_candidate_count", 20)))
    candidates = sorted(rrf_scores, key=rrf_scores.get, reverse=True)[:candidate_count]
    cross_encoder_scores = list(
        _cross_encoder_model().rerank(query, [chunks[position]["text"] for position in candidates])
    )
    if len(cross_encoder_scores) != len(candidates):
        raise RuntimeError("Cross-encoder returned a different number of scores than candidate passages.")
    rerank_scores = dict(zip(candidates, cross_encoder_scores))
    positions = sorted(candidates, key=rerank_scores.get, reverse=True)
    results = []
    for position in positions:
        item = chunks[position]
        results.append(
            {
                "chunk_id": item["chunk_id"],
                "text": item["text"],
                "source_type": item["source_type"],
                "source_ref": item["source_ref"],
                "source_date": item["source_date"],
                "score": round(float(rerank_scores[position]), 8),
                "reranker_score": round(float(rerank_scores[position]), 8),
                "rrf_score": round(rrf_scores[position], 8),
                "bm25_rank": bm25_ranks[position],
                "vector_rank": vector_ranks[position],
                "bm25_score": round(float(bm25_scores[position]), 6),
                "vector_score": round(float(vector_scores[position]), 6),
            }
        )
    return [
        result
        for result in results
        if result["bm25_score"] > 0 or result["vector_score"] >= vector_threshold
    ][: max(1, top_k)]


def search_index_baseline(index: dict, query: str, top_k: int = 5) -> list[dict]:
    """Reproduce the original weighted BM25 + TF-IDF ranking for before/after measurement."""
    query_tokens = expand_query(query)
    if not query_tokens:
        return []
    chunks = index["chunks"]
    raw_bm25 = [bm25_score(query_tokens, item["tokens"], index) for item in chunks]
    raw_vector = [tfidf_cosine(query_tokens, item["tokens"], index) for item in chunks]
    bm25_scores = normalise(raw_bm25)
    vector_scores = normalise(raw_vector)
    rows = []
    for position, item in enumerate(chunks):
        score = 0.60 * bm25_scores[position] + 0.40 * vector_scores[position]
        rows.append(
            {
                "chunk_id": item["chunk_id"],
                "score": score,
                "bm25_score": raw_bm25[position],
                "vector_score": raw_vector[position],
            }
        )
    rows.sort(key=lambda row: row["score"], reverse=True)
    return [row for row in rows if row["score"] > 0][: max(1, top_k)]


def _model_cache_dir() -> str:
    # Model weights are public and identical for every account, so they are cached once for the whole app.
    return str(OUTPUT_DIR / "fastembed_cache")


@lru_cache(maxsize=1)
def _embedding_model() -> TextEmbedding:
    model_name = load_config().get("retrieval", {}).get("embedding_model", "sentence-transformers/all-MiniLM-L6-v2")
    return TextEmbedding(model_name=model_name, cache_dir=_model_cache_dir())


@lru_cache(maxsize=1)
def _cross_encoder_model() -> TextCrossEncoder:
    model_name = load_config().get("retrieval", {}).get("reranker_model", "Xenova/ms-marco-MiniLM-L-6-v2")
    return TextCrossEncoder(model_name=model_name, cache_dir=_model_cache_dir())


def warm_up_models() -> None:
    """Load the embedding and reranker models so the first user request is not slowed by downloads."""
    list(_embedding_model().embed(["warm up"]))
    list(_cross_encoder_model().rerank("warm up", ["warm up"]))


def _qdrant_vector_search(chunks: list[dict], query: str) -> tuple[list[int], list[float]]:
    chunk_texts = [chunk["text"] for chunk in chunks]
    retrieval_config = load_config().get("retrieval", {})
    embedding_model_name = retrieval_config.get(
        "embedding_model", "sentence-transformers/all-MiniLM-L6-v2"
    )
    digest = sha256(
        json.dumps(
            {"embedding_model": embedding_model_name, "chunks": chunk_texts},
            ensure_ascii=False,
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    model = _embedding_model()
    query_vector = next(model.query_embed(query)).tolist()
    workspace = str(workspace_output_dir())
    collection = f"company_knowledge_{sha256(workspace.encode('utf-8')).hexdigest()[:16]}"
    with _VECTOR_STORE_LOCK:
        cached = _VECTOR_STORES.get(workspace)
        if cached is None or cached[0] != digest:
            if cached is not None:
                cached[1].close()
                del _VECTOR_STORES[workspace]
            while len(_VECTOR_STORES) >= _MAX_VECTOR_STORES:
                _, oldest = _VECTOR_STORES.popitem(last=False)
                oldest[1].close()
            qdrant_url = os.getenv("QDRANT_URL", "").strip()
            if qdrant_url:
                client = QdrantClient(
                    url=qdrant_url,
                    api_key=os.getenv("QDRANT_API_KEY") or None,
                )
            else:
                client = QdrantClient(path=str(workspace_output_dir() / "qdrant"))

            indexed_digest = None
            if client.collection_exists(collection):
                points = client.retrieve(
                    collection_name=collection,
                    ids=[0],
                    with_payload=True,
                )
                if points:
                    indexed_digest = (points[0].payload or {}).get("index_digest")

            if indexed_digest != digest:
                if client.collection_exists(collection):
                    client.delete_collection(collection_name=collection)
                vectors = [vector.tolist() for vector in model.embed(chunk_texts)]
                client.create_collection(
                    collection_name=collection,
                    vectors_config=models.VectorParams(size=len(query_vector), distance=models.Distance.COSINE),
                )
                client.upsert(
                    collection_name=collection,
                    points=[
                        models.PointStruct(
                            id=position,
                            vector=vector,
                            payload={"position": position, "index_digest": digest},
                        )
                        for position, vector in enumerate(vectors)
                    ],
                )
            cached = (digest, client)
            _VECTOR_STORES[workspace] = cached
        else:
            _VECTOR_STORES.move_to_end(workspace)
        response = cached[1].query_points(
            collection_name=collection,
            query=query_vector,
            limit=len(chunks),
            with_payload=True,
        )
    ordered_points = sorted(
        response.points,
        key=lambda point: (-float(point.score), int(point.payload["position"])),
    )
    order = [int(point.payload["position"]) for point in ordered_points]
    scores = [0.0] * len(chunks)
    for point in ordered_points:
        scores[int(point.payload["position"])] = float(point.score)
    return order, scores


def format_results(query: str, results: list[dict]) -> str:
    lines = [
        f"QUERY: {query}",
        f"QUERY-REWRITE TOKENS: {' '.join(expand_query(query))}",
        "",
        f"Retrieved evidence: {len(results)}",
        "",
    ]
    for rank, item in enumerate(results, start=1):
        lines.extend(
            [
                f"[{rank}] {item['chunk_id']} | hybrid={item['score']}",
                f"    source: {item['source_ref']} | date: {item['source_date']}",
                f"    BM25={item['bm25_score']} | vector cosine={item['vector_score']} | cross-encoder={item['reranker_score']}",
                f"    {item['text']}",
                "",
            ]
        )
    return "\n".join(lines)
