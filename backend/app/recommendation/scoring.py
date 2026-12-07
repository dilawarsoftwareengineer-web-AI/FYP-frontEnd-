"""Pure recommendation scoring (SRS Algorithm 1, BR-5)."""
from __future__ import annotations

from dataclasses import dataclass

# Imported at module load (i.e. server start) on purpose: a cold scikit-learn import
# took 9-13 s on the dev laptop and would otherwise land on the first request.
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

STAGE_ORDER = ("early", "growth", "established")
W_S, W_T, W_A = 0.5, 0.3, 0.2


def stage_of(business_type: str | None, age_years: float) -> str:
    """early if age < 3 or startup; growth if 3-7 years; established if > 7."""
    if business_type == "startup" or age_years < 3:
        return "early"
    if age_years <= 7:
        return "growth"
    return "established"


def stage_match(stage: str, investor_stages) -> float:
    stages = {s.lower() for s in (investor_stages or [])}
    if stage in stages:
        return 1.0
    i = STAGE_ORDER.index(stage)
    if any(STAGE_ORDER[j] in stages for j in (i - 1, i + 1) if 0 <= j < len(STAGE_ORDER)):
        return 0.5
    return 0.0


def amount_compat(funding: float, tmin: float, tmax: float) -> float:
    if tmax is None or tmax <= 0:
        return 0.0
    if tmin <= funding <= tmax:
        return 1.0
    gap = (tmin - funding) if funding < tmin else (funding - tmax)
    return max(0.0, 1.0 - gap / tmax)


def sector_similarities(investor_text: str, business_texts: list[str]) -> list[float]:
    if not business_texts:
        return []
    corpus = list(business_texts) + [investor_text or ""]
    try:
        V = TfidfVectorizer(lowercase=True, ngram_range=(1, 2)).fit_transform(corpus)
    except ValueError:  # empty vocabulary
        return [0.0] * len(business_texts)
    sims = cosine_similarity(V[len(business_texts)], V[: len(business_texts)])[0]
    return [float(max(0.0, min(1.0, s))) for s in sims]


@dataclass
class Candidate:
    business_id: int
    sector_text: str
    stage: str
    funding_sought: float
    trust_score: int | None


def explain(S: float, T: float, A: float, stage: str) -> list[str]:
    out = []
    out.append("Strong sector/interest overlap" if S >= 0.5 else "Some sector overlap" if S > 0.1 else "Little sector overlap with your interests")
    out.append(f"Stage '{stage}' is one of your preferred stages" if T == 1.0 else
               f"Stage '{stage}' is adjacent to your preferred stages" if T == 0.5 else f"Stage '{stage}' is outside your preferred stages")
    out.append("Funding sought is within your ticket range" if A == 1.0 else
               "Funding sought is near your ticket range" if A > 0 else "Funding sought is far from your ticket range")
    return out


def rank(investor_text: str, investor_stages, tmin: float, tmax: float, candidates: list[Candidate]) -> list[dict]:
    sims = sector_similarities(investor_text, [c.sector_text for c in candidates])
    rows = []
    for c, S in zip(candidates, sims):
        T = stage_match(c.stage, investor_stages)
        A = amount_compat(c.funding_sought, tmin, tmax)
        score = W_S * S + W_T * T + W_A * A
        rows.append({"business_id": c.business_id, "score": round(score, 4), "sector_sim": round(S, 4), "stage_match": T,
                     "amount_compat": round(A, 4), "trust_score": c.trust_score, "stage": c.stage,
                     "explanation": explain(S, T, A, c.stage)})
    rows.sort(key=lambda r: (-r["score"], -(r["trust_score"] or 0), r["business_id"]))
    return rows
