"""QR codes and PDF links on certificates: read locally, never opened. Every address is invented."""
from __future__ import annotations

import io

import cv2
import numpy as np
import pytest

from app.core.config import settings
from app.verification import qr


def _code(text: str) -> np.ndarray:
    small = cv2.QRCodeEncoder.create().encode(text)
    big = cv2.resize(small, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    return cv2.cvtColor(cv2.copyMakeBorder(big, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255), cv2.COLOR_GRAY2BGR)


@pytest.mark.parametrize("value,verdict", [
    ("https://eservices.secp.gov.pk/verify/abc?token=SECRET", "official_domain"),
    ("https://secp.gov.pk.example.com/verify", "lookalike"), ("https://secp-verify.example.net/x", "lookalike"),
    ("http://secp.gov.pk/verify", "unsafe"), ("https://user:pw@secp.gov.pk/x", "unsafe"),
    ("https://10.0.0.5/x", "unsafe"), ("https://secp.gov.pk:8443/x", "unsafe"), ("javascript:alert(1)", "unsafe"),
    ("https://registrar.example.org/c/1", "other"), ("CUIN 0012345", "not_an_address"),
])
def test_each_address_is_judged_and_tokens_are_dropped(value, verdict):
    out = qr.describe(value, "qr")
    assert out["verdict"] == verdict
    assert "SECRET" not in str(out)


def test_only_a_configured_exact_host_is_approved(monkeypatch):
    monkeypatch.setattr(settings, "secp_approved_hosts", "eservices.secp.gov.pk")
    assert qr.describe("https://eservices.secp.gov.pk/a", "qr")["verdict"] == "approved_host"
    assert qr.describe("https://x.eservices.secp.gov.pk/a", "qr")["verdict"] == "official_domain"


def test_a_code_is_decoded_from_the_page_and_no_lookup_is_claimed():
    evidence, problems = qr.inspect(b"", "image/png", [_code("https://secp-verify.example.net/c/9")])
    assert evidence["status"] == "read" and evidence["lookup"] == "not_performed"
    assert evidence["items"][0]["host"] == "secp-verify.example.net" and problems == ["qr_lookalike_address"]


def test_two_different_codes_conflict_and_no_code_is_not_a_fault():
    _, problems = qr.inspect(b"", "image/png", [_code("https://secp.gov.pk/a"), _code("https://secp.gov.pk/b")])
    assert problems == ["qr_conflicting_codes"]
    evidence, problems = qr.inspect(b"", "image/png", [np.full((200, 200, 3), 255, np.uint8)])
    assert (evidence["status"], problems) == ("none_found", [])


def test_pdf_link_annotations_are_listed_without_being_followed():
    reportlab = pytest.importorskip("reportlab.pdfgen.canvas")
    buf = io.BytesIO()
    page = reportlab.Canvas(buf)
    page.drawString(72, 720, "Certificate")
    page.linkURL("https://secp-check.example.net/r?id=1", (72, 700, 200, 730))
    page.save()
    assert qr.pdf_links(buf.getvalue()) == ["https://secp-check.example.net/r?id=1"]
    evidence, problems = qr.inspect(buf.getvalue(), "application/pdf", [])
    assert evidence["items"][0]["source"] == "pdf_link" and problems == ["qr_lookalike_address"]
