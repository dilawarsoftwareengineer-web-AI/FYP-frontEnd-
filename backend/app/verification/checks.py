"""The rule checks. Each result says what was checked, the outcome, the source, the evidence, who and when.

A flag asks a person to look. It never rejects a business and never means fraud. Nothing here changes
the Trust Score.
"""
from __future__ import annotations

import hashlib
import json
import os
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.database.models as m
from app.verification import crypto, documents, engine

SECP_SOURCE = "https://www.secp.gov.pk/data-and-statistics/corporates/"
FBR_SOURCE = "https://www.fbr.gov.pk/categ/active-taxpayer-list-income-tax/51147/30859/71169"
CHECKS = {
    "registration_secp": "Company registration (SECP)",
    "tax_status_fbr": "Tax status (FBR Active Taxpayer List)",
    "warning_list": "Published warning lists",
    "cross_name": "Business name across documents",
    "cross_ntn": "NTN across documents",
    "cross_owner": "Owner name across documents",
    "cross_address": "Business address across documents",
    "cross_account_title": "Bank account title",
    "duplicate_cnic": "CNIC used by another business",
    "duplicate_ntn": "NTN used by another business",
    "duplicate_account": "Bank account used by another business",
    "duplicate_file": "Same file used by another business",
}
MANUAL = ("registration_secp", "tax_status_fbr")
# what the business is told; reviewers see the evidence, the business does not
BUSINESS_MESSAGES = {
    "registration_secp": "The company registration could not be confirmed. Check the registration number on your profile and certificate.",
    "tax_status_fbr": "The tax status could not be confirmed. Check your NTN and your Active Taxpayer status with FBR.",
    "warning_list": "A name check needs review. You do not need to do anything unless a reviewer asks.",
    "cross_name": "The business name differs between your profile and documents.",
    "cross_ntn": "The NTN differs between your profile and documents.",
    "cross_owner": "The owner name differs between your profile and documents.",
    "cross_address": "The business address differs between your profile and documents.",
    "cross_account_title": "The bank account title does not match the business or owner name.",
    "duplicate_cnic": "An identity detail needs review by an administrator.",
    "duplicate_ntn": "An identity detail needs review by an administrator.",
    "duplicate_account": "A bank detail needs review by an administrator.",
    "duplicate_file": "One of your files needs review by an administrator.",
}
_SUFFIXES = {"private", "pvt", "limited", "ltd", "smc", "the"}


def threshold() -> float:
    return float(os.getenv("VERIFICATION_NAME_MATCH_THRESHOLD", "0.85"))


def name_key(name: str) -> str:
    """Lower case, no punctuation, no legal suffixes."""
    text = re.sub(r"\(\s*smc[^)]*\)", " ", str(name or "").lower().replace("&", " and "))
    words = re.sub(r"[^a-z0-9 ]", " ", text.replace(".", "")).split()
    return " ".join(w for w in words if w not in _SUFFIXES)


def name_score(a: str, b: str) -> float:
    ka, kb = name_key(a), name_key(b)
    if not ka or not kb:
        return 0.0
    if sorted(ka.split()) == sorted(kb.split()):
        return 1.0
    return engine.similarity(ka, kb)


def best_score(value: str, expected: list[str]) -> float:
    return max((name_score(value, e) for e in expected if e), default=0.0)


