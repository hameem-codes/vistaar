"""Regression tests for XD001 cross-document structure matching."""

from backend.inventory.models import DocumentFormat
from backend.matching import MatchClassification, match_structures_deterministic
from backend.normalization import (
    ChainageReference,
    ChainageSystem,
    DocumentReference,
    RoadContext,
    StructureEntity,
    StructureLifecycle,
    build_chainage_reference,
)
from backend.provenance.models import SourceLocator


def _ref(fname: str) -> DocumentReference:
    return DocumentReference(
        document_id=fname,
        file_name=fname,
        relative_path=fname,
        file_format=DocumentFormat.PDF,
        reference="page:1",
        source_locator=SourceLocator(page=1),
    )


def _struct(
    sid: str,
    stype: str,
    ch: str,
    *,
    dim: str = "1X15m",
    ctx: RoadContext = RoadContext.MAIN_CARRIAGEWAY,
) -> StructureEntity:
    r = _ref("doc.pdf")
    return StructureEntity(
        structure_id=sid,
        normalized_type=stype,
        raw_type=stype,
        chainage=build_chainage_reference(
            ch, r, chainage_system=ChainageSystem.DESIGN, road_context=ctx
        ),
        dimensions_raw=dim,
        span_count=1,
        span_length_m=15.0,
        lifecycle=StructureLifecycle.PROPOSED,
        source_refs=[r],
    )


def test_xd001_exact_match_and_type_mismatch() -> None:
    left = [_struct("l1", "FLYOVER", "148+990")]
    right = [_struct("r1", "FLYOVER", "148+990"), _struct("r2", "VUP", "148+990")]
    matches, _ = match_structures_deterministic(left, right)
    assert len(matches) == 1
    assert matches[0].classification == MatchClassification.EXACT_MATCH
    assert matches[0].right_entity_id == "r1"


def test_xd001_multiple_candidates_remain_ambiguous() -> None:
    left = [_struct("l1", "FLYOVER", "148+990")]
    right = [
        _struct("r1", "FLYOVER", "148+995", dim="1X20m"),
        _struct("r2", "FLYOVER", "149+000", dim="1X25m"),
    ]
    matches, _ = match_structures_deterministic(left, right)
    assert matches[0].classification == MatchClassification.AMBIGUOUS_MATCH


def test_xd001_missing_chainage_and_road_context_isolation() -> None:
    r = _ref("doc.pdf")
    missing_ch = StructureEntity(
        structure_id="l_missing",
        normalized_type="FLYOVER",
        raw_type="FLYOVER",
        chainage=build_chainage_reference(
            "", r, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY
        ),
        lifecycle=StructureLifecycle.PROPOSED,
        source_refs=[r],
    )
    diff_ctx = _struct("l_svc", "FLYOVER", "148+990", ctx=RoadContext.SERVICE_ROAD)
    right = [_struct("r1", "FLYOVER", "148+990", ctx=RoadContext.MAIN_CARRIAGEWAY)]
    matches, _ = match_structures_deterministic([missing_ch, diff_ctx], right)
    assert matches[0].classification == MatchClassification.AMBIGUOUS_MATCH
    assert matches[1].classification == MatchClassification.UNMATCHED
