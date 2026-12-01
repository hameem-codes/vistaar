"""Unit tests for PDF, Excel, PowerPoint, and KMZ extractors using small fixtures."""

from datetime import datetime, timezone
from pathlib import Path
import zipfile

import openpyxl
import pymupdf
from pptx import Presentation

from backend.extraction.base import compute_document_id
from backend.extraction.excel_extractor import ExcelExtractor
from backend.extraction.kmz_extractor import KmzExtractor
from backend.extraction.models import ContentType, ExtractionStatus
from backend.extraction.pdf_extractor import PdfExtractor
from backend.extraction.pptx_extractor import PptxExtractor
from backend.inventory.models import (
    DatasetFileRecord,
    DocumentCategory,
    DocumentFormat,
)


def _make_record(name: str, fmt: DocumentFormat, cat: DocumentCategory, size: int = 100) -> DatasetFileRecord:
    return DatasetFileRecord(
        file_name=name,
        relative_path=name,
        folder_group=".",
        extension=f".{fmt.value}",
        format=fmt,
        category=cat,
        size_bytes=size,
        size_mb=round(size / (1024 * 1024), 3),
        modified_at_utc=datetime.now(timezone.utc),
    )


def test_pdf_extractor_preserves_pages_and_tcs_candidates(tmp_path: Path) -> None:
    pdf_path = tmp_path / "tcs_schedule.pdf"
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "1 116+670 117+240 570 TCS-1\nFour-Lane Carriageway")
    doc.new_page()  # empty page 2
    doc.save(pdf_path)
    doc.close()

    rec = _make_record("tcs_schedule.pdf", DocumentFormat.PDF, DocumentCategory.TCS_SCHEDULE, pdf_path.stat().st_size)
    res = PdfExtractor().extract(pdf_path, rec, compute_document_id(rec.relative_path))

    assert res.status == ExtractionStatus.PARTIAL
    page_texts = [r for r in res.records if r.content_type == ContentType.PAGE_TEXT]
    assert len(page_texts) == 2
    assert page_texts[0].source_locator.page == 1
    assert page_texts[0].extraction_status == ExtractionStatus.SUCCESS
    assert page_texts[0].confidence is None
    assert page_texts[1].source_locator.page == 2
    assert page_texts[1].extraction_status == ExtractionStatus.EMPTY

    cands = [r for r in res.records if r.content_type == ContentType.ENGINEERING_CANDIDATE]
    assert len(cands) == 1
    assert cands[0].content["start_chainage"] == "116+670"
    assert cands[0].content["end_chainage"] == "117+240"
    assert cands[0].content["segment_length_m"] == 570
    assert cands[0].content["tcs_reference"] == "TCS-1"


def test_pdf_extractor_handles_empty_and_corrupt_files(tmp_path: Path) -> None:
    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.write_bytes(b"")
    rec_empty = _make_record("empty.pdf", DocumentFormat.PDF, DocumentCategory.UNCLASSIFIED, 0)
    res_empty = PdfExtractor().extract(empty_pdf, rec_empty, "doc1")
    assert res_empty.status == ExtractionStatus.EMPTY

    corrupt_pdf = tmp_path / "corrupt.pdf"
    corrupt_pdf.write_bytes(b"not a valid pdf")
    rec_corrupt = _make_record("corrupt.pdf", DocumentFormat.PDF, DocumentCategory.UNCLASSIFIED, 15)
    res_corrupt = PdfExtractor().extract(corrupt_pdf, rec_corrupt, "doc2")
    assert res_corrupt.status == ExtractionStatus.ERROR
    assert res_corrupt.error_message is not None


