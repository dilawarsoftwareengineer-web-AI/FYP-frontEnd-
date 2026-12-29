"""The SECP transport guard, against a stand-in server. No real service is contacted."""
import httpx
import pytest

from app.core.config import settings
from app.trust import providers, secp_connector as secp

HOST = "records.example.test"
URL = f"https://{HOST}/verify?id=SYNTHETIC"
PUBLIC = lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 443))]  # noqa: E731
PARSE = lambda body: tuple(body.decode().split("|")) if b"|" in body else None  # noqa: E731


@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    monkeypatch.setattr(settings, "secp_remote_lookup", True)
    monkeypatch.setattr(settings, "secp_approved_hosts", HOST)


def client(status=200, body=b"0001|Synthetic Co", content_type="application/json", seen=None):
    def handle(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, content=body, headers={"content-type": content_type})

    return httpx.Client(transport=httpx.MockTransport(handle))


def lookup(**kw):
    connector = secp.SecpConnector(PARSE, client=client(**kw), resolve=PUBLIC)
    return connector.lookup({"certificate_url": URL, "registration_number": "1", "legal_name": "synthetic co"})


def test_disabled_by_default_and_nothing_is_sent(monkeypatch):
    monkeypatch.setattr(settings, "secp_remote_lookup", False)
    seen = []
    result = lookup(seen=seen)
    assert (result.outcome, result.reference, seen) == ("unavailable", "remote_lookup_disabled", [])
    assert secp.register(PARSE) is False and "secp_incorporation" not in providers.PROVIDERS


def test_matching_and_copied_records():
    seen = []
    assert lookup(seen=seen).outcome == "confirmed"
    assert seen[0].url.host == "93.184.216.34" and seen[0].headers["host"] == HOST
    assert lookup(body=b"0002|Another Company").outcome == "mismatch"


@pytest.mark.parametrize("url", [
    "http://records.example.test/a", "https://records.example.test:8443/a", "https://u:p@records.example.test/a",
    "https://records.example.test.evil.test/a", "https://127.0.0.1/a", "file:///etc/passwd", "",
])
def test_unapproved_addresses_are_never_requested(url):
    seen = []
    with pytest.raises(secp.Blocked):
        secp.fetch_record(url, client=client(seen=seen), resolve=PUBLIC)
    assert seen == []


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "::1"])
def test_a_name_that_resolves_inside_the_network_is_refused(address):
    with pytest.raises(secp.Blocked, match="address_not_public"):
        secp.fetch_record(URL, client=client(), resolve=lambda *a, **k: [(2, 1, 6, "", (address, 443))])


@pytest.mark.parametrize(("kw", "reason"), [
    ({"status": 302}, "redirect"), ({"status": 500}, "http_500"), ({"content_type": "application/pdf"}, "unexpected_content_type"),
    ({"body": b"x" * (secp.MAX_BYTES + 1)}, "response_too_large"), ({"body": b"<div class='g-recaptcha'>"}, "access_restricted"),
    ({"body": b"new layout"}, "record_format_changed"),
])
def test_an_untrustworthy_answer_is_unavailable(kw, reason):
    result = lookup(**kw)
    assert (result.outcome, result.reference) == ("unavailable", reason)
