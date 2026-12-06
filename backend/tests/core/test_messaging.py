import pytest
from sqlalchemy import delete, select
from starlette.websockets import WebSocketDisconnect

from app.database.models import Message, Recommendation
from app.database.session import SessionLocal
from tests.core.conftest import business_client, investor_client, new_client


def _clear_recs():
    s = SessionLocal()
    s.execute(delete(Recommendation))
    s.commit()
    s.close()


def _match(investor_id, business_id):
    s = SessionLocal()
    s.add(Recommendation(investor_id=investor_id, business_id=business_id, sector_sim=0.8, stage_match=1.0, amount_compat=0.5, score=0.8))
    s.commit()
    s.close()


def _pair():
    inv, ip = investor_client()
    biz, bp = business_client()
    _clear_recs()
    return inv, ip, biz, bp


def test_unmatched_conversation_refused_br8():
    inv, ip, biz, bp = _pair()
    r = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]})
    assert r.status_code == 403 and r.json()["error"]["code"] == "not_matched"


def test_introduction_accept_enables_chat():
    inv, ip, biz, bp = _pair()
    r = inv.post("/api/introductions", json={"business_id": bp["id"], "note": "Hello"})
    assert r.status_code == 201
    intro_id = r.json()["id"]
    assert inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]}).status_code == 403
    assert inv.post(f"/api/introductions/{intro_id}/respond", json={"decision": "accept"}).status_code == 403
    assert biz.post(f"/api/introductions/{intro_id}/respond", json={"decision": "accept"}).json()["status"] == "accepted"
    assert biz.post("/api/conversations", json={"counterpart_id": ip["user_id"]}).status_code == 201


def test_matched_chat_encrypted_history_and_unread(db):
    inv, ip, biz, bp = _pair()
    _match(ip["id"], bp["id"])
    r = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]})
    assert r.status_code == 201
    conv_id = r.json()["conv_id"]
    r = inv.post(f"/api/conversations/{conv_id}/messages", json={"body": "Secret plan PKR 5M"})
    assert r.status_code == 201 and r.json()["body"] == "Secret plan PKR 5M"
    row = db.scalar(select(Message))
    assert b"Secret plan" not in row.ciphertext and len(row.nonce) == 12
    convs = biz.get("/api/conversations").json()["items"]
    assert convs[0]["unread"] == 1 and convs[0]["counterpart"]["role"] == "investor"
    assert biz.get("/api/notifications/unread-count").json()["unread"] == 1
    msgs = biz.get(f"/api/conversations/{conv_id}/messages").json()["items"]
    assert [m["body"] for m in msgs] == ["Secret plan PKR 5M"]
    assert biz.get("/api/conversations").json()["items"][0]["unread"] == 0
    assert biz.get("/api/notifications/unread-count").json()["unread"] == 0
    outsider, _ = investor_client("outsider@example.com")
    assert outsider.get(f"/api/conversations/{conv_id}/messages").status_code == 403


def test_websocket_delivery_and_auth():
    inv, ip, biz, bp = _pair()
    _match(ip["id"], bp["id"])
    conv_id = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]}).json()["conv_id"]
    with pytest.raises(WebSocketDisconnect) as exc:
        with new_client().websocket_connect(f"/ws/chat/{conv_id}") as ws:
            ws.receive_json()
    assert exc.value.code == 4401
    outsider, _ = investor_client("ws-out@example.com")
    with pytest.raises(WebSocketDisconnect) as exc:
        with outsider.websocket_connect(f"/ws/chat/{conv_id}") as ws:
            ws.receive_json()
    assert exc.value.code == 4403
    # Note: Starlette's TestClient runs each socket on its own event loop, so cross-socket fan-out is
    # not observable here; the sender's own echo plus persisted history verify the delivery path.
    with inv.websocket_connect(f"/ws/chat/{conv_id}") as wi:
        wi.send_json({"type": "message", "body": "hello over ws"})
        got_i = wi.receive_json()
        assert got_i["body"] == "hello over ws" and got_i["sender_id"] == ip["user_id"]
        wi.send_json({"type": "message", "body": "   "})
        assert wi.receive_json()["type"] == "error"
    hist = biz.get(f"/api/conversations/{conv_id}/messages").json()["items"]
    assert len(hist) == 1
