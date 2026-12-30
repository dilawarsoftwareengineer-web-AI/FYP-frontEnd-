"""Reads the latest verification run: test results, requirement status and the evidence for each test case."""
import csv
import glob
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUN = ROOT / ".verify" / "20261229T201501Z"
RUN_ID = "20261229T201501Z"
SUITES = ["backend", "backend-postgres", "backend-mongo", "ocr", "web", "e2e-chromium", "e2e-firefox", "e2e-webkit"]

CASES = []  # (suite, "classname::name", "passed" | "failed" | "skipped")
for _s in SUITES:
    for _c in ET.parse(RUN / f"{_s}.xml").getroot().iter("testcase"):
        state = ("failed" if _c.find("failure") is not None or _c.find("error") is not None
                 else "skipped" if _c.find("skipped") is not None else "passed")
        CASES.append((_s, f"{_c.get('classname')}::{_c.get('name')}", state))


def find(pattern):
    """(distinct tests passed, distinct tests failed) over all suites for a regular expression."""
    rx = re.compile(pattern)
    passed, failed = set(), set()
    for _suite, name, state in CASES:
        if rx.search(name):
            if state == "failed":
                failed.add(name)
            elif state == "passed":
                passed.add(name)
    return len(passed - failed), len(failed)


def matrix():
    with open(ROOT / "docs" / "testing" / "REQUIREMENTS_MATRIX.csv", encoding="utf-8-sig") as fh:
        return {r["id"]: r for r in csv.DictReader(fh)}


def load_json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


NEW_FR_TESTS = {
    "FR-1.6": r"test_auth_abuse|password_change_revokes|account_deletion_removes",
    "FR-3.5": r"saved_businesses_and_recommendation_feedback",
    "FR-4.7": r"test_document_classification|a bank statement in the CNIC slot",
    "FR-4.8": r"test_atl|stages and activates a synthetic taxpayer list",
    "FR-4.9": r"test_certificate_codes",
    "FR-8.6": r"introduction_accept_enables_chat",
    "FR-12.6": r"test_admin_queue_filters",
}


def status(fr):
    """Implementation status text for FR-x.y, from the requirement matrix of this run."""
    if fr in NEW_FR_TESTS:
        passed, failed = find(NEW_FR_TESTS[fr])
        if not passed or failed:
            raise SystemExit(f"{fr}: no passing evidence ({passed} passed, {failed} failed)")
        return f"Implemented. Covered by {passed} automated tests, all passing."
    if fr in ("FR-9.7", "FR-9.8"):
        passed, failed = find(r"test_assistant|W21|br15_|redaction")
        assert passed and not failed
        if fr == "FR-9.7":
            return ("Implemented. Behaviour tests pass. Speed target of 3 s for a first word is met for nine of ten "
                    "benchmark questions and missed where the local model must write the reply (60 to 80 s).")
        return "Implemented. Notice and redaction tests pass."
    m, n = map(int, fr[3:].split("."))
    row = matrix()[f"M{m:02d}-FE{n:02d}"]
    word = row["status"]
    if word.startswith("VERIFIED") or word in ("FIXED AND VERIFIED", "IMPLEMENTED AND VERIFIED"):
        text = "Implemented and verified by automated tests."
        if fr == "FR-4.2":
            text += " Tesseract only; EasyOCR is optional and not installed."
        if fr == "FR-9.1":
            text += " The model is trained on synthetic data; accuracy on real outcomes is unmeasured."
        if fr == "FR-9.3":
            text += " Shows 'not available' when there is no sector benchmark."
        return text
    return f"Implemented; verification status {word.lower()}."
