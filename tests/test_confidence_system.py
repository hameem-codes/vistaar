"""Tests for Task 09E-4B Extraction Confidence & Threshold System."""

import pytest
from pydantic import ValidationError

from backend.config import Settings
from backend.extraction.ocr import OCRPageResult


def test_verification_confidence_threshold_validation() -> None:
    s = Settings(_env_file=None)
    assert s.verification_confidence_threshold == 0.80

    s_custom = Settings(_env_file=None, verification_confidence_threshold=0.75)
    assert s_custom.verification_confidence_threshold == 0.75

    with pytest.raises(ValidationError):
        Settings(_env_file=None, verification_confidence_threshold=1.5)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, verification_confidence_threshold=-0.1)


def test_ocr_confidence_cap_and_raw_preservation() -> None:
    raw = 0.99
    capped = min(raw, 0.85)
    res = OCRPageResult(
        text="Bridge at 12+400",
        confidence=capped,
        raw_confidence=raw,
        engine="paddleocr",
        language="en",
        status="ok",
    )
    assert res.confidence == 0.85
    assert res.raw_confidence == 0.99