def subject(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


def current(db: Session, business_id: int) -> dict:
    rows = db.scalars(select(m.VerificationCheck).where(m.VerificationCheck.business_id == business_id,
                                                        m.VerificationCheck.superseded_at.is_(None))
                      .order_by(m.VerificationCheck.id)).all()
    return {r.code: r for r in rows}


def unresolved(db: Session, business_id: int) -> list:
    return [r for r in current(db, business_id).values() if r.result == "flag" and not r.override_reason]


def record(db: Session, business_id: int, code: str, result: str, source: str, evidence: dict | None = None,
           key: str = "", actor_id: int | None = None):
    """Add a result, superseding the previous one. An unchanged system result adds nothing."""
    previous = current(db, business_id).get(code)
    evidence = evidence or {}
    if previous is not None and actor_id is None and (previous.result, previous.subject_key, previous.evidence) == (result, key, evidence):
        return previous
    row = m.VerificationCheck(business_id=business_id, code=code, result=result, source=source[:300], evidence=evidence,
                              subject_key=key, performed_by=actor_id)
    if previous is not None:
        previous.superseded_at = m.utcnow()
        # a reviewer's override stands while the same thing is being flagged
        if result == "flag" and actor_id is None and previous.override_reason and previous.subject_key == key:
            row.overridden_by, row.override_reason, row.overridden_at = (previous.overridden_by, previous.override_reason,
                                                                         previous.overridden_at)
    db.add(row)
    db.flush()
    return row


def declarations(db: Session, business_id: int) -> tuple[list[str], list[str]]:
    row = db.get(m.VerificationDeclaration, business_id)
    return (list(row.former_names), list(row.directors)) if row else ([], [])


def document_values(db: Session, business_id: int) -> dict:
    """doc_type -> extracted values of the latest document, with reviewer corrections applied."""
    from app.verification.service import latest_documents, latest_results

    docs = latest_documents(db, business_id)
    results = latest_results(db, [d.id for d in docs.values()])
    out = {}
    for doc_type, doc in docs.items():
        result = results.get(doc.id)
        values = dict((result.extracted if result else None) or {})
        for fix in db.scalars(select(m.FieldCorrection).where(m.FieldCorrection.document_id == doc.id)
                              .order_by(m.FieldCorrection.id)):
            values[fix.field] = fix.corrected
        out[doc_type] = values
    return out


def subject_of_manual(business, code: str) -> str:
    """A manual confirmation stands only for the details it was made for."""
    number = business.registration_number if code == "registration_secp" else business.ntn_number
    return subject(name_key(business.name), number)


def set_identifiers(db: Session, business_id: int, kind: str, values: list[str]) -> None:
    wanted = {crypto.digest(kind, v) for v in values if v and re.search(r"\d", v)}
    rows = db.scalars(select(m.IdentifierDigest).where(m.IdentifierDigest.business_id == business_id,
                                                       m.IdentifierDigest.kind == kind)).all()
    for row in rows:
        if row.digest not in wanted:
            db.delete(row)
    for value in wanted - {r.digest for r in rows}:
        db.add(m.IdentifierDigest(business_id=business_id, kind=kind, digest=value))
    db.flush()


def account_numbers(text: str) -> list[str]:
    found = documents._ACCOUNT.search(text)  # noqa: SLF001 - same pattern the masked value comes from
    if not found:
        return []
    value = found.group(1)
    return [value if value.upper().startswith("PK") else re.sub(r"\D", "", value)]


def _duplicate(db: Session, business_id: int, code: str, kind: str) -> None:
    mine = db.scalars(select(m.IdentifierDigest.digest).where(m.IdentifierDigest.business_id == business_id,
                                                              m.IdentifierDigest.kind == kind)).all()
    if not mine:
        record(db, business_id, code, "not_checked", "platform records", {"why": "no value to compare"})
        return
    others = sorted(set(db.scalars(select(m.IdentifierDigest.business_id).where(
        m.IdentifierDigest.kind == kind, m.IdentifierDigest.digest.in_(mine), m.IdentifierDigest.business_id != business_id))))
    record(db, business_id, code, "flag" if others else "pass", "platform records",
           {"other_business_ids": others}, subject(sorted(mine), others))


def check_duplicates(db: Session, business) -> None:
    from app.verification.service import latest_documents

    docs = latest_documents(db, business.id)
    values = document_values(db, business.id)
    set_identifiers(db, business.id, "cnic", [business.owner_cnic])
    set_identifiers(db, business.id, "ntn", [business.ntn_number, *(v.get("ntn") for v in values.values())])
    for code, kind in (("duplicate_cnic", "cnic"), ("duplicate_ntn", "ntn"), ("duplicate_account", "account")):
        _duplicate(db, business.id, code, kind)
    hashes = sorted(d.sha256 for d in docs.values())
    if not hashes:
        record(db, business.id, "duplicate_file", "not_checked", "platform records", {"why": "no documents"})
        return
    others = sorted(set(db.scalars(select(m.VerificationDocument.business_id).where(
        m.VerificationDocument.sha256.in_(hashes), m.VerificationDocument.business_id != business.id))))
    record(db, business.id, "duplicate_file", "flag" if others else "pass", "platform records",
           {"other_business_ids": others}, subject(hashes, others))


def check_warning_lists(db: Session, business) -> None:
    entries = db.scalars(select(m.WarningEntry)).all()
    former, directors = declarations(db, business.id)
    names = [("business name", business.name)] + [("former name", n) for n in former] + [("director", n) for n in directors]
    if not entries:
        record(db, business.id, "warning_list", "not_checked", "no warning list imported", {})
        return
    limit, matches = threshold(), []
    for role, declared in names:
        for e in entries:
            score = name_score(declared, e.entity_name)
            if score >= limit:
                matches.append({"role": role, "declared": declared, "listed": e.entity_name, "score": round(score, 3),
                                "list_type": e.list_type, "source_url": e.source_url, "list_date": e.list_date.isoformat()})
    matches.sort(key=lambda x: (x["declared"], x["listed"], x["list_type"], x["list_date"]))
    latest = max(e.list_date for e in entries).isoformat()
    evidence = {"matches": matches, "newest_list_date": latest, "threshold": limit}
    record(db, business.id, "warning_list", "flag" if matches else "pass", "imported warning lists", evidence,
           subject([(x["declared"], x["listed"], x["list_type"], x["list_date"]) for x in matches]))


def check_documents_agree(db: Session, business) -> None:
    values = document_values(db, business.id)
    former, directors = declarations(db, business.id)
    business_names = [business.name, *former]
    people = [business.owner_name, *directors]
    source = "uploaded documents and profile"

    def store(code: str, seen: list[tuple[str, str]], bad: list[str], applicable: bool = True) -> None:
        if not applicable:
            record(db, business.id, code, "not_applicable", source, {"why": "no such document"})
        elif not seen:
            record(db, business.id, code, "not_checked", source, {"why": "nothing readable to compare"})
        else:
            evidence = {"compared": [{"document": d, "value": v} for d, v in seen], "differs": bad}
            record(db, business.id, code, "flag" if bad else "pass", source, evidence, subject(sorted(seen), sorted(bad)))

    names = [(d, v["name"]) for d, v in values.items() if d in ("registration", "tax", "income_tax") and v.get("name")]
    allowed = {"income_tax": business_names + people}
    store("cross_name", names, [d for d, v in names if best_score(v, allowed.get(d, business_names)) < documents.MISMATCH])

    ntns = [(d, v["ntn"]) for d, v in values.items() if v.get("ntn")]
    mine = re.sub(r"\D", "", business.ntn_number or "")[:7]
    numbers = {re.sub(r"\D", "", v)[:7] for _, v in ntns} | ({mine} if mine else set())
    store("cross_ntn", ntns, sorted(d for d, v in ntns if len(numbers) > 1 and re.sub(r"\D", "", v)[:7] != mine))

    owners = [(d, v.get("owner")) for d, v in values.items() if v.get("owner")]
    if values.get("cnic", {}).get("name"):
        owners.append(("cnic", values["cnic"]["name"]))
    owners = owners if any(people) else []
    store("cross_owner", owners, [d for d, v in owners if best_score(v, people) < documents.MISMATCH])

    addresses = [(d, v["address"]) for d, v in values.items() if v.get("address")]
    mine_address = " ".join(p for p in (business.business_address, business.city) if p)
    addresses = addresses if business.business_address else []
    store("cross_address", addresses, [d for d, v in addresses if documents.token_overlap(mine_address, v) < 0.6])

    titles = [(d, v["account_holder"]) for d, v in values.items() if v.get("account_holder")]
    store("cross_account_title", titles, [d for d, v in titles if best_score(v, business_names + people) < documents.MISMATCH],
          applicable="bank" in values)


def check_manual_still_applies(db: Session, business) -> None:
    """Create the manual checks, and reopen one whose subject changed since a reviewer made it."""
    existing = current(db, business.id)
    for code in MANUAL:
        row = existing.get(code)
        key = subject_of_manual(business, code)
        if row is None or row.subject_key != key:
            record(db, business.id, code, "not_checked", "awaiting a reviewer",
                   {"why": "business details changed since it was checked"} if row is not None and row.performed_by else {}, key)


def evaluate(db: Session, business) -> list:
    """Run every system check and return the unresolved flags."""
    check_manual_still_applies(db, business)
    check_warning_lists(db, business)
    check_documents_agree(db, business)
    check_duplicates(db, business)
    return unresolved(db, business.id)


def labels(db: Session, business) -> dict:
    """The two statements shown to users, each with the date it rests on."""
    from app.verification.service import latest_documents, latest_results

    docs = latest_documents(db, business.id)
    results = latest_results(db, [d.id for d in docs.values()])

    def clean(d) -> bool:
        if d.review_status == "approved":
            return True
        items = ((getattr(results.get(d.id), "findings", None) or {}).get("items") or [])
        return d.review_status is None and d.status == "processed" and not any(f.get("flag") for f in items)

    checked = bool(docs) and all(clean(d) for d in docs.values()) and not unresolved(db, business.id)
    dates = [x for d in docs.values() for x in (d.processed_at, d.reviewed_at) if x]
    rows = current(db, business.id)
    official = [{"code": c, "name": CHECKS[c], "date": rows[c].performed_at}
                for c in MANUAL if c in rows and rows[c].result == "pass"]
    return {"documents_checked": {"met": checked, "date": max(dates) if checked and dates else None,
                                  "label": "Documents checked",
                                  "meaning": "Uploaded documents are readable and consistent."},
            "official_source": {"items": official, "label": "Confirmed against official source",
                                "meaning": "Only what a reviewer checked on SECP or FBR."},
            "disclaimer": "Verification is not a guarantee that a business is legitimate or a recommendation to invest."}
