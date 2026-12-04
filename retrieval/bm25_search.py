import re
from rank_bm25 import BM25Okapi


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[0-9a-zA-Z\u0b80-\u0bff_-]+", text.lower())


class BM25Retriever:
    def __init__(self, docs: list[dict]):
        self.docs = docs
        corpus_tokens = [_tokenize(f"{d['source']} {d['section']} {d['content']}") for d in docs]
        self.bm25 = BM25Okapi(corpus_tokens)

    def search(self, query: str, top_k: int = 20) -> list[dict]:
        scores = self.bm25.get_scores(_tokenize(query))
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [{**self.docs[idx], "bm25_score": float(score)} for idx, score in ranked]
