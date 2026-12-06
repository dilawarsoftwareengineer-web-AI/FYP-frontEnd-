from tests.core.conftest import new_client


def test_health_and_headers():
    r = new_client().get("/api/health", headers={"X-Request-ID": "abcdef1234"})
    assert r.status_code == 200 and r.json()["database"] == "ok"
    assert r.headers["X-Request-ID"] == "abcdef1234"
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in r.headers


def test_error_envelope_and_cors():
    c = new_client()
    r = c.get("/api/businesses/99999")
    assert r.status_code == 401
    body = r.json()
    assert set(body) == {"error", "request_id"} and body["error"]["code"] == "unauthorized"
    r = c.options("/api/auth/login", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert r.headers.get("access-control-allow-credentials") == "true"
    r = c.options("/api/auth/login", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") is None


def test_production_config_validation():
    import pytest
    from app.core.config import Settings
    with pytest.raises(ValueError):
        Settings(environment="production", _env_file=None)
    import base64, os
    k = base64.b64encode(os.urandom(32)).decode()
    s = Settings(environment="production", secret_key="x" * 40, message_encryption_key=k, storage_encryption_key=k,
                 cookie_secure=True, _env_file=None)
    assert s.message_key_bytes and len(s.message_key_bytes) == 32
