"""FR-8.4: the server stores keys and ciphertext it cannot read, and refuses anything else."""
from sqlalchemy import delete, select

from app.database.models import Message, Notification, Recommendation
from app.database.session import SessionLocal
from app.messaging.models import ChatKey
from scripts import chat_crypto
from tests.core.conftest import business_client, investor_client
from tests.messaging.e2e_helpers import PASSPHRASE, Chat, chat_pair


def _conversation():
    inv, ip = investor_client()
    biz, bp = business_client()
    s = SessionLocal()
    s.execute(delete(Recommendation))
    s.add(Recommendation(investor_id=ip["id"], business_id=bp["id"], sector_sim=0.8, stage_match=1.0, amount_compat=0.5, score=0.8))
    s.commit()
    s.close()
    cid = inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]}).json()["conv_id"]
    return inv, biz, cid, bp


def test_plaintext_is_refused():
    inv, biz, cid, _ = _conversation()
    chat_pair(inv, biz, cid)
    r = inv.post(f"/api/conversations/{cid}/messages", json={"body": "in the clear"})
    assert r.status_code == 422
    assert "in the clear" not in r.text


def test_both_sides_need_a_key_and_the_other_is_asked_once():
    inv, biz, cid, bp = _conversation()
    inv.post("/api/conversations", json={"counterpart_id": bp["user_id"]})  # opening again must not ask twice
    s = SessionLocal()
    asks = s.scalars(select(Notification).where(Notification.user_id == bp["user_id"])).all()
    assert [n.title.startswith("Set up secure chat") for n in asks] == [True]
    s.close()
    me = Chat(inv, cid)
    me.peer_public = me.public
    r = me.send("hello")
    assert r.status_code == 409 and r.json()["error"]["code"] == "recipient_no_key"
    assert inv.get("/api/conversations").json()["items"][0]["peer_key"] is None


def test_stale_key_is_refused_and_old_history_stays_readable():
    inv, biz, cid, _ = _conversation()
    a, b = chat_pair(inv, biz, cid)
    assert a.send("before the reset").status_code == 201
    Chat(biz, cid)  # the business replaces its key
    r = a.send("to the old key")
    assert r.status_code == 409 and r.json()["error"]["code"] == "chat_key_changed"
    [old] = inv.get(f"/api/conversations/{cid}/messages").json()["items"]
    assert a.open(old) == "before the reset"  # the sender still has the recipient key that was used


def test_server_cannot_read_messages_or_private_keys():
    inv, biz, cid, _ = _conversation()
    a, _ = chat_pair(inv, biz, cid)
    a.send("term sheet at 12 percent")
    s = SessionLocal()
    assert b"term sheet" not in s.scalar(select(Message)).ciphertext
    key = s.get(ChatKey, a.user_id)
    assert PASSPHRASE not in (key.wrapped_key + key.salt + key.public_key)
    s.close()
    stored = inv.get("/api/chat-keys/me").json()
    assert chat_crypto.unwrap(PASSPHRASE, stored).private_numbers() == a.private.private_numbers()


def test_weak_key_derivation_is_rejected_and_admins_have_no_keys():
    inv, _ = investor_client()
    _, body = chat_crypto.new_identity(PASSPHRASE)
    assert inv.put("/api/chat-keys/me", json={**body, "iterations": 1000}).status_code == 422
    assert inv.get("/api/chat-keys/me").json() == {"exists": False}
