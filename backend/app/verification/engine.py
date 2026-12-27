"""Pure verification logic for SRS Algorithm 2 (no database access).

Pipeline: validate upload -> preprocess (OpenCV) -> OCR (Tesseract, EasyOCR
fallback) -> field extraction -> normalised similarity -> rule checks ->
Trust Score = round(100 * (0.45*S + 0.35*V + 0.20*C)) -> badge (BR-4).

Honesty rule: if no OCR engine is installed the document is marked
``failed`` with an explanatory message. It never counts as readable and can
never contribute to a Verified badge.
"""
from __future__ import annotations

import logging
import math
import re
import shutil
from dataclasses import dataclass, field

logger = logging.getLogger("venturebridge.verification")

# ---------------------------------------------------------------- upload validation
ALLOWED_TYPES = {"application/pdf": "pdf", "image/png": "png", "image/jpeg": "jpeg"}
SIGNATURES = (
    (b"%PDF-", "application/pdf"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
)
DOC_TYPES = ("registration", "tax", "cnic")
REQUIRED_DOCS = 3
OCR_CONFIDENCE_THRESHOLD = 0.6
WEIGHT_S, WEIGHT_V, WEIGHT_C = 0.45, 0.35, 0.20
VERIFIED_THRESHOLD = 70


class UploadRejected(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


class OCRUnavailable(Exception):
    """No OCR engine is installed / usable on this host."""


def sniff_mime(data: bytes) -> str | None:
    for sig, mime in SIGNATURES:
        if data.startswith(sig):
            return mime
    return None


def validate_upload(data: bytes, declared_mime: str | None, doc_type: str, max_bytes: int) -> str:
    """Return the verified MIME type or raise UploadRejected (400/413/415)."""
    from app.verification.documents import ALL_DOC_TYPES

    if doc_type not in ALL_DOC_TYPES:
        raise UploadRejected(400, "invalid_doc_type", f"doc_type must be one of {', '.join(ALL_DOC_TYPES)}")
    if not data:
        raise UploadRejected(400, "empty_file", "The uploaded file is empty")
    if len(data) > max_bytes:
        raise UploadRejected(413, "payload_too_large", f"File exceeds the {max_bytes // (1024 * 1024)} MB limit")
    sniffed = sniff_mime(data)
    if sniffed is None:
        raise UploadRejected(415, "unsupported_media_type", "Only PDF, PNG and JPEG files are accepted")
    declared = (declared_mime or "").split(";")[0].strip().lower()
    if declared == "image/jpg":
        declared = "image/jpeg"
    if declared and declared != "application/octet-stream" and declared != sniffed:
        raise UploadRejected(415, "mime_mismatch", "File content does not match its declared type")
    return sniffed


# ---------------------------------------------------------------- preprocessing / OCR
def decode_to_images(data: bytes, mime: str) -> list:
    """Decode an upload to a list of BGR/gray numpy images (PDF pages rasterised)."""
    import cv2
    import numpy as np

    if mime == "application/pdf":
        try:
            import pypdfium2 as pdfium
        except ImportError as exc:  # pragma: no cover - dependency listed in requirements-ml
            raise OCRUnavailable("PDF rasteriser (pypdfium2) is not installed") from exc
        pdf = pdfium.PdfDocument(data)
        images = []
        for i in range(min(len(pdf), 3)):
            pil = pdf[i].render(scale=2).to_pil()
            images.append(cv2.cvtColor(np.array(pil.convert("RGB")), cv2.COLOR_RGB2BGR))
        return images
    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("image could not be decoded")
    return [img]


def preprocess(img):
    """Grayscale, denoise, adaptive threshold (Algorithm 2 line 3)."""
    import cv2

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    den = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
    return cv2.adaptiveThreshold(den, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11)


def tesseract_available() -> bool:
    try:
        import pytesseract  # noqa: F401
    except ImportError:
        return False
    return shutil.which("tesseract") is not None


def easyocr_available() -> bool:
    try:
        import easyocr  # noqa: F401
    except ImportError:
        return False
    return True


def ocr_engines() -> dict:
    return {"tesseract": tesseract_available(), "easyocr": easyocr_available()}


def _ocr_tesseract(img) -> tuple[str, float]:
    import pytesseract

    data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
    words, confs = [], []
    for w, c in zip(data.get("text", []), data.get("conf", [])):
        try:
            c = float(c)
        except (TypeError, ValueError):
            continue
        if w.strip() and c >= 0:
            words.append(w)
            confs.append(c / 100.0)
    text = pytesseract.image_to_string(img)
    return text, (sum(confs) / len(confs) if confs else 0.0)


_easy_reader = None


def _ocr_easyocr(img) -> tuple[str, float]:
    global _easy_reader
    import easyocr

    if _easy_reader is None:
        _easy_reader = easyocr.Reader(["en"], gpu=False)
    res = _easy_reader.readtext(img)
    text = "\n".join(r[1] for r in res)
    conf = sum(r[2] for r in res) / len(res) if res else 0.0
    return text, conf


def run_ocr(images, tesseract=None, easy=None) -> tuple[str, float, str]:
    """OCR images; Tesseract first, EasyOCR when confidence < 0.6 (line 4).

    Returns (text, confidence, engine). Raises OCRUnavailable if no engine.
    ``tesseract`` / ``easy`` callables may be injected for tests.
    """
    t_fn = tesseract or (_ocr_tesseract if tesseract_available() else None)
    e_fn = easy or (_ocr_easyocr if easyocr_available() else None)
    if t_fn is None and e_fn is None:
        raise OCRUnavailable("No OCR engine installed (Tesseract binary + pytesseract, or EasyOCR)")
    texts, confs, engine = [], [], None
    for img in images:
        text, conf, eng = "", 0.0, None
        if t_fn is not None:
            text, conf = t_fn(img)
            eng = "tesseract"
        if (t_fn is None or conf < OCR_CONFIDENCE_THRESHOLD) and e_fn is not None:
            e_text, e_conf = e_fn(img)
            if e_text.strip() and (not text.strip() or e_conf >= conf):
                text, conf, eng = e_text, e_conf, "easyocr"
        texts.append(text)
        confs.append(conf)
        engine = engine or eng
    return "\n".join(texts).strip(), (sum(confs) / len(confs) if confs else 0.0), engine or "none"


# ---------------------------------------------------------------- field extraction
CNIC_RE = re.compile(r"\b(\d{5})[-\s]?(\d{7})[-\s]?(\d)\b")
NTN_RE = re.compile(r"\bNTN\s*(?:No\.?|Number)?\s*[:#-]?\s*([0-9]{7}[-]?[0-9]?)\b", re.I)
# The label must be followed by "No/Number/#" or a colon on the SAME line. The earlier
# pattern let \s* span newlines, so a heading "CERTIFICATE OF REGISTRATION" followed by
# "Business Name: ..." extracted "Business" (found by the SYNTHETIC OCR evaluation).
REG_RE = re.compile(r"\b(?:Registration|Reg\.?|Incorporation|CUIN)(?:[ \t]*(?:No\.?|Number|#)[ \t]*[:#-]?|[ \t]*:)[ \t]*([A-Z0-9][A-Z0-9/-]{3,24})", re.I)
EXPIRY_RE = re.compile(r"\b(?:Date\s+of\s+Expiry|Expiry(?:\s+Date)?|Valid\s+(?:Until|Upto|Till))[ \t]*[:\-]?[ \t]*(\d{1,2})[./-](\d{1,2})[./-](\d{4})", re.I)
NAME_RE = re.compile(r"^\s*(?:Business|Company|Firm|Entity|Taxpayer)\s*Name\s*[:\-]\s*(.+)$", re.I | re.M)
OWNER_RE = re.compile(r"^\s*(?:Owner|Proprietor|Director|Holder)?\s*(?:Name|Owner|Proprietor)\s*(?:of\s+Owner)?\s*[:\-]\s*(.+)$", re.I | re.M)


def extract_fields(text: str, doc_type: str) -> dict[str, str]:
    """Extract name, owner, CNIC and registration/NTN number from OCR text."""
    out: dict[str, str] = {}
    if not text:
        return out
    m = CNIC_RE.search(text)
    if m:
        out["cnic"] = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = NAME_RE.search(text)
    if m:
        out["name"] = m.group(1).strip()
    for m in OWNER_RE.finditer(text):
        line = m.group(0).lower()
        if any(k in line for k in ("business", "company", "firm", "entity", "taxpayer")):
            continue
        out["owner"] = m.group(1).strip()
        break
    m = EXPIRY_RE.search(text)
    if m:
        dd, mm, yy = m.group(1), m.group(2), m.group(3)
        if 1 <= int(mm) <= 12 and 1 <= int(dd) <= 31:
            out["expiry"] = f"{yy}-{int(mm):02d}-{int(dd):02d}"
    if doc_type != "cnic":
        m = REG_RE.search(text)
        if m:
            out["registration_no"] = m.group(1)
    if doc_type == "tax":
        m = NTN_RE.search(text)
        if m:
            # The NTN is a different identifier from the registration number; it is
            # pattern-checked but never compared against profile.registration_number.
            out["ntn"] = m.group(1)
    return out


# ---------------------------------------------------------------- similarity & rules
def normalise(value) -> str:
    if value is None:
        return ""
    s = str(value).lower()
    s = re.sub(r"\b(pvt|private|ltd|limited|co|company|smc|llc|inc|m/s)\b\.?", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def similarity(a, b) -> float:
    """Normalised similarity 1 - lev(a,b)/max(len) on normalised strings (0..1)."""
    na, nb = normalise(a), normalise(b)
    if not na and not nb:
        return 0.0
    return 1.0 - levenshtein(na, nb) / max(len(na), len(nb))


def _digits(v) -> str:
    return re.sub(r"\D", "", str(v or ""))


def rule_ok(field_name: str, value: str) -> bool:
    """Pattern rules (Algorithm 2 line 9)."""
    if field_name == "cnic":
        return re.fullmatch(r"\d{5}-?\d{7}-?\d", (value or "").strip()) is not None and len(_digits(value)) == 13
    if field_name == "registration_no":
        v = (value or "").strip().upper()
        return re.fullmatch(r"[A-Z0-9][A-Z0-9/-]{3,24}", v) is not None and any(ch.isdigit() for ch in v)
    if field_name == "expiry":
        from datetime import date
        try:
            date.fromisoformat(value or "")
        except ValueError:
            return False
        return True
    if field_name == "ntn":
        return re.fullmatch(r"\d{7}-?\d?", (value or "").strip()) is not None
    if field_name in ("name", "owner"):
        n = normalise(value)
        return len(n) >= 2 and re.search(r"[a-z]", n) is not None
    return False


# ---------------------------------------------------------------- scoring
def round_half_up(x: float) -> int:
    return int(math.floor(x + 0.5 + 1e-9))


@dataclass
class DocOutcome:
    doc_type: str
    readable: bool
    fields: dict = field(default_factory=dict)
    similarities: dict = field(default_factory=dict)
    rules: dict = field(default_factory=dict)


def compare_document(fields: dict, profile: dict) -> tuple[dict, dict]:
    """Compare extracted fields against profile values -> (similarities, rule results)."""
    profile_map = {"name": profile.get("name"), "owner": profile.get("owner_name"),
                   "cnic": profile.get("owner_cnic"), "registration_no": profile.get("registration_number")}
    sims, rules = {}, {}
    for f, val in fields.items():
        expected = profile_map.get(f)
        if expected:
            if f in ("cnic", "registration_no"):
                a, b = (_digits(val), _digits(expected)) if f == "cnic" else (val, expected)
                sims[f] = 1.0 - levenshtein(normalise(a), normalise(b)) / max(len(normalise(a)), len(normalise(b)), 1)
            else:
                sims[f] = similarity(val, expected)
        rules[f] = rule_ok(f, val)
    return sims, rules


def trust_score(outcomes: list[DocOutcome], uploaded: int, threshold: int = VERIFIED_THRESHOLD) -> dict:
    """Algorithm 2 lines 11-13. ``uploaded`` = number of documents uploaded."""
    readable = sum(1 for o in outcomes if o.readable)
    sims = [s for o in outcomes if o.readable for s in o.similarities.values()]
    rules = [r for o in outcomes if o.readable for r in o.rules.values()]
    C = min(1.0, readable / REQUIRED_DOCS)
    S = sum(sims) / len(sims) if sims else 0.0
    V = (sum(1 for r in rules if r) / len(rules)) if rules else 0.0
    score = round_half_up(100 * (WEIGHT_S * S + WEIGHT_V * V + WEIGHT_C * C))
    score = max(0, min(100, score))
    if uploaded == 0:
        badge, score_out = "not_verified", None
    elif score >= threshold and readable >= REQUIRED_DOCS:
        badge, score_out = "verified", score
    else:
        badge, score_out = "pending", score
    return {"trust_score": score_out, "badge": badge, "components": {"S": round(S, 4), "V": round(V, 4), "C": round(C, 4)},
            "readable": readable, "fields_compared": len(sims), "rules_total": len(rules)}


def fraud_indicators(outcomes: list[DocOutcome], profile: dict, duplicate_hash: bool = False,
                     today=None) -> list[dict]:
    """Heuristic document indicators surfaced to admins (FR-12.3, BO-6).

    They never auto-verify or auto-reject. Financial-data anomalies (Algorithm 6) live
    in ``app.verification.anomaly``. ``today`` (a date) enables the expiry check;
    it defaults to the current date.
    """
    if today is None:
        from datetime import date
        today = date.today()
    out = []
    cnics = {_digits(o.fields["cnic"]) for o in outcomes if o.readable and o.fields.get("cnic")}
    if len(cnics) > 1:
        out.append({"indicator": "cnic_inconsistent_across_documents", "severity": "high"})
    pc = _digits(profile.get("owner_cnic"))
    if pc and cnics and pc not in cnics:
        out.append({"indicator": "cnic_mismatch_with_profile", "severity": "high"})
    for o in outcomes:
        if o.readable and o.similarities.get("name") is not None and o.similarities["name"] < 0.5:
            out.append({"indicator": f"name_mismatch_{o.doc_type}", "severity": "medium", "similarity": round(o.similarities["name"], 3)})
    for o in outcomes:
        r = o.similarities.get("registration_no")
        if o.readable and r is not None and r < 0.8:
            out.append({"indicator": f"registration_mismatch_{o.doc_type}", "severity": "high", "similarity": round(r, 3)})
    for o in outcomes:
        if o.readable and o.fields.get("cnic") and not rule_ok("cnic", o.fields["cnic"]):
            out.append({"indicator": f"cnic_invalid_format_{o.doc_type}", "severity": "medium"})
    for o in outcomes:
        if o.readable and o.similarities.get("owner") is not None and o.similarities["owner"] < 0.5:
            out.append({"indicator": f"owner_mismatch_{o.doc_type}", "severity": "medium", "similarity": round(o.similarities["owner"], 3)})
    regs = {normalise(o.fields["registration_no"]).replace(" ", "") for o in outcomes
            if o.readable and o.fields.get("registration_no")}
    if len(regs) > 1:
        out.append({"indicator": "registration_inconsistent_across_documents", "severity": "high"})
    for o in outcomes:
        exp = o.fields.get("expiry") if o.readable else None
        if exp and today is not None and exp < today.isoformat():
            out.append({"indicator": f"document_expired_{o.doc_type}", "severity": "medium", "expiry": exp})
    if duplicate_hash:
        out.append({"indicator": "document_reused_by_another_business", "severity": "high"})
    return out
