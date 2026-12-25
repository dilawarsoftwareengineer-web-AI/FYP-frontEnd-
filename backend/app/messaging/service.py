"""Messaging domain logic: BR-8 match eligibility and end-to-end encrypted storage (FR-8.4).

The sender's browser encrypts (src/lib/e2e.ts); the server checks that the envelope names the current keys of
both parties and stores ciphertext it cannot read. Rows with key_version 1 predate this and were encrypted by
the server, which still decrypts them so that history is not lost.
"""
from __future__ import annotations

import base64
import binascii
import logging
import re
from collections import defaultdict

from fastapi import WebSocket
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.crypto import decrypt
from app.core.errors import AppError, forbidden, not_found
from app.database.models import (BusinessProfile, Conversation, ConversationParticipant, InvestorProfile, Introduction, Message,
                                 Recommendation, User, utcnow)
from app.core.ratelimit import limiter
from app.messaging.models import ChatKey, MessageClientId
from app.notifications.service import notify

logger = logging.getLogger("venturebridge.messaging")
MAX_CIPHERTEXT = 4000 * 4 + 16  # 4000 characters of up to 4 UTF-8 bytes each, plus the GCM tag
MAX_FRAME_BYTES = 32 * 1024  # raw WebSocket frame limit (JSON envelope with base64 ciphertext and two keys)
SEND_LIMIT = 20  # messages per sender per window (REST + WS combined)
SEND_WINDOW_SECONDS = 10.0
CLIENT_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
ENCRYPTION_LEVEL = "end-to-end (ECDH P-256, AES-256-GCM); TLS in transit"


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


def decrypt_body(m: Message) -> str | None:
    try:
        return decrypt(settings.message_key_bytes, m.nonce, m.ciphertext, _aad(m.conversation_id)).decode("utf-8")
    except Exception:  # noqa: BLE001
        logger.error("failed to decrypt message id=%s", m.id)
        return None


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def message_out(m: Message, client_msg_id: str | None = None) -> dict:
    out = {"client_msg_id": client_msg_id, "msg_id": m.id, "conversation_id": m.conversation_id, "sender_id": m.sender_id,
           "body": None, "e2e": None, "decryption_failed": False, "sent_at": m.sent_at.isoformat(), "read": m.read_flag}
    if m.key_version == 2:
        out["e2e"] = {"ciphertext": _b64(m.ciphertext), "iv": _b64(m.nonce), "sender_key": m.sender_key,
                      "recipient_key": m.recipient_key}
    else:
        out["body"] = decrypt_body(m)
        out["decryption_failed"] = out["body"] is None
    return out


def public_key_of(db: Session, user_id: int) -> str | None:
    return db.scalar(select(ChatKey.public_key).where(ChatKey.user_id == user_id))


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


def store_message_idempotent(db: Session, conv: Conversation, sender: User, envelope,
                             client_msg_id: str | None = None) -> tuple[Message, bool]:
    """Store a message; a repeated (conversation, sender, client_msg_id) returns the original (created=False)."""
    from sqlalchemy.exc import IntegrityError

    client_msg_id = validate_client_msg_id(client_msg_id)
    existing = find_by_client_id(db, conv.id, sender.id, client_msg_id)
    if existing:
        return existing, False
    check_send_rate(sender.id)
    try:
        return store_message(db, conv, sender, envelope, client_msg_id), True
    except IntegrityError:
        db.rollback()
        existing = find_by_client_id(db, conv.id, sender.id, client_msg_id)
        if existing is None:
            raise
        return existing, False


def _invalid(message: str) -> AppError:
    return AppError(422, "validation_error", message, [{"field": "e2e", "message": "invalid"}])


def _decode(envelope, field: str, low: int, high: int) -> bytes:
    value = envelope.get(field)
    if not isinstance(value, str) or len(value) > (high + 2) // 3 * 4:
        raise _invalid(f"Encrypted message field '{field}' is missing or too long")
    try:
        data = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise _invalid(f"Encrypted message field '{field}' is not base64") from None
    if not low <= len(data) <= high:
        raise _invalid(f"Encrypted message field '{field}' has the wrong size")
    return data


def store_message(db: Session, conv: Conversation, sender: User, envelope, client_msg_id: str | None = None) -> Message:
    if not isinstance(envelope, dict):
        raise _invalid("Messages must be encrypted by the sender")
    ciphertext = _decode(envelope, "ciphertext", 17, MAX_CIPHERTEXT)  # 16-byte tag plus at least one byte
    iv = _decode(envelope, "iv", 12, 12)
    mine = public_key_of(db, sender.id)
    if not mine:
        raise AppError(409, "no_chat_key", "Set up secure chat before sending messages")
    peer = next((public_key_of(db, p.user_id) for p in conv.participants if p.user_id != sender.id), None)
    if not peer:
        raise AppError(409, "recipient_no_key", "The other person has not set up secure chat yet")
    if envelope.get("sender_key") != mine or envelope.get("recipient_key") != peer:
        raise AppError(409, "chat_key_changed", "A chat key changed. Reload the conversation and send again")
    # Re-check BR-8 at send time (a match may have been withdrawn).
    if not is_matched(db, conv.investor_id, conv.business_id):
        raise forbidden("This conversation is no longer between matched parties")
    m = Message(conversation_id=conv.id, sender_id=sender.id, ciphertext=ciphertext, nonce=iv, key_version=2,
                sender_key=mine, recipient_key=peer)
    db.add(m)
    db.flush()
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
        out["peer_key"] = public_key_of(db, out["counterpart"]["user_id"])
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