def test_excel_extractor_reads_hidden_sheets_formulas_and_errors(tmp_path: Path) -> None:
    xlsx_path = tmp_path / "cost.xlsx"
    wb = openpyxl.Workbook()
    ws_vis = wb.active
    ws_vis.title = "RECAP"
    ws_vis["A1"] = "Description"
    ws_vis["B1"] = "Amount"
    ws_vis["A2"] = "Main Carriageway"
    ws_vis["B2"] = "=10+20"

    ws_hid = wb.create_sheet("HiddenCalc")
    ws_hid.sheet_state = "hidden"
    ws_hid["A1"] = "#REF!"
    ws_hid["B1"] = "=SheetDeleted!A1"
    wb.save(xlsx_path)

    rec = _make_record("cost.xlsx", DocumentFormat.XLSX, DocumentCategory.COST_ESTIMATE, xlsx_path.stat().st_size)
    res = ExcelExtractor().extract(xlsx_path, rec, "doc_xlsx")

    assert res.status == ExtractionStatus.SUCCESS
    assert res.formula_errors_detected == 1

    err_records = [r for r in res.records if r.content_type == ContentType.FORMULA_ERROR]
    assert len(err_records) == 1
    assert err_records[0].source_locator.sheet == "HiddenCalc"
    assert err_records[0].source_locator.sheet_state == "hidden"
    assert err_records[0].source_locator.cell == "A1"

    b2_records = [r for r in res.records if r.reference == "sheet:RECAP!B2"]
    assert len(b2_records) == 1
    assert b2_records[0].content["formula"] == "=10+20"


def test_pptx_extractor_preserves_slides_and_tables(tmp_path: Path) -> None:
    pptx_path = tmp_path / "deck.pptx"
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = "NH-753B Cost Summary"
    tbl = slide.shapes.add_table(2, 2, 100, 100, 500, 200).table
    tbl.cell(0, 0).text = "Description"
    tbl.cell(0, 1).text = "Amount"
    tbl.cell(1, 0).text = "Civil Cost"
    tbl.cell(1, 1).text = "790.08"
    prs.save(pptx_path)

    rec = _make_record("deck.pptx", DocumentFormat.PPTX, DocumentCategory.PRESENTATION, pptx_path.stat().st_size)
    res = PptxExtractor().extract(pptx_path, rec, "doc_pptx")

    assert res.status == ExtractionStatus.SUCCESS
    assert res.tables_extracted == 1
    assert res.engineering_candidates_extracted == 1
    slide_texts = [r for r in res.records if r.content_type == ContentType.SLIDE_TEXT]
    assert len(slide_texts) == 1
    assert slide_texts[0].source_locator.slide == 1
    assert "NH-753B Cost Summary" in slide_texts[0].content


def test_kmz_extractor_valid_and_malformed(tmp_path: Path) -> None:
    valid_kmz = tmp_path / "align.kmz"
    kml_body = """<?xml version="1.0" encoding="UTF-8"?>
    <kml xmlns="http://www.opengis.net/kml/2.2">
      <Document>
        <Placemark>
          <name>116+670</name>
          <Point><coordinates>73.83,21.53,0</coordinates></Point>
        </Placemark>
      </Document>
    </kml>"""
    with zipfile.ZipFile(valid_kmz, "w") as zf:
        zf.writestr("doc.kml", kml_body)

    rec = _make_record("align.kmz", DocumentFormat.KMZ, DocumentCategory.ALIGNMENT_KMZ, valid_kmz.stat().st_size)
    res = KmzExtractor().extract(valid_kmz, rec, "doc_kmz")
    assert res.status == ExtractionStatus.SUCCESS
    pms = [r for r in res.records if r.content_type == ContentType.PLACEMARK]
    assert len(pms) == 1
    assert pms[0].content["chainage_label"] == "116+670"
    assert pms[0].source_locator.kml_file == "doc.kml"

    # Malformed zip
    bad_zip = tmp_path / "bad.kmz"
    bad_zip.write_bytes(b"not a zip")
    res_bad = KmzExtractor().extract(bad_zip, rec, "doc_bad")
    assert res_bad.status == ExtractionStatus.ERROR

    # Malformed XML inside valid zip
    bad_xml_kmz = tmp_path / "bad_xml.kmz"
    with zipfile.ZipFile(bad_xml_kmz, "w") as zf:
        zf.writestr("broken.kml", "<kml><unclosed></kml>")
    res_bad_xml = KmzExtractor().extract(bad_xml_kmz, rec, "doc_bad_xml")
    assert res_bad_xml.status == ExtractionStatus.ERROR
