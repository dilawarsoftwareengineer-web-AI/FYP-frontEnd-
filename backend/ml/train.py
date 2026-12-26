"""Train the funding-success model (SRS Algorithm 4) on the SYNTHETIC demo dataset.

Usage (from backend/):  python -m ml.train [--version v1] [--rows 3000] [--seed 42]
Outputs ml/artifacts/funding_model_<v>.joblib and funding_model_<v>.metrics.json
"""
from __future__ import annotations

import argparse
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.analytics.features import CATEGORICAL, FEATURE_LABELS, FEATURES, NUMERIC
from ml.synthetic import SYNTHETIC_NOTICE, generate

ART = Path(__file__).resolve().parent / "artifacts"
F1_ACCEPTANCE = 0.75  # BO-4


def build_pipeline() -> Pipeline:
    # No class re-weighting: it shifted every probability away from the observed funding rate, and the
    # displayed percentage and the BR-13 risk bands need calibrated probabilities.
    pre = ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])
    return Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=2000))])


def train(version: str = "v1", rows: int = 3000, seed: int = 42) -> dict:
    df = generate(rows, seed)
    X, y = df[FEATURES], df["funded_12m"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=seed)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    search = GridSearchCV(build_pipeline(), {"clf__C": [0.01, 0.1, 1.0, 10.0]}, scoring="neg_log_loss", cv=cv)
    search.fit(X_tr, y_tr)
    model = search.best_estimator_
    pred = model.predict(X_te)
    proba = model.predict_proba(X_te)[:, 1]
    f1 = float(f1_score(y_te, pred))
    metrics = {
        "model_version": version,
        "dataset": SYNTHETIC_NOTICE, "synthetic": True, "rows": rows, "seed": seed,
        "class_balance": {"positive": int(y.sum()), "negative": int((1 - y).sum())},
        "split": {"train": len(X_tr), "test": len(X_te), "stratified": True},
        "cv": {"folds": 5, "scoring": "neg_log_loss", "best_C": search.best_params_["clf__C"],
               "mean_neg_log_loss_by_C": {str(c): round(float(s), 4) for c, s in zip(search.cv_results_["param_clf__C"], search.cv_results_["mean_test_score"])}},
        "test": {"f1": round(f1, 4), "precision": round(float(precision_score(y_te, pred)), 4),
                 "recall": round(float(recall_score(y_te, pred)), 4), "accuracy": round(float(accuracy_score(y_te, pred)), 4),
                 "roc_auc": round(float(roc_auc_score(y_te, proba)), 4),
                 "confusion_matrix": {"labels": [0, 1], "matrix": confusion_matrix(y_te, pred).tolist()}},
        # F1 alone flatters a model when most rows are positive, so the trivial classifier is recorded beside it.
        "baseline_always_positive": {"f1": round(float(f1_score(y_te, [1] * len(y_te))), 4), "roc_auc": 0.5},
        "acceptance": {"criterion": f"F1 >= {F1_ACCEPTANCE} (BO-4)", "passed_on_synthetic": f1 >= F1_ACCEPTANCE,
                       "note": "Measured on SYNTHETIC data only; real-world performance is unknown."},
        "features": FEATURES, "class_weight": None,
        # typical training values, used to explain a single prediction (predictor.explain)
        "reference": {**{k: round(float(X_tr[k].median()), 4) for k in NUMERIC},
                      **{k: str(X_tr[k].mode()[0]) for k in CATEGORICAL}},
        "feature_labels": FEATURE_LABELS,
        "trained_at": datetime.now(timezone.utc).isoformat(), "sklearn": sklearn.__version__, "python": platform.python_version(),
    }
    ART.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, ART / f"funding_model_{version}.joblib")
    (ART / f"funding_model_{version}.metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1")
    ap.add_argument("--rows", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    m = train(a.version, a.rows, a.seed)
    print(json.dumps({k: m[k] for k in ("model_version", "dataset", "cv", "test", "acceptance")}, indent=2))
