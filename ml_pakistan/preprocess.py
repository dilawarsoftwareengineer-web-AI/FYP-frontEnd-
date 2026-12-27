"""Clean each Pakistani source on its own, record its quality and write the V3 datasets. Raw files are only read.

Usage (from the repository root):  python ml_pakistan/preprocess.py
Writes data/processed/*, data/manifests/pakistan_datasets.json and data/metadata/*.
"""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT, META = ROOT / "data/raw", ROOT / "data/processed", ROOT / "data/metadata"
PANEL = RAW / "research_datasets/zenodo_17429507__PSX Data for Thesis.xlsx"
WASAY = RAW / "psx_financial_statements/wasayijaz_psx-financials.zip"
CENSUS = RAW / "pakistan_startup_census/pakistan-startup-census.csv"
DEALS = RAW / "dropmarkaz_funding/deals.csv"
VERSION = "v3-data-2"
FOLLOW_UP_DAYS = 365
# 0-based columns, identical in the 2019 to 2023 sheets (checked against the header text)
PANEL_COLUMNS = {"symbol": 2, "name": 3, "period_end": 4, "paid_up_capital": 5, "equity": 8, "total_assets": 9,
                 "sales": 10, "financial_charges": 11, "profit_before_tax": 12, "taxation": 13, "profit_after_tax": 14}
MONEY = ["paid_up_capital", "equity", "total_assets", "sales", "financial_charges", "profit_before_tax", "taxation",
         "profit_after_tax"]


def norm_name(name: str) -> str:
    """For matching only; a matching string does not prove the same legal entity."""
    s = re.sub(r"[^a-z0-9 ]", " ", str(name).lower())
    s = re.sub(r"\b(pvt|private|ltd|limited|smc|inc|llc|co|company|the)\b", " ", s)
    return " ".join(s.split())


def describe(df: pd.DataFrame, **extra) -> dict:
    return {"records": int(len(df)), "columns": int(df.shape[1]),
            "missing_percent": {str(c): round(100 * float(v), 1) for c, v in df.isna().mean().items() if v > 0},
            "exact_duplicate_rows": int(df.duplicated().sum()), **extra}


def psx_panel() -> tuple[pd.DataFrame, dict]:
    """Listed companies 2019-2023 (rupees), compiled by a researcher from State Bank of Pakistan tables."""
    book = openpyxl.load_workbook(PANEL, read_only=True, data_only=True)
    rows = []
    for year in range(2019, 2024):
        sheet = list(book[str(year)].iter_rows(values_only=True))
        header = " ".join(str(v) for r in sheet[:6] for v in r[:15] if v).upper()
        for word in ("EQUITY", "ASSETS", "SALES", "FINANCIAL", "BEFORE"):
            if word not in header:
                raise ValueError(f"sheet {year}: unexpected layout")
        for r in sheet:
            symbol = r[PANEL_COLUMNS["symbol"]] if len(r) > 14 else None
            if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9&.-]{2,12}", symbol.strip()) \
                    or not isinstance(r[PANEL_COLUMNS["name"]], str) or symbol.strip() == "SYMBOL":
                continue  # headings, section titles, blank and total rows
            rows.append({"fiscal_year": year, **{k: r[i] for k, i in PANEL_COLUMNS.items()}})
    df = pd.DataFrame(rows)
    df["symbol"] = df["symbol"].str.strip()
    df[MONEY] = df[MONEY].apply(pd.to_numeric, errors="coerce") * 1_000_000
    empty = df[["equity", "total_assets", "sales", "profit_after_tax"]].fillna(0).eq(0).all(axis=1)
    no_assets = ~empty & ~(df["total_assets"] > 0)
    impossible = ~empty & ~no_assets & (df["equity"] > df["total_assets"] * 1.001)
    duplicated = df.duplicated(["symbol", "fiscal_year"]) & ~empty
    kept = df[~(empty | no_assets | impossible | duplicated)].reset_index(drop=True)
    tax_gap = (kept["profit_before_tax"] - kept["taxation"].abs() - kept["profit_after_tax"]).abs()
    tax_gap = np.minimum(tax_gap, (kept["profit_before_tax"] - kept["taxation"] - kept["profit_after_tax"]).abs())
    return kept, describe(
        df, original_records=int(len(df)), rejected_empty=int(empty.sum()), rejected_no_assets=int(no_assets.sum()),
        rejected_equity_above_assets=int(impossible.sum()), rejected_duplicate_company_year=int(duplicated.sum()),
        usable_records=int(len(kept)), companies=int(kept["symbol"].nunique()),
        records_by_year={int(k): int(v) for k, v in kept["fiscal_year"].value_counts().sort_index().items()},
        profit_identity_within_2_percent=round(float((tax_gap <= np.maximum(0.02 * kept["profit_before_tax"].abs(), 2e6)).mean()), 3))


