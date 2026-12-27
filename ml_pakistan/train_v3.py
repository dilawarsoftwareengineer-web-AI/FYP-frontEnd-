"""Train and evaluate the V3 components on Pakistani data. Writes only under backend/ml/artifacts/v3.

Usage (from the repository root):  python ml_pakistan/train_v3.py   (after preprocess.py and documents.py)
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import GroupShuffleSplit
from sklearn.neighbors import LocalOutlierFactor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.assessment import credibility, extraction  # noqa: E402

PROCESSED = ROOT / "data/processed"
ARTIFACTS = ROOT / "backend/ml/artifacts/v3"
SEED = 42
VERSION = "v3.0"
TARGET_FLAG_RATE = 0.05
MIN_OBSERVATIONS, MIN_POSITIVES = 200, 50  # for any funding classifier


def figure_rows(panel: pd.DataFrame) -> list[dict]:
    """One record per company-year with this year's and last year's figures."""
    keep = ["sales", "total_assets", "equity", "profit_after_tax", "profit_before_tax"]
    index = {(r.symbol, r.fiscal_year): {k: (None if pd.isna(getattr(r, k)) else float(getattr(r, k))) for k in keep}
             for r in panel.itertuples()}
    return [{"symbol": s, "fiscal_year": y, "now": v, "before": index.get((s, y - 1))} for (s, y), v in index.items()
            if v["sales"] and v["sales"] > 0]


ALTERATIONS = {  # what a mistyped or inflated statement might look like; synthetic, used for evaluation only
    "sales_x10": lambda f: {**f, "sales": f["sales"] * 10},
    "profit_x8": lambda f: {**f, "profit_after_tax": f["profit_after_tax"] * 8},
    "equity_x3": lambda f: {**f, "equity": f["equity"] * 3},
    "assets_x0.1": lambda f: {**f, "total_assets": f["total_assets"] * 0.1},
    "profit_sign_flipped": lambda f: {**f, "profit_after_tax": -f["profit_after_tax"]},
}


def fit(method: str, x: np.ndarray, base: dict) -> dict:
    model = {**base, "method": method}
    z = (x - model["center"]) / model["spread"]
    if method == "isolation_forest":
        model["estimator"] = IsolationForest(n_estimators=300, random_state=SEED).fit(z)
    elif method == "local_outlier_factor":
        model["estimator"] = LocalOutlierFactor(n_neighbors=35, novelty=True).fit(z)
    return model


def evaluate(model: dict, rows: list[dict]) -> dict:
    def flag(figures: list[dict]) -> np.ndarray:
        values = [credibility.ratios(r["now"], r["before"]) for r in figures]
        return credibility.scores(credibility.prepare(values, model), model) > model["threshold"]

    clean = flag(rows)
    detect, rules = {}, {}
    for name, change in ALTERATIONS.items():
        altered = [{**r, "now": change(r["now"])} for r in rows if r["now"]["profit_after_tax"]]
        caught = flag(altered)
        detect[name] = round(float(caught.mean()), 3)
        rules[name] = round(float(np.mean([bool(credibility.consistency(r["now"])) for r in altered])), 3)
    return {"rows": len(rows), "flag_rate_unaltered": round(float(clean.mean()), 3), "detection_of_alterations": detect,
            "mean_detection": round(float(np.mean(list(detect.values()))), 3), "consistency_rules_detection": rules,
            "consistency_rules_flag_rate_unaltered": round(float(np.mean([bool(credibility.consistency(r["now"]))
                                                                           for r in rows])), 3)}


def train_credibility() -> dict:
    rows = figure_rows(pd.read_csv(PROCESSED / "financial_data/psx_panel.csv"))
    table = pd.DataFrame([{"symbol": r["symbol"], "fiscal_year": r["fiscal_year"],
                           **credibility.ratios(r["now"], r["before"])} for r in rows])
    table = table.dropna(subset=credibility.CORE)
    rows = [r for r in rows if all(credibility.ratios(r["now"], r["before"])[f] is not None for f in credibility.CORE)]
    groups = np.array([r["symbol"] for r in rows])
    # split by company so that no company is in two of the parts
    train_i, rest_i = next(GroupShuffleSplit(1, train_size=0.6, random_state=SEED).split(rows, groups=groups))
    val_i, test_i = (rest_i[i] for i in next(GroupShuffleSplit(1, train_size=0.5, random_state=SEED)
                                             .split(rest_i, groups=groups[rest_i])))
    part = {name: [rows[i] for i in idx] for name, idx in (("train", train_i), ("validation", val_i), ("test", test_i))}
    table["split"] = ""
    for name, idx in (("train", train_i), ("validation", val_i), ("test", test_i)):
        table.iloc[idx, table.columns.get_loc("split")] = name
    (PROCESSED / "financial_data").mkdir(parents=True, exist_ok=True)
    table.to_csv(PROCESSED / "financial_data/business_credibility.csv", index=False)

    raw = table.iloc[train_i][credibility.FEATURES].to_numpy(float)
    median = np.nanmedian(raw, axis=0)
    low, high = np.nanquantile(raw, 0.01, axis=0), np.nanquantile(raw, 0.99, axis=0)
    x = np.clip(np.where(np.isnan(raw), median, raw), low, high)
    center = np.median(x, axis=0)
    spread = 1.4826 * np.median(np.abs(x - center), axis=0)
    spread[spread == 0] = 1.0
    base = {"median": median, "low": low, "high": high, "center": center, "spread": spread, "estimator": None}

    models, comparison = {}, {}
    for method in ("robust_z", "isolation_forest", "local_outlier_factor"):
        model = fit(method, x, base)
        validation = [credibility.ratios(r["now"], r["before"]) for r in part["validation"]]
        # threshold from companies the model has not seen
        model["threshold"] = float(np.quantile(credibility.scores(credibility.prepare(validation, model), model),
                                               1 - TARGET_FLAG_RATE))
        models[method] = model
        comparison[method] = evaluate(model, part["validation"])
    chosen = max(comparison, key=lambda m: comparison[m]["mean_detection"])
    test = evaluate(models[chosen], part["test"])

    directory = ARTIFACTS / "business_credibility"
    directory.mkdir(parents=True, exist_ok=True)
    joblib.dump(models[chosen], directory / "model.joblib", compress=3)
    digest = hashlib.sha256((directory / "model.joblib").read_bytes()).hexdigest()
    info = {"companies": int(len(set(groups))), "company_years": len(rows),
            "splits": {k: {"company_years": len(v), "companies": len({r["symbol"] for r in v})} for k, v in part.items()}}
    (directory / "config.json").write_text(json.dumps(
        {"version": VERSION, "file": "model.joblib", "sha256": digest, "method": chosen, "features": credibility.FEATURES,
         "required_features": credibility.CORE, "target_flag_rate": TARGET_FLAG_RATE, "seed": SEED,
         "sklearn": sklearn.__version__, "status": "experimental"}, indent=2), encoding="utf-8")
    metrics = {"task": "unsupervised anomaly detection; there are no fraud or credibility labels", "data": info,
               "chosen_on_validation": chosen, "validation": comparison, "test": test,
               "note": "Detection is measured on artificially altered figures, not on real misreporting."}
    (directory / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def assess_funding() -> dict:
    events = pd.read_csv(PROCESSED / "funding_data/funding_events.csv")
    labelled = events[events["label_status"] != "follow-up too short"]
    positives = int((labelled["label_status"] == "event within 12 months").sum())
    trainable = len(labelled) >= MIN_OBSERVATIONS and positives >= MIN_POSITIVES
    out = {"version": VERSION, "status": "trainable" if trainable else "not_trainable",
           "target": "another publicly announced funding event within 365 days of an announced event",
           "events": int(len(events)), "observable": int(len(labelled)), "positives": positives,
           "censored_excluded": int(len(events) - len(labelled)), "startups": int(events["name_key"].nunique()),
           "required": {"observable": MIN_OBSERVATIONS, "positives": MIN_POSITIVES},
           "descriptive_share_with_event": round(positives / len(labelled), 3) if len(labelled) else None,
           "note": "No model is saved and no probability is given. The share is a description of announced deals, "
                   "not the chance for any business; unannounced rounds are invisible."}
    if trainable:
        raise SystemExit("Enough data is now available: add company-wise, time-ordered training before using it.")
    directory = ARTIFACTS / "funding_prediction"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "status.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def main() -> None:
    metrics, funding = train_credibility(), assess_funding()
    directory = ARTIFACTS / "document_intelligence"
    (directory / "config.json").write_text(json.dumps(
        {"version": extraction.VERSION, "status": "experimental", "trained": False, "ocr": False,
         "items": list(extraction.ITEMS), "max_pages": extraction.MAX_PAGES}, indent=2), encoding="utf-8")
    (ARTIFACTS / "manifest.json").write_text(json.dumps(
        {"version": VERSION, "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
         "preprocessing": json.loads((ROOT / "data/manifests/pakistan_datasets.json").read_text())["preprocessing_version"],
         "components": {"business_credibility": "experimental", "funding_prediction": funding["status"],
                        "document_intelligence": "experimental"}}, indent=2), encoding="utf-8")
    print(json.dumps({"credibility": metrics, "funding": funding}, indent=1))


if __name__ == "__main__":
    main()
