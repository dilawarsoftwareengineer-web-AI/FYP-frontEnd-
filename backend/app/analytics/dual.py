"""Dual-model assessment: run v1 (production) and v2 (experimental) independently and compare them.

Neither model is changed here. v1 is always the primary result; v2 never replaces it. Nothing in this
module reads from or writes to the Trust Score formula (v1 takes the stored score as an input, as before).
"""
from __future__ import annotations

import hashlib
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics import predictor, service
from app.analytics.preprocessing import SEC_LABELS
from app.core.config import settings
from app.database.models import BusinessProfile, ModelComparison, utcnow

logger = logging.getLogger("venturebridge.analytics.dual")
PRIMARY, EXPERIMENTAL = "v1", "v2"
_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="model")


@dataclass(frozen=True)
class ModelSpec:
    """What a model's number means. Two models are comparable only if these say so."""
    version: str
    name: str
    status: str  # production | experimental
    outcome: str  # identifier of the event predicted
    outcome_text: str
    horizon_days: int
    population: str
    population_text: str
    calibrated: bool  # shown to be calibrated on the population it is applied to
    positive_text: str
    negative_text: str
    sha256: str  # of the approved model file
    limitations: tuple[str, ...]


SPECS = {
    PRIMARY: ModelSpec(
        version="v1", name="Funding success model", status="production",
        outcome="received_funding", outcome_text="Receives funding within 12 months", horizon_days=365,
        population="synthetic", population_text="Synthetic records generated for this project", calibrated=False,
        positive_text="Likely to be funded", negative_text="Unlikely to be funded",
        sha256="b32a064a35813d001dc58cc07fc0f1d286957afc0b96d0ddfca778c1cdb56709",
        limitations=("Trained on synthetic data, so its real-world accuracy is unknown.",)),
    EXPERIMENTAL: ModelSpec(
        version="v2", name="SEC crowdfunding model", status="experimental",
        outcome="filed_new_form_d", outcome_text="Files a new US private-offering notice (Form D) 61 to 730 days after a crowdfunding filing",
        horizon_days=730, population="us_reg_cf", population_text="US companies that used Regulation Crowdfunding", calibrated=False,
        positive_text="Likely to raise again", negative_text="Unlikely to raise again",
        sha256="aedc3ef27b336ac43ec2bc8e89a70d7e595c33f7537145c9bd1f6d177576b1f4",
        limitations=("Trained on US crowdfunding companies, not Pakistani businesses.",
                     "Weak at picking out the companies that do raise again (test F1 0.28).",
                     "Experimental: not approved for decisions and not a business verification.")),
}

# Required because the model leans on them and a filled-in value would be an invention.
V2_REQUIRED = {"log_funding_sought": "amount of funding sought", "log_revenue": "revenue"}


def compatibility(a: ModelSpec, b: ModelSpec) -> dict:
    """full: classes and probabilities comparable; partial: classes only; incompatible: neither."""
    reasons = []
    if a.outcome != b.outcome:
        reasons.append(f"They predict different events: {a.version} \"{a.outcome_text}\"; {b.version} \"{b.outcome_text}\".")
    if a.horizon_days != b.horizon_days:
        reasons.append(f"The time windows differ ({a.horizon_days} and {b.horizon_days} days).")
    if reasons:
        return {"level": "incompatible", "reasons": reasons}
    if a.population != b.population:
        reasons.append("They were trained on different populations.")
    if not (a.calibrated and b.calibrated):
        reasons.append("Calibration has not been established for both on the businesses assessed here.")
    return {"level": "partial" if reasons else "full", "reasons": reasons}


def compare(v1: dict, v2: dict, spec1: ModelSpec, spec2: ModelSpec) -> dict:
    """Pure comparison of two independent results. Never averages or otherwise merges probabilities."""
    comp = compatibility(spec1, spec2)
    probability = {"shown": False, "v1": None, "v2": None, "difference": None,
                   "reason": "Probabilities are compared only for the same outcome, population and calibration."}
    if v1["status"] != "ok":
        agreement, status = "insufficient_input", "primary_unavailable"
        text = "The production model could not produce a result. The experimental model is not used in its place."
    elif v2["status"] != "ok":
        agreement, status = "insufficient_input", "experimental_unavailable"
        text = f"The production result stands. The experimental model is unavailable for this business: {v2['reason']}"
    elif comp["level"] == "incompatible":
        agreement, status = "not_comparable", "not_comparable"
        text = ("The two models answer different questions, so their results are shown side by side and not compared. "
                "The production result is the primary result.")
    else:
        same = v1["positive"] == v2["positive"]
        agreement = "agree" if same else "disagree"
        status = "agreement" if same else "disagreement"
        text = ("Both models reach the same outcome. The experimental result is supporting evidence only; agreement does "
                "not prove that either is right." if same else
                "Model disagreement: the two results differ and need further assessment. The production result is "
                "unchanged. This says nothing about fraud or document authenticity.")
        if comp["level"] == "full":
            probability = {"shown": True, "v1": v1["probability"], "v2": v2["probability"],
                           "difference": round(abs(v1["probability"] - v2["probability"]), 4), "reason": None}
    return {"compatibility": comp, "agreement": agreement, "probability_comparison": probability,
            "final": {"status": status, "explanation": text, "primary_model": spec1.version,
                      "primary_result": v1.get("result") if v1["status"] == "ok" else None, "combined_probability": None}}


