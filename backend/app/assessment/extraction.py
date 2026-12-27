"""V3 document intelligence: key figures from the text layer of Pakistani financial statements.

Rule-based (no trained model, no OCR). Statement pages are recognised by their content, unconsolidated
statements are preferred, and every figure keeps its page, source line and a confidence level.
"""
from __future__ import annotations

import io
import re
import threading
from collections import Counter

VERSION = "v3-doc-2"
MAX_PAGES = 700
ITEMS = ("revenue", "gross_profit", "profit_before_tax", "profit_after_tax", "total_assets", "total_equity")

# pdfium is not thread-safe
_pdf_lock = threading.Lock()

AMOUNT = re.compile(r"\(\s*\d{1,3}(?:,\d{3})+\s*\)|\d{1,3}(?:,\d{3})+|\(\s*\d+\s*\)|(?<![\d.,])\d+(?![\d.,%])")
UNITS = [
    (1_000_000, r"(rupees|rs\.?|pkr)\s*(in\s*)?['‘’`(]*\s*(million|mn\b|m\b)|in millions?\b"),
    (1_000, r"(rupees|rs\.?|pkr)\s*(in\s*)?['‘’`(]*\s*(thousand|000)|in thousands?\b|['‘’`]000"),
]
PROFIT = r"(?:\(?loss\)?\s*/\s*)?\(?(?:profit|loss)\)?(?:\s*/\s*\(?loss\)?)?"
LABELS = {
    "revenue": r"(?:net )?(?:revenue|sales|turnover)(?: from contracts with customers)?(?: *[-–] *(?:net|gross))?",
    "gross_profit": r"gross (?:profit|\(?loss\)?)(?: */ *\(?loss\)?)?",
    "profit_before_tax": PROFIT + r" before (?:income )?(?:tax(?:ation)?|levy|levies and (?:income )?tax(?:ation)?)",
    "profit_after_tax": rf"(?:net )?{PROFIT} (?:after (?:income )?tax(?:ation)?|for the (?:year|period))",
    "total_assets": r"total (?:assets|equity and liabilities|liabilities and equity)",
    "total_equity": r"(?:total (?:shareholders['’ ]*)?equity(?! and)|equity and reserves|shareholders['’ ]*(?:equity|funds))",
}


def page_texts(data: bytes) -> list[str]:
    import pypdfium2 as pdfium

    with _pdf_lock:
        pdf = pdfium.PdfDocument(io.BytesIO(data))
        try:
            texts = []
            for i in range(min(len(pdf), MAX_PAGES)):
                page = pdf[i]
                textpage = page.get_textpage()
                texts.append(textpage.get_text_bounded())
                textpage.close()
                page.close()
            return texts
        finally:
            pdf.close()


def unit_of(text: str) -> int | None:
    low = text.lower()
    return next((scale for scale, pattern in UNITS if re.search(pattern, low)), None)


