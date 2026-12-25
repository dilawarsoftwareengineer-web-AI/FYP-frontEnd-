"""Messaging domain logic: BR-8 match eligibility and AES-GCM at-rest encryption.

Encryption level (TBD-5): TLS/WSS in transit + server-side AES-256-GCM at rest.
This is NOT end-to-end encryption; the server can decrypt messages.
"""
from __future__ import annotations

import logging
import re
from collections import defaultdict

from fastapi import WebSocket
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.crypto import decrypt, encrypt
from app.core.errors import AppError, forbidden, not_found
from app.database.models import (BusinessProfile, Conversation, ConversationParticipant, InvestorProfile, Introduction, Message,
                                 Recommendation, User, utcnow)
from app.core.ratelimit import limiter
from app.messaging.models import MessageClientId
from app.notifications.service import notify

logger = logging.getLogger("venturebridge.messaging")
MAX_BODY = 4000
MAX_FRAME_BYTES = 16 * 1024  # raw WebSocket frame limit (JSON envelope + body)
SEND_LIMIT = 20  # messages per sender per window (REST + WS combined)
SEND_WINDOW_SECONDS = 10.0
CLIENT_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
ENCRYPTION_LEVEL = "server-side AES-256-GCM at rest; TLS in transit (not end-to-end)"


def is_matched(db: Session, investor_id: int, business_id: int) -> bool:
    """TBD-4 / BR-8: matched when the business is in the investor's recommendation list,
    or the investor requested an introduction that the business accepted."""
    rec = db.scalar(select(Recommendation.id).where(Recommendation.investor_id == investor_id,
                                                    Recommendation.business_id == business_id, Recommendation.score > 0).limit(1))
    if rec:
        return True
    intro = db.scalar(select(Introduction.id).where(Introduction.investor_id == investor_id, Introduction.business_id == business_id,
                                                    Introduction.status == "accepted").limit(1))
    return bool(intro)


def _aad(conv_id: int) -> bytes:
    return f"vb-conv:{conv_id}".encode()


def encrypt_body(conv_id: int, body: str) -> tuple[bytes, bytes]:
    nonce, ct = encrypt(settings.message_key_bytes, body.encode("utf-8"), _aad(conv_id))
    return nonce, ct


def decrypt_body(m: Message) -> str | None:
    try:
        return decrypt(settings.message_key_bytes, m.nonce, m.ciphertext, _aad(m.conversation_id)).decode("utf-8")
    except Exception:  # noqa: BLE001
        logger.error("failed to decrypt message id=%s", m.id)
        return None


def message_out(m: Message, client_msg_id: str | None = None) -> dict:
    body = decrypt_body(m)
    return {"client_msg_id": client_msg_id, "msg_id": m.id, "conversation_id": m.conversation_id, "sender_id": m.sender_id, "body": body,
            "decryption_failed": body is None, "sent_at": m.sent_at.isoformat(), "read": m.read_flag}


def participant_conversation(db: Session, conv_id: int, user: User) -> Conversation:
    conv = db.get(Conversation, conv_id)
    if not conv:
        raise not_found("Conversation")
    if not any(p.user_id == user.id for p in conv.participants):
        raise forbidden("You are not a participant in this conversation")
    return conv


def validate_client_msg_id(value) -> str | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not CLIENT_ID_RE.match(value):
        raise AppError(422, "validation_error", "client_msg_id must be 1-64 characters [A-Za-z0-9_.:-]",
                       [{"field": "client_msg_id", "message": "invalid"}])
    return value


def find_by_client_id(db: Session, conv_id: int, sender_id: int, client_msg_id: str | None) -> Message | None:
    if not client_msg_id:
        return None
    mid = db.scalar(select(MessageClientId.message_id).where(MessageClientId.conversation_id == conv_id,
                                                             MessageClientId.sender_id == sender_id,
                                                             MessageClientId.client_msg_id == client_msg_id))
    return db.get(Message, mid) if mid else None


def check_send_rate(user_id: int) -> None:
    if not limiter.hit(f"msg-send:{user_id}", SEND_LIMIT, SEND_WINDOW_SECONDS):
        raise AppError(429, "rate_limited", f"Too many messages; limit is {SEND_LIMIT} per {int(SEND_WINDOW_SECONDS)} seconds")


