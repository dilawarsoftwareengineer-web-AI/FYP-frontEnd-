"""M-8 Secure messaging (FR-8.1 to FR-8.5, BR-8): REST + WebSocket."""
from __future__ import annotations

import json
import logging
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.core.audit import audit
from app.core.config import settings
from app.core.errors import AppError, forbidden, not_found
from app.database.models import (BusinessProfile, Conversation, ConversationParticipant, InvestorProfile, Introduction, Message,
                                 Notification, User, utcnow)
from app.database.session import get_db
from app.messaging.service import (MAX_FRAME_BYTES, conversation_out, ensure_participants, is_matched, manager, message_out,
                                   participant_conversation, public_key_of, store_message_idempotent)
from app.messaging.models import ChatKey
from app.notifications.service import notify
from app.security.deps import get_current_user, require_role, user_from_token

logger = logging.getLogger("venturebridge.messaging")
router = APIRouter(tags=["messaging"])


class ConversationIn(BaseModel):
    counterpart_id: int = Field(description="User id of the counterpart (business or investor user)")


class Envelope(BaseModel):
    """A message encrypted in the sender's browser; all values are base64."""
    ciphertext: str = Field(max_length=21400)
    iv: str = Field(max_length=24)
    sender_key: str = Field(max_length=200)
    recipient_key: str = Field(max_length=200)


class ChatKeyIn(BaseModel):
    public_key: str = Field(min_length=80, max_length=200, pattern=r"^[A-Za-z0-9+/=]+$")
    wrapped_key: str = Field(min_length=80, max_length=400, pattern=r"^[A-Za-z0-9+/=]+$")
    wrap_iv: str = Field(min_length=16, max_length=24, pattern=r"^[A-Za-z0-9+/=]+$")
    salt: str = Field(min_length=16, max_length=64, pattern=r"^[A-Za-z0-9+/=]+$")
    iterations: int = Field(ge=600_000, le=5_000_000)


class MessageIn(BaseModel):
    e2e: Envelope
    client_msg_id: str | None = Field(default=None, max_length=64, description="Client-generated id; resending it is idempotent")


class IntroductionIn(BaseModel):
    business_id: int
    note: str | None = Field(default=None, max_length=1000)


class IntroductionDecision(BaseModel):
    decision: Literal["accept", "decline"]


def _profiles_for_pair(db: Session, user: User, counterpart: User) -> tuple[InvestorProfile, BusinessProfile]:
    roles = {user.role, counterpart.role}
    if roles != {"investor", "business"}:
        raise forbidden("Conversations are only between an investor and a business")
    inv_user, biz_user = (user, counterpart) if user.role == "investor" else (counterpart, user)
    ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == inv_user.id))
    bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == biz_user.id))
    if not ip or not bp:
        raise AppError(409, "profile_missing", "Both parties need a completed profile")
    return ip, bp


# ---------------- Introductions (second match path, TBD-4) ----------------
def intro_out(db: Session, i: Introduction) -> dict:
    ip, bp = db.get(InvestorProfile, i.investor_id), db.get(BusinessProfile, i.business_id)
    return {"id": i.id, "investor_id": i.investor_id, "investor_name": ip.display_name if ip else None, "business_id": i.business_id,
            "business_name": bp.name if bp else None, "status": i.status, "note": i.note, "created_at": i.created_at.isoformat(),
            "responded_at": i.responded_at.isoformat() if i.responded_at else None}


@router.post("/api/introductions", status_code=201)
def request_introduction(body: IntroductionIn, user: User = Depends(require_role("investor")), db: Session = Depends(get_db)):
    ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
    if not ip:
        raise AppError(409, "profile_missing", "Create your investor profile first")
    bp = db.get(BusinessProfile, body.business_id)
    if not bp:
        raise not_found("Business")
    existing = db.scalar(select(Introduction).where(Introduction.investor_id == ip.id, Introduction.business_id == bp.id))
    if existing:
        raise AppError(409, "duplicate_introduction", "An introduction request already exists", {"id": existing.id, "status": existing.status})
    i = Introduction(investor_id=ip.id, business_id=bp.id, note=body.note)
    db.add(i)
    db.flush()
    notify(db, bp.user_id, "introduction", f"{ip.display_name} requested an introduction", body.note, "/dashboard/interested-investors")
    audit(db, user.id, "introduction.requested", "introduction", i.id, {"business_id": bp.id})
    db.commit()
    return intro_out(db, i)


