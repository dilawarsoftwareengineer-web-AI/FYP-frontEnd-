"""Chapter 6 (testing) and the traceability matrix. Every "actual result" is counted from the run's result files."""
import re

from docx.oxml.ns import qn

import evidence as ev

# case id -> (pattern of automated tests that exercise it, what they showed, limitation that makes it only partial)
UT = {
    "UT-01": (r"test_field_rules::.*email", "Malformed e-mail values are refused", ""),
    "UT-02": (r"register_rejects_admin_role_duplicate_and_weak_password|password rule|lists every missing password rule", "Weak passwords are refused with the missing rules listed", ""),
    "UT-03": (r"password_stored_as_bcrypt|br2_bcrypt", "Stored value is a bcrypt hash; only the right password verifies", ""),
    "UT-04": (r"jwt_expired_rejected|jwt_lifetime_is_bounded", "Expired tokens are rejected", ""),
    "UT-05": (r"test_field_rules::.*cnic|diffSnapshots|validation > business profile|cnic_is_encrypted", "CNIC format is validated and stored encrypted", ""),
    "UT-06": (r"signature_validation|similarity_and_rules|heading_does_not_become_registration_number", "Registration numbers are extracted and checked", ""),
    "UT-07": (r"exact_names_after_normalising|near_match_is_above_the_threshold", "Normalised names match; a different company does not", ""),
    "UT-08": (r"trust_score_formula_and_threshold", "Score equals the weighted formula", ""),
    "UT-09": (r"threshold_boundary_70_vs_69|no_documents_not_verified|requires_three_readable_docs|br4_", "Badge follows the threshold, completeness and hold rules", ""),
    "UT-10": (r"sector_similarity_known_outcomes", "Identical sectors score 1; unrelated sectors score low", ""),
    "UT-11": (r"composite_is_point_eight", "Composite score equals 0.80 for the documented example", ""),
    "UT-12": (r"amount_compat_srs_ut12", "Amount compatibility matches the expected values", ""),
    "UT-13": (r"test_ranking::.*(max_is_tier1|less_than_two_years|tier1_needs_three|boundaries_070)", "Tier boundaries and age caps hold", ""),
    "UT-14": (r"runway_srs_example|runway_is_cash_over_monthly_spend", "Runway equals cash divided by monthly expenses", ""),
    "UT-15": (r"risk_boundaries", "Risk categories change at 0.80 and 0.50", ""),
    "UT-16": (r"health_score_startup_and_established", "Health score stays within 0 to 100", ""),
    "UT-17": (r"zscore_thresholds|zscore_skips", "Alerts follow the z-score thresholds", ""),
    "UT-18": (r"mean_of_five_four_three_and_replacement|rating_replace|br9_", "Ratings are bounded and a second rating replaces the first", ""),
    "UT-19": (r"investor_profile_validation|validation > investor ticket range", "A minimum above the maximum is refused", ""),
    "UT-20": (r"encrypt_round_trip_detects_tampering|round-trips between two users and rejects tampering", "Text decrypts to the original; tampering is detected", ""),
    "UT-21": (r"upload_oversized_rejected|upload_wrong_magic_bytes|upload_validation|validation > upload file", "Wrong type and oversized files are refused", ""),
    "UT-22": (r"filters_and_their_intersections|search_filters_and_sort", "Combined filters return the intersection", ""),
}
FT = {
    "FT-01": r"register_login_me_logout|W1 business registration",
    "FT-02": r"register_rejects_admin_role_duplicate_and_weak_password",
    "FT-03": r"login_generic_error_and_lockout|jwt_expired_rejected",
    "FT-04": r"role_restrictions|role access in the UI|br1_",
    "FT-05": r"password_reset|W22 password",
    "FT-06": r"business_profile_validation|W2 business profile",
    "FT-07": r"financial_records_duplicate_year|W3 financial data",
    "FT-08": r"startup_only_fields|business analytics page|analytics panel",
    "FT-09": r"charts_keep_year_order|profit_keeps_its_sign",
    "FT-10": r"two_edits_give_three_readable|business_profile_versions",
    "FT-11": r"investor_profile_validation|W10 investor preference",
    "FT-12": r"portfolio_may_be_empty|investor_profile_validation_and_portfolio",
    "FT-13": r"br7_|investor_visibility_br7",
    "FT-14": r"every_category_uploads|W4 document upload",
    "FT-15": r"ocr_on_synthetic_clean|incomplete_and_unreadable|advice_names_the_likely_problem",
    "FT-16": r"similarity_and_rules|mismatches_are_flagged|near_match_is_above",
    "FT-17": r"three scored documents verify|trust_score_formula|no_documents_not_verified",
    "FT-18": r"sector_similarity_known|composite_is_point_eight|rank_weights_and_tiebreak",
    "FT-19": r"new_sectors_change_only_that_investors_feed",
    "FT-20": r"max_is_tier1|less_than_two_years|W8 tier assignment",
    "FT-21": r"every_retier_event|analytics_and_tier|W18 rating aggregation",
    "FT-22": r"search_filters_and_sort|W12",
    "FT-23": r"filtered results and count are on screen within one second|filters_and_their_intersections",
    "FT-24": r"sort_both_ways",
    "FT-25": r"br8_|introduction_accept|W14",
    "FT-26": r"matched_chat_encrypted_history|history_pagination",
    "FT-27": r"delivery_to_multiple_sockets|W15 real-time",
    "FT-28": r"server_cannot_read|plaintext_is_refused",
    "FT-29": r"matched_chat_encrypted_history_and_unread|notification_read_unread",
    "FT-30": r"risk_boundaries|model_artifact_and_inference|W19",
    "FT-31": r"expected_roi|health_score",
    "FT-32": r"runway",
    "FT-33": r"charts_and_report|br11_|W20 fundability",
    "FT-34": r"test_assistant::test_(reply_is_generated|invented_figures)|W21 AI assistant",
    "FT-35": r"redaction|br15_|business_context_has_own_data",
    "FT-36": r"comparison_takes_two_to_five|compare_pdf|discovery and comparison",
    "FT-37": r"mean_of_five_four_three|br9_|W16",
    "FT-38": r"rating_replace_and_moderation|W17",
    "FT-39": r"br10_|approving_a_review_cannot_lower",
    "FT-40": r"br12_|profile_versions_and_audit|events_logs_audit",
    "FT-41": r"override_requires_reason|W6 administrator",
    "FT-42": r"zscore|year_on_year|financial_save_runs_anomaly",
    "FT-43": r"analytics_counts_match|admin_analytics_matches_counts",
}
BRT = {
    "BRT-01": r"br1_", "BRT-02": r"br2_|password_reset_expired", "BRT-03": r"br3_", "BRT-04": r"br4_|trust_score_formula",
    "BRT-05": r"threshold_boundary_70_vs_69|incomplete_and_unreadable", "BRT-06": r"no_documents_not_verified",
    "BRT-07": r"composite_is_point_eight|rank_weights", "BRT-08": r"br6_|unverified_is_unranked", "BRT-09": r"br7_",
    "BRT-10": r"br8_", "BRT-11": r"br9_", "BRT-12": r"br10_", "BRT-13": r"br11_", "BRT-14": r"override_requires_reason|br12_",
    "BRT-15": r"br13_br14|risk_boundaries", "BRT-16": r"br13_br14|health_score", "BRT-17": r"br15_|redaction", "BRT-18": r"br16_",
}
IT = {
    "IT-01": r"W1 business registration|W1b",
    "IT-02": r"an upload is read by the worker and scored|three scored documents verify",
    "IT-03": r"every_retier_event|financial_change_queues",
    "IT-04": r"data_layer|filtered results and count are on screen",
    "IT-05": r"W15 real-time|an investor's message is answered",
    "IT-06": r"analytics_and_tier|W19",
    "IT-07": r"charts_and_report|W20 fundability",
    "IT-08": r"provider_reads_a_stream|invented_figures_and_outages|W21",
    "IT-09": r"W18 rating aggregation|approving_a_review_cannot_lower",
    "IT-10": r"override_requires_reason|the administrator is alerted",
    "IT-11": r"email_uses_smtp|password_reset_single_use",
}
IT_NOTE = {
    "IT-04": "Search uses SQL pattern matching; the planned full-text index was not built.",
    "IT-08": "Run against a stand-in model server; no external API was called.",
    "IT-11": "SMTP was checked with a test double; no message was sent to a real mailbox.",
}
# NF id -> (method actually used, observed result, status)
NF = {
    "NF-01": ("API load measurement on the development PC; page loads on a 10 Mbps link not tested", "API p95 below 0.14 s when requests are sequential; at 100 concurrent requests 83 to 89 of 300 failed (DEF-012)", "Fail"),
    "NF-02": ("Timed test with 1,000 synthetic profiles (SQLite)", "0.54 to 1.53 s per ranking run", "Pass"),
    "NF-03": ("Automated OCR test on synthetic documents", "Real Tesseract test passed; the 60 s budget for three documents was not timed separately", "Partial"),
    "NF-04": ("Two-client browser test on localhost", "Delivery check passed in Chromium, Firefox and WebKit; intermittent slowness seen on WebKit in an earlier run", "Partial"),
    "NF-05": ("Ten-question assistant benchmark, local model", "Nine of ten answered within 3 s; a model-written reply took 60 to 80 s. A friendly message is shown on timeout", "Fail"),
    "NF-06": ("Not measured: the system is not deployed", "Not measured", "Blocked"),
    "NF-07": ("Not performed on the current data", "No restore drill; scheduled daily backup is not configured", "Blocked"),
    "NF-08": ("Automated tests with the model and e-mail unavailable", "Core functions keep working", "Pass"),
    "NF-09": ("Not measurable: no labelled genuine and forged documents exist", "Not measured", "Blocked"),
    "NF-10": ("Hold-out evaluation on synthetic data", "F1 0.812 on 600 synthetic rows; an always-positive baseline scores 0.817", "Partial"),
    "NF-11": ("Pilot study not carried out", "Not measured", "Blocked"),
    "NF-12": ("Timed pilot not carried out", "Not measured", "Blocked"),
    "NF-13": ("Configuration review; no deployed host", "TLS is configured for Nginx; not verified on a public endpoint", "Blocked"),
    "NF-14": ("Automated authorisation matrix over the API routes", "Unauthorised and unauthenticated requests are refused", "Pass"),
    "NF-15": ("Automated storage tests", "Files are AES-GCM encrypted in storage; CNIC is encrypted; access is role checked", "Pass"),
    "NF-16": ("Automated input, CSRF and token tests; no OWASP ZAP scan", "Security tests pass; a ZAP scan has not been run", "Partial"),
    "NF-17": ("Automated deletion tests", "Documents and CNIC data are removed by the deletion job", "Pass"),
    "NF-18": ("Usability test not carried out", "Not measured", "Blocked"),
    "NF-19": ("Screen review during development", "Scores, tiers and probability carry labels or tooltips; no independent review", "Partial"),
    "NF-20": ("Automated accessibility scan in light and dark themes", "The automated scans pass for public, business, investor and admin pages; no manual screen-reader test", "Partial"),
    "NF-21": ("Code review; coverage tool not configured", "Separate backend packages exist; line coverage was not measured", "Partial"),
    "NF-22": ("Automated check of the OpenAPI description", "Every catalogued endpoint is registered", "Pass"),
    "NF-23": ("API concurrency test on the development PC", "10 and 50 concurrent requests without error; 100 gave 83 to 89 errors in 300 (DEF-012)", "Fail"),
}
NFR_STATUS = {"Pass": "Met (measured)", "Partial": "Partly met", "Fail": "Not met", "Blocked": "Not measured"}

