"""Which kind of document does the OCR text look like? Deterministic, versioned and deliberately cautious.

A type is named only when at least two separate signs of it are present and none of the requested
type's signs are. Anything less is ``None``: an unusual but genuine layout is never called wrong.
The answer says what a page looks like, never whether it is authentic.
"""
from __future__ import annotations

import re

VERSION = "ocr-rules-1"

_SIGNS: dict[str, tuple[str, ...]] = {
    "cnic_front": (r"\bidentity\s+card\b", r"\bnational\s+identity\b", r"\bcountry\s+of\s+stay\b",
                   r"\bfather(?:'s)?\s+name\b", r"\bdate\s+of\s+birth\b", r"\bidentity\s+number\b"),
    "cnic_back": (r"\bpresent\s+address\b", r"\bpermanent\s+address\b", r"\bregistrar\s+general\b",
                  r"موجودہ\s+پتہ", r"مستقل\s+پتہ"),
    "ntn_certificate": (r"\bnational\s+tax\s+number\b", r"\bNTN\s+certificate\b",
                        r"\btax(?:payer)?\s+registration\s+certificate\b", r"\bregional\s+tax\s+office\b"),
    "registration_certificate": (r"\bcertificate\s+of\s+(?:incorporation|registration)\b",
                                 r"\bincorporat(?:ed|ion)\b", r"\bcompanies\s+act\b",
                                 r"\bsecurities\s+and\s+exchange\s+commission\b", r"\bregistrar\s+of\s+(?:companies|firms)\b"),
    "bank_statement": (r"\bstatement\s+of\s+account\b|\baccount\s+statement\b|\bbank\s+statement\b",
                       r"\bopening\s+balance\b", r"\bclosing\s+balance\b", r"\bwithdrawals?\b|\bdebit\b",
                       r"\bdeposits?\b|\bcredit\b", r"\btransaction\b"),
    "bank_certificate": (r"\baccount\s+maintenance\s+certificate\b", r"\bto\s+certify\b.*\baccount\b",
                         r"\baccount\s+title\b|\btitle\s+of\s+account\b", r"\bIBAN\b"),
    "tax_return": (r"\bincome\s+tax\s+return\b", r"\btax\s+year\b", r"\backnowledge?ment\b",
                   r"\btaxable\s+income\b", r"\bwealth\s+statement\b"),
    "utility_bill": (r"\b(?:electricity|gas|water)\s+bill\b", r"\bunits?\s+consumed\b|\bmeter\s+(?:no|number|reading)\b",
                     r"\bdue\s+date\b", r"\bamount\s+payable\b|\bpayable\s+within\b"),
}
NAMES = {
    "cnic_front": "the front of a CNIC", "cnic_back": "the back of a CNIC", "ntn_certificate": "an NTN certificate",
    "registration_certificate": "a business registration certificate", "bank_statement": "a bank statement",
    "bank_certificate": "a bank account certificate", "tax_return": "an income tax return", "utility_bill": "a utility bill",
}
# upload category -> types that satisfy it. "activity" takes any business paper, so it is not checked.
ACCEPTS = {
    "cnic": {"cnic_front"}, "cnic_back": {"cnic_back"}, "tax": {"ntn_certificate"},
    "registration": {"registration_certificate"}, "income_tax": {"tax_return"},
    "bank": {"bank_certificate", "bank_statement"}, "address": {"utility_bill"},
}
REQUESTED = {
    "cnic": "the front of your CNIC", "cnic_back": "the back of your CNIC", "tax": "your NTN certificate",
    "registration": "your business registration certificate", "income_tax": "your income tax return or acknowledgment",
    "bank": "your bank account certificate", "address": "your address proof",
}


# Words such as "credit" appear on many papers; a statement also needs one of its first signs.
_NEEDS_ONE_OF_FIRST = {"bank_statement": 3}


def hits(text: str) -> dict[str, int]:
    """type -> number of its separate signs found."""
    out = {}
    for kind, signs in _SIGNS.items():
        found = [bool(re.search(s, text, re.I)) for s in signs]
        if any(found[:_NEEDS_ONE_OF_FIRST.get(kind, len(signs))]):
            out[kind] = sum(found)
    return out


def classify(text: str, doc_type: str) -> dict:
    """``matches``: True (looks as requested), False (clearly something else) or None (cannot tell)."""
    found = hits(text or "")
    accepted = ACCEPTS.get(doc_type)
    out = {"version": VERSION, "detected": None, "matches": None, "signs": found}
    if accepted is None or not found:
        return out
    if accepted & found.keys():
        out["matches"] = True
        out["detected"] = max(accepted & found.keys(), key=found.__getitem__)
        return out
    best = max(found, key=found.__getitem__)
    if found[best] >= 2:
        out.update(detected=best, matches=False)
    return out


def message(detected: str, doc_type: str) -> str:
    return f"This appears to be {NAMES[detected]}. Please upload {REQUESTED[doc_type]}."
