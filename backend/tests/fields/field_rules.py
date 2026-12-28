"""Hand-written validation rules for every request field.

The expected values come from the documented rules (SRS, scope, UI labels, column sizes), not from the
validators under test. Each entry lists values the server must refuse and boundary values it must accept.
`test_field_rules.py` sends both through the real API, and fails when the API gains a field missing here.

F-IDs are stable: "F-<schema>.<field>". They are referenced by docs/testing/FIELD_COVERAGE.csv.
"""
from __future__ import annotations

from datetime import date, timedelta

OMIT = object()  # remove the field from the body
THIS_YEAR = date.today().year
TOMORROW = (date.today() + timedelta(days=1)).isoformat()


def s(n: int) -> str:
    return "a" * n


NUL = "ab\x00cdefghijklmnopqrstuvwxyz"   # PostgreSQL cannot store a NUL byte
BLANK = " " * 25                          # long enough to pass any minimum length before trimming


def required_text(lo: int, hi: int | None, *, extra_bad=(), good=()):
    """A mandatory free-text field: not omitted, null or blank; lo..hi characters; storable."""
    bad = [OMIT, None, "", BLANK, NUL, 12345, *extra_bad]
    ok = [s(lo), *good]
    if lo > 1:
        bad.append(s(lo - 1))
    if hi:
        bad.append(s(hi + 1))
        ok.append(s(hi))
    return {"bad": bad, "ok": ok}


def optional_text(hi: int, *, extra_bad=(), good=()):
    return {"bad": [s(hi + 1), NUL, 12345, *extra_bad], "ok": [OMIT, None, "", s(hi), "Ünïcode – تجارت", *good]}


def money(*, required=False, positive=False):
    """PKR amounts: finite, at most 2 decimals and 18 digits; negative values are never valid."""
    bad = ["abc", "NaN", "Infinity", "-1", "-0.01", "1.001", "1" + "0" * 16]
    ok = ["0.01", "9999999999999999.99"]
    if positive:
        bad.append("0")
    else:
        ok.append("0")
    if required:
        bad += [OMIT, None, ""]
    else:
        ok += [OMIT, None]
    return {"bad": bad, "ok": ok}


def ratio(lo: int, hi: int):
    """Optional percentage-like value with 2 decimals."""
    return {"bad": ["abc", "NaN", "Infinity", str(lo - 1), str(hi + 1), "1.001"], "ok": [OMIT, None, str(lo), "0", str(hi), "-0.01"]}


def enum(*values, required=True, extra_bad=()):
    bad = ["nope", "", 7, values[0].upper(), *extra_bad]
    ok = list(values)
    if required:
        bad += [OMIT, None]
    return {"bad": bad, "ok": ok}


def email_field():
    return {"bad": [OMIT, None, "", "plain", "a@", "@b.com", "a b@example.com", s(250) + "@example.com", NUL],
            "ok": ["First.Last+tag@Example.com"]}


def reason(lo: int = 5, hi: int = 2000):
    return required_text(lo, hi)


