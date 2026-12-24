from fastapi.testclient import TestClient
from app.main import app, get_rag_bot

client = TestClient(app)


class FakeRAGBot:
    def answer(self, question: str) -> dict:
        return {
            "answer": f"Mock grounded answer for: {question} [b2b_billing_credit_policy.pdf, page 1]",
            "status": "ANSWERED",
            "pii_found": [],
        }


def test_health_ok_without_api_key():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "rag-api"}


def test_ask_requires_api_key():
    res = client.post("/ask", json={"question": "What is the credit limit?"})
    assert res.status_code == 401


def test_ask_rejects_wrong_api_key():
    res = client.post(
        "/ask",
        json={"question": "What is the credit limit?"},
        headers={"X-API-Key": "wrong-key"},
    )
    assert res.status_code == 401


def test_ask_with_valid_api_key(monkeypatch):
    monkeypatch.setenv("RAG_API_KEY", "test-key")
    app.dependency_overrides[get_rag_bot] = lambda: FakeRAGBot()
    try:
        res = client.post(
            "/ask",
            json={"question": "What is the credit limit for a Tier A partner?"},
            headers={"X-API-Key": "test-key"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ANSWERED"
        assert "b2b_billing_credit_policy.pdf" in body["answer"]
    finally:
        app.dependency_overrides.clear()
