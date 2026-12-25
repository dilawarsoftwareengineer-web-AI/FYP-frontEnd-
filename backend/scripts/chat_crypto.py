"""The browser's end-to-end chat scheme (src/lib/e2e.ts) in Python, for demo seeding and tests only.

The running server never calls this: it stores public keys, passphrase-wrapped private keys and ciphertext.
ECDH P-256 -> HKDF-SHA256(info="vb-chat-v1") -> AES-256-GCM with AAD "vb-e2e:<conversation>:<sender>".
The private key is wrapped with AES-256-GCM under PBKDF2-SHA256(passphrase).
"""
from __future__ import annotations

import base64
import os

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITERATIONS = 600_000
INFO = b"vb-chat-v1"


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def unb64(text: str) -> bytes:
    return base64.b64decode(text, validate=True)


def _wrapping_key(passphrase: str, salt: bytes, iterations: int) -> bytes:
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=iterations).derive(passphrase.encode())


def new_identity(passphrase: str) -> tuple[ec.EllipticCurvePrivateKey, dict]:
    """A key pair and the body for PUT /api/chat-keys/me."""
    private = ec.generate_private_key(ec.SECP256R1())
    public = private.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    pkcs8 = private.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    salt, iv = os.urandom(16), os.urandom(12)
    wrapped = AESGCM(_wrapping_key(passphrase, salt, ITERATIONS)).encrypt(iv, pkcs8, None)
    return private, {"public_key": b64(public), "wrapped_key": b64(wrapped), "wrap_iv": b64(iv), "salt": b64(salt),
                     "iterations": ITERATIONS}


def unwrap(passphrase: str, stored: dict) -> ec.EllipticCurvePrivateKey:
    key = _wrapping_key(passphrase, unb64(stored["salt"]), stored["iterations"])
    pkcs8 = AESGCM(key).decrypt(unb64(stored["wrap_iv"]), unb64(stored["wrapped_key"]), None)
    return serialization.load_der_private_key(pkcs8, password=None)


def _message_key(private: ec.EllipticCurvePrivateKey, peer_public: str) -> bytes:
    shared = private.exchange(ec.ECDH(), serialization.load_der_public_key(unb64(peer_public)))
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=b"", info=INFO).derive(shared)


def encrypt(private: ec.EllipticCurvePrivateKey, sender_key: str, recipient_key: str, conv_id: int, sender_id: int,
            text: str) -> dict:
    iv = os.urandom(12)
    ct = AESGCM(_message_key(private, recipient_key)).encrypt(iv, text.encode(), f"vb-e2e:{conv_id}:{sender_id}".encode())
    return {"ciphertext": b64(ct), "iv": b64(iv), "sender_key": sender_key, "recipient_key": recipient_key}


def decrypt(private: ec.EllipticCurvePrivateKey, envelope: dict, conv_id: int, sender_id: int, i_am_sender: bool) -> str:
    peer = envelope["recipient_key"] if i_am_sender else envelope["sender_key"]
    aad = f"vb-e2e:{conv_id}:{sender_id}".encode()
    return AESGCM(_message_key(private, peer)).decrypt(unb64(envelope["iv"]), unb64(envelope["ciphertext"]), aad).decode()
