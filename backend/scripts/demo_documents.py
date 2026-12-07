"""Render SYNTHETIC verification documents for the [DEMO] businesses.

!!! Every document is SYNTHETIC: fictional business, fictional owner, obviously fake
!!! identifiers (00000- CNIC prefix, DEMO- registration numbers). No real issuing
!!! authority is imitated (no SECP/FBR/NADRA logos or layouts) and every page is
!!! stamped "SYNTHETIC TEST DOCUMENT - NOT VALID".

The documents carry the same values as the seeded profile, so the REAL OCR pipeline
(Algorithm 2) decides whether they match; nothing here sets a score or badge.

Usage (from backend/):  python -m scripts.demo_documents [out_dir]
writes PNGs for manual upload through the UI (default: tests/fixtures/demo_docs).
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BANNER = "SYNTHETIC TEST DOCUMENT - NOT VALID"


def _font(size: int):
    for cand in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(cand, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def lines_for(doc_type: str, p: dict) -> list[str]:
    if doc_type == "registration":
        return ["CERTIFICATE OF REGISTRATION (SYNTHETIC)", f"Business Name: {p['name']}", f"Owner Name: {p['owner_name']}",
                f"Owner CNIC: {p['owner_cnic']}", f"Registration No: {p['registration_number']}",
                f"Date of Registration: 01-01-{p.get('year', 2020)}"]
    if doc_type == "tax":
        return ["TAX REGISTRATION CERTIFICATE (SYNTHETIC)", f"Taxpayer Name: {p['name']}", f"NTN: {p['ntn']}",
                f"Registration No: {p['registration_number']}", f"Owner Name: {p['owner_name']}", f"CNIC: {p['owner_cnic']}",
                "Tax Year: 2024"]
    if doc_type == "cnic":
        return ["IDENTITY CARD (SPECIMEN - SYNTHETIC)", f"Name: {p['owner_name']}", f"Identity Number: {p['owner_cnic']}",
                "Date of Birth: 01-01-1990", "Date of Expiry: 01-01-2031"]
    raise ValueError(doc_type)


def render_png(doc_type: str, profile: dict) -> bytes:
    w, h = 1700, 1100
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, w - 10, h - 10], outline="black", width=3)
    d.text((40, 30), BANNER, fill=(180, 0, 0), font=_font(34))
    y = 120
    for i, line in enumerate(lines_for(doc_type, profile)):
        d.text((60, y), line, fill="black", font=_font(44 if i == 0 else 36))
        y += 95
    d.text((40, h - 70), BANNER, fill=(180, 0, 0), font=_font(28))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def main(out_dir: str | None = None) -> Path:
    from scripts.seed_demo import BUSINESSES, demo_profile

    out = Path(out_dir or Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "demo_docs")
    out.mkdir(parents=True, exist_ok=True)
    for i, biz in enumerate(BUSINESSES, start=1):
        p = demo_profile(i, biz)
        for doc_type in biz["docs"]:
            (out / f"SYNTHETIC_DEMO{i}_{doc_type}.png").write_bytes(render_png(doc_type, p))
    return out


if __name__ == "__main__":
    print(main(sys.argv[1] if len(sys.argv) > 1 else None))
