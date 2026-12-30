"""Update the Final Technical Report in place from the untouched original.  Usage: python update_report.py
Paragraph (P) and table (T) numbers refer to the original file."""
import collections
import copy
import json
from pathlib import Path

from docx.oxml.ns import qn

import dx
import evidence as ev

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]
d = dx.Doc(str(OUT / "01_Original_Backup" / "VentureBridge_Final_Technical_Report.docx"))
P, T = d.set, d.T
schema = json.loads((HERE / "schema.json").read_text(encoding="utf-8"))
routes = json.loads((HERE / "api.json").read_text(encoding="utf-8"))
perf = ev.load_json("docs/fyp-submission/06_Testing_Evidence/api_performance.json")
run = json.loads((ev.RUN / "run.json").read_text(encoding="utf-8"))
W = 5943600


def text_of(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()


def set_row(table, key, values):
    """Rewrite the cells after the first one in the row whose first cell starts with `key`."""
    for tr in T[table].findall(qn("w:tr")):
        tcs = tr.findall(qn("w:tc"))
        if text_of(tcs[0]).startswith(key):
            for tc, v in zip(tcs[1:], values):
                if v is not None:
                    d.cell_text(tc, v)
            return
    raise KeyError((table, key))


def counts(name):
    s = next(x for x in run["suites"] if x["name"] == name)
    c = s.get("counts") or s
    return c.get("passed") or 0, c.get("failed") or 0, c.get("skipped") or 0


# ---------------------------------------------------------------- front matter and early chapters
P(15, "The system is implemented as a Next.js 16 / React 19 frontend and a modular FastAPI backend, with PostgreSQL 15 as the system of record, MongoDB 7 for uploaded files (GridFS) and logs, Tesseract 5.5 for OCR and scikit-learn 1.9 for machine learning. It is packaged with Docker Compose and checked by a continuous integration pipeline.")
b, bp, fu = counts("backend"), counts("backend-postgres"), counts("frontend-unit")
e = [counts(f"e2e-{x}") for x in ("chromium", "firefox", "webkit")]
P(16, f"The verification run of 29-30 December 2026 gave {b[0]} backend tests passed on SQLite and {bp[0]} on PostgreSQL with none failed, {fu[0]} of {fu[0]} frontend unit tests passed, and {sum(x[0] for x in e)} browser tests passed with {sum(x[1] for x in e)} failed across Chromium, Firefox and WebKit; the one failure passed when repeated. Two performance targets are not met: at 100 concurrent requests the database connection pool is exhausted, and a reply written by the local language model takes 60 to 80 seconds. The funding model is trained entirely on synthetic data. It reaches an F1-score of 0.812, slightly below the 0.817 obtained by always predicting \"funded\", so it demonstrates the pipeline and is not evidence of real predictive accuracy. Document verification was evaluated only on computer-generated documents. No pilot study, user study or production deployment has taken place.")
P(46, "Upload verification documents: registration certificate, tax certificate and owner CNIC are the three scored documents; bank, income-tax, address and activity documents can also be added.")
P(89, "The SRS defines 60 functional requirements across the twelve modules, and seven more were added during implementation (account security, saved businesses, document category check, taxpayer list lookup, certificate code reading, introduction requests and the review queue). The updated SRS lists all 67 with their status.")
P(116, "Language model through an OpenAI-compatible HTTP call; the same adapter also supports the Anthropic Messages API, selected by environment variables. Only a local llama.cpp server was used in this project. Questions that are record lookups are answered without the model.")
P(123, "Only the funding-success classifier V1 is used to show a probability; an experimental second model trained on US SEC data and research components (V3) are described in the updated SRS. Tesseract and the Qwen language model are pretrained third-party models used as they are. Trust Score, tier, health score and anomaly detection are explicit formulas, not learned models.")
P(128, "Docker Compose runs six core services (nginx, frontend, backend, worker, postgres, mongo). A second compose file adds two free local stand-ins for external services (the llama.cpp model server and the Mailpit mail catcher). Only nginx publishes public ports; the database and application containers are reachable only on the internal network. Named volumes keep database and MongoDB data, including uploaded files, across container rebuilds.")
set_row(5, "backend", [None, "API, WebSocket, migrations on start"])
new = copy.deepcopy(T[5].findall(qn("w:tr"))[3])
for tc, v in zip(new.findall(qn("w:tc")), ["worker", "same image as backend", "OCR, verification, report, ranking and maintenance jobs"]):
    d.cell_text(tc, v)
T[5].findall(qn("w:tr"))[3].addnext(new)
set_row(5, "mongo", [None, "Uploaded files (GridFS), events, logs, audit mirror"])
set_row(6, "MongoDB 7", [None, "Stores uploaded files and expiring logs in one service", "GridFS for documents; event and log records; uploads are refused if it is down"])
set_row(6, "llama.cpp", [None, None, None])
for tr in T[6].findall(qn("w:tr")):
    tc = tr.findall(qn("w:tc"))[0]
    if text_of(tc).startswith("llama.cpp"):
        d.cell_text(tc, "llama.cpp + Qwen2.5-1.5B-Instruct (Q4_K_M)")
P(287 + 0, "Self-declared profiles can be wrong or false.")
P(293, "Three scored documents (business registration, tax certificate, owner CNIC) and four optional categories (bank account, income tax return, address proof, business activity). PDF, PNG or JPEG, at most 10 MB; the first three pages of a PDF are read.")
P(301, "Upload is validated, hashed with SHA-256, encrypted and stored in MongoDB GridFS; a job is queued and the request returns 202.")
P(497, "Implemented. The rating-count defect found earlier (approving a written review could lower a tier) has been fixed and is covered by a test.")
P(653, "llama.cpp server with Qwen2.5-1.5B-Instruct, quantised Q4_K_M; httpx. The model was not trained or fine-tuned by this project.")
P(669, "assistant/{api,provider,privacy,direct}.py. Record lookups and fixed refusals are answered from stored records; model replies are streamed a sentence at a time after a figure check; hourly limits and a configurable timeout apply, with friendly error messages.")
P(815, "Keeping the tier consistent with ratings after moderation.")
P(493, "A defect found on 27 December (LT-37) made approving a written review able to lower a tier, because the ranking module counted approved written reviews while analytics counted star ratings. It has been fixed: ranking now uses the stored rating count, and a test covers it.")
P(685, "Speed on an 8 GB laptop. A reply written by the local model takes 60 to 80 seconds; record lookups answer within 3 seconds.")
P(687, "A small local model (1.5 billion parameters) can give weak answers; redaction and injection filters are pattern-based and can be bypassed by rewording.")
P(870, "Notifications are stored in-app messages with per-type opt-out. Background jobs are rows in PostgreSQL claimed with a conditional update, with 3 attempts, backoff from 10 s and time limits of 300 s (verification) and 120 s (report). Development runs the runner inside the API process; the Compose stack runs a separate worker service. Engagement covers saved businesses, recommendation feedback and comparison PDFs.")

# ---------------------------------------------------------------- database tables
body = d.d.element.body
start, stop = d.P[910], d.P[1034]
block = []
el = start.getnext()
while el is not stop:
    block.append(el)
    el = el.getnext()
caption = next(x for x in block if x.tag == qn("w:p") and text_of(x).startswith("Table"))
template = next(x for x in block if x.tag == qn("w:tbl"))
for x in block:
    if x is not caption:
        body.remove(x)


def retitle(cap, title):
    """Change a caption's text but keep its numbering field."""
    ts = [t for t in cap.iter(qn("w:t")) if t.text]
    last = next(t for t in reversed(ts) if "." in t.text or len(t.text) > 6)
    last.text = (last.text.split(".")[0] + ". " if last.text.lstrip().startswith(".") else "") + title
    if not last.text.startswith(".") and ts[-1] is last and last.text == title:
        last.text = ". " + title


def caption_title(cap, title):
    """Replace everything after the number: the runs that follow the field's end."""
    runs = cap.findall(qn("w:r"))
    end = max((i for i, r in enumerate(runs) if any(c.get(qn("w:fldCharType")) == "end" for c in r.findall(qn("w:fldChar")))), default=None)
    if end is None:
        d.put_text(cap, title)
        return
    texts = [t for r in runs[end + 1:] for t in r.findall(qn("w:t"))]
    texts[0].text = ". " + title
    texts[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    for t in texts[1:]:
        t.text = ""


caption_title(caption, "Relational tables of the delivered database")
intro = d.after(start, 909 - 0 if d.P[909].tag == qn("w:p") else 897, "")
d.put_text(intro, f"The {len(schema)} tables below are taken from the SQLAlchemy models. Columns marked PK are primary keys and FK foreign keys. Uploaded file contents are not in these tables; they are stored in MongoDB GridFS.")
rows = [[name, ", ".join(c[0] + (f" ({c[2]})" if c[2] else "") for c in cols)] for name, cols in sorted(schema.items())]
intro.addnext(caption)
d.new_table(caption, template, ["Table", "Columns"], rows, [1.7, 4.8])

# ---------------------------------------------------------------- API reference
P(1077, f"The application generates its own OpenAPI description. The table below was produced from it: {len(routes)} HTTP operations. In addition there is one WebSocket endpoint, /ws/chat/{{conversation_id}}. Access is enforced by role on the server.")
api_caption, api_template = d.P[1078], T[58]
el, stop = api_caption.getnext(), d.P[1114]
while el is not stop:
    nxt = el.getnext()
    body.remove(el)
    el = nxt
caption_title(api_caption, "API endpoints")
d.new_table(api_caption, api_template, ["Method and path", "Purpose", "Area"],
            [[f"{m} {p}", n, t] for m, p, n, t in routes], [3.3, 2.4, 0.8])

# ---------------------------------------------------------------- security
d.remove(1123)
P(1125, "Repeat the OWASP ZAP scan with an authenticated session; the earlier scan did not sign in.")
set_row(75, "Uploads", ["size limit, magic-byte and MIME check, AES-GCM encrypted files in MongoDB GridFS"])
set_row(75, "Sensitive data", ["CNIC encrypted in the database and masked on screen; excluded from the assistant context and from logs"])

# ---------------------------------------------------------------- Chapter 13
T[76].findall(qn("w:tr"))
d.rows(76, [
    ["Backend unit and integration", "pytest, SQLite", f"{b[0]} passed, {b[2]} skipped, 0 failed", "29-30 December"],
    ["Backend on PostgreSQL", "pytest, PostgreSQL 15", f"{bp[0]} passed, {bp[2]} skipped, 0 failed", "29-30 December"],
    ["Live MongoDB and real OCR", "pytest", "2 of 2 passed", "29-30 December"],
    ["Frontend unit and component", "Vitest", f"{fu[0]} of {fu[0]} passed", "29-30 December"],
    ["Static checks and build", "TypeScript, ESLint, Next.js", "no type errors; build passed; lint passed after one script fix, 6 warnings", "30 December"],
    ["Browser tests: Chromium", "Playwright", f"{e[0][0]} passed, {e[0][1]} failed, {e[0][2]} skipped; repeat of the failure 5 of 5", "30 December"],
    ["Browser tests: Firefox", "Playwright", f"{e[1][0]} passed, {e[1][2]} skipped", "30 December"],
    ["Browser tests: WebKit", "Playwright", f"{e[2][0]} passed, {e[2][2]} skipped", "30 December"],
    ["API load measurement", "Python script, isolated Docker stack", "errors at 100 concurrent requests", "30 December"],
    ["OCR field evaluation and model training", "ml/ocr_evaluation.py, ml/train.py", "41/48 fields; F1 0.812", "earlier; not repeated"],
])
P(1131, "Skipped tests are screenshot, benchmark or environment-specific cases. Line coverage was not measured in this run. No OWASP ZAP scan or backup drill was repeated.")
areas = collections.OrderedDict()
for suite, name, state in ev.CASES:
    if suite == "backend":
        parts = name.split("::")[0].split(".")
        area = parts[1] if len(parts) > 2 else "repository checks"
        areas.setdefault(area, [set(), 0, 0])
        areas[area][0].add(parts[-1])
        areas[area][1] += 1
        areas[area][2] += state == "skipped"
labels = {"core": "Core features", "data": "Data layer and file storage", "fields": "Field boundary tests", "intelligence": "Verification, analytics, ranking, assistant",
          "jobs": "Background jobs", "messaging": "Messaging and end-to-end chat", "scope": "Scope behaviour", "security": "Security", "repository checks": "Repository checks"}
rows = [[labels.get(k, k), "tests/" + k if k != "repository checks" else "tests", f"{n} ({s} skipped)" if s else str(n)] for k, (_, n, s) in areas.items()]
rows.append(["Total", "", str(sum(v[1] for v in areas.values()))])
d.rows(77, rows)
web = collections.Counter(name.split("::")[0] for suite, name, _ in ev.CASES if suite == "web")
d.new_table(T[78].getprevious(), T[78], ["File", "Tests"], [[k, str(v)] for k, v in web.items()], [5.0, 1.5])
body.remove(T[78])
P(1137, "These scenario cases were executed on 27 December 2026 against an earlier revision of the running stack with fictional accounts, before the redesign and the later features. They are kept as a record of that run and were not repeated. The two failures, LT-37 and LT-47, led to the defects in Table 81.")
d.rows(80, [
    ["D-1", "Tier rating count used approved written reviews", "approving a review could lower a tier", "Fixed; covered by a test"],
    ["D-2", "Local model slow to reply", "model-written replies take 60 to 80 s", "Open; record lookups now answer within 3 s"],
    ["D-3", "No job worker service in Docker Compose", "uploads not processed in production mode", "Fixed; worker service added"],
    ["D-4", "Expected ROI uses investor portfolio entries", "value rests on self-declared entries", "Open; agree the definition"],
    ["D-6", "Database connection pool exhausted at 100 concurrent requests", "HTTP 500 after 30 s", "Open; size the pool"],
    ["D-7", "Discovery feed scroll position not restored in one Chromium run", "position lost after going back", "Intermittent; passed 5 of 5 repeats"],
])
P(1143, "Defects fixed earlier in the project include: a missing storage package excluded by an ignore rule, altered documents receiving the Verified badge, two-to-three-minute verification times, HTTP 500 on concurrent recommendations, incorrect extraction of registration and tax numbers, several interface and routing errors, accessibility contrast failures and deployment script faults. A later audit fixed eleven more (docs/testing/DEFECT_LOG.md).")

# ---------------------------------------------------------------- Chapter 14
d.rows(81, [
    ["Authentication and access", "authentication, role, CSRF, token and authorisation tests passed"],
    ["OCR", "100% of fields on clean, noisy and PDF synthetic pages; 42% on low resolution (earlier evaluation)"],
    ["Category check", "OCR rules caught 9 of 17 wrong slots and accepted none; the vision model could not run usefully"],
    ["Trust Score", "formula, threshold and hold rule confirmed by tests"],
    ["Matching", "scores equal the published formula; relevance not measured"],
    ["Tiering", "boundary tests passed; rating defect fixed"],
    ["Prediction", "F1 0.812 against baseline 0.817, AUC 0.741, synthetic data"],
    ["Messaging", "ciphertext stored, recipient decrypts, plaintext refused"],
    ["Assistant", "9 of 10 benchmark questions within 3 s; a model-written reply 60 to 80 s"],
])
d.remove(1150)
body.remove(T[82])
P(1153, "Measured on the development laptop (Intel Core i7-7600U, 8 GB RAM, Windows 10, Docker), PostgreSQL, fifty sequential requests each, with another copy of the application running. At 10 and 50 concurrent requests there were no errors; at 100, 83 to 89 of 300 requests failed. These are laboratory figures.")
keys = ["GET /api/health", "GET /api/recommendations", "GET /api/search", "GET /api/businesses/{id}/analytics", "GET /api/verification/status"]
rows = [[k, f"{perf['sequential_50'][k]['median_ms']} ms", f"{perf['sequential_50'][k]['p95_ms']} ms"] for k in keys]
d.new_table(T[83].getprevious(), T[83], ["Request", "Median", "95th percentile"], rows, [3.9, 1.2, 1.4])
body.remove(T[83])
set_row(84, "BO-3", ["OCR, rules, category check, hold for review", "synthetic sets only", "Not established: no real or independent test set"])
set_row(84, "BO-6", [None, "automated override, audit, alert and moderation tests", "Met in testing"])
for key, state, note in [
    ("NFR-P1", "not met for the API at 100 users", "connection pool exhaustion; page loads not measured"),
    ("NFR-P2", "met in a test", "0.5-1.5 s for 1,000 synthetic businesses"),
    ("NFR-P3", "not re-measured", "16-27 s in an earlier run"),
    ("NFR-P4", "met locally", "browser test in three engines"),
    ("NFR-P5", "not met for model replies", "60-80 s; friendly timeout exists"),
    ("NFR-R2", "not met", "no scheduled backup or recent restore drill"),
    ("NFR-S4", "partly", "security tests pass; authenticated scan not run"),
    ("NFR-M1", "not re-measured", "coverage not measured in this run"),
    ("NFR-M2", "met", f"OpenAPI, {len(routes)} operations"),
    ("NFR-SC1", "not met", "errors at 100 concurrent requests"),
]:
    set_row(85, key, [state, note])
set_row(86, "Implemented with a gap", ["ROI definition (D-4); slow model replies (D-2); connection pool (D-6)"])
P(1165, "The verification script of 30 December reports 70 of 78 tracked identifiers as verified (89%); the others are one intermittent browser check, four blocked by missing official access, labelled documents or data, and three awaiting a project decision. All 67 functional requirements are implemented and pass their automated checks.")
d.rows(87, [
    ["SRS 1.0: React.js frontend", "Next.js 16 on React 19"],
    ["SRS 1.0: Algorithm 4 class_weight balanced", "no class weighting, to keep probabilities calibrated"],
    ["SRS 1.0: ROI from verified businesses in the sector", "median of investor portfolio entries"],
    ["SRS 1.0: external LLM API", "adapter supports external APIs; only a local model was used"],
    ["SRS 1.0: documents on an encrypted volume", "encrypted files in MongoDB GridFS"],
    ["SRS 1.0: full-text index for search", "SQL pattern matching"],
    ["README: AI-powered verification", "OCR with string similarity and rules; no AI authenticity check"],
])
set_row(88, "Financial inconsistency", [None, None, "use the stored rating count", "Yes (D-1 fixed)"])

out = OUT / "02_Updated_Documents" / "VentureBridge_Final_Report_Updated.docx"

# ---------------------------------------------------------------- figures (image paragraph = caption - 1)
SHOTS = {169: "Public_Website/public_login", 171: "Public_Website/public_register_role_selection", 214: "Business_Portal/business_profile",
         216: "Business_Portal/business_financials", 260: "Investor_Portal/investor_preferences", 262: "Investor_Portal/investor_portfolio",
         319: "Business_Portal/business_verification_centre", 364: "Business_Portal/business_dashboard", 413: "Investor_Portal/investor_recommendations",
         415: "Investor_Portal/investor_dashboard", 434: "Business_Portal/business_interested_investors", 478: "Investor_Portal/investor_discover",
         574: "Business_Portal/business_analytics", 584: "Business_Portal/business_fundability_report", 631: "Investor_Portal/investor_comparison",
         633: "Admin_Portal/admin_analytics", 672: "Business_Portal/business_assistant", 758: "Investor_Portal/investor_conversation",
         802: "Business_Portal/business_reviews", 845: "Admin_Portal/admin_dashboard", 847: "Admin_Portal/admin_verification_queue",
         849: "Admin_Portal/admin_fraud_alerts", 851: "Admin_Portal/admin_audit_history", 883: "Investor_Portal/investor_business_view",
         893: "Business_Portal/business_notifications", 1061: "Public_Website/public_landing", 1063: "Public_Website/public_discovery_explore",
         1065: "Public_Website/public_how_it_works"}
DIAGRAMS = {102: "architecture", 106: "dfd", 121: "ai_components", 125: "storage", 299: "activity_verification",
            881 - 1: "seq_recommendation", 899: "erd", 901: "erd_supporting"}
for table, folder, ext in ((SHOTS, OUT / "04_Screenshots", ".png"), (DIAGRAMS, OUT / "05_Diagrams" / "images", ".png")):
    for n, rel in table.items():
        if "graphicData" not in d.P[n].xml:
            raise SystemExit(f"P{n} holds no picture")
        d.picture(d.P[n], str(folder / (rel + ext)), max_height_emu=int(5.6 * 914400))
d.save(str(out))
print("saved", out, out.stat().st_size)
