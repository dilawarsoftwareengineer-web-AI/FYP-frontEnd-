"""Build the training table from the SEC data sets downloaded by ml.sec_download.

Usage (from backend/):  python -m ml.sec_dataset   -> ml/data/processed/sec_issuers.csv

One row per company: its first Regulation Crowdfunding offering statement (Form C).
Label `raised_later` = 1 if the same company (CIK) filed a new Form D (notice of a private
securities sale) more than 60 days and at most 730 days after that Form C. Only offerings
old enough to have the full 730 days observed are kept.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from app.analytics.preprocessing import sec_features

RAW = Path(__file__).resolve().parent / "data" / "raw"
OUT = Path(__file__).resolve().parent / "data" / "processed" / "sec_issuers.csv"
GAP_DAYS, HORIZON_DAYS = 60, 730
FINANCIALS = {"REVENUEMOSTRECENTFISCALYEAR": "revenue", "REVENUEPRIORFISCALYEAR": "prior_revenue",
              "NETINCOMEMOSTRECENTFISCALYEAR": "net_income", "CASHEQUIMOSTRECENTFISCALYEAR": "cash",
              "MAXIMUMOFFERINGAMOUNT": "funding_sought"}


def _read(path: Path, name: str, columns: list[str]) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        member = next(n for n in z.namelist() if n.upper().endswith(name))
        with z.open(member) as f:
            return pd.read_csv(f, sep="\t", dtype=str, usecols=lambda c: c in columns, encoding="utf-8",
                               encoding_errors="replace", on_bad_lines="skip", quoting=3)


def _dates(s: pd.Series) -> pd.Series:
    text = s.fillna("").str.strip().str.split(" ").str[0]
    out = pd.to_datetime(text, format="%Y%m%d", errors="coerce")
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%m/%d/%Y"):
        out = out.fillna(pd.to_datetime(text, format=fmt, errors="coerce"))
    return out


def load_form_c() -> pd.DataFrame:
    parts = []
    for path in sorted((RAW / "form_c").glob("*.zip")):
        sub = _read(path, "FORM_C_SUBMISSION.TSV", ["ACCESSION_NUMBER", "SUBMISSION_TYPE", "FILING_DATE", "CIK"])
        sub = sub[sub["SUBMISSION_TYPE"].str.strip() == "C"]
        disc = _read(path, "FORM_C_DISCLOSURE.TSV", ["ACCESSION_NUMBER", *FINANCIALS])
        info = _read(path, "FORM_C_ISSUER_INFORMATION.TSV", ["ACCESSION_NUMBER", "DATEINCORPORATION"])
        parts.append(sub.merge(disc, on="ACCESSION_NUMBER").merge(info, on="ACCESSION_NUMBER", how="left"))
    df = pd.concat(parts, ignore_index=True).rename(columns=FINANCIALS)
    df["cik"] = pd.to_numeric(df["CIK"], errors="coerce")
    df["filed"] = _dates(df["FILING_DATE"])
    df["incorporated"] = _dates(df["DATEINCORPORATION"])
    for c in FINANCIALS.values():
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["cik", "filed"]).drop_duplicates("ACCESSION_NUMBER")
    return df.sort_values(["filed", "ACCESSION_NUMBER"]).drop_duplicates("cik", keep="first")


def load_form_d(ciks: set) -> tuple[pd.DataFrame, pd.Timestamp]:
    """New (not amended) Form D notices of the given companies, and the last date covered."""
    parts, last = [], pd.Timestamp.min
    for path in sorted((RAW / "form_d").glob("*.zip")):
        sub = _read(path, "FORMDSUBMISSION.TSV", ["ACCESSIONNUMBER", "FILING_DATE", "SUBMISSIONTYPE"])
        sub["filed"] = _dates(sub["FILING_DATE"])
        last = max(last, sub["filed"].max())
        sub = sub[sub["SUBMISSIONTYPE"].str.strip() == "D"]
        who = _read(path, "ISSUERS.TSV", ["ACCESSIONNUMBER", "CIK"])
        who["cik"] = pd.to_numeric(who["CIK"], errors="coerce")
        who = who[who["cik"].isin(ciks)]
        parts.append(who.merge(sub, on="ACCESSIONNUMBER")[["cik", "filed"]])
    return pd.concat(parts, ignore_index=True).dropna(), last


def build() -> tuple[pd.DataFrame, dict]:
    c = load_form_c()
    d, covered_to = load_form_d(set(c["cik"]))
    cutoff = covered_to - pd.Timedelta(days=HORIZON_DAYS)
    counts = {"companies_with_form_c": int(len(c)), "form_d_covered_to": str(covered_to.date()),
              "latest_form_c_used": str(cutoff.date())}
    c = c[c["filed"] <= cutoff]
    pairs = c[["cik", "filed"]].merge(d, on="cik", suffixes=("_c", "_d"))
    days = (pairs["filed_d"] - pairs["filed_c"]).dt.days
    raised = set(pairs.loc[(days > GAP_DAYS) & (days <= HORIZON_DAYS), "cik"])
    earlier = set(pairs.loc[days < 0, "cik"])

    rows = []
    for r in c.itertuples():
        age = (r.filed - r.incorporated).days / 365.25 if pd.notna(r.incorporated) else np.nan
        costs = r.revenue - r.net_income if pd.notna(r.revenue) and pd.notna(r.net_income) else np.nan
        rows.append({"cik": int(r.cik), "filed": r.filed.date().isoformat(), "raised_later": int(r.cik in raised),
                     **sec_features(revenue=r.revenue, prior_revenue=r.prior_revenue, net_income=r.net_income,
                                    age_years=age if age >= 0 else np.nan, funding_sought=r.funding_sought,
                                    cash=r.cash, annual_costs=costs, has_prior_funding=r.cik in earlier)})
    df = pd.DataFrame(rows)
    counts |= {"rows": int(len(df)), "positive": int(df["raised_later"].sum()),
               "positive_rate": round(float(df["raised_later"].mean()), 4),
               "form_c_from": df["filed"].min(), "form_c_to": df["filed"].max(),
               "missing_share": {k: round(float(v), 4) for k, v in df.isna().mean().items() if v > 0}}
    return df, counts


if __name__ == "__main__":
    table, summary = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT, index=False)
    (OUT.parent / "sec_issuers.summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(table.describe().T.round(3).to_string())