@router.get("/api/introductions")
def list_introductions(user: User = Depends(require_role("investor", "business")), db: Session = Depends(get_db)):
    if user.role == "investor":
        ip = db.scalar(select(InvestorProfile).where(InvestorProfile.user_id == user.id))
        rows = [] if not ip else db.scalars(select(Introduction).where(Introduction.investor_id == ip.id).order_by(Introduction.id.desc())).all()
    else:
        bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
        rows = [] if not bp else db.scalars(select(Introduction).where(Introduction.business_id == bp.id).order_by(Introduction.id.desc())).all()
    return {"items": [intro_out(db, i) for i in rows], "total": len(rows)}


@router.post("/api/introductions/{intro_id}/respond")
def respond_introduction(intro_id: int, body: IntroductionDecision, user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    i = db.get(Introduction, intro_id)
    bp = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    if not i or not bp or i.business_id != bp.id:
        raise not_found("Introduction")
    if i.status != "pending":
        raise AppError(409, "already_responded", "This introduction has already been answered")
    i.status = "accepted" if body.decision == "accept" else "declined"
    i.responded_at = utcnow()
    ip = db.get(InvestorProfile, i.investor_id)
    notify(db, ip.user_id, "introduction", f"{bp.name} {i.status} your introduction request", None, "/dashboard/messages")
    audit(db, user.id, f"introduction.{i.status}", "introduction", i.id)
    db.commit()
    return intro_out(db, i)


# ---------------- Chat keys (FR-8.4) ----------------
@router.get("/api/chat-keys/me")
def my_chat_key(user: User = Depends(require_role("investor", "business")), db: Session = Depends(get_db)):
    k = db.get(ChatKey, user.id)
    if not k:
        return {"exists": False}
    return {"exists": True, "public_key": k.public_key, "wrapped_key": k.wrapped_key, "wrap_iv": k.wrap_iv, "salt": k.salt,
            "iterations": k.iterations}


@router.put("/api/chat-keys/me")
def set_chat_key(body: ChatKeyIn, user: User = Depends(require_role("investor", "business")), db: Session = Depends(get_db)):
    """Create or replace the caller's chat key. Replacing it makes earlier messages unreadable to this user."""
    k = db.get(ChatKey, user.id)
    replaced = k is not None
    if not k:
        k = ChatKey(user_id=user.id)
        db.add(k)
    for field, value in body.model_dump().items():
        setattr(k, field, value)
    k.updated_at = utcnow()
    audit(db, user.id, "chat.key_replaced" if replaced else "chat.key_created", "user", user.id)
    db.commit()
    return {"exists": True}


def _ask_to_set_up(db: Session, conv: Conversation, user_id: int, from_name: str) -> None:
    """One unread prompt per conversation, so that the other side can receive messages."""
    title = f"Set up secure chat to exchange messages with {from_name}"
    link = f"/dashboard/messages/{conv.id}"
    if not db.scalar(select(Notification.id).where(Notification.user_id == user_id, Notification.title == title,
                                                   Notification.is_read.is_(False)).limit(1)):
        notify(db, user_id, "message", title, None, link)


# ---------------- Conversations ----------------
@router.get("/api/conversations")
def list_conversations(user: User = Depends(require_role("investor", "business")), db: Session = Depends(get_db)):
    convs = db.scalars(select(Conversation).join(ConversationParticipant).where(ConversationParticipant.user_id == user.id)
                       .order_by(Conversation.last_message_at.desc().nulls_last(), Conversation.id.desc())).all()
    return {"items": [conversation_out(db, c, user) for c in convs], "total": len(convs)}


@router.post("/api/conversations", status_code=201)
def open_conversation(body: ConversationIn, user: User = Depends(require_role("investor", "business")), db: Session = Depends(get_db)):
    counterpart = db.get(User, body.counterpart_id)
    if not counterpart or not counterpart.is_active:
        raise not_found("User")
    ip, bp = _profiles_for_pair(db, user, counterpart)
    if not is_matched(db, ip.id, bp.id):
        raise AppError(403, "not_matched", "You can only message parties you have been matched with")
    conv = db.scalar(select(Conversation).where(Conversation.investor_id == ip.id, Conversation.business_id == bp.id))
    if not conv:
        conv = Conversation(investor_id=ip.id, business_id=bp.id, created_by=user.id)
        db.add(conv)
        db.flush()
        audit(db, user.id, "conversation.opened", "conversation", conv.id)
    ensure_participants(conv, [ip.user_id, bp.user_id])
    if not public_key_of(db, counterpart.id):
        _ask_to_set_up(db, conv, counterpart.id, ip.display_name if user.role == "investor" else bp.name)
    db.commit()
    return {"conv_id": conv.id, **conversation_out(db, conv, user)}


@router.get("/api/conversations/{conv_id}/messages")
def list_messages(conv_id: int, before: int | None = Query(None, ge=1), limit: int = Query(50, ge=1, le=200),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = participant_conversation(db, conv_id, user)
    stmt = select(Message).where(Message.conversation_id == conv.id)
    if before:
        stmt = stmt.where(Message.id < before)
    rows = list(reversed(db.scalars(stmt.order_by(Message.id.desc()).limit(limit)).all()))
    _mark_read(db, conv, user)
    return {"items": [message_out(m) for m in rows], "has_more": len(rows) == limit}


def _mark_read(db: Session, conv: Conversation, user: User) -> None:
    db.execute(update(Message).where(Message.conversation_id == conv.id, Message.sender_id != user.id, Message.read_flag.is_(False))
               .values(read_flag=True))
    db.execute(update(Notification).where(Notification.user_id == user.id, Notification.type == "message",
                                          Notification.link == f"/dashboard/messages/{conv.id}", Notification.is_read.is_(False)).values(is_read=True))
    for p in conv.participants:
        if p.user_id == user.id:
            p.last_read_at = utcnow()
    db.commit()


@router.post("/api/conversations/{conv_id}/read")
def mark_conversation_read(conv_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = participant_conversation(db, conv_id, user)
    _mark_read(db, conv, user)
    return {"conv_id": conv.id, "unread": 0}


@router.post("/api/conversations/{conv_id}/messages", status_code=201)
async def send_message_rest(conv_id: int, body: MessageIn, response: Response, user: User = Depends(get_current_user),
                            db: Session = Depends(get_db)):
    conv = participant_conversation(db, conv_id, user)
    m, created = store_message_idempotent(db, conv, user, body.e2e.model_dump(), body.client_msg_id)
    out = message_out(m, body.client_msg_id)
    if created:
        await manager.broadcast(conv.id, {"type": "message", **out})
    else:
        response.status_code = 200
    return {**out, "duplicate": not created}


# ---------------- WebSocket (API-19) ----------------
@router.websocket("/ws/chat/{conv_id}")
async def chat_ws(websocket: WebSocket, conv_id: int, db: Session = Depends(get_db)):
    # Closing before accept() makes real servers answer the handshake with plain HTTP 403, so the client could
    # never see 4401/4403. Accept first, then close with the application code before any data is sent.
    origin = websocket.headers.get("origin")
    await websocket.accept()
    if origin and origin not in settings.cors_origin_list:
        await websocket.close(code=4403, reason="origin not allowed")
        return
    user = user_from_token(db, websocket.cookies.get(settings.session_cookie_name))
    if not user:
        await websocket.close(code=4401, reason="authentication required")
        return
    try:
        conv = participant_conversation(db, conv_id, user)
    except AppError:
        await websocket.close(code=4403, reason="not a participant")
        return
    await manager.join(conv.id, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            if len(raw.encode("utf-8")) > MAX_FRAME_BYTES:
                await websocket.send_json({"type": "error", "code": "frame_too_large", "message": f"Frame exceeds {MAX_FRAME_BYTES} bytes"})
                await websocket.close(code=1009)
                break
            try:
                data = json.loads(raw)
            except ValueError:
                data = None
            if not isinstance(data, dict) or data.get("type", "message") != "message":
                await websocket.send_json({"type": "error", "code": "bad_frame", "message": "Unsupported frame"})
                continue
            cid = data.get("client_msg_id")
            try:
                db.expire_all()
                if user_from_token(db, websocket.cookies.get(settings.session_cookie_name)) is None:
                    await websocket.close(code=4401)  # session revoked / token expired mid-connection
                    break
                m, created = store_message_idempotent(db, conv, user, data.get("e2e"), cid)
            except AppError as exc:
                db.rollback()
                await websocket.send_json({"type": "error", "code": exc.code, "message": exc.message, "client_msg_id": cid
                                           if isinstance(cid, str) else None})
                if exc.status_code == 403:
                    await websocket.close(code=4403)
                    break
                continue
            out = {"type": "message", **message_out(m, cid)}
            if created:
                await manager.broadcast(conv.id, out)
            else:
                await websocket.send_json({**out, "duplicate": True})
    except WebSocketDisconnect:
        pass
    except Exception:  # noqa: BLE001
        logger.exception("websocket error conv=%s", conv_id)
    finally:
        await manager.leave(conv.id, websocket)
