"""Scope status appendix, the audit workbooks and notes, and copies of the evidence.  Usage: python make_deliverables.py"""
import copy
import csv
import json
import re
import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import evidence as ev

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]
AUDIT = OUT / "07_Documentation_Audit"
ROOT = ev.ROOT
matrix = ev.matrix()
MODULES = ["User Authentication and Role Management", "Business Profile Management", "Investor Profile Management",
           "Document Verification System", "AI-Based Recommendation System", "Tier-Based Ranking System",
           "Search and Filtering System", "Investor-Business Interaction (Secure Chat)", "AI Predictive Analytics",
           "Data Visualisation", "Rating and Review System", "Admin Panel"]
NOTES = {1: "", 4: "Document-based checking only; no SECP, FBR, NADRA or bank confirmation. EasyOCR optional, not installed.",
         5: "Match relevance not measured.", 8: "Delivery checked on localhost.",
         9: "Model trained on synthetic data; assistant replies written by the local model are slow."}

# ---------------------------------------------------------------- Scope document
scope_src = Path("E:/fyp/Venture_Bridge_Scope_Document_v1.1.docx")
shutil.copy2(scope_src, OUT / "01_Original_Backup" / scope_src.name)
doc = Document(scope_src)
heading = next(p for p in doc.paragraphs if p.text.strip() == "Appendix A")
body_par = next(p for p in doc.paragraphs if p.text.startswith("The purpose of this document"))
end = doc.element.body.find("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sectPr")


def add(template, text, page_break=False):
    new = copy.deepcopy(template._p)
    end.addprevious(new)
    from docx.text.paragraph import Paragraph
    p = Paragraph(new, template._parent)
    for r in list(p.runs)[1:]:
        r._r.getparent().remove(r._r)
    run = p.runs[0] if p.runs else p.add_run()
    run.text = text
    if page_break:
        p.paragraph_format.page_break_before = True
    return p


def table(rows, widths):
    new = doc.add_table(rows=0, cols=len(rows[0]))
    # same borders and settings as the tables already in the document
    new._tbl.replace(new._tbl.tblPr, copy.deepcopy(doc.tables[0]._tbl.tblPr))
    for n, row in enumerate(rows):
        cells = new.add_row().cells
        for c, v, w in zip(cells, row, widths):
            c.text = str(v)
            c.width = int(w * 914400)
            if n == 0:
                c.paragraphs[0].runs[0].bold = True
    end.addprevious(new._tbl)


add(heading, "Appendix B: Implementation Status at 30 December 2026", page_break=True)
add(body_par, "This appendix was added after the proposal was approved. It reports what has been built and does not change the approved scope, objectives or plan in the pages above. Details and evidence are in the updated SRS/SDS document.")
table([["Module", "Name", "Status", "Note"]] + [[f"M-{i}", n, "Implemented", NOTES.get(i, "")] for i, n in enumerate(MODULES, 1)], [0.6, 2.0, 1.0, 2.6])
add(body_par, "Objectives:")
table([["Objective", "Status on 30 December 2026"],
       ["BO-1", "Not measured: no pilot study"], ["BO-2", "Not measured: no timed study"],
       ["BO-3", "Not measured: no labelled genuine and forged documents"],
       ["BO-4", "F1 0.812 on synthetic data only; not above the always-positive baseline of 0.817"],
       ["BO-5", "Interface delivered; no usability study"], ["BO-6", "Implemented and covered by automated tests"],
       ["BO-7", "Fundability Diagnostic Report implemented and covered by automated tests"]], [1.0, 5.2])
(OUT / "02_Updated_Documents").mkdir(exist_ok=True)
doc.save(OUT / "02_Updated_Documents" / "VentureBridge_Scope_Updated.docx")


# ---------------------------------------------------------------- workbooks
def book(path, sheets):
    wb = Workbook()
    wb.remove(wb.active)
    for title, rows, widths in sheets:
        ws = wb.create_sheet(title)
        for row in rows:
            ws.append(row)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F4E79")
        for row in ws.iter_rows():
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = ws.dimensions
    wb.save(path)


