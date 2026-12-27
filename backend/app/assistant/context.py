"""Builds the authorised facts the assistant may see for one question.

Only data the signed-in user can already open in the application is included:
a business sees its own figures; an investor sees their own preferences and the
public fields and analytics of Verified businesses; an admin sees queue counts.
Never: CNIC, owner name, email, documents, message contents or another investor.
"""
from __future__ import annotations

import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import app.database.models as m
from app.assistant import knowledge

MAX_FACTS = 14

TOPICS = {
    "trust": r"trust|verif|badge|document|upload",
    "ranking": r"tier|rank|position|level|improve|better",
    "funding": r"predict|probab|chance|fund|risk|model|improve",
    "health": r"health|runway|burn|expense|cash|roi|profit|revenue|growth|margin|perform|financ",
    "match": r"recommend|match|suggest|invest|which business|opportunit|compare|sector|preference",
}


def topics(text: str) -> set[str]:
    return {name for name, pat in TOPICS.items() if re.search(pat, text, re.I)}


def _money(v) -> str:
    return "not recorded" if v is None else f"PKR {float(v):,.0f}"


def _tier(t) -> str:
    return t.replace("tier_", "Tier ") if t else "not tiered"


def _analytics(db: Session, business_id: int) -> dict:
    from app.analytics import service

    return service.business_analytics(db, business_id, store=False)


def _business_facts(db: Session, b, want: set[str]) -> list[tuple[str, str]]:
    from app.ranking import service as ranking

    facts = [("Profile", f"Your business is {b.name}, a {b.business_type} in the {b.sector} sector, established {b.year_established}, "
                         f"seeking {_money(b.funding_sought)}.")]
    # Always given: without it a follow-up question left the model to take the 70 threshold for the score.
    score = "no Trust Score yet" if b.trust_score is None else f"a Trust Score of {b.trust_score} out of 100"
    facts.append(("Verification", f"You have {score}; badge status: {b.badge.replace('_', ' ')}."))
    if "trust" in want or not want:
        docs = db.execute(select(m.VerificationDocument.doc_type, m.VerificationDocument.status)
                          .where(m.VerificationDocument.business_id == b.id, m.VerificationDocument.removed_at.is_(None))
                          .order_by(m.VerificationDocument.id)).all()
        latest = dict(docs)
        missing = [d for d in ("registration", "tax", "cnic") if d not in latest]
        facts.append(("Documents", "Uploaded: " + (", ".join(f"{k} ({v})" for k, v in latest.items()) or "none")
                      + (f". Still missing: {', '.join(missing)}." if missing else ".")))
    if "ranking" in want or not want:
        d = ranking.detail(db, b, include_advice=True)
        place = f"ranked {d['position']} of {d['total_ranked']}" if d["position"] else d["eligibility"]
        score = "" if d["score"] is None else f", tier score {d['score']:.2f}"
        facts.append(("Tier and rank", f"Your tier is {_tier(b.tier)}{score}; {place}."))
        for s in d.get("suggestions", [])[:2]:
            facts.append(("Improvement", f"{s['factor']} could add up to {s['possible_gain']:.2f} to the tier score. {s['advice']}"))
    if want & {"funding", "health"} or not want:
        a = _analytics(db, b.id)
        if a.get("status") != "ok":
            facts.append(("Analytics", "No financial records yet, so no analytics or prediction."))
        else:
            if a.get("success_percent") is not None and ("funding" in want or not want):
                facts.append(("Funding prediction", f"Model estimate of funding success: {a['success_percent']}% "
                                                    f"({a['risk']} risk). This is an estimate, not a guarantee."))
                for f in (a.get("contributions") or [])[:3]:
                    facts.append(("Prediction factor", f"{f['label']} {'raises' if f['effect'] > 0 else 'lowers'} the estimate."))
            facts.append(("Health", f"Health Score {a['health_score']} out of 100"
                          + (f", runway {a['runway']} months." if a.get("runway") is not None else ".")))
            recs = db.scalars(select(m.FinancialRecord).where(m.FinancialRecord.business_id == b.id)
                              .order_by(m.FinancialRecord.year.desc()).limit(3)).all()
            for r in reversed(recs):
                extra = f", profit margin {float(r.profit_margin):g}%" if r.profit_margin is not None else ""
                facts.append(("Financials", f"Year {r.year}: revenue {_money(r.revenue)}{extra}."))
    return facts


