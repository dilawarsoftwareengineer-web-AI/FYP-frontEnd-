# Business-investor matching

Source: `backend/app/recommendation/scoring.py`. Content-based; there is no training dataset, label or accuracy metric.

## Inputs
* Candidates: Verified businesses (sector, description, type, age, funding sought).
* Investor: sectors, interest text, preferred stages, ticket range.

## Method
* `TfidfVectorizer(lowercase=True, ngram_range=(1, 2))`, fitted at request time on the candidate texts plus the investor text.
* S = cosine similarity, clipped to 0-1.
* T = 1 for a preferred stage, 0.5 for an adjacent stage, 0 otherwise. Stages: early (startup or age < 3), growth (up to 7 years), established.
* A = 1 inside the ticket range, else max(0, 1 - gap / maximum).
* `Match = 0.5*S + 0.3*T + 0.2*A`; ties are broken by Trust Score, then identifier.

## Evaluation
Unit and ordering tests only (`backend/tests/intelligence/test_recommendation.py`). Relevance has not been measured with real investors.

## Limitations
No synonym understanding; no learning from feedback; recomputed on every request.
