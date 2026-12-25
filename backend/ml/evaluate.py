"""Extra honest evaluation of the funding-success pipeline on the SYNTHETIC dataset.

Usage (from backend/):  python -m ml.evaluate [--rows 3000] [--seed 42] [--out ml/artifacts/evaluation_v1.json]

Adds, without touching the shipped v1 artifact:
  * group split   - GroupKFold by sector: every test fold contains sectors never seen in
                    training (measures generalisation to new sectors).
  * temporal split - train on earlier cohort years, test on the latest year. The synthetic
                    generator has no real time dimension; cohort years are drawn i.i.d.
                    AFTER the outcome, so this split is only a mechanics check and is
                    expected to match the random split. It says nothing about drift.
  * calibration   - Brier score, expected calibration error (10 equal-width bins) and the
                    reliability table on the held-out random split.
The regularisation strength C is chosen by inner CV on training data only; test folds are
never used for tuning. Results are reported as-is, including failures of the 0.75 F1 bar.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import brier_score_loss, f1_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, GroupKFold, StratifiedKFold, train_test_split

from app.analytics.features import FEATURES
from ml.synthetic import SYNTHETIC_NOTICE, generate
from ml.train import F1_ACCEPTANCE, build_pipeline

GRID = {"clf__C": [0.01, 0.1, 1.0, 10.0]}


def _fit(X, y, seed):
    s = GridSearchCV(build_pipeline(), GRID, scoring="neg_log_loss", cv=StratifiedKFold(5, shuffle=True, random_state=seed))
    s.fit(X, y)
    return s.best_estimator_, s.best_params_["clf__C"]


def calibration(y, p, bins: int = 10) -> dict:
    y, p = np.asarray(y), np.asarray(p)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    table, ece = [], 0.0
    for b in range(bins):
        m = idx == b
        if not m.any():
            continue
        conf, acc = float(p[m].mean()), float(y[m].mean())
        ece += m.mean() * abs(acc - conf)
        table.append({"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "n": int(m.sum()),
                      "mean_predicted": round(conf, 4), "observed_rate": round(acc, 4)})
    return {"brier": round(float(brier_score_loss(y, p)), 4), "ece": round(float(ece), 4), "reliability": table}


def _scores(y, p, thr=0.5) -> dict:
    pred = (np.asarray(p) >= thr).astype(int)
    return {"f1": round(float(f1_score(y, pred)), 4), "roc_auc": round(float(roc_auc_score(y, p)), 4), "n": int(len(y))}


def cohort_years(n: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed + 1000).integers(2019, 2025, n)


def evaluate(rows: int = 3000, seed: int = 42) -> dict:
    df = generate(rows, seed)
    X, y = df[FEATURES], df["funded_12m"].to_numpy()

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=seed)
    model, c = _fit(X_tr, y_tr, seed)
    p = model.predict_proba(X_te)[:, 1]
    random_split = {**_scores(y_te, p), "best_C": c, "calibration": calibration(y_te, p)}

    folds = []
    for tr, te in GroupKFold(n_splits=5).split(X, y, groups=df["sector"]):
        m, c = _fit(X.iloc[tr], y[tr], seed)
        pp = m.predict_proba(X.iloc[te])[:, 1]
        folds.append({**_scores(y[te], pp), "best_C": c, "held_out_sectors": sorted(df["sector"].iloc[te].unique().tolist())})
    group_split = {"folds": folds, "mean_f1": round(float(np.mean([f["f1"] for f in folds])), 4),
                   "std_f1": round(float(np.std([f["f1"] for f in folds])), 4),
                   "mean_roc_auc": round(float(np.mean([f["roc_auc"] for f in folds])), 4)}

    years = cohort_years(rows, seed)
    last = int(years.max())
    tr, te = years < last, years == last
    m, c = _fit(X[tr], y[tr], seed)
    pt = m.predict_proba(X[te])[:, 1]
    temporal = {**_scores(y[te], pt), "best_C": c, "train_years": f"2019-{last - 1}", "test_year": last,
                "calibration": calibration(y[te], pt),
                "caveat": "cohort years are synthetic and independent of the outcome; this is a mechanics check only"}

    f1s = {"random": random_split["f1"], "group_by_sector": group_split["mean_f1"], "temporal": temporal["f1"]}
    return {"dataset": SYNTHETIC_NOTICE, "synthetic": True, "rows": rows, "seed": seed,
            "random_split": random_split, "group_split_by_sector": group_split, "temporal_split": temporal,
            "acceptance": {"criterion": f"F1 >= {F1_ACCEPTANCE} (BO-4)",
                           "passed": {k: v >= F1_ACCEPTANCE for k, v in f1s.items()},
                           "note": "SYNTHETIC data only. No tuning on test folds. Real-world performance is unknown."}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "artifacts" / "evaluation_v1.json"))
    a = ap.parse_args()
    res = evaluate(a.rows, a.seed)
    Path(a.out).write_text(json.dumps(res, indent=2))
    print(json.dumps({k: res[k] for k in ("acceptance",)} | {
        "random": {k: res["random_split"][k] for k in ("f1", "roc_auc")} | {"brier": res["random_split"]["calibration"]["brier"], "ece": res["random_split"]["calibration"]["ece"]},
        "group": {k: res["group_split_by_sector"][k] for k in ("mean_f1", "std_f1", "mean_roc_auc")},
        "temporal": {k: res["temporal_split"][k] for k in ("f1", "roc_auc", "n")} | {"brier": res["temporal_split"]["calibration"]["brier"], "ece": res["temporal_split"]["calibration"]["ece"]}}, indent=2))