FIELDS: dict[str, dict[str, dict]] = {
    "RegisterIn": {
        "email": email_field(),
        "password": {"bad": [OMIT, None, "", "short1A", "alllowercase123", "NOLOWERCASE123", "NoDigitsHereAtAll", s(129), BLANK],
                     "ok": ["Abcdef1234"]},
        "role": enum("business", "investor", extra_bad=("admin",)),
    },
    "LoginIn": {
        "email": {**email_field(), "ok": []},  # an unknown address is a 401, not a boundary value
        "password": {"bad": [OMIT, None, "", s(129), "wrong-Passw0rd"], "ok": []},
    },
    "ForgotIn": {"email": {"bad": [OMIT, None, "", "plain", NUL], "ok": ["nobody@example.com"]}},
    "ResetIn": {
        "token": {"bad": [OMIT, None, "", "short", s(201), s(43)], "ok": []},
        "new_password": {"bad": [OMIT, None, "", "weak", s(129)], "ok": []},
    },
    "ChangePasswordIn": {
        "current_password": {"bad": [OMIT, None, "", "wrong-Passw0rd", s(5000)], "ok": []},
        "new_password": {"bad": [OMIT, None, "", "weak", "alllowercase123", "Aa1" + s(5000)], "ok": ["An0therPassw0rd"]},
    },
    "BusinessProfileIn": {
        "name": required_text(2, 200),
        "owner_name": optional_text(200),
        "owner_cnic": {"bad": [OMIT, None, "", BLANK, "35202-123456-1", "3520212345671x", "35202 1234567 1", s(15), NUL],
                       "ok": ["35202-1234567-1", "3520212345671", " 35202-1234567-1 ", "00000-0000001-0"]},
        "registration_number": optional_text(64, good=("0000123",)),
        "sector": required_text(2, 100),
        "description": optional_text(5000),
        "city": optional_text(100),
        "year_established": {"bad": [OMIT, None, "", "abc", 1899, THIS_YEAR + 1, 2020.5],
                             "ok": [1900, THIS_YEAR]},
        "funding_sought": money(required=True, positive=True),
        "business_type": enum("startup", "established"),
        "ntn_number": {"bad": ["123456", "123456789", "12345a7", "1234567-12", NUL],
                       "ok": [OMIT, None, "", "0012345", "1234567-8", "12345678"]},
        "business_address": optional_text(300),
    },
    "FinancialCreateIn": {
        "year": {"bad": [OMIT, None, "", "abc", 2019, THIS_YEAR + 1, -1, 2021.5], "ok": [2020, THIS_YEAR]},
        "revenue": money(required=True),
        "profit_margin": ratio(-1000, 1000),
        "growth_rate": ratio(-100, 100000),
        "future_valuation": money(),
        "customers": {"bad": ["abc", -1, 1.5, 10**20], "ok": [OMIT, None, 0, 2_000_000_000]},
        "prior_funding": money(),
        "monthly_expenses": money(),
        "cash_balance": money(),
    },
    "InvestorProfileIn": {
        "display_name": required_text(2, 200),
        "organization": optional_text(200),
        "bio": optional_text(5000),
        "interest_text": optional_text(2000),
        "sectors": {"bad": [OMIT, None, [], [""], ["  "], ["a"], [s(101)], ["x"] * 31, "Agritech", [NUL]],
                    "ok": [["AI"], [s(100)], ["Agritech", "agritech"]]},
        "stages": {"bad": [OMIT, None, [], ["seed"], "early"], "ok": [["early"], ["early", "growth", "established"]]},
        "ticket_min": {"bad": [OMIT, None, "abc", "-1", "NaN", "10000001", "1.001"], "ok": ["0", "10000000"]},
        "ticket_max": {"bad": [OMIT, None, "abc", "0", "-1", "Infinity", "999999"], "ok": ["1000000", "9999999999999999"]},
        "visibility": {"bad": ["public", "", 1], "ok": [OMIT, "verified_businesses", "hidden"]},
    },
    "PortfolioIn": {
        "company": required_text(1, 200),
        "sector": optional_text(100),
        "amount": money(),
        "roi": ratio(-100, 100000),
        "year": {"bad": ["abc", 1899, THIS_YEAR + 1, 2020.5], "ok": [OMIT, None, 1900, THIS_YEAR]},
    },
    "RegistrationIn": {
        "legal_form": {"bad": ["llc", 5, NUL], "ok": [OMIT, None, "", "private_limited", "llp", "association_of_persons", "sole_proprietor", "other"]},
        "taxpayer_type": {"bad": ["person", 5], "ok": [OMIT, None, ""]},
        "legal_name": optional_text(200),
        "trading_name": optional_text(200),
        "registration_authority": optional_text(120),
        "registration_number": optional_text(64, good=("0001234",)),
        "incorporation_date": {"bad": ["abc", "2021-02-29", "2020-13-01", TOMORROW], "ok": [OMIT, None, "2020-02-29"]},
        "registration_in_progress": {"bad": ["maybe", 5], "ok": [OMIT, True, False]},
        "ntn_number": {"bad": ["123456", "abcdefg", s(17)], "ok": [OMIT, None, "", "0012345"]},
    },
    "VerificationDetailsIn": {
        "ntn_number": {"bad": ["123456", "abcdefg", s(17), 12, NUL], "ok": [OMIT, None, "", "0012345", "1234567-8"]},
        "business_address": optional_text(300),
        "income_tax_exception": optional_text(500),
    },
    "DeclarationsIn": {
        "former_names": {"bad": [["x" * 201], ["a"] * 11, "name", [5], [NUL]], "ok": [OMIT, [], ["Old Name"], ["a"] * 10]},
        "directors": {"bad": [["x" * 201], ["a"] * 21, "name", [5], [NUL]], "ok": [OMIT, [], ["A Director"], ["a"] * 20]},
    },
    "AskIn": {"question": required_text(1, 1000)},
    "ReviewIn": {
        "stars": {"bad": [OMIT, None, 0, 6, -1, 4.5, "abc", True], "ok": [1, 5]},
        "text": optional_text(2000),
    },
    "ReportIn": {
        # "investor" needs a different reporter and target: covered by test_report_an_investor
        "target_type": {"bad": enum("business", "investor")["bad"], "ok": ["business"]},
        "target_id": {"bad": [OMIT, None, 0, -1, "abc", 999999], "ok": []},
        "reason": required_text(10, 2000),
    },
    "ReviewReportIn": {"reason": required_text(10, 2000)},
    "FeedbackIn": {"status": enum("saved", "dismissed")},
    "PreferencesIn": {"disabled_types": {"bad": [["nope"], "message", [1], ["message"] * 11], "ok": [OMIT, [], ["message", "review"]]}},
    "IntroductionIn": {
        "business_id": {"bad": [OMIT, None, "abc", 999999, 0, -1], "ok": []},
        "note": optional_text(1000),
    },
    "ConfirmIn": {"password": {"bad": [OMIT, None, "", "wrong-Passw0rd", s(257)], "ok": []}},
    "AppealIn": {"statement": required_text(20, 2000)},
    "ExemptionIn": {"basis": required_text(20, 1000)},
    "ChatKeyIn": {
        "public_key": {"bad": [OMIT, None, "", s(79), s(201), "!" * 90], "ok": ["A" * 80, "A" * 200]},
        "wrapped_key": {"bad": [OMIT, None, "", s(79), s(401), "!" * 90], "ok": ["A" * 80, "A" * 400]},
        "wrap_iv": {"bad": [OMIT, None, "", s(15), s(25), "!" * 16], "ok": ["A" * 16, "A" * 24]},
        "salt": {"bad": [OMIT, None, "", s(15), s(65), "!" * 16], "ok": ["A" * 16, "A" * 64]},
        "iterations": {"bad": [OMIT, None, "abc", 599_999, 5_000_001, -1], "ok": [600_000, 5_000_000]},
    },
}
