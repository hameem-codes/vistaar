"""Tests for the read-only dataset inventory scanner and classifier."""

from pathlib import Path

from backend.config import Settings
from backend.inventory import (
    DocumentCategory,
    DocumentFormat,
    ProcessingStatus,
    scan_datasets,
)


def test_scan_missing_directory_returns_non_existent_report(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist"
    report = scan_datasets(missing)
    assert report.exists is False
    assert report.total_files == 0
    assert report.files == []


def test_scan_classifies_supported_formats_in_temp_dir(tmp_path: Path) -> None:
    (tmp_path / "Reports").mkdir()
    (tmp_path / "PATSC").mkdir()
    (tmp_path / "Align").mkdir()

    (tmp_path / "Reports" / "NH 753B Draft DPR (Main Report)-R1.pdf").write_bytes(b"%PDF-1.7")
    (tmp_path / "PATSC" / "Cost Estimate - Road works.xlsx").write_bytes(b"PK\x03\x04")
    (tmp_path / "PATSC" / "PATSC PPT (NH-753B).pptx").write_bytes(b"PK\x03\x04")
    (tmp_path / "Align" / "NH-753B Alignment R11.kmz").write_bytes(b"PK\x03\x04")
    (tmp_path / "notes.txt").write_text("ignore or classify other", encoding="utf-8")

    report = scan_datasets(tmp_path)
    assert report.exists is True
    assert report.total_files == 5
    assert report.counts_by_format == {
        "kmz": 1,
        "other": 1,
        "pdf": 1,
        "pptx": 1,
        "xlsx": 1,
    }
    assert report.counts_by_status == {ProcessingStatus.DISCOVERED.value: 5}

    by_name = {f.file_name: f for f in report.files}
    assert by_name["NH 753B Draft DPR (Main Report)-R1.pdf"].category == DocumentCategory.DPR_REPORT
    assert by_name["Cost Estimate - Road works.xlsx"].category == DocumentCategory.COST_ESTIMATE
    assert by_name["PATSC PPT (NH-753B).pptx"].category == DocumentCategory.PRESENTATION
    assert by_name["NH-753B Alignment R11.kmz"].category == DocumentCategory.ALIGNMENT_KMZ
    assert by_name["notes.txt"].format == DocumentFormat.OTHER
    assert by_name["notes.txt"].category == DocumentCategory.UNCLASSIFIED


def test_scan_real_datasets_directory_read_only() -> None:
    datasets_dir = Settings(_env_file=None).resolved_datasets_dir
    report = scan_datasets(datasets_dir)

    assert report.exists is True
    assert report.total_files == 15
    assert report.total_size_bytes > 0
    assert report.counts_by_format == {
        "kmz": 1,
        "pdf": 11,
        "pptx": 1,
        "xlsx": 2,
    }
    assert all(f.processing_status == ProcessingStatus.DISCOVERED for f in report.files)
    assert all(f.category != DocumentCategory.UNCLASSIFIED for f in report.files)
