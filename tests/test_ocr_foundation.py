"""Tests for Task 09D-1 Scanned PDF Detection & Local OCR Foundation."""

from datetime import datetime, timezone
from pathlib import Path
import pymupdf

from backend.extraction.ocr import OCRPageResult, TesseractLocalEngine
from backend.extraction.pdf_extractor import PdfExtractor
from backend.inventory.models import DatasetFileRecord


def _make_record(pdf_path: Path) -> DatasetFileRecord:
    stat = pdf_path.stat()
    return DatasetFileRecord(
        file_name=pdf_path.name,
        relative_path=pdf_path.name,
        folder_group="root",
        extension=".pdf",
        format="pdf",
        category="technical_schedule",
        size_bytes=stat.st_size,
        size_mb=0.0,
        modified_at_utc=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
        processing_status="discovered",
    )


class _MockOCREngine:
    def __init__(self, fail_on_call: int | None = None) -> None:
        self.calls = 0
        self.fail_on_call = fail_on_call

    def is_available(self) -> bool:
        return True

    def ocr_page(self, png_bytes: bytes, *, lang: str = "eng") -> OCRPageResult:
        self.calls += 1
        if self.fail_on_call == self.calls:
            return OCRPageResult(text="", confidence=None, engine="mock", language=lang, status="error", error="Simulated OCR failure")
        return OCRPageResult(text=f"OCR recovered text call {self.calls}", confidence=None, engine="mock", language=lang, status="ok")


def test_native_pdf_does_not_invoke_ocr(tmp_path: Path) -> None:
    pdf_path = tmp_path / "native.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "This is a native text DPR page with plenty of readable content.")
    doc.save(pdf_path)
    doc.close()

    ocr = _MockOCREngine()
    res = PdfExtractor(extract_tables=False, ocr_engine=ocr).extract(pdf_path, _make_record(pdf_path), "doc-native")
    assert ocr.calls == 0
    assert any("native text DPR page" in str(r.content) for r in res.records)


def test_mixed_pdf_and_page_level_ocr_isolation(tmp_path: Path) -> None:
    pdf_path = tmp_path / "mixed.pdf"
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Page 1 has sufficient native text so OCR is not needed here.")
    doc.new_page()  # Page 2: blank/scanned -> OCR call 1 (fails)
    doc.new_page()  # Page 3: blank/scanned -> OCR call 2 (succeeds)
    doc.save(pdf_path)
    doc.close()

    ocr = _MockOCREngine(fail_on_call=1)
    res = PdfExtractor(extract_tables=False, ocr_engine=ocr).extract(pdf_path, _make_record(pdf_path), "doc-mixed")
    assert ocr.calls == 2
    assert any("OCR error on page 2" in w for w in res.warnings)
    assert any("OCR recovered text call 2" in str(r.content) for r in res.records)


def test_tesseract_unavailable_returns_explicit_status() -> None:
    engine = TesseractLocalEngine()
    if not engine.is_available():
        res = engine.ocr_page(b"fake-png")
        assert res.status == "unavailable"
        assert res.text == ""


def test_scanned_pdf_invokes_ocr_and_preserves_original_file(tmp_path: Path) -> None:
    import hashlib

    pdf_path = tmp_path / "scanned.pdf"
    doc = pymupdf.open()
    doc.new_page()
    doc.new_page()
    doc.save(pdf_path)
    doc.close()

    before_hash = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
    ocr = _MockOCREngine()
    res = PdfExtractor(extract_tables=False, ocr_engine=ocr).extract(pdf_path, _make_record(pdf_path), "doc-scan")
    assert ocr.calls == 2
    assert len(res.records) >= 2
    assert hashlib.sha256(pdf_path.read_bytes()).hexdigest() == before_hash


def test_ocr_text_reaches_normalization_pipeline(tmp_path: Path) -> None:
    from backend.normalization.normalizer import run_normalization

    class _NormOCR:
        def is_available(self) -> bool:
            return True

        def ocr_page(self, png_bytes: bytes, *, lang: str = "eng") -> OCRPageResult:
            return OCRPageResult(
                text="Highway NH-48 Box Culvert at Ch. 12+400",
                confidence=None,
                engine="mock",
                language=lang,
                status="ok",
            )

    pdf_path = tmp_path / "scanned_nh48.pdf"
    doc = pymupdf.open()
    doc.new_page()
    doc.save(pdf_path)
    doc.close()

    res = PdfExtractor(extract_tables=False, ocr_engine=_NormOCR()).extract(pdf_path, _make_record(pdf_path), "doc-ocr-norm")
    extracted_dir = tmp_path / "processed" / "extracted"
    extracted_dir.mkdir(parents=True)
    jsonl_path = extracted_dir / "doc-ocr-norm.jsonl"
    jsonl_path.write_text("\n".join(r.model_dump_json() for r in res.records) + "\n", encoding="utf-8")

    norm = run_normalization(tmp_path / "processed")
    assert norm["summary"].project_alignment.highway_number in ("NH-48", "UNRESOLVED")


def test_ocr_engineering_quality_and_ambiguity() -> None:
    from backend.normalization.chainage import build_chainage_reference
    from backend.normalization.models import DocumentReference
    from backend.provenance.models import SourceLocator

    doc_ref = DocumentReference(
        document_id="doc-ocr",
        file_name="scanned.pdf",
        relative_path="scanned.pdf",
        file_format="pdf",
        reference="page:1",
        source_locator=SourceLocator(page=1),
    )

    # Clean OCR chainage
    ok_ref = build_chainage_reference("12+400", doc_ref)
    assert ok_ref.normalized_metres == 12400
    assert ok_ref.is_ambiguous is False

    # OCR-corrupted chainage ('O' instead of '0') -> must remain unresolved/ambiguous, never guessed
    bad_ref = build_chainage_reference("12+4OO", doc_ref)
    assert bad_ref.normalized_metres is None
    assert bad_ref.is_ambiguous is True