FR_PATH = {
    1: "backend/app/auth, security; src/app/(auth)", 2: "backend/app/businesses; src/app/(platform)/dashboard",
    3: "backend/app/investors, engagement; src/app/(platform)/dashboard", 4: "backend/app/verification; src/app/(platform)/dashboard",
    5: "backend/app/recommendation", 6: "backend/app/ranking", 7: "backend/app/search", 8: "backend/app/messaging; src/lib/e2e.ts",
    9: "backend/app/analytics, assistant, assessment", 10: "backend/app/visualization; src/components", 11: "backend/app/reviews",
    12: "backend/app/admin, notifications, jobs",
}
NFR_PATH = {"P": "backend/app; nginx", "R": "docker-compose.yml; backend/app/jobs", "A": "backend/app; backend/ml",
            "S": "backend/app/security, auth", "PR": "backend/app/storage, verification", "U": "src/app; src/components",
            "M": "backend/app", "SC": "backend/app/database; docker-compose.yml"}


def text_of(tc):
    return "".join(t.text or "" for t in tc.iter(qn("w:t"))).strip()


def automated(pattern, note="", partial=""):
    passed, failed = ev.find(pattern)
    if failed:
        return f"{failed} of {passed + failed} automated checks failed", "Fail"
    if not passed:
        raise SystemExit(f"no automated test matches {pattern!r}")
    words = f"{passed} automated check{'s' if passed > 1 else ''} passed"
    if note:
        words = f"{note}; {words}"
    if partial:
        return f"{words}. {partial}", "Partial"
    return words, "Pass"


