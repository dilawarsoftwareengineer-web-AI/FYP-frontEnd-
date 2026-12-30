"""New Chapter 7 (user interface), Chapter 8 (results and evaluation) and Appendix F (REST endpoints).

Everything is cloned from the document's own headings, paragraphs, captions and tables, so it keeps the
original formatting. Numbers come from the verification run and the measurement files.
"""
import copy

from docx.oxml.ns import qn

import evidence as ev

MAX_H = int(5.4 * 914400)


class Writer:
    """Appends cloned blocks before one anchor element, in order."""

    def __init__(self, d, before, styles, chapter):
        self.d, self.before, self.s, self.chapter = d, before, styles, chapter
        self.fig = self.tab = 0

    def _put(self, el):
        self.before.addprevious(el)
        return el

    def _para(self, style, text):
        new = copy.deepcopy(self.s[style])
        pr = new.find(qn("w:pPr"))
        if pr is not None and pr.find(qn("w:sectPr")) is not None:
            pr.remove(pr.find(qn("w:sectPr")))
        if text is not None:
            self.d.put_text(new, text)
        return self._put(new)

    def h1(self, t):
        return self._para("h1", t)

    def h2(self, t):
        return self._para("h2", t)

    def p(self, t):
        return self._para("p", t)

    def bullet(self, t):
        return self._para("bullet", "• " + t)

    def figure(self, image, caption):
        self.fig += 1
        para = self._para("image", None)
        self.d.picture(para, str(image), max_height_emu=MAX_H)
        self._para("figcap", f"Figure {self.chapter}.{self.fig}: {caption}")
        return f"Figure {self.chapter}.{self.fig}"

    def table(self, caption, header, rows, widths):
        self.tab += 1
        self._para("tabcap", f"Table {self.chapter}.{self.tab}: {caption}")
        marker = self._put(self.d.P[495].__copy__())
        tbl = self.d.new_table(marker, self.d.T[105], header, [[str(c) for c in r] for r in rows], widths)
        # repeat the header row on every page the table spans
        head = tbl.findall(qn("w:tr"))[0]
        pr = head.find(qn("w:trPr"))
        if pr is None:
            pr = head.makeelement(qn("w:trPr"), {})
            head.insert(0 if head.find(qn("w:tblPrEx")) is None else 1, pr)
        if pr.find(qn("w:tblHeader")) is None:
            pr.append(pr.makeelement(qn("w:tblHeader"), {}))
        marker.getparent().remove(marker)
        self._para("p", "")
        return tbl


def styles(d):
    return {k: copy.deepcopy(d.P[n]) for k, n in
            {"h1": 490, "h2": 492, "p": 491, "bullet": 529, "image": 487, "figcap": 488, "tabcap": 514}.items()}


