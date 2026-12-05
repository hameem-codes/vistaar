"""Excel (.xlsx) extractor using openpyxl in dual value/formula mode."""

from pathlib import Path
import openpyxl
from openpyxl.utils import get_column_letter

from backend.extraction.base import ExtractionResult
from backend.extraction.candidates import extract_boq_candidate_from_row
from backend.extraction.models import ContentType, ExtractedRecord, ExtractionStatus
from backend.inventory.models import DatasetFileRecord
from backend.provenance.models import SourceLocator

EXCEL_ERROR_TOKENS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!")


class ExcelExtractor:
    """Extracts visible and hidden worksheets, values, formulas, and formula errors."""

    def extract(
        self,
        file_path: Path,
        file_record: DatasetFileRecord,
        document_id: str,
    ) -> ExtractionResult:
        records: list[ExtractedRecord] = []
        warnings: list[str] = []
        formula_errors = 0
        candidates_count = 0

        if not file_path.exists() or file_path.stat().st_size == 0:
            return ExtractionResult(
                status=ExtractionStatus.EMPTY,
                warnings=["File is missing or zero bytes."],
                error_message="Empty or missing XLSX file.",
            )

        try:
            wb_val = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
            wb_frm = openpyxl.load_workbook(file_path, data_only=False, read_only=True)
        except Exception as exc:
            return ExtractionResult(
                status=ExtractionStatus.ERROR,
                error_message=f"Failed to open XLSX: {exc}",
            )

        try:
            sheet_names = wb_val.sheetnames
            records.append(
                ExtractedRecord(
                    document_id=document_id,
                    file_name=file_record.file_name,
                    relative_path=file_record.relative_path,
                    file_format=file_record.format,
                    reference="metadata",
                    content={"sheet_count": len(sheet_names), "sheet_names": sheet_names},
                    content_type=ContentType.DOCUMENT_METADATA,
                    extraction_method="openpyxl_metadata",
                    confidence=None,
                    extraction_status=ExtractionStatus.SUCCESS,
                    source_locator=SourceLocator(),
                )
            )

            non_empty_cells_total = 0
            for sheet_name in sheet_names:
                ws_v = wb_val[sheet_name]
                ws_f = wb_frm[sheet_name]
                sheet_state = ws_v.sheet_state or "visible"
                headers: list[str] = []

                for r_idx, (row_v, row_f) in enumerate(
                    zip(ws_v.iter_rows(values_only=True), ws_f.iter_rows(values_only=True)),
                    1,
                ):
                    if not any(v is not None for v in row_v) and not any(f is not None for f in row_f):
                        continue

                    # Capture first likely header row for BOQ candidate extraction
                    if not headers and sum(1 for v in row_v if isinstance(v, str) and v.strip()) >= 2:
                        headers = [str(v).strip() if v is not None else "" for v in row_v]

                    max_len = max(len(row_v), len(row_f))
                    for c_idx in range(1, max_len + 1):
                        val = row_v[c_idx - 1] if c_idx - 1 < len(row_v) else None
                        frm = row_f[c_idx - 1] if c_idx - 1 < len(row_f) else None
                        if val is None and frm is None:
                            continue

                        non_empty_cells_total += 1
                        cell_ref = f"{get_column_letter(c_idx)}{r_idx}"
                        formula_str = frm if isinstance(frm, str) and frm.startswith("=") else None
                        is_err = isinstance(val, str) and any(tok in val for tok in EXCEL_ERROR_TOKENS)

                        if is_err:
                            formula_errors += 1
                            records.append(
                                ExtractedRecord(
                                    document_id=document_id,
                                    file_name=file_record.file_name,
                                    relative_path=file_record.relative_path,
                                    file_format=file_record.format,
                                    reference=f"sheet:{sheet_name}!{cell_ref}",
                                    content={"value": val, "formula": formula_str},
                                    content_type=ContentType.FORMULA_ERROR,
                                    extraction_method="openpyxl_dual_read",
                                    confidence=None,
                                    extraction_status=ExtractionStatus.SUCCESS,
                                    source_locator=SourceLocator(
                                        sheet=sheet_name,
                                        sheet_state=sheet_state,
                                        cell=cell_ref,
                                        row=r_idx,
                                        col=c_idx,
                                    ),
                                    error_message=f"Excel formula error token detected: {val}",
                                )
                            )
                        else:
                            records.append(
                                ExtractedRecord(
                                    document_id=document_id,
                                    file_name=file_record.file_name,
                                    relative_path=file_record.relative_path,
                                    file_format=file_record.format,
                                    reference=f"sheet:{sheet_name}!{cell_ref}",
                                    content={"value": val, "formula": formula_str},
                                    content_type=ContentType.CELL,
                                    extraction_method="openpyxl_dual_read",
                                    confidence=0.95,
                                    confidence_source="openpyxl_cell",
                                    tool_version=f"openpyxl-{getattr(openpyxl, '__version__', 'unknown')}",
                                    extraction_status=ExtractionStatus.SUCCESS,
                                    source_locator=SourceLocator(
                                        sheet=sheet_name,
                                        sheet_state=sheet_state,
                                        cell=cell_ref,
                                        row=r_idx,
                                        col=c_idx,
                                    ),
                                )
                            )

                    if headers and r_idx > 1:
                        cand = extract_boq_candidate_from_row(
                            headers=headers,
                            row_values=list(row_v),
                            sheet_or_slide_ref=f"sheet:{sheet_name}:row:{r_idx}",
                            locator=SourceLocator(
                                sheet=sheet_name,
                                sheet_state=sheet_state,
                                row=r_idx,
                            ),
                            file_record=file_record,
                            document_id=document_id,
                            method="excel_boq_header_candidate",
                        )
                        if cand is not None:
                            records.append(cand)
                            candidates_count += 1

            status = ExtractionStatus.EMPTY if non_empty_cells_total == 0 else ExtractionStatus.SUCCESS
            if non_empty_cells_total == 0:
                warnings.append("Workbook contains no non-empty cells.")

            return ExtractionResult(
                status=status,
                records=records,
                engineering_candidates_extracted=candidates_count,
                formula_errors_detected=formula_errors,
                warnings=warnings,
            )
        finally:
            wb_val.close()
            wb_frm.close()
