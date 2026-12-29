"""Verification service: runs Algorithm 2 for a business and persists results."""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.verification import checks, classify, documents, engine, explain, qr, quality, vision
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
    out = {k: getattr(b, k, None) for k in ("name", "owner_name", "owner_cnic", "registration_number")}
    # added only when filled in, so decisions recorded before these fields existed still match
    out |= {k: v for k in ("ntn_number", "business_address") if (v := getattr(b, k, None))}
    if "business_address" in out and b.city:
        out["city"] = b.city
    return out


def document_set_key(docs: dict, profile: dict) -> str:
    """Identifies what an administrator reviewed: the latest document files and the identity details."""
    payload = [sorted((t, d.sha256) for t, d in docs.items()), profile]
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def review_key(db: Session, business) -> str:
    """Fingerprint of what a reviewer decides on: scored documents, plus supporting ones with flagged findings."""
    docs = latest_documents(db, business.id)
    results = latest_results(db, [d.id for d in docs.values()])
    relevant = {t: d for t, d in docs.items() if t in engine.DOC_TYPES
                or any(f.get("flag") for f in ((getattr(results.get(d.id), "findings", None) or {}).get("items") or []))}
    return document_set_key(relevant, profile_dict(business))


def add_event(db: Session, doc, status: str, reason: str | None = None, actor_id: int | None = None) -> None:
    db.add(_m().DocumentEvent(document_id=doc.id, business_id=doc.business_id, status=status,
                              reason=reason[:500] if reason else None, actor_id=actor_id))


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
    docs = db.scalars(select(m.VerificationDocument).where(m.VerificationDocument.business_id == business_id,
                                                      m.VerificationDocument.removed_at.is_(None))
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
    extracted, findings, matched = {}, [], 0
    category = codes = None
    scored = doc.doc_type in engine.DOC_TYPES
    try:
        data = load_bytes(doc.storage_key)
        originals = engine.decode_to_images(data, doc.content_type)
        images = [engine.preprocess(i) for i in originals]
        text, conf, ocr_engine = engine.run_ocr(images)
        if not text.strip():
            doc.status = "unreadable"
            doc.status_message = f"No text could be read from this document. {quality.advice(originals)}"
        else:
            outcome.readable = True
            if scored:
                outcome.fields = engine.extract_fields(text, doc.doc_type)
                outcome.similarities, outcome.rules = engine.compare_document(outcome.fields, profile)
            extracted, findings, matched = documents.analyse(text, doc.doc_type, profile)
            if doc.doc_type == "registration":
                codes, problems = qr.inspect(data, doc.content_type, originals)
                findings.extend({"code": c, "message": qr.MESSAGES[c], "flag": True} for c in problems)
            category, rejected = _category_check(text, data, doc)
            if category is not None:
                findings.extend(category.pop("findings"))
            doc.ocr_text_ref = save_bytes(text.encode("utf-8"), "ocr")
            if doc.doc_type == "bank":
                checks.set_identifiers(db, doc.business_id, "account", checks.account_numbers(text))
            doc.status = "processed"
            doc.status_message = f"OCR confidence {conf:.2f}; {len(outcome.fields if scored else extracted)} field(s) extracted"
            if rejected:  # a rejected upload contributes no evidence
                outcome = engine.DocOutcome(doc_type=doc.doc_type, readable=False)
                doc.status, doc.status_message = "failed", rejected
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
            extracted=extracted,
            findings={"matched": matched, "items": findings, **({"category": category} if category else {}),
                      **({"codes": codes} if codes else {})},
        ))
    return outcome


def _category_check(text: str, data: bytes, doc) -> tuple[dict | None, str | None]:
    """(what was observed, rejection message). Rejection needs enforce mode and two methods that agree."""
    mode = settings.document_classification_mode
    if mode == "off":
        return None, None
    rules = classify.classify(text, doc.doc_type)
    seen = vision.observe(engine.decode_to_images(data, doc.content_type)[0]) if vision.enabled() else None
    model_type = vision.AS_RULE_TYPE.get(seen["page"]["detected_type"]) if seen and seen["status"] == "ok" else None
    wrong = rules["matches"] is False
    agreed = wrong and model_type is not None and model_type not in classify.ACCEPTS[doc.doc_type]
    findings = []
    if wrong:
        findings.append({"code": "wrong_document_type", "message": classify.message(rules["detected"], doc.doc_type),
                         "flag": True})
    observed = {"mode": mode, "rules": rules, "vision": seen, "findings": findings,
                "proposed": "reject" if agreed else "review" if wrong else "accept" if rules["matches"] else "no_opinion"}
    rejected = findings[0]["message"] if mode == "enforce" and agreed else None
    return observed, rejected


