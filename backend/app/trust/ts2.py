"""TS-2: the proposed Trust Score policy (specification 7.5). A preview, not the live score.

Pure functions: the caller supplies a snapshot of evidence and gets the breakdown back. Nothing
here reads or writes the database, so the same evidence always gives the same result.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

POLICY_VERSION = "TS-2.0-preview"

# doc_type -> (points, label). "tax" is the NTN certificate.
WEIGHTS = {
    "registration": (20, "Business registration certificate"),
    "cnic": (15, "Owner or representative CNIC"),
    "tax": (15, "NTN registration certificate"),
    "bank": (10, "Business bank account certificate"),
    "income_tax": (8, "Income tax return or acknowledgment"),
    "address": (7, "Business address proof"),
    "activity": (5, "Business activity evidence"),
}
MANDATORY = ("registration", "cnic", "tax", "bank", "address")
MIN_CATEGORIES = 6
SECP_POINTS = 10
REVIEW_POINTS = 10
FULL_REVIEWERS = 5
PROVISIONAL_CAP = 15

# Category states. Only "accepted" earns points.
CATEGORY_STATES = ("accepted", "pending_review", "rejected", "unreadable", "conflict", "missing")
SECP_STATES = ("confirmed", "unchecked", "requested", "unavailable", "ambiguous", "not_found",
               "expired", "mismatch", "registration_in_progress", "not_applicable")
FBR_STATES = ("confirmed", "unchecked", "requested", "unavailable", "ambiguous", "not_found", "expired", "mismatch")
# Nothing is wrong with the applicant; an official answer or a reviewer is still outstanding.
WAITING = ("unchecked", "requested", "unavailable")


@dataclass(frozen=True)
class Evidence:
    categories: dict[str, str] = field(default_factory=dict)  # doc_type -> state; absent means missing
    company_path: bool = True  # the legal form SECP registers
    secp: str = "unchecked"
    fbr: str = "unchecked"
    return_exempt: bool = False  # a current, reviewer-approved exemption from the income tax return
    falsification_confirmed: bool = False
    open_flags: bool = False  # a fraud flag nobody has decided
    ratings: tuple[int, ...] = ()  # one current eligible star rating per distinct investor


def review_points(ratings: tuple[int, ...]) -> Decimal:
    if not ratings:
        return Decimal(0)
    n = len(ratings)
    mean = Decimal(sum(ratings)) / n
    return REVIEW_POINTS * ((mean - 1) / 4) * min(Decimal(n) / FULL_REVIEWERS, Decimal(1))


def evaluate(e: Evidence) -> dict:
    states = {k: e.categories.get(k, "missing") for k in WEIGHTS}
    required = [*MANDATORY] + ([] if e.return_exempt else ["income_tax"])

    documents, accepted = [], []
    for key, (points, label) in WEIGHTS.items():
        state = states[key]
        exempt = key == "income_tax" and e.return_exempt and state != "accepted"
        counted = state == "accepted" and (key != "tax" or e.fbr == "confirmed")
        note = None
        if state == "accepted" and not counted:
            note = "Accepted as a file, but the FBR taxpayer identity is not confirmed"
        if counted:
            accepted.append(key)
        documents.append({"doc_type": key, "label": label, "state": "exempt" if exempt else state,
                          "points": points if counted else 0, "maximum": points,
                          "required": key in required, "note": note})

    d = sum(row["points"] for row in documents)
    s = SECP_POINTS if e.company_path and e.secp == "confirmed" else 0
    base = d + s

    # A file an accepted category is still waiting on only for the official FBR answer is not a fault of the file.
    missing = [k for k in required if k not in accepted and not (k == "tax" and states[k] == "accepted")]
    conflicts = [k for k, v in states.items() if v == "conflict"]
    blockers = []
    if not e.company_path:
        blockers.append("This legal form is not registered with SECP and needs a legal-form review")
    elif e.secp != "confirmed":
        blockers.append(f"SECP registration is {e.secp.replace('_', ' ')}")
    if e.fbr != "confirmed":
        blockers.append(f"FBR taxpayer identity is {e.fbr.replace('_', ' ')}")
    blockers += [f"{WEIGHTS[k][1]} is {states[k].replace('_', ' ')}" for k in missing]
    blockers += [f"{WEIGHTS[k][1]} conflicts with other evidence" for k in conflicts]
    if e.open_flags:
        blockers.append("A fraud check is waiting for a reviewer")
    enough = len(accepted) >= MIN_CATEGORIES
    if not enough:
        blockers.append(f"{len(accepted)} of at least {MIN_CATEGORIES} categories accepted")

    eligible = not blockers and not e.falsification_confirmed
    r = review_points(e.ratings) if eligible else Decimal(0)
    raw = base + r

    waiting_only = (
        not eligible and not e.falsification_confirmed and e.company_path and not conflicts and not e.open_flags
        and e.secp in (*WAITING, "confirmed") and e.fbr in (*WAITING, "confirmed")
        and all(states[k] in ("accepted", "pending_review") for k in required)
        and len([k for k, v in states.items() if v in ("accepted", "pending_review")]) >= MIN_CATEGORIES
    )
    anything = any(v == "accepted" for v in states.values())

    cap_reason = None
    if e.falsification_confirmed:
        published, badge, cap_reason = 0, "pending", "Falsification confirmed; held for the appeal process"
    elif eligible:
        published = int(raw.quantize(Decimal(1), rounding=ROUND_HALF_UP))
        if published >= 100 and raw != 100:
            published = 99
        badge = "verified"
    elif waiting_only:
        published, badge, cap_reason = None, "pending", "Waiting for an official check or a reviewer"
    else:
        published = min(base, PROVISIONAL_CAP) if anything else 0
        if published < base:
            cap_reason = f"Provisional while evidence is incomplete (limit {PROVISIONAL_CAP})"
        rejected = any(states[k] == "rejected" for k in required)
        in_progress = any(v == "pending_review" for v in states.values())
        if conflicts or e.open_flags:
            badge = "pending"
        elif e.secp == "registration_in_progress" or (rejected and not in_progress) or not (anything or in_progress):
            badge = "not_verified"
        else:
            badge = "pending"

    return {
        "policy_version": POLICY_VERSION,
        "documents": documents,
        "d": d, "s": s, "r": float(r.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "subtotal": float(raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
        "published": published,
        "cap_reason": cap_reason,
        "badge": badge,
        "eligible": eligible,
        "accepted_count": len(accepted),
        "blockers": blockers,
        "review_count": len(e.ratings),
        "public_tier_allowed": badge == "verified",
    }
