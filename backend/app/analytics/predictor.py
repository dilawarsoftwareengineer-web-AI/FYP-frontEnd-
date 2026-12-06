"""Loads the versioned funding-success model artifact (Algorithm 4 inference)."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

ARTIFACT_DIR = Path(os.getenv("ML_ARTIFACT_DIR", Path(__file__).resolve().parents[2] / "ml" / "artifacts"))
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


def predict_proba(features: dict, version: str = MODEL_VERSION) -> tuple[float | None, dict]:
    model, meta = load(version)
    if model is None:
        return None, meta
    import pandas as pd

    from app.analytics.features import FEATURES

    p = float(model.predict_proba(pd.DataFrame([{k: features.get(k) for k in FEATURES}]))[0][1])
    return p, meta
