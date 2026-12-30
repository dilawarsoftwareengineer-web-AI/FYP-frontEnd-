"""SRS/SDS edits, Chapters 1 to 3. Paragraph (P) and table (T) numbers refer to the ORIGINAL document.

`apply(d, status)` edits the loaded dx.Doc. `status(fr_id)` returns the implementation and test state of a
requirement, taken from the latest verification run, so no status is typed by hand.
"""
import copy

from docx.oxml.ns import qn


def add_row(d, table, values, template=-1):
    tbl = d.T[table] if isinstance(table, int) else table
    trs = tbl.findall(qn("w:tr"))
    new = copy.deepcopy(trs[template])
    for tc, v in zip(new.findall(qn("w:tc")), values):
        d.cell_text(tc, v)
    tbl.append(new)
    return new


def cell(d, table, row, col, text):
    d.cell_text(d.T[table].findall(qn("w:tr"))[row].findall(qn("w:tc"))[col], text)


def row_by_key(d, table, key, values):
    """Rewrite the cells after the first one in the row whose first cell reads `key`."""
    for tr in d.T[table].findall(qn("w:tr")):
        tcs = tr.findall(qn("w:tc"))
        if "".join(t.text or "" for t in tcs[0].iter(qn("w:t"))).strip() == key:
            for tc, v in zip(tcs[1:], values):
                if v is not None:
                    d.cell_text(tc, v)
            return tr
    raise KeyError((table, key))


# FR number -> original attribute table. FR tables are T11..T70 in catalogue order.
FR_COUNTS = [5, 5, 4, 6, 4, 5, 4, 5, 8, 5, 4, 5]
FR_TABLE = {}
_t = 11
for _m, _n in enumerate(FR_COUNTS, 1):
    for _i in range(1, _n + 1):
        FR_TABLE[f"FR-{_m}.{_i}"] = _t
        _t += 1

# Where the built behaviour differs from the planned text: FR -> (requirement, acceptance criteria)
FR_TEXT = {
    "FR-1.2": ("When valid credentials are submitted, the system shall issue a signed JWT with a configurable expiry (default 60 minutes) in an HTTP-only session cookie, shall require a matching CSRF token on state-changing requests, and shall reject invalid, expired or revoked sessions.",
               "A valid login opens a session; wrong credentials return an error without naming the wrong field; after five failures the account is locked for 15 minutes; an expired or logged-out session receives HTTP 401."),
    "FR-2.1": ("The system shall allow a Business user to enter and save business name, sector, year of establishment, business type, city, description and funding amount sought, together with the owner name, owner CNIC and registration number used for verification. The CNIC shall be stored encrypted and shown masked.",
               None),
    "FR-4.1": ("The system shall allow a Business user to upload documents in separate categories (registration certificate, owner CNIC, NTN certificate, bank account certificate, income tax return, address proof and business activity evidence) as JPG, PNG or PDF files of at most 10 MB, and shall show the upload progress and state of each.",
               "Each category can be uploaded and replaced; a file whose content is not JPG, PNG or PDF, or is larger than 10 MB, is rejected with a message; each document shows its state."),
    "FR-4.2": ("When a document is uploaded, the system shall extract its text with the Tesseract OCR engine. EasyOCR is supported as an optional fallback when it is installed; it is not part of the delivered container image.",
               "Text is extracted from legible documents; an unreadable document is marked and the user is given capture advice and asked to upload a clearer copy."),
    "FR-4.5": ("The system shall compute a Trust Score from 0 to 100 as 100 x (0.45 S + 0.35 V + 0.20 C), where S is the mean field similarity, V the share of rule checks passed and C the share of the three core documents that are readable, and shall pass it to the ranking and recommendation modules.",
               "The score is an integer from 0 to 100; it is recomputed after each document change; M-5 and M-6 use the new value."),
    "FR-4.6": ("The system shall show a badge (Verified, Pending or Not Verified) on every business listing. A document set that raises a check flag shall stay Pending until an administrator decides, whatever its score.",
               "Score 70 or more with the three core documents readable and no open flag shows Verified; a flagged or incomplete set shows Pending; a business with no documents or a rejected review shows Not Verified."),
    "FR-5.1": ("The system shall convert each business's sector text and each investor's interest text into TF-IDF vectors over words and word pairs.", None),
    "FR-8.4": ("The system shall encrypt message content in the sender's browser so that the server and database hold only ciphertext. Each user protects their private key with a chat passphrase.",
               "Inspection of the database shows only ciphertext for message bodies; a user without the passphrase cannot read earlier messages."),
    "FR-9.1": ("The system shall estimate a funding success probability (0-100%) with a logistic regression model. The delivered model (V1) is trained on synthetic data and its output shall be labelled as a model estimate.",
               "A value from 0 to 100% is shown with the model version; the F1-score on the held-out part of the synthetic data is at least 75% (BO-4). Performance on real outcomes is unmeasured."),
    "FR-9.3": ("The system shall show an expected ROI only when sector benchmark data exist, and shall otherwise state that it is not available.", None),
    "FR-9.7": ("The system shall provide a conversational assistant that answers questions about platform figures and navigation. It uses a language model reached through a configurable adapter (a local model server, or an external API when a key is configured), and answers from stored records where no model is needed.",
               "A question receives an answer or a clear error; if the model is unavailable the rest of the platform keeps working."),
    "FR-10.5": ("The system shall render charts in the browser with Chart.js, allow chart data to be exported, and generate the Fundability Diagnostic Report as a PDF with charts on the server.",
                "The downloaded report matches the on-screen figures and renders correctly."),
    "FR-12.3": ("The system shall flag financial figures that differ strongly from verified sector peers (z-score above 3, or revenue growth above 300% in a year) and document inconsistencies, and shall show them as alerts to Administrators without changing a badge by itself.", None),
}

