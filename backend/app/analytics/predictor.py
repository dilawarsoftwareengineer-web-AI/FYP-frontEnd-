"""Loads the versioned funding-success model artifact (Algorithm 4 inference)."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

from app.analytics import metrics
from app.analytics.features import FEATURES

ARTIFACT_DIR = Path(os.getenv("ML_ARTIFACT_DIR", Path(__file__).resolve().parents[2] / "ml" / "artifacts"))
# v1 = the production model. v2 = experimental model trained on SEC filings (ml.train_sec);
# it is used only when ML_MODEL_VERSION=v2 is set.
MODEL_VERSION = os.getenv("ML_MODEL_VERSION", "v1")


@lru_cache(maxsize=4)
def load(version: str = MODEL_VERSION):
    """Return (pipeline, metadata) or (None, reason)."""
    path = ARTIFACT_DIR / f"funding_model_{version}.joblib"
    meta_path = ARTIFACT_DIR / f"funding_model_{version}.metrics.json"
    if not path.exists():
        return None, {"reason": f"model artifact {path.name} not found; run python -m ml.train"}
    import joblib

    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    return joblib.load(path), meta


def _frame(rows: list[dict], names: list[str]):
    import pandas as pd

    from app.analytics.features import CATEGORICAL

    frame = pd.DataFrame([{k: r.get(k) for k in names} for r in rows], columns=names)
    # all-numeric models: unknown values must reach the imputer as NaN, not as Python None
    return frame if set(names) & set(CATEGORICAL) else frame.astype(float)


def risk(p: float, meta: dict) -> str:
    """BR-13 bands, unless the model declares its own (a rare outcome never reaches 50%)."""
    bands = (meta or {}).get("risk_bands")
    if not bands:
        return metrics.risk_category(p)
    return "Low" if p >= bands["low_from"] else "Moderate" if p >= bands["moderate_from"] else "High"


def predict_proba(features: dict, version: str = MODEL_VERSION) -> tuple[float | None, dict]:
    model, meta = load(version)
    if model is None:
        return None, meta
    p = float(model.predict_proba(_frame([features], meta.get("features") or FEATURES))[0][1])
    return p, meta


def explain(features: dict, version: str = MODEL_VERSION, limit: int = 6) -> list[dict]:
    """What moved this estimate: change in probability when one input is replaced by the typical
    (training-median) value. Model-agnostic; effects are not additive."""
    model, meta = load(version)
    reference = (meta or {}).get("reference")
    if model is None or not reference:
        return []
    names = meta.get("features") or list(reference)
    rows = [{k: features.get(k) for k in names}]
    for k in names:
        rows.append({**rows[0], k: reference.get(k)})
    probs = model.predict_proba(_frame(rows, names))[:, 1]
    labels = meta.get("feature_labels") or {}
    out = []
    for i, k in enumerate(names, start=1):
        value = features.get(k)
        effect = float(probs[0] - probs[i])
        if value is not None and value == value and abs(effect) >= 0.001:
            out.append({"feature": k, "label": labels.get(k, k.replace("_", " ")), "value": value,
                        "typical": reference.get(k), "effect": round(effect, 4)})
    out.sort(key=lambda c: -abs(c["effect"]))
    return out[:limit]
