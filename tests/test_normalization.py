"""Tests for chainage parsing, context separation, and entity normalization."""

from backend.inventory.models import DocumentFormat
from backend.normalization import (
    ChainageSystem,
    DocumentReference,
    RoadContext,
    build_chainage_reference,
    classify_local_road_context,
    normalize_structure_type,
    parse_chainage_to_metres,
    parse_span_dimensions,
)
from backend.provenance.models import SourceLocator


def _dummy_ref(ref: str = "page:1") -> DocumentReference:
    return DocumentReference(
        document_id="doc1",
        file_name="sample.pdf",
        relative_path="sample.pdf",
        file_format=DocumentFormat.PDF,
        reference=ref,
        source_locator=SourceLocator(page=1),
    )


def test_chainage_parsing_across_formats() -> None:
    assert parse_chainage_to_metres("116+670") == (116670, "plus_format")
    assert parse_chainage_to_metres("km 118/745") == (118745, "slash_km")
    assert parse_chainage_to_metres("172900") == (172900, "numeric_metres")
    assert parse_chainage_to_metres("116.670 km", allow_decimal_km=True) == (116670, "decimal_km")
    assert parse_chainage_to_metres("invalid-ch") == (None, "unparseable")


def test_chainage_reference_preserves_raw_and_provenance() -> None:
    ref = _dummy_ref("page:4")
    ch = build_chainage_reference(
        "116+670",
        ref,
        chainage_system=ChainageSystem.DESIGN,
        road_context=RoadContext.MAIN_CARRIAGEWAY,
    )
    assert ch.raw_value == "116+670"
    assert ch.normalized_metres == 116670
    assert ch.chainage_system == ChainageSystem.DESIGN
    assert ch.road_context == RoadContext.MAIN_CARRIAGEWAY
    assert ch.is_ambiguous is False
    assert ch.source_ref.reference == "page:4"


def test_local_road_context_separation_and_ambiguity() -> None:
    ctx_mcw, amb_mcw, _ = classify_local_road_context("Main Carriageway LHS/RHS")
    assert ctx_mcw == RoadContext.MAIN_CARRIAGEWAY
    assert amb_mcw is False

    ctx_sr, amb_sr, _ = classify_local_road_context("Service Road on LHS")
    assert ctx_sr == RoadContext.SERVICE_ROAD
    assert amb_sr is False

    ctx_cr, amb_cr, _ = classify_local_road_context("Elevated Corridor on NH-56")
    assert ctx_cr == RoadContext.CROSS_ROAD
    assert amb_cr is False

    ctx_mix, amb_mix, reason = classify_local_road_context("Service Road near NH-56 cross road")
    assert ctx_mix == RoadContext.AMBIGUOUS
    assert amb_mix is True
    assert reason is not None


def test_structure_type_and_span_normalization() -> None:
    assert normalize_structure_type("LVUP") == "LVUP"
    assert normalize_structure_type("Major Bridge") == "MJB"
    assert normalize_structure_type("Box Culvert") == "BOX_CULVERT"
    assert normalize_structure_type("HPC") == "PIPE_CULVERT"
    assert parse_span_dimensions("3 X 7.0 m") == (3, 7.0, "3x7")
    assert parse_span_dimensions("1X1.2Øm") == (1, 1.2, "1x1.2")
