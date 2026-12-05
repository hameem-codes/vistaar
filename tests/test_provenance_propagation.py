"""Regression tests for extraction provenance and confidence propagation."""

from datetime import datetime, timezone

from backend.extraction.models import ContentType, ExtractedRecord, ExtractionStatus
from backend.inventory.models import DocumentFormat
from backend.normalization.models import DocumentReference
from backend.normalization.normalizer import _to_doc_ref
from backend.provenance.models import SourceLocator


def test_provenance_and_confidence_propagate_through_normalization() -> None:
    ts = datetime(2026, 12, 5, 2, 0, 0, tzinfo=timezone.utc)
    rec = ExtractedRecord(
        document_id="doc_1",
        file_name="Schedule_B.pdf",
        relative_path="Schedule_B.pdf",
        file_format=DocumentFormat.PDF,
        reference="page:14:table:1",
        content="4x35+8x30m",
        content_type=ContentType.TABLE,
        extraction_method="pymupdf_find_tables",
        confidence=0.95,
        confidence_source="native_pdf_table",
        document_version_hash="abc123sha256",
        tool_version="pymupdf-1.24.0",
        extracted_at_utc=ts,
        extraction_status=ExtractionStatus.SUCCESS,
        source_locator=SourceLocator(page=14, table_index=1, bbox=[10.0, 20.0, 100.0, 40.0]),
    )
    doc_ref = _to_doc_ref(rec.model_dump())
    assert doc_ref.document_version_hash == "abc123sha256"
    assert doc_ref.extraction_method == "pymupdf_find_tables"
    assert doc_ref.tool_version == "pymupdf-1.24.0"
    assert doc_ref.extracted_at_utc == ts
    assert doc_ref.confidence == 0.95
    assert doc_ref.confidence_source == "native_pdf_table"
    assert doc_ref.source_locator.bbox == [10.0, 20.0, 100.0, 40.0]


def test_missing_metadata_explicit_none_and_backward_compatible() -> None:
    legacy_payload = {
        "document_id": "legacy_doc",
        "file_name": "BOQ.xlsx",
        "relative_path": "BOQ.xlsx",
        "file_format": "xlsx",
        "reference": "sheet:Abs:cell:D10",
        "source_locator": {"sheet": "Abs", "cell": "D10"},
    }
    doc_ref = _to_doc_ref(legacy_payload)
    assert isinstance(doc_ref, DocumentReference)
    assert doc_ref.document_version_hash is None
    assert doc_ref.extraction_method is None
    assert doc_ref.tool_version is None
    assert doc_ref.extracted_at_utc is None
    assert doc_ref.confidence is None
    assert doc_ref.confidence_source is None
    assert doc_ref.source_locator.bbox is None
