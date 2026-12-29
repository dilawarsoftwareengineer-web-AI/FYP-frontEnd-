#!/usr/bin/env python3
"""One command that verifies the whole project and says what is and is not proven.

    python scripts/verify_all.py                 full run: static checks, unit, API, PostgreSQL, build, browser
    python scripts/verify_all.py --fast          static checks and unit/API tests only (never a full verification)
    python scripts/verify_all.py --only fields   one module of backend tests (auth, fields, scope, security, ...)

Everything runs against throwaway databases, containers and accounts. No external service is called and no
existing data is read or changed. See docs/testing/VERIFY.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
DOCS = ROOT / "docs" / "testing"
sys.path.insert(0, str(Path(__file__).parent))
import verify_report as report  # noqa: E402

WINDOWS = os.name == "nt"
PREFIX = "vbverify"


def find_python() -> str:
    for candidate in (os.environ.get("VB_PYTHON"), BACKEND / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")):
        if candidate and Path(candidate).exists():
            return str(candidate)
    return sys.executable


def exe(name: str) -> str:
    return shutil.which(name) or name


def node() -> list[str]:
    """The test libraries (jsdom, undici) need Node 22.22.2+ or 24.15+; fetch Node 24 through npx otherwise."""
    try:
        version = tuple(int(x) for x in subprocess.check_output([exe("node"), "-v"], text=True).strip()[1:].split(".")[:3])
    except (OSError, ValueError, subprocess.CalledProcessError):
        return []
    if (22, 22, 2) <= version < (23,) or (24, 15) <= version < (25,) or version >= (26,):
        return [exe("node")]
    return [exe("npx"), "-y", "node@24"]


class Run:
    def __init__(self, out: Path):
        self.out = out
        self.suites: list[dict] = []
        self.results: dict[str, str] = {}

    def step(self, name: str, command: list[str], *, cwd: Path = ROOT, env: dict | None = None, required: bool = True,
             junit: tuple[Path, str] | None = None, expect_tests: bool = False) -> bool:
        print(f"--- {name}", flush=True)
        log = self.out / f"{name}.log"
        started = time.time()
        with log.open("w", encoding="utf-8", errors="replace") as fh:
            try:
                code = subprocess.run(command, cwd=cwd, env={**os.environ, **(env or {})}, stdout=fh,
                                      stderr=subprocess.STDOUT, timeout=5400).returncode
            except (OSError, subprocess.TimeoutExpired) as exc:
                fh.write(f"\n{type(exc).__name__}: {exc}\n")
                code = 127
        status = report.PASS if code == 0 else report.FAIL
        counts = {}
        if junit:
            found = report.read_junit(*junit)
            report.merge(self.results, found)
            counts = {s: sum(v == s for v in found.values()) for s in (report.PASS, report.FAIL, report.SKIP)}
            if expect_tests and not found:
                status = report.FAIL     # a suite that collected nothing is a failure, not a pass
        self.suites.append({"name": name, "status": status, "required": required, "exit": code,
                            "seconds": round(time.time() - started), **counts, "command": " ".join(map(str, command)),
                            "log": str(log.relative_to(ROOT))})
        print(f"    {status} in {time.time() - started:.0f}s {counts or ''}", flush=True)
        return status == report.PASS

    def skip(self, name: str, why: str, required: bool = True) -> None:
        print(f"--- {name}\n    not run: {why}", flush=True)
        self.suites.append({"name": name, "status": report.SKIP, "required": required, "why": why})


def docker(*args: str, check: bool = True, **kw) -> subprocess.CompletedProcess:
    return subprocess.run([exe("docker"), *args], capture_output=True, text=True, check=check, **kw)


def docker_available() -> bool:
    try:
        return docker("info", check=False, timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_http(url: str, seconds: int = 180) -> None:
    deadline = time.time() + seconds
    while True:
        try:
            urllib.request.urlopen(url, timeout=5)
            return
        except Exception:  # noqa: BLE001 - not up yet
            if time.time() > deadline:
                raise
            time.sleep(2)


def pytest_step(run: Run, name: str, python: str, paths: list[str], env: dict | None = None, extra: list[str] | None = None) -> None:
    xml = run.out / f"{name}.xml"
    run.step(name, [python, "-m", "pytest", *(extra or []), "-q", "-p", "no:cacheprovider", "-rsf",
                    "-W", "ignore::DeprecationWarning", f"--junitxml={xml}", "-o", "junit_family=xunit2", *paths],
             cwd=BACKEND, env=env, junit=(xml, "backend"), expect_tests=True)


def postgres_step(run: Run, python: str) -> None:
    if not docker_available():
        return run.skip("backend-postgres", "Docker is not running")
    name, port, password = f"{PREFIX}-pg", free_port(), secrets.token_hex(12)
    docker("rm", "-f", name, check=False)
    try:
        docker("run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:5432", "-e", f"POSTGRES_PASSWORD={password}",
               "-e", "POSTGRES_USER=vb", "-e", "POSTGRES_DB=vb_test", "postgres:15-alpine")
        for _ in range(60):
            if docker("exec", name, "psql", "-h", "127.0.0.1", "-U", "vb", "-d", "vb_test", "-c", "select 1", check=False).returncode == 0:
                break
            time.sleep(1)
        url = f"postgresql+psycopg://vb:{password}@127.0.0.1:{port}/vb_test"
        run.step("migrations-postgres", [python, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env={"DATABASE_URL": url})
        pytest_step(run, "backend-postgres", python, ["tests/core", "tests/data", "tests/fields", "tests/scope"],
                    env={"VB_TEST_PG_URL": url}, extra=["-p", "tests.data.pg_plugin"])
    finally:
        docker("rm", "-f", "-v", name, check=False)


def start_test_mongo() -> str | None:
    """A throwaway MongoDB for every backend step: uploads are stored there. Returns its container name."""
    if not docker_available():
        return None
    name, port = f"{PREFIX}-testdb", free_port()
    docker("rm", "-f", "-v", name, check=False)
    docker("run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:27017", "mongo:7")
    for _ in range(60):
        if docker("exec", name, "mongosh", "--quiet", "--eval", "db.runCommand({ping:1})", check=False).returncode == 0:
            break
        time.sleep(1)
    os.environ["VB_TEST_MONGO_URL"] = os.environ["MONGO_URL"] = f"mongodb://127.0.0.1:{port}"
    return name


def mongo_step(run: Run, python: str) -> None:
    """The audit-log mirror is tested against a real, throwaway MongoDB."""
    if not docker_available():
        return run.skip("backend-mongo", "Docker is not running")
    name, port = f"{PREFIX}-mongo", free_port()
    docker("rm", "-f", "-v", name, check=False)
    try:
        docker("run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:27017", "mongo:7")
        for _ in range(60):
            if docker("exec", name, "mongosh", "--quiet", "--eval", "db.runCommand({ping:1})", check=False).returncode == 0:
                break
            time.sleep(1)
        pytest_step(run, "backend-mongo", python, ["tests/data/test_mongo_live.py"],
                    env={"VB_TEST_MONGO_URL": f"mongodb://127.0.0.1:{port}"})
    finally:
        docker("rm", "-f", "-v", name, check=False)


def ocr_step(run: Run) -> None:
    """Real OCR on the synthetic documents, inside the image that has Tesseract."""
    image = os.environ.get("VB_BACKEND_IMAGE", "venturebridge-backend:latest")
    if not docker_available() or docker("image", "inspect", image, check=False).returncode != 0:
        return run.skip("backend-real-ocr", f"Docker or the image {image} is not available")
    xml = run.out / "ocr.xml"
    run.step("backend-real-ocr", [exe("docker"), "run", "--rm", "-v", f"{BACKEND}:/code:ro", "-v", f"{run.out}:/out", "-w", "/code",
                                  image, "python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml=/out/ocr.xml",
                                  "tests/intelligence/test_hardening.py", "-k", "ocr_on_synthetic"],
             junit=(xml, "backend"), expect_tests=True)


def installed_chromium() -> dict:
    """Use an already downloaded Chromium when the build this Playwright version asks for is not installed."""
    if os.environ.get("PW_CHROMIUM_PATH"):
        return {}
    try:
        wanted = subprocess.run([exe("node"), "-e", "console.log(require('playwright').chromium.executablePath())"],
                                cwd=ROOT, capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if wanted and Path(wanted).exists():
        return {}
    base = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright")
    found = sorted(base.glob("chromium-*/chrome-win*/chrome.exe"))
    return {"PW_CHROMIUM_PATH": str(found[-1])} if found else {}


def browser_step(run: Run, browsers: list[str]) -> None:
    """Start an isolated copy of the application (current code), seed it through the real flows, drive it, remove it."""
    image = os.environ.get("VB_BACKEND_IMAGE", "venturebridge-backend:latest")
    names = [f"e2e-{b}" for b in browsers]
    if not docker_available():
        return [run.skip(n, "Docker is not running") for n in names] and None
    if docker("image", "inspect", image, check=False).returncode != 0:
        if not run.step("backend-image", [exe("docker"), "build", "-t", image, str(BACKEND)]):
            return [run.skip(n, "the backend image did not build") for n in names] and None
    api_port, web_port = free_port(), free_port()
    api, web = f"http://localhost:{api_port}", f"http://localhost:{web_port}"
    build_env = {"NEXT_PUBLIC_API_URL": api}
    if not run.step("build", [exe("npx"), "next", "build"], env=build_env):
        return [run.skip(n, "the frontend did not build") for n in names] and None
    server_log = (run.out / "frontend-server.log").open("w")
    server = subprocess.Popen([exe("node"), str(ROOT / "node_modules" / "next" / "dist" / "bin" / "next"), "start", "-p", str(web_port)],
                              cwd=ROOT, stdout=server_log, stderr=subprocess.STDOUT, env={**os.environ, **build_env})
    container, volume = f"{PREFIX}-backend", f"{PREFIX}-data"
    network, web_mongo = f"{PREFIX}-net", f"{PREFIX}-web-mongo"
    docker("network", "create", network, check=False)
    try:
        wait_http(web)
        for browser in browsers:
            password = "Vv1!" + secrets.token_urlsafe(16)
            docker("rm", "-f", container, check=False)
            docker("volume", "rm", "-f", volume, check=False)
            docker("rm", "-f", "-v", web_mongo, check=False)  # a fresh database for each browser
            docker("run", "-d", "--name", web_mongo, "--network", network, "mongo:7")
            env = {"ENVIRONMENT": "development", "SECRET_KEY": secrets.token_hex(32), "DATABASE_URL": "sqlite:////app/storage/verify.db",
                   "MONGO_URL": f"mongodb://{web_mongo}:27017", "CORS_ORIGINS": web, "FRONTEND_URL": web, "COOKIE_SECURE": "false",
                   "JOB_RUNNER": "inprocess",
                   # a slow stand-in model (scripts/stub_model.py) so Stop and Retry can be driven; not a quality test
                   "ASSISTANT_PROVIDER": "openai", "OPENAI_API_KEY": "stand-in", "OPENAI_BASE_URL": "http://127.0.0.1:9009/v1",
                   "ASSISTANT_TIMEOUT_SECONDS": "60", "AUTH_RATE_LIMIT_PER_MINUTE": "1000", "TRUST_POLICY_TS2": "preview",
                   "DEMO_ADMIN_PASSWORD": password, "DEMO_BUSINESS_PASSWORD": password, "DEMO_INVESTOR_PASSWORD": password}
            flags = [x for k, v in env.items() for x in ("-e", f"{k}={v}")]
            docker("run", "-d", "--name", container, "-p", f"127.0.0.1:{api_port}:8000", "-v", f"{BACKEND}:/code:ro",
                   "--network", network, "-v", f"{volume}:/app/storage", "-w", "/code", *flags, image)
            wait_http(f"{api}/api/health")
            docker("exec", "-d", container, "python", "-m", "scripts.stub_model")
            if not run.step(f"seed-{browser}", [exe("docker"), "exec", container, "python", "-m", "scripts.seed_demo", "--pipeline"]):
                run.skip(f"e2e-{browser}", "demo data could not be seeded")
                continue
            xml = run.out / f"e2e-{browser}.xml"
            e2e_env = {**installed_chromium(), "FRONTEND_URL": web,
                       # a generated, clearly marked synthetic ID card: real OCR reads it, no real person's document is used
                       "E2E_SAMPLE_DOC": str(BACKEND / "tests" / "fixtures" / "synthetic_docs" / "SYNTHETIC_cnic_clean_png.png"), "API_URL": api, "PLAYWRIGHT_JUNIT_OUTPUT_NAME": str(xml),
                       "E2E_BUSINESS_EMAIL": "demo.agri@example.com", "E2E_BUSINESS_PASSWORD": password,
                       "E2E_INVESTOR_EMAIL": "demo.investor1@example.com", "E2E_INVESTOR_PASSWORD": password,
                       "E2E_ADMIN_EMAIL": "demo.admin@example.com", "E2E_ADMIN_PASSWORD": password}
            run.step(f"e2e-{browser}", [exe("npx"), "playwright", "test", f"--project={browser}", "--reporter=list,junit",
                                        f"--output={run.out / ('traces-' + browser)}"],
                     env=e2e_env, junit=(xml, "e2e"), expect_tests=True)
    except Exception as exc:  # noqa: BLE001 - report, then clean up
        for n in names:
            if not any(s["name"] == n for s in run.suites):
                run.skip(n, f"the isolated stack did not start: {type(exc).__name__}: {exc}"[:300])
    finally:
        with (run.out / "backend-server.log").open("w", encoding="utf-8", errors="replace") as fh:
            got = docker("logs", container, check=False)
            fh.write(got.stdout + got.stderr)
        docker("rm", "-f", container, check=False)
        docker("volume", "rm", "-f", volume, check=False)
        docker("rm", "-f", "-v", web_mongo, check=False)
        docker("network", "rm", network, check=False)
        server.terminate()
        server_log.close()


def field_coverage(run: Run, python: str) -> dict:
    out = subprocess.run([python, "-m", "scripts.field_inventory"], cwd=BACKEND, capture_output=True, text=True)
    if out.returncode != 0:
        run.suites.append({"name": "field-inventory", "status": report.FAIL, "required": True, "why": out.stderr[-500:]})
        return {}
    fields = json.loads(out.stdout)
    totals = {"request": [0, 0], "query": [0, 0], "column": [0, 0]}
    with (DOCS / "FIELD_COVERAGE.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["field_id", "kind", "schema_or_table", "field", "type", "constraints", "required", "used_by",
                    "refused_cases", "accepted_cases", "results", "status"])
        for f in fields:
            mine = {}
            if f["kind"] == "request":
                schema = "FinancialCreateIn" if f["schema"] == "FinancialIn" else f["schema"]
                for file in ("test_field_rules.py", "test_admin_field_rules.py"):
                    mine.update(report.matches(f"backend/tests/fields/{file}::\\[{schema}\\.{f['field']}-", run.results))
                if schema.startswith("Body_"):   # multipart uploads are tested by form field
                    key = next((k for k in ("upload_document", "post_statement", "import_warning_list", "atl_import") if k in schema), schema)
                    mine.update(report.matches(f"backend/tests/fields/test_query_and_upload_fields.py::\\[{key}\\.{f['field']}-",
                                               run.results))
            passed, failed = sum(v == report.PASS for v in mine.values()), sum(v == report.FAIL for v in mine.values())
            if f["kind"] != "request":
                status = "NO DIRECT FIELD TEST"
            elif failed:
                status = "FAILED"
            elif passed >= f["bad_cases"] + f["ok_cases"] and passed:
                status = "VERIFIED"
            else:
                status = "UNVERIFIED"
            totals[f["kind"]][0] += 1
            totals[f["kind"]][1] += status == "VERIFIED"
            w.writerow([f["id"], f["kind"], f["schema"], f["field"], f["type"], f["constraints"], f["required"], f["used_by"],
                        f["bad_cases"], f["ok_cases"], f"{passed} passed, {failed} failed" if mine else "", status])
    return totals


def git(*args: str) -> str:
    return subprocess.run([exe("git"), *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def write_summary(run: Run, rows: list[dict], fields: dict, headline: str, meta: dict) -> None:
    lines = ["# Verification summary", "", f"**{headline}**", "",
             f"Run {meta['time']} on revision `{meta['revision']}`{meta['dirty']}. Command: `{meta['command']}`.", "",
             "## Suites", "", "| Suite | Result | Passed | Failed | Skipped | Seconds |", "|---|---|---:|---:|---:|---:|"]
    for s in run.suites:
        lines.append(f"| {s['name']} | {s['status'] if s['status'] != report.SKIP else 'NOT RUN: ' + s.get('why', '')} | "
                     f"{s.get('passed', '')} | {s.get('failed', '')} | {s.get('skipped', '')} | {s.get('seconds', '')} |")
    lines += ["", "## Requirements", "", report.module_table(rows), ""]
    open_rows = [r for r in rows if r["status"] not in ("VERIFIED", "NOT APPLICABLE") and not r["status"].startswith(("FIXED", "IMPLEMENTED", "VERIFIED"))]
    if open_rows:
        lines += ["## Not verified", "", "| ID | Status | Rule | Why |", "|---|---|---|---|"]
        lines += [f"| {r['id']} | {r['status']} | {r['rule']} | {r.get('note') or r['evidence']} |" for r in open_rows]
    if fields:
        lines += ["", "## Fields", "", "| Kind | Discovered | With passing field tests |", "|---|---:|---:|"]
        lines += [f"| {k} | {v[0]} | {v[1]} |" for k, v in fields.items()]
        lines += ["", "Database columns and URL parameters are inventoried in FIELD_COVERAGE.csv; they are exercised by "
                      "feature tests but have no per-field boundary tests of their own."]
    lines += ["", "## Evidence", "", "- Requirement by requirement: REQUIREMENTS_MATRIX.csv",
              "- Field by field: FIELD_COVERAGE.csv", "- Defects: DEFECT_LOG.md",
              f"- Raw logs and JUnit files (not committed): `{meta['out']}`"]
    (DOCS / "VERIFICATION_SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fast", action="store_true", help="skip PostgreSQL, build and browser checks")
    ap.add_argument("--only", help="run one backend test folder or file pattern and stop (no report rewrite)")
    ap.add_argument("--browsers", default="chromium", help="comma list: chromium,firefox,webkit")
    args = ap.parse_args()
    python = find_python()
    if args.only:
        return subprocess.run([python, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"tests/{args.only}"], cwd=BACKEND).returncode

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / ".verify" / stamp          # fresh directory: no earlier result can be read by mistake
    out.mkdir(parents=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    run = Run(out)
    if run.step("preflight", [python, "-c", "import pytest, alembic, fastapi, sqlalchemy"], cwd=BACKEND) is False:
        print(f"Install the backend dependencies or set VB_PYTHON. See {DOCS / 'VERIFY.md'}")
    if not (ROOT / "node_modules").exists() or not node():
        run.skip("frontend", "Node or node_modules is missing (run npm ci)")
    test_mongo = start_test_mongo()
    if not test_mongo and not os.environ.get("VB_TEST_MONGO_URL"):
        print("Start Docker, or set VB_TEST_MONGO_URL: the backend tests need MongoDB.")
    run.step("collect", [python, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"], cwd=BACKEND)
    pytest_step(run, "backend", python, ["tests"])
    subprocess.run([exe("git"), "checkout", "--", "backend/tests/intelligence/recommendation_perf.json"], cwd=ROOT, capture_output=True)
    n = node()
    if n:
        xml = out / "web.xml"
        run.step("frontend-unit", [*n, "node_modules/vitest/vitest.mjs", "run", "--reporter=default", "--reporter=junit",
                                   f"--outputFile.junit={xml}"], junit=(xml, "web"), expect_tests=True)
        run.step("typecheck", [exe("npx"), "tsc", "--noEmit"])
        run.step("lint", [exe("npx"), "eslint"])
    if args.fast:
        for name in ("backend-mongo", "backend-real-ocr", "backend-postgres", "build", "e2e"):
            run.skip(name, "fast mode")
    else:
        mongo_step(run, python)
        ocr_step(run)
        postgres_step(run, python)
        browser_step(run, [b.strip() for b in args.browsers.split(",") if b.strip()])

    fields = field_coverage(run, python)
    if test_mongo:
        docker("rm", "-f", "-v", test_mongo, check=False)
    rows = report.build_rows(report.load_requirements(DOCS / "requirements.json"), run.results)
    headline, code = report.verdict(rows, run.suites, args.fast)
    report.write_matrix(rows, DOCS / "REQUIREMENTS_MATRIX.csv")
    meta = {"time": stamp, "revision": git("rev-parse", "HEAD"),
            "dirty": " with uncommitted changes" if git("status", "--porcelain", "--", "src", "backend", "e2e", "scripts") else "",
            "command": " ".join(["python", "scripts/verify_all.py", *sys.argv[1:]]), "out": str(out.relative_to(ROOT))}
    write_summary(run, rows, fields, headline, meta)
    (out / "run.json").write_text(json.dumps({**meta, "headline": headline, "suites": run.suites, "results": run.results}, indent=1),
                                  encoding="utf-8")
    print(f"\n{headline}\nSee {DOCS / 'VERIFICATION_SUMMARY.md'}")
    return code


if __name__ == "__main__":
    sys.exit(main())
