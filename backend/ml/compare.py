"""Compare candidate algorithms for the funding-success model on the SYNTHETIC dataset.

Usage (from backend/):  python -m ml.compare   -> ml/artifacts/comparison_v1.json
Tuning uses 5-fold cross-validation on the training split only; the test split is used once
per model. It does not change the shipped model.
"""
from __future__ import annotations

import json
from pathlib import Path

from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split

from app.analytics.features import FEATURES
from ml.synthetic import SYNTHETIC_NOTICE, generate
from ml.train import build_pipeline

OUT = Path(__file__).resolve().parent / "artifacts" / "comparison_v1.json"


def candidates(seed: int) -> dict:
    return {
        "baseline_class_prior": (DummyClassifier(strategy="prior"), {}),
        "logistic_regression": (LogisticRegression(max_iter=2000), {"clf__C": [0.01, 0.1, 1.0, 10.0]}),
        "random_forest": (RandomForestClassifier(n_estimators=200, random_state=seed),
                          {"clf__max_depth": [4, 8, None], "clf__min_samples_leaf": [5, 20]}),
        "gradient_boosting": (GradientBoostingClassifier(random_state=seed),
                              {"clf__n_estimators": [50, 100, 200], "clf__max_depth": [1, 2, 3],
                               "clf__learning_rate": [0.03, 0.1]}),
    }


def compare(rows: int = 3000, seed: int = 42) -> dict:
    df = generate(rows, seed)
    X_tr, X_te, y_tr, y_te = train_test_split(df[FEATURES], df["funded_12m"], test_size=0.2,
                                              stratify=df["funded_12m"], random_state=seed)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    results = {}
    for name, (clf, grid) in candidates(seed).items():
        search = GridSearchCV(clone(build_pipeline()).set_params(clf=clf), grid, scoring="neg_log_loss", cv=cv)
        search.fit(X_tr, y_tr)
        model = search.best_estimator_
        pred, p = model.predict(X_te), model.predict_proba(X_te)[:, 1]
        imp = permutation_importance(model, X_te, y_te, scoring="roc_auc", n_repeats=10, random_state=seed)
        results[name] = {
            "best_params": search.best_params_, "cv_log_loss": round(float(-search.best_score_), 4),
            "accuracy": round(float(accuracy_score(y_te, pred)), 4),
            "precision": round(float(precision_score(y_te, pred)), 4),
            "recall": round(float(recall_score(y_te, pred)), 4), "f1": round(float(f1_score(y_te, pred)), 4),
            "roc_auc": round(float(roc_auc_score(y_te, p)), 4),
            "pr_auc": round(float(average_precision_score(y_te, p)), 4),
            "brier": round(float(brier_score_loss(y_te, p)), 4),
            "permutation_importance": {f: round(float(v), 4) for f, v in zip(FEATURES, imp.importances_mean)},
        }
    best = min((n for n in results if n != "baseline_class_prior"), key=lambda n: results[n]["cv_log_loss"])
    return {"dataset": SYNTHETIC_NOTICE, "synthetic": True, "rows": rows, "seed": seed, "selection": "lowest CV log loss",
            "selected": best, "models": results}


if __name__ == "__main__":
    res = compare()
    OUT.write_text(json.dumps(res, indent=2))
    for name, r in res["models"].items():
        print(f"{name:22} " + " ".join(f"{k}={r[k]}" for k in ("cv_log_loss", "accuracy", "f1", "roc_auc", "pr_auc", "brier")))
    print("selected:", res["selected"])
    print(res["models"][res["selected"]]["permutation_importance"])
