import os
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from frontend_api.langfuse_cost import log_llm_cost
from pydantic import BaseModel

app = FastAPI(title="AI Studio Bootcamp — Day 20 Streaming API")

# Allow local Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FEEDBACK_FILE = Path("frontend_api/feedback.json")


class AskRequest(BaseModel):
    question: str


class FeedbackRequest(BaseModel):
    message_id: str
    question: str
    answer: str
    rating: Literal["up", "down"]


MOCK_SOURCES = [
    {
        "id": "MAN-001",
        "title": "Motherboard RMA Policy",
        "page": 4,
        "url": "https://example.com/manuals/rma-policy#page=4",
    },
    {
        "id": "MAN-002",
        "title": "B2B GST Invoice Rules",
        "page": 2,
        "url": "https://example.com/manuals/gst-rules#page=2",
    },
]


def _build_answer(question: str) -> tuple[str, list[dict]]:
    q = question.lower()
    if "gst" in q or "tax" in q or "invoice" in q:
        answer = (
            "For intra-state sales within Karnataka, charge CGST + SGST split 50/50. "
            "For inter-state sales, charge IGST. Always verify the vendor GSTIN and HSN code "
            "before finalizing the invoice."
        )
        return answer, [MOCK_SOURCES[1]]

    if "rma" in q or "warranty" in q or "motherboard" in q:
        answer = (
            "Dead-on-arrival (DOA) motherboards are eligible for instant replacement within "
            "7 days of the invoice date. Standard warranty claims require serial number verification "
            "and the original GST invoice."
        )
        return answer, [MOCK_SOURCES[0]]

    answer = (
        f"Here is a grounded summary for '{question}': "
        "check the RMA policy for hardware replacements (7-day DOA window) or the B2B GST guide "
        "for intra-state vs. inter-state tax splits."
    )
    return answer, MOCK_SOURCES


@app.post("/ask")
async def ask(req: AskRequest):
    answer, citations = _build_answer(req.question)
    prompt_tokens = max(1, len(req.question) // 4)
    completion_tokens = max(1, len(answer) // 4)
    try:
        log_llm_cost(
            name="ask",
            model=os.getenv("OPENROUTER_MODEL", "mock-grounded-answer"),
            prompt=req.question,
            output=answer,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )
    except Exception as exc:
        print(f"[langfuse] log_llm_cost skipped: {exc}")
    words = answer.split(" ")

    async def event_stream():
        for i, word in enumerate(words):
            token = word if i == 0 else f" {word}"
            payload = json.dumps({"type": "token", "text": token})
            yield f"data: {payload}\n\n"
            await asyncio.sleep(0.045)

        cite_payload = json.dumps({"type": "citations", "items": citations})
        yield f"data: {cite_payload}\n\n"
        yield "data: {\"type\": \"done\"}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/feedback")
def submit_feedback(req: FeedbackRequest):
    FEEDBACK_FILE.parent.mkdir(parents=True, exist_ok=True)
    existing = json.loads(FEEDBACK_FILE.read_text(encoding="utf-8")) if FEEDBACK_FILE.exists() else []
    entry = req.model_dump()
    entry["created_at"] = datetime.now(timezone.utc).isoformat()
    existing.append(entry)
    FEEDBACK_FILE.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    return {"status": "saved", "total_feedback": len(existing)}


@app.get("/health")
def health():
    return {"status": "ok"}
