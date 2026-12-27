"""Every worked case of specification 7.5, with the expected values written out by hand."""
from __future__ import annotations

import itertools

import pytest

from app.trust.ts2 import Evidence, evaluate

ALL = ("registration", "cnic", "tax", "bank", "income_tax", "address", "activity")


def ok(*keys):
    return {k: "accepted" for k in keys}


def full(keys=ALL, **kw):
    return Evidence(categories=ok(*keys), secp="confirmed", fbr="confirmed", **kw)


SIX_EXEMPT = ("registration", "cnic", "tax", "bank", "address", "activity")
SIX_NO_ACTIVITY = ("registration", "cnic", "tax", "bank", "income_tax", "address")

CASES = [
    ("nothing", Evidence(), 0, 0, 0, "not_verified"),
    ("pre-registration founder", Evidence(categories=ok("cnic"), secp="registration_in_progress"), 15, 0, 15, "not_verified"),
    ("three core, no registry", Evidence(categories=ok("registration", "cnic", "tax"), fbr="confirmed"), 50, 0, 15, "pending"),
    ("plus statement and unreadable", Evidence(categories={**ok("registration", "cnic", "tax"), "bank": "pending_review",
                                                           "activity": "unreadable"}, fbr="confirmed"), 50, 0, 15, "pending"),
    ("bank accepted instead", Evidence(categories=ok("registration", "cnic", "tax", "bank"), fbr="confirmed"), 60, 0, 15, "pending"),
    ("all seven, registry down", Evidence(categories=ok(*ALL), secp="unavailable", fbr="confirmed"), 80, 0, None, "pending"),
    ("six with exemption", full(SIX_EXEMPT, return_exempt=True), 72, 10, 82, "verified"),
    ("six without activity", full(SIX_NO_ACTIVITY), 75, 10, 85, "verified"),
    ("all seven", full(), 80, 10, 90, "verified"),
    ("one five-star investor", full(ratings=(5,)), 80, 10, 92, "verified"),
    ("five averaging 4.2", full(ratings=(5, 4, 4, 4, 4)), 80, 10, 98, "verified"),
    ("five five-star", full(ratings=(5,) * 5), 80, 10, 100, "verified"),
]


@pytest.mark.parametrize("name,evidence,d,s,published,badge", CASES, ids=[c[0] for c in CASES])
def test_worked_case(name, evidence, d, s, published, badge):
    out = evaluate(evidence)
    assert (out["d"], out["s"], out["published"], out["badge"]) == (d, s, published, badge)


def test_three_core_documents_can_never_reach_the_badge_or_100():
    out = evaluate(full(("registration", "cnic", "tax"), ratings=(5,) * 9))
    assert out["badge"] != "verified" and out["published"] == 15 and out["r"] == 0


def test_six_files_without_the_tax_identity_fail():
    out = evaluate(full(("registration", "cnic", "bank", "income_tax", "address", "activity")))
    assert not out["eligible"] and out["published"] == 15


def test_tax_certificate_earns_nothing_until_fbr_confirms_the_identity():
    for fbr in ("unchecked", "mismatch", "unavailable"):
        out = evaluate(Evidence(categories=ok(*ALL), secp="confirmed", fbr=fbr))
        assert next(r for r in out["documents"] if r["doc_type"] == "tax")["points"] == 0 and out["badge"] != "verified"


def test_missing_return_without_an_approved_exemption_is_not_eligible():
    assert not evaluate(full(SIX_EXEMPT))["eligible"]
    assert evaluate(full(SIX_EXEMPT, return_exempt=True))["eligible"]


def test_optional_conflict_holds_the_badge_but_an_unreadable_optional_file_does_not():
    base = ok(*SIX_NO_ACTIVITY)
    held = evaluate(Evidence(categories={**base, "activity": "conflict"}, secp="confirmed", fbr="confirmed"))
    fine = evaluate(Evidence(categories={**base, "activity": "unreadable"}, secp="confirmed", fbr="confirmed"))
    assert (held["badge"], fine["badge"], fine["published"]) == ("pending", "verified", 85)


def test_confirmed_falsification_publishes_zero():
    out = evaluate(full(ratings=(5,) * 5, falsification_confirmed=True))
    assert (out["published"], out["badge"], out["r"]) == (0, "pending", 0)


def test_legal_form_outside_secp_never_gets_secp_points():
    out = evaluate(full(company_path=False))
    assert out["s"] == 0 and not out["eligible"]


def test_a_rounded_total_cannot_become_100():
    # 80 + 10 + 9.6 (five investors, mean 4.84) rounds to 100 but the raw score is 99.6
    out = evaluate(full(ratings=(5,) * 21 + (1,)))
    assert 99.5 <= out["subtotal"] < 100 and out["published"] == 99


def test_bounds_no_duplicate_credit_and_100_needs_everything():
    keys = ALL
    for chosen in itertools.product([False, True], repeat=len(keys)):
        cats = ok(*[k for k, on in zip(keys, chosen) if on])
        for secp, ratings in itertools.product(("confirmed", "unchecked"), ((), (5,) * 7)):
            e = Evidence(categories=cats, secp=secp, fbr="confirmed", ratings=ratings)
            out = evaluate(e)
            assert out == evaluate(e)
            assert out["published"] is None or 0 <= out["published"] <= 100
            assert 0 <= out["d"] <= 80 and out["subtotal"] <= 100
            if out["published"] == 100:
                assert out["d"] == 80 and out["s"] == 10 and out["r"] == 10
            if not out["eligible"]:
                assert out["r"] == 0 and out["badge"] != "verified"
