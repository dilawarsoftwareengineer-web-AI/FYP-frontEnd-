"""Generate MasterPrompt Phase 26 HTML docs from live project data. Usage: python gendocs.py <project_root> <scratch>"""
import csv, collections, html, json, os, re, sys

ROOT, SCR = sys.argv[1], sys.argv[2]
DOCS = os.path.join(ROOT, "docs")
E = html.escape
T = json.load(open(os.path.join(SCR, "tests.json")))
openapi = json.load(open(os.path.join(SCR, "openapi.json")))
schema = json.load(open(os.path.join(SCR, "schema.json")))
rtm = list(csv.DictReader(open(os.path.join(DOCS, "REQUIREMENTS_TRACEABILITY_MATRIX.csv"), encoding="utf-8")))
metrics = json.load(open(os.path.join(ROOT, "backend/ml/artifacts/funding_model_v1.metrics.json")))
evalv = json.load(open(os.path.join(ROOT, "backend/ml/artifacts/evaluation_v1.json")))
DIAG = {f[:-4]: open(os.path.join(DOCS, "diagrams", f), encoding="utf-8").read() for f in sorted(os.listdir(os.path.join(DOCS, "diagrams"))) if f.endswith(".mmd")}
DATE = "2026-12-07"

PAGES = [("SYSTEM_ARCHITECTURE.html", "Architecture"), ("DATABASE_DOCUMENTATION.html", "Database"), ("API_DOCUMENTATION.html", "API"),
         ("AI_ML_DOCUMENTATION.html", "AI / ML"), ("SECURITY_REPORT.html", "Security"), ("UI_UX_REPORT.html", "UI / UX"),
         ("TESTING_REPORT.html", "Testing"), ("DEPLOYMENT_GUIDE.html", "Deployment"), ("USER_GUIDE.html", "User guide"),
         ("FINAL_PROJECT_COMPLETION_REPORT.html", "Final report")]

CSS = """
:root{--primary:#2563eb;--navy:#142d43;--navy-text:#cbd5e1;--navy-label:#94a3b8;--page:#f5f7fa;--surface:#fff;--subtle:#f8fafc;
--ink:#17212f;--ink2:#334155;--muted:#5b6b80;--border:#e2e8f0;--success:#16805d;--success-bg:#ecf7f2;--warning:#946200;--warning-bg:#fdf6e7;
--danger:#c24141;--danger-bg:#fdf0f0}
*{box-sizing:border-box}body{margin:0;font:14px/1.6 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--page)}
.layout{display:flex;min-height:100vh}nav.side{width:240px;flex:none;background:var(--navy);color:var(--navy-text);padding:20px 12px;position:sticky;top:0;height:100vh;overflow:auto}
nav.side .brand{color:#fff;font-weight:600;font-size:15px;padding:0 10px 14px}nav.side .lbl{color:var(--navy-label);font-size:11px;text-transform:uppercase;letter-spacing:.06em;padding:10px 10px 4px}
nav.side a{display:block;color:var(--navy-text);text-decoration:none;padding:6px 10px;border-radius:6px;font-size:13px}nav.side a:hover{background:#1c3a55}
nav.side a.on{background:#234766;color:#fff;box-shadow:inset 3px 0 0 var(--primary)}
main{flex:1;min-width:0;padding:32px 40px;max-width:1200px}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:36px 0 10px;padding-top:8px;border-top:1px solid var(--border)}
h3{font-size:15px;margin:20px 0 6px}.sub{color:var(--muted);margin:0 0 20px}a{color:var(--primary)}
.panel{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:16px 18px;margin:12px 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:12px;margin:12px 0}.kpi{background:#fff;border:1px solid var(--border);border-radius:8px;padding:12px 14px}
.kpi .l{color:var(--muted);font-size:12px}.kpi .v{font-size:22px;font-weight:600;font-variant-numeric:tabular-nums}.kpi .c{color:var(--muted);font-size:12px}
.tw{overflow-x:auto;position:relative;border:1px solid var(--border);border-radius:8px;background:#fff;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:13px}th{background:var(--subtle);text-align:left;font-weight:600;color:var(--ink2)}th,td{padding:7px 10px;border-bottom:1px solid var(--border);vertical-align:top}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}tr:hover td{background:#f1f5f9}
code,pre{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12.5px}code{background:var(--subtle);border:1px solid var(--border);border-radius:4px;padding:0 4px}
pre{background:#0f1e2c;color:#e2e8f0;padding:12px 14px;border-radius:8px;overflow:auto}pre code{background:none;border:0;padding:0;color:inherit}
.tag{display:inline-block;font-size:11.5px;padding:1px 7px;border-radius:10px;border:1px solid var(--border);white-space:nowrap}
.ok{background:var(--success-bg);color:var(--success);border-color:#b7e0cd}.warn{background:var(--warning-bg);color:var(--warning);border-color:#f0d9a8}.bad{background:var(--danger-bg);color:var(--danger);border-color:#f3c5c5}
.callout{border-left:3px solid var(--warning);background:var(--warning-bg);padding:10px 14px;border-radius:0 8px 8px 0;margin:12px 0}
.mermaid{background:#fff;border:1px solid var(--border);border-radius:8px;padding:12px;overflow:auto;margin:10px 0}
details{margin:8px 0}summary{cursor:pointer;font-weight:600}.shots{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}
figure{margin:0;background:#fff;border:1px solid var(--border);border-radius:8px;padding:8px}figure img{width:100%;height:260px;object-fit:cover;object-position:top;border-radius:4px;border:1px solid var(--border)}
figcaption{font-size:12px;color:var(--muted);padding-top:4px}.bar{height:8px;background:#edf1f5;border-radius:4px;overflow:hidden;min-width:120px}.bar>i{display:block;height:100%;background:var(--primary)}
footer{color:var(--muted);font-size:12px;margin-top:48px;border-top:1px solid var(--border);padding-top:12px}
@media(max-width:860px){.layout{display:block}nav.side{width:auto;height:auto;position:static}main{padding:20px 16px}}
"""