# read the requirement tables back from the updated SRS
srs = Document(OUT / "02_Updated_Documents" / "VentureBridge_SRS_SDS_Updated.docx")
frs = {}
for t in srs.tables:
    if len(t.rows) > 2 and t.rows[1].cells[0].text.strip() == "Identifier" and t.rows[1].cells[1].text.startswith("FR-"):
        v = {r.cells[0].text.strip(): r.cells[-1].text.strip() for r in t.rows}
        frs[v["Identifier"]] = v
assert len(frs) == 67, len(frs)


def fr_key(fr):
    return tuple(map(int, fr[3:].split(".")))


trace = [["Requirement", "Module", "Title", "Acceptance criteria", "Origin", "Implementation status", "Tests", "Run result"]]
status_rows = [["Requirement", "Module", "Title", "Approved in SRS 1.0", "Implementation", "Note"]]
for fr in sorted(frs, key=fr_key):
    v = frs[fr]
    m, n = fr_key(fr)
    added = fr in ev.NEW_FR_TESTS
    if added:
        tests, result = f"pattern: {ev.NEW_FR_TESTS[fr]}", f"{ev.find(ev.NEW_FR_TESTS[fr])[0]} passed"
    elif fr in ("FR-9.7", "FR-9.8"):
        tests, result = "test_assistant, W21, br15, redaction", f"{ev.find(r'test_assistant|W21|br15_|redaction')[0]} passed"
    else:
        row = matrix[f"M{m:02d}-FE{n:02d}"]
        tests, result = row["tests"], row["evidence"]
    trace.append([fr, f"M-{m}", v["Title"], v["Acceptance Criteria"], "Added during implementation" if added else "SRS 1.0", v["Implementation Status"], tests, result])
    part = "Partial" if fr == "FR-9.7" else "Implemented"
    note = {"FR-9.1": "Synthetic training data", "FR-9.7": "3 s first-word target missed for model-written replies", "FR-4.2": "EasyOCR not installed"}.get(fr, "")
    status_rows.append([fr, f"M-{m}", v["Title"], "No (added)" if added else "Yes", part, note])
widths = [13, 8, 34, 60, 22, 48, 60, 18]
book(AUDIT / "Requirements_Traceability.xlsx", [("Functional", trace, widths),
     ("Non-functional", [["Requirement", "Method", "Observed", "Result"]] , [14, 50, 80, 12])])
import edit_part3  # noqa: E402  (the NF results used in Chapter 6)
from openpyxl import load_workbook  # noqa: E402
wb = load_workbook(AUDIT / "Requirements_Traceability.xlsx")
for i, (key, (method, observed, verdict)) in enumerate(sorted(edit_part3.NF.items()), 1):
    nfr = next(t for t in srs.tables if t.rows[0].cells[0].text.strip().startswith("NF test"))
    req = next(r.cells[1].text for r in nfr.rows if r.cells[0].text.strip() == key)
    wb["Non-functional"].append([req, method, observed, verdict])
wb.save(AUDIT / "Requirements_Traceability.xlsx")
partial = sum(r[4] == "Partial" for r in status_rows[1:])
book(AUDIT / "Implementation_Status.xlsx", [
    ("Requirements", status_rows, [13, 8, 40, 20, 16, 55]),
    ("Summary", [["Measure", "Value"], ["Functional requirements", len(frs)], ["Fully implemented", len(frs) - partial],
                 ["Partially implemented", partial], ["Added during implementation", len(ev.NEW_FR_TESTS)],
                 ["Implementation coverage (fully / applicable)", f"{100 * (len(frs) - partial) / len(frs):.1f}%"],
                 ["Requirement design coverage (with tests / applicable)", "100.0%"]], [52, 14])])

run = json.loads((ev.RUN / "run.json").read_text(encoding="utf-8"))
suite_rows = [["Suite", "Passed", "Failed", "Skipped", "Seconds"]]
for s in run["suites"]:
    c = s.get("counts") or s
    suite_rows.append([s["name"], c.get("passed"), c.get("failed"), c.get("skipped"), s.get("seconds")])
