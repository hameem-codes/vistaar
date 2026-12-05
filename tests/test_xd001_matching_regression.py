"""Regression tests for XD001 cross-document structure matching."""

from pathlib import Path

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
        confidence=0.95,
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


def test_parse_compound_span_total_m_cases() -> None:
    from backend.validation.rules.cross_doc_rules import parse_compound_span_total_m

    assert parse_compound_span_total_m("4X35+8X30m") == (12, 380.0)
    assert parse_compound_span_total_m("4x30 + 4x35 + 4x30") == (12, 380.0)
    assert parse_compound_span_total_m("  2 X 25.5 metres ") == (2, 51.0)
    assert parse_compound_span_total_m("1x20") == (1, 20.0)

    for bad in ("", "   ", None, "0x30", "4x0", "-4x30", "4x-30", "4x30+", "invalid", "4x30 + abc"):
        assert parse_compound_span_total_m(bad) is None


def test_xd001_reconciles_equivalent_compound_spans_and_flags_mismatches(tmp_path: Path) -> None:
    from backend.matching.models import MatchingReport
    from backend.validation.base import ValidationContext
    from backend.validation.engine import run_validation_engine

    # 1. Equivalent totals: 4X35+8X30m (380m) vs 4x30 + 4x35 + 4x30 (380m) -> 0 findings
    pp_eq = _struct("pp1", "FLYOVER", "148+990")
    pp_eq.span_count = 4
    pp_eq.span_length_m = 35.0
    pp_eq.dimensions_raw = "4X35+8X30m"
    sb_eq = _struct("sb1", "FLYOVER", "148+990")
    sb_eq.span_count = 4
    sb_eq.span_length_m = 30.0
    sb_eq.dimensions_raw = "4x30 + 4x35 + 4x30"

    from datetime import datetime, timezone
    from backend.matching.models import EntityMatch
    match_eq = EntityMatch(
        match_id="m_eq",
        entity_kind="structure",
        classification=MatchClassification.EXACT_MATCH,
        left_entity_id="pp1",
        right_entity_id="sb1",
        left_summary="FLYOVER 148+990",
        right_summary="FLYOVER 148+990",
    )
    ctx_eq = ValidationContext(
        pp_structures=[pp_eq],
        schedule_b_structures=[sb_eq],
        matching_report=MatchingReport(
            matched_at_utc=datetime.now(timezone.utc),
            total_matches_evaluated=1,
            matches=[match_eq],
        ),
    )
    rep_eq = run_validation_engine(tmp_path, context=ctx_eq, enabled_rule_ids=["XD001"], persist=False)
    assert rep_eq.total_findings == 0

    # 2. Different totals: 4X35+8X30m (380m) vs 4x30 + 4x35 + 2x30 (320m) -> 1 finding with raw expressions
    sb_diff = _struct("sb2", "FLYOVER", "148+990")
    sb_diff.span_count = 4
    sb_diff.span_length_m = 30.0
    sb_diff.dimensions_raw = "4x30 + 4x35 + 2x30"
    match_diff = EntityMatch(
        match_id="m_diff",
        entity_kind="structure",
        classification=MatchClassification.EXACT_MATCH,
        left_entity_id="pp1",
        right_entity_id="sb2",
        left_summary="FLYOVER 148+990",
        right_summary="FLYOVER 148+990",
    )
    ctx_diff = ValidationContext(
        pp_structures=[pp_eq],
        schedule_b_structures=[sb_diff],
        matching_report=MatchingReport(
            matched_at_utc=datetime.now(timezone.utc),
            total_matches_evaluated=1,
            matches=[match_diff],
        ),
    )
    rep_diff = run_validation_engine(tmp_path, context=ctx_diff, enabled_rule_ids=["XD001"], persist=False)
    assert rep_diff.total_findings == 1
    f = rep_diff.findings[0]
    assert f.rule_id == "XD001"
    assert f.extracted_value == "4X35+8X30m"
    assert f.comparison_value == "4x30 + 4x35 + 2x30"
    assert f.verification_status.value == "confirmed"


def test_matcher_compound_span_integration_and_ambiguity_preservation() -> None:
    # 1. Equivalent compound spans with different first-group dimensions -> EXACT_MATCH
    pp = _struct("pp1", "FLYOVER", "148+990")
    pp.span_count = 4
    pp.span_length_m = 35.0
    pp.dimensions_raw = "4X35+8X30m"

    sb_eq = _struct("sb1", "FLYOVER", "148+990")
    sb_eq.span_count = 4
    sb_eq.span_length_m = 30.0
    sb_eq.dimensions_raw = "4x30 + 4x35 + 4x30"

    matches_eq, _ = match_structures_deterministic([pp], [sb_eq])
    assert matches_eq[0].classification == MatchClassification.EXACT_MATCH

    # 2. Different total lengths -> AMBIGUOUS_MATCH
    sb_diff = _struct("sb2", "FLYOVER", "148+990")
    sb_diff.span_count = 4
    sb_diff.span_length_m = 30.0
    sb_diff.dimensions_raw = "4x30 + 4x35 + 2x30"

    matches_diff, _ = match_structures_deterministic([pp], [sb_diff])
    assert matches_diff[0].classification == MatchClassification.AMBIGUOUS_MATCH

    # 3. Malformed expression -> conservative fallback (single-span mismatch -> AMBIGUOUS_MATCH)
    sb_mal = _struct("sb3", "FLYOVER", "148+990")
    sb_mal.span_count = 4
    sb_mal.span_length_m = 30.0
    sb_mal.dimensions_raw = "invalid_span"

    matches_mal, _ = match_structures_deterministic([pp], [sb_mal])
    assert matches_mal[0].classification == MatchClassification.AMBIGUOUS_MATCH

    # 4. Conflicting structure identity despite equal total length -> UNMATCHED
    sb_vup = _struct("sb4", "VUP", "148+990")
    sb_vup.dimensions_raw = "4x30 + 4x35 + 4x30"

    matches_type, _ = match_structures_deterministic([pp], [sb_vup])
    assert matches_type[0].classification == MatchClassification.UNMATCHED
