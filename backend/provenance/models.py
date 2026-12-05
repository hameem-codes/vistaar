"""Provenance models for tracking exact source locations of extracted records."""

from pydantic import BaseModel


class SourceLocator(BaseModel):
    """Exact coordinate pointer back to a source document element."""

    page: int | None = None
    table_index: int | None = None
    sheet: str | None = None
    sheet_state: str | None = None
    cell: str | None = None
    row: int | None = None
    col: int | None = None
    slide: int | None = None
    shape_index: int | None = None
    kml_file: str | None = None
    placemark_index: int | None = None
    placemark_name: str | None = None
    chainage_context: str | None = None
    bbox: list[float] | None = None