def widths(d, table, inches):
    """Set the column widths of an existing table."""
    tbl = d.T[table]
    for g, w in zip(tbl.find(qn("w:tblGrid")).findall(qn("w:gridCol")), inches):
        g.set(qn("w:w"), str(int(w * 1440)))
    for tr in tbl.findall(qn("w:tr")):
        for tc, w in zip(tr.findall(qn("w:tc")), inches):
            tw = tc.find(qn("w:tcPr") + "/" + qn("w:tcW"))
            if tw is not None:
                tw.set(qn("w:w"), str(int(w * 1440)))
                tw.set(qn("w:type"), "dxa")


def fill(d, table, results):
    """Write actual result and verdict into the last two cells of each listed row. Returns verdict counts."""
    counts = {"Pass": 0, "Fail": 0, "Partial": 0, "Blocked": 0}
    seen = set()
    for tr in d.T[table].findall(qn("w:tr")):
        tcs = tr.findall(qn("w:tc"))
        key = text_of(tcs[0])
        if key in results:
            actual, verdict = results[key]
            d.cell_text(tcs[-2], actual)
            d.cell_text(tcs[-1], verdict)
            counts[verdict] += 1
            seen.add(key)
    if seen != set(results):
        raise SystemExit(f"table {table}: rows not found: {sorted(set(results) - seen)}")
    return counts


