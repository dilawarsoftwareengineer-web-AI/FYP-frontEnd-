"""Guarded fetch for a SECP certificate record, for the day an authorised service exists.

Nothing uses the network unless ``SECP_REMOTE_LOOKUP`` is on, the exact host is in
``SECP_APPROVED_HOSTS`` and a parser for the documented record format has been registered. None
ships with the project: the format is unverified and no permission has been obtained, so every
check stays a reviewer's manual one. A web page answering is never treated as confirmation.
"""
from __future__ import annotations

import ipaddress
import socket
import ssl
from typing import Callable
from urllib.parse import urlsplit

import httpx

from app.core.config import settings
from app.trust import providers
from app.trust.providers import Lookup

MAX_BYTES = 256 * 1024
TIMEOUT_SECONDS = 10.0
CONTENT_TYPES = ("application/json", "text/html")
STOP_SIGNS = (b"captcha", b"recaptcha", b'type="password"', b"access denied")


class Blocked(Exception):
    """The lookup was refused or could not be trusted; the reason is safe to record."""


def _public_address(host: str, resolve: Callable = socket.getaddrinfo) -> str:
    try:
        found = {info[4][0] for info in resolve(host, 443, type=socket.SOCK_STREAM)}
    except OSError as e:
        raise Blocked("host_not_resolved") from e
    # Every answer must be public: one private record is enough to refuse the name.
    if not found or any(not ipaddress.ip_address(a).is_global for a in found):
        raise Blocked("address_not_public")
    return sorted(found)[0]


def fetch_record(url: str, *, client: httpx.Client | None = None, resolve: Callable = socket.getaddrinfo) -> bytes:
    """The record's bytes, or ``Blocked``. Redirects are never followed."""
    if not settings.secp_remote_lookup:
        raise Blocked("remote_lookup_disabled")
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    try:
        port = parts.port
    except ValueError as e:
        raise Blocked("bad_port") from e
    if parts.scheme != "https" or parts.username or parts.password or port not in (None, 443):
        raise Blocked("unsupported_address")
    if host not in settings.secp_approved_host_list:
        raise Blocked("host_not_approved")
    # Connect to the address that was checked, so the name cannot change in between.
    address = _public_address(host, resolve)
    netloc = f"[{address}]" if ":" in address else address
    target = parts._replace(netloc=netloc, fragment="").geturl()
    own = client is None
    client = client or httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False, trust_env=False,
                                    verify=ssl.create_default_context())
    try:
        with client.stream("GET", target, headers={"Host": host}, extensions={"sni_hostname": host}) as r:
            if r.status_code != 200:
                raise Blocked("redirect" if 300 <= r.status_code < 400 else f"http_{r.status_code}")
            if r.headers.get("content-type", "").split(";")[0].strip().lower() not in CONTENT_TYPES:
                raise Blocked("unexpected_content_type")
            body = bytearray()
            for chunk in r.iter_bytes():
                body += chunk
                if len(body) > MAX_BYTES:
                    raise Blocked("response_too_large")
    except httpx.HTTPError as e:
        raise Blocked("unreachable") from e
    finally:
        if own:
            client.close()
    if any(sign in bytes(body).lower() for sign in STOP_SIGNS):
        raise Blocked("access_restricted")
    return bytes(body)


class SecpConnector:
    """``parse`` turns the documented record into (registration number, legal name), or None when it does not fit."""

    mode = "official_api"

    def __init__(self, parse: Callable[[bytes], tuple[str, str] | None], **transport):
        self.parse, self.transport = parse, transport

    def lookup(self, identifiers: dict) -> Lookup:
        try:
            record = self.parse(fetch_record(identifiers.get("certificate_url") or "", **self.transport))
        except Blocked as e:
            return Lookup("unavailable", str(e))
        if record is None:
            return Lookup("unavailable", "record_format_changed")
        number, name = record
        same_number = number.strip().lstrip("0") == str(identifiers.get("registration_number") or "").strip().lstrip("0")
        same_name = " ".join(name.split()).casefold() == " ".join(str(identifiers.get("legal_name") or "").split()).casefold()
        # A genuine record copied from another company is a conflict, not a confirmation.
        return Lookup("confirmed" if same_number and same_name else "mismatch", "secp-record", same_number, same_name)


def register(parse: Callable[[bytes], tuple[str, str] | None]) -> bool:
    """Switch the SECP check to automatic mode. Refused while the switch is off or no host is approved."""
    if not (settings.secp_remote_lookup and settings.secp_approved_host_list):
        return False
    providers.PROVIDERS["secp_incorporation"] = SecpConnector(parse)
    return True
