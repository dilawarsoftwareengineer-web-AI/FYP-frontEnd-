"""API-21 analytics and API-22 fundability report."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics import dual, report, service
from app.core.errors import AppError
from app.database.models import BusinessProfile, FinancialRecord, User
from app.database.session import get_db
from app.security.deps import get_current_user, require_role

router = APIRouter(prefix="/api", tags=["analytics"])


def visible_business(db: Session, business_id: int, user: User) -> BusinessProfile:
    b = db.get(BusinessProfile, business_id)
    if b is None:
        raise AppError(404, "not_found", "Business not found")
    if user.role == "business" and b.user_id != user.id:
        raise AppError(403, "forbidden", "You can only view analytics for your own business")
    return b


@router.get("/businesses/me/fundability-report", summary="Fundability Diagnostic Report PDF (API-22)",
            response_class=Response, responses={200: {"content": {"application/pdf": {}}}})
def fundability_report(user: User = Depends(require_role("business")), db: Session = Depends(get_db)):
    b = db.scalar(select(BusinessProfile).where(BusinessProfile.user_id == user.id))
    if b is None:
        raise AppError(409, "incomplete_profile", "Create your business profile first", {"missing": ["profile"]})
    recs = db.scalars(select(FinancialRecord).where(FinancialRecord.business_id == b.id).order_by(FinancialRecord.year)).all()
    missing = report.missing_fields(b, recs)
    if missing:
        raise AppError(409, "incomplete_profile", "Profile is incomplete", {"missing": missing})
    pdf = report.build_pdf(b, recs, service.business_analytics(db, b.id), report.peer_benchmark(db, b, recs))
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="fundability-report-{b.id}.pdf"', "Cache-Control": "no-store"})


@router.get("/businesses/{business_id}/analytics", summary="Prediction, risk, ROI, health, runway (API-21)")
def analytics(business_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = visible_business(db, business_id, user)
    return service.business_analytics(db, b.id)


@router.get("/businesses/{business_id}/predictions", summary="Prediction history (owner or investor/admin)")
def predictions(business_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = visible_business(db, business_id, user)
    return {"business_id": b.id, "items": service.prediction_history(db, b.id)}


@router.get("/analytics/model", summary="Model card / metrics for the funding-success model")
def model_info(user: User = Depends(get_current_user)):
    from app.analytics import predictor
    _, meta = predictor.load()
    return meta


# ---------------------------------------------------------------- dual-model assessment (owner or admin only; investors do not see model internals)
@router.get("/businesses/{business_id}/assessment", summary="Run both models, compare them and return the assessment")
def assessment(business_id: int, user: User = Depends(require_role("business", "admin")), db: Session = Depends(get_db)):
    b = visible_business(db, business_id, user)
    result = dual.assess(db, b.id)
    if result["status"] == "ok" and result["v1"]["status"] != "ok":
        # the failure is already stored and logged; the experimental model is not offered instead
        raise AppError(503, "production_model_unavailable", result["final"]["explanation"])
    return result


@router.get("/businesses/{business_id}/assessments", summary="Assessment history (owner or admin)")
def assessments(business_id: int, user: User = Depends(require_role("business", "admin")), db: Session = Depends(get_db)):
    b = visible_business(db, business_id, user)
    return {"business_id": b.id, "items": dual.history(db, b.id)}


@router.get("/admin/models", summary="Both models: definitions, evaluation and file integrity")
def admin_models(user: User = Depends(require_role("admin"))):
    return dual.registry()


@router.get("/admin/model-comparisons", summary="Comparison log, newest first")
def admin_comparisons(status: str | None = None, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return {"items": dual.logs(db, status)}