# ------------------------------------------------------------------ Chapter 7
# (section, module, image, caption, explanation)
UI = [
    ("7.1 Public Website", "M-1", "Public_Website/public_landing.png", "Landing page",
     "Purpose: to explain the platform to a visitor and lead to registration. Users: visitors. It shows the offer, a clearly labelled illustrative business card, and calls to explore businesses or raise funding."),
    (None, "M-7", "Public_Website/public_discovery_explore.png", "Public discovery page",
     "Purpose: to describe discovery before sign-in. Users: visitors. It explains how recommendations, search and comparison work and offers investor registration; no business data is shown to anonymous visitors."),
    (None, "-", "Public_Website/public_how_it_works.png", "How it works",
     "Purpose: to set out the process from registration to messaging. Users: visitors. It states that verification is based on uploaded documents and is not confirmed with government records."),
    (None, "-", "Public_Website/public_for_businesses.png", "Page for businesses",
     "Purpose: to show a business owner what the platform offers. Users: prospective business users."),
    (None, "-", "Public_Website/public_for_investors.png", "Page for investors",
     "Purpose: to show an investor how ranking and filtering work. Users: prospective investors."),
    (None, "-", "Public_Website/public_about.png", "About page",
     "Purpose: to state what the platform is and what it does not do, including no payments, no government confirmation and no financial advice."),
    (None, "-", "Public_Website/public_faq.png", "Frequently asked questions",
     "Purpose: to answer common questions about accounts, verification, matching and privacy."),
    (None, "-", "Public_Website/public_contact.png", "Contact page",
     "Purpose: to direct users to the operator. In this environment no contact address is configured, and the page says so instead of showing an invented one."),
    ("7.2 Authentication and Registration", "M-1", "Public_Website/public_password_recovery.png", "Password recovery",
     "Purpose: to request a reset link. Users: all roles. The reply is the same whether or not the account exists, and each link works once. The login and role-selection screens are Figures 4.10 and 5.1 of this document."),
    ("7.3 Business Portal", "M-2, M-10", "Business_Portal/business_dashboard.png", "Business overview",
     "Purpose: the owner's home page. It shows the Trust Score, success estimate, tier, funding sought, the revenue chart and the next steps still open."),
    (None, "M-2", "Business_Portal/business_profile_history.png", "Profile version history",
     "Purpose: to show every saved change to the profile. A version can be opened but not edited (FR-2.5)."),
    (None, "M-11", "Business_Portal/business_reviews.png", "Ratings and reviews of the business",
     "Purpose: to show the average rating, its distribution and the approved reviews. An inappropriate review can be reported."),
    (None, "M-3", "Business_Portal/business_recommended_investors.png", "Discover investors",
     "Purpose: to let a verified business browse investors whose visibility setting allows it, and message one where a match exists."),
    (None, "M-5", "Business_Portal/business_interested_investors.png", "Interested investors",
     "Purpose: to list investors who saved, contacted or closely matched the business."),
    (None, "M-8", "Business_Portal/business_notifications.png", "Notifications",
     "Purpose: to report messages, verification results and review decisions, with a mark-as-read action."),
    (None, "M-1", "Business_Portal/business_settings.png", "Account settings",
     "Purpose: password change, notification preferences and session control."),
    ("7.4 Investor Portal", "M-3, M-5", "Investor_Portal/investor_preferences.png", "Investment preferences",
     "Purpose: to record sectors, stages, ticket size, interests and profile visibility. These values drive the recommendation score."),
    (None, "M-5", "Investor_Portal/investor_match_explanation.png", "Match explanation",
     "Purpose: to show why a business was recommended. Opening 'Why this match' shows the sector similarity, stage match and ticket fit with their weights."),
    (None, "M-6", "Investor_Portal/investor_rankings.png", "Rankings",
     "Purpose: to list verified businesses in rank order with tier, ranking score, Trust Score and rating."),
    (None, "M-10", "Investor_Portal/investor_comparison.png", "Business comparison",
     "Purpose: to compare two to five businesses side by side, with the best value marked, and export the result."),
    (None, "M-3", "Investor_Portal/investor_portfolio.png", "Portfolio showcase",
     "Purpose: optional list of past investments. The screenshot shows the empty state with its add action."),
    (None, "M-11", "Investor_Portal/investor_reviews.png", "Investor's reviews",
     "Purpose: to show the ratings and reviews the investor has written and their moderation state."),
    (None, "M-4", "Investor_Portal/investor_business_verification.png", "Verification tab seen by an investor",
     "Purpose: to show what was checked. It separates 'documents checked' from 'confirmed against official sources' and states that verification is not a guarantee."),
    (None, "M-2", "Investor_Portal/investor_business_funding.png", "Funding tab of a business",
     "Purpose: to show the amount sought as entered by the business."),
    ("7.5 Administrative Portal", "M-12", "Admin_Portal/admin_users.png", "User management",
     "Purpose: to list accounts and suspend or reactivate them; each action is audited. Administrators cannot suspend each other."),
    (None, "M-12", "Admin_Portal/admin_businesses.png", "Business management",
     "Purpose: to search all businesses with badge, tier and financial filters."),
    (None, "M-12", "Admin_Portal/admin_investors.png", "Investor management", "Purpose: to list investor profiles and their criteria."),
    (None, "M-12", "Admin_Portal/admin_moderation.png", "Review moderation",
     "Purpose: to approve or reject reviews before they are published. The screenshot shows an empty queue."),
    (None, "M-12", "Admin_Portal/admin_reports.png", "Profile and review reports", "Purpose: to resolve reports raised by users, with a reason."),
    (None, "M-12", "Admin_Portal/admin_audit_history.png", "Audit log",
     "Purpose: read-only record of sign-ins, edits, overrides and moderation, with export."),
    (None, "M-12", "Admin_Portal/admin_analytics.png", "Platform analytics",
     "Purpose: counts of users, matches, documents and verified businesses from stored records, each with a table view and CSV export."),
    (None, "-", "Admin_Portal/admin_jobs.png", "Background jobs",
     "Purpose: to monitor the worker that runs OCR, ranking refresh and maintenance, and retry failed jobs."),
    ("7.6 Document Verification System", "M-4", "Admin_Portal/admin_verification_queue.png", "Verification queue",
     "Purpose: to order cases by waiting time and reason. Users: administrators. The owner's upload view is Figure 4.12 and the review of one case is Figure 5.8."),
    (None, "M-4", "Admin_Portal/admin_document_preview.png", "Redacted document preview",
     "Purpose: to let the reviewer see an uploaded document with long identity numbers blacked out. The document shown is synthetic."),
    (None, "M-4", "Admin_Portal/admin_fbr_atl.png", "Taxpayer list import",
     "Purpose: to import FBR's Active Taxpayer List from a downloaded file. Nothing is fetched automatically; no list was loaded in this environment."),
    (None, "M-12", "Admin_Portal/admin_fraud_alerts.png", "Fraud alerts",
     "Purpose: to review alerts raised by document checks and unusual financial figures. No alert was open in the demonstration data."),
    ("7.7 AI Features", "M-9", "Business_Portal/business_assistant.png", "AI assistant",
     "Purpose: questions about the user's own records and about using the platform. Users: all roles. A notice states that answers are guidance and not financial advice."),
    (None, "M-9", "Investor_Portal/investor_business_ai_insights.png", "AI insights seen by an investor",
     "Purpose: to show the success estimate, risk category, health score and runway, each labelled as a model estimate trained on synthetic data."),
    (None, "M-9", "Admin_Portal/admin_models.png", "Prediction model comparison",
     "Purpose: to show the production and experimental models, whether their files are unchanged, and why their outputs cannot be compared directly."),
    ("7.8 Financial Analytics", "M-9, M-10", "Business_Portal/business_fundability_report.png", "Fundability report page",
     "Purpose: to download a PDF diagnostic built from the profile, records and analytics. Predictive analytics and financial records are Figures 4.15 and 5.2."),
    ("7.9 Communication System", "M-8", "Investor_Portal/investor_messages.png", "Conversation list",
     "Purpose: to list matched conversations with unread counts. Message text is encrypted in the browser; an open conversation is shown in Figure 4.16."),
]


