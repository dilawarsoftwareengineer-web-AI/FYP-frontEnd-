"""Short platform help articles, retrieved by TF-IDF similarity to the question.

Keep these in step with the code they describe (tiering.py, engine.py, metrics.py, scoring.py).
"""
from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# (title, roles or None for everyone, keywords, text)
ARTICLES = [
    ("Trust Score", None, "trust score verification badge verified calculated documents",
     "The Trust Score (0 to 100) measures how well your three documents match your profile and pass format checks: "
     "45% text similarity, 35% rule checks, 20% completeness. 70 or more with all three readable gives the Verified badge. "
     "A fraud indicator keeps the badge Pending until an administrator reviews it. It does not predict investment success."),
    ("Document verification", {"business"}, "upload document registration tax cnic verify pending rejected how",
     "Open Document Verification. Each document has its own section: NTN certificate, income tax return, bank "
     "certificate, address proof, business activity evidence and CNIC (front and back), plus the business "
     "registration certificate. Enter your NTN and business address there. The Trust Score uses the registration "
     "certificate, NTN certificate and CNIC front; the others are supporting evidence, and a mismatch sends the "
     "submission to an administrator. Checking is document-based and not confirmed with FBR, SECP or NADRA."),
    ("Tiers", None, "tier tiers ranking rank level promotion demotion calculated meaning",
     "Only Verified businesses are tiered. The tier score is 35% revenue, 30% revenue growth, 15% business age, "
     "10% Trust Score and 10% investor rating. Tier 1 needs 0.70 or more and three years of figures, Tier 2 needs 0.40, "
     "otherwise Tier 3. Fewer than two years of figures means Tier 3. Ratings count after three investors have rated."),
    ("Ranking position", None, "rank position leaderboard order compare businesses",
     "Ranked businesses are ordered by tier, then tier score, then Trust Score, then age. See the Tier and Ranking page."),
    ("Funding prediction", None, "funding success probability prediction chance model risk estimate",
     "The funding probability is a statistical model's estimate from your financial figures. It is an estimate, "
     "not a guarantee. The Predictive Analytics page shows the factors behind it and past predictions."),
    ("Health score and runway", None, "health score runway burn rate expenses cash months",
     "Health Score (0 to 100) combines revenue growth, customer growth, profit margin (and runway for startups) and "
     "previous funding. Runway is cash balance divided by monthly expenses, in months."),
    ("Recommendations", {"investor", "business"}, "recommendation match matching investors suggested score why",
     "Recommendations rank Verified businesses for an investor: 50% overlap between your sectors and interests and the "
     "business description, 30% stage match, 20% funding sought against your ticket range."),
    ("Improving a profile", {"business"}, "improve better increase raise profile score advice suggestions",
     "To improve: keep the profile and every financial year up to date, upload matching documents, describe the business "
     "clearly with its sector, and follow the suggestions on the Tier and Ranking page."),
    ("Messaging", None, "message chat investor contact introduction encrypted passphrase",
     "Matched investors and businesses can chat. Messages are end-to-end encrypted: you set a chat passphrase, and a "
     "forgotten passphrase cannot be recovered."),
    ("Finding pages (business)", {"business"}, "where find page navigate menu open how do i",
     "Business menu: Overview, Business Profile, Financial Records, Document Verification, Ranking, Predictive Analytics, "
     "Fundability Report, Ratings and Reviews, Interested Investors, Messages, AI Assistant."),
    ("Finding pages (investor)", {"investor"}, "where find page navigate menu open how do i discover compare search",
     "Investor menu: Overview, Recommendations, Discover Businesses, Rankings, Compare Businesses, Investment Preferences, "
     "Portfolio Showcase, Reviews, Messages, AI Assistant."),
    ("Administration", {"admin"}, "admin verification queue fraud alerts moderation users audit jobs",
     "Admin menu: Users, Document Verification, Fraud Alerts, Review Moderation, Reports, Audit Logs, Platform Analytics, "
     "Background Jobs. Every decision needs a reason and is audited."),
]


def retrieve(question: str, role: str, k: int = 2, threshold: float = 0.08) -> list[tuple[str, str]]:
    pool = [a for a in ARTICLES if a[1] is None or role in a[1]]
    corpus = [f"{a[0]} {a[2]} {a[2]} {a[3]}" for a in pool] + [question]
    matrix = TfidfVectorizer(lowercase=True, stop_words="english", sublinear_tf=True).fit_transform(corpus)
    sims = cosine_similarity(matrix[len(pool)], matrix[: len(pool)])[0]
    ranked = sorted(zip(sims, pool), key=lambda t: -t[0])[:k]
    return [(a[0], a[3]) for s, a in ranked if s >= threshold]
