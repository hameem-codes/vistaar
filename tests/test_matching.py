"""Tests for deterministic entity matching, duplicate reconciliation, and ambiguities."""

from backend.inventory.models import DocumentFormat
from backend.matching import (
    MatchClassification,
    match_structures_deterministic,
    match_tcs_segments,
)
from backend.normalization import (
    ChainageSystem,
    DocumentReference,
    RoadContext,
    StructureEntity,
    StructureLifecycle,
    TcsSegment,
    build_chainage_reference,
)
from backend.provenance.models import SourceLocator


def _ref(fname: str, page: int) -> DocumentReference:
    return DocumentReference(
        document_id=fname,
        file_name=fname,
        relative_path=fname,
        file_format=DocumentFormat.PDF,
        reference=f"page:{page}",
        source_locator=SourceLocator(page=page),
    )


def _struct(
    sid: str,
    stype: str,
    ch: str,
    dims: str | None,
    span_cnt: int | None,
    span_len: float | None,
    *,
    system: ChainageSystem = ChainageSystem.DESIGN,
    context: RoadContext = RoadContext.MAIN_CARRIAGEWAY,
    fname: str = "PlanProfile.pdf",
) -> StructureEntity:
    return StructureEntity(
        structure_id=sid,
        normalized_type=stype,
        raw_type=stype,
        chainage=build_chainage_reference(
            ch,
            _ref(fname, 1),
            chainage_system=system,
            road_context=context,
        ),
        dimensions_raw=dims,
        span_count=span_cnt,
        span_length_m=span_len,
        lifecycle=StructureLifecycle.PROPOSED,
        source_refs=[_ref(fname, 1)],
    )


def test_tcs_duplicate_reconciliation_preserves_both_sources() -> None:
    r1 = _ref("TCS Schedule NH-753B (02-09-2026).pdf", 1)
    r2 = _ref("Schedule B (NH-753B).pdf", 14)
    seg = TcsSegment(
        segment_id="tcs_1",
        sr_no=1,
        start_chainage=build_chainage_reference("116+670", r1, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
        end_chainage=build_chainage_reference("117+240", r1, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
        length_m=570,
        tcs_reference="TCS-1",
        canonical_key="116670|117240|570|TCS-1",
        is_duplicate_representation=True,
        source_refs=[r1, r2],
    )
    matches, summary = match_tcs_segments([seg])
    assert summary["all_segments_reconciled"] is True
    assert len(matches) == 1
    assert matches[0].classification == MatchClassification.EXACT_MATCH
    assert len(matches[0].left_sources) == 1
    assert len(matches[0].right_sources) == 1


def test_structure_matching_exact_probable_ambiguous_and_unmatched() -> None:
    left = [
        _struct("L1", "LVUP", "124+400", "1X12m", 1, 12.0),
        _struct("L2", "MNB", "126+133", "3X7m", 3, 7.0),
        _struct("L3", "BOX_CULVERT", "130+000", "1X2m", 1, 2.0),
        _struct("L4", "BOX_CULVERT", "140+000", "1X3m", 1, 3.0, context=RoadContext.SERVICE_ROAD),
        _struct("L5", "HPC", "150+000", "1X1.2m", 1, 1.2, system=ChainageSystem.EXISTING),
    ]
    right = [
        _struct("R1", "LVUP", "124+400", "1X12m", 1, 12.0, fname="ScheduleB.pdf"),
        _struct("R2", "MNB", "126+145", "3X7m", 3, 7.0, fname="ScheduleB.pdf"),
        _struct("R3a", "BOX_CULVERT", "130+005", "1X2m", 1, 2.0, fname="ScheduleB.pdf"),
        _struct("R3b", "BOX_CULVERT", "130+015", "1X2m", 1, 2.0, fname="ScheduleB.pdf"),
        _struct("R4", "BOX_CULVERT", "140+000", "1X3m", 1, 3.0, context=RoadContext.MAIN_CARRIAGEWAY, fname="ScheduleB.pdf"),
        _struct("R5", "HPC", "150+000", "1X1.2m", 1, 1.2, system=ChainageSystem.DESIGN, fname="ScheduleB.pdf"),
    ]

    matches, _ = match_structures_deterministic(left, right, chainage_tolerance_m=25)
    by_id = {m.left_entity_id: m for m in matches}

    assert by_id["L1"].classification == MatchClassification.EXACT_MATCH
    assert by_id["L2"].classification == MatchClassification.PROBABLE_MATCH
    assert by_id["L2"].normalized_chainage_diff_m == 12
    assert by_id["L3"].classification == MatchClassification.AMBIGUOUS_MATCH
    # L4 has SERVICE_ROAD vs R4 MAIN_CARRIAGEWAY -> must NOT merge
    assert by_id["L4"].classification == MatchClassification.UNMATCHED
    # L5 has EXISTING vs R5 DESIGN -> must NOT merge
    assert by_id["L5"].classification == MatchClassification.UNMATCHED
