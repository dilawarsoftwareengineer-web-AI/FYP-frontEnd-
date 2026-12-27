"""V3 unified assessment (experimental): credibility, funding potential and document reliability, kept apart.

Reads platform data and, optionally, one uploaded financial statement. It never changes the Trust Score,
badge, tier or the v1/v2 results, and it never labels a business as fraudulent.
"""
from __future__ import annotations

import hashlib
import json
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.assessment import credibility, extraction
from app.core.errors import AppError
from app.database.models import BusinessProfile, FinancialRecord, FraudAlert, V3Assessment, utcnow
from app.verification import service as verification
from app.verification.documents import token_overlap

logger = logging.getLogger("venturebridge.assessment")
VERSION = "v3.0"
FUNDING_STATUS = credibility.ARTIFACTS.parent / "funding_prediction/status.json"
REVENUE_TOLERANCE, MARGIN_TOLERANCE = 0.10, 0.05

CATEGORIES = {
    "strong_evidence": "Strong evidence",
    "promising_needs_verification": "Promising but requires verification",
    "insufficient_evidence": "Insufficient evidence",
    "elevated_risk": "Elevated risk indicators",
    "unable_to_assess": "Unable to assess",
}
EXTRACTED_TO_FIGURE = {"revenue": "sales", "total_assets": "total_assets", "total_equity": "equity",
                       "profit_after_tax": "profit_after_tax", "profit_before_tax": "profit_before_tax"}


def funding_potential() -> dict:
    try:
        status = json.loads(FUNDING_STATUS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"status": "model_unavailable", "probability": None, "explanation": "The funding record is unavailable."}
    return {"status": status["status"], "probability": None, "target": status["target"],
            "observations": status["observable"], "positives": status["positives"],
            "explanation": (f"No funding probability is given. Only {status['positives']} of {status['observable']} "
                            "observable Pakistani funding announcements were followed by another within 12 months, "
                            "which is too few to train or validate a model.")}


def read_statement(data: bytes, filename: str, fiscal_year: int, business_name: str) -> dict:
    """Extract one uploaded statement. The file is processed in memory and not kept."""
    try:
        result = extraction.extract(data)
    except Exception as e:  # noqa: BLE001 - any parser failure means the file cannot be read
        logger.warning("statement could not be read: %s", type(e).__name__)
        raise AppError(422, "unreadable_document", "This PDF could not be read. Upload an unprotected, undamaged PDF.") from e
    if result["pages"] and result["pages_without_text"] == result["pages"]:
        status = "no_text_layer"
    else:
        status = "extracted" if result["figures"] else "no_figures_found"
    head = " ".join(result["texts"][:10])
    return {"status": status, "filename": filename[:255], "sha256": hashlib.sha256(data).hexdigest(),
            "fiscal_year": fiscal_year, "pages": result["pages"], "pages_without_text": result["pages_without_text"],
            "business_name_found": token_overlap(business_name, head) >= 0.6, "figures": result["figures"],
            "missing": result["missing"], "extractor_version": result["version"], "processed_at": utcnow().isoformat()}


def _figures(statement: dict | None, column: str) -> dict:
    if not statement:
        return {}
    return {name: statement["figures"][item][column] for item, name in EXTRACTED_TO_FIGURE.items()
            if item in statement["figures"]}


