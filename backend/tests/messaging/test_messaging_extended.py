import json

import pytest
from sqlalchemy import select
from starlette.websockets import WebSocketDisconnect

from app.database.models import Message, Recommendation
from app.database.session import SessionLocal
from app.messaging import service as msvc
from tests.core.conftest import business_client, investor_client, new_client, register


def _match(investor_id, business_id):
    s = SessionLocal()
    s.add(Recommendation(investor_id=investor_id, business_id=business_id, sector_sim=0.8, stage_match=1.0, amount_compat=0.5, score=0.8))
    s.commit()
    s.close()


def _unmatch():
    s = SessionLocal()
    for r in s.scalars(select(Recommendation)).all():
        s.delete(r)
    s.commit()
    s.close()


@pytest.fixture
def conv():
    inv, ip = investor_client()
    biz, bp = business_client()
    _unmatch()
    _match(ip["id"], bp["id"])
    r = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]})
    assert r.status_code == 201, r.text
    return inv, biz, r.json()["conv_id"], ip, bp


def test_rest_client_msg_id_is_idempotent(conv):
    inv, biz, cid, *_ = conv
    r1 = inv.post(f"/api/conversations/{cid}/messages", json={"body": "hi", "client_msg_id": "c-1"})
    r2 = inv.post(f"/api/conversations/{cid}/messages", json={"body": "hi", "client_msg_id": "c-1"})
    assert r1.status_code == 201 and r2.status_code == 200
    assert r1.json()["msg_id"] == r2.json()["msg_id"] and r2.json()["duplicate"] is True
    assert len(biz.get(f"/api/conversations/{cid}/messages").json()["items"]) == 1
    bad = inv.post(f"/api/conversations/{cid}/messages", json={"body": "x", "client_msg_id": "bad id!"})
    assert bad.status_code == 422


def test_send_rate_limit(conv):
    inv, _, cid, *_ = conv
    codes = [inv.post(f"/api/conversations/{cid}/messages", json={"body": f"m{i}"}).status_code for i in range(msvc.SEND_LIMIT + 1)]
    assert codes[:msvc.SEND_LIMIT] == [201] * msvc.SEND_LIMIT and codes[-1] == 429


def test_history_pagination_and_unread(conv):
    inv, biz, cid, *_ = conv
    ids = [inv.post(f"/api/conversations/{cid}/messages", json={"body": f"m{i}"}).json()["msg_id"] for i in range(5)]
    assert biz.get("/api/conversations").json()["items"][0]["unread"] == 5
    p1 = biz.get(f"/api/conversations/{cid}/messages", params={"limit": 2}).json()
    assert [m["msg_id"] for m in p1["items"]] == ids[-2:] and p1["has_more"] is True
    p2 = biz.get(f"/api/conversations/{cid}/messages", params={"limit": 2, "before": p1["items"][0]["msg_id"]}).json()
    assert [m["msg_id"] for m in p2["items"]] == ids[1:3]
    assert biz.get("/api/conversations").json()["items"][0]["unread"] == 0
    assert "not end-to-end" in biz.get("/api/conversations").json()["items"][0]["encryption"]


def test_non_participant_and_br8_withdrawal(conv):
    inv, biz, cid, *_ = conv
    other = register("other@example.com", "investor")
    assert other.get(f"/api/conversations/{cid}/messages").status_code == 403
    _unmatch()
    r = inv.post(f"/api/conversations/{cid}/messages", json={"body": "still there?"})
    assert r.status_code == 403


def test_ws_auth_origin_membership(conv):
    inv, biz, cid, *_ = conv
    anon = new_client()
    with pytest.raises(WebSocketDisconnect) as e:
        with anon.websocket_connect(f"/ws/chat/{cid}") as ws:
            ws.receive_json()
    assert e.value.code == 4401
    with pytest.raises(WebSocketDisconnect) as e:
        with inv.websocket_connect(f"/ws/chat/{cid}", headers={"origin": "https://evil.example"}) as ws:
            ws.receive_json()
    assert e.value.code == 4403
    other = register("other2@example.com", "business")
    with pytest.raises(WebSocketDisconnect) as e:
        with other.websocket_connect(f"/ws/chat/{cid}") as ws:
            ws.receive_json()
    assert e.value.code == 4403


def test_ws_dedup_size_limit_and_bad_frame(conv):
    inv, biz, cid, *_ = conv
    with inv.websocket_connect(f"/ws/chat/{cid}", headers={"origin": "http://localhost:3000"}) as ws:
        ws.send_text("not json")
        assert ws.receive_json()["code"] == "bad_frame"
        ws.send_json({"type": "message", "body": "hello", "client_msg_id": "k1"})
        first = ws.receive_json()
        ws.send_json({"type": "message", "body": "hello", "client_msg_id": "k1"})
        dup = ws.receive_json()
        assert dup["duplicate"] is True and dup["msg_id"] == first["msg_id"]
        ws.send_text(json.dumps({"type": "message", "body": "x" * (msvc.MAX_FRAME_BYTES + 10)}))
        assert ws.receive_json()["code"] == "frame_too_large"
    s = SessionLocal()
    assert len(s.scalars(select(Message)).all()) == 1
    s.close()
