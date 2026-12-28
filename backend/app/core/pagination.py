from __future__ import annotations

from typing import Any

from fastapi import Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session


class PageParams:
    def __init__(self, page: int = Query(1, ge=1, le=1_000_000), size: int = Query(20, ge=1, le=100)):
        self.page, self.size = page, size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


def paginate(db: Session, stmt, params: PageParams, serialize) -> dict[str, Any]:
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.offset(params.offset).limit(params.size)).all()
    return {"items": [serialize(r) for r in rows], "total": total, "page": params.page, "size": params.size}
