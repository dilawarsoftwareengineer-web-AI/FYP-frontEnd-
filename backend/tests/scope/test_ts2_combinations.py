"""All 1,024 combinations: seven documents x SECP x FBR x tax-return exemption.

Expected totals come from the weight table in specification 7.5, typed here, not read from the evaluator.
"""
from __future__ import annotations

import itertools

import pytest

from app.trust.ts2 import Evidence, evaluate

POINTS = {"registration": 20, "cnic": 15, "tax": 15, "bank": 10, "income_tax": 8, "address": 7, "activity": 5}
ALWAYS = {"registration", "cnic", "tax", "bank", "address"}


def expected(files: set[str], secp: bool, fbr: bool, exempt: bool):
    d = sum(v for k, v in POINTS.items() if k in files and (k != "tax" or fbr))
    base = d + (10 if secp else 0)
    required = ALWAYS | (set() if exempt else {"income_tax"})
    complete = required <= files and len(files) >= 6
    eligible = complete and secp and fbr
    if eligible:
        published = base
    elif complete:
        published = None        # only an official answer is outstanding
    else:
        published = min(base, 15) if files else 0
    return d, 10 if secp else 0, eligible, published


def test_every_combination():
    verified_totals, seen = set(), 0
    for flags in itertools.product((False, True), repeat=7):
        files = {k for k, on in zip(POINTS, flags) if on}
        for secp, fbr, exempt in itertools.product((False, True), repeat=3):
            out = evaluate(Evidence(categories={k: "accepted" for k in files}, secp="confirmed" if secp else "unchecked",
                                    fbr="confirmed" if fbr else "unchecked", return_exempt=exempt))
            case = (sorted(files), secp, fbr, exempt)
            assert (out["d"], out["s"], out["eligible"], out["published"]) == expected(files, secp, fbr, exempt), case
            assert (out["badge"] == "verified") == out["eligible"], case
            assert out["public_tier_allowed"] == out["eligible"], case
            if out["eligible"]:
                verified_totals.add(out["published"])
            seen += 1
    assert seen == 1024
    assert verified_totals == {82, 85, 90}


@pytest.mark.parametrize("state", ["pending_review", "rejected", "unreadable", "conflict", "missing", "expired", "bogus"])
def test_no_state_other_than_accepted_earns_points(state):
    out = evaluate(Evidence(categories={k: state for k in POINTS}, secp=state, fbr=state))
    assert (out["d"], out["s"], out["r"], out["eligible"]) == (0, 0, 0.0, False)
    assert out["badge"] != "verified"


def test_unknown_categories_and_a_redundant_exemption_add_nothing():
    files = {k: "accepted" for k in POINTS}
    plain = evaluate(Evidence(categories=files, secp="confirmed", fbr="confirmed"))
    extra = evaluate(Evidence(categories={**files, "selfie": "accepted"}, secp="confirmed", fbr="confirmed",
                              return_exempt=True))
    assert plain["published"] == extra["published"] == 90


@pytest.mark.parametrize("ratings,points", [((), 0), ((5,), 2.0), ((5,) * 4, 8.0), ((5,) * 5, 10.0), ((5,) * 9, 10.0),
                                            ((1,) * 5, 0), ((3,) * 5, 5.0), ((4, 4, 5), 5.0)])
def test_investor_feedback_points(ratings, points):
    # 10 x (mean - 1) / 4 x min(n / 5, 1); (4,4,5): mean 13/3, 10 x 0.83333 x 0.6 = 5.00
    out = evaluate(Evidence(categories={k: "accepted" for k in POINTS}, secp="confirmed", fbr="confirmed", ratings=ratings))
    assert out["r"] == pytest.approx(points, abs=0.005)
