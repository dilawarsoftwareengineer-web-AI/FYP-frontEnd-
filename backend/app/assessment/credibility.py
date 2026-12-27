"""V3 business figures: ratios, consistency rules and an unsupervised "how unusual is this" check.

The anomaly model was fitted on Pakistani listed companies (2019-2023). "Unusual" means unlike those
companies. It is not a finding of fraud, and no fraud labels exist or are assumed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

ARTIFACTS = Path(__file__).resolve().parents[2] / "ml/artifacts/v3/business_credibility"
FEATURES = ["equity_ratio", "return_on_assets", "asset_turnover", "net_margin", "tax_rate", "sales_growth",
            "asset_growth"]
CORE = FEATURES[:4]  # without these the anomaly check is not run
LABELS = {"equity_ratio": "Equity as a share of total assets", "return_on_assets": "Profit after tax / total assets",
          "asset_turnover": "Sales / total assets", "net_margin": "Profit after tax / sales",
          "tax_rate": "Share of pre-tax profit taken by tax", "sales_growth": "Change in sales on the year",
          "asset_growth": "Change in total assets on the year"}


def ratios(now: dict, before: dict | None = None) -> dict:
    """now/before use keys sales, total_assets, equity, profit_after_tax, profit_before_tax (rupees)."""
    before = before or {}

    def div(a, b):
        return None if a is None or not b or b <= 0 else a / b

    def growth(key):
        value = div(now.get(key), before.get(key))
        return None if value is None else value - 1

    pbt, pat = now.get("profit_before_tax"), now.get("profit_after_tax")
    return {"equity_ratio": div(now.get("equity"), now.get("total_assets")),
            "return_on_assets": div(pat, now.get("total_assets")),
            "asset_turnover": div(now.get("sales"), now.get("total_assets")),
            "net_margin": div(pat, now.get("sales")),
            "tax_rate": None if pat is None or not pbt or pbt <= 0 else (pbt - pat) / pbt,
            "sales_growth": growth("sales"), "asset_growth": growth("total_assets")}


def consistency(now: dict) -> list[dict]:
    """Arithmetic that cannot hold, or rarely does, in one company-year."""
    out = []

    def add(code, message):
        out.append({"code": code, "message": message})

    assets, equity, sales = now.get("total_assets"), now.get("equity"), now.get("sales")
    pat, pbt = now.get("profit_after_tax"), now.get("profit_before_tax")
    if assets is not None and equity is not None and equity > assets * 1.001:
        add("equity_above_assets", "Equity is larger than total assets, which would mean negative liabilities.")
    if sales and pat is not None and pat > sales:
        add("profit_above_sales", "Profit after tax is larger than sales; check the figures or other income.")
    if pbt is not None and pat is not None and pbt > 0 and pat > pbt * 1.25:
        add("profit_after_tax_above_before_tax", "Profit after tax is well above profit before tax.")
    return out


def load(directory: Path = ARTIFACTS) -> tuple[dict, dict] | None:
    """(model, config), or None when the artifact is missing or is not the recorded file."""
    import joblib

    try:
        config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
        path = directory / config["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != config["sha256"]:
            return None
        return joblib.load(path), config
    except (OSError, KeyError, ValueError):
        return None


def prepare(rows: list[dict], model: dict) -> np.ndarray:
    """Fill gaps with the training median and clip to the training range."""
    x = np.array([[model["median"][i] if r.get(f) is None else r[f] for i, f in enumerate(FEATURES)] for r in rows], float)
    return np.clip(x, model["low"], model["high"])


def scores(x: np.ndarray, model: dict) -> np.ndarray:
    """Higher means more unusual."""
    z = (x - model["center"]) / model["spread"]
    if model["method"] == "robust_z":
        return np.abs(z).max(axis=1)
    return -model["estimator"].score_samples(z)


def anomaly(now: dict, before: dict | None = None, directory: Path = ARTIFACTS) -> dict:
    values = ratios(now, before)
    missing = [LABELS[f] for f in FEATURES if values[f] is None]
    base = {"ratios": {f: None if v is None else round(v, 4) for f, v in values.items()}, "missing": missing}
    absent_core = [LABELS[f] for f in CORE if values[f] is None]
    if absent_core:
        return {**base, "status": "not_assessed",
                "reason": "Not enough figures: " + ", ".join(absent_core) + " cannot be calculated."}
    loaded = load(directory)
    if loaded is None:
        return {**base, "status": "model_unavailable", "reason": "The anomaly model file is missing or was altered."}
    model, config = loaded
    x = prepare([values], model)
    score = float(scores(x, model)[0])
    z = np.abs((x[0] - model["center"]) / model["spread"])
    outside = [LABELS[f] for i, f in enumerate(FEATURES)
               if values[f] is not None and not model["low"][i] - 1e-9 <= values[f] <= model["high"][i] + 1e-9]
    unusual = score > model["threshold"] or bool(outside)
    return {**base, "status": "unusual" if unusual else "typical", "score": round(score, 4),
            "threshold": round(float(model["threshold"]), 4), "method": model["method"], "version": config["version"],
            "outside_training_range": outside,
            "most_unusual": [LABELS[FEATURES[i]] for i in np.argsort(-z)[:2] if values[FEATURES[i]] is not None and z[i] > 2],
            "note": "Compared with Pakistani listed companies; a small private business can differ for ordinary reasons."}