def compare_declared(statement: dict | None, records: list) -> tuple[list[dict], list[dict], list[str]]:
    """(contradictions worth acting on, things to check by hand, matches) between statement and profile."""
    conflicts, checks, matched = [], [], []
    if not statement or not statement["figures"]:
        return conflicts, checks, matched
    by_year = {r.year: r for r in records}
    for column, year in (("value", statement["fiscal_year"]), ("previous", statement["fiscal_year"] - 1)):
        record = by_year.get(year)
        revenue = statement["figures"].get("revenue")
        if record is None or revenue is None:
            continue
        declared, read = float(record.revenue), revenue[column]
        if not read:
            continue
        if abs(declared - read) <= REVENUE_TOLERANCE * abs(read):
            matched.append(f"Declared {year} revenue matches the statement (page {revenue['page']}).")
        else:
            entry = {"code": "revenue_differs", "message": f"Declared {year} revenue is Rs {declared:,.0f}; "
                     f"the statement (page {revenue['page']}) appears to show Rs {read:,.0f}."}
            # a weak reading must not be held against the business
            (conflicts if revenue["confidence"] == "medium" and statement["business_name_found"] else checks).append(entry)
        profit = statement["figures"].get("profit_after_tax")
        if profit and record.profit_margin is not None:
            declared_margin, read_margin = float(record.profit_margin) / 100, profit[column] / read
            if abs(declared_margin - read_margin) > MARGIN_TOLERANCE:
                checks.append({"code": "margin_differs", "message": f"Declared {year} profit margin is "
                               f"{declared_margin:.0%}; the statement figures give {read_margin:.0%}."})
    if not matched and not conflicts and not checks:
        checks.append({"code": "no_matching_year", "message": "No declared financial year matches the statement's year, "
                                                             "so the two could not be compared."})
    return conflicts, checks, matched


def platform_flags(db: Session, business_id: int) -> tuple[list[str], int]:
    """(open items for an administrator, number of verified documents)."""
    docs = verification.latest_documents(db, business_id)
    results = verification.latest_results(db, [d.id for d in docs.values()])
    flags, verified = [], 0
    for doc_type, doc in docs.items():
        items = ((getattr(results.get(doc.id), "findings", None) or {}).get("items") or [])
        if doc.review_status == "approved":
            verified += 1
            continue
        if doc.review_status == "rejected":
            flags.append(f"A {doc_type.replace('_', ' ')} document was rejected by an administrator.")
        flags += [f["message"] for f in items if f.get("flag") and doc.review_status is None]
    alerts = db.scalars(select(FraudAlert).where(FraudAlert.business_id == business_id, FraudAlert.status == "open")).all()
    flags += [f"Open data alert on {a.metric.replace('_', ' ')}, awaiting administrator review." for a in alerts]
    return flags, verified


