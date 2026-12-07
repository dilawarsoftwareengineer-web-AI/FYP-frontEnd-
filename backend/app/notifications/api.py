"""Notifications (FR-8.5)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.errors import not_found
from app.core.pagination import PageParams, paginate
from app.database.models import Notification, User
from app.database.session import get_db
from app.notifications.service import notification_out
from app.admin.schemas import errors
from app.security.deps import get_current_user

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("")
def list_notifications(unread_only: bool = Query(False), params: PageParams = Depends(), user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    stmt = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    out = paginate(db, stmt.order_by(Notification.created_at.desc(), Notification.id.desc()), params, notification_out)
    out["unread"] = db.scalar(select(func.count()).where(Notification.user_id == user.id, Notification.is_read.is_(False)))
    return out


@router.get("/unread-count")
def unread_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"unread": db.scalar(select(func.count()).where(Notification.user_id == user.id, Notification.is_read.is_(False)))}


def _set_read(notification_id: int, value: bool, user: User, db: Session) -> dict:
    n = db.get(Notification, notification_id)
    if not n or n.user_id != user.id:  # other users' notifications are indistinguishable from missing ones
        raise not_found("Notification")
    n.is_read = value
    db.commit()
    return notification_out(n)


@router.post("/{notification_id}/read", responses=errors(401, 404))
def mark_read(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _set_read(notification_id, True, user, db)


@router.patch("/{notification_id}/read", responses=errors(401, 404))
def mark_read_patch(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """CONTRACT 7.1 form (PATCH) of the mark-read action."""
    return _set_read(notification_id, True, user, db)


@router.post("/{notification_id}/unread", responses=errors(401, 404))
@router.patch("/{notification_id}/unread", responses=errors(401, 404))
def mark_unread(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _set_read(notification_id, False, user, db)


@router.post("/read-all")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    res = db.execute(update(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False)).values(is_read=True))
    db.commit()
    return {"updated": res.rowcount}
