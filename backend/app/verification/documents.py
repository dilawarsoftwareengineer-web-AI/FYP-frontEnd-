"""The document categories a business submits, and what is extracted and checked for each.

Trust Score inputs are unchanged: only ``engine.DOC_TYPES`` (registration certificate, NTN
certificate, CNIC front) are scored by ``engine.trust_score``. Everything here adds evidence:
extracted values (sensitive numbers masked), and findings that send a submission to an
administrator. A finding with ``flag=True`` holds the Verified badge until it is reviewed.

This is document-based checking. Nothing is confirmed with FBR, SECP, NADRA or a bank.
"""
from __future__ import annotations

import re
from datetime import date

from app.verification import engine

# key, title, requirement, description, document types (front/back for the CNIC)
SECTIONS = (
    ("ntn", "NTN Registration Certificate", "Required",
     "FBR-issued NTN certificate. The NTN and business name are compared with your details.", ("tax",)),
    ("income_tax", "Income Tax Return / Acknowledgment", "Required where applicable",
     "Latest return or filing acknowledgment. If it does not apply to your business, say why instead.", ("income_tax",)),
    ("bank", "Business Bank Account Certificate", "Recommended",
     "Account maintenance certificate or ownership letter. Account numbers are masked.", ("bank",)),
    ("address", "Business Address Proof", "Recommended",
     "Electricity, gas or internet bill, or a lease agreement.", ("address",)),
    ("activity", "Business Activity Evidence", "Optional",
     "Invoice, letterhead, business profile or sales document.", ("activity",)),
    ("cnic", "Owner / Authorized Representative CNIC", "Required where applicable",
     "Front and back images, clearly readable.", ("cnic", "cnic_back")),
    ("registration", "Business Registration Certificate", "Required for the Trust Score",
     "SECP or registrar certificate. An existing requirement that counts toward the Trust Score.", ("registration",)),
)
SUPPORTING_TYPES = ("income_tax", "bank", "address", "activity", "cnic_back")
ALL_DOC_TYPES = engine.DOC_TYPES + SUPPORTING_TYPES
LABELS = {"tax": "NTN certificate", "income_tax": "Income tax return", "bank": "Bank certificate",
          "address": "Address proof", "activity": "Business activity evidence", "cnic": "CNIC front",
          "cnic_back": "CNIC back", "registration": "Registration certificate"}
MATCH = 0.8  # similarity at or above which a value counts as matching
MISMATCH = 0.6  # below this a name or address is treated as a real discrepancy

_DATE = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d{2}|19\d{2})\b")
_ANY_NTN = re.compile(r"\bNTN\b[^0-9\n]{0,20}(\d{7}(?:-?\d)?)(?!\d)", re.I)
_TAX_YEAR = re.compile(r"\bTax\s*(?:Year|Period)\s*[:#-]?\s*(20\d{2})", re.I)
_HOLDER = re.compile(r"^\s*(?:Account\s*(?:Title|Holder(?:\s*Name)?|Name)|Title\s+of\s+Account)\s*[:\-]\s*(.+)$", re.I | re.M)
_ACCOUNT = re.compile(r"\b(PK\d{2}[A-Z]{4}\d{16}|(?:Account|A/C)\s*(?:No\.?|Number|#)\s*[:\-]?\s*[0-9][0-9 -]{6,30}[0-9])", re.I)
_BANK = re.compile(r"^.*\bbank\b.*$", re.I | re.M)
_ADDRESS = re.compile(r"^\s*(?:(?:Service|Premises|Business|Billing|Property)\s*)?Address\s*[:\-]\s*(.+)$", re.I | re.M)


def mask_tail(value: str, keep: int = 4) -> str:
    digits = re.sub(r"[^A-Za-z0-9]", "", value or "")
    return "" if not digits else "*" * max(len(digits) - keep, 0) + digits[-keep:]


def mask_cnic(value: str) -> str:
    return "*****-*******-" + re.sub(r"\D", "", value)[-1:]


def first_date(text: str) -> date | None:
    for d, m, y in _DATE.findall(text):
        try:
            return date(int(y), int(m), int(d))
        except ValueError:
            continue
    return None


def token_overlap(expected: str, text: str) -> float:
    """Share of the words of ``expected`` that appear in ``text`` (order does not matter)."""
    want = set(engine.normalise(expected).split())
    return len(want & set(engine.normalise(text).split())) / len(want) if want else 0.0


def _finding(code: str, message: str, flag: bool = False) -> dict:
    return {"code": code, "message": message, "flag": flag}