def _base(spec: ModelSpec) -> dict:
    return {"version": spec.version, "name": spec.name, "model_status": spec.status, "outcome": spec.outcome_text,
            "population": spec.population_text, "limitations": list(spec.limitations), "status": "unavailable",
            "probability": None, "threshold": None, "positive": None, "result": None, "reason": None,
            "inputs": {}, "missing": [], "defaulted": [], "warnings": [], "factors": [], "evaluation": {}, "predicted_at": None}


def _timed(fn):
    return _pool.submit(fn).result(timeout=settings.model_timeout_seconds)


def run_model(version: str, features: dict) -> dict:
    """One model on its own inputs. Any load or inference failure stays inside this result."""
    spec = SPECS[version]
    out = _base(spec)
    out["inputs"] = features
    try:
        def infer():
            p, meta = predictor.predict_proba(features, version)
            return p, meta, predictor.explain(features, version) if p is not None else []

        p, meta, factors = _timed(infer)
        if p is None:
            out["status"], out["reason"] = "failed", "The model file is not available."
            logger.error("model %s unavailable: %s", version, meta.get("reason"))
            return out
        threshold = float(meta.get("decision_threshold", 0.5))
        test = meta.get("test") or {}
        out.update(status="ok", probability=round(p, 4), threshold=threshold, positive=p >= threshold,
                   result=spec.positive_text if p >= threshold else spec.negative_text, factors=factors,
                   risk=predictor.risk(p, meta), predicted_at=utcnow().isoformat(),
                   evaluation={"roc_auc": test.get("roc_auc"), "f1": test.get("f1"), "synthetic": meta.get("synthetic"),
                               "dataset": meta.get("dataset")})
    except TimeoutError:
        out["status"], out["reason"] = "failed", "The model took too long to respond."
        logger.error("model %s timed out", version)
    except Exception as e:  # noqa: BLE001 - one model failing must not take the other down
        out["status"], out["reason"], out["error_type"] = "failed", "The model could not process this profile.", type(e).__name__
        logger.exception("model %s failed", version)
    return out


def _primary(db: Session, b: BusinessProfile, fig: dict) -> dict:
    out = run_model(PRIMARY, service.profile_features(db, b, fig))
    # the existing v1 pipeline substitutes neutral values; say so instead of hiding it
    defaulted = [name for name, absent in (("Revenue growth (0 used)", fig["rev_growth"] is None),
                                           ("Profit margin (0 used)", fig["margin"] is None),
                                           ("Average rating (2.5 used, fewer than 3 reviews)",
                                            not (b.average_rating and (b.rating_count or 0) >= 3))) if absent]
    out["defaulted"] = defaulted
    return out


def _experimental(b: BusinessProfile, fig: dict) -> dict:
    spec = SPECS[EXPERIMENTAL]
    try:
        features = service.sec_model_features(b, fig)
    except Exception as e:  # noqa: BLE001
        logger.exception("experimental inputs could not be built")
        return {**_base(spec), "status": "failed", "reason": "The inputs could not be prepared.", "error_type": type(e).__name__}
    required = [label for key, label in V2_REQUIRED.items() if features.get(key) is None]
    if not fig["funding_recorded"]:
        required.append("earlier funding (enter 0 if there was none)")
    missing = [SEC_LABELS[k] for k, v in features.items() if v is None]
    if required:
        return {**_base(spec), "inputs": features, "missing": missing,
                "reason": "Missing " + ", ".join(required) + "."}
    out = run_model(EXPERIMENTAL, features)
    out["missing"] = missing  # filled by the model's own trained imputer, as in its training data
    out["warnings"] = [f"Amounts were converted at {settings.usd_pkr:g} PKR per US dollar.",
                       "\"Earlier funding\" means any recorded prior funding here; in training it meant an earlier Form D."]
    out["warnings"] += _out_of_range(features)
    return out


