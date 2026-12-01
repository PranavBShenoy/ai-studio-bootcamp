import json
from pathlib import Path
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer
from ingest.store import DB_URL, MODEL_NAME, ensure_schema


def evaluate_strategy(strategy: str, model: SentenceTransformer, tests: list[dict], k: int = 3) -> dict:
    hits = 0
    lengths: list[int] = []

    with psycopg.connect(DB_URL) as conn:
        ensure_schema(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT LENGTH(content) FROM doc_chunks WHERE strategy = %s;", (strategy,))
            lengths = [r[0] for r in cur.fetchall()]

            for t in tests:
                q_emb = model.encode(t["query"], normalize_embeddings=True).tolist()
                cur.execute(
                    """
                    SELECT source, page, 1 - (embedding <=> %s::vector) AS sim
                    FROM doc_chunks
                    WHERE strategy = %s
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s;
                    """,
                    (q_emb, strategy, q_emb, k),
                )
                top_rows = cur.fetchall()
                matched = any(
                    r[0] == t["expected_source"] and r[1] == t["expected_page"] for r in top_rows
                )
                if matched:
                    hits += 1

    avg_chars = round(sum(lengths) / len(lengths), 1) if lengths else 0.0
    return {
        "strategy": strategy,
        "hits": hits,
        "total": len(tests),
        "hit_rate_3": f"{hits}/{len(tests)} ({hits / len(tests) * 100:.1f}%)",
        "avg_chunk_chars": avg_chars,
        "chunk_count": len(lengths),
    }


def main() -> None:
    tests = json.loads(Path("day8_test_queries.json").read_text(encoding="utf-8"))
    model = SentenceTransformer(MODEL_NAME)

    results = [evaluate_strategy(s, model, tests, k=3) for s in ["fixed", "heading"]]

    lines = [
        "# Day 8 Chunking Strategy Comparison",
        "",
        "| Strategy | Chunks | Avg Chunk Size (chars) | Hit-Rate@3 |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for r in results:
        lines.append(
            f"| `{r['strategy']}` | {r['chunk_count']} | {r['avg_chunk_chars']} | {r['hit_rate_3']} |"
        )
    Path("comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(Path("comparison.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