def wasay() -> tuple[pd.DataFrame, dict]:
    facts = pd.read_csv(zipfile.ZipFile(WASAY).open("psx-financials-main/data/facts.csv"))
    annual = facts[facts["period_type"] == "annual"]
    annual = annual.assign(rank=(annual["basis"] == "consolidated").astype(int)).sort_values(
        ["rank", "published_on"], ascending=[True, False])  # unconsolidated first, as in the panel
    annual = annual.drop_duplicates(["symbol", "fiscal_year", "line_item"])
    wide = annual.pivot(index=["symbol", "fiscal_year"], columns="line_item", values="value")
    columns = {"revenue": "revenue", "gross_profit": "gross_profit", "profit_after_tax": "profit_after_tax",
               "total_assets": "total_assets", "equity": "total_equity"}
    out = pd.DataFrame(index=wide.index)
    for name, item in columns.items():
        out[name] = wide[item] if item in wide else np.nan
    return out.reset_index(), describe(facts, original_records=int(len(facts)), usable_records=int(len(out)),
                                       companies=int(facts["symbol"].nunique()),
                                       fiscal_years=[int(facts["fiscal_year"].min()), int(facts["fiscal_year"].max())])


def census() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(CENSUS, encoding="utf-8-sig")
    df = raw.apply(lambda c: c.str.strip() if str(c.dtype) in ("object", "str") else c)
    df = df[df["Name"].notna()].copy()
    df["name_key"] = df["Name"].map(norm_name)
    df["founded_year"] = pd.to_numeric(df["Founded"].str.extract(r"((?:19|20)\d\d)")[0], errors="coerce")
    df["city"] = df["Location"].str.split(r"\s{2,}|,").str[0].str.strip()
    df["primary_category"] = df["Category"].str.split(r"\s{2,}|,").str[0].str.strip()
    duplicated = int(df.duplicated("name_key").sum())
    df = df.assign(filled=df.notna().sum(axis=1)).sort_values("filled", ascending=False, kind="stable")
    df = df.drop_duplicates("name_key").drop(columns="filled").sort_index()
    return df, describe(raw, original_records=int(len(raw)), empty_rows=int(raw["Name"].isna().sum()),
                        duplicate_names=duplicated, usable_records=int(len(df)), companies=int(len(df)),
                        founded_range=[int(df["founded_year"].min()), int(df["founded_year"].max())])


def funding() -> tuple[pd.DataFrame, dict]:
    """One row per announced event, labelled "another announced event within 12 months" where observable."""
    raw = pd.read_csv(DEALS, encoding="utf-8-sig")
    df = raw.copy()
    df["announced_on"] = pd.to_datetime(df["announced_on"], errors="coerce")
    df["name_key"] = df["startup"].map(norm_name)
    df = df.sort_values(["name_key", "announced_on"], kind="stable").reset_index(drop=True)
    group = df.groupby("name_key")
    df["event_number"] = group.cumcount() + 1
    amounts = pd.to_numeric(df["amount_usd"], errors="coerce")
    df["previous_disclosed_usd"] = amounts.fillna(0).groupby(df["name_key"]).cumsum() - amounts.fillna(0)
    gap = (group["announced_on"].shift(-1) - df["announced_on"]).dt.days
    last_seen = df["announced_on"].max()
    observed = (last_seen - df["announced_on"]).dt.days >= FOLLOW_UP_DAYS
    df["label_status"] = np.where(gap <= FOLLOW_UP_DAYS, "event within 12 months",
                                  np.where(observed, "no announced event within 12 months", "follow-up too short"))
    per = df.groupby("name_key").size()
    return df.sort_values("announced_on"), describe(
        raw, original_records=int(len(raw)), usable_records=int(len(df)), companies=int(per.size),
        startups_with_more_than_one_event=int((per > 1).sum()),
        labels={k: int(v) for k, v in df["label_status"].value_counts().items()},
        disclosed_total_usd=float(amounts.sum()), undisclosed_amount=int(amounts.isna().sum()),
        dates=[str(df["announced_on"].min().date()), str(df["announced_on"].max().date())])


