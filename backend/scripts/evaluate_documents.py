"""Measure the category check, and the vision model when QWEN_MODE=local, on invented documents.

    python -m scripts.evaluate_documents OUT.md

The pages are synthetic and few. The figures show that the pipeline behaves, not how accurate it
would be on real documents.
"""
from __future__ import annotations

import argparse
import platform
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np

from app.core.config import settings
from app.verification import classify, engine, vision
from scripts.make_demo_documents import _page, make

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "synthetic_docs"
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".pdf": "application/pdf"}
# upload category of the slot each page is correct for, and the type it really is
SLOT = {"cnic_front": "cnic", "registration_certificate": "registration", "ntn_certificate": "tax",
        "bank_statement": "bank", "bank_certificate": "bank", "tax_return": "income_tax", "utility_bill": "address"}
EXTRA = {
    "utility_bill": ["LAHORE POWER COMPANY", "Electricity Bill", "Meter No: 000000", "Units Consumed: 120",
                     "Due Date: 10-01-2026", "Amount Payable: 2,400"],
    "tax_return": ["Federal Board of Revenue", "Income Tax Return", "Tax Year 2025", "Acknowledgment",
                   "Taxable Income: 500,000"],
    "bank_certificate": ["SAMPLE BANK", "Account Maintenance Certificate", "This is to certify that the account",
                         "Account Title: Synthetic Demo", "IBAN: PK00SMPL0000000000000000"],
}


def scene() -> np.ndarray:
    """A drawn landscape: something that is plainly not a document."""
    img = np.full((900, 1200, 3), (235, 206, 135), np.uint8)
    cv2.rectangle(img, (0, 520), (1200, 900), (60, 140, 60), -1)
    cv2.fillPoly(img, [np.array([[150, 520], [430, 200], [720, 520]])], (110, 110, 120))
    cv2.circle(img, (980, 160), 80, (60, 220, 250), -1)
    return img


def cases(folder: Path) -> list[tuple[Path, str]]:
    """(file, true type) pairs."""
    made = {p.name: p for p in make(folder, "1234567-8")}
    out = [(made["demo_bank_statement.png"], "bank_statement"),
           (made["demo_certificate_lookalike_qr.png"], "registration_certificate"), (made["demo_blank.png"], "blank")]
    for name, kind in (("cnic", "cnic_front"), ("registration", "registration_certificate"), ("tax", "ntn_certificate")):
        out += [(p, kind) for p in sorted(FIXTURES.glob(f"SYNTHETIC_{name}_*")) if p.suffix in MIME]
    for kind, lines in EXTRA.items():
        path = folder / f"{kind}.png"
        cv2.imwrite(str(path), _page(lines))
        out.append((path, kind))
    cv2.imwrite(str(folder / "scene.png"), scene())
    out.append((folder / "scene.png", "unrelated_image"))
    return out


def run(folder: Path) -> list[dict]:
    rows = []
    for path, truth in cases(folder):
        data, mime = path.read_bytes(), MIME[path.suffix]
        started = time.monotonic()
        text = engine.run_ocr([engine.preprocess(p) for p in engine.decode_to_images(data, mime)])[0]
        # Wrong-slot test: the CNIC slot for everything that is not a CNIC, the registration slot for CNICs.
        right = classify.classify(text, SLOT.get(truth, "cnic"))
        wrong = classify.classify(text, "registration" if truth == "cnic_front" else "cnic")
        row = {"file": path.name, "truth": truth, "right_slot": right["matches"], "wrong_slot": wrong["matches"],
               "rules_named": wrong["detected"] or right["detected"], "ocr_seconds": round(time.monotonic() - started, 1)}
        if vision.enabled():
            seen = vision.observe(engine.decode_to_images(data, mime)[0])
            row["model"] = seen["page"]["detected_type"] if seen["status"] == "ok" else f"{seen['status']}: {seen.get('reason')}"
            row["model_seconds"] = seen["seconds"]
        print(row, flush=True)
        rows.append(row)
    return rows


def expected_model(truth: str) -> str:
    return {"unrelated_image": "UNRELATED_IMAGE", "blank": "UNKNOWN"}.get(truth, truth.upper())


def report(rows: list[dict]) -> str:
    documents = [r for r in rows if r["truth"] in SLOT]
    lines = [
        "# Category check on invented documents", "",
        f"{len(rows)} synthetic pages, {platform.machine()} CPU. Not a measure of accuracy on real documents.", "",
        "## OCR rules", "",
        f"- Right slot wrongly called another type: {sum(r['right_slot'] is False for r in documents)} of {len(documents)}",
        f"- Wrong slot caught: {sum(r['wrong_slot'] is False for r in documents)} of {len(documents)}",
        f"- Wrong slot accepted as the requested type: {sum(r['wrong_slot'] is True for r in documents)} of {len(documents)}",
    ]
    timed = sorted(r["model_seconds"] for r in rows if "model_seconds" in r)
    if timed:
        lines += [
            "", f"## Vision model ({settings.qwen_vision_model})", "",
            f"- Named the true type: {sum(r['model'] == expected_model(r['truth']) for r in rows)} of {len(rows)}",
            f"- No usable reply: {sum(':' in r['model'] for r in rows)} of {len(rows)}",
            f"- Seconds per page: median {timed[len(timed) // 2]}, highest {timed[-1]}",
        ]
    keys = ["file", "truth", "rules_named", "right_slot", "wrong_slot", "ocr_seconds", "model", "model_seconds"]
    lines += ["", "## Every page", "", "| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    lines += ["| " + " | ".join(str(r.get(k, "")) for k in keys) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        args.out.write_text(report(run(Path(folder))), encoding="utf-8")


if __name__ == "__main__":
    main()
