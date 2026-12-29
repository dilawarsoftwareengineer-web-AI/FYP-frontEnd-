"""Capture advice for an upload from which no text could be read.

Wording only: it is used after OCR has already failed, so it never changes what counts.
The limits are simple heuristics and have not been measured on real scans.
"""
from __future__ import annotations

BLANK_SPREAD, DARK_MEAN, SHORT_SIDE, SOFT_EDGES = 8.0, 50.0, 600, 60.0


def advice(images: list) -> str:
    """One sentence on the most likely problem with the first page."""
    import cv2

    img = images[0] if images else None
    if not hasattr(img, "ndim"):  # no decoded page: advice must never stop processing
        return "Upload a clear photo or scan of the whole document."
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    if gray.std() < BLANK_SPREAD:
        return "The page looks blank. Check that you chose the right file."
    if gray.mean() < DARK_MEAN:
        return "The picture is very dark. Take it again in better light."
    if min(gray.shape[:2]) < SHORT_SIDE:
        return "The picture is too small. Upload a higher-resolution copy."
    if cv2.Laplacian(gray, cv2.CV_64F).var() < SOFT_EDGES:
        return "The picture looks blurred. Hold the camera steady and upload a sharper copy."
    return "Lay the document flat, avoid glare and include all four corners."