# Implemented features that had no requirement in the original catalogue
NEW_FR = [
    ("FR-1.6", "M-1", "Account security and deletion", "Medium", "FR-1.2",
     "The system shall let a signed-in user change the password and request deletion of the account, and shall remove documents and CNIC data after the grace period.",
     "A changed password ends other sessions; a deletion request is recorded and processed within 30 days."),
    ("FR-3.5", "M-3", "Saved businesses and feedback", "Low", "FR-5.4",
     "The system shall let an Investor save or dismiss a recommended business.",
     "A saved business appears under Saved; a dismissed one leaves the feed until shown again."),
    ("FR-4.7", "M-4", "Document category check", "Medium", "FR-4.2",
     "The system shall check whether the text of an upload looks like the requested category and shall hold a clearly different one for review.",
     "A bank statement uploaded as a CNIC is reported to the owner and the badge stays Pending."),
    ("FR-4.8", "M-4", "Taxpayer list lookup", "Low", "FR-12.2",
     "The system shall let an Administrator import FBR's Active Taxpayer List from a downloaded file and shall show the lookup result for a business's NTN to the reviewer. Nothing is fetched from FBR.",
     "A matching NTN is shown as listed; an old release is shown as inconclusive; no badge or score changes automatically."),
    ("FR-4.9", "M-4", "Certificate code reading", "Low", "FR-4.2",
     "The system shall read QR codes and links in a registration certificate and show the reviewer the host and a caution, without opening them.",
     "A code pointing to a look-alike host is shown as suspicious."),
    ("FR-8.6", "M-8", "Introduction requests", "Medium", "FR-5.4",
     "The system shall let an Investor request an introduction that the Business may accept or decline before a conversation opens.",
     "An accepted request allows the chat; a declined one does not."),
    ("FR-12.6", "M-12", "Review queue and escalation", "Medium", "FR-12.2",
     "The system shall let an Administrator filter and order the verification queue by waiting time and reason, and set a case aside with a reason.",
     "An escalated case appears under its own tab; its badge and score are unchanged; the action is audited."),
]