def build(b: BusinessProfile, records: list, statement: dict | None, flags: list[str], verified_docs: int) -> dict:
    """Pure assembly of the assessment from already loaded data."""
    now, before = _figures(statement, "value"), _figures(statement, "previous")
    anomaly = credibility.anomaly(now, before)
    rules = credibility.consistency(now) if now else []
    conflicts, checks, matched = compare_declared(statement, records)

    strengths, risks, missing = list(matched), [], []
    if b.badge == "verified":
        strengths.append("The platform's document verification is complete (Verified badge).")
    else:
        missing.append("Completed document verification on the platform.")
    if anomaly["status"] == "typical":
        strengths.append("The statement's ratios are within the usual range of Pakistani listed companies.")
    if anomaly["status"] == "unusual":
        risks.append("The statement's ratios are unusual compared with Pakistani listed companies; this needs a "
                     "person to check them and is not evidence of wrongdoing.")
    risks += [f["message"] for f in conflicts] + [f["message"] for f in rules] + flags
    if not records:
        missing.append("Declared financial records.")
    if statement is None:
        missing.append("A financial statement (PDF) to compare with the declared figures.")
    elif statement["status"] != "extracted":
        missing.append("Readable figures: this file is a scan or has no recognisable statement pages.")
    else:
        missing += [f"{item.replace('_', ' ').capitalize()} was not found in the statement." for item in statement["missing"]
                    if item != "gross_profit"]
        if not statement["business_name_found"]:
            checks.append({"code": "name_not_found", "message": "The business name was not found at the start of the "
                                                               "document, so it may belong to another company."})

    has_statement = bool(statement and statement["figures"])
    if not records and not has_statement:
        category, why = "unable_to_assess", "There are no declared financial records and no readable statement."
    elif conflicts or flags:
        category, why = "elevated_risk", "There are contradictions or open review items that an administrator should check."
    elif not has_statement and b.badge != "verified":
        category, why = "insufficient_evidence", "The declared figures have not been supported by verification or a statement."
    elif b.badge == "verified" and matched and not checks and not rules and anomaly["status"] == "typical" \
            and statement["business_name_found"]:
        category, why = "strong_evidence", "Verification is complete and the statement agrees with the declared figures."
    else:
        category, why = "promising_needs_verification", "Nothing serious was found, but some evidence is missing or unchecked."

    medium = has_statement and verified_docs > 0 and all(
        statement["figures"].get(i, {}).get("confidence") == "medium" for i in ("revenue", "total_assets"))
    if not has_statement:
        reliability = {"status": "not_assessed", "summary": "No readable statement has been provided."}
    else:
        low = [i for i, f in statement["figures"].items() if f["confidence"] == "low"]
        reliability = {"status": "partial" if low or statement["missing"] else "read",
                       "summary": f"{len(statement['figures'])} of {len(extraction.ITEMS)} figures were read"
                                  + (f", {len(low)} with low confidence" if low else "")
                                  + ". Reading a figure does not verify it."}
    return {
        "version": VERSION, "experimental": True, "business_id": b.id,
        "business_credibility": {"anomaly": anomaly, "consistency_findings": rules, "declared_vs_statement":
                                 {"contradictions": conflicts, "to_check": checks, "matches": matched},
                                 "regulatory": "Not assessed: no company-registry data source is connected.",
                                 "fraud": "Not assessed: there are no confirmed fraud cases to learn from."},
        "funding_potential": funding_potential(),
        "document_reliability": {**reliability, "statement": statement},
        "overall": {"category": category, "label": CATEGORIES[category], "explanation": why,
                    "confidence": "medium" if medium else "low", "strengths": strengths, "risks": risks,
                    "missing": missing},
        "disclaimer": "Experimental decision support. It is not a fraud finding, a credit rating or investment advice, "
                      "and it does not change the Trust Score, tier or ranking.",
    }


def latest(db: Session, business_id: int) -> V3Assessment | None:
    return db.scalar(select(V3Assessment).where(V3Assessment.business_id == business_id)
                     .order_by(V3Assessment.id.desc()).limit(1))


def assess(db: Session, business_id: int, statement: dict | None = None) -> dict:
    """Current assessment. Without a new statement, the last one read for this business is reused."""
    b = db.get(BusinessProfile, business_id)
    records = db.scalars(select(FinancialRecord).where(FinancialRecord.business_id == business_id)
                         .order_by(FinancialRecord.year)).all()
    previous = latest(db, business_id)
    if statement is None and previous is not None:
        statement = previous.result["document_reliability"]["statement"]
    flags, verified = platform_flags(db, business_id)
    result = build(b, records, statement, flags, verified)
    stored = [result["overall"], result["business_credibility"], (statement or {}).get("sha256"),
              (statement or {}).get("fiscal_year")]
    fingerprint = hashlib.sha256(json.dumps(stored, sort_keys=True, default=str).encode()).hexdigest()
    if previous is not None and previous.input_hash == fingerprint:
        return {**result, "id": previous.id, "computed_at": _iso(previous.created_at)}
    row = V3Assessment(business_id=business_id, input_hash=fingerprint, category=result["overall"]["category"],
                       result=result)
    db.add(row)
    db.commit()
    return {**result, "id": row.id, "computed_at": _iso(row.created_at)}


def _iso(value) -> str:
    return value.isoformat() if value else None


def history(db: Session, business_id: int, limit: int = 30) -> list[dict]:
    rows = db.scalars(select(V3Assessment).where(V3Assessment.business_id == business_id)
                      .order_by(V3Assessment.id.desc()).limit(limit)).all()
    return [{"id": r.id, "computed_at": _iso(r.created_at), "category": r.category,
             "label": CATEGORIES[r.category], "confidence": r.result["overall"]["confidence"],
             "statement": ((r.result["document_reliability"]["statement"] or {}).get("filename"))} for r in rows]


