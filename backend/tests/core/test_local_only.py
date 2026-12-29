"""T14: with local mode on, reading a page opens connections to the configured local server only."""
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np

from app.core.config import settings
from app.verification import classify, qr, vision

REPLY = {"schema_version": "1", "page": 1, "detected_type": "UNKNOWN", "side": "UNKNOWN", "quality": "READABLE",
         "confidence": None, "visible_fields": [], "observations": [], "integrity_signals": [], "uncertain": True}


class Stub(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["content-length"]))
        body = json.dumps({"choices": [{"message": {"content": json.dumps(REPLY)}}]}).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def test_only_the_local_model_server_is_contacted(monkeypatch):
    server = HTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(settings, "qwen_mode", "local")
    monkeypatch.setattr(settings, "qwen_base_url", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setattr(settings, "qwen_vision_model", "stub")
    # A proxy in the environment must not be able to divert a page.
    monkeypatch.setenv("HTTP_PROXY", "http://proxy.example.invalid:3128")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example.invalid:3128")

    contacted, real = [], socket.socket.connect
    monkeypatch.setattr(socket.socket, "connect", lambda self, address: (contacted.append(address), real(self, address))[1])
    page = np.full((300, 200, 3), 255, np.uint8)
    try:
        assert vision.observe(page)["status"] == "ok"
        qr.describe("https://secp-gov-pk.example.invalid/verify", "qr")
        classify.classify("Statement of Account Opening Balance", "cnic")
    finally:
        server.shutdown()
    assert contacted and {address[:2] for address in contacted} == {("127.0.0.1", server.server_port)}
