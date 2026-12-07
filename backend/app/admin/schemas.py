"""OpenAPI response schemas shared by the API-COVERAGE endpoints (error envelope, pagination, admin analytics)."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Any = None


class ErrorEnvelope(BaseModel):
    """Contract section 5 error envelope, produced by app.core.errors for every non-2xx response."""
    error: ErrorBody
    request_id: str | None = None


def errors(*codes: int) -> dict:
    """`responses=` helper so OpenAPI documents the error envelope for the listed status codes."""
    return {c: {"model": ErrorEnvelope} for c in codes}


class SeriesPoint(BaseModel):
    period_start: str
    count: int


class TimeSeriesOut(BaseModel):
    period_days: int
    bucket: Literal["day", "week"]
    start: str
    end: str
    series: dict[str, list[SeriesPoint]]
    totals: dict[str, int]
    source: str


class ProfileReportOut(BaseModel):
    id: int
    reporter_id: int | None
    target_type: Literal["business", "investor"]
    target_id: int
    reason: str
    status: Literal["open", "upheld", "dismissed"]
    created_at: str
    resolved_by: int | None = None
    resolution_reason: str | None = None
    resolved_at: str | None = None


class ProfileReportPage(BaseModel):
    items: list[ProfileReportOut]
    total: int
    page: int
    size: int
