"""The verdict must turn red on a failure and must not claim full verification while something is blocked."""
import importlib.util
from pathlib import Path

import pytest

_path = Path(__file__).resolve().parents[2] / "scripts" / "verify_report.py"
_spec = importlib.util.spec_from_file_location("verify_report", _path)
report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report)

SUITES = [{"name": "backend", "status": "passed", "required": True}]
REQ = {"id": "R1", "module": "M", "rule": "x", "tests": ["backend/tests/test_a.py::test_one"]}


def junit(tmp_path, body):
    p = tmp_path / "r.xml"
    p.write_text(f"<testsuites><testsuite name='s'>{body}</testsuite></testsuites>", encoding="utf-8")
    return report.read_junit(p, "backend")


def case(name="test_one", inner=""):
    return f"<testcase classname='tests.test_a' name='{name}'>{inner}</testcase>"


@pytest.mark.parametrize("body,status,code", [
    (case(), "VERIFIED", 0),
    (case(inner="<failure/>"), "FAILED", 1),
    (case(inner="<skipped/>"), "UNVERIFIED", 1),
    (case("test_other"), "UNVERIFIED", 1),
    (case() + case(inner="<failure/>"), "FAILED", 1),    # a retry pass does not erase a failure
])
def test_statuses_and_exit_code(tmp_path, body, status, code):
    rows = report.build_rows([REQ], junit(tmp_path, body))
    assert rows[0]["status"] == status
    assert report.verdict(rows, SUITES, fast=False)[1] == code


def test_a_blocked_dependency_is_never_reported_as_fully_verified(tmp_path):
    rows = report.build_rows([REQ, {**REQ, "id": "R2", "state": "BLOCKED", "note": "no access"}], junit(tmp_path, case()))
    headline, code = report.verdict(rows, SUITES, fast=False)
    assert rows[1]["status"] == "BLOCKED" and code == 0
    assert headline == "Local checks passed • external verification incomplete"


def test_unmapped_failed_suites_missing_suites_and_fast_mode(tmp_path):
    ok = report.build_rows([REQ], junit(tmp_path, case()))
    assert report.verdict(report.build_rows([{**REQ, "tests": []}], {}), SUITES, False)[1] == 1
    assert report.verdict(ok, [{"name": "tsc", "status": "failed"}], False)[1] == 1
    assert report.verdict(ok, [{"name": "e2e", "status": "skipped", "required": True}], False)[1] == 1
    assert report.verdict(ok, SUITES, fast=True) == ("PARTIAL: fast mode. This is not a full verification", 2)


def test_merging_runs_never_erases_a_failure_and_a_pass_replaces_a_skip():
    got = {"a": "skipped", "b": "failed", "c": "passed"}
    report.merge(got, {"a": "passed", "b": "passed", "c": "skipped", "d": "skipped"})
    assert got == {"a": "passed", "b": "failed", "c": "passed", "d": "skipped"}
