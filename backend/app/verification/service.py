"""Verification service: runs Algorithm 2 for a business and persists results."""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.verification import engine
from app.verification.files import load_bytes, save_bytes

logger = logging.getLogger("venturebridge.verification")


def _m():
    import app.database.models as m
    return m


def _threshold() -> int:
    try:
        from app.core.config import settings
        return int(getattr(settings, "trust_score_verified_threshold", engine.VERIFIED_THRESHOLD))
    except Exception:  # noqa: BLE001
        return engine.VERIFIED_THRESHOLD


def profile_dict(b) -> dict:
    return {k: getattr(b, k, None) for k in ("name", "owner_name", "owner_cnic", "registration_number")}


def document_set_key(docs: dict, profile: dict) -> str:
    """Identifies what an administrator reviewed: the latest document files and the identity details."""
    payload = [sorted((t, d.sha256) for t, d in docs.items()), profile]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def reviewed_decision(db: Session, business_id: int, key: str) -> str | None:
    """Badge an administrator chose for exactly this document set, if that decision still stands."""
    m = _m()
    last = db.scalar(select(m.TrustScoreRecord).where(
        m.TrustScoreRecord.business_id == business_id, m.TrustScoreRecord.source.in_(("override", "reupload")))
        .order_by(m.TrustScoreRecord.id.desc()).limit(1))
    if last is None or last.source != "override" or (last.details or {}).get("document_set") != key:
        return None
    return last.badge


def latest_computed_details(db: Session, business_id: int) -> dict:
    m = _m()
    last = db.scalar(select(m.TrustScoreRecord).where(
        m.TrustScoreRecord.business_id == business_id, m.TrustScoreRecord.source == "computed")
        .order_by(m.TrustScoreRecord.id.desc()).limit(1))
    return (last.details or {}) if last else {}


def latest_documents(db: Session, business_id: int) -> dict:
    m = _m()
    docs = db.scalars(select(m.VerificationDocument).where(m.VerificationDocument.business_id == business_id)
                      .order_by(m.VerificationDocument.uploaded_at.desc(), m.VerificationDocument.id.desc())).all()
    latest: dict = {}
    for d in docs:
        latest.setdefault(d.doc_type, d)
    return latest


def latest_results(db: Session, document_ids: list[int]) -> dict:
    """Newest VerificationResult per document id."""
    m = _m()
    rows = db.scalars(select(m.VerificationResult).where(m.VerificationResult.document_id.in_(document_ids))
                      .order_by(m.VerificationResult.id.desc())).all()
    latest: dict = {}
    for r in rows:
        latest.setdefault(r.document_id, r)
    return latest


def result_fields(r) -> dict:
    """OCR similarity and rule outcomes shown to the owner (FR-4.3, FR-4.4). No extracted text or CNIC."""
    if r is None:
        return {"similarity": None, "rules_passed": None, "rules_total": None, "checks": []}
    return {"similarity": r.similarity, "rules_passed": r.rules_passed, "rules_total": r.rules_total,
            "checks": [{"name": k.replace("_", " "), "passed": v} for k, v in (r.rule_details or {}).items()]}


def _process_document(db: Session, doc, profile: dict) -> engine.DocOutcome:
    m = _m()
    outcome = engine.DocOutcome(doc_type=doc.doc_type, readable=False)
    ocr_engine = None
    try:
        data = load_bytes(doc.storage_key)
        images = [engine.preprocess(i) for i in engine.decode_to_images(data, doc.content_type)]
        text, conf, ocr_engine = engine.run_ocr(images)
        if not text.strip():
            doc.status, doc.status_message = "unreadable", "No text could be read from this document"
        else:
            outcome.readable = True
            outcome.fields = engine.extract_fields(text, doc.doc_type)
            outcome.similarities, outcome.rules = engine.compare_document(outcome.fields, profile)
            doc.ocr_text_ref = save_bytes(text.encode("utf-8"), "ocr")
            doc.status = "processed"
            doc.status_message = f"OCR confidence {conf:.2f}; {len(outcome.fields)} field(s) extracted"
    except engine.OCRUnavailable as exc:
        doc.status, doc.status_message = "failed", f"OCR engine unavailable: {exc}. Document not verified."
        logger.warning("OCR unavailable for document %s: %s", doc.id, exc)
    except Exception as exc:  # noqa: BLE001
        doc.status, doc.status_message = "failed", "Document could not be processed"
        logger.exception("verification failed for document %s: %s", doc.id, exc)
    doc.processed_at = datetime.now(timezone.utc)
    if outcome.readable:
        sims = list(outcome.similarities.values())
        db.add(m.VerificationResult(
            document_id=doc.id, business_id=doc.business_id, ocr_engine=ocr_engine,
            field_similarities={k: round(v, 4) for k, v in outcome.similarities.items()},
            similarity=(sum(sims) / len(sims)) if sims else None,
            rules_passed=sum(1 for v in outcome.rules.values() if v), rules_total=len(outcome.rules),
            rule_details={k: bool(v) for k, v in outcome.rules.items()},
        ))
    return outcome


