import json
from pathlib import Path
from sentence_transformers import CrossEncoder, SentenceTransformer
from retrieval.bm25_search import BM25Retriever
from retrieval.hybrid import (
    DENSE_MODEL,
    RERANKER_MODEL,
    dense_search,
    load_chunks_from_db,
    rerank_candidates,
    rrf_fuse,
)


def is_hit(hits: list[dict], expected_source: str, expected_page: int) -> bool:
    return any(h["source"] == expected_source and h["page"] == expected_page for h in hits)


def main() -> None:
    tests = json.loads(Path("day9_test_queries.json").read_text(encoding="utf-8"))
    docs = load_chunks_from_db(strategy="heading")
    if not docs:
        raise SystemExit("No 'heading' chunks found in doc_chunks. Run Day 8 ingest first.")

    dense_model = SentenceTransformer(DENSE_MODEL)
    bm25 = BM25Retriever(docs)
    try:
        reranker = CrossEncoder(RERANKER_MODEL)
    except Exception:
        reranker = None

    texts = [f"{d['source']} | {d['section']} | {d['content']}" for d in docs]
    embs = dense_model.encode(texts, normalize_embeddings=True)
    for d, emb in zip(docs, embs):
        d["embedding"] = emb.tolist()

    dense_h3 = dense_h5 = 0
    hybrid_h3 = hybrid_h5 = 0
    rerank_h3 = rerank_h5 = 0

    for t in tests:
        q = t["query"]
        src = t["expected_source"]
        pg = t["expected_page"]

        d_top20 = dense_search(docs, dense_model, q, top_k=20)
        b_top20 = bm25.search(q, top_k=20)
        h_top20 = rrf_fuse(d_top20, b_top20, k=60, top_n=20)
        r_top5 = rerank_candidates(reranker, q, h_top20, top_k=5)

        if is_hit(d_top20[:3], src, pg):
            dense_h3 += 1
        if is_hit(d_top20[:5], src, pg):
            dense_h5 += 1
        if is_hit(h_top20[:3], src, pg):
            hybrid_h3 += 1
        if is_hit(h_top20[:5], src, pg):
            hybrid_h5 += 1
        if is_hit(r_top5[:3], src, pg):
            rerank_h3 += 1
        if is_hit(r_top5[:5], src, pg):
            rerank_h5 += 1

    n = len(tests)
    md = [
        "# Day 9 Retrieval Benchmark (10 Mixed Tamil / Tanglish / English Queries)",
        "",
        "| Stage | Hit-Rate@3 | Hit-Rate@5 | Notes |",
        "| :--- | ---: | ---: | :--- |",
        f"| Baseline (Dense) | {dense_h3}/{n} ({dense_h3/n*100:.1f}%) | {dense_h5}/{n} ({dense_h5/n*100:.1f}%) | Dense cosine top-k |",
        f"| Hybrid (BM25 + Dense via RRF) | {hybrid_h3}/{n} ({hybrid_h3/n*100:.1f}%) | {hybrid_h5}/{n} ({hybrid_h5/n*100:.1f}%) | RRF k=60 over top-20 |",
        f"| Hybrid + Rerank | {rerank_h3}/{n} ({rerank_h3/n*100:.1f}%) | {rerank_h5}/{n} ({rerank_h5/n*100:.1f}%) | Rerank top-20 -> top-5 |",
        "",
    ]
    Path("benchmark.md").write_text("\n".join(md), encoding="utf-8")
    print(Path("benchmark.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
