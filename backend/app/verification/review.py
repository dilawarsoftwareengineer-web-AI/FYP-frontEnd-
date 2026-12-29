"""Reviewer and business actions: manual confirmations, overrides, decisions, appeals, warning lists."""
from __future__ import annotations

import csv
import io
from datetime import date
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.database.models as m
from app.core.audit import audit
from app.core.errors import AppError
from app.notifications.service import notify
from app.verification import checks, service

REASON_CODES = {
    "approve": {"documents_consistent": "Documents are consistent", "official_source_confirmed": "Confirmed on an official source",
                "flags_explained": "Flags were explained"},
    "reject": {"details_mismatch": "Details do not match", "not_found_in_registry": "Not found or not active in the registry",
               "warning_list_confirmed": "Listed on a warning list", "documents_not_acceptable": "Documents are not acceptable"},
    "resubmission": {"unreadable": "Unreadable", "wrong_document": "Wrong document", "outdated": "Out of date",
                     "incomplete": "Incomplete"},
    # A marker for another look. It does not change the badge or the score.
    "escalate": {"second_opinion": "Needs a second opinion", "suspected_alteration": "Suspected alteration",
                 "policy_question": "Policy question"},
}
OUTCOMES = {"approve": "verified", "reject": "failed_verification", "resubmission": "incomplete",
            "complaint": "confirmed_fraud", "escalate": "escalated"}
CORRECTABLE = ("name", "owner", "ntn", "address", "account_holder", "tax_year", "registration_no", "bank")
MANUAL_STATUSES = {"registration_secp": ("active", "inactive", "struck_off", "not_found", "not_applicable"),
                   "tax_status_fbr": ("active", "inactive", "not_found", "not_applicable")}
LIST_COLUMNS = ("entity_name", "list_type", "source_url", "list_date")
MAX_CSV_ROWS = 5000


def business_or_404(db: Session, business_id: int):
    business = db.get(m.BusinessProfile, business_id)
    if business is None:
        raise AppError(404, "not_found", "Business not found")
    return business


def require_reason_code(decision: str, reason_code: str) -> None:
    if reason_code not in REASON_CODES[decision]:
        raise AppError(422, "invalid_reason_code", f"reason_code must be one of {', '.join(REASON_CODES[decision])}")


def add_decision(db: Session, business_id: int, decision: str, reason_code: str, note: str, actor_id: int,
                 internal_note: str | None = None, document_id: int | None = None):
    if decision != "complaint":
        require_reason_code(decision, reason_code)
    row = m.VerificationDecision(business_id=business_id, decision=decision, reason_code=reason_code, note=note,
                                 internal_note=internal_note, document_id=document_id, outcome=OUTCOMES[decision], actor_id=actor_id)
    db.add(row)
    return row


def require_no_open_flags(db: Session, business_id: int) -> None:
    open_flags = checks.unresolved(db, business_id)
    if open_flags:
        raise AppError(409, "unresolved_flags", "Override each flag with a reason before approving",
                       {"checks": [r.code for r in open_flags]})


def hold_if_flagged(db: Session, business) -> bool:
    """An unresolved flag takes the Verified badge away until someone has looked. The Trust Score is untouched."""
    if not checks.unresolved(db, business.id) or business.badge != "verified":
        return False
    business.badge = "pending"
    db.add(m.TrustScoreRecord(business_id=business.id, score=business.trust_score, badge="pending", source="computed",
                              details={"held_for_review": True, "documents": {}, "fraud_indicators": []}))
    notify(db, business.user_id, "verification", "Your verification is being reviewed",
           "A check needs a reviewer before the Verified badge is shown again.", "/dashboard/verification")
    return True


