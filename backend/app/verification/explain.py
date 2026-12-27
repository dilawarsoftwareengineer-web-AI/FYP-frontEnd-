"""Plain-language state of each document and of the Trust Score. Reads stored results only.

Nothing here changes a score, a badge or a decision.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.verification import documents, engine

STALL_AFTER = timedelta(minutes=2)
# Findings the owner can clear by completing the profile; everything else needs a reviewer.
OWNER_FIXABLE = ("ntn_not_entered", "name_not_in_profile", "holder_not_in_profile", "address_not_in_profile")
_PROFILE_FIELD = {"name": "name", "owner": "owner_name", "cnic": "owner_cnic", "registration_no": "registration_number"}
_FIELD_LABEL = {"name": "Business name", "owner": "Owner name", "cnic": "CNIC", "registration_no": "Registration number"}


def _findings(result) -> list[dict]:
    return ((getattr(result, "findings", None) or {}).get("items") or []) if result is not None else []


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def document_state(doc, result, now: datetime | None = None) -> dict:
    """Reading stage, review state and who has to act next."""
    now = now or datetime.now(timezone.utc)
    if doc.status in ("uploaded", "processing"):
        stage = "queued" if doc.status == "uploaded" else "reading"
        delayed = now - _aware(doc.uploaded_at) > STALL_AFTER
    else:
        delayed = False
        if doc.status in ("unreadable", "failed"):
            stage = doc.status
        else:
            partial = any(f["code"].endswith(("_not_found", "_missing")) for f in _findings(result))
            stage = "partial" if partial else "completed"
    if doc.review_status:
        review, waiting_on = doc.review_status, "owner" if doc.review_status != "approved" else None
    elif stage in ("queued", "reading"):
        review, waiting_on = "not_started", "system"
    elif stage in ("unreadable", "failed"):
        review, waiting_on = "action_required", "owner"
    elif documents.verification_status(doc, result) == "verified":
        review, waiting_on = "matched_automatically", None
    else:
        items = _findings(result)
        if items and all(f["code"] in OWNER_FIXABLE for f in items):
            review, waiting_on = "action_required", "owner"
        else:
            review, waiting_on = "awaiting_admin", "admin"
    return {"stage": stage, "delayed": delayed, "review_state": review, "waiting_on": waiting_on,
            "counts_toward_score": doc.doc_type in engine.DOC_TYPES}


def needs_admin(doc, result) -> bool:
    """A current document that no administrator has decided and that did not match on its own."""
    return doc.review_status is None and document_state(doc, result)["review_state"] != "matched_automatically"


def comparison(doc, result, profile: dict) -> list[dict]:
    """Profile value against the comparison made at reading time. Identifiers are masked."""
    rows = []
    sims = (getattr(result, "field_similarities", None) or {}) if result is not None else {}
    read = (getattr(result, "extracted", None) or {}) if result is not None else {}
    if doc.doc_type not in engine.DOC_TYPES:
        return rows
    expected = ["owner", "cnic"] if doc.doc_type == "cnic" else ["name", "registration_no"]
    for key in list(dict.fromkeys([*expected, *sims])):
        value = profile.get(_PROFILE_FIELD.get(key, key))
        if value and key == "cnic":
            value = documents.mask_cnic(value)
        similarity = sims.get(key)
        if doc.status in ("unreadable", "failed"):
            outcome = "unreadable"
        elif similarity is None:
            # Some layouts do not carry every field: absence is not a mismatch.
            outcome = "missing"
        elif similarity >= documents.MATCH:
            outcome = "match"
        elif similarity < documents.MISMATCH:
            outcome = "mismatch"
        else:
            outcome = "needs review"
        rows.append({"field": _FIELD_LABEL.get(key, key), "profile_value": value, "document_value": read.get(key),
                     "similarity": similarity, "result": outcome})
    return rows


def score_explanation(business, record, documents_by_type: dict, results: dict, threshold: int) -> dict | None:
    """How the stored Trust Score was reached (Algorithm 2), from the values saved with it."""
    if record is None:
        return None
    details = record.details or {}
    components = details.get("components") or {}
    weights = {"S": engine.WEIGHT_S, "V": engine.WEIGHT_V, "C": engine.WEIGHT_C}
    labels = {"S": "How closely the read values match your profile", "V": "Share of format rules passed",
              "C": "Readable scored documents out of three"}
    factors = [{"key": k, "label": labels[k], "value": components.get(k), "weight": weights[k],
                "points": round(100 * weights[k] * components[k], 2) if k in components else None} for k in ("S", "V", "C")]
    per_document = []
    for doc_type in engine.DOC_TYPES:
        doc = documents_by_type.get(doc_type)
        result = results.get(doc.id) if doc is not None else None
        per_document.append({"doc_type": doc_type, "label": documents.LABELS[doc_type], "uploaded": doc is not None,
                             "readable": result is not None,
                             "similarities": (result.field_similarities if result is not None else None) or {},
                             "rules": (result.rule_details if result is not None else None) or {}})
    return {"score": record.score, "calculated_at": record.created_at, "readable": details.get("readable"),
            "factors": factors, "documents": per_document, "threshold": threshold, "required_readable": engine.REQUIRED_DOCS,
            "held_for_review": bool(details.get("held_for_review")), "formula": "round(100 × (0.45 S + 0.35 V + 0.20 C))",
            "badge": business.badge}