def _out_of_range(features: dict) -> list[str]:
    """Inputs outside what v2 saw in training; its pipeline clips them."""
    try:
        model, meta = predictor.load(EXPERIMENTAL)
        clip = model.named_steps["clip"]
        return [f"{SEC_LABELS[name]} is outside the training range and was clipped."
                for name, low, high in zip(meta["features"], clip.low_, clip.high_)
                if features.get(name) is not None and not (low - 1e-6 <= features[name] <= high + 1e-6)]
    except Exception:  # noqa: BLE001 - a diagnostic only
        return []


def assess(db: Session, business_id: int) -> dict:
    b = db.get(BusinessProfile, business_id)
    recs = service._records(db, business_id)
    if not recs:
        return {"business_id": business_id, "status": "insufficient_data",
                "message": "Add at least one year of financial data to run the assessment."}
    fig = service.figures(b, recs)
    v1 = _primary(db, b, fig)
    v2 = _experimental(b, fig)
    outcome = compare(v1, v2, SPECS[PRIMARY], SPECS[EXPERIMENTAL])
    shared = sorted(set(v1["inputs"]) & set(v2["inputs"]))
    result = {"business_id": business_id, "status": "ok", "latest_year": recs[-1].year, "v1": v1, "v2": v2, **outcome,
              "data": {"shared_inputs": shared, "v1_only": sorted(set(v1["inputs"]) - set(shared)),
                       "v2_only": sorted(set(v2["inputs"]) - set(shared))},
              "disclaimer": "Model estimates for decision support only; not investment advice and separate from the Trust Score."}
    _store(db, result)
    return result


def _store(db: Session, result: dict) -> None:
    """One row per distinct outcome, not one per page view."""
    v1, v2 = result["v1"], result["v2"]
    stable = [[m["version"], m["status"], m["inputs"], m["probability"], m["reason"]] for m in (v1, v2)]
    stable.append(result["final"]["status"])
    fingerprint = hashlib.sha256(json.dumps(stable, sort_keys=True, default=str).encode()).hexdigest()
    try:
        last = db.scalar(select(ModelComparison).where(ModelComparison.business_id == result["business_id"])
                         .order_by(ModelComparison.id.desc()).limit(1))
        if last is not None and last.input_hash == fingerprint:
            result["id"], result["computed_at"] = last.id, service._iso(last.created_at)
            return
        row = ModelComparison(
            business_id=result["business_id"], input_hash=fingerprint, v1_version=v1["version"],
            v1_probability=v1["probability"], v2_version=v2["version"], v2_probability=v2["probability"],
            v2_status=v2["status"], compatibility=result["compatibility"]["level"], agreement=result["agreement"],
            final_status=result["final"]["status"], result=result)
        db.add(row)
        db.commit()
        result["id"], result["computed_at"] = row.id, service._iso(row.created_at)
    except Exception:  # noqa: BLE001 - history must never break the live result
        logger.exception("could not store the model comparison")
        db.rollback()


def history(db: Session, business_id: int, limit: int = 30) -> list[dict]:
    rows = db.scalars(select(ModelComparison).where(ModelComparison.business_id == business_id)
                      .order_by(ModelComparison.id.desc()).limit(limit)).all()
    return [_row(r) for r in rows]


def _row(r: ModelComparison) -> dict:
    return {"id": r.id, "business_id": r.business_id, "computed_at": service._iso(r.created_at),
            "v1_version": r.v1_version, "v1_probability": r.v1_probability, "v2_version": r.v2_version,
            "v2_probability": r.v2_probability, "v2_status": r.v2_status, "compatibility": r.compatibility,
            "agreement": r.agreement, "final_status": r.final_status, "result": r.result}


def logs(db: Session, status: str | None = None, limit: int = 50) -> list[dict]:
    query = select(ModelComparison).order_by(ModelComparison.id.desc()).limit(limit)
    if status:
        query = query.where(ModelComparison.final_status == status)
    return [_row(r) for r in db.scalars(query).all()]


def file_digest(version: str) -> str | None:
    path = predictor.ARTIFACT_DIR / f"funding_model_{version}.joblib"
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def registry() -> dict:
    """Model metadata and file integrity, for administrators."""
    models = []
    for version, spec in SPECS.items():
        try:
            _, meta = predictor.load(version)
        except Exception:  # noqa: BLE001
            logger.exception("model %s metadata unavailable", version)
            meta = {}
        digest = file_digest(version)
        models.append({**asdict(spec), "file_present": digest is not None, "file_unchanged": digest == spec.sha256,
                       "features": meta.get("features"), "trained_at": meta.get("trained_at"),
                       "dataset": meta.get("dataset"), "test": meta.get("test")})
    return {"primary": PRIMARY, "serving_analytics": predictor.MODEL_VERSION, "models": models,
            "compatibility": compatibility(SPECS[PRIMARY], SPECS[EXPERIMENTAL])}
