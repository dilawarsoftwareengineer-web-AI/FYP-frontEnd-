"""The first V3 extractor (line matching only), kept so the improved one has a measured baseline."""
from __future__ import annotations

import re

STATEMENT = r"statement of financial position|balance sheet|statement of profit or loss|profit and loss account"
ITEMS = {
    "revenue": r"^(net )?(revenue|sales|turnover)( from contracts with customers)?( - net| - gross)?\b",
    "gross_profit": r"^gross profit\b",
    "profit_before_tax": r"^profit before (income )?(tax|taxation)\b",
    "profit_after_tax": r"^(net )?profit (after (income )?(tax|taxation)|for the (year|period))\b",
    "total_assets": r"^total assets\b",
    "total_equity": r"^total equity\b(?! and)",
}
NUMBER = re.compile(r"\(?-?\d{1,3}(?:,\d{3})+\)?|\(?-?\d+\.\d+\)?|\(?-?\d+\)?")
UNITS = [(1_000_000, r"(rupees|rs\.?|pkr) in (million|mn)\b|in millions?\b"),
         (1_000, r"(rupees|rs\.?|pkr)( in)? [’'(]*(thousand|000)|in thousands?\b|[’']000\)")]


def to_number(token: str) -> float:
    value = float(token.strip("()").replace(",", ""))
    return -value if token.startswith("(") else value


def page_unit(text: str) -> int:
    low = text.lower()
    return next((scale for scale, pattern in UNITS if re.search(pattern, low)), 1)


def figures(line: str, label_end: int) -> list[float]:
    """Numbers after the label; a small leading integer is a note reference, not an amount."""
    tokens = NUMBER.findall(line[label_end:])
    if len(tokens) > 2 and re.fullmatch(r"\d{1,2}(\.\d)?", tokens[0]):
        tokens = tokens[1:]
    return [to_number(t) for t in tokens]


def pick(found: list[dict], item: str) -> dict | None:
    """Prefer a statement page that declares its unit; consolidated statements come last in Pakistani reports."""
    hits = [f for f in found if f["line_item"] == item]
    best = [f for f in hits if f["statement_page"] and f["unit"] > 1] or [f for f in hits if f["statement_page"]] or hits
    return best[-1] if best else None


def extract(texts: list[str]) -> dict:
    """line_item -> (value, previous) in rupees."""
    found = []
    for number, text in enumerate(texts, start=1):
        unit = page_unit(text)
        on_statement = bool(re.search(STATEMENT, text.lower()))
        for line in text.splitlines():
            clean = " ".join(line.split())
            for item, pattern in ITEMS.items():
                m = re.match(pattern, clean.lower())
                if m:
                    values = figures(clean, m.end())
                    if len(values) >= 2 and abs(values[0]) >= 100:
                        found.append({"line_item": item, "page": number, "unit": unit, "value": values[0],
                                      "previous": values[1], "statement_page": on_statement})
    out = {}
    for item in ITEMS:
        hit = pick(found, item)
        if hit:
            out[item] = {"value": hit["value"] * hit["unit"], "previous": hit["previous"] * hit["unit"]}
    return out
