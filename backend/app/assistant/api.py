"""API-24 POST /api/assistant/ask (FR-9.7, FR-9.8)."""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.assistant import privacy, provider
from app.core.errors import AppError
from app.database.models import BusinessProfile, FinancialRecord, User
from app.database.session import get_db
from app.security.deps import get_current_user

logger = logging.getLogger("venturebridge.assistant")
router = APIRouter(prefix="/api/assistant", tags=["assistant"])

DISCLAIMER = "AI-generated guidance for information only. It is not financial, legal or investment advice."
MAX_QUESTION = 1000
RATE_LIMIT, RATE_WINDOW = 20, 3600
_hits: dict[int, deque] = defaultdict(deque)


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION)


def _rate_limit(user_id: int) -> None:
    now = time.monotonic()
    q = _hits[user_id]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        raise AppError(429, "rate_limited", "Assistant question limit reached; try again later")
    q.append(now)


@router.get("/status", summary="Whether an assistant provider is configured")
def status(user: User = Depends(get_current_user)):
    cfg = provider.config()
    return {"available": bool(cfg["provider"] and cfg["key"]), "provider": cfg["provider"], "disclaimer": DISCLAIMER}


@router.post("/ask", summary="Ask the assistant (API-24)")
def ask(body: AskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    question = privacy.redact(body.question.strip())
    if not question:
        raise AppError(422, "validation_error", "Question is empty")
    if privacy.injection_flags(question):
        logger.info("assistant prompt-injection attempt blocked for user %s", user.id)
        raise AppError(400, "unsafe_prompt", "This question cannot be processed. Please ask about your profile, metrics or the platform.")
    ctx: dict = {"role": user.role}
    if user.role == "business":
        b = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
        if b is not None:
            recs = db.scalars(select(FinancialRecord).where(FinancialRecord.business_id == b.id).order_by(FinancialRecord.year)).all()
            ctx["business"] = privacy.business_context(b, recs)
    _rate_limit(user.id)
    try:
        answer = provider.ask(question, ctx)
    except provider.ProviderUnavailable:
        raise AppError(503, "assistant_unavailable",
                       "The assistant is not configured on this server yet. Your dashboards and reports still work.") from None
    except provider.ProviderTimeout:
        raise AppError(504, "assistant_timeout", "The assistant took too long to respond. Please try again.") from None
    except provider.ProviderError as exc:
        logger.warning("assistant provider error: %s", exc)
        raise AppError(503, "assistant_error", "The assistant is temporarily unavailable. Please try again later.") from None
    return {"answer": privacy.redact(answer), "disclaimer": DISCLAIMER, "redacted_question": question != body.question.strip()}