def apply(d, ctx):
    P = d.set
    P(493, "Unit behaviour is checked by automated tests written with pytest (backend) and Vitest (frontend). The actual results below are counted from verification run " + ev.RUN_ID + " on 29-30 December 2026.")
    P(497, "Functional tests cover every functional requirement at least once. They are automated: API tests against SQLite and PostgreSQL and browser tests with Playwright in Chromium, Firefox and WebKit. A test case passes when every matching automated check passed in every suite that ran it.")
    P(505, "Integration tests exercise the interfaces between modules, services, databases and external components, including the failure of an external component. They run on a local Docker Compose stack with seeded synthetic data.")
    P(509, "Each non-functional requirement of Section 3.4 has one check. No staging server was available, so the method column records what was actually done. Measurements were taken on a laptop with an Intel Core i7-7600U processor, 8 GB of RAM and Windows 10 with Docker Desktop; they do not predict performance on server hardware.")

    for table in (100, 101, 102, 103):
        widths(d, table, [0.6, 1.25, 1.2, 1.3, 1.55, 0.6])
    widths(d, 104, [0.55, 0.65, 1.35, 1.45, 1.75, 0.75])
    totals = {}
    totals["Unit"] = fill(d, 100, {k: automated(p, n, why) for k, (p, n, why) in UT.items()})
    totals["Functional"] = fill(d, 101, {k: automated(p, partial=("Speed target for model-written replies is not met." if k == "FT-34" else ""))
                                          for k, p in FT.items()})
    totals["Business rules"] = fill(d, 102, {k: automated(p) for k, p in BRT.items()})
    totals["Integration"] = fill(d, 103, {k: automated(p, partial=IT_NOTE.get(k, "")) for k, p in IT.items()})

    nf_counts = {"Pass": 0, "Fail": 0, "Partial": 0, "Blocked": 0}
    for tr in d.T[104].findall(qn("w:tr"))[1:]:
        tcs = tr.findall(qn("w:tc"))
        method, observed, verdict = NF[text_of(tcs[0])]
        d.cell_text(tcs[2], method)
        d.cell_text(tcs[4], observed)
        d.cell_text(tcs[5], verdict)
        nf_counts[verdict] += 1
    totals["Non-functional"] = nf_counts

    rows, total = [], {"Pass": 0, "Fail": 0, "Partial": 0, "Blocked": 0}
    for name, c in totals.items():
        planned = sum(c.values())
        for k in total:
            total[k] += c[k]
        rows.append((name, planned, c))
    rows.append(("Total", sum(total.values()), total))
    for tr, (name, planned, c) in zip(d.T[105].findall(qn("w:tr"))[1:], rows):
        executed = planned - c["Blocked"]
        decided = c["Pass"] + c["Fail"]
        for tc, v in zip(tr.findall(qn("w:tc")), [name, planned, executed, c["Pass"], c["Fail"], c["Blocked"],
                                                   f"{100 * c['Pass'] / decided:.1f}%" if decided else "n/a"]):
            d.cell_text(tc, str(v))
    ctx["case_totals"] = {n: (p, c) for n, p, c in rows}
    part = total["Partial"]
    P(513, f"Table 6.6 summarises the planned test cases. Executed counts include {part} cases marked Partial, where the automated part passed but the expected result was not fully shown. Pass rate is Passed / (Passed + Failed). The automated suites behind these cases ran far more individual tests; their counts are given in Section 8.3.")

    d.rows(106, [
        ("D001 to D011", "Eleven defects found by the audit of 28 December: input values that caused server errors or were wrongly stored, one lost administrator decision, chart labelling and lost search state", "Medium to High", "Field, scope and browser tests", "Fixed", "Regression tests pass in this run"),
        ("DEF-012", "Database connection pool (5 plus 10 overflow) is exhausted at 100 concurrent requests; requests wait 30 s and return HTTP 500", "High", "NF-01, NF-23", "Open", "Size the pool and measure again"),
        ("DEF-013", ctx["scroll"]["description"], "Low", "e2e 12-investor-journey (Chromium)", ctx["scroll"]["status"], ctx["scroll"]["resolution"]),
        ("DEF-014", "A reply written by the local language model takes 60 to 80 s on the test PC", "Medium", "NF-05, FT-34", "Open", "Faster hardware, a smaller model or an external API"),
        ("DEF-015", "Chat delivery was slow on WebKit in one earlier run on the test PC", "Low", "NF-04", "Not reproduced in this run", "Repeat on real Safari and faster hardware"),
    ])

    P(519, "The matrix traces every functional and non-functional requirement to its source, design element, implementation path and test case. Paths are those of the repository. Status records what the latest verification run showed.")
    status = {}
    for tr in d.T[107].findall(qn("w:tr"))[1:]:
        tcs = tr.findall(qn("w:tc"))
        rid = text_of(tcs[0])
        m = re.match(r"FR-(\d+)\.(\d+)", rid)
        if m:
            word = "Implemented, verified"
            if rid in ("FR-9.1",):
                word = "Implemented; model trained on synthetic data"
            if rid == "FR-9.7":
                word = "Implemented; speed target partly met"
            d.cell_text(tcs[3], FR_PATH[int(m.group(1))])
            if m.group(1) == "7":
                d.cell_text(tcs[2], text_of(tcs[2]).replace("full-text indexes (Section 4.4)", "search queries (Section 4.4)"))
        else:
            prefix = re.match(r"NFR-([A-Z]+)", rid).group(1)
            case = text_of(tcs[4]).split(",")[0].strip()
            word = NFR_STATUS[NF[case][2]]
            d.cell_text(tcs[3], NFR_PATH[prefix])
        d.cell_text(tcs[5], word)
        status[rid] = word
    pattern = d.T[107].findall(qn("w:tr"))[-1]
    for fr in ev.NEW_FR_TESTS:
        import copy
        new = copy.deepcopy(pattern)
        for tc, v in zip(new.findall(qn("w:tc")), [fr, "Added during implementation", "Chapter 4 design", FR_PATH[int(fr[3:].split(".")[0])],
                                                   "Automated tests (Section 8.2)", "Implemented, verified"]):
            d.cell_text(tc, v)
        # placed after the last requirement of the same module
        module = fr.split(".")[0] + "."
        anchor = [tr for tr in d.T[107].findall(qn("w:tr")) if text_of(tr.findall(qn("w:tc"))[0]).startswith(module)][-1]
        anchor.addnext(new)

    P(523, "Venture Bridge is implemented as a web application covering all twelve modules: 67 functional requirements, 17 business rules and 23 quality requirements. The functional requirements are implemented and pass their automated tests. Several quality targets are not yet shown: document-verification accuracy, the pilot-study targets and availability were not measured, and two targets (assistant reply time and 100 concurrent users) are not met on the test hardware.")
    P(525, "Table 6.9 states how far each project objective has been achieved.")
    for key, result in [("BO-1", "Not measured: no pilot study"), ("BO-2", "Not measured: no timed pilot"),
                        ("BO-3", "Not measured: no labelled genuine and forged documents"),
                        ("BO-4", "F1 0.812 on synthetic data only; not above an always-positive baseline (0.817)"),
                        ("BO-5", "Dashboards delivered and pass automated accessibility scans; no usability study"),
                        ("BO-6", "Met in function: override, audit log and alerts pass their tests")]:
        for tr in d.T[108].findall(qn("w:tr")):
            tcs = tr.findall(qn("w:tc"))
            if text_of(tcs[0]) == key:
                d.cell_text(tcs[-1], result)

    for i, t in {
        529: "• Document checking reads uploaded copies with OCR; it cannot prove a document is genuine and is not confirmed by SECP, FBR, NADRA or a bank.",
        530: "• The funding model is trained on synthetic data, so its accuracy for real businesses is unknown.",
        531: "• Recommendations depend on the sector and interest text entered by users; match quality has not been measured against real investor choices.",
        532: "• The local language model is slow on the test PC, and the assistant can make statements in words that its figure checks cannot catch.",
        533: "• The product is web-only and English-only, processes no payments and has not been deployed publicly.",
        534: "• Trust Score, tier and risk weights are design choices that have not been validated with real outcomes. The server does not yet meet the 100 concurrent user target.",
        536: "• Fix the database connection pool and repeat the load test; deploy to a server with HTTPS, monitoring and scheduled backups.",
        537: "• Collect consented, labelled outcome and document data, then retrain and evaluate the models on real data.",
        538: "• Verification against SECP and FBR records when authorised interfaces become available.",
        539: "• A pilot study with investors to measure BO-1, BO-2 and usability.",
        540: "• Urdu language support and native mobile applications.",
        541: "• Image-forensics checks for tampered documents and a virtual data room for due diligence.",
        542: "• Escrow or payment integration, with the required regulatory compliance.",
        543: "Chapter Summary. This chapter reported the unit, functional, business-rule, integration and non-functional test cases with their actual results, the defect log, the traceability matrix and the status of the project objectives. Chapters 7 and 8 show the delivered interface and the detailed results.",
    }.items():
        P(i, t)