def apply(d, status):
    P = d.set
    # ---------------- Chapter 1
    P(42, "This document specifies the software requirements and the software design of Venture Bridge, an AI-driven web platform that modernises the startup-investor interaction lifecycle, and records how the delivered system implements them. Venture Bridge combines investor-startup matching, OCR-based document verification with a quantified Trust Score, model-based funding estimates, business growth dashboards and a conversational assistant in one role-aware system tailored to the Pakistani startup ecosystem [1]. The requirements derive from the approved FYP-I scope document (Version 1.0). The document is intended for the project supervisor (Dr. Madiha Yousaf), the Final Year Project Committee, developers, testers and evaluators.")
    row_by_key(d, 3, "In Scope", ["- Role-based registration and login (Business / Investor / Administrator) with session cookies and bcrypt password hashing.\n- Business profiles with year-wise financial data; investor profiles with sector interests and ticket size.\n- OCR-based checking of uploaded business documents, producing a Trust Score (0-100) with administrator review of flagged cases.\n- Recommendation engine (TF-IDF, cosine similarity, weighted composite score) and tier-based ranking.\n- Search, filtering and comparison, end-to-end encrypted chat, ratings and moderated reviews.\n- Model-based funding estimate and risk category, Business Health Score, burn rate and runway, Fundability Diagnostic Report and charts.\n- Conversational assistant and an administrator panel with audit logs, fraud alerts and moderation.\n- English-language web application accessible through a browser."])
    row_by_key(d, 3, "Out of Scope", ["- Direct payment processing or fund transfers (the platform facilitates introductions only).\n- Live integration with SECP, FBR, NADRA or banking systems.\n- Native Android and iOS applications.\n- Multi-language localisation beyond English in the initial release."])
    row_by_key(d, 3, "Benefits", ["- Startups gain visibility to matched investors and receive an actionable Fundability Diagnostic Report.\n- Investors screen businesses through document-checked profiles, Trust Scores, tiers and match scores. The target of 50% less due-diligence time (BO-2) has not been measured.\n- The targets of 40% less mismatch (BO-1) and a governed, fraud-resistant marketplace (BO-6) are addressed by design; the first awaits a pilot study.\n- Model outputs are presented through a non-technical dashboard (BO-5)."])
    row_by_key(d, 4, "M-4", [None, "OCR extraction and checking of business documents; produces a Trust Score (0-100) and a verification badge, and holds flagged sets for review.", None])
    for term, meaning in [("EasyOCR", "Open-source OCR library, supported as an optional fallback; not installed in the delivered image."),
                          ("JWT", "JSON Web Token, used to sign the session held in an HTTP-only cookie."),
                          ("LLM", "Large Language Model, run locally or reached through an external API.")]:
        row_by_key(d, 5, term, [meaning])
    for term, meaning in [("ATL", "Active Taxpayer List published by the Federal Board of Revenue."),
                          ("CSRF", "Cross-Site Request Forgery; prevented with a token that the client must echo."),
                          ("GridFS", "MongoDB's facility for storing files in chunks inside the database."),
                          ("NTN", "National Tax Number."),
                          ("ROC-AUC", "Area under the receiver operating characteristic curve; 0.5 equals guessing.")]:
        add_row(d, 5, [term, meaning])
    P(64, "Chapter 2 describes the product, user classes, operating environment, constraints and elicitation. Chapter 3 specifies the functional requirements, use cases, business rules, non-functional requirements and external interfaces. Chapter 4 presents the system design. Chapter 5 documents implementation and deployment, including the algorithms, the AI components, the REST API and the database. Chapter 6 covers testing and requirements traceability. Chapter 7 shows the implemented user interface and Chapter 8 reports the project results and evaluation. References and appendices follow.")

    # ---------------- Chapter 2
    P(100, "Venture Bridge is a new, self-contained product; it does not replace or extend an existing system. It is an alternative to passive startup directories (AngelList, Crunchbase, Invest2Innovate Pakistan and PitchBook), adding document checking, personalised matching, model-based estimates and encrypted messaging. It follows a three-tier architecture: a presentation layer (Next.js with React and TypeScript), an application layer (FastAPI REST and WebSocket services with a background job worker) and a data and AI layer (PostgreSQL, MongoDB with GridFS, Python models and an OCR pipeline). The language model for the assistant and the e-mail server are replaceable external components; no government or banking system is connected. The context diagram below shows the system, its user roles and these components.")
    row_by_key(d, 6, "LLM API Provider (external actor)", ["A language-model server: a local model in the development setup, or an external API when a key is configured.", None, "Receives assistant prompts with private fields removed and returns text."])
    row_by_key(d, 7, "Client browsers", ["Current Chrome, Edge, Firefox and Safari (tested on Chromium, Firefox and WebKit engines)", None])
    row_by_key(d, 7, "Application server", ["Python with FastAPI (REST and WebSocket) served by Uvicorn in Docker containers", None])
    row_by_key(d, 7, "Databases", ["PostgreSQL 15 (structured data); MongoDB 7 (uploaded files in GridFS, audit and application logs)", None])
    row_by_key(d, 7, "AI / OCR runtime", ["Python with scikit-learn, pandas and NumPy; Tesseract OCR with OpenCV preprocessing", None])
    row_by_key(d, 7, "Network and hosting", ["Docker Compose behind Nginx. The system has not been deployed to a public host; HTTPS is configured at deployment", None])
    P(113, "OE-3: The system shall be deployable on a Linux server with PostgreSQL 15+ and MongoDB 7.")
    row_by_key(d, 8, "CON-3", [None, "The system shall not call SECP or FBR APIs. It reads uploaded documents, reads certificate codes locally and looks up a taxpayer list file that an administrator imports.", None, "Results remain unconfirmed by government systems unless a reviewer checks the official portal."])
    row_by_key(d, 8, "CON-4", [None, "The system uses Next.js, React, TypeScript, Tailwind CSS, FastAPI, PostgreSQL, MongoDB, scikit-learn and Tesseract.", None, None])
    row_by_key(d, 8, "ASM-2", [None, "Enough historical investment records are available to train the prediction model.", None, "This assumption did not hold: no real outcome data was available, so the delivered model is trained on synthetic data."])
    row_by_key(d, 8, "DEP-1", [None, "Free-text assistant answers depend on a language-model server or API.", None, "Model replies are unavailable or slow; stored-record answers and the rest of the platform are unaffected."])
    row_by_key(d, 8, "DEP-3", [None, "Public hosting is to be provided by the deployment partner (Alright Tech).", None, "Not yet provided; the system runs on a local Docker Compose stack."])

    # ---------------- Chapter 3: catalogue and specifications
    for fr, title, rows in [(f[0], f[2], f) for f in NEW_FR]:
        add_row(d, 10, [rows[0], rows[1], rows[2], rows[3], rows[4]])
    for fr, t in FR_TABLE.items():
        req, accept = FR_TEXT.get(fr, (None, None))
        if req:
            row_by_key(d, t, "Requirement", [req])
        if accept:
            row_by_key(d, t, "Acceptance Criteria", [accept])
        add_row(d, t, ["Implementation Status", status(fr)])
    # new specifications follow the last table of their module
    last_of_module = {fr.split(".")[0]: (fr, t) for fr, t in FR_TABLE.items()}
    heading_template = d.P[145]
    anchors = {}
    for fr, module, title, priority, deps, req, accept in NEW_FR:
        key = fr.split(".")[0]
        anchor = anchors.get(key, d.T[last_of_module[key][1]])
        heading = d.after(anchor, heading_template, f"{fr}: {title}")
        tbl = copy.deepcopy(d.T[FR_TABLE["FR-1.1"]])
        heading.addnext(tbl)
        for name, value in [("Identifier", fr), ("Title", title), ("Requirement", req),
                            ("Source", "Added during implementation"), ("Rationale", "Needed by the delivered workflow."),
                            ("Business Rule", "BR-17" if fr == "FR-4.7" else "BR-12"), ("Dependencies", deps), ("Priority", priority),
                            ("Acceptance Criteria", accept), ("Implementation Status", status(fr))]:
            for tr in tbl.findall(qn("w:tr")):
                tcs = tr.findall(qn("w:tc"))
                if "".join(x.text or "" for x in tcs[0].iter(qn("w:t"))).strip() == name:
                    d.cell_text(tcs[1], value)
        anchors[key] = tbl

    # ---------------- use cases and business rules
    row_by_key(d, 71, "Normal Flow", ["1. The user selects Register and chooses Business or Investor.\n2. The user enters email and password.\n3. The system validates the input, hashes the password and creates the account.\n4. The user logs in with the credentials.\n5. The system opens a session and shows the dashboard of the user's role."])
    row_by_key(d, 73, "Normal Flow", ["1. The user uploads documents in their categories.\n2. The system validates type and size and stores the file encrypted.\n3. A background job extracts the text with OCR.\n4. The system compares the text with profile data, applies the rule checks and checks the category.\n5. The system computes the Trust Score and sets the badge; a flagged set is held for review.\n6. The system shows the result to the user."])
    row_by_key(d, 73, "Alternative Flows", ["5a. The score is below 70, a core document is missing or a flag is raised: the badge is Pending and the case can be reviewed by an administrator (UC-9)."])
    row_by_key(d, 76, "Normal Flow", ["1. The user selects a matched counterpart and opens the chat.\n2. The user enters the chat passphrase and the browser loads and decrypts the history.\n3. The user sends a message, encrypted in the browser.\n4. The server stores the ciphertext and delivers it through WebSocket.\n5. The recipient's browser decrypts it and a notification is shown."])
    row_by_key(d, 80, "Normal Flow", ["1. The user types a question.\n2. The system answers from stored records where possible; otherwise it removes private data and sends the prompt to the language model.\n3. The model returns an answer.\n4. The system displays the answer with an informational-only notice."])
    row_by_key(d, 81, "BR-4", ["The Trust Score is an integer from 0 to 100 built from document similarity, rule checks and completeness. The badge is Verified at 70 or above with the three core documents readable and no open flag, Pending while documents or review are outstanding, and Not Verified when there are no documents or the review is rejected.", None, None, None])
    row_by_key(d, 81, "BR-6", ["Only verified businesses are tiered. The tier score is 0.35 revenue + 0.30 growth + 0.15 age + 0.10 Trust + 0.10 rating. Tier 1: score at least 0.70 with three years of figures; Tier 2: at least 0.40 with two years; otherwise Tier 3.", None, None, None])
    row_by_key(d, 81, "BR-8", ["A conversation can be opened only between an investor and a business that the platform has matched: a recommendation or an accepted introduction.", None, None, None])
    add_row(d, 81, ["BR-17", "A document set that raises a check flag is never verified automatically; an administrator decides with a recorded reason.", "Project decision during implementation", "FR-4.6, FR-4.7, FR-12.2", "High"])

    # ---------------- external interfaces
    P(312, "The interface is a responsive web application built with Next.js, React and Tailwind CSS, with role-specific sidebar navigation, a light and dark theme, and pages for discovery, profiles, verification, analytics, messaging, assistant and administration.")
    P(319, "The mock-ups in the scope document (Appendix A) were conceptual and have been replaced by screenshots of the implemented screens (Chapter 7).")
    P(323, "SI-2: The system shall store uploaded files (GridFS), application logs and audit records in MongoDB 7.")
    P(324, "SI-3: The system shall send assistant prompts to the configured language-model endpoint and shall process the JSON response.")
    P(325, "SI-4: The system shall pass uploaded document images to the Tesseract pipeline and receive extracted text.")
    row_by_key(d, 83, "UI-1", [None, "Web browser (Next.js application)", None, None, None])
    row_by_key(d, 83, "SI-2", [None, "MongoDB 7", "Uploaded files (GridFS), logs, audit trail", None, "Uploads are refused with HTTP 503; the health check reports degraded"])
    row_by_key(d, 83, "SI-3", [None, "Language-model server or API", None, "HTTP, JSON (OpenAI-compatible or Anthropic)", "Timeout; friendly error with retry"])
    row_by_key(d, 83, "SI-4", [None, "Tesseract and scikit-learn", None, None, None])
    P(335, "Chapter Summary. This chapter specified 67 functional requirements with acceptance criteria and implementation status (60 from the scope and seven added during implementation), ten use cases, seventeen business rules, twenty-three non-functional requirements and the external interfaces. Chapter 4 presents the design that satisfies them.")
