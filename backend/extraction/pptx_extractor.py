"""PowerPoint (.pptx) extractor using python-pptx."""

from pathlib import Path
from pptx import Presentation

from backend.extraction.base import ExtractionResult
from backend.extraction.candidates import extract_boq_candidate_from_row
from backend.extraction.models import ContentType, ExtractedRecord, ExtractionStatus
from backend.inventory.models import DatasetFileRecord
from backend.provenance.models import SourceLocator


class PptxExtractor:
    """Extracts slide text, tables, and slide context from PPTX presentations."""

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
                error_message="Empty or missing PPTX file.",
            )

        try:
            prs = Presentation(str(file_path))
        except Exception as exc:
            return ExtractionResult(
                status=ExtractionStatus.ERROR,
                error_message=f"Failed to open PPTX: {exc}",
            )

        slide_count = len(prs.slides)
        records.append(
            ExtractedRecord(
                document_id=document_id,
                file_name=file_record.file_name,
                relative_path=file_record.relative_path,
                file_format=file_record.format,
                reference="metadata",
                content={"slide_count": slide_count},
                content_type=ContentType.DOCUMENT_METADATA,
                extraction_method="python_pptx_metadata",
                confidence=None,
                extraction_status=ExtractionStatus.SUCCESS,
                source_locator=SourceLocator(),
            )
        )

        if slide_count == 0:
            return ExtractionResult(
                status=ExtractionStatus.EMPTY,
                records=records,
                warnings=["Presentation contains 0 slides."],
            )

        for slide_idx, slide in enumerate(prs.slides, 1):
            slide_texts: list[str] = []
            for shape_idx, shape in enumerate(slide.shapes, 1):
                if shape.has_text_frame:
                    txt = shape.text_frame.text.strip()
                    if txt:
                        slide_texts.append(txt)

                if shape.has_table:
                    tables_count += 1
                    tbl_rows = [
                        [cell.text.strip() for cell in row.cells]
                        for row in shape.table.rows
                    ]
                    records.append(
                        ExtractedRecord(
                            document_id=document_id,
                            file_name=file_record.file_name,
                            relative_path=file_record.relative_path,
                            file_format=file_record.format,
                            reference=f"slide:{slide_idx}:table:{tables_count}",
                            content=tbl_rows,
                            content_type=ContentType.SLIDE_TABLE,
                            extraction_method="python_pptx_shapes",
                            confidence=None,
                            extraction_status=ExtractionStatus.SUCCESS,
                            source_locator=SourceLocator(slide=slide_idx, shape_index=shape_idx),
                        )
                    )
                    if len(tbl_rows) > 1:
                        headers = tbl_rows[0]
                        for r_idx, r_vals in enumerate(tbl_rows[1:], 2):
                            cand = extract_boq_candidate_from_row(
                                headers=headers,
                                row_values=r_vals,
                                sheet_or_slide_ref=f"slide:{slide_idx}:table:{tables_count}:row:{r_idx}",
                                locator=SourceLocator(slide=slide_idx, shape_index=shape_idx, row=r_idx),
                                file_record=file_record,
                                document_id=document_id,
                                method="pptx_boq_table_candidate",
                            )
                            if cand is not None:
                                records.append(cand)
                                candidates_count += 1

            records.append(
                ExtractedRecord(
                    document_id=document_id,
                    file_name=file_record.file_name,
                    relative_path=file_record.relative_path,
                    file_format=file_record.format,
                    reference=f"slide:{slide_idx}",
                    content="\n".join(slide_texts),
                    content_type=ContentType.SLIDE_TEXT,
                    extraction_method="python_pptx_shapes",
                    confidence=None,
                    extraction_status=(
                        ExtractionStatus.SUCCESS if slide_texts else ExtractionStatus.EMPTY
                    ),
                    source_locator=SourceLocator(slide=slide_idx),
                )
            )

        return ExtractionResult(
            status=ExtractionStatus.SUCCESS,
            records=records,
            tables_extracted=tables_count,
            engineering_candidates_extracted=candidates_count,
            warnings=warnings,
        )