def cross_check(panel: pd.DataFrame, other: pd.DataFrame) -> dict:
    both = panel.merge(other, on=["symbol", "fiscal_year"], suffixes=("", "_b"))
    out = {"company_years_compared": int(len(both))}
    for mine, theirs in (("sales", "revenue"), ("profit_after_tax", "profit_after_tax_b"),
                         ("total_assets", "total_assets_b"), ("equity", "equity_b")):
        pair = both[[mine, theirs]].dropna()
        if len(pair):
            diff = (pair[mine].abs() - pair[theirs].abs()).abs() / pair[theirs].abs().replace(0, np.nan)
            out[mine] = {"compared": int(len(pair)), "within_1_percent": round(float((diff <= 0.01).mean()), 3),
                         "within_10_percent": round(float((diff <= 0.10).mean()), 3)}
    return out


def manifest(stats: dict) -> dict:
    def files(*paths):
        return [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size,
                 "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths if p.exists()]

    entries = [
        ("psx_panel", "Zenodo record 17429507 (compiled from State Bank of Pakistan tables)",
         "https://zenodo.org/records/17429507", "CC BY 4.0", "business credibility; document reference values",
         files(PANEL)),
        ("psx_financials", "Wasay Ijaz, wasayijaz/psx-financials", "https://github.com/wasayijaz/psx-financials",
         "MIT code, CC BY 4.0 data", "document reference values; cross-check", files(WASAY)),
        ("dropmarkaz_funding", "DropMarkaz", "https://dropmarkaz.com/deals", "CC BY 4.0", "funding prediction",
         files(DEALS)),
        ("startup_census", "CHISEL, LUMS (via Open Data Pakistan)",
         "https://opendata.com.pk/dataset/pakistan-startup-census", "not stated", "funding (descriptive only)",
         files(CENSUS)),
        ("annual_reports", "Listed companies, via OpenDoors", "https://opendoors.pk/annual-reports-list/year/",
         "companies' copyright; not redistributed", "document intelligence",
         files(*sorted((ROOT / "data/documents/original_pdfs").glob("*.pdf")))),
    ]
    return {"preprocessing_version": VERSION, "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "datasets": [{"id": i, "publisher": pub, "url": url, "license": lic, "used_by": use, "files": f,
                          "quality": stats.get(i)} for i, pub, url, lic, use, f in entries]}


def main() -> None:
    for d in (OUT / "startup_data", OUT / "funding_data", OUT / "financial_data", OUT / "annual_report_data",
              ROOT / "data/manifests", META / "dataset_statistics", META / "data_dictionary"):
        d.mkdir(parents=True, exist_ok=True)
    stats = {}
    panel, stats["psx_panel"] = psx_panel()
    other, stats["psx_financials"] = wasay()
    startups, stats["startup_census"] = census()
    events, stats["dropmarkaz_funding"] = funding()
    stats["psx_panel"]["cross_check_with_psx_financials"] = cross_check(panel, other)
    stats["startup_census"]["names_also_in_funding_events"] = len(set(events["name_key"]) & set(startups["name_key"]))

    panel.to_csv(OUT / "financial_data/psx_panel.csv", index=False)
    other.to_csv(OUT / "financial_data/company_years.csv", index=False)
    startups.to_csv(OUT / "startup_data/startups.csv", index=False)
    events.to_csv(OUT / "funding_data/funding_events.csv", index=False)
    (META / "dataset_statistics/quality.json").write_text(json.dumps(stats, indent=2, default=str))
    (ROOT / "data/manifests/pakistan_datasets.json").write_text(json.dumps(manifest(stats), indent=2, default=str))
    rows = [("psx_panel.csv", c, "Rupees (published in millions), State Bank of Pakistan definitions") for c in MONEY]
    rows += [("startups.csv", "name_key", "Lower-cased name without legal suffixes; for matching only"),
             ("startups.csv", "founded_year", "Year taken from the Founded text"),
             ("funding_events.csv", "event_number", "Order of this startup's announced events"),
             ("funding_events.csv", "previous_disclosed_usd", "Disclosed amounts of earlier events only"),
             ("funding_events.csv", "label_status", "Prediction target: another announced event within 365 days")]
    pd.DataFrame(rows, columns=["file", "field", "meaning"]).to_csv(META / "data_dictionary/features.csv", index=False)
    print(json.dumps({k: {x: y for x, y in v.items() if x != "missing_percent"} for k, v in stats.items()}, default=str))


if __name__ == "__main__":
    main()
