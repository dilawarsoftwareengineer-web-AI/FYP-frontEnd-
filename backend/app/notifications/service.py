from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Notification

# Types a user may switch off; "verification" (admin decisions, re-upload requests) is always delivered.
CONFIGURABLE_TYPES = ("introduction", "message", "review", "report")
MANDATORY_TYPES = ("verification",)


def disabled_types(db: Session, user_id: int) -> set[str]:
    from app.engagement.models import NotificationPreference
    pref = db.scalar(select(NotificationPreference).where(NotificationPreference.user_id == user_id))
    return set(pref.disabled_types or []) if pref else set()


def notify(db: Session, user_id: int, type: str, title: str, body: str | None = None, link: str | None = None) -> Notification | None:
    """Create an in-app notification unless the user has opted out of this (non-mandatory) type."""
    if type not in MANDATORY_TYPES and type in disabled_types(db, user_id):
        return None
    n = Notification(user_id=user_id, type=type, title=title[:200], body=body[:1000] if body else None, link=link)
    db.add(n)
    return n


def notification_out(n: Notification) -> dict:
    return {"id": n.id, "type": n.type, "title": n.title, "body": n.body, "link": n.link, "is_read": n.is_read,
            "created_at": n.created_at.isoformat()}
