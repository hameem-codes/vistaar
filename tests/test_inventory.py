"""Tests for the read-only dataset inventory scanner and classifier."""

from pathlib import Path

import pytest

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


def test_safe_resolve_file_allows_normal_and_nested_files(tmp_path: Path) -> None:
    from backend.api.routes.inventory import _safe_resolve_file
    from backend.config import Settings

    datasets_dir = tmp_path / "Datasets"
    uploads_dir = tmp_path / "processed_data" / "uploads"
    datasets_dir.mkdir(parents=True)
    uploads_dir.mkdir(parents=True)

    normal_file = datasets_dir / "sample.pdf"
    normal_file.write_bytes(b"%PDF-1.4")
    nested_file = uploads_dir / "sub" / "nested.pdf"
    nested_file.parent.mkdir(parents=True)
    nested_file.write_bytes(b"%PDF-1.4")

    settings = Settings(datasets_dir=datasets_dir, processed_data_dir=tmp_path / "processed_data")

    assert _safe_resolve_file("sample.pdf", settings) == normal_file.resolve()
    assert _safe_resolve_file("uploads/sub/nested.pdf", settings) == nested_file.resolve()


def test_safe_resolve_file_rejects_sibling_prefix_and_traversal_and_absolute(tmp_path: Path) -> None:
    from fastapi import HTTPException
    from backend.api.routes.inventory import _safe_resolve_file
    from backend.config import Settings

    datasets_dir = tmp_path / "Datasets"
    uploads_dir = tmp_path / "processed_data" / "uploads"
    sibling_uploads = tmp_path / "processed_data" / "uploads_backup"
    sibling_datasets = tmp_path / "Datasets_secret"
    for d in (datasets_dir, uploads_dir, sibling_uploads, sibling_datasets):
        d.mkdir(parents=True)

    (sibling_uploads / "secret.pdf").write_bytes(b"secret")
    (sibling_datasets / "secret.pdf").write_bytes(b"secret")
    outside_abs = tmp_path / "outside.pdf"
    outside_abs.write_bytes(b"outside")

    settings = Settings(datasets_dir=datasets_dir, processed_data_dir=tmp_path / "processed_data")

    for bad_path in (
        "uploads/../uploads_backup/secret.pdf",
        "../Datasets_secret/secret.pdf",
        "../../outside.pdf",
        "..\\..\\outside.pdf",
        "uploads\\..\\uploads_backup\\secret.pdf",
        "uploads/..\\../outside.pdf",
        "/tmp/outside.pdf",
        "C:\\outside.pdf",
        "C:/outside.pdf",
        "\\\\server\\share\\outside.pdf",
        "//server/share/outside.pdf",
        str(outside_abs),
    ):
        with pytest.raises(HTTPException) as exc_info:
            _safe_resolve_file(bad_path, settings)
        assert exc_info.value.status_code == 400

    # Valid relative path that does not exist must still return 404
    with pytest.raises(HTTPException) as exc_info:
        _safe_resolve_file("missing_document.pdf", settings)
    assert exc_info.value.status_code == 404


def test_safe_resolve_file_rejects_symlink_escaping_base_dir(tmp_path: Path) -> None:
    from fastapi import HTTPException
    from backend.api.routes.inventory import _safe_resolve_file
    from backend.config import Settings

    datasets_dir = tmp_path / "Datasets"
    datasets_dir.mkdir(parents=True)
    outside_file = tmp_path / "outside_secret.pdf"
    outside_file.write_bytes(b"secret")

    symlink_path = datasets_dir / "escape.pdf"
    try:
        symlink_path.symlink_to(outside_file)
    except OSError:
        pytest.skip("OS/user privileges do not permit creating symlinks.")

    settings = Settings(datasets_dir=datasets_dir, processed_data_dir=tmp_path / "processed_data")
    with pytest.raises(HTTPException) as exc_info:
        _safe_resolve_file("escape.pdf", settings)
    assert exc_info.value.status_code == 400
