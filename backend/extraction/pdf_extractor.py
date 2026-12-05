"""PDF extractor using PyMuPDF (text + selective table extraction, no default OCR)."""

from pathlib import Path
import pymupdf

from backend.extraction.base import ExtractionResult
from backend.extraction.candidates import extract_pdf_engineering_candidates
from backend.extraction.models import ContentType, ExtractedRecord, ExtractionStatus
from backend.extraction.ocr import OCREngine, PaddleOCREngine, TesseractLocalEngine
from backend.inventory.models import DatasetFileRecord, DocumentCategory
from backend.provenance.models import SourceLocator

_CAD_DRAWING_CATEGORIES = {
    DocumentCategory.PLAN_AND_PROFILE,
    DocumentCategory.ROAD_FURNITURE_DRAWING,
    DocumentCategory.TYPICAL_CROSS_SECTION,
}


class PdfExtractor:
    """Extracts page text, tables (on non-CAD pages), and metadata from PDFs."""

    def __init__(
        self,
        extract_tables: bool = True,
        ocr_engine: OCREngine | None = None,
        min_native_chars: int = 20,
    ) -> None:
        self.extract_tables = extract_tables
        if ocr_engine is not None:
            self.ocr_engine = ocr_engine
        else:
            paddle = PaddleOCREngine()
            self.ocr_engine = paddle if paddle.is_available() else TesseractLocalEngine()
        self.min_native_chars = min_native_chars

    def extract(
        self,
        file_path: Path,
        file_record: DatasetFileRecord,
        document_id: str,
    ) -> ExtractionResult:
        records: list[ExtractedRecord] = []
        warnings: list[str] = []
        tables_count = 0
        candidates_count = 0

        if not file_path.exists() or file_path.stat().st_size == 0:
            return ExtractionResult(
                status=ExtractionStatus.EMPTY,
                warnings=["File is missing or zero bytes."],
                error_message="Empty or missing PDF file.",
            )

        try:
            doc = pymupdf.open(file_path)
        except Exception as exc:
            return ExtractionResult(
                status=ExtractionStatus.ERROR,
                error_message=f"Failed to open PDF: {exc}",
            )

        try:
            page_count = len(doc)
            records.append(
                ExtractedRecord(
                    document_id=document_id,
                    file_name=file_record.file_name,
                    relative_path=file_record.relative_path,
                    file_format=file_record.format,
                    reference="metadata",
                    content={"page_count": page_count, "pdf_metadata": doc.metadata or {}},
                    content_type=ContentType.DOCUMENT_METADATA,
                    extraction_method="pymupdf_metadata",
                    confidence=None,
                    extraction_status=ExtractionStatus.SUCCESS,
                    source_locator=SourceLocator(),
                )
            )

            if page_count == 0:
                return ExtractionResult(
                    status=ExtractionStatus.EMPTY,
                    records=records,
                    warnings=["PDF contains 0 pages."],
                )

            run_tables = self.extract_tables and (
                file_record.category not in _CAD_DRAWING_CATEGORIES
            )
            if self.extract_tables and not run_tables:
                warnings.append(
                    f"Skipped table detection for CAD drawing category '{file_record.category.value}'."
                )

            empty_pages = 0
            for idx in range(page_count):
                page_num = idx + 1
                page = doc[idx]
                text = (page.get_text("text") or "").strip()
                extraction_method = "native_text"
                if len(text) < self.min_native_chars:
                    try:
                        pix = page.get_pixmap(matrix=pymupdf.Matrix(150 / 72, 150 / 72))
                        ocr_res = self.ocr_engine.ocr_page(pix.tobytes("png"))
                        if ocr_res.status == "ok" and ocr_res.text:
                            text = ocr_res.text
                            extraction_method = "ocr"
                        elif ocr_res.status == "unavailable":
                            warnings.append(f"OCR unavailable on page {page_num}: {ocr_res.error or 'missing engine'}")
                        elif ocr_res.status == "error":
                            warnings.append(f"OCR error on page {page_num}: {ocr_res.error or 'unknown error'}")
                    except Exception as ocr_exc:
                        warnings.append(f"OCR error on page {page_num}: {ocr_exc}")

                if not text:
                    empty_pages += 1
                    records.append(
                        ExtractedRecord(
                            document_id=document_id,
                            file_name=file_record.file_name,
                            relative_path=file_record.relative_path,
                            file_format=file_record.format,
                            reference=f"page:{page_num}",
                            content="",
                            content_type=ContentType.PAGE_TEXT,
                            extraction_method="pymupdf_text",
                            confidence=None,
                            extraction_status=ExtractionStatus.EMPTY,
                            source_locator=SourceLocator(page=page_num),
                            error_message="No extractable text layer on page (OCR not run by default).",
                        )
                    )
                else:
                    records.append(
                        ExtractedRecord(
                            document_id=document_id,
                            file_name=file_record.file_name,
                            relative_path=file_record.relative_path,
                            file_format=file_record.format,
                            reference=f"page:{page_num}",
                            content=text,
                            content_type=ContentType.PAGE_TEXT,
                            extraction_method="pymupdf_text",
                            confidence=0.95,
                            confidence_source="native_pdf_text",
                            tool_version=f"pymupdf-{getattr(pymupdf, '__version__', 'unknown')}",
                            extraction_status=ExtractionStatus.SUCCESS,
                            source_locator=SourceLocator(page=page_num),
                        )
                    )

                    cands = extract_pdf_engineering_candidates(
                        text=text,
                        page_num=page_num,
                        file_record=file_record,
                        document_id=document_id,
                    )
                    records.extend(cands)
                    candidates_count += len(cands)

                if run_tables and page.rect.width <= 950 and page.rect.height <= 950:
                    try:
                        finder = page.find_tables()
                        for t_idx, tbl in enumerate(finder.tables, 1):
                            extracted_tbl = tbl.extract()
                            if extracted_tbl:
                                tables_count += 1
                                records.append(
                                    ExtractedRecord(
                                        document_id=document_id,
                                        file_name=file_record.file_name,
                                        relative_path=file_record.relative_path,
                                        file_format=file_record.format,
                                        reference=f"page:{page_num}:table:{t_idx}",
                                        content=extracted_tbl,
                                        content_type=ContentType.TABLE,
                                        extraction_method="pymupdf_find_tables",
                                        confidence=0.95,
                                        confidence_source="native_pdf_table",
                                        tool_version=f"pymupdf-{getattr(pymupdf, '__version__', 'unknown')}",
                                        extraction_status=ExtractionStatus.SUCCESS,
                                        source_locator=SourceLocator(
                                            page=page_num,
                                            table_index=t_idx,
                                            bbox=[float(v) for v in tbl.bbox] if getattr(tbl, "bbox", None) else None,
                                        ),
                                    )
                                )
                    except Exception as tbl_exc:
                        warnings.append(f"Table extraction failed on page {page_num}: {tbl_exc}")

            if empty_pages == page_count:
                status = ExtractionStatus.EMPTY
            elif empty_pages > 0:
                status = ExtractionStatus.PARTIAL
                warnings.append(f"{empty_pages} of {page_count} pages had no extractable text.")
            else:
                status = ExtractionStatus.SUCCESS

            return ExtractionResult(
                status=status,
                records=records,
                tables_extracted=tables_count,
                engineering_candidates_extracted=candidates_count,
                warnings=warnings,
            )
        finally:
            doc.close()
