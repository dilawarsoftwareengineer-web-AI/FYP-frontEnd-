"""V3-C: run the extractor on the annual reports and score it against independently compiled figures.

Usage (from the repository root):  python ml_pakistan/documents.py   (after preprocess.py)

FY2020 reports are the development set (the rules were written while looking at them). All other
reports are the test set and were not used to adjust the rules.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.assessment import extraction  # noqa: E402
import baseline_extractor  # noqa: E402

DOCS = ROOT / "data/documents"
FINANCIAL = ROOT / "data/processed/financial_data"
OUT = ROOT / "data/processed/annual_report_data"
EVAL = ROOT / "backend/ml/artifacts/v3/document_intelligence"
TOLERANCE = 0.01  # the State Bank series is rounded to millions
FIELDS = ["company", "reporting_year", "document_type", "metric", "value", "currency", "unit", "document", "page",
          "method", "confidence", "verification_status"]


def references() -> dict:
    """(symbol, fiscal year, item) -> accepted values in rupees, from the two structured sources."""
    out: dict = {}
    panel = pd.read_csv(FINANCIAL / "psx_panel.csv")
    for row in panel.itertuples():
        for item, value in (("revenue", row.sales), ("profit_before_tax", row.profit_before_tax),
                            ("profit_after_tax", row.profit_after_tax), ("total_assets", row.total_assets),
                            ("total_equity", row.equity)):
            if pd.notna(value) and value:
                out.setdefault((row.symbol, int(row.fiscal_year), item), []).append(float(value))
    other = pd.read_csv(FINANCIAL / "company_years.csv")
    for row in other.itertuples():
        for item, column in (("revenue", "revenue"), ("gross_profit", "gross_profit"),
                             ("profit_after_tax", "profit_after_tax"), ("total_assets", "total_assets"),
                             ("total_equity", "equity")):
            value = getattr(row, column)
            if pd.notna(value) and value:
                out.setdefault((row.symbol, int(row.fiscal_year), item), []).append(float(value))
    return out


def matches(value: float, expected: list[float]) -> bool:
    return any(abs(abs(value) - abs(e)) <= max(TOLERANCE * abs(e), 500_000) for e in expected)


def summarise(rows: list[dict]) -> dict:
    if not rows:
        return {"reference_values": 0}
    t = pd.DataFrame(rows)
    hit = t[t["found"]]
    return {"documents": int(t["file"].nunique()), "reference_values": int(len(t)), "found": int(len(hit)),
            "correct": int(t["correct"].sum()), "field_coverage": round(float(t["found"].mean()), 3),
            "precision": round(float(hit["correct"].mean()), 3) if len(hit) else None,
            "recall": round(float(t["correct"].mean()), 3),
            "median_relative_error_of_found": round(float(((hit["extracted"].abs() - hit["expected"].abs()).abs()
                                                           / hit["expected"].abs()).median()), 4) if len(hit) else None,
            "by_item": {k: f"{int(g['correct'].sum())}/{len(g)}" for k, g in t.groupby("line_item")}}


def score(figures: dict, symbol: str, year: str, name: str, truth: dict) -> list[dict]:
    rows = []
    for item in extraction.ITEMS:
        figure = figures.get(item)
        for column, fiscal in (("value", int(year)), ("previous", int(year) - 1)):
            expected = truth.get((symbol, fiscal, item))
            if not expected:
                continue
            closest = min(expected, key=lambda e: abs(abs(figure[column]) - abs(e))) if figure else expected[0]
            rows.append({"file": name, "split": "development" if year == "2020" else "test", "line_item": item,
                         "fiscal_year": fiscal, "found": figure is not None,
                         "extracted": figure[column] if figure else None, "expected": closest,
                         "correct": bool(figure and matches(figure[column], expected))})
    return rows


def main() -> None:
    for d in (DOCS / "extracted_text", DOCS / "extracted_tables", OUT, EVAL):
        d.mkdir(parents=True, exist_ok=True)
    truth = references()
    scores, baseline, fields, failures = [], [], [], []
    paths = sorted((DOCS / "original_pdfs").glob("*.pdf"))
    for path in paths:
        symbol, year = path.stem.rsplit("_", 1)
        try:
            result = extraction.extract(path.read_bytes())
        except Exception as e:  # noqa: BLE001 - one broken file must not stop the rest
            failures.append({"file": path.name, "error": type(e).__name__})
            continue
        (DOCS / "extracted_text" / f"{path.stem}.txt").write_text("\n\f\n".join(result["texts"]), encoding="utf-8")
        figures = result["figures"]
        scores += score(figures, symbol, year, path.name, truth)
        baseline += score(baseline_extractor.extract(result["texts"]), symbol, year, path.name, truth)
        for item, figure in figures.items():
            for column, fiscal in (("value", int(year)), ("previous", int(year) - 1)):
                expected = truth.get((symbol, fiscal, item))
                fields.append({"company": symbol, "reporting_year": fiscal, "document_type": "annual report",
                               "metric": item, "value": figure[column], "currency": "PKR", "unit": figure["unit"],
                               "document": path.name, "page": figure["page"], "method": figure["method"],
                               "confidence": figure["confidence"],
                               "verification_status": ("not verifiable" if not expected else
                                                       "matches a structured source" if matches(figure[column], expected)
                                                       else "differs from structured sources")})
        print(path.name, result["pages"], "pages,", len(figures), "of", len(extraction.ITEMS), "figures", flush=True)

    with (OUT / "document_fields.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(fields)
    pd.DataFrame(scores).to_csv(DOCS / "extracted_tables" / "extraction_scores.csv", index=False)
    summary = {"version": extraction.VERSION, "method": "rules on the PDF text layer; no OCR, nothing trained",
               "tolerance": TOLERANCE, "documents": len(paths), "processed": len(paths) - len(failures),
               "failures": failures, "development_2020": summarise([s for s in scores if s["split"] == "development"]),
               "test_other_years": summarise([s for s in scores if s["split"] == "test"]),
               "baseline_development_2020": summarise([s for s in baseline if s["split"] == "development"]),
               "baseline_test_other_years": summarise([s for s in baseline if s["split"] == "test"])}
    (EVAL / "evaluation.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