def store_message_idempotent(db: Session, conv: Conversation, sender: User, body: str,
                             client_msg_id: str | None = None) -> tuple[Message, bool]:
    """Store a message; a repeated (conversation, sender, client_msg_id) returns the original (created=False)."""
    from sqlalchemy.exc import IntegrityError

    client_msg_id = validate_client_msg_id(client_msg_id)
    existing = find_by_client_id(db, conv.id, sender.id, client_msg_id)
    if existing:
        return existing, False
    check_send_rate(sender.id)
    try:
        return store_message(db, conv, sender, body, client_msg_id), True
    except IntegrityError:
        db.rollback()
        existing = find_by_client_id(db, conv.id, sender.id, client_msg_id)
        if existing is None:
            raise
        return existing, False


def store_message(db: Session, conv: Conversation, sender: User, body: str, client_msg_id: str | None = None) -> Message:
    body = (body or "").strip()
    if not body:
        raise AppError(422, "validation_error", "Message cannot be empty", [{"field": "body", "message": "required"}])
    if len(body) > MAX_BODY:
        raise AppError(422, "validation_error", f"Message exceeds {MAX_BODY} characters", [{"field": "body", "message": "too long"}])
    # Re-check BR-8 at send time (a match may have been withdrawn).
    if not is_matched(db, conv.investor_id, conv.business_id):
        raise forbidden("This conversation is no longer between matched parties")
    m = Message(conversation_id=conv.id, sender_id=sender.id, ciphertext=b"", nonce=b"")
    db.add(m)
    db.flush()
    m.nonce, m.ciphertext = encrypt_body(conv.id, body)
    if client_msg_id:
        db.add(MessageClientId(conversation_id=conv.id, sender_id=sender.id, client_msg_id=client_msg_id, message_id=m.id))
        db.flush()
    conv.last_message_at = utcnow()
    for p in conv.participants:
        if p.user_id != sender.id:
            notify(db, p.user_id, "message", "New message", None, f"/dashboard/messages/{conv.id}")
    db.commit()
    return m


def unread_count(db: Session, conv_id: int, user_id: int) -> int:
    return db.scalar(select(func.count()).where(Message.conversation_id == conv_id, Message.sender_id != user_id,
                                                Message.read_flag.is_(False))) or 0


def counterpart_name(db: Session, conv: Conversation, user: User) -> dict:
    if user.role == "investor":
        bp = db.get(BusinessProfile, conv.business_id)
        return {"user_id": bp.user_id, "name": bp.name, "role": "business", "profile_id": bp.id}
    ip = db.get(InvestorProfile, conv.investor_id)
    return {"user_id": ip.user_id, "name": ip.display_name, "role": "investor", "profile_id": ip.id}


def conversation_out(db: Session, conv: Conversation, user: User) -> dict:
    out = {"id": conv.id, "investor_id": conv.investor_id, "business_id": conv.business_id, "created_at": conv.created_at.isoformat(),
           "last_message_at": conv.last_message_at.isoformat() if conv.last_message_at else None,
           "unread": unread_count(db, conv.id, user.id), "encryption": ENCRYPTION_LEVEL}
    if user.role in ("investor", "business"):
        out["counterpart"] = counterpart_name(db, conv, user)
    return out


def ensure_participants(conv: Conversation, user_ids: list[int]) -> None:
    present = {p.user_id for p in conv.participants}
    for uid in user_ids:
        if uid not in present:
            conv.participants.append(ConversationParticipant(user_id=uid))


class ConnectionManager:
    def __init__(self) -> None:
        # Single-process, single-event-loop registry. Multi-instance fan-out would need a broker (e.g. Redis pub/sub).
        self.rooms: dict[int, set[WebSocket]] = defaultdict(set)

    async def join(self, conv_id: int, ws: WebSocket) -> None:
        self.rooms[conv_id].add(ws)

    async def leave(self, conv_id: int, ws: WebSocket) -> None:
        room = self.rooms.get(conv_id)
        if room is not None:
            room.discard(ws)
            if not room:
                self.rooms.pop(conv_id, None)

    async def broadcast(self, conv_id: int, payload: dict) -> None:
        for ws in list(self.rooms.get(conv_id, ())):
            try:
                await ws.send_json(payload)
            except Exception:  # noqa: BLE001
                logger.error("websocket delivery failed conv=%s", conv_id)
                await self.leave(conv_id, ws)


manager = ConnectionManager()
