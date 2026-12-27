"""AI assistant (API-24, FR-9.7, FR-9.8): single questions and saved conversations.

Replies in a conversation are generated after the request returns; the client polls
the message until its status is no longer "pending".
"""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.assistant import answer as answering
from app.assistant import context, privacy, provider
from app.assistant.models import AssistantConversation, AssistantMessage
from app.core import crypto
from app.core.config import settings
from app.core.errors import AppError, not_found
from app.database.models import User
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


def _screen(user: User, raw: str) -> str:
    question = privacy.redact(raw.strip())
    if not question:
        raise AppError(422, "validation_error", "Question is empty")
    if privacy.injection_flags(question):
        logger.info("assistant prompt-injection attempt blocked for user %s", user.id)
        raise AppError(400, "unsafe_prompt", "This question cannot be processed. Please ask about your profile, metrics or the platform.")
    return question


@router.post("/ask", summary="Ask a single question (API-24)")
def ask(body: AskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    question = _screen(user, body.question)
    ctx, used = context.build(db, user, question)
    _rate_limit(user.id)
    res = answering.answer(question, ctx)
    # this endpoint promises a model answer; conversations fall back to platform records instead
    if res["failure"] == "assistant_unavailable":
        raise AppError(503, "assistant_unavailable",
                       "The assistant is not configured on this server yet. Your dashboards and reports still work.")
    if res["failure"] == "assistant_timeout":
        raise AppError(504, "assistant_timeout", "The assistant took too long to respond. Please try again.")
    if res["failure"] == "assistant_error":
        raise AppError(503, "assistant_error", "The assistant is temporarily unavailable. Please try again later.")
    return {"answer": res["text"], "source": res["source"], "notice": res["notice"], "data_used": used,
            "disclaimer": DISCLAIMER, "redacted_question": question != body.question.strip()}


# ---------------------------------------------------------------- saved conversations
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _seal(conv_id: int, text: str) -> dict:
    nonce, ciphertext = crypto.encrypt(settings.storage_key_bytes, text.encode(), f"assistant:{conv_id}".encode())
    return {"nonce": nonce, "ciphertext": ciphertext}


def _open(msg: AssistantMessage) -> str:
    return crypto.decrypt(settings.storage_key_bytes, msg.nonce, msg.ciphertext, f"assistant:{msg.conversation_id}".encode()).decode()


def _iso(dt: datetime | None) -> str | None:
    return None if dt is None else (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()


def _msg_out(msg: AssistantMessage) -> dict:
    return {"id": msg.id, "role": msg.role, "status": msg.status, "content": _open(msg), "source": msg.source,
            "notice": msg.notice, "data_used": msg.data_used or [], "created_at": _iso(msg.created_at),
            "completed_at": _iso(msg.completed_at)}


def _conv_out(c: AssistantConversation) -> dict:
    return {"id": c.id, "title": c.title, "created_at": _iso(c.created_at), "updated_at": _iso(c.updated_at)}


def _own_conversation(db: Session, conv_id: int, user: User) -> AssistantConversation:
    conv = db.get(AssistantConversation, conv_id)
    if conv is None or conv.user_id != user.id:
        raise not_found("Conversation")  # same answer for "not yours" and "does not exist"
    return conv


def _db_rate_limit(db: Session, user_id: int) -> None:
    since = _now() - timedelta(seconds=RATE_WINDOW)
    n = db.scalar(select(func.count(AssistantMessage.id)).join(AssistantConversation,
                  AssistantConversation.id == AssistantMessage.conversation_id)
                  .where(AssistantConversation.user_id == user_id, AssistantMessage.role == "user",
                         AssistantMessage.created_at >= since)) or 0
    if n >= RATE_LIMIT:
        raise AppError(429, "rate_limited", "Assistant question limit reached; try again later")


def _expire_stuck(db: Session, rows: list[AssistantMessage]) -> None:
    """A reply still pending long after the model timeout was lost (for example, a restart)."""
    limit = timedelta(seconds=provider.config()["timeout"] + 60)
    changed = False
    for m in rows:
        created = m.created_at if m.created_at.tzinfo else m.created_at.replace(tzinfo=timezone.utc)
        if m.status == "pending" and _now() - created > limit:
            m.status, m.notice, m.completed_at, changed = "failed", "The reply was interrupted. Please retry.", _now(), True
    if changed:
        db.commit()


def generate_reply(bind, message_id: int) -> None:
    """Background task: produce the text of a pending assistant message."""
    with Session(bind=bind, expire_on_commit=False) as db:
        msg = db.get(AssistantMessage, message_id)
        if msg is None or msg.status != "pending":
            return
        try:
            conv = db.get(AssistantConversation, msg.conversation_id)
            user = db.get(User, conv.user_id)
            earlier = db.scalars(select(AssistantMessage).where(AssistantMessage.conversation_id == conv.id,
                                 AssistantMessage.id < msg.id, AssistantMessage.status == "complete")
                                 .order_by(AssistantMessage.id.desc()).limit(5)).all()[::-1]
            question = _open(earlier[-1])
            history = [{"role": m.role, "content": _open(m)[:400]} for m in earlier[:-1]]
            previous = next((h["content"] for h in reversed(history) if h["role"] == "user"), "")
            ctx, used = context.build(db, user, question, previous)

            def show(partial: str) -> None:
                sealed = _seal(msg.conversation_id, partial)
                msg.nonce, msg.ciphertext, msg.data_used = sealed["nonce"], sealed["ciphertext"], used
                db.commit()

            def stopped() -> bool:
                db.refresh(msg)
                return msg.status != "pending"

            res = answering.answer(question, ctx, history, show, stopped)
            text, msg.status, msg.source, msg.notice, msg.data_used = res["text"], "complete", res["source"], res["notice"], used
        except Exception:  # noqa: BLE001 - never leave the message pending
            logger.exception("assistant reply failed")
            db.rollback()
            msg = db.get(AssistantMessage, message_id)
            text, msg.status, msg.notice = "", "failed", "Something went wrong while preparing the reply. Please retry."
        with db.no_autoflush:  # what the user stopped meanwhile wins over this reply
            current = db.scalar(select(AssistantMessage.status).where(AssistantMessage.id == message_id))
        if current != "pending":
            db.rollback()
            return
        sealed = _seal(msg.conversation_id, text)
        msg.nonce, msg.ciphertext, msg.completed_at = sealed["nonce"], sealed["ciphertext"], _now()
        db.commit()


def _pending_reply(db: Session, conv: AssistantConversation) -> AssistantMessage:
    reply = AssistantMessage(conversation_id=conv.id, role="assistant", status="pending", **_seal(conv.id, ""))
    db.add(reply)
    conv.updated_at = _now()
    return reply


@router.get("/conversations", summary="My assistant conversations, newest first")
def conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(AssistantConversation).where(AssistantConversation.user_id == user.id)
                      .order_by(AssistantConversation.updated_at.desc(), AssistantConversation.id.desc()).limit(100)).all()
    return {"items": [_conv_out(c) for c in rows]}


@router.post("/conversations", status_code=201, summary="Start a conversation")
def new_conversation(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = AssistantConversation(user_id=user.id, title="New conversation")
    db.add(conv)
    db.commit()
    return _conv_out(conv)


@router.delete("/conversations/{conversation_id}", status_code=204, summary="Delete a conversation and its messages")
def delete_conversation(conversation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = _own_conversation(db, conversation_id, user)
    db.execute(delete(AssistantMessage).where(AssistantMessage.conversation_id == conv.id))
    db.delete(conv)
    db.commit()


@router.get("/conversations/{conversation_id}/messages", summary="Messages of a conversation")
def messages(conversation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = _own_conversation(db, conversation_id, user)
    rows = db.scalars(select(AssistantMessage).where(AssistantMessage.conversation_id == conv.id)
                      .order_by(AssistantMessage.id)).all()
    _expire_stuck(db, rows)
    return {"conversation": _conv_out(conv), "items": [_msg_out(m) for m in rows], "disclaimer": DISCLAIMER}


@router.post("/conversations/{conversation_id}/messages", status_code=202, summary="Send a message; the reply is generated asynchronously")
def send(conversation_id: int, body: AskIn, tasks: BackgroundTasks, user: User = Depends(get_current_user),
         db: Session = Depends(get_db)):
    conv = _own_conversation(db, conversation_id, user)
    question = _screen(user, body.question)
    pending = db.scalar(select(AssistantMessage).where(AssistantMessage.conversation_id == conv.id,
                                                       AssistantMessage.status == "pending"))
    if pending is not None:
        _expire_stuck(db, [pending])
        if pending.status == "pending":
            raise AppError(409, "reply_pending", "Wait for the current reply before sending another message")
    _db_rate_limit(db, user.id)
    asked = AssistantMessage(conversation_id=conv.id, role="user", status="complete", **_seal(conv.id, question))
    db.add(asked)
    db.flush()
    if conv.title == "New conversation":
        conv.title = question[:80]
    reply = _pending_reply(db, conv)
    db.commit()
    tasks.add_task(generate_reply, db.get_bind(), reply.id)
    return {"conversation": _conv_out(conv), "user_message": _msg_out(asked), "reply": _msg_out(reply),
            "redacted_question": question != body.question.strip()}


@router.post("/messages/{message_id}/stop", summary="Stop a reply that is being written")
def stop(message_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    msg = db.get(AssistantMessage, message_id)
    if msg is None or msg.role != "assistant":
        raise not_found("Message")
    _own_conversation(db, msg.conversation_id, user)
    if msg.status == "pending":  # sentences already shown stay; a finished reply is left alone
        msg.status, msg.notice, msg.completed_at = "failed", "Stopped.", _now()
        db.commit()
    return {"reply": _msg_out(msg)}


@router.post("/messages/{message_id}/retry", status_code=202, summary="Generate the latest reply again")
def retry(message_id: int, tasks: BackgroundTasks, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    msg = db.get(AssistantMessage, message_id)
    if msg is None or msg.role != "assistant":
        raise not_found("Message")
    conv = _own_conversation(db, msg.conversation_id, user)
    latest = db.scalar(select(func.max(AssistantMessage.id)).where(AssistantMessage.conversation_id == conv.id))
    if msg.id != latest or msg.status == "pending":
        raise AppError(409, "not_retryable", "Only the latest finished reply can be retried")
    _rate_limit(user.id)
    db.delete(msg)
    db.flush()
    reply = _pending_reply(db, conv)
    db.commit()
    tasks.add_task(generate_reply, db.get_bind(), reply.id)
    return {"reply": _msg_out(reply)}
