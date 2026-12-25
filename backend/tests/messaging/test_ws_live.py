"""Real network test: uvicorn on a free port, two websocket clients for the same user plus the counterpart."""
import asyncio
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import pytest
import websockets
from sqlalchemy import create_engine

BACKEND = Path(__file__).resolve().parents[2]
PW = "Str0ngPassw0rd"
from tests.messaging.e2e_helpers import chat_pair


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def server():
    tmp = tempfile.mkdtemp(prefix="vb-ws-live-")
    db_url = f"sqlite:///{tmp}/live.db".replace("\\", "/")
    port = _free_port()
    env = {**os.environ, "ENVIRONMENT": "test", "DATABASE_URL": db_url, "BCRYPT_ROUNDS": "4", "SMTP_HOST": "",
           "STORAGE_DIR": os.path.join(tmp, "storage"), "AUTH_RATE_LIMIT_PER_MINUTE": "1000",
           "CORS_ORIGINS": "http://localhost:3000"}
    proc = subprocess.Popen([sys.executable, "-m", "tests.messaging.live_server", str(port)], cwd=BACKEND, env=env)
    base = f"http://127.0.0.1:{port}"
    for _ in range(300):  # up to ~60 s; the server imports the whole app
        try:
            if httpx.get(base + "/api/auth/csrf", timeout=2).status_code < 500:
                break
        except httpx.HTTPError:
            pass
        if proc.poll() is not None:
            pytest.fail("live server exited early")
        time.sleep(0.2)
    else:
        proc.terminate()
        pytest.fail("live server did not start")
    yield base, port, db_url
    proc.terminate()
    proc.wait(10)


def _client(base, email, role, profile_path, profile):
    c = httpx.Client(base_url=base)
    r = c.post("/api/auth/register", json={"email": email, "password": PW, "role": role})
    assert r.status_code == 201, r.text
    c.headers["X-CSRF-Token"] = c.cookies.get("vb_csrf") or ""
    r = c.put(profile_path, json=profile)
    assert r.status_code == 200, r.text
    return c, r.json()


def test_delivery_to_multiple_sockets(server):
    from tests.core.conftest import BUSINESS, INVESTOR
    base, port, db_url = server
    inv, ip = _client(base, "live-inv@example.com", "investor", "/api/investors/me", INVESTOR)
    biz, bp = _client(base, "live-biz@example.com", "business", "/api/businesses/me", BUSINESS)
    eng = create_engine(db_url)
    from sqlalchemy.orm import Session
    from app.database.models import Recommendation
    with Session(eng) as s:  # BR-8 match fixture (recommendation row, ORM defaults apply)
        s.add(Recommendation(investor_id=ip["id"], business_id=bp["id"], sector_sim=0.8, stage_match=1.0, amount_compat=0.5, score=0.8))
        s.commit()
    eng.dispose()
    r = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]})
    assert r.status_code == 201, r.text
    cid = r.json()["conv_id"]
    url = f"ws://127.0.0.1:{port}/ws/chat/{cid}"
    reader, writer = chat_pair(inv, biz, cid)
    envelope = writer.seal("hello both tabs")

    def hdr(c):
        return {"Cookie": f"vb_session={c.cookies.get('vb_session')}", "Origin": "http://localhost:3000"}

    async def run():
        async with websockets.connect(url, additional_headers=hdr(inv)) as inv_a, \
                websockets.connect(url, additional_headers=hdr(inv)) as inv_b, \
                websockets.connect(url, additional_headers=hdr(biz)) as biz_ws:
            await asyncio.sleep(0.2)
            await biz_ws.send(json.dumps({"type": "message", "e2e": envelope, "client_msg_id": "live-1"}))
            got = [json.loads(await asyncio.wait_for(w.recv(), 5)) for w in (inv_a, inv_b, biz_ws)]
            assert {reader.open(g) for g in got} == {"hello both tabs"}
            assert len({g["msg_id"] for g in got}) == 1
            await biz_ws.send(json.dumps({"type": "message", "e2e": envelope, "client_msg_id": "live-1"}))
            dup = json.loads(await asyncio.wait_for(biz_ws.recv(), 5))
            assert dup["duplicate"] is True
            with pytest.raises(asyncio.TimeoutError):  # duplicate is not re-broadcast
                await asyncio.wait_for(inv_a.recv(), 0.7)
        async with websockets.connect(url, additional_headers={"Origin": "http://localhost:3000"}) as anon:
            with pytest.raises(websockets.ConnectionClosed) as e:
                await asyncio.wait_for(anon.recv(), 5)
            assert e.value.rcvd.code == 4401

    asyncio.run(run())
    hist = biz.get(f"/api/conversations/{cid}/messages").json()["items"]
    assert len(hist) == 1
