"""API-23 GET /api/businesses/{id}/charts/{type}."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.api import visible_business
from app.core.errors import AppError
from app.database.models import FinancialRecord, User
from app.database.session import get_db
from app.security.deps import get_current_user
from app.visualization.service import CHART_TYPES, chart_data, chart_png

router = APIRouter(prefix="/api", tags=["visualization"])


@router.get("/businesses/{business_id}/charts/{chart_type}", summary="Chart data (JSON) or image (format=png)")
def chart(business_id: int, chart_type: str, format: str = Query("json", pattern="^(json|png)$"),
          user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if chart_type not in CHART_TYPES:
        raise AppError(404, "not_found", f"Unknown chart type; use one of {', '.join(CHART_TYPES)}")
    b = visible_business(db, business_id, user)
    recs = db.scalars(select(FinancialRecord).where(FinancialRecord.business_id == b.id).order_by(FinancialRecord.year)).all()
    data = chart_data(recs, chart_type)
    if format == "png":
        return Response(chart_png(data), media_type="image/png")
    return data
