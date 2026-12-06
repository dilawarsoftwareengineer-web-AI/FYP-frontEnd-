"""Append-only audit logging (BR-12)."""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.database.models import AuditLog


def audit(db: Session, actor_id: int | None, action: str, entity: str, entity_id: Any = None, details: dict | None = None, commit: bool = False) -> AuditLog:
    entry = AuditLog(actor_id=actor_id, action=action, entity=entity, entity_id=None if entity_id is None else str(entity_id), details=details or {})
    db.add(entry)
    if commit:
        db.commit()
    return entry
