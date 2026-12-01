"""Shared base utilities and protocol for format-specific extractors."""

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from backend.extraction.models import ExtractedRecord, ExtractionStatus
from backend.inventory.models import DatasetFileRecord


@dataclass
class ExtractionResult:
    """In-memory result returned by a single-document extractor."""

    status: ExtractionStatus
    records: list[ExtractedRecord] = field(default_factory=list)
    tables_extracted: int = 0
    engineering_candidates_extracted: int = 0
    formula_errors_detected: int = 0
    warnings: list[str] = field(default_factory=list)
    error_message: str | None = None


class DocumentExtractor(Protocol):
    """Protocol implemented by all format-specific extractors."""

    def extract(self, file_path: Path, file_record: DatasetFileRecord, document_id: str) -> ExtractionResult:
        """Extract structured records from `file_path`."""
        ...


def compute_document_id(relative_path: str) -> str:
    """Return a deterministic document ID derived from the relative path."""
    return hashlib.sha256(relative_path.encode("utf-8")).hexdigest()[:16]


def compute_file_fingerprint(file_record: DatasetFileRecord) -> str:
    """Return a fast fingerprint using relative path, size, and mtime."""
    raw = f"{file_record.relative_path}|{file_record.size_bytes}|{file_record.modified_at_utc.isoformat()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