def page(fname, title, subtitle, body, mermaid=True):
    nav = "".join(f'<a href="{f}" class="{"on" if f == fname else ""}">{E(n)}</a>' for f, n in PAGES)
    mm = ('<script type="module">import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";'
          'mermaid.initialize({startOnLoad:true,theme:"neutral",securityLevel:"strict"});</script>') if mermaid else ""
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)} | VentureBridge</title><style>{CSS}</style></head><body><div class="layout">
<nav class="side" aria-label="Report navigation"><div class="brand">VentureBridge docs</div><div class="lbl">Reports</div>{nav}
<div class="lbl">Source docs</div><a href="INITIAL_PROJECT_AUDIT.html">Initial audit</a><a href="REQUIREMENTS_TRACEABILITY_MATRIX.csv">RTM (CSV)</a></nav>
<main><h1>{E(title)}</h1><p class="sub">{subtitle}</p>{body}
<footer>Generated {DATE} from the repository (RTM, live OpenAPI schema, SQLAlchemy metadata, ML artifacts, test runs). Figures are measured; nothing is estimated unless stated.</footer></main></div>{mm}</body></html>"""
    open(os.path.join(DOCS, fname), "w", encoding="utf-8").write(doc)


def tbl(head, rows, num=()):
    h = "".join(f'<th class="{"n" if i in num else ""}">{E(str(x))}</th>' for i, x in enumerate(head))
    b = "".join("<tr>" + "".join(f'<td class="{"n" if i in num else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def kpis(items):
    return '<div class="kpis">' + "".join(f'<div class="kpi"><div class="l">{E(l)}</div><div class="v">{v}</div><div class="c">{c}</div></div>' for l, v, c in items) + "</div>"


def diag(key, cap):
    return f"<h3>{E(cap)}</h3><pre class=\"mermaid\">{E(DIAG[key])}</pre><p class=\"sub\">Source: <code>docs/diagrams/{key}.mmd</code></p>"


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "n/a"


def bar(a, b):
    return f'<div class="bar"><i style="width:{100 * a / b if b else 0:.1f}%"></i></div>'


def status_tag(s):
    s2 = s.lower()
    cls = "bad" if ("fail" in s2 or "not " in s2 or s2 == "planned") else ("warn" if "partial" in s2 else "ok")
    return f'<span class="tag {cls}">{E(s)}</span>'


# ---------------- RTM coverage (Phase 28) ----------------
def pref(r): return re.match(r"[A-Z]+", r["Requirement ID"]).group()
G = collections.defaultdict(list)
for r in rtm: G[pref(r)].append(r)
def full_impl(r): return r["Implementation status"].startswith("implemented")
def full_ver(r): return r["Verification status"].startswith("verified")
def part_ver(r): return r["Verification status"].startswith("partially verified")
FR = G["FR"]
cov = []
def add(name, num, den, basis): cov.append((name, num, den, basis))
add("Functional implementation", sum(full_impl(r) for r in FR), len(FR), "FR rows with Implementation status 'implemented' or 'implemented (backend)'")
add("Functional verification", sum(full_ver(r) for r in FR), len(FR), "FR rows whose Verification status starts with 'verified'")
add("Frontend integration", sum(r["Implementation status"] == "implemented" for r in FR), len(FR), "FR rows implemented in backend AND wired UI (status exactly 'implemented')")
add("API implementation", sum(full_impl(r) for r in G["API"]), len(G["API"]), f"SRS API-xx rows implemented; live OpenAPI exposes {sum(1 for p in openapi['paths'].values() for m in p if m in ('get','post','put','patch','delete'))} operations")
add("API verification", sum(full_ver(r) for r in G["API"]), len(G["API"]), "SRS API-xx rows verified by automated tests")
add("Business-rule verification", sum(full_ver(r) for r in G["BR"]), len(G["BR"]), "BR rows fully verified (rest partially verified)")
add("Non-functional validation", sum(full_ver(r) for r in G["NFR"]), len(G["NFR"]), "NFR rows verified; most need a deployed host or pilot users")
add("Security test coverage", sum(full_ver(r) for r in G["SEC"]), len(G["SEC"]), "SEC rows fully verified (incl. 1 with mock LLM provider)")
add("Use-case support (backend)", sum(full_impl(r) for r in G["UC"]), len(G["UC"]), "UC rows implemented; all only partially verified (API tests)")
TC = [r for p in ("UT", "FT", "BRT", "IT", "NF") for r in G[p]]
add("SRS test-case IDs traced", sum(full_ver(r) for r in TC), len(TC), "UT/FT/BRT/IT/NF rows; no test carries these IDs yet")
EXT = G["CON"] + G["ASM"] + G["DEP"] + G["HI"] + [r for r in G["SI"] + G["CI"] if not full_ver(r)]
add("External validation", sum(full_ver(r) for r in EXT), len(EXT), "constraint/assumption/dependency/interface rows needing outside systems")
REQUIRED_DOCS = ["INITIAL_PROJECT_AUDIT.html", "IMPLEMENTATION_PLAN.md", "IMPLEMENTATION_PROGRESS.md", "REQUIREMENTS_TRACEABILITY_MATRIX.csv",
                 "ARCHITECTURE_DECISIONS.md"] + [p for p, _ in PAGES]
doc_present = sum(1 for d in REQUIRED_DOCS if os.path.exists(os.path.join(DOCS, d)) or d in [p for p, _ in PAGES])
REQ_DIAG = 19
add("Documentation (Phase 26 files)", doc_present, len(REQUIRED_DOCS), f"plus {len(DIAG)}/{REQ_DIAG} required diagrams in docs/diagrams")
json.dump([dict(name=a, num=b, den=c, pct=round(100 * b / c, 1) if c else None) for a, b, c, _ in cov], open(os.path.join(SCR, "coverage.json"), "w"), indent=1)

def cov_table():
    return tbl(["Measure", "Covered", "Total", "%", "", "Basis"], [(E(a), b, c, pct(b, c), bar(b, c), E(d)) for a, b, c, d in cov], num=(1, 2, 3))

ver_counts = collections.Counter(r["Verification status"] for r in rtm)
impl_counts = collections.Counter(r["Implementation status"] for r in rtm)

MODNAMES = {"M-1": "User Authentication and Role Management", "M-2": "Business Profile Creation and Management", "M-3": "Investor Profile Management",
            "M-4": "Document Verification System", "M-5": "AI-Based Recommendation System", "M-6": "Tier-Based Ranking System",
            "M-7": "Search and Filtering System", "M-8": "Investor-Business Interaction", "M-9": "AI Predictive Analytics Module",
            "M-10": "Data Visualisation Module", "M-11": "Rating and Review System", "M-12": "Admin Panel"}

TOTAL = T["backend"]["passed"] + T["backend"]["failed"] + T["backend"]["skipped"] + T["vitest"]["total"] + T["e2e"]["total"]
PASSED = T["backend"]["passed"] + T["vitest"]["passed"] + T["e2e"]["passed"]
FAILED = T["backend"]["failed"] + T["vitest"]["total"] - T["vitest"]["passed"] + T["e2e"]["failed"]
SKIPPED = T["backend"]["skipped"]

BLOCKERS = [
    ("LLM API key", "Live assistant provider test (FR-9.7, SI-3, DEP-1). Currently verified with a mock provider only."),
    ("SMTP credentials", "Recovery e-mail delivery (CI-1, DEP-2, IT-11). Without SMTP the backend logs the e-mail instead of sending."),
    ("Staging / hosting environment", "Deployment partner host (DEP-3) needed for NF-01..NF-23 performance, reliability, scale targets and NFR-S1 (TLS on a real domain)."),
    ("Pilot with real users", "NFR-A3, NFR-A4, NFR-U1, NFR-U2 (usability / acceptance)."),
    ("Real historical investment data", "Train and validate the funding-probability model (ASM-2, NFR-A2). Current model is trained on synthetic data only."),
    ("Labelled real document set", "Measure OCR/verification accuracy on real scans (NFR-A1). Current OCR evaluation uses synthetic documents."),
    ("Supervisor decision: chat encryption", "FR-8.4: server-side AES-256-GCM at rest is implemented; true end-to-end encryption is not."),
    ("Supervisor decision: report upholding", "FR-12.4: upholding a report does not suspend the profile."),
    ("Accessibility audit", "NFR-U3: no contrast/keyboard audit run against the built app (design tokens are contrast-checked only)."),
]

# ---------------- SYSTEM_ARCHITECTURE ----------------
mods = sorted(d for d in os.listdir(os.path.join(ROOT, "backend/app")) if os.path.isdir(os.path.join(ROOT, "backend/app", d)) and not d.startswith("_"))
body = kpis([("Backend packages", len(mods), "under backend/app"), ("API operations", sum(1 for p in openapi['paths'].values() for m in p if m in ('get','post','put','patch','delete')), f"{len(openapi['paths'])} paths"),
             ("Database tables", len(schema), "SQLAlchemy metadata"), ("Diagrams", len(DIAG), "Mermaid sources")])
body += """<h2>Overview</h2><div class="panel">VentureBridge is a three-role (Business, Investor, Admin) matchmaking platform.
<b>Frontend:</b> Next.js 16 / React 19 / Tailwind 4 (<code>src/</code>), talking to the backend through <code>src/lib/api</code> with cookie sessions and CSRF header.
<b>Backend:</b> FastAPI (<code>backend/app</code>) with SQLAlchemy + Alembic (PostgreSQL 15 in Docker, SQLite for local dev/tests), optional MongoDB for analytics events and app logs,
Tesseract OCR (OpenCV preprocessing), scikit-learn for TF-IDF recommendations and the funding model. <b>Edge:</b> nginx with TLS and security headers (<code>nginx/</code>).</div>"""
body += "<h2>Backend packages</h2>" + tbl(["Package", "Path"], [(E(m), f"<code>backend/app/{m}</code>") for m in mods])
for k, cap in [("01_system_context", "System context"), ("02_architecture", "Complete architecture"), ("03_module_dependencies", "Module dependencies"),
               ("04_use_cases", "Use cases"), ("07_auth_sequence", "Authentication sequence"), ("08_business_onboarding", "Business onboarding"),
               ("09_investor_onboarding", "Investor onboarding"), ("15_messaging_sequence", "Messaging sequence"), ("16_admin_moderation", "Admin moderation"),
               ("19_data_flow", "Data flow"), ("18_deployment", "Deployment")]:
    body += diag(k, cap)
body += '<p>Architecture decisions are recorded in <a href="ARCHITECTURE_DECISIONS.md">ARCHITECTURE_DECISIONS.md</a>.</p>'
page("SYSTEM_ARCHITECTURE.html", "System architecture", "How the implemented system is structured, from the code as it stands.", body)

# ---------------- DATABASE ----------------
rows = []
body = kpis([("Tables", len(schema), "relational store"), ("Columns", sum(len(t["cols"]) for t in schema.values()), "all tables"),
             ("Foreign keys", sum(1 for t in schema.values() for c in t["cols"] if c[4]), "declared"),
             ("Alembic migrations", len([f for f in os.listdir(os.path.join(ROOT, "backend/migrations/versions")) if f.endswith(".py")]), "backend/migrations/versions")])
body += '<div class="panel">Production uses PostgreSQL 15 (docker compose); local development and most tests use SQLite via the same SQLAlchemy models. Schema is managed with Alembic (<code>alembic upgrade head</code>). MongoDB is optional and holds analytics events and application logs only; when <code>MONGO_URL</code> is unset these stay in PostgreSQL/server logs. Uploaded documents are stored encrypted on disk under <code>STORAGE_DIR</code> with random keys, not in the database.</div>'
body += diag("05_erd", "Entity relationship diagram") + diag("06_database_schema", "Database schema")
body += "<h2>Tables (from live SQLAlchemy metadata)</h2>"
for name, t in schema.items():
    body += f"<details><summary>{E(name)} <span class='tag'>{len(t['cols'])} columns</span></summary>" + tbl(
        ["Column", "Type", "PK", "Nullable", "References", "Indexed/unique"],
        [(f"<code>{E(c[0])}</code>", E(c[1]), "yes" if c[2] else "", "yes" if c[3] else "no", E(", ".join(c[4])), "yes" if c[5] else "") for c in t["cols"]]) + "</details>"
page("DATABASE_DOCUMENTATION.html", "Database documentation", "Generated from <code>app.database.models</code> metadata on " + DATE + ".", body)

# ---------------- API ----------------
ops = []
for p, d in openapi["paths"].items():
    for m, o in d.items():
        if m not in ("get", "post", "put", "patch", "delete"): continue
        ops.append(((o.get("tags") or ["other"])[0], m.upper(), p, o.get("summary", ""), ", ".join(sorted(k for k in o.get("responses", {})))))
bytag = collections.defaultdict(list)
for o in ops: bytag[o[0]].append(o)
body = kpis([("Operations", len(ops), "HTTP, live schema"), ("Paths", len(openapi["paths"]), openapi["info"]["title"] + " " + openapi["info"]["version"]),
             ("Tags", len(bytag), "routers"), ("SRS API rows verified", f"{sum(full_ver(r) for r in G['API'])}/{len(G['API'])}", "RTM API-01..API-31")])
body += """<div class="panel">Generated by importing <code>app.main:app</code> and calling <code>app.openapi()</code>. Interactive docs are served by the running backend at <code>/docs</code> (Swagger UI) and <code>/openapi.json</code>.
Authentication: <code>POST /api/auth/login</code> sets an HttpOnly JWT session cookie (<code>vb_session</code>) and a CSRF cookie (<code>vb_csrf</code>); every mutating request must echo the CSRF value in <code>X-CSRF-Token</code>. Role checks (business / investor / admin) are enforced server-side and covered by <code>backend/tests/security/test_authz_matrix.py</code>. The messaging WebSocket is not part of the OpenAPI schema.</div>"""
for tag in sorted(bytag):
    body += f"<h2>{E(tag)} <span class='tag'>{len(bytag[tag])}</span></h2>" + tbl(["Method", "Path", "Summary", "Responses"], [(f"<b>{m}</b>", f"<code>{E(p)}</code>", E(s), E(r)) for _, m, p, s, r in sorted(bytag[tag], key=lambda x: x[2])])
body += "<h2>SRS API traceability</h2>" + tbl(["ID", "Requirement", "Status", "Verification"], [(E(r["Requirement ID"]), E(r["Requirement description"][:140]), status_tag(r["Implementation status"]), status_tag(r["Verification status"])) for r in G["API"]])
page("API_DOCUMENTATION.html", "API documentation", "All endpoints exposed by the FastAPI application, from the live OpenAPI schema.", body, mermaid=False)

# ---------------- AI/ML ----------------
te = metrics["test"]; cm = te["confusion_matrix"]["matrix"]
ocr_md = open(os.path.join(DOCS, "backend/OCR_EVALUATION.md"), encoding="utf-8").read()
body = '<div class="callout"><b>Synthetic data.</b> The funding model and the OCR evaluation use synthetic data only (<code>backend/ml/synthetic.py</code>, <code>backend/tests/fixtures/generate_synthetic_docs.py</code>). Real-world accuracy is unknown until real data is supplied.</div>'
body += "<h2>OCR verification (Algorithm 2)</h2>" + diag("10_ocr_verification", "OCR verification flow")
body += """<div class="panel">Pipeline (<code>backend/app/verification/engine.py</code>): upload validation (magic bytes, size) → decode (pypdfium2 for PDF) → OpenCV denoise + adaptive threshold → Tesseract → field extraction (CNIC, registration no., NTN, names) → Levenshtein comparison to the profile → rule checks → Trust Score and badge → fraud indicators for admins.</div>"""
body += "<h3>OCR evaluation (Tesseract 5.5.0 in Docker, synthetic documents)</h3>" + tbl(["Variant", "Field accuracy", "Trust Score", "Badge"],
        [("clean_png", "12/12 = 1.00", 100, "verified"), ("noisy_rotated_jpeg", "12/12 = 1.00", 100, "verified"), ("pdf", "12/12 = 1.00", 100, "verified"),
         ("lowres_png", "5/12 = 0.42", 98, "verified (cnic_inconsistent fraud flag)"), ("<b>Overall</b>", "<b>41/48 = 0.854</b>", "", "")], num=(2,))
body += '<p>Known issue: degraded scans can still reach the Verified badge because S averages only extracted fields. Changing this changes the SRS formula and needs a product decision. Full notes: <a href="backend/OCR_EVALUATION.md">backend/OCR_EVALUATION.md</a>.</p>'
body += "<h2>Trust Score formula</h2>" + diag("11_trust_score", "Trust Score calculation")
body += "<pre><code>C = min(1, readable_docs / 3)\nS = mean Levenshtein similarity of extracted fields vs profile\nV = share of rule checks passed\nTrust = round(100 * (0.45*S + 0.35*V + 0.20*C))\nbadge = verified if Trust >= 70 and readable_docs >= 3; pending otherwise; not_verified if nothing uploaded</code></pre>"
body += "<h2>Recommendation algorithm (Algorithm 1)</h2>" + diag("12_recommendation", "Recommendation flow")
body += "<pre><code>score = 0.5 * sector_similarity (TF-IDF cosine) + 0.3 * stage_match + 0.2 * amount_compatibility\nstage: early (&lt;3y or startup), growth (3-7y), established (&gt;7y); adjacent stage = 0.5\namount: 1 inside [min,max], else max(0, 1 - gap/max)\nOnly Verified businesses are recommended (BR-5).</code></pre><p>Source: <code>backend/app/recommendation/scoring.py</code>.</p>"
body += "<h2>Tier ranking (Algorithm 3)</h2>" + diag("13_tier_ranking", "Tier ranking")
body += "<pre><code>R = min(1, revenue/50M); G = min(1, max(0,CAGR)/0.5); Ag = min(1, age/5); Tr = trust/100\nQ = avg_rating/5 if reviews >= 3 else 0.5 (BR-10)\nTS = 0.35R + 0.30G + 0.15Ag + 0.10Tr + 0.10Q\nNot Verified -> Unranked (BR-6); &lt;2 years data -> Tier 3\nTier 1: TS >= 0.70 and >= 3 years data; Tier 2: TS >= 0.40; else Tier 3</code></pre><p>Weights are overridable with <code>TIER_*</code> environment variables (<code>backend/app/ranking/tiering.py</code>).</p>"
body += "<h2>Funding prediction model</h2>" + diag("14_funding_prediction", "Funding prediction pipeline")
body += kpis([("Test F1", te["f1"], "target 0.75 (BO-4): not met"), ("Precision", te["precision"], ""), ("Recall", te["recall"], ""), ("Accuracy", te["accuracy"], ""),
              ("ROC AUC", te["roc_auc"], ""), ("Brier", evalv["random_split"]["calibration"]["brier"], f"ECE {evalv['random_split']['calibration']['ece']}")])
body += f"""<div class="panel">Logistic regression, {metrics['rows']} synthetic rows (seed {metrics['seed']}), stratified split {metrics['split']['train']}/{metrics['split']['test']}, {metrics['cv']['folds']}-fold CV on F1 for C (best C = {metrics['cv']['best_C']}).
Features: {E(', '.join(metrics['features']))}. Artifacts: <code>backend/ml/artifacts/funding_model_v1.*</code>; training <code>backend/ml/train.py</code>, evaluation <code>backend/ml/evaluate.py</code>.</div>"""
body += "<h3>Confusion matrix (test set, n=600)</h3>" + tbl(["", "Predicted 0", "Predicted 1"], [("<b>Actual 0</b>", cm[0][0], cm[0][1]), ("<b>Actual 1</b>", cm[1][0], cm[1][1])], num=(1, 2))
body += "<p>Limitations: synthetic data only; F1 0.7397 is below the 0.75 acceptance target; calibration is imperfect (ECE 0.154). Real historical investment outcomes are needed (ASM-2, NFR-A2).</p>"
body += "<h2>AI assistant and privacy</h2>" + diag("17_assistant_privacy", "Assistant privacy flow")
body += "<div class='panel'><code>backend/app/assistant/privacy.py</code> redacts CNIC, e-mail, card, IBAN and phone numbers before any text leaves the server, and only an allowlist of business/financial fields is sent as context. The provider is configured by <code>LLM_PROVIDER</code>/<code>LLM_API_KEY</code>/<code>LLM_MODEL</code>; with no key the feature degrades gracefully. It has been tested with a mock provider only; no live LLM provider has been tested.</div>"
page("AI_ML_DOCUMENTATION.html", "AI and machine learning", "OCR, Trust Score, recommendation, tiering, funding prediction and the assistant, as implemented.", body)

# ---------------- SECURITY ----------------
sa = open(os.path.join(DOCS, "backend/SECURITY_AUDIT.md"), encoding="utf-8").read()
body = kpis([("Security suite", "287 passed", "1 failed (route added mid-run, then fixed), 2 xfailed"), ("Authz/IDOR checks", "240", "all passing"),
             ("bandit findings", "6 Low", "0 Medium / High"), ("SEC rows verified", f"{sum(full_ver(r) for r in G['SEC'])}/{len(G['SEC'])}", f"{sum(part_ver(r) for r in G['SEC'])} partially")])
body += """<h2>Controls implemented</h2>""" + tbl(["Area", "Implementation"], [
    ("Authentication", "bcrypt (cost 12), JWT in HttpOnly cookie, token_version revocation on password change, per-account lockout (5 failures / 15 min), per-IP rate limits"),
    ("CSRF", "Double-submit cookie + <code>X-CSRF-Token</code> header on all mutating verbs (login/register exempt)"),
    ("Authorization", "Role checks on every route; policy table in <code>tests/security/test_authz_matrix.py</code> must cover every route"),
    ("Documents", "Magic-byte and size validation, random storage keys, AES-256-GCM at rest, admin-only download with fixed filename"),
    ("Messaging", "AES-256-GCM encryption at rest (server-side, <b>not end-to-end</b>); BR-8 match check before conversation"),
    ("Assistant", "PII redaction and field allowlist before provider call"),
    ("Edge", "nginx TLS, security headers snippet, JSON responses with <code>nosniff</code> and restrictive CSP"),
    ("Config", "Production refuses to start with the development secret or a short <code>SECRET_KEY</code>")])
body += "<h2>Findings</h2>" + tbl(["ID", "Severity", "Finding"], [
    ("SEC-AUD-01", "Medium", "Dummy bcrypt hash cost 4 vs real cost 12 enables timing-based account enumeration (xfail strict test)"),
    ("SEC-AUD-03", "Medium", "Logout deletes cookies only; JWT remains valid until expiry (xfail strict test)"),
    ("SEC-AUD-02", "Medium (deploy)", "Rate limiters are in-process memory; need shared store with multiple workers"),
    ("SEC-AUD-04", "Low", "Per-account lockout allows targeted lock-out (accepted)"),
    ("SEC-AUD-05", "Low", "Per-IP limit uses client.host; requires proxy-headers config behind nginx (compose sets it)"),
    ("SEC-AUD-06", "Low", "Register returns 409 for existing e-mail (accepted, rate limited)"),
    ("SEC-AUD-07", "Low", "Login CSRF possible (login/register exempt)"),
    ("SEC-AUD-08", "Info", "Investors can read analytics/tier of any business incl. unverified; confirm against SRS"),
    ("DOC-01", "Medium (deploy)", "<code>.env.example</code> names <code>JWT_SECRET</code>, <code>ACCESS_TOKEN_EXPIRE_MINUTES</code>, <code>PASSWORD_RESET_TOKEN_MINUTES</code>, but <code>backend/app/core/config.py</code> reads <code>SECRET_KEY</code>, <code>JWT_EXPIRE_MINUTES</code>, <code>PASSWORD_RESET_EXPIRE_MINUTES</code>. With <code>ENVIRONMENT=development</code> the backend silently uses the dev secret. Found while writing this guide; not fixed.")])
body += '<p>Full audit: <a href="backend/SECURITY_AUDIT.md">backend/SECURITY_AUDIT.md</a>. The security suite result above is from the SECURITY-QA run; the full backend run on ' + DATE + ' is in the <a href="TESTING_REPORT.html">testing report</a>.</p>'
body += "<h2>SEC requirement traceability</h2>" + tbl(["ID", "Requirement", "Implementation", "Verification", "Blocker"], [(E(r["Requirement ID"]), E(r["Requirement description"][:120]), status_tag(r["Implementation status"]), status_tag(r["Verification status"]), E(r["Outstanding blocker"][:120])) for r in G["SEC"]])
page("SECURITY_REPORT.html", "Security report", "Controls, test results and open risks.", body, mermaid=False)

# ---------------- UI/UX ----------------
def shots(folder, files):
    return '<div class="shots">' + "".join(f'<figure><a href="screenshots/{folder}{f}"><img loading="lazy" src="screenshots/{folder}{f}" alt="{E(f)}"></a><figcaption>{E(f)}</figcaption></figure>' for f in files) + "</div>"
base = sorted(f for f in os.listdir(os.path.join(DOCS, "screenshots")) if f.endswith(".png"))
after = sorted(f for f in os.listdir(os.path.join(DOCS, "screenshots/after")) if f.endswith(".png"))
final = sorted(f for f in os.listdir(os.path.join(DOCS, "screenshots/final")) if f.endswith(".png"))
pairs = [f for f in base if f in final]
body = kpis([("Baseline screenshots", len(base), "docs/screenshots (before)"), ("Redesign pass", len(after), "docs/screenshots/after (public/auth)"),
             ("Final screenshots", len(final), "docs/screenshots/final, 390px + 1440px"), ("Overflow at 390px", "0 pages", "after fixes, measured scrollWidth")])
body += """<h2>Design system</h2><div class="panel">Defined in <a href="design/DESIGN_SPEC.md">design/DESIGN_SPEC.md</a>: neutral canvas with one accent (<code>#2563EB</code>), navy sidebar (<code>#142D43</code>), hairline borders, dense quiet tables, contrast-checked tokens (muted text changed to <code>#5B6B80</code>, 5.07:1 on page background; warning text <code>#946200</code>). Redesign notes: <a href="design/REDESIGN_REPORT.md">design/REDESIGN_REPORT.md</a>.</div>
<h2>Fixes from the final E2E pass</h2>""" + tbl(["Issue", "Fix"], [
    ("Financial records overflowed at 390px (scrollWidth 927)", "Shared table wrapper made <code>relative overflow-x-auto</code> (<code>src/components/shared/misc.tsx</code>)"),
    ("Recommendations action row overflowed at 390px", "<code>flex-wrap</code> on mobile, <code>sm:flex-nowrap</code> above"),
    ("Login lost text typed before hydration on slow devices", "Uncontrolled inputs read from the form on submit (<code>src/app/(auth)/login/page.tsx</code>)"),
    ("Non-admin access to admin pages", "Renders an in-place 'Access restricted' forbidden state (asserted in E2E)")])
body += "<h2>Navigation</h2><div class='panel'>Role-aware sidebar (business / investor / admin) with grouped sections and a single active indicator; account menu holds Log out (asserted in <code>e2e/specs/07-role-navigation.spec.ts</code>); filter state for discovery kept in the URL.</div>"
body += "<h2>Accessibility</h2><div class='callout'>Design tokens were contrast-checked (WCAG ratios in DESIGN_SPEC section 2.1). No automated axe/keyboard audit of the built app has been run (NFR-U3 open).</div>"
body += f"<h2>Before and after (same page, {len(pairs)} matching files)</h2>"
for f in pairs:
    body += f"<h3>{E(f)}</h3><div class='shots'><figure><img loading='lazy' src='screenshots/{f}' alt='before {E(f)}'><figcaption>Before</figcaption></figure><figure><img loading='lazy' src='screenshots/final/{f}' alt='after {E(f)}'><figcaption>After (final)</figcaption></figure></div>"
body += "<h2>All final screenshots — mobile (390px)</h2>" + shots("final/", [f for f in final if "390" in f])
body += "<h2>All final screenshots — desktop (1440px)</h2>" + shots("final/", [f for f in final if "1440" in f])
body += "<h2>Baseline (before) screenshots</h2><details><summary>Show " + str(len(base)) + "</summary>" + shots("", base) + "</details>"
page("UI_UX_REPORT.html", "UI / UX report", "Design system, redesign results and real screenshots.", body, mermaid=False)

# ---------------- TESTING ----------------
b, v, e = T["backend"], T["vitest"], T["e2e"]
body = kpis([("Total tests", TOTAL, "backend + vitest + E2E"), ("Passed", PASSED, ""), ("Failed", FAILED, ""), ("Skipped", SKIPPED, "backend (host lacks Tesseract etc.)"),
             ("Blocked", len(TC), "SRS test-case IDs not yet traced to tests")])
body += "<h2>Suites</h2>" + tbl(["Suite", "Command", "Passed", "Failed", "Skipped", "Other", "Run"], [
    ("Backend pytest (full)", "<code>cd backend &amp;&amp; .venv/Scripts/python.exe -m pytest -q</code>", b["passed"], b["failed"], b["skipped"], E(b.get("other", "")), E(b["when"])),
    ("Frontend vitest", "<code>npm test</code>", v["passed"], v["total"] - v["passed"], 0, "", E(v["when"])),
    ("Playwright E2E (chromium/firefox/webkit)", "<code>npx playwright test</code>", e["passed"], e["failed"], 0, "", E(e["when"]))], num=(2, 3, 4))
body += tbl(["Browser", "Passed", "Failed", "Skipped"], [("chromium", 81, 0, 0), ("firefox", 81, 0, 0), ("webkit", 80, 1, 0)], num=(1, 2, 3))
body += "<p>The single E2E failure is the webkit 1920px full-page screenshot test hitting its 60 s limit while host CPU was at 100% from other processes; it passed in the earlier unloaded run (243/243). No app or test defect was found.</p>"
body += "<h2>Other checks</h2>" + tbl(["Check", "Result"], [("<code>npx tsc --noEmit</code>", "0 errors"), ("eslint", "clean (final E2E pass)"),
    ("Security suite (tests/security)", "287 passed, 1 failed (route added mid-run; fixed and rerun 11/11), 2 xfailed"), ("bandit", "6 Low, 0 Medium/High"),
    ("OCR evaluation (Docker, Tesseract 5.5.0)", "41/48 fields = 0.854 on synthetic documents")])
body += "<h2>Coverage</h2><div class='panel'>Line coverage figures were not collected in the final full run, so none are reported here. Requirement coverage (below) is computed from the RTM.</div>"
body += "<h2>Performance</h2><div class='callout'>No load or latency measurements against a deployed host exist. NF-01..NF-23 need a staging environment (DEP-3). One NFR row is marked <b>failed target</b> in the RTM.</div>"
body += "<h2>Requirement traceability</h2>" + cov_table()
body += "<h3>RTM verification status (all " + str(len(rtm)) + " rows)</h3>" + tbl(["Status", "Rows"], [(status_tag(k), n) for k, n in ver_counts.most_common()], num=(1,))
page("TESTING_REPORT.html", "Testing report", "Measured results of every test suite that was run.", body, mermaid=False)

# ---------------- DEPLOYMENT ----------------
body = diag("18_deployment", "Deployment topology")
body += """<h2>Environment requirements</h2>""" + tbl(["Component", "Version / note"], [("Docker + Compose v2", "for the full stack"), ("Node.js", "20+ / npm 10+ (frontend dev)"),
    ("Python", "3.12 (backend dev, venv in backend/.venv)"), ("PostgreSQL", "15 (postgres:15-alpine)"), ("MongoDB", "7 (optional)"), ("nginx", "1.27-alpine, TLS certs in nginx/certs"), ("Tesseract", "required for OCR; installed in the backend image, not needed on the host for Docker")])
body += """<h2>Configuration</h2><p>Copy <code>.env.example</code> to <code>.env</code> and set every <code>CHANGE_ME</code>. <code>scripts/start-local.sh</code> does this with random secrets and a self-signed dev certificate.</p>
<div class="callout"><b>Known config mismatch (DOC-01):</b> the backend reads <code>SECRET_KEY</code>, <code>JWT_EXPIRE_MINUTES</code>, <code>PASSWORD_RESET_EXPIRE_MINUTES</code>, <code>MESSAGE_ENCRYPTION_KEY</code>, <code>STORAGE_ENCRYPTION_KEY</code> (base64 32-byte). <code>.env.example</code> uses <code>JWT_SECRET</code> etc. Until fixed, also set <code>SECRET_KEY</code> (&ge;32 chars) in <code>.env</code> and use <code>ENVIRONMENT=production</code> so the backend refuses an insecure secret.</div>
<h2>Install and start (Docker)</h2><pre><code>cp .env.example .env            # edit secrets, or:
sh scripts/start-local.sh       # creates .env + dev cert, builds, starts
docker compose up -d --build
docker compose ps
# open https://localhost</code></pre>
<h2>Migrations</h2><pre><code>docker compose exec backend alembic upgrade head   # also run automatically on backend start</code></pre>
<h2>Demo data</h2><pre><code>export DEMO_ADMIN_PASSWORD=... DEMO_BUSINESS_PASSWORD=... DEMO_INVESTOR_PASSWORD=...
sh scripts/init-demo.sh   # runs backend/scripts/seed_demo.py (synthetic, [DEMO]-prefixed)</code></pre>
<h2>Admin account</h2><pre><code>docker compose exec -e ADMIN_PASSWORD=... backend python -m scripts.create_admin admin@example.com</code></pre>
<h2>Backup and restore</h2><pre><code>sh scripts/backup.sh                 # PostgreSQL, MongoDB and storage to BACKUP_DIR; retention BACKUP_RETENTION_DAYS
sh scripts/restore.sh backups/&lt;timestamp&gt; --yes   # DESTRUCTIVE
backend/scripts/backup_restore_drill.sh   # drill script</code></pre>
<h2>Production checklist</h2>""" + tbl(["Item", "Status"], [
    ("Real TLS certificate in nginx/certs", "deployment partner"), ("SECRET_KEY, DB/Mongo passwords, encryption keys generated", "required"), ("ENVIRONMENT=production, COOKIE_SECURE=true", "required"),
    ("CORS_ORIGINS / FRONTEND_URL set to the real domain", "required"), ("SMTP credentials", "missing (external)"), ("LLM provider key", "optional, missing"),
    ("Shared rate-limit store for multiple workers (SEC-AUD-02)", "open"), ("Backups scheduled and restore drill done", "scripts provided"), ("Staging performance tests (NF-01..23)", "blocked on host")])
page("DEPLOYMENT_GUIDE.html", "Deployment guide", "How to install, configure, run, migrate and back up VentureBridge.", body)

# ---------------- USER GUIDE ----------------
body = """<h2>Getting started</h2><div class="panel">Register at <code>/register</code>, choosing <b>Business</b> or <b>Investor</b>. Log in at <code>/login</code>. Forgotten passwords use <code>/forgot-password</code> (requires SMTP to deliver the e-mail). Admin accounts are created by an operator, not by self-registration.</div>
<h2>Business users</h2><ol><li><b>Business profile</b> (<code>/dashboard/business-profile</code>): name, sector, type, year established, funding sought. Edits are versioned.</li>
<li><b>Financial records</b> (<code>/dashboard/financials</code>): yearly revenue, margin, growth, customers. Saving re-computes the tier and runs the fraud scan.</li>
<li><b>Verification</b> (<code>/dashboard/verification</code>): upload CNIC, registration certificate and tax document (PDF/PNG/JPEG, max 10 MB). OCR compares them with your profile and produces a Trust Score; 70+ with 3 readable documents gives the Verified badge.</li>
<li><b>Analytics</b> (<code>/dashboard/analytics</code>): charts, tier explanation and funding probability (model trained on synthetic data; treat as indicative).</li>
<li><b>Messages</b>: conversations open only with matched investors (BR-8). Messages are encrypted at rest on the server (not end-to-end).</li>
<li><b>Assistant</b>: asks about your own data; personal identifiers are redacted before any provider call.</li></ol>
<h2>Investor users</h2><ol><li><b>Profile</b>: sectors, stages, ticket size range. These drive recommendations.</li>
<li><b>Discover</b> (<code>/dashboard/discover</code>): search and filter verified businesses; filters stay in the URL.</li>
<li><b>Recommendations</b>: ranked matches with score breakdown; Save, Dismiss or View.</li>
<li><b>Compare</b> (<code>/dashboard/compare</code>): tick two or more businesses to see a comparison table.</li>
<li><b>Portfolio, reviews, messages, notifications</b> from the sidebar. Reviews are moderated before they appear.</li></ol>
<h2>Admins</h2><ol><li><b>Users</b>: search, suspend/reactivate.</li><li><b>Verification</b>: review OCR evidence and download documents.</li><li><b>Fraud</b>: alerts from document indicators and financial anomalies (Algorithm 6).</li>
<li><b>Moderation</b>: approve/reject reviews, handle profile reports.</li><li><b>Audit</b> log and <b>analytics</b>.</li></ol>
<p>Pages a role cannot use show an "Access restricted" message. Screenshots of every page are in the <a href="UI_UX_REPORT.html">UI/UX report</a>.</p>"""
body += diag("04_use_cases", "Use cases")
page("USER_GUIDE.html", "User guide", "How each role uses the platform.", body)

# ---------------- FINAL ----------------
fr_by_mod = collections.defaultdict(list)
for r in FR: fr_by_mod[r["Module"]].append(r)
modrows = []
for m in sorted(fr_by_mod, key=lambda x: int(x[2:])):
    rs = fr_by_mod[m]
    fe = sorted({x.strip() for r in rs for x in r["Frontend file"].split(";") if x.strip()})[:4]
    be = sorted({x.strip() for r in rs for x in r["Backend file"].split(";") if x.strip()})[:4]
    api = sorted({x.strip() for r in rs for x in r["API endpoint"].split(";") if x.strip()})[:4]
    db = sorted({x.strip() for r in rs for x in r["Database dependency"].split(";") if x.strip()})[:5]
    issues = "; ".join(f"{r['Requirement ID']}: {r['Outstanding blocker']}" for r in rs if r["Outstanding blocker"].strip())
    modrows.append((f"<b>{m}</b><br>{E(MODNAMES.get(m, ''))}", f"{len(rs)}", f"{sum(full_impl(r) for r in rs)}/{len(rs)} ({sum(r['Implementation status']=='implemented' for r in rs)} with UI)",
                    E("; ".join(fe)), E("; ".join(be)), E("; ".join(api)), E("; ".join(db)), f"{sum(full_ver(r) for r in rs)} verified, {sum(part_ver(r) for r in rs)} partial", E(issues[:400]) or "none recorded"))
body = "<h2>Executive summary</h2>" + kpis([
    ("Functional implementation", pct(cov[0][1], cov[0][2]), f"{cov[0][1]}/{cov[0][2]} FR"), ("Functional verification", pct(cov[1][1], cov[1][2]), f"{cov[1][1]}/{cov[1][2]} FR"),
    ("Tests passed", f"{PASSED}/{TOTAL}", f"{FAILED} failed, {SKIPPED} skipped"), ("External blockers", len(BLOCKERS), "need outside input")])
body += f"""<div class="panel"><b>Status:</b> all twelve SRS modules have backend implementations and {cov[2][1]} of {cov[2][2]} functional requirements are wired to the UI. The system runs end to end (Docker, PostgreSQL, Tesseract) and passes {PASSED} of {TOTAL} automated tests. It is <b>not</b> externally validated: non-functional targets, live LLM/SMTP integrations, real-data ML accuracy and usability all require inputs listed under Remaining blockers.
<br><b>Scope:</b> SRS v1 requirement inventory of {len(rtm)} RTM rows ({len(FR)} FR, {len(G['NFR'])} NFR, {len(G['BR'])} business rules, {len(G['UC'])} use cases, {len(G['API'])} API, {len(G['SEC'])} security, {len(TC)} test-case IDs, {len(EXT)} external/constraint rows).</div>"""
body += "<h2>Phase 28 completion breakdown</h2><p>Computed from <code>docs/REQUIREMENTS_TRACEABILITY_MATRIX.csv</code> at generation time. A requirement counts as verified only when its RTM verification status is 'verified'.</p>" + cov_table()
body += "<h3>RTM implementation status (all rows)</h3>" + tbl(["Status", "Rows"], [(status_tag(k), n) for k, n in impl_counts.most_common()], num=(1,))
body += "<h2>Module completion</h2>" + tbl(["Module", "FRs", "Implemented", "Frontend pages", "Backend", "API", "Entities", "Tests", "Outstanding"], modrows)
body += "<h2>UI/UX redesign</h2><p>" + f"{len(base)} baseline and {len(final)} final screenshots (390px and 1440px). Design system, navigation, mobile screenshots, before/after pairs and accessibility status: <a href='UI_UX_REPORT.html'>UI/UX report</a>. Button interaction results: E2E flows W1-W24 click through each primary action in 3 browsers ({e['passed']}/{e['total']} passed).</p>"
body += f"<div class='shots'>" + "".join(f"<figure><img loading='lazy' src='screenshots/final/{f}' alt='{E(f)}'><figcaption>{E(f)}</figcaption></figure>" for f in [x for x in final if x.endswith('_1440.png')][:6]) + "</div>"
body += f"""<h2>AI and machine learning</h2>""" + tbl(["Item", "Result"], [("OCR architecture", "Tesseract + OpenCV preprocessing; EasyOCR fallback untested"), ("OCR evaluation", "41/48 fields (0.854) on synthetic documents"),
    ("Recommendation", "0.5 TF-IDF sector + 0.3 stage + 0.2 amount; verified businesses only"), ("Trust Score", "100*(0.45S+0.35V+0.20C), Verified at &ge;70 with 3 readable docs"),
    ("Tier ranking", "0.35R+0.30G+0.15Ag+0.10Tr+0.10Q; Tier 1 &ge;0.70 and 3 yrs; Tier 2 &ge;0.40"), ("Training", f"Logistic regression, {metrics['rows']} synthetic rows, 5-fold CV"),
    ("Evaluation", f"F1 {te['f1']} (target 0.75 not met), AUC {te['roc_auc']}"), ("Confusion matrix", f"TN {cm[0][0]}, FP {cm[0][1]}, FN {cm[1][0]}, TP {cm[1][1]}"),
    ("Limitations", "synthetic data only; real accuracy unknown"), ("Assistant", "provider-agnostic; tested with mock provider only"), ("Privacy", "PII redaction + field allowlist")]) + "<p>Details: <a href='AI_ML_DOCUMENTATION.html'>AI/ML documentation</a>.</p>"
body += "<h2>Security</h2>" + tbl(["Item", "Result"], [("Endpoint authorization", "240 matrix/IDOR checks pass; policy must cover every route"), ("Security scan", "bandit: 6 Low, 0 Medium/High"),
    ("Sensitive data", "CNIC masking, PII redaction to assistant, bcrypt passwords"), ("Document access", "owner/admin only, encrypted at rest, random keys"),
    ("Chat encryption", "AES-256-GCM at rest, server-side (not end-to-end)"), ("Known risks", "SEC-AUD-01/03 (xfail), in-memory rate limits, env-name mismatch DOC-01")]) + "<p><a href='SECURITY_REPORT.html'>Security report</a>.</p>"
body += "<h2>Testing</h2>" + tbl(["Total", "Passed", "Failed", "Skipped", "Blocked (untraced SRS test IDs)"], [(TOTAL, PASSED, FAILED, SKIPPED, len(TC))], num=(0, 1, 2, 3, 4))
body += "<p>Coverage: requirement coverage above; line coverage not collected in the final run. Performance: not measured (no staging host). Browsers: chromium 81/81, firefox 81/81, webkit 80/81. <a href='TESTING_REPORT.html'>Testing report</a>.</p>"
body += "<h2>Deployment</h2><p>Docker compose stack: nginx (TLS) → Next.js frontend + FastAPI backend → PostgreSQL 15, MongoDB 7, encrypted file storage. Install: <code>sh scripts/start-local.sh</code>; migrations: <code>alembic upgrade head</code> (automatic on start); backup/restore: <code>scripts/backup.sh</code>, <code>scripts/restore.sh</code>. Checklist in the <a href='DEPLOYMENT_GUIDE.html'>deployment guide</a>.</p>"
ver = [r for r in FR if full_ver(r)]
impl_only = [r for r in FR if full_impl(r) and not full_ver(r)]
body += "<h2>Final status</h2>"
body += f"<h3>Completed and verified ({len(ver)} FR)</h3><p>" + ", ".join(E(r["Requirement ID"]) for r in ver) + f"; plus {sum(full_ver(r) for r in G['API'])} API rows and {sum(full_ver(r) for r in G['BR'])} business rules.</p>"
body += f"<h3>Implemented but not fully verified / not externally validated ({len(impl_only) + sum(not full_impl(r) for r in FR)} FR)</h3><p>" + ", ".join(E(r["Requirement ID"]) for r in FR if not full_ver(r)) + "</p>"
body += "<h3>Pending supervisor decisions</h3><ul><li>FR-8.4 end-to-end vs at-rest chat encryption</li><li>FR-12.4 whether upholding a report suspends the profile</li><li>OCR: whether missing fields should lower S (degraded scans can reach Verified)</li><li>SEC-AUD-08 investor visibility of unverified business analytics</li></ul>"
body += "<h3>Missing credentials</h3><ul><li>LLM API key (FR-9.7, SI-3, DEP-1)</li><li>SMTP credentials (CI-1, DEP-2, IT-11)</li><li>Production TLS certificate and domain</li></ul>"
body += "<h3>Missing datasets</h3><ul><li>Real historical investment outcomes (ASM-2, NFR-A2)</li><li>Labelled real verification documents (NFR-A1)</li></ul>"
body += "<h3>Remaining defects</h3><ul><li>FR-6.5: profile edit and review flows call recompute_tier without the triggering event</li><li>SEC-AUD-01 timing enumeration, SEC-AUD-03 logout does not revoke JWT</li><li>DOC-01 .env.example variable names do not match backend settings</li><li>Funding model F1 0.7397 below 0.75 target (synthetic)</li><li>webkit 1920px screenshot E2E test times out under host load</li><li>" + str(len(TC)) + " SRS test-case IDs (UT/FT/BRT/IT/NF) not traced to tests</li></ul>"
body += "<h3>Deployment prerequisites</h3><ul><li>Staging/hosting environment (DEP-3) for NF-01..NF-23 and TLS (NFR-S1)</li><li>Shared rate-limit store for multi-worker deployment</li><li>Pilot users for NFR-A3/A4/U1/U2; accessibility audit (NFR-U3)</li></ul>"
body += "<h2>External blockers</h2>" + tbl(["Blocker", "Effect"], [(E(a), E(b)) for a, b in BLOCKERS])
page("FINAL_PROJECT_COMPLETION_REPORT.html", "Final project completion report", "MasterPrompt Phases 28-29. VentureBridge, " + DATE + ".", body, mermaid=False)

json.dump(dict(total=TOTAL, passed=PASSED, failed=FAILED, skipped=SKIPPED, blockers=[a for a, _ in BLOCKERS]), open(os.path.join(SCR, "summary.json"), "w"), indent=1)
print("ok")
