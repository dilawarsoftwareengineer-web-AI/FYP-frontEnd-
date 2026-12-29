"""The demonstration files must show what the demonstration says they show."""
from __future__ import annotations

import cv2

from app.verification import qr
from scripts.make_demo_documents import BANNER, make


def test_demo_certificate_code_reads_as_a_lookalike_and_files_are_labelled(tmp_path):
    paths = make(tmp_path, "1234567-8")
    certificate = paths[1]
    _, problems = qr.inspect(certificate.read_bytes(), "image/png", [cv2.imread(str(certificate))])
    assert problems == ["qr_lookalike_address"]
    assert "SYNTHETIC" in BANNER and "1234567-8" in paths[3].read_text(encoding="utf-8")
