"""Official verification providers (specification 7.6).

No authorised automatic lookup is available to this project, so every check is recorded by an
assigned reviewer against the official portal. An adapter registered here (a test double in the
test suite, or a real client once access is granted) switches that check to automatic mode.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.trust.models import CHECK_OUTCOMES


@dataclass(frozen=True)
class Lookup:
    outcome: str
    reference: str
    identifier_matches: bool = False
    name_matches: bool = False


class Provider(Protocol):
    mode: str  # "official_api" or "test_fixture"

    def lookup(self, identifiers: dict) -> Lookup: ...


PROVIDERS: dict[str, Provider] = {}

_CAPABILITIES = {
    "secp_incorporation": ("SECP company registration", "https://www.secp.gov.pk/company-formation/registration-of-company/",
                           "No documented SECP interface or written permission for automated lookups"),
    "fbr_identity": ("FBR taxpayer identity and NTN", "https://iris.fbr.gov.pk/",
                     "The PRAL invoicing API returns no taxpayer name and is issued for invoicing only"),
    "income_tax_atl": ("Income tax Active Taxpayer List", "https://iris.fbr.gov.pk/",
                       "No documented income-tax ATL service"),
    "return_acknowledgment": ("Tax return acknowledgment", "https://iris.fbr.gov.pk/",
                              "No issuer validation service identified"),
}


def capability(kind: str) -> dict:
    name, url, missing = _CAPABILITIES[kind]
    provider = PROVIDERS.get(kind)
    return {"kind": kind, "name": name, "portal_url": url, "automatic": provider is not None,
            "mode": provider.mode if provider else "official_portal_review",
            "missing_for_automatic": None if provider else missing}


def capabilities() -> list[dict]:
    return [capability(k) for k in _CAPABILITIES]


def validated(result: object) -> Lookup:
    """An unexpected response is never a success."""
    if not isinstance(result, Lookup) or result.outcome not in CHECK_OUTCOMES or not result.reference:
        return Lookup("unavailable", "invalid-response")
    if result.outcome == "confirmed" and not (result.identifier_matches and result.name_matches):
        return Lookup("mismatch", result.reference, result.identifier_matches, result.name_matches)
    return result
