"""Turns a question plus authorised context into an answer.

The language model writes the answer. Its figures are then checked against the
context; if it invents any, or is unavailable or too slow, the reply is composed
directly from platform records instead and labelled as such.
"""
from __future__ import annotations

import logging
import re

from app.assistant import direct, privacy, provider

logger = logging.getLogger("venturebridge.assistant")

_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?%?")


def _norm(n: str) -> str:
    n = n.replace(",", "").rstrip("%")
    return n.rstrip("0").rstrip(".") if "." in n else n


# A hyphen after a digit is a range ("40-50%"), not a minus sign.
_PERCENT = re.compile(r"(?<![\w.])([-\u2212]?)(\d[\d,]*(?:\.\d+)?)\s*(?:%|percent\b)", re.IGNORECASE)


def _percentages(text: str) -> set[str]:
    return {("-" if sign else "") + _norm(n) for sign, n in _PERCENT.findall(text)}


def unsupported_figures(answer: str, sources: str) -> list[str]:
    """Figures in the answer (two or more digits, decimals or percentages) absent from the sources.

    A percentage has to appear as a percentage, with the same sign.
    """
    known = {_norm(x) for x in _NUMBER.findall(sources)}
    bad = [f"{p}%" for p in sorted(_percentages(answer) - _percentages(sources))]
    for raw in _NUMBER.findall(answer):
        n = _norm(raw)
        if (len(n) >= 2 or raw.endswith("%")) and n not in known:
            bad.append(raw)
    return bad


_OWN_TIER = re.compile(r"\b(?:your (?:business(?:'s)? )?(?:current )?tier is|you(?:r business)? (?:are|is|falls?)(?: currently)?"
                       r"(?: (?:in|into))?)\s+(Tier \d)", re.IGNORECASE)


def contradicts_tier(answer: str, facts: list[str]) -> bool:
    """True if the reply puts the user in a different tier from the one on record."""
    current = re.search(r"Your tier is (Tier \d)", " ".join(facts))
    return bool(current) and any(t.title() != current.group(1) for t in _OWN_TIER.findall(answer))


# "Your Trust Score is 70" is a claim about a record; "a Trust Score of 70 or more" is the threshold.
_SCORE_CLAIM = r"{name}(?:\s+is|\s+of|\s*:|\s+stands\s+at)\s*\**(\d{{1,3}})(?!\d|\**\s*(?:or more|or higher|or above|\+))"


def contradicts_scores(answer: str, facts: list[str]) -> bool:
    """True if the reply states a Trust or Health Score that no record in the context holds."""
    recorded = " ".join(facts)
    for name in ("trust score", "health score"):
        known = set(re.findall(name + r"(?: of)? (\d{1,3})", recorded, re.IGNORECASE))
        said = re.findall(_SCORE_CLAIM.format(name=name), answer, re.IGNORECASE)
        unscored = name == "trust score" and "no Trust Score yet" in recorded
        if (known or unscored) and any(v not in known for v in said):
            return True
    return False


# "This badge is currently pending" is about the user's record; "the badge stays Pending until" is the rule.
_OWN_BADGE = re.compile(r"\b(?:(?:your|this) (?:business(?:'s)? )?(?:verification )?(?:badge(?: status)?|status|business)"
                        r"(?: status)? (?:is|remains)|you are|your business has been)"
                        r"(?: currently| now| still)?[ *]+(not[ -]verified|unverified|verified|pending)", re.IGNORECASE)


def contradicts_badge(answer: str, facts: list[str]) -> bool:
    """True if the reply gives the user a verification status other than the recorded one."""
    current = re.search(r"badge status: (not verified|verified|pending)", " ".join(facts))
    if not current:
        return False
    said = {"unverified": "not verified", "not-verified": "not verified"}
    return any(said.get(v.lower(), v.lower()) != current.group(1) for v in _OWN_BADGE.findall(answer))


def platform_answer(ctx: dict) -> str:
    lines = []
    facts, help_ = ctx.get("facts") or [], ctx.get("platform_help") or []
    if help_:
        lines.append(help_[0])
    if facts:
        lines.append("From your Venture Bridge records:\n" + "\n".join(f"- {f}" for f in facts[:8]))
    if not lines:
        return ("I don't have information on that. I can help with Trust Scores, verification, tiers and ranking, "
                "funding predictions, financial indicators, recommendations and finding pages.")
    return "\n\n".join(lines)


def answer(question: str, ctx: dict, history: list[dict] | None = None, on_partial=None, stopped=None) -> dict:
    """Return {"text", "source": "records"|"model"|"platform", "notice", "failure"}; never raises provider errors.

    `on_partial` receives the finished sentences of a reply still being written, only while they pass the checks.
    """
    failure = notice = None
    direct_text = direct.reply(question, ctx)
    if direct_text:
        return {"text": direct_text, "source": "records", "notice": None, "failure": None}
    facts = ctx.get("facts", [])
    sources = " ".join([provider.PLATFORM_FACTS, question, *facts, *ctx.get("platform_help", [])])
    shown = ""

    def wrong(text: str) -> bool:
        return (bool(unsupported_figures(text, sources)) or contradicts_tier(text, facts)
                or contradicts_scores(text, facts) or contradicts_badge(text, facts))

    def partial(text: str) -> bool:
        nonlocal shown
        if stopped and stopped():
            return False
        done = provider.complete_sentences(text)
        if done == text or done == shown:  # no sentence finished since the last one shown
            return True
        safe = privacy.redact(done)
        if wrong(safe):
            return False  # stop generating; the whole reply is replaced below
        shown = done
        on_partial(safe)
        return True

    try:
        extra = {"history": history} if history else {}
        if on_partial:
            extra["on_text"] = partial
        text = privacy.redact((provider.ask(question, ctx, **extra) or "").strip())
        invented = unsupported_figures(text, sources)
        if not text:
            failure, notice = "assistant_error", "The language model returned an empty reply, so this answer comes from platform records."
        elif invented:
            logger.warning("model answer contained unsupported figures; replaced")
            failure, notice = "unsupported_figures", ("The language model quoted figures that are not in your records, "
                                                      "so this answer comes from platform records instead.")
        elif contradicts_tier(text, facts) or contradicts_scores(text, facts) or contradicts_badge(text, facts):
            logger.warning("model answer contradicted a recorded tier, score or status; replaced")
            failure, notice = "contradiction", ("The language model contradicted your records, "
                                                "so this answer comes from platform records instead.")
        else:
            return {"text": text, "source": "model", "notice": None, "failure": None}
    except provider.ProviderUnavailable:
        failure, notice = "assistant_unavailable", "No language model is configured; this answer comes from platform records."
    except provider.ProviderTimeout:
        failure, notice = "assistant_timeout", "The language model took too long; this answer comes from platform records."
    except provider.ProviderError as exc:
        logger.warning("assistant provider error: %s", exc)
        failure, notice = "assistant_error", "The language model is temporarily unavailable; this answer comes from platform records."
    return {"text": platform_answer(ctx), "source": "platform", "notice": notice, "failure": failure}