def statement_kind(text: str) -> str | None:
    """'position' (balance sheet), 'profit' (profit or loss) or None; judged by content, not by title."""
    low = " ".join(text.lower().split())
    if re.search(r"horizontal|vertical analysis|six years|financial ratios|auditor['’]?s? report|analysis of", low):
        return None
    lines = [len(re.findall(r"\d{1,3}(?:,\d{3})+", line)) for line in text.splitlines()]
    rows = [n for n in lines if n]
    if len(rows) < 6 or sorted(rows)[len(rows) // 2] >= 4:  # too few figures, or a multi-year summary table
        return None
    if re.search(r"financial instruments|fair value hierarchy|maturity", low):
        return None
    if re.search(r"earnings ?/? ?\(?(loss)?\)? per share|per share - basic", low) and re.search(r"taxation|income tax", low):
        return "profit"
    if ("current assets" in low and ("non-current" in low or "non current" in low)) or "equity and liabilities" in low \
            or ("share capital" in low and ("current liabilities" in low or "represented by" in low)) \
            or ("statement of financial position" in low[:200] and "as at" in low[:300] and "liabilities" in low):
        return "position"
    return None


def amounts(text: str) -> list[float]:
    out = []
    for token in AMOUNT.findall(text):
        value = float(re.sub(r"[(),\s]", "", token))
        out.append(-value if token.startswith("(") else value)
    return out


def two_columns(values: list[float]) -> tuple[float, float] | None:
    """This year and last year; a leading small integer is a note number."""
    if len(values) >= 3 and abs(values[0]) < 100:
        values = values[1:]
    return (values[0], values[1]) if len(values) >= 2 else None


def candidates(texts: list[str]) -> list[dict]:
    kinds = [statement_kind(t) for t in texts]
    declared = Counter(u for t, k in zip(texts, kinds) if k and (u := unit_of(t)))
    declared = declared or Counter(u for u in map(unit_of, texts) if u)
    default_unit = declared.most_common(1)[0][0] if declared else 1
    found = []
    for number, text in enumerate(texts, start=1):
        kind = kinds[number - 1]
        if kind is None:
            continue
        low = text.lower()
        common = {"page": number, "unit": unit_of(text) or default_unit, "statement": kind,
                  "consolidated": bool(re.search(r"(?<!un)consolidated", low))}
        largest = None
        in_equity = False
        for line in text.splitlines():
            clean = " ".join(line.split())
            lowered = clean.lower()
            if kind == "position" and "share capital" in lowered:
                in_equity = True
            if kind == "position" and re.fullmatch(r"[\d,() ]+", clean):
                pair = two_columns(amounts(clean))
                if pair and (largest is None or pair[0] > largest[0][0]):
                    largest = (pair, clean)
                if pair and in_equity and min(map(abs, pair)) >= 100:
                    in_equity = False
                    found.append({**common, "line_item": "total_equity", "value": pair[0], "previous": pair[1],
                                  "line": clean, "method": "subtotal of share capital and reserves"})
            for item, pattern in LABELS.items():
                expected = "position" if item.startswith("total_") else "profit"
                if expected != kind:
                    continue
                m = re.match(pattern + r"\b", lowered)
                if m:
                    pair = two_columns(amounts(clean[m.end():]))
                    if pair and max(map(abs, pair)) >= 100:
                        found.append({**common, "line_item": item, "value": pair[0], "previous": pair[1],
                                      "line": clean, "method": "labelled line"})
        # the balance-sheet total is usually printed without a label
        if largest and abs(largest[0][0]) >= 100:
            found.append({**common, "line_item": "total_assets", "value": largest[0][0], "previous": largest[0][1],
                          "line": largest[1], "method": "largest total on the balance sheet"})
    return found


def best(found: list[dict], item: str) -> dict | None:
    """Unconsolidated first, labelled before inferred, then the earliest page."""
    hits = [f for f in found if f["line_item"] == item]
    if not hits:
        return None
    if item == "total_assets":
        pool = [f for f in hits if not f["consolidated"]] or hits
        first = min(f["page"] for f in pool)
        return max((f for f in pool if f["page"] <= first + 1), key=lambda f: (f["method"] == "labelled line", abs(f["value"])))
    return min(hits, key=lambda f: (f["consolidated"], f["page"], f["method"] != "labelled line"))


def extract(data: bytes) -> dict:
    """Figures in rupees with their evidence. Values are read from the document, not verified."""
    texts = page_texts(data)
    found = candidates(texts)
    figures = {}
    for item in ITEMS:
        hit = best(found, item)
        if hit:
            confident = hit["method"] == "labelled line" and unit_of(texts[hit["page"] - 1])
            figures[item] = {"value": hit["value"] * hit["unit"], "previous": hit["previous"] * hit["unit"],
                             "unit": hit["unit"], "page": hit["page"], "line": hit["line"][:200],
                             "method": hit["method"], "confidence": "medium" if confident else "low",
                             "consolidated": hit["consolidated"], "verification": "extracted, not independently verified"}
    return {"version": VERSION, "pages": len(texts), "pages_without_text": sum(len(t.strip()) < 30 for t in texts),
            "statement_pages": sorted({f["page"] for f in found}), "figures": figures,
            "missing": [i for i in ITEMS if i not in figures], "texts": texts, "candidates": found}