def record_manual(db: Session, business, code: str, status: str, source_url: str, note: str | None,
                  registration_number: str | None, list_date: date | None, actor_id: int):
    if code not in MANUAL_STATUSES or status not in MANUAL_STATUSES[code]:
        raise AppError(422, "invalid_status", "That status is not valid for this check")
    parsed = urlparse(source_url or "")
    if status != "not_applicable" and (parsed.scheme not in ("http", "https") or not parsed.netloc):
        raise AppError(422, "source_required", "Enter the address of the page you checked")
    if code == "registration_secp" and status in ("active", "inactive", "struck_off") and not (registration_number or "").strip():
        raise AppError(422, "registration_number_required", "Enter the registration number shown by SECP")
    if code == "tax_status_fbr" and status in ("active", "inactive") and list_date is None:
        raise AppError(422, "list_date_required", "Enter the date of the Active Taxpayer List")
    result = {"active": "pass", "not_applicable": "not_applicable"}.get(status, "flag")
    evidence = {"status": status, "registration_number": registration_number,
                "list_date": list_date.isoformat() if list_date else None, "note": note}
    key = checks.subject_of_manual(business, code)
    row = checks.record(db, business.id, code, result, source_url or "reviewer", evidence, key, actor_id)
    audit(db, actor_id, "verification.manual_check", "business_profile", business.id, {"check": code, "result": result})
    hold_if_flagged(db, business)
    return row


def override(db: Session, business, check_id: int, reason: str, actor_id: int):
    row = db.get(m.VerificationCheck, check_id)
    if row is None or row.business_id != business.id or row.superseded_at is not None:
        raise AppError(404, "not_found", "Check not found or no longer current")
    if row.result != "flag":
        raise AppError(409, "not_flagged", "Only a flag can be overridden")
    row.overridden_by, row.override_reason, row.overridden_at = actor_id, reason, m.utcnow()
    audit(db, actor_id, "verification.flag_overridden", "business_profile", business.id, {"check": row.code, "reason": reason})
    return row


def correct(db: Session, document_id: int, field: str, value: str, actor_id: int):
    doc = db.get(m.VerificationDocument, document_id)
    if doc is None or doc.removed_at is not None:
        raise AppError(404, "not_found", "Document not found")
    if field not in CORRECTABLE:
        raise AppError(422, "not_correctable", f"field must be one of {', '.join(CORRECTABLE)}")
    result = service.latest_results(db, [doc.id]).get(doc.id)
    original = ((result.extracted if result else None) or {}).get(field)
    row = m.FieldCorrection(document_id=doc.id, business_id=doc.business_id, field=field,
                            original=None if original is None else str(original)[:300], corrected=value[:300], corrected_by=actor_id)
    db.add(row)
    db.flush()
    business = db.get(m.BusinessProfile, doc.business_id)
    checks.check_documents_agree(db, business)
    checks.check_duplicates(db, business)
    hold_if_flagged(db, business)
    audit(db, actor_id, "verification.field_corrected", "verification_document", doc.id, {"field": field})
    return row


def import_warning_csv(db: Session, data: bytes, actor_id: int) -> dict:
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error) as e:
        raise AppError(422, "invalid_csv", "The file is not a readable UTF-8 CSV") from e
    if not reader.fieldnames or not set(LIST_COLUMNS) <= {f.strip() for f in reader.fieldnames}:
        raise AppError(422, "invalid_csv", f"Columns required: {', '.join(LIST_COLUMNS)}")
    if not rows or len(rows) > MAX_CSV_ROWS:
        raise AppError(422, "invalid_csv", f"The file must have between 1 and {MAX_CSV_ROWS} rows")
    parsed = []
    for number, row in enumerate(rows, start=2):
        values = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        url = urlparse(values["source_url"])
        try:
            listed = date.fromisoformat(values["list_date"])
        except ValueError:
            listed = None
        if not checks.name_key(values["entity_name"]) or not values["list_type"] or url.scheme not in ("http", "https") or listed is None:
            raise AppError(422, "invalid_csv", f"Row {number} needs a name, list type, http(s) source and date (YYYY-MM-DD)")
        parsed.append((values["entity_name"][:300], values["list_type"][:100], values["source_url"][:500], listed))
    known = {(e.name_key, e.list_type, e.list_date) for e in db.scalars(select(m.WarningEntry))}
    added = 0
    for name, kind, url, listed in parsed:
        key = (checks.name_key(name), kind, listed)
        if key not in known:
            known.add(key)
            db.add(m.WarningEntry(entity_name=name, name_key=key[0], list_type=kind, source_url=url, list_date=listed,
                                  imported_by=actor_id))
            added += 1
    db.flush()
    flagged = []
    for business in db.scalars(select(m.BusinessProfile)):
        checks.check_warning_lists(db, business)
        row = checks.current(db, business.id)["warning_list"]
        if row.result == "flag" and not row.override_reason:
            flagged.append(business.id)
            hold_if_flagged(db, business)
    audit(db, actor_id, "verification.warning_list_imported", "warning_list", None, {"added": added, "rows": len(parsed)})
    return {"added": added, "already_present": len(parsed) - added, "businesses_flagged": flagged}


