import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

DB_URL = "postgresql://bootcamp:bootcamp@localhost:5433/faq_vectors"
MODEL_NAME = "all-MiniLM-L6-v2"


def ensure_schema(conn: psycopg.Connection) -> None:
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    register_vector(conn)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS doc_chunks (
            id SERIAL PRIMARY KEY,
            chunk_id TEXT UNIQUE NOT NULL,
            strategy TEXT NOT NULL,
            source TEXT NOT NULL,
            page INTEGER NOT NULL,
            section TEXT NOT NULL,
            content TEXT NOT NULL,
            embedding vector(384) NOT NULL
        );
        """
    )


def store_chunks(strategy: str, chunks: list[dict], model: SentenceTransformer) -> int:
    texts = [f"{c['source']} | {c['section']} | {c['content']}" for c in chunks]
    embeddings = model.encode(texts, normalize_embeddings=True)

    with psycopg.connect(DB_URL, autocommit=True) as conn:
        ensure_schema(conn)
        conn.execute("DELETE FROM doc_chunks WHERE strategy = %s;", (strategy,))
        with conn.cursor() as cur:
            for c, emb in zip(chunks, embeddings):
                cur.execute(
                    """
                    INSERT INTO doc_chunks (chunk_id, strategy, source, page, section, content, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        c["chunk_id"],
                        strategy,
                        c["source"],
                        c["page"],
                        c["section"],
                        c["content"],
                        emb.tolist(),
                    ),
                )
    return len(chunks)