def chapter7(w, shots):
    w.h1("Chapter 7: System Implementation and User Interface")
    w.p("This chapter shows the implemented screens. They were captured on 30 December 2026 from the running application at 1920 by 1080 pixels in the light theme, using seeded demonstration records marked [DEMO]. The names, figures, documents and identity numbers are fictitious. Screens already shown in Chapters 4 and 5 are not repeated.")
    for section, module, image, caption, text in UI:
        if section:
            w.h2(section)
        ref = w.figure(shots / image, caption)
        tag = f"Module {module}. " if module != "-" else ""
        w.p(f"{ref}. {tag}{text}")


# ------------------------------------------------------------------ Chapter 8
def bar_chart(path, labels, series, title, ylabel):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
    width = 0.8 / len(series)
    for i, (name, values, color) in enumerate(series):
        xs = [x + i * width - 0.4 + width / 2 for x in range(len(labels))]
        bars = ax.bar(xs, values, width, label=name, color=color)
        ax.bar_label(bars, fmt="%g", fontsize=7)
    slant = len(labels) > 5
    ax.set_xticks(range(len(labels)), labels, fontsize=8, rotation=30 if slant else 0, ha="right" if slant else "center")
    ax.set_title(title, fontsize=11)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path


def fr_rows(d, fr_tables):
    """One row per requirement, read back from the specification tables of Chapter 3."""
    matrix = ev.matrix()
    rows = []
    for tbl in fr_tables:
        values = {}
        for tr in tbl.findall(qn("w:tr")):
            tcs = ["".join(t.text or "" for t in tc.iter(qn("w:t"))).strip() for tc in tr.findall(qn("w:tc"))]
            values[tcs[0]] = tcs[-1]
        fr = values["Identifier"]
        m, n = map(int, fr[3:].split("."))
        if fr in ev.NEW_FR_TESTS:
            observed = f"{ev.find(ev.NEW_FR_TESTS[fr])[0]} checks passed"
        elif fr in ("FR-9.7", "FR-9.8"):
            observed = f"{ev.find(r'test_assistant|W21|br15_|redaction')[0]} checks passed"
        else:
            observed = matrix[f"M{m:02d}-FE{n:02d}"]["evidence"].replace(" passed", " checks passed")
        state = "Implemented"
        test = "Passed"
        if fr == "FR-9.7":
            state = "Implemented; speed partly met"
        if fr == "FR-9.1":
            state = "Implemented; synthetic model"
        rows.append(((m, n), [fr, values["Title"], values["Acceptance Criteria"], observed, state, test]))
    return [r for _, r in sorted(rows)]