def set_declarations(db: Session, business, former_names: list[str], directors: list[str], actor_id: int) -> None:
    row = db.get(m.VerificationDeclaration, business.id)
    if row is None:
        row = m.VerificationDeclaration(business_id=business.id)
        db.add(row)
    row.former_names, row.directors = former_names, directors
    db.flush()
    checks.check_warning_lists(db, business)
    checks.check_documents_agree(db, business)
    hold_if_flagged(db, business)
    audit(db, actor_id, "verification.declarations_updated", "business_profile", business.id,
          {"former_names": len(former_names), "directors": len(directors)})


def rejection(db: Session, business_id: int):
    """The last approve/reject decision, when it was a rejection."""
    row = db.scalar(select(m.VerificationDecision).where(
        m.VerificationDecision.business_id == business_id, m.VerificationDecision.document_id.is_(None),
        m.VerificationDecision.decision.in_(("approve", "reject"))).order_by(m.VerificationDecision.id.desc()).limit(1))
    return row if row is not None and row.decision == "reject" else None


def falsification(db: Session, business_id: int) -> list:
    """Confirmed verification flags. Only TS-2 treats one as a decision that can be appealed."""
    from app.trust import service as trust

    if not trust.enabled():
        return []
    return db.scalars(select(m.FraudAlert).where(m.FraudAlert.business_id == business_id, m.FraudAlert.status == "confirmed",
                                                 m.FraudAlert.metric.like("verification:%"))
                      .order_by(m.FraudAlert.resolved_at.desc(), m.FraudAlert.id.desc())).all()


def _appealed(db: Session, business_id: int):
    """(when, who) of the decision an appeal would be against, or None."""
    refused = rejection(db, business_id)
    if refused is not None:
        return refused.created_at, refused.actor_id
    flags = falsification(db, business_id)
    return (flags[0].resolved_at, flags[0].resolved_by) if flags else None


def _second_reviewer(db: Session, business_id: int, actor_id: int) -> bool:
    """TS-2: a dispute goes to someone other than the original reviewer, when there is someone."""
    from app.trust import service as trust

    decided = _appealed(db, business_id)
    if not trust.enabled() or decided is None:
        return True
    if decided[1] != actor_id:
        return True
    others = db.scalar(select(m.User.id).where(m.User.role == "admin", m.User.is_active.is_(True), m.User.id != actor_id).limit(1))
    if others is not None:
        raise AppError(409, "second_reviewer_required", "Another administrator has to decide an appeal against your decision")
    return False


def appeal_state(db: Session, business) -> dict:
    existing = db.get(m.VerificationAppeal, business.id)
    if existing is not None:
        return {"can_appeal": False, "status": existing.status, "statement": existing.statement, "response": existing.response,
                "created_at": existing.created_at, "needs_new_evidence": False}
    refused = _appealed(db, business.id)
    if refused is None:
        return {"can_appeal": False, "status": None, "needs_new_evidence": False}
    newer = db.scalar(select(m.VerificationDocument.id).where(
        m.VerificationDocument.business_id == business.id, m.VerificationDocument.removed_at.is_(None),
        m.VerificationDocument.uploaded_at > refused[0]).limit(1))
    return {"can_appeal": newer is not None, "status": None, "needs_new_evidence": newer is None}


def appeal(db: Session, business, statement: str, actor_id: int) -> None:
    state = appeal_state(db, business)
    if state["status"] is not None:
        raise AppError(409, "already_appealed", "A rejection can be appealed once")
    if state["needs_new_evidence"]:
        raise AppError(409, "new_evidence_required", "Upload a new document before appealing")
    if not state["can_appeal"]:
        raise AppError(409, "nothing_to_appeal", "There is no rejection to appeal")
    db.add(m.VerificationAppeal(business_id=business.id, statement=statement))
    business.badge = "pending"
    db.add(m.TrustScoreRecord(business_id=business.id, score=business.trust_score, badge="pending", source="reupload",
                              reason="Appeal submitted", actor_id=actor_id))
    audit(db, actor_id, "verification.appealed", "business_profile", business.id, {})


