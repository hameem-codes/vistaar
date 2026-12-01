"""Lightweight engineering candidate extractors.

Extracts explicit engineering fields (chainages, structures, TCS references,
BOQ items) where clearly present in source text or tables, without applying
validation rules or merging distinct chainage coordinate systems.
"""

import re
from typing import Any

from backend.extraction.models import ContentType, ExtractedRecord, ExtractionStatus
from backend.inventory.models import DatasetFileRecord
from backend.provenance.models import SourceLocator

_TCS_ROW_RE = re.compile(
    r"(?:^|\n)\s*(\d+)\s+(\d{2,3}\+\d{3})\s+(\d{2,3}\+\d{3})\s+(\d+)\s+(TCS-[A-Za-z0-9\(\)\-]+)",
)
_CAD_STRUCTURE_RE = re.compile(
    r"TYPE:\s*([A-Za-z0-9 /\-]+?)\s*\n\s*CHAINAGE:\s*(\d{2,3}\+\d{3})\s*\n\s*SPAN:\s*([^\n]+)",
    re.IGNORECASE,
)
_CHAINAGE_TOKEN_RE = re.compile(r"^\d{2,3}\+\d{3}(?:\.\d+)?$")


def detect_chainage_context(text: str) -> str:
    """Infer explicit chainage context without silently merging road systems."""
    lower = text.lower()
    if "service road" in lower or "slip road" in lower:
        return "service_or_slip_road"
    if "nh-56" in lower or "cross road" in lower or "cross-road" in lower:
        return "cross_road"
    return "main_carriageway_or_unspecified"


def extract_pdf_engineering_candidates(
    text: str,
    page_num: int,
    file_record: DatasetFileRecord,
    document_id: str,
) -> list[ExtractedRecord]:
    """Extract explicit TCS and structure candidates from a PDF page's text."""
    candidates: list[ExtractedRecord] = []
    context = detect_chainage_context(text)

    for idx, match in enumerate(_TCS_ROW_RE.finditer(text), 1):
        sr_no, start_ch, end_ch, seg_len, tcs_ref = match.groups()
        candidates.append(
            ExtractedRecord(
                document_id=document_id,
                file_name=file_record.file_name,
                relative_path=file_record.relative_path,
                file_format=file_record.format,
                reference=f"page:{page_num}:tcs_candidate:{sr_no}",
                content={
                    "sr_no": int(sr_no),
                    "start_chainage": start_ch,
                    "end_chainage": end_ch,
                    "segment_length_m": int(seg_len),
                    "tcs_reference": tcs_ref.strip(),
                    "chainage_context": context,
                },
                content_type=ContentType.ENGINEERING_CANDIDATE,
                extraction_method="regex_tcs_schedule_candidate",
                confidence=None,
                extraction_status=ExtractionStatus.SUCCESS,
                source_locator=SourceLocator(page=page_num, row=idx, chainage_context=context),
            )
        )

    for idx, match in enumerate(_CAD_STRUCTURE_RE.finditer(text), 1):
        st_type, st_ch, st_span = match.groups()
        candidates.append(
            ExtractedRecord(
                document_id=document_id,
                file_name=file_record.file_name,
                relative_path=file_record.relative_path,
                file_format=file_record.format,
                reference=f"page:{page_num}:structure_candidate:{idx}",
                content={
                    "structure_type": st_type.strip(),
                    "structure_chainage": st_ch.strip(),
                    "structure_dimensions": st_span.strip(),
                    "chainage_context": context,
                },
                content_type=ContentType.ENGINEERING_CANDIDATE,
                extraction_method="regex_cad_structure_candidate",
                confidence=None,
                extraction_status=ExtractionStatus.SUCCESS,
                source_locator=SourceLocator(page=page_num, chainage_context=context),
            )
        )

    return candidates


def is_chainage_label(text: str) -> bool:
    """Return True if `text` matches a standard `ddd+ddd` chainage label."""
    return bool(_CHAINAGE_TOKEN_RE.match(text.strip()))


def extract_boq_candidate_from_row(
    headers: list[str],
    row_values: list[Any],
    sheet_or_slide_ref: str,
    locator: SourceLocator,
    file_record: DatasetFileRecord,
    document_id: str,
    method: str,
) -> ExtractedRecord | None:
    """Build a BOQ engineering candidate record when explicit BOQ columns exist."""
    if not headers or not row_values:
        return None

    norm_headers = [str(h).strip().lower() if h is not None else "" for h in headers]
    desc_idx = next((i for i, h in enumerate(norm_headers) if "description" in h or "item" in h), None)
    amt_idx = next((i for i, h in enumerate(norm_headers) if "amount" in h), None)
    qty_idx = next((i for i, h in enumerate(norm_headers) if "qty" in h or "quantity" in h), None)
    unit_idx = next((i for i, h in enumerate(norm_headers) if h == "unit" or "unit" in h), None)
    rate_idx = next((i for i, h in enumerate(norm_headers) if h == "rate" or "rate" in h), None)

    if desc_idx is None or (amt_idx is None and qty_idx is None):
        return None

    desc_val = row_values[desc_idx] if desc_idx < len(row_values) else None
    if desc_val is None or not str(desc_val).strip():
        return None

    payload = {
        "boq_item_description": str(desc_val).strip(),
        "quantity": row_values[qty_idx] if qty_idx is not None and qty_idx < len(row_values) else None,
        "unit": row_values[unit_idx] if unit_idx is not None and unit_idx < len(row_values) else None,
        "rate": row_values[rate_idx] if rate_idx is not None and rate_idx < len(row_values) else None,
        "amount": row_values[amt_idx] if amt_idx is not None and amt_idx < len(row_values) else None,
    }
    if all(payload[k] is None for k in ("quantity", "rate", "amount")):
        return None

    return ExtractedRecord(
        document_id=document_id,
        file_name=file_record.file_name,
        relative_path=file_record.relative_path,
        file_format=file_record.format,
        reference=sheet_or_slide_ref,
        content=payload,
        content_type=ContentType.ENGINEERING_CANDIDATE,
        extraction_method=method,
        confidence=None,
        extraction_status=ExtractionStatus.SUCCESS,
        source_locator=locator,
    )
