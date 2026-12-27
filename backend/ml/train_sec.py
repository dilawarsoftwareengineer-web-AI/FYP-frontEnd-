"""Train and compare funding models on the SEC table built by ml.sec_dataset.

Usage (from backend/):  python -m ml.train_sec
Writes ml/artifacts/funding_model_v2.joblib and .metrics.json.

Split: the newest offerings (TEST_FROM onwards) are held out and used once. Tuning, model
selection and the decision threshold use 5-fold cross-validation on the older ones only.
"""
from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, confusion_matrix, f1_score,
                             log_loss, precision_recall_curve, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.analytics.preprocessing import SEC_FEATURES, SEC_LABELS, Winsorizer
from ml.sec_dataset import OUT as TABLE

ART = Path(__file__).resolve().parent / "artifacts"
TEST_FROM = "2023-01-01"
SEED = 42


def candidates() -> dict:
    return {
        "baseline_base_rate": (DummyClassifier(strategy="prior"), {}),
        "logistic_regression": (LogisticRegression(max_iter=3000), {"clf__C": [0.01, 0.1, 1.0, 10.0]}),
        "random_forest": (RandomForestClassifier(n_estimators=300, random_state=SEED),
                          {"clf__max_depth": [4, 7, 10], "clf__min_samples_leaf": [10, 30]}),
        "gradient_boosting": (GradientBoostingClassifier(random_state=SEED),
                              {"clf__n_estimators": [100, 200], "clf__max_depth": [1, 2, 3],
                               "clf__learning_rate": [0.02, 0.05]}),
    }


def pipeline(clf) -> Pipeline:
    return Pipeline([("clip", Winsorizer()), ("impute", SimpleImputer(strategy="median", add_indicator=True)),
                     ("scale", StandardScaler()), ("clf", clf)])


def scores(y, p, threshold: float) -> dict:
    pred = (p >= threshold).astype(int)
    return {"accuracy": round(float(accuracy_score(y, pred)), 4),
            "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y, pred)), 4), "f1": round(float(f1_score(y, pred)), 4),
            "roc_auc": round(float(roc_auc_score(y, p)), 4), "pr_auc": round(float(average_precision_score(y, p)), 4),
            "brier": round(float(brier_score_loss(y, p)), 4), "log_loss": round(float(log_loss(y, p)), 4),
            "confusion_matrix": {"labels": [0, 1], "matrix": confusion_matrix(y, pred).tolist()}}


def train() -> dict:
    df = pd.read_csv(TABLE)
    summary = json.loads(TABLE.with_name("sec_issuers.summary.json").read_text())
    old, new = df[df["filed"] < TEST_FROM], df[df["filed"] >= TEST_FROM]
    X_tr, y_tr, X_te, y_te = old[SEC_FEATURES], old["raised_later"], new[SEC_FEATURES], new["raised_later"]
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    results, fitted = {}, {}
    for name, (clf, grid) in candidates().items():
        search = GridSearchCV(pipeline(clf), grid, scoring="neg_log_loss", cv=cv)
        search.fit(X_tr, y_tr)
        model = search.best_estimator_
        # threshold that maximises F1 on out-of-fold training predictions (never on the test set)
        oof = cross_val_predict(model, X_tr, y_tr, cv=cv, method="predict_proba")[:, 1]
        precision, recall, cuts = precision_recall_curve(y_tr, oof)
        f1 = 2 * precision[:-1] * recall[:-1] / np.clip(precision[:-1] + recall[:-1], 1e-9, None)
        threshold = float(cuts[int(np.argmax(f1))])
        results[name] = {"best_params": search.best_params_, "cv_log_loss": round(float(-search.best_score_), 4),
                         "threshold": round(threshold, 4),
                         "test": scores(y_te, model.predict_proba(X_te)[:, 1], threshold)}
        fitted[name] = (model, threshold)

    selected = min((n for n in results if not n.startswith("baseline")), key=lambda n: results[n]["cv_log_loss"])
    model, threshold = fitted[selected]
    p = model.predict_proba(X_te)[:, 1]
    imp = permutation_importance(model, X_te, y_te, scoring="roc_auc", n_repeats=10, random_state=SEED)
    reliability = []
    for part in np.array_split(np.argsort(p), 5):
        reliability.append({"n": int(len(part)), "mean_predicted": round(float(p[part].mean()), 4),
                            "observed_rate": round(float(y_te.to_numpy()[part].mean()), 4)})
    base = float(y_tr.mean())
    meta = {
        "model_version": "v2", "synthetic": False,
        "dataset": "US SEC Regulation Crowdfunding (Form C) companies joined to later Form D notices",
        "sources": ["https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets",
                    "https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets"],
        "license": "US government public data",
        "target": "filed a new Form D 61 to 730 days after the first Form C",
        "data": summary, "split": {"train": len(old), "test": len(new), "test_from": TEST_FROM, "kind": "temporal",
                                   "train_positive_rate": round(base, 4),
                                   "test_positive_rate": round(float(y_te.mean()), 4)},
        "algorithm": selected, "selection": "lowest 5-fold CV log loss on training data",
        "comparison": results, "test": results[selected]["test"], "cv": {"folds": 5},
        "decision_threshold": round(threshold, 4),
        # Outcome is rare, so the risk bands are relative to the training base rate (see predictor.risk).
        "risk_bands": {"low_from": round(2 * base, 4), "moderate_from": round(base, 4)},
        "calibration_fifths": reliability,
        "permutation_importance": {f: round(float(v), 4) for f, v in zip(SEC_FEATURES, imp.importances_mean)},
        "features": SEC_FEATURES, "feature_labels": SEC_LABELS,
        "reference": {f: (None if pd.isna(v) else round(float(v), 4)) for f, v in X_tr.median().items()},
        "trained_at": datetime.now(timezone.utc).isoformat(), "sklearn": sklearn.__version__,
        "python": platform.python_version(),
    }
    ART.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, ART / "funding_model_v2.joblib", compress=3)
    (ART / "funding_model_v2.metrics.json").write_text(json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    m = train()
    print(m["split"])
    for name, r in m["comparison"].items():
        t = r["test"]
        print(f"{name:22} cv={r['cv_log_loss']} thr={r['threshold']} " +
              " ".join(f"{k}={t[k]}" for k in ("accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc", "brier")))
    print("selected", m["algorithm"], m["test"]["confusion_matrix"]["matrix"], m["risk_bands"])
    print("calibration", m["calibration_fifths"])
    print("importance", m["permutation_importance"])
    print("reference", m["reference"])