def decide_appeal(db: Session, business, status: str, response: str, actor_id: int) -> None:
    row = db.get(m.VerificationAppeal, business.id)
    if row is None or row.status != "open":
        raise AppError(409, "no_open_appeal", "There is no open appeal")
    independent = _second_reviewer(db, business.id, actor_id)
    if status == "granted":
        for flag in falsification(db, business.id):
            flag.status, flag.resolved_by, flag.resolved_at = "dismissed", actor_id, m.utcnow()
            flag.resolution_reason = response
    row.status, row.response, row.decided_by, row.decided_at = status, response, actor_id, m.utcnow()
    if status == "upheld":
        business.badge = "not_verified"
        db.add(m.TrustScoreRecord(business_id=business.id, score=business.trust_score, badge="not_verified", source="override",
                                  reason=response, actor_id=actor_id, details={}))
    notify(db, business.user_id, "verification", "Your appeal was decided", response, "/dashboard/verification")
    audit(db, actor_id, "verification.appeal_decided", "business_profile", business.id,
          {"status": status, "second_reviewer": independent})


def history(db: Session, business_id: int, internal: bool) -> list[dict]:
    rows = db.scalars(select(m.VerificationDecision).where(m.VerificationDecision.business_id == business_id)
                      .order_by(m.VerificationDecision.id.desc())).all()
    out = []
    for r in rows:
        if r.decision in ("complaint", "escalate") and not internal:
            continue
        item = {"id": r.id, "decision": r.decision, "reason_code": r.reason_code,
                "reason": REASON_CODES.get(r.decision, {}).get(r.reason_code, r.reason_code), "note": r.note,
                "document_id": r.document_id, "created_at": r.created_at}
        if internal:
            item |= {"internal_note": r.internal_note, "outcome": r.outcome, "actor_id": r.actor_id}
        out.append(item)
    return out


def check_out(row) -> dict:
    return {"id": row.id, "code": row.code, "name": checks.CHECKS[row.code], "result": row.result, "source": row.source,
            "evidence": row.evidence, "performed_by": row.performed_by, "performed_at": row.performed_at,
            "override_reason": row.override_reason, "overridden_by": row.overridden_by, "overridden_at": row.overridden_at}


def review_view(db: Session, business) -> dict:
    """Everything a reviewer needs beyond the documents."""
    checks.check_manual_still_applies(db, business)
    former, directors = checks.declarations(db, business.id)
    corrections = db.scalars(select(m.FieldCorrection).where(m.FieldCorrection.business_id == business.id)
                             .order_by(m.FieldCorrection.id)).all()
    past = db.scalars(select(m.VerificationCheck).where(m.VerificationCheck.business_id == business.id,
                                                        m.VerificationCheck.superseded_at.is_not(None))
                      .order_by(m.VerificationCheck.id.desc()).limit(100)).all()
    rows = checks.current(db, business.id)
    return {
        "business_id": business.id, "badge": business.badge,
        "checks": [check_out(rows[c]) for c in checks.CHECKS if c in rows],
        "check_history": [check_out(r) for r in past],
        "decisions": history(db, business.id, internal=True),
        "corrections": [{"document_id": c.document_id, "field": c.field, "original": c.original, "corrected": c.corrected,
                         "corrected_by": c.corrected_by, "created_at": c.created_at} for c in corrections],
        "former_names": former, "directors": directors, "appeal": appeal_state(db, business),
        "reason_codes": REASON_CODES, "labels": checks.labels(db, business),
        "sources": {"registration_secp": checks.SECP_SOURCE, "tax_status_fbr": checks.FBR_SOURCE},
    }


def business_view(db: Session, business) -> dict:
    """What the owner may see: what to fix, decisions addressed to them, labels and appeal. No evidence or internal notes."""
    to_fix = [{"code": r.code, "name": checks.CHECKS[r.code], "message": checks.BUSINESS_MESSAGES[r.code]}
              for r in checks.unresolved(db, business.id)]
    former, directors = checks.declarations(db, business.id)
    return {"to_fix": to_fix, "decisions": history(db, business.id, internal=False), "labels": checks.labels(db, business),
            "appeal": appeal_state(db, business), "former_names": former, "directors": directors}
