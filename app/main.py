import logging
import os
import secrets
import time
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("rag-api")

app = FastAPI(
    title="AI Studio Bootcamp RAG API",
    version="1.0.0",
    description="Grounded RAG service with citations, guardrails, and API-key auth.",
)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
_rag_bot: Any = None


def get_rag_bot():
    global _rag_bot
    if _rag_bot is None:
        from rag.rag import GroundedRAG
        _rag_bot = GroundedRAG()
    return _rag_bot


def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    expected = os.getenv("RAG_API_KEY", "dev-secret-key")
    if not api_key or not secrets.compare_digest(api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header",
        )
    return api_key


@app.middleware("http")
async def log_requests(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    ms = round((time.perf_counter() - t0) * 1000, 1)
    logger.info("%s %s -> %s (%sms)", request.method, request.url.path, response.status_code, ms)
    return response


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "rag-api"


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000, examples=["What is the credit limit for a Tier A partner?"])


class AskResponse(BaseModel):
    answer: str
    status: str
    pii_found: list[str] = Field(default_factory=list)


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    return HealthResponse()


@app.post("/ask", response_model=AskResponse, tags=["rag"])
async def ask(
    payload: AskRequest,
    _api_key: str = Depends(verify_api_key),
    bot: Any = Depends(get_rag_bot),
) -> AskResponse:
    result = bot.answer(payload.question)
    return AskResponse(
        answer=result.get("answer", ""),
        status=result.get("status", "ANSWERED"),
        pii_found=result.get("pii_found", []),
    )
