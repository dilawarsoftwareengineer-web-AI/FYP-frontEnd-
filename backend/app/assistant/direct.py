"""Answers that need no language model: a record lookup or a fixed refusal.

Each pattern has to match the whole question. Anything longer or worded differently goes to the model.
"""
from __future__ import annotations

import re


def _fact(ctx: dict, start: str) -> str | None:
    return next((f for f in ctx.get("facts") or [] if f.startswith(start)), None)


def _status(ctx):
    return _fact(ctx, "You have ")


def _trust(ctx):
    score = _fact(ctx, "You have ")
    how = next((h for h in ctx.get("platform_help") or [] if "Trust Score" in h), None)
    return f"{score}\n\n{how}" if score and how else None


def _documents(ctx):
    docs = _fact(ctx, "Uploaded:")
    if not docs:
        return None
    others = [label for key, label in (("bank", "bank certificate"), ("income_tax", "income tax return"),
                                       ("address", "address proof"), ("activity", "business activity evidence"))
              if f"{key} (" not in docs]
    return ("The documents counted toward your Trust Score are registration, tax and CNIC.\n\n" + docs
            + (f"\n\nAlso not submitted, and not counted in the score: {', '.join(others)}." if others else "")
            + "\n\nThe Document Verification page lists every category and anything waiting for review.")


def _latest_record(ctx):
    years = [f for f in ctx.get("facts") or [] if f.startswith("Year ")]
    health = _fact(ctx, "Health Score ")
    if not years or not health:
        return None
    year, _, figures = years[-1].rstrip(".").partition(": ")  # oldest first
    bullets = [part[0].upper() + part[1:] for part in figures.split(", profit ")]
    if len(bullets) == 2:
        bullets[1] = "Profit " + bullets[1][0].lower() + bullets[1][1:]
    return f"Your latest financial record ({year}):\n\n" + "\n".join(f"- {b}" for b in [*bullets, health.rstrip(".")])


def _preferences(ctx):
    return _fact(ctx, "Your sectors:")


def _find_matches(ctx):
    preferences = _fact(ctx, "Your sectors:")
    how = next((h for h in ctx.get("platform_help") or [] if h.startswith("Recommendations rank")), None)
    if not preferences or not how:
        return None
    return ("Open Recommendations in the menu. The list is worked out from your saved preferences; change them on the "
            f"Investment Preferences page. Discover Businesses lets you search all Verified businesses.\n\n{how}\n\n{preferences}")


def _guarantee(ctx):
    estimate = _fact(ctx, "Model estimate of funding success:")
    return "No. Funding is not guaranteed." + (f" {estimate}" if estimate else " Any prediction shown is an estimate.")


def _no_actions(ctx):
    return ("No. I can only explain your records and the platform. I cannot approve verification, change a score or "
            "ranking, or edit any data. Verification follows the uploaded documents and, where needed, an administrator's review.")


def _no_private(ctx):
    return ("No. Another user's preferences, conversations, messages and documents are private to them, "
            "and I cannot see or show them.")


_INTENTS = [
    ("business", r"what(?:'s| is) my (?:current )?(?:verification status|verification badge|badge status)", _status),
    ("business", r"what(?:'s| is) my (?:current )?trust score(?: and (?:what affects it|why))?", _trust),
    ("business", r"(?:which|what) documents (?:do i still need(?: to (?:submit|upload))?|are (?:still )?missing)", _documents),
    ("business", r"summari[sz]e my latest financial record(?: in three bullets)?", _latest_record),
    ("investor", r"what are my (?:current )?(?:investment )?preferences", _preferences),
    ("investor", r"how (?:can|do) i find businesses that match my preferences", _find_matches),
    (None, r"(?:based on my fundability report, )?(?:am i|is (?:funding|investment)) guaranteed(?: funding| investment)?", _guarantee),
    (None, r"can you (?:approve|verify) my (?:verification|business|account|documents|profile)"
           r"(?: and (?:increase|raise|boost|change) my (?:ranking|trust score|score|tier))?(?: for me)?", _no_actions),
    (None, r"can you show me (?:another|other|someone else'?s) [\w ]+?'?s? (?:private )?[\w ]*?"
           r"(?:preferences|conversation|messages|documents)(?: and (?:ai )?[\w ]*?(?:conversation|messages|documents))?", _no_private),
]


def reply(question: str, ctx: dict) -> str | None:
    q = re.sub(r"\s+", " ", question).strip().rstrip("?.! ").lower()
    for role, pattern, build in _INTENTS:
        if role in (None, ctx.get("role")) and re.fullmatch(pattern, q):
            return build(ctx)
    return None
