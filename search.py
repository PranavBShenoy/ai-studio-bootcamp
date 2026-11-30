import argparse
import json
from pathlib import Path
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

DB_URL = "postgresql://bootcamp:bootcamp@localhost:5433/faq_vectors"
MODEL_NAME = "all-MiniLM-L6-v2"


def search_faqs(conn: psycopg.Connection, model: SentenceTransformer, query: str, k: int = 3) -> list[dict]:
    q_emb = model.encode(query, normalize_embeddings=True).tolist()
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, category, question, answer, 1 - (embedding <=> %s::vector) AS similarity
            FROM faqs
            ORDER BY embedding <=> %s::vector
            LIMIT %s;
            """,
            (q_emb, q_emb, k),
        )
        rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "category": r[1],
            "question": r[2],
            "answer": r[3],
            "similarity": round(float(r[4]), 4),
        }
        for r in rows
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Semantic FAQ Search & hit-rate@3 Evaluator")
    parser.add_argument("query", nargs="?", help="Optional single question to search")
    parser.add_argument("--k", type=int, default=3, help="Top-k results (default: 3)")
    args = parser.parse_args()

    model = SentenceTransformer(MODEL_NAME)

    with psycopg.connect(DB_URL) as conn:
        register_vector(conn)

        if args.query:
            hits = search_faqs(conn, model, args.query, k=args.k)
            print(f"\nQuery: {args.query}")
            for rank, h in enumerate(hits, 1):
                print(f"  {rank}. [ID={h['id']} | sim={h['similarity']}] ({h['category']}) {h['question']}")
                print(f"     -> {h['answer']}")
            return

        tests = json.loads(Path("test_queries.json").read_text(encoding="utf-8"))
        hit_count = 0

        print(f"Running {len(tests)} blind test queries (top-{args.k})...\n")
        for idx, t in enumerate(tests, 1):
            hits = search_faqs(conn, model, t["query"], k=args.k)
            top_ids = [h["id"] for h in hits]
            matched = t["expected_id"] in top_ids
            if matched:
                hit_count += 1

            status = "HIT " if matched else "MISS"
            print(f"[{status}] Q{idx}: {t['query']}")
            print(f"       expected_id={t['expected_id']} | top_{args.k}={[(h['id'], h['similarity']) for h in hits]}")

        pct = (hit_count / len(tests)) * 100 if tests else 0.0
        print(f"\nhit-rate@{args.k} = {hit_count}/{len(tests)} ({pct:.1f}%)")


if __name__ == "__main__":
    main()