def analyse(text: str, doc_type: str, profile: dict, today: date | None = None) -> tuple[dict, list[dict], int]:
    """Return (extracted values safe to show, findings, number of profile values that matched)."""
    today = today or date.today()
    out: dict = {}
    findings: list[dict] = []
    matched = 0

    def compare(label: str, value: str, expected: list, code: str) -> None:
        nonlocal matched
        best = max((engine.similarity(value, e) for e in expected if e), default=None)
        if best is None:
            findings.append(_finding(f"{code}_not_in_profile", f"Add the {label} to your profile so it can be compared."))
        elif best >= MATCH:
            matched += 1
        else:
            findings.append(_finding(f"{code}_mismatch", f"The {label} on the document does not match your profile.",
                                     flag=best < MISMATCH))

    def check_ntn(required: bool) -> None:
        nonlocal matched
        m = _ANY_NTN.search(text)
        if not m:
            if required:
                findings.append(_finding("ntn_not_found", "No NTN could be read from the document."))
            return
        out["ntn"] = m.group(1)
        mine = re.sub(r"\D", "", profile.get("ntn_number") or "")
        if not mine:
            findings.append(_finding("ntn_not_entered", "Enter your NTN in the NTN field so it can be compared."))
        elif re.sub(r"\D", "", m.group(1))[:7] == mine[:7]:
            matched += 1
        else:
            findings.append(_finding("ntn_mismatch", "The NTN on the document differs from the NTN you entered.", True))

    fields = engine.extract_fields(text, doc_type)
    name = fields.get("name")
    doc_date = first_date(text)

    if doc_type in engine.DOC_TYPES:
        # scored documents: record what the existing comparison saw
        sims, _ = engine.compare_document(fields, profile)
        matched += sum(1 for s in sims.values() if s >= MATCH)
        for key, s in sims.items():
            if s < MATCH:
                findings.append(_finding(f"{key}_low_match", f"The {key.replace('_', ' ')} only partly matches your profile."))
        out.update({k: (mask_cnic(v) if k == "cnic" else v) for k, v in fields.items() if k != "ntn"})
        if doc_type == "tax":
            check_ntn(required=True)
    elif doc_type == "income_tax":
        check_ntn(required=True)
        if name:
            out["name"] = name
            compare("taxpayer name", name, [profile.get("name"), profile.get("owner_name")], "name")
        year = _TAX_YEAR.search(text)
        if not year:
            findings.append(_finding("tax_year_missing", "No tax year or period could be read."))
        else:
            out["tax_year"] = year.group(1)
            if int(year.group(1)) < today.year - 2:
                findings.append(_finding("tax_year_old", "This is not a recent tax year."))
        if doc_date:
            out["filing_date"] = doc_date.isoformat()
    elif doc_type == "bank":
        holder = _HOLDER.search(text)
        if holder:
            out["account_holder"] = holder.group(1).strip()
            compare("account holder name", out["account_holder"], [profile.get("name"), profile.get("owner_name")], "holder")
        else:
            findings.append(_finding("holder_not_found", "No account title could be read."))
        bank = _BANK.search(text)
        if bank:
            out["bank"] = bank.group(0).strip()[:80]
        account = _ACCOUNT.search(text)
        if account:
            value = account.group(1)
            out["account"] = mask_tail(value if value.upper().startswith("PK") else re.sub(r"\D", "", value))
    elif doc_type == "address":
        line = _ADDRESS.search(text)
        if line:
            out["address"] = line.group(1).strip()[:200]
        if name:
            out["name"] = name
        mine = " ".join(p for p in (profile.get("business_address"), profile.get("city")) if p)
        if not profile.get("business_address"):
            findings.append(_finding("address_not_in_profile", "Add your business address so it can be compared."))
        elif token_overlap(mine, out.get("address") or text) >= 0.6:
            matched += 1
        else:
            findings.append(_finding("address_mismatch", "The address on the document does not match your profile.", True))
    elif doc_type == "activity":
        if token_overlap(profile.get("name") or "", text) >= 0.99:
            matched += 1
            out["business_name_found"] = profile.get("name")
        else:
            findings.append(_finding("business_name_not_found", "Your business name was not found on the document."))
    elif doc_type == "cnic_back":
        number = fields.get("cnic")
        if number:
            out["cnic"] = mask_cnic(number)
            if re.sub(r"\D", "", number) == re.sub(r"\D", "", profile.get("owner_cnic") or ""):
                matched += 1
            else:
                findings.append(_finding("cnic_mismatch", "The CNIC number differs from your profile.", True))
        else:
            findings.append(_finding("cnic_not_found", "No CNIC number could be read from the back of the card."))

    if doc_type in ("bank", "address", "activity"):
        if not doc_date:
            findings.append(_finding("date_missing", "No date could be read from the document."))
        else:
            out["document_date"] = doc_date.isoformat()
            if (today - doc_date).days > 366:
                findings.append(_finding("document_old", "The document is more than a year old."))
    return out, findings, matched


def verification_status(doc, result) -> str:
    """pending | processing | under_review | verified | rejected | resubmission_required"""
    if doc.review_status:
        return {"approved": "verified"}.get(doc.review_status, doc.review_status)
    if doc.status == "uploaded":
        return "pending"
    if doc.status == "processing":
        return "processing"
    if doc.status == "unreadable":
        return "resubmission_required"
    checks = (getattr(result, "findings", None) or {}) if result is not None else {}
    if doc.status == "processed" and checks.get("matched", 0) > 0 and not checks.get("items"):
        return "verified"
    return "under_review"
