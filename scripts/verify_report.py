"""Turns JUnit results into the requirement matrix, the field coverage table and one verdict.

Pure functions over files, so the verdict rules can be tested (backend/tests/test_verify_report.py).
"""
from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

PASS, FAIL, SKIP = "passed", "failed", "skipped"
OPEN_STATES = ("BLOCKED", "PENDING DECISION", "UNVERIFIED", "FAILED", "FLAKY")


def read_junit(path: Path, suite: str) -> dict[str, str]:
    """{test id: passed|failed|skipped}. A test id is "<file>::<name>"."""
    results: dict[str, str] = {}
    if not path.exists():
        return results
    for ts in ET.parse(path).getroot().iter("testsuite"):
        for case in ts.findall("testcase"):
            name = case.get("name", "")
            classname = case.get("classname", "")
            if suite == "backend":
                parts = classname.split(".")
                while parts and not parts[-1].startswith("test_"):   # drop a test class suffix
                    parts.pop()
                file = "backend/" + "/".join(parts) + ".py"
            elif suite == "web":
                file = (ts.get("name") or classname).replace("\\", "/")
            else:
                file = "e2e/specs/" + Path((ts.get("name") or classname).replace("\\", "/")).name
            state = FAIL if case.find("failure") is not None or case.find("error") is not None else (
                SKIP if case.find("skipped") is not None else PASS)
            key = f"{file}::{name}"
            if results.get(key) != FAIL:     # a failure in one browser or retry is never erased by another pass
                results[key] = state
    return results


def merge(into: dict[str, str], found: dict[str, str]) -> None:
    """A failure is never erased; a pass replaces a skip (the same test ran where its tool is installed)."""
    rank = {SKIP: 0, PASS: 1, FAIL: 2}
    for key, value in found.items():
        if rank[value] >= rank.get(into.get(key, SKIP), 0):
            into[key] = value


def matches(pattern: str, results: dict[str, str]) -> dict[str, str]:
    """Tests selected by "<file glob-free path>::<name regex>"; an empty regex selects the whole file."""
    file, _, name = pattern.partition("::")
    rx = re.compile(name)
    return {k: v for k, v in results.items() if k.split("::", 1)[0] == file and rx.search(k.split("::", 1)[1])}


def requirement_status(req: dict, results: dict[str, str]) -> tuple[str, str]:
    """-> (status, evidence). A declared open state is never upgraded by passing tests."""
    if req.get("not_applicable"):
        return "NOT APPLICABLE", req["not_applicable"]
    found: dict[str, str] = {}
    missing = []
    for pattern in req.get("tests", []):
        hit = matches(pattern, results)
        found.update(hit)
        if not any(v != SKIP for v in hit.values()):
            missing.append(pattern)
    counts = f"{sum(v == PASS for v in found.values())} passed, {sum(v == FAIL for v in found.values())} failed"
    if any(v == FAIL for v in found.values()):
        return "FAILED", counts
    if req.get("state"):
        return req["state"], f"{counts}. {req.get('note', '')}".strip()
    if not req.get("tests"):
        return "UNMAPPED", "no test is linked to this requirement"
    if missing:
        return "UNVERIFIED", f"did not run: {'; '.join(missing)}"
    return req.get("verdict", "VERIFIED"), counts


def verdict(rows: list[dict], suites: list[dict], fast: bool) -> tuple[str, int]:
    """-> (headline, exit code). 0 only when every mandatory local check ran and passed."""
    broken = [s["name"] for s in suites if s["status"] == FAIL]
    missing = [s["name"] for s in suites if s["status"] == SKIP and s.get("required")]
    bad = [r["id"] for r in rows if r["status"] in ("FAILED", "FLAKY", "UNMAPPED")]
    if broken or bad:
        return f"FAILED: {len(broken)} suite(s) and {len(bad)} requirement(s) need work", 1
    if fast:
        return "PARTIAL: fast mode. This is not a full verification", 2
    unrun = [r["id"] for r in rows if r["status"] == "UNVERIFIED" and r.get("declared") is None]
    if missing or unrun:
        return f"INCOMPLETE: {len(missing)} required suite(s) and {len(unrun)} requirement(s) did not run", 1
    if any(r["status"] in OPEN_STATES for r in rows):
        return "Local checks passed • external verification incomplete", 0
    return "All checks passed", 0


def build_rows(requirements: list[dict], results: dict[str, str]) -> list[dict]:
    rows = []
    for req in requirements:
        status, evidence = requirement_status(req, results)
        rows.append({**req, "status": status, "evidence": evidence, "declared": req.get("state")})
    return rows


def write_matrix(rows: list[dict], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "module", "actor", "acceptance_rule", "implementation", "tests", "baseline", "status", "evidence", "note"])
        for r in rows:
            w.writerow([r["id"], r["module"], r.get("actor", ""), r["rule"], r.get("code", ""), " | ".join(r.get("tests", [])),
                        r.get("baseline", ""), r["status"], r["evidence"], r.get("note", "")])


def module_table(rows: list[dict]) -> str:
    columns = {
        "Required": lambda s: s != "NOT APPLICABLE",
        "Already passed": lambda s: s in ("VERIFIED", "VERIFIED UNCHANGED"),
        "Tests added only": lambda s: s == "VERIFIED TESTS ADDED",
        "Fixed": lambda s: s.startswith(("FIXED", "TEST CORRECTED")),
        "Newly implemented": lambda s: s.startswith("IMPLEMENTED"),
        "Failed / flaky": lambda s: s in ("FAILED", "FLAKY", "UNMAPPED"),
        "Blocked / unverified": lambda s: s in ("BLOCKED", "PENDING DECISION", "UNVERIFIED"),
    }
    order: list[str] = []
    for r in rows:
        if r["module"] not in order:
            order.append(r["module"])
    lines = ["| Module / group | " + " | ".join(columns) + " |", "|---|" + "---:|" * len(columns)]
    total = [0] * len(columns)
    for module in order:
        cells = [sum(test(r["status"]) for r in rows if r["module"] == module) for test in columns.values()]
        total = [a + b for a, b in zip(total, cells)]
        lines.append(f"| {module} | " + " | ".join(map(str, cells)) + " |")
    lines.append("| **Total** | " + " | ".join(f"**{c}**" for c in total) + " |")
    required, verified = total[0], sum(total[1:5])
    if required:
        lines.append(f"\nVerified coverage: {verified} of {required} applicable requirement IDs ({100 * verified // required}%). "
                     "Open, failed and blocked requirements stay in the denominator.")
    return "\n".join(lines)


def load_requirements(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    ids = [r["id"] for r in data]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise ValueError(f"duplicate requirement ids: {sorted(dup)}")
    return data