def process_verification(db: Session, business_id: int, actor_id: int | None = None) -> dict:
    """Run Algorithm 2 over the latest document of each type and store the outcome."""
    m = _m()
    business = db.get(m.BusinessProfile, business_id)
    if business is None:
        raise ValueError("business not found")
    docs = latest_documents(db, business_id)
    profile = profile_dict(business)
    outcomes = []
    before = {d.id: d.status for d in docs.values()}
    for doc in docs.values():
        doc.status = "processing"
        outcome = _process_document(db, doc, profile)
        if doc.doc_type in engine.DOC_TYPES:  # only these count toward the Trust Score
            outcomes.append(outcome)
        if before[doc.id] != doc.status:
            add_event(db, doc, doc.status, doc.status_message)
    # A newer upload (or a withdrawal) while this ran makes these results stale; that change has its own run.
    if {d.id for d in latest_documents(db, business_id).values()} != set(before):
        db.rollback()
        logger.info("verification for business %s superseded; results discarded", business_id)
        business = db.get(m.BusinessProfile, business_id)
        return {"superseded": True, "trust_score": business.trust_score, "badge": business.badge}
    db.flush()
    scored_count = sum(1 for t in docs if t in engine.DOC_TYPES)
    result = engine.trust_score(outcomes, uploaded=scored_count, threshold=_threshold())

    hashes = [d.sha256 for d in docs.values()]
    dup = bool(hashes) and db.scalar(select(m.VerificationDocument.id).where(
        m.VerificationDocument.sha256.in_(hashes), m.VerificationDocument.business_id != business_id).limit(1)) is not None
    indicators = engine.fraud_indicators(outcomes, profile, duplicate_hash=dup)
    for doc_type, doc in docs.items():
        found = latest_results(db, [doc.id]).get(doc.id)
        for f in ((found.findings or {}).get("items") or []) if found is not None else []:
            if f.get("flag"):
                indicators.append({"indicator": f"{f['code']}_{doc_type}", "severity": "medium"})
    if len(set(hashes)) < len(hashes):
        indicators.append({"indicator": "same_file_submitted_in_two_categories", "severity": "medium"})
    result["fraud_indicators"] = indicators

    open_flags = checks.evaluate(db, business)
    indicators += [{"indicator": f"check_{r.code}", "severity": "medium"} for r in open_flags]

    # A flagged document set is never verified automatically: it stays Pending until an administrator decides.
    reviewed = reviewed_decision(db, business_id, review_key(db, business))
    if reviewed == "verified" and open_flags:
        reviewed = None  # a flag raised after the approval sends it back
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
    # a rule check asks for review; it is not an allegation, so it raises no fraud alert
    for ind in [i for i in indicators if not i["indicator"].startswith(("check_", "wrong_document_type"))] if reviewed is None else []:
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


def sections(db: Session, business) -> list[dict]:
    """The upload sections with the current document, result and verification status of each category."""
    docs = latest_documents(db, business.id)
    results = latest_results(db, [d.id for d in docs.values()])
    profile = profile_dict(business)

    def item(doc_type: str) -> dict:
        d = docs.get(doc_type)
        base = {"doc_type": doc_type, "label": documents.LABELS[doc_type], "document": None}
        if d is None:
            return base
        r = results.get(d.id)
        items = ((getattr(r, "findings", None) or {}).get("items") or [])
        state = documents.verification_status(d, r)
        base["document"] = {
            "document_id": d.id, "original_filename": d.original_filename, "content_type": d.content_type,
            "size_bytes": d.size_bytes, "status": d.status, "message": d.status_message, "uploaded_at": d.uploaded_at,
            "processed_at": d.processed_at, "verification_status": state, "review_reason": d.review_reason,
            "reviewed_at": d.reviewed_at, "extracted": (r.extracted if r else None) or {},
            "findings": [{"code": f["code"], "message": f["message"]} for f in items],
            # removing is limited to clean supporting documents, so evidence cannot be withdrawn
            "removable": doc_type in documents.SUPPORTING_TYPES and d.review_status is None
            and not any(f.get("flag") for f in items),
            **explain.document_state(d, r), "comparison": explain.comparison(d, r, profile),
        }
        return base

    return [{"key": key, "title": title, "requirement": requirement, "description": description,
             "items": [item(t) for t in types]}
            for key, title, requirement, description, types in documents.SECTIONS]


def status(db: Session, business) -> dict:
    docs = latest_documents(db, business.id)
    results = latest_results(db, [d.id for d in docs.values()])
    m = _m()
    record = db.scalar(select(m.TrustScoreRecord).where(
        m.TrustScoreRecord.business_id == business.id, m.TrustScoreRecord.source == "computed")
        .order_by(m.TrustScoreRecord.id.desc()).limit(1))
    history = db.scalars(select(m.TrustScoreRecord).where(m.TrustScoreRecord.business_id == business.id)
                         .order_by(m.TrustScoreRecord.id.desc()).limit(10)).all()
    return {
        "business_name": business.name,
        "assessment": explain.score_explanation(business, record, docs, results, _threshold()),
        "score_history": [{"score": h.score, "badge": h.badge, "source": h.source, "reason": h.reason,
                           "created_at": h.created_at} for h in history],
        "sections": sections(db, business),
        "ntn_number": business.ntn_number,
        "business_address": business.business_address,
        "income_tax_exception": business.income_tax_exception,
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
