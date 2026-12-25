"""Acts as the browser in tests: per-user chat keys and encrypted message bodies."""
from scripts import chat_crypto

PASSPHRASE = "test chat passphrase"


class Chat:
    def __init__(self, client, conv_id: int | None = None):
        self.client, self.cid = client, conv_id
        self.user_id = client.get("/api/auth/me").json()["user_id"]
        self.private, self.stored = chat_crypto.new_identity(PASSPHRASE)
        self.public = self.stored["public_key"]
        r = client.put("/api/chat-keys/me", json=self.stored)
        assert r.status_code == 200, r.text
        self.peer_public: str | None = None

    def seal(self, text: str) -> dict:
        return chat_crypto.encrypt(self.private, self.public, self.peer_public, self.cid, self.user_id, text)

    def open(self, message: dict) -> str:
        return chat_crypto.decrypt(self.private, message["e2e"], message["conversation_id"], message["sender_id"],
                                   message["sender_id"] == self.user_id)

    def send(self, text: str, client_msg_id: str | None = None):
        return self.client.post(f"/api/conversations/{self.cid}/messages",
                                json={"e2e": self.seal(text), "client_msg_id": client_msg_id})


def chat_pair(a_client, b_client, conv_id: int):
    a, b = Chat(a_client, conv_id), Chat(b_client, conv_id)
    a.peer_public, b.peer_public = b.public, a.public
    return a, b