def _public_business(db: Session, b, want: set[str]) -> list[tuple[str, str]]:
    from app.ranking import service as ranking

    pos = ranking.positions(db, [b.id]).get(b.id, {})
    text = (f"{b.name}: {b.business_type} in {b.sector}, Trust Score {b.trust_score}, {_tier(b.tier)}"
            + (f", ranked {pos['position']}" if pos else "") + f", seeking {_money(b.funding_sought)}")
    if want & {"funding", "health", "match"}:
        a = _analytics(db, b.id)
        if a.get("success_percent") is not None:
            text += f", model funding estimate {a['success_percent']}% ({a['risk']} risk), health {a['health_score']}"
    return [("Business " + b.name, text + ".")]


def _mentioned(db: Session, question: str) -> list:
    """Verified businesses whose name appears in the question."""
    q = question.lower()
    rows = db.scalars(select(m.BusinessProfile).where(m.BusinessProfile.badge == "verified").limit(2000)).all()
    return [b for b in rows if len(b.name) >= 4 and b.name.lower() in q][:3]


def _investor_facts(db: Session, user, question: str, want: set[str]) -> list[tuple[str, str]]:
    p = db.scalar(select(m.InvestorProfile).where(m.InvestorProfile.user_id == user.id))
    facts: list[tuple[str, str]] = []
    named = _mentioned(db, question)
    for b in named:
        facts += _public_business(db, b, want | {"funding"})
    if p is None:
        return facts
    if "match" in want or "ranking" in want or (not want and not named):
        facts.append(("Preferences", f"Your sectors: {', '.join(p.sector_list) or 'none'}; stages: {', '.join(p.stages or []) or 'none'}; "
                                     f"ticket {_money(p.ticket_min)} to {_money(p.ticket_max)}."))
    if "match" in want and not named:
        rows = db.execute(select(m.Recommendation, m.BusinessProfile)
                          .join(m.BusinessProfile, m.BusinessProfile.id == m.Recommendation.business_id)
                          .where(m.Recommendation.investor_id == p.id, m.BusinessProfile.badge == "verified")
                          .order_by(m.Recommendation.score.desc()).limit(3)).all()
        for rec, b in rows:
            facts.append(("Recommendation", f"{b.name}: match {round(rec.score * 100)}%, {b.sector}, {_tier(b.tier)}, Trust Score {b.trust_score}."))
        if not rows:
            facts.append(("Recommendation", "No recommendations are cached yet; open the Recommendations page to compute them."))
    return facts


def _admin_facts(db: Session) -> list[tuple[str, str]]:
    def count(model, *where) -> int:
        return db.scalar(select(func.count()).select_from(model).where(*where)) or 0

    return [("Queues", f"Pending verifications: {count(m.BusinessProfile, m.BusinessProfile.badge == 'pending')}; "
                       f"open fraud alerts: {count(m.FraudAlert, m.FraudAlert.status == 'open')}; "
                       f"reviews awaiting moderation: {count(m.Review, m.Review.status == 'pending')}.")]


def build(db: Session, user, question: str, previous_question: str = "") -> tuple[dict, list[str]]:
    """Return (context for the model, labels of the data used)."""
    want = topics(question) or topics(previous_question)
    facts: list[tuple[str, str]] = []
    if user.role == "business":
        b = db.scalar(select(m.BusinessProfile).where(m.BusinessProfile.user_id == user.id))
        if b is not None:
            facts = _business_facts(db, b, want)
    elif user.role == "investor":
        facts = _investor_facts(db, user, question, want)
    elif user.role == "admin":
        facts = _admin_facts(db)
    help_ = knowledge.retrieve(question, user.role)
    ctx: dict = {"role": user.role}
    if facts:
        ctx["facts"] = [text for _, text in facts[:MAX_FACTS]]
    if help_:
        ctx["platform_help"] = [text for _, text in help_]
    labels = list(dict.fromkeys([label for label, _ in facts[:MAX_FACTS]] + [f"Help: {t}" for t, _ in help_]))
    return ctx, labels
