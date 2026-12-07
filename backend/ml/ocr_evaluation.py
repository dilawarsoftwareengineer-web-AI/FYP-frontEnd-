"""Run the real Algorithm 2 OCR pipeline over the SYNTHETIC fixture documents.

Usage (from backend/, on a host with the Tesseract binary):
    python -m ml.ocr_evaluation tests/fixtures/synthetic_docs [out.json]

Fails loudly (exit 2) if no OCR engine is available: it never simulates OCR.
Field accuracy = share of expected fields whose extracted value matches the ground
truth exactly after engine.normalise (digits-only for CNIC/NTN). Trust Scores are
computed per variant over the three document types against the synthetic profile.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from app.verification import engine


def _norm(field: str, v) -> str:
    if field in ("cnic", "ntn"):
        return engine._digits(v)
    if field == "registration_no":
        return engine.normalise(v).replace(" ", "")
    return engine.normalise(v)


def evaluate(doc_dir: str) -> dict:
    engines = engine.ocr_engines()
    if not any(engines.values()):
        raise SystemExit(2)
    root = Path(doc_dir)
    gt = json.loads((root / "ground_truth.json").read_text())
    profile = {k: gt["profile"][k] for k in ("name", "owner_name", "owner_cnic", "registration_number")}
    rows, by_variant = [], {}
    for f in gt["files"]:
        data = (root / f["file"]).read_bytes()
        mime = engine.validate_upload(data, f["mime"], f["doc_type"], 10 * 1024 * 1024)
        t0 = time.perf_counter()
        images = [engine.preprocess(i) for i in engine.decode_to_images(data, mime)]
        text, conf, eng = engine.run_ocr(images)
        secs = time.perf_counter() - t0
        fields = engine.extract_fields(text, f["doc_type"])
        expected = gt["expected"][f["doc_type"]]
        correct = {k: _norm(k, fields.get(k)) == _norm(k, v) and bool(fields.get(k)) for k, v in expected.items()}
        outcome = engine.DocOutcome(doc_type=f["doc_type"], readable=bool(text.strip()), fields=fields)
        if outcome.readable:
            outcome.similarities, outcome.rules = engine.compare_document(fields, profile)
        by_variant.setdefault(f["variant"], []).append(outcome)
        rows.append({"file": f["file"], "doc_type": f["doc_type"], "variant": f["variant"], "engine": eng,
                     "ocr_confidence": round(conf, 4), "seconds": round(secs, 2), "extracted": fields,
                     "field_correct": correct, "fields_correct": sum(correct.values()), "fields_expected": len(correct)})
    trust = {v: engine.trust_score(o, uploaded=len(o)) for v, o in by_variant.items()}
    for v, o in by_variant.items():
        trust[v]["fraud_indicators"] = engine.fraud_indicators(o, profile)
    tot_c = sum(r["fields_correct"] for r in rows)
    tot_e = sum(r["fields_expected"] for r in rows)
    per_variant = {}
    for r in rows:
        pv = per_variant.setdefault(r["variant"], [0, 0])
        pv[0] += r["fields_correct"]; pv[1] += r["fields_expected"]
    try:
        import pytesseract
        tess_version = str(pytesseract.get_tesseract_version())
    except Exception:  # noqa: BLE001
        tess_version = None
    return {"notice": gt["notice"], "engines": engines, "tesseract_version": tess_version,
            "field_accuracy_overall": round(tot_c / tot_e, 4), "fields_correct": tot_c, "fields_expected": tot_e,
            "field_accuracy_by_variant": {k: round(c / e, 4) for k, (c, e) in per_variant.items()},
            "trust_by_variant": trust, "documents": rows}


if __name__ == "__main__":
    res = evaluate(sys.argv[1])
    out = json.dumps(res, indent=2, default=str)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out)
    print(out)
