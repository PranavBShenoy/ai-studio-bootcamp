import os
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import CrossEncoder, SentenceTransformer
from ingest.store import DB_URL
from retrieval.bm25_search import BM25Retriever

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

DENSE_MODEL = "all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


def load_chunks_from_db(strategy: str = "heading") -> list[dict]:
    with psycopg.connect(DB_URL) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT chunk_id, source, page, section, content, embedding
                FROM doc_chunks
                WHERE strategy = %s
                ORDER BY id;
                """,
                (strategy,),
            )
            rows = cur.fetchall()

    return [
        {
            "chunk_id": r[0],
            "source": r[1],
            "page": r[2],
            "section": r[3],
            "content": r[4],
            "embedding": r[5],
        }
        for r in rows
    ]


def dense_search(
    docs: list[dict],
    dense_model: SentenceTransformer,
    query: str,
    top_k: int = 20,
) -> list[dict]:
    q_emb = dense_model.encode(query, normalize_embeddings=True)
    scored = []
    for d in docs:
        emb = d["embedding"]
        sim = float(sum(a * b for a, b in zip(q_emb, emb)))
        scored.append({**d, "dense_score": sim})
    scored.sort(key=lambda x: x["dense_score"], reverse=True)
    return scored[:top_k]


def rrf_fuse(dense_hits: list[dict], bm25_hits: list[dict], k: int = 60, top_n: int = 20) -> list[dict]:
    scores: dict[str, float] = {}
    by_id: dict[str, dict] = {}

    for rank, item in enumerate(dense_hits, start=1):
        cid = item["chunk_id"]
        by_id[cid] = item
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)

    for rank, item in enumerate(bm25_hits, start=1):
        cid = item["chunk_id"]
        by_id[cid] = item
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)

    merged = sorted(by_id.keys(), key=lambda cid: scores[cid], reverse=True)[:top_n]
    return [{**by_id[cid], "rrf_score": round(scores[cid], 6)} for cid in merged]


def rerank_candidates(
    reranker: CrossEncoder | None,
    query: str,
    candidates: list[dict],
    top_k: int = 5,
) -> list[dict]:
    if not candidates:
        return []
    if reranker is None:
        return candidates[:top_k]
    pairs = [(query, f"{c['section']} | {c['content']}") for c in candidates]
    preds = reranker.predict(pairs)
    rescored = [
        {**c, "rerank_score": float(score)}
        for c, score in zip(candidates, preds)
    ]
    rescored.sort(key=lambda x: x["rerank_score"], reverse=True)
    return rescored[:top_k]
