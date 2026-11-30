import json
from pathlib import Path
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

DB_URL = "postgresql://bootcamp:bootcamp@localhost:5433/faq_vectors"
MODEL_NAME = "all-MiniLM-L6-v2"


def main() -> None:
    faqs = json.loads(Path("faqs.json").read_text(encoding="utf-8"))
    print(f"Loaded {len(faqs)} FAQs. Encoding with {MODEL_NAME}...")

    model = SentenceTransformer(MODEL_NAME)
    texts = [f"{item['question']} {item['answer']}" for item in faqs]
    embeddings = model.encode(texts, normalize_embeddings=True)

    with psycopg.connect(DB_URL, autocommit=True) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        register_vector(conn)

        conn.execute("DROP TABLE IF EXISTS faqs;")
        conn.execute(
            """
            CREATE TABLE faqs (
                id INTEGER PRIMARY KEY,
                category TEXT NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                embedding vector(384) NOT NULL
            );
            """
        )

        with conn.cursor() as cur:
            for item, emb in zip(faqs, embeddings):
                cur.execute(
                    """
                    INSERT INTO faqs (id, category, question, answer, embedding)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        item["id"],
                        item["category"],
                        item["question"],
                        item["answer"],
                        emb.tolist(),
                    ),
                )

    print(f"Successfully stored {len(faqs)} FAQ embeddings in pgvector.")


if __name__ == "__main__":
    main()
