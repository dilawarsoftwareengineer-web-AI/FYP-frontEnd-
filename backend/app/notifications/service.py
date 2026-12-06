from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.models import Notification


def notify(db: Session, user_id: int, type: str, title: str, body: str | None = None, link: str | None = None) -> Notification:
    n = Notification(user_id=user_id, type=type, title=title[:200], body=body[:1000] if body else None, link=link)
    db.add(n)
    return n


def notification_out(n: Notification) -> dict:
    return {"id": n.id, "type": n.type, "title": n.title, "body": n.body, "link": n.link, "is_read": n.is_read,
            "created_at": n.created_at.isoformat()}