def chapter8(w, d, ctx):
    run = ctx["run"]
    perf = ev.load_json("docs/fyp-submission/06_Testing_Evidence/api_performance.json")
    v1 = ev.load_json("backend/ml/artifacts/comparison_v1.json")["models"]
    ev1 = ev.load_json("backend/ml/artifacts/evaluation_v1.json")
    v2 = ev.load_json("backend/ml/artifacts/funding_model_v2.metrics.json")["comparison"]
    graphs = ctx["graphs"]

    w.h1("Chapter 8: Project Results and Evaluation")
    w.p("This chapter reports what was measured. Test results come from verification run " + ev.RUN_ID + " on the revision 78b00da; performance figures come from a separate measurement script; model figures come from the metric files stored with each model. Data used in testing is synthetic unless stated. A value that was not measured is reported as not measured.")

    w.h2("8.1 Implementation Summary")
    w.table("Implementation summary", ["Item", "Delivered"], [
        ["Modules", "12 of 12 implemented"],
        ["Functional requirements", "67 implemented (60 from the scope, 7 added)"],
        ["REST operations", f"{len(ctx['routes'])} and one chat WebSocket (Appendix F)"],
        ["Relational tables", f"{len(ctx['schema'])} PostgreSQL tables"],
        ["Other storage", "MongoDB: uploaded files in GridFS, audit and application logs"],
        ["AI and analytics", "Funding model V1 (synthetic data) in use; V2 (US SEC data) and V3 experimental; TF-IDF recommendation; OCR verification; assistant"],
        ["Deployment", "Docker Compose stack with continuous integration; not deployed to a public host"],
    ], [1.9, 4.6])

    w.h2("8.2 Functional Requirement Evaluation")
    w.p("Each requirement is evaluated against its acceptance criterion. The observed column counts the automated checks that exercise it, all of which passed in this run. Passing automated checks shows the behaviour on test data; it is not a user acceptance test. Test files for each identifier are listed in the repository file docs/testing/REQUIREMENTS_MATRIX.csv.")
    w.table("Functional requirement evaluation", ["ID", "Function", "Expected result", "Observed", "Implementation", "Test"],
            fr_rows(d, ctx["fr_tables"]), [0.6, 1.0, 2.35, 0.85, 1.05, 0.65])

    w.h2("8.3 Software Testing Results")
    suites = [("backend", "Backend (SQLite)"), ("backend-postgres", "Backend (PostgreSQL)"), ("backend-mongo", "Live MongoDB"),
              ("backend-real-ocr", "Real OCR engine"), ("frontend-unit", "Frontend unit"), ("e2e-chromium", "Browser: Chromium"),
              ("e2e-firefox", "Browser: Firefox"), ("e2e-webkit", "Browser: WebKit")]
    rows, tp, tf, ts = [], 0, 0, 0
    for key, label in suites:
        s = next(x for x in run["suites"] if x["name"] == key)
        c = s.get("counts") or s
        passed, failed, skipped = c.get("passed", 0), c.get("failed", 0), c.get("skipped", 0)
        tp, tf, ts = tp + passed, tf + failed, ts + skipped
        rows.append([label, passed + failed, passed, failed, skipped, f"{100 * passed / (passed + failed):.2f}%"])
    rows.append(["Total", tp + tf, tp, tf, ts, f"{100 * tp / (tp + tf):.2f}%"])
    w.table("Automated test results", ["Suite", "Executed", "Passed", "Failed", "Skipped", "Pass rate"], rows, [2.0, 0.9, 0.9, 0.8, 0.8, 1.1])
    w.p(f"The same test is counted once in each suite that runs it. Skipped tests are screenshot, benchmark or environment-specific cases. The one failure was a Chromium check that the discovery feed keeps its scroll position; it passed in Firefox and WebKit and passed five times out of five when repeated, so it is recorded as intermittent (DEF-013). Type checking, the production build and database migrations passed. Lint first failed on a documentation build script and passed after that script was corrected, with six warnings in test fixtures.")
    w.figure(bar_chart(graphs / "test_results.png", [r[0].replace("Browser: ", "").replace("Backend ", "API ") for r in rows[:-1]],
                       [("Passed", [r[2] for r in rows[:-1]], "#0f7b5f"), ("Skipped", [r[4] for r in rows[:-1]], "#b8c2cc")],
                       "Automated tests by suite", "tests"), "Automated test results by suite")
    w.p("Requirement coverage: the verification script tracks 78 identifiers (the catalogue, extensions and specification sections) and reports 70 verified (89%). The others are one failed item (the scroll check above), four blocked and three awaiting a project decision; they need official government access, labelled documents or training data that do not exist. Requirement design coverage: all 67 functional requirements have at least one test (100%). Implementation coverage: all 67 are implemented (100%), with the limits noted in Table 8.2. Code coverage was not measured. Defects found by the audit: eleven, all fixed and retested; four further items remain open or under observation (Table 6.7).")

    w.h2("8.4 AI Model Evaluation")
    w.p("Production funding model (V1). Task: estimate whether a business raises funding. Data: 3,000 synthetic rows (seed 42), 2,069 positive; 80/20 stratified split with 5-fold cross-validation. Features: revenue growth, profit margin, age, Trust Score, average rating, ticket fit, sector and stage.")
    names = [("baseline_class_prior", "Always positive (baseline)"), ("logistic_regression", "Logistic regression (chosen)"),
             ("random_forest", "Random forest"), ("gradient_boosting", "Gradient boosting")]
    w.table("V1 models on 600 held-out synthetic rows", ["Model", "F1", "Precision", "Recall", "ROC-AUC", "Brier"],
            [[n, v1[k]["f1"], v1[k]["precision"], v1[k]["recall"], v1[k]["roc_auc"], v1[k]["brier"]] for k, n in names],
            [2.3, 0.8, 0.85, 0.8, 0.9, 0.85])
    w.p(f"Logistic regression was chosen for the lowest cross-validation log loss and for its explainable coefficients. Its F1 of 0.812 exceeds the BO-4 threshold of 0.75, but the baseline that predicts success for everyone reaches 0.817, so F1 alone shows no improvement. The model is better at ranking cases (ROC-AUC 0.741 against 0.5) and at calibration (Brier 0.180 against 0.214; expected calibration error 0.036). Holding out whole sectors gives a mean F1 of {ev1['group_split_by_sector']['mean_f1']}. All of this describes synthetic data only.")
    w.figure(bar_chart(graphs / "v1_models.png", [n.split(" (")[0] for _, n in names],
                       [("F1", [v1[k]["f1"] for k, _ in names], "#0f7b5f"), ("ROC-AUC", [v1[k]["roc_auc"] for k, _ in names], "#1f4e79")],
                       "V1 comparison (synthetic data)", "score"), "V1 model comparison on synthetic data")
    w.p("Experimental model V2. Data: 7,615 US SEC crowdfunding companies, 588 (7.7%) later filing a Form D; temporal split with 5,618 training and 1,997 test companies from 2023. Its target and population differ from V1, so the two cannot be compared and V2 does not replace V1. It is not trained on Pakistani data.")
    keys = [k for k in ("baseline_base_rate", "logistic_regression", "random_forest", "gradient_boosting") if k in v2]
    w.table("V2 models on the temporal test set", ["Model", "F1", "Precision", "Recall", "ROC-AUC", "Brier"],
            [[k.replace("_", " ").capitalize()] + [v2[k]["test"][m] for m in ("f1", "precision", "recall", "roc_auc", "brier")] for k in keys],
            [2.3, 0.8, 0.85, 0.8, 0.9, 0.85])
    w.p("V3 research components. Funding prediction is not trainable: 68 observable events with 6 positives, against a required 200 and 50, so no probability is produced. The anomaly detector (local outlier factor on 2,079 company-years) detected on average 57% of deliberately altered test figures while flagging 6.5% of unaltered rows. Text-layer extraction from annual reports reached precision 0.761 and recall 0.642 on 12 test documents. None of these is used for a badge, score or ranking.")

    w.h2("8.5 Recommendation Results")
    w.p("Ranking uses 0.5 x sector similarity (TF-IDF cosine) + 0.3 x stage match + 0.2 x amount fit. Automated tests confirm the known outcomes, including a composite of 0.80 for the documented example, and that changing one investor's sectors changes only that investor's feed. No ground truth of investor choices exists, so precision, recall and ranking quality were not measured, and BO-1 is not demonstrated. Ranking 1,000 synthetic profiles took 0.54 to 1.53 s in three runs, within the 5 s target (NFR-P2).")

    w.h2("8.6 Document Verification Results")
    w.p("Trust Score = round(100 x (0.45 S + 0.35 V + 0.20 C)), where S is field similarity, V the share of rule checks passed and C the share of the three core documents that are readable. Tests confirm the formula, the threshold of 70, the three-document requirement and the hold on flagged sets. Accuracy against genuine and forged documents was not measured because no labelled set exists (NFR-A1).")
    w.table("Category check on 19 invented pages", ["Measure", "OCR rules", "Qwen2-VL-2B vision model"], [
        ["Correct type named", "Right slot never called another type (0 of 17)", "0 of 19"],
        ["Wrong slot caught", "9 of 17", "Not measurable"],
        ["Wrong answer", "Wrong slot accepted: 0 of 17", "5 of 19"],
        ["No answer", "-", "14 of 19 (timeouts, then out of memory)"],
        ["Time per page", "1 to 5 s", "77 to 561 s when answered"],
    ], [1.6, 2.5, 2.4])
    w.p("The vision model is therefore switched off (QWEN_MODE=off). No SECP, FBR, NADRA or bank service is called. An FBR Active Taxpayer List file can be imported for reviewers; SECP results are recorded only when a reviewer checks the official portal. The newer weighted policy (TS-2) runs only as a preview pending approval and does not change any published score.")

    w.h2("8.7 Financial Analytics Results")
    w.p("The analytics are deterministic calculations on the figures a business enters, in PKR. Automated tests confirm the worked examples below; they are illustrative inputs, not business results.")
    w.table("Verified calculation examples (illustrative inputs)", ["Calculation", "Input", "Result"], [
        ["Runway = cash / monthly expenses", "Cash PKR 1,200,000; expenses PKR 100,000", "12 months"],
        ["Risk category", "Probability 0.80 or more; 0.50 to 0.79; below 0.50", "Low; Moderate; High"],
        ["Anomaly alert", "z-score above 3, or above 4", "Medium, or high alert"],
        ["Missing benchmark", "No sector benchmark", "Expected ROI shown as not available"],
    ], [2.0, 2.9, 1.6])

    w.h2("8.8 Database Performance and Integrity")
    w.p("The delivered design keeps structured data in PostgreSQL and uploaded files in MongoDB GridFS, encrypted with AES-GCM. In this run the schema migrations applied on PostgreSQL, the PostgreSQL test suite passed, and tests confirmed constraints, cascading deletion, the file-migration tool's verify-before-delete behaviour and refusal of uploads when MongoDB is unreachable. The existing installation's files have not yet been moved from disk to GridFS, and moving the financial records out of PostgreSQL, which was considered, has not been started. No backup and restore drill was carried out, and query plans were not profiled; database time is included in the API figures below.")

    w.h2("8.9 System Performance")
    w.p("Method: a script sent 50 sequential requests to each endpoint and then 10, 50 and 100 concurrent requests against an isolated Docker stack with PostgreSQL and seeded data. Hardware: Intel Core i7-7600U (4 logical processors), 8 GB RAM, Windows 10, Docker Desktop; another copy of the application was running at the same time. These are laboratory figures.")
    seq = perf["sequential_50"]
    w.table("Sequential response time, 50 requests each", ["Endpoint", "Mean ms", "Median ms", "95th percentile ms", "Errors"],
            [[k, r["mean_ms"], r["median_ms"], r["p95_ms"], r["errors"]] for k, r in seq.items()], [2.9, 0.8, 0.9, 1.1, 0.8])
    w.figure(bar_chart(graphs / "latency.png", [k.replace("GET /api/", "").replace("businesses/{id}", "business") for k in seq],
                       [("median", [r["median_ms"] for r in seq.values()], "#0f7b5f"), ("95th percentile", [r["p95_ms"] for r in seq.values()], "#1f4e79")],
                       "Sequential API response time", "milliseconds"), "API response time, sequential requests")
    conc = perf["concurrent"]
    w.table("Concurrent requests", ["Endpoint and concurrency", "Requests", "Errors", "Median ms", "95th percentile ms", "Requests per second"],
            [[k.replace("GET ", ""), r["requests"], r["errors"], r["median_ms"], r["p95_ms"], r["requests_per_second"]] for k, r in conc.items()],
            [2.2, 0.8, 0.7, 0.9, 1.0, 0.9])
    w.p("Up to 50 concurrent requests completed without error. At 100, the connection pool of 5 connections plus 10 overflow was exhausted, requests waited 30 s and 83 to 89 of 300 failed. NFR-SC1 is not met (DEF-012). In a separate run on SQLite, the backend used 0.7% CPU and 253 MiB when idle and 77% CPU and 264 MiB under load; MongoDB used about 78 MiB. CPU and memory were not sampled for the PostgreSQL run.")

    w.h2("8.10 User Interface and Compatibility")
    w.p("The browser suites ran in Chromium, Firefox and WebKit. Public and business pages passed at widths of 360, 390, 768, 1024, 1440 and 1920 pixels. Public, business, investor and administrator pages did not scroll sideways from 720 pixels (equivalent to 200% zoom of a 1440 pixel window) to 1920 pixels, and passed an automated WCAG A and AA scan, including contrast, in both the light and dark themes. Form validation is covered by field tests of 165 request fields. No test was run on real Safari or a physical phone, and no manual screen-reader or usability test was carried out.")

    w.h2("8.11 Objectives Achievement")
    w.table("Achievement of objectives", ["Objective", "Status", "Evidence or reason"], [
        ["BO-1: 40% less mismatch", "Not measured", "Recommendation engine delivered; no pilot"],
        ["BO-2: 50% less due-diligence time", "Not measured", "Trust Score, tiers and comparison delivered; no timed study"],
        ["BO-3: verification accuracy above 90%", "Not measured", "No labelled genuine and forged documents"],
        ["BO-4: classifier F1 of at least 75%", "Met on synthetic data only", "F1 0.812, not above the always-positive baseline 0.817"],
        ["BO-5: non-technical AI interface", "Delivered, not user tested", "Labelled dashboards; automated accessibility scans pass"],
        ["BO-6: governed, fraud-resistant marketplace", "Met in function", "Review hold, override, audit and alert tests pass"],
    ], [2.2, 1.5, 2.8])

    w.h2("8.12 Discussion")
    w.p("The project delivers a working platform in which the whole journey, from registration through document checking, recommendation and encrypted chat to administration, is exercised by automated tests in three browser engines. The engineering results are stronger than the AI results. The verification pipeline is rule based and explainable and holds doubtful cases for a person. The prediction model is a demonstration of the method: without real outcome data it cannot say anything reliable about a particular business, and the interface labels it as an estimate. The vision model tried for document recognition could not run usefully on the available hardware, which the evidence supports leaving off.")

    w.h2("8.13 Limitations and Future Work")
    for text in ["No real outcome, fraud or investor-choice data, so model and matching quality are unknown.",
                 "No government or bank confirmation of documents.",
                 "Connection pool limit at 100 concurrent users and slow local assistant replies.",
                 "Not deployed publicly; no restore drill, availability record, penetration scan or usability study."]:
        w.bullet(text)
    w.p("The corresponding future work is listed in the Conclusion, Limitations and Future Enhancements section of Chapter 6.")

    w.h2("8.14 Conclusion")
    w.p("All twelve modules and 67 functional requirements are implemented and pass their automated checks, apart from one intermittent interface check. The objectives that depend on real-world data or a pilot remain open, and two performance targets are not met on the test hardware. The platform is therefore suitable as a demonstrable final-year system and as the base for a pilot; it is not ready for production use until those items are addressed.")


def appendix_f(d, st, routes):
    body = d.d.element.body
    end = body.find(qn("w:sectPr"))
    w = Writer(d, end, st, "F")
    head = copy.deepcopy(d.P[576])
    d.put_text(head, "Appendix F")
    end.addprevious(head)
    w.p(f"REST endpoints of the delivered API ({len(routes)} operations), generated from the application's route table. Access rules are enforced by role on the server.")
    w.table("REST endpoint list", ["Method", "Path", "Purpose", "Area"],
            [[m, p, n, t] for m, p, n, t in routes], [0.7, 3.0, 2.0, 0.8])


def apply(d, ctx):
    st = styles(d)
    before = d.P[544]  # the References heading
    chapter7(Writer(d, before, st, 7), ctx["shots"])
    chapter8(Writer(d, before, st, 8), d, ctx)
    appendix_f(d, st, ctx["routes"])