register = [["ID", "Claim in the documents", "Kind of evidence", "Source", "Conditions and limits"],
    ["E01", "Automated test counts per suite", "Measured", f".verify/{ev.RUN_ID} (run.json, JUnit)", "Revision 78b00da; synthetic data"],
    ["E02", "70 of 78 tracked identifiers verified", "Measured", "docs/testing/VERIFICATION_SUMMARY.md", "Script's own identifier list"],
    ["E03", "Scroll check failed once, then passed 5 of 5", "Measured", ".verify/rerun-scroll-030618", "Chromium only"],
    ["E04", "API latency and concurrency", "Measured", "06_Testing_Evidence/api_performance.json", "Laptop, Docker, seeded data, another stack running"],
    ["E05", "Backend CPU and memory", "Measured", "06_Testing_Evidence/resources_*.txt", "SQLite run only"],
    ["E06", "V1 model metrics and baseline", "Experimental, synthetic", "backend/ml/artifacts/comparison_v1.json, evaluation_v1.json", "Not real funding outcomes"],
    ["E07", "V2 model metrics", "Experimental, real US data", "backend/ml/artifacts/funding_model_v2.metrics.json", "Different target and population from V1"],
    ["E08", "V3 component results", "Experimental", "backend/ml/artifacts/v3", "Funding prediction not trainable"],
    ["E09", "Recommendation timing for 1,000 profiles", "Measured, synthetic", "backend/tests/intelligence/recommendation_perf.json", "SQLite"],
    ["E10", "OCR rules and vision model on 19 pages", "Measured, invented pages", "docs/implementation/QWEN_EVALUATION.md", "Not accuracy on real documents"],
    ["E11", "OCR field accuracy 41/48", "Earlier measurement", "docs/implementation and ml/ocr_evaluation.py", "Not repeated for this revision"],
    ["E12", "Assistant benchmark (10 questions)", "Measured 27 December", "docs/implementation/AI_ASSISTANT_PERFORMANCE.md", "One PC, local model; not repeated"],
    ["E13", "Screenshots", "Captured 30 December", "04_Screenshots", "Fictitious [DEMO] records"],
    ["E14", "Database tables and REST routes", "Generated from code", "07_Documentation_Audit/tools/schema.json, api.json", "Revision 78b00da"],
]
book(AUDIT / "Results_Evidence_Register.xlsx", [("Evidence", register, [6, 48, 26, 58, 46]), ("Test run", suite_rows, [24, 10, 10, 10, 10])])

# ---------------------------------------------------------------- evidence and screenshot copies
ev_dir = OUT / "06_Testing_Evidence"
for name in ("VERIFICATION_SUMMARY.md", "REQUIREMENTS_MATRIX.csv", "DEFECT_LOG.md"):
    shutil.copy2(ROOT / "docs" / "testing" / name, ev_dir / name)
with open(ev_dir / "test_suite_results.csv", "w", newline="", encoding="utf-8") as fh:
    csv.writer(fh).writerows(suite_rows)
(ev_dir / "scroll_rerun.txt").write_text(
    "Chromium, e2e/specs/12-investor-journey.spec.ts 'search, sort and scroll survive opening a business and going back'\n"
    "Full run 20261229T201501Z: failed once (scroll position off by 374 px, limit 80).\n"
    "Repeat run rerun-scroll-030618 with --repeat-each=5: 5 passed.\n", encoding="utf-8")
shots = OUT / "04_Screenshots"
(shots / "AI_and_Verification").mkdir(exist_ok=True)
for rel in ["Business_Portal/business_verification_centre", "Business_Portal/pending_pending_verification_upload", "Business_Portal/business_analytics",
            "Business_Portal/business_assistant", "Investor_Portal/investor_match_explanation", "Investor_Portal/investor_business_ai_insights",
            "Investor_Portal/investor_business_verification", "Admin_Portal/admin_verification_queue", "Admin_Portal/admin_review_evidence",
            "Admin_Portal/admin_document_preview", "Admin_Portal/admin_models", "Admin_Portal/admin_fbr_atl"]:
    shutil.copy2(shots / f"{rel}.png", shots / "AI_and_Verification" / f"{Path(rel).name}.png")
print("ok")
