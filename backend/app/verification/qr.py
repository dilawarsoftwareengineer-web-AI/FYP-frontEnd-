"""Read QR codes and PDF links on a registration certificate, on this machine, without opening any of them.

A code that decodes, or a link that looks official, proves nothing about the certificate: it can be copied
from another one. This only tells the reviewer what is there and flags what is plainly wrong. No SECP
lookup exists in this project (no authorised service; the official record format is unverified).
"""
from __future__ import annotations

import ipaddress
import logging
from urllib.parse import urlsplit

from app.core.config import settings

logger = logging.getLogger("venturebridge.qr")
OFFICIAL_DOMAIN = "secp.gov.pk"
MAX_LINKS = 10
MESSAGES = {
    "qr_lookalike_address": "A code or link on this certificate needs a reviewer to check it.",
    "qr_unsafe_address": "A code or link on this certificate needs a reviewer to check it.",
    "qr_conflicting_codes": "The codes on this certificate do not agree; a reviewer will check them.",
}


def decode_codes(images) -> list[str]:
    import cv2

    detector, found = cv2.QRCodeDetector(), []
    for image in images:
        try:
            ok, texts, _, _ = detector.detectAndDecodeMulti(image)
            found += [t for t in texts if t] if ok else []
        except cv2.error:
            continue
    return found


def pdf_links(data: bytes) -> list[str]:
    """Web addresses in the link annotations of the first three pages. Nothing is rendered or followed."""
    import ctypes

    import pypdfium2 as pdfium
    import pypdfium2.raw as raw

    out: list[str] = []
    pdf = pdfium.PdfDocument(data)
    try:
        for index in range(min(len(pdf), 3)):
            page = pdf[index]
            pos, link = ctypes.c_int(0), raw.FPDF_LINK()
            while raw.FPDFLink_Enumerate(page.raw, ctypes.byref(pos), ctypes.byref(link)) and len(out) < MAX_LINKS:
                action = raw.FPDFLink_GetAction(link)
                size = raw.FPDFAction_GetURIPath(pdf.raw, action, None, 0) if action else 0
                if 1 < size <= 4096:
                    buf = ctypes.create_string_buffer(size)
                    raw.FPDFAction_GetURIPath(pdf.raw, action, buf, size)
                    out.append(buf.value.decode("utf-8", "replace"))
    finally:
        pdf.close()
    return out


def describe(value: str, source: str) -> dict:
    """What a decoded value is. Query strings and fragments can carry tokens, so they are never kept."""
    try:
        parts = urlsplit(value.strip())
        port = parts.port
    except ValueError:
        return {"source": source, "kind": "address", "verdict": "unsafe", "host": None, "path": None}
    if parts.scheme.lower() not in ("http", "https", "file", "ftp", "javascript", "data"):
        return {"source": source, "kind": "text", "verdict": "not_an_address", "host": None, "path": None}
    host = (parts.hostname or "").lower().rstrip(".")
    try:
        ipaddress.ip_address(host)
        numeric = True
    except ValueError:
        numeric = False
    official = host == OFFICIAL_DOMAIN or host.endswith("." + OFFICIAL_DOMAIN)
    if parts.scheme.lower() != "https" or not host or numeric or parts.username or parts.password or port not in (None, 443):
        verdict = "unsafe"
    elif host in settings.secp_approved_host_list:
        verdict = "approved_host"
    elif official:
        verdict = "official_domain"
    elif "secp" in host:
        verdict = "lookalike"
    else:
        verdict = "other"
    return {"source": source, "kind": "address", "verdict": verdict, "host": host[:200] or None, "path": parts.path[:200]}


def inspect(data: bytes, mime: str, images) -> tuple[dict, list[str]]:
    """(evidence for the reviewer, finding codes that need review). Never raises."""
    try:
        values = [(v, "qr") for v in decode_codes(images)]
        if mime == "application/pdf":
            values += [(v, "pdf_link") for v in pdf_links(data)]
    except Exception as exc:  # noqa: BLE001 - reading a code must never stop verification
        logger.warning("code reading failed: %s", type(exc).__name__)
        return {"status": "unavailable", "items": []}, []
    items = [describe(v, source) for v, source in values[:MAX_LINKS]]
    codes = []
    if any(i["verdict"] == "lookalike" for i in items):
        codes.append("qr_lookalike_address")
    if any(i["verdict"] == "unsafe" for i in items):
        codes.append("qr_unsafe_address")
    if len({v for v, source in values if source == "qr"}) > 1:
        codes.append("qr_conflicting_codes")
    return {"status": "read" if items else "none_found", "lookup": "not_performed", "items": items}, codes