def process_verification(db: Session, business_id: int, actor_id: int | None = None) -> dict:
    """Run Algorithm 2 over the latest document of each type and store the outcome."""
    m = _m()
    business = db.get(m.BusinessProfile, business_id)
    if business is None:
        raise ValueError("business not found")
    docs = latest_documents(db, business_id)
    profile = profile_dict(business)
    outcomes = []
    for doc in docs.values():
        doc.status = "processing"
        outcomes.append(_process_document(db, doc, profile))
    result = engine.trust_score(outcomes, uploaded=len(docs), threshold=_threshold())

    hashes = [d.sha256 for d in docs.values()]
    dup = bool(hashes) and db.scalar(select(m.VerificationDocument.id).where(
        m.VerificationDocument.sha256.in_(hashes), m.VerificationDocument.business_id != business_id).limit(1)) is not None
    indicators = engine.fraud_indicators(outcomes, profile, duplicate_hash=dup)
    result["fraud_indicators"] = indicators

    # A flagged document set is never verified automatically: it stays Pending until an administrator decides.
    reviewed = reviewed_decision(db, business_id, document_set_key(docs, profile))
    held = reviewed is None and bool(indicators)
    if reviewed is not None:
        result["badge"] = reviewed
    elif held:
        result["badge"] = "pending"
    result["held_for_review"] = held
    newly_held = held and not latest_computed_details(db, business_id).get("held_for_review")

    old_badge = business.badge
    business.trust_score, business.badge = result["trust_score"], result["badge"]
    db.add(m.TrustScoreRecord(business_id=business_id, score=result["trust_score"], badge=result["badge"], source="computed",
                              details={"components": result["components"], "readable": result["readable"],
                                       "documents": {t: d.status for t, d in docs.items()}, "fraud_indicators": indicators,
                                       "held_for_review": held}))
    if newly_held:
        from app.notifications.service import notify
        notify(db, business.user_id, "verification", "Your documents are being reviewed",
               "An administrator will check them before the Verified badge is decided.", "/dashboard/verification")
    for ind in indicators if reviewed is None else []:
        db.add(m.FraudAlert(business_id=business_id, metric=f"verification:{ind['indicator']}", severity=ind["severity"],
                            details=ind))
    try:
        from app.core.audit import audit
        audit(db, actor_id, "verification.computed", "business", business_id,
              {"trust_score": result["trust_score"], "badge": result["badge"], "previous_badge": old_badge})
    except Exception:  # noqa: BLE001
        logger.exception("audit write failed")
    db.flush()
    try:  # Algorithm 2 line 14: trigger re-tiering
        from app.ranking.service import recompute_tier
        result["tier"] = recompute_tier(db, business_id, reason="trust_score_changed")["tier"]
    except Exception:  # noqa: BLE001
        logger.exception("re-tiering after verification failed")
    try:  # cached recommendations containing this business are now stale
        db.query(m.Recommendation).filter(m.Recommendation.business_id == business_id).delete()
    except Exception:  # noqa: BLE001
        logger.exception("recommendation cache invalidation failed")
    db.commit()
    return result


def status(db: Session, business) -> dict:
    docs = latest_documents(db, business.id)
    results = latest_results(db, [d.id for d in docs.values()])
    return {
        "trust_score": business.trust_score,
        "badge": business.badge,
        "tier": business.tier,
        "under_review": business.badge == "pending" and bool(latest_computed_details(db, business.id).get("held_for_review")),
        "ocr_engines": engine.ocr_engines(),
        "documents": [
            {"document_id": d.id, "doc_type": t, "status": d.status, "message": d.status_message,
             "original_filename": d.original_filename, "uploaded_at": d.uploaded_at, "processed_at": d.processed_at,
             **result_fields(results.get(d.id))}
            for t, d in sorted(docs.items())
        ],
        "missing": [t for t in engine.DOC_TYPES if t not in docs],
    }
