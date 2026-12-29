"""Advice shown when nothing can be read from an upload (synthetic pictures only)."""
from __future__ import annotations

import cv2
import numpy as np
import pytest

from app.verification import quality


def _lines(height: int, width: int, shade: int = 255) -> np.ndarray:
    img = np.full((height, width, 3), shade, np.uint8)
    for y in range(40, height - 20, 40):
        cv2.putText(img, "SYNTHETIC SAMPLE LINE", (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    return img


@pytest.mark.parametrize("image,word", [
    (np.full((900, 900, 3), 255, np.uint8), "blank"),
    (_lines(900, 900, shade=40), "dark"),
    (_lines(300, 500), "too small"),
    (cv2.GaussianBlur(_lines(900, 900), (0, 0), 6), "blurred"),
    (_lines(900, 900), "four corners"),
])
def test_advice_names_the_likely_problem(image, word):
    assert word in quality.advice([image])


def test_advice_without_a_page():
    assert "whole document" in quality.advice([])
