"""Redacted renditions of verification documents for administrators.

The administrator never receives the stored file. Each page is rendered to a flat PNG (so no
text layer or metadata survives) with long identifiers blacked out. When the identifiers cannot
be located reliably the document is withheld.
"""
from __future__ import annotations

import re

from app.verification import engine

# Documents that are known to carry a CNIC or account number: withhold them if none is found.
IDENTIFIER_TYPES = ("cnic", "cnic_back", "bank")
# Nine or more digits, allowing separators: CNIC (13), account numbers and IBANs. An NTN (7-8) stays readable.
_LONG_NUMBER = re.compile(r"(?:PK\d{2}[A-Z]{4}[\s-]*)?\d(?:[\s./*-]{0,3}\d){8,}", re.I)


class RedactionUnavailable(Exception):
    pass


def _boxes(data: dict) -> list[tuple[int, int, int, int]]:
    """Boxes of the words that are part of a long number, matched line by line."""
    lines: dict = {}
    for i, word in enumerate(data["text"]):
        if word.strip():
            lines.setdefault((data["block_num"][i], data["par_num"][i], data["line_num"][i]), []).append(i)
    out = []
    for indexes in lines.values():
        line, spans = "", []
        for i in indexes:
            start = len(line)
            line += data["text"][i]
            spans.append((start, len(line), i))
            line += " "
        for match in _LONG_NUMBER.finditer(line):
            out += [(data["left"][i], data["top"][i], data["width"][i], data["height"][i])
                    for start, end, i in spans if start < match.end() and end > match.start()]
    return out


def redacted_png(content: bytes, mime: str, doc_type: str) -> bytes:
    if not engine.tesseract_available():
        raise RedactionUnavailable("OCR is not available, so identifiers cannot be located")
    import cv2
    import numpy as np
    import pytesseract

    try:
        images = engine.decode_to_images(content, mime)
    except Exception as exc:  # noqa: BLE001
        raise RedactionUnavailable("The file could not be rendered") from exc
    pages, found = [], 0
    for image in images:
        page = image.copy()
        # Search both the original and the cleaned image: each misses words the other reads.
        boxes = []
        for source in (image, engine.preprocess(image)):
            boxes += _boxes(pytesseract.image_to_data(source, output_type=pytesseract.Output.DICT))
        for x, y, w, h in boxes:
            cv2.rectangle(page, (max(x - 4, 0), max(y - 4, 0)), (x + w + 4, y + h + 4), (0, 0, 0), -1)
        found += len(boxes)
        pages.append(page)
    if not pages or (doc_type in IDENTIFIER_TYPES and not found):
        raise RedactionUnavailable("The identifier could not be located, so the file is withheld")
    width = max(p.shape[1] for p in pages)
    pages = [np.pad(p, ((0, 0), (0, width - p.shape[1]), (0, 0)), constant_values=255) for p in pages]
    ok, encoded = cv2.imencode(".png", np.vstack(pages))
    if not ok:
        raise RedactionUnavailable("The redacted image could not be written")
    return encoded.tobytes()


def mask_numbers(text: str | None) -> str | None:
    """Mask long identifiers in free text such as filenames, keeping the last four characters."""
    if not text:
        return text
    return _LONG_NUMBER.sub(lambda m: "*" * 6 + re.sub(r"[^A-Za-z0-9]", "", m.group(0))[-4:], text)
