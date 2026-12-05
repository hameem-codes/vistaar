"""Regression tests for 50m matching tolerance, numeric match confidence, and entity-centric models."""

from datetime import datetime, timezone

from backend.inventory.models import DocumentFormat
from backend.matching.matcher import match_structures_deterministic
from backend.matching.models import CanonicalEntity, EntityMatch, MatchClassification, MatchingReport
from backend.normalization import (
    ChainageSystem,
    DocumentReference,
    RoadContext,
    StructureEntity,
    StructureLifecycle,
    build_chainage_reference,
)
from backend.provenance.models import SourceLocator


def _struct(sid: str, stype: str, ch_m: int, dims: str) -> StructureEntity:
    ref = DocumentReference(
        document_id="doc_1",
        file_name="Plan.pdf",
        relative_path="Plan.pdf",
        file_format=DocumentFormat.PDF,
        reference=f"page:1:{sid}",
        source_locator=SourceLocator(page=1),
    )
    return StructureEntity(
        structure_id=sid,
        raw_type=stype,
        normalized_type=stype,
        chainage=build_chainage_reference(
            f"{ch_m // 1000}+{ch_m % 1000:03d}",
            ref,
            chainage_system=ChainageSystem.DESIGN,
            road_context=RoadContext.MAIN_CARRIAGEWAY,
        ),
        lifecycle=StructureLifecycle.PROPOSED,
        dimensions_raw=dims,
        span_count=1,
        span_length_m=30.0,
        source_refs=[ref],
    )


def test_50m_default_tolerance_boundaries() -> None:
    for delta, expected_cls in [
        (25, MatchClassification.PROBABLE_MATCH),
        (49, MatchClassification.PROBABLE_MATCH),
        (50, MatchClassification.PROBABLE_MATCH),
        (51, MatchClassification.CONFLICT),
    ]:
        left = [_struct("L1", "VUP", 10000, "1x30m")]
        right = [_struct("R1", "VUP", 10000 + delta, "1x30m")]
        matches, _ = match_structures_deterministic(left, right)
        assert len(matches) == 1
        assert matches[0].classification == expected_cls
        if expected_cls == MatchClassification.PROBABLE_MATCH:
            assert matches[0].effective_tolerance_m == 50
            assert matches[0].match_score is not None
            assert 0.0 <= matches[0].match_score <= 1.0
            assert "effective_tolerance_m" in matches[0].confidence_factors
            assert "name_similarity" in matches[0].confidence_factors
        elif expected_cls == MatchClassification.CONFLICT:
            assert matches[0].normalized_chainage_diff_m == 51
            assert matches[0].effective_tolerance_m == 50


def test_unmatched_when_dimensions_differ_beyond_50m() -> None:
    left = [_struct("L1", "VUP", 10000, "1x30m")]
    right = [_struct("R1", "VUP", 10080, "2x25m")]
    matches, _ = match_structures_deterministic(left, right)
    assert len(matches) == 1
    assert matches[0].classification == MatchClassification.UNMATCHED


def test_build_canonical_entities_from_matches() -> None:
    from backend.matching.matcher import build_canonical_entities

    left = [_struct("L1", "VUP", 10000, "1x30m")]
    right = [_struct("R1", "VUP", 10025, "1x30m")]
    matches, _ = match_structures_deterministic(left, right)
    entities = build_canonical_entities(matches)
    assert len(entities) == 1
    assert entities[0].entity_id == "ent_L1"
    assert entities[0].conflict_status == "resolved"
    assert len(entities[0].source_references) == 2


def test_structure_name_similarity_normalization_and_distinct_names() -> None:
    l_same = _struct("L1", "MJB", 12450, "2x30m")
    l_same.structure_name = "Bridge-42"
    r_same = _struct("R1", "MJB", 12450, "2x30m")
    r_same.structure_name = "  Bridge  42 "
    m_same, _ = match_structures_deterministic([l_same], [r_same])
    assert m_same[0].confidence_factors["name_similarity"] == 0.15

    l_diff = _struct("L2", "MJB", 12450, "2x30m")
    l_diff.structure_name = "Alpha Underpass"
    r_diff = _struct("R2", "MJB", 12450, "2x30m")
    r_diff.structure_name = "Zeta Overpass"
    m_diff, _ = match_structures_deterministic([l_diff], [r_diff])
    assert float(m_diff[0].confidence_factors["name_similarity"]) < 0.10


def test_bridge_42_30m_chainage_conflict_not_silently_merged() -> None:
    from backend.matching.matcher import build_canonical_entities

    left = _struct("L_B42", "MJB", 12450, "2x30m")
    left.structure_name = "Bridge 42"
    right = _struct("R_B42", "MJB", 12480, "2x30m")
    right.structure_name = "Bridge 42"

    matches, _ = match_structures_deterministic([left], [right])
    assert len(matches) == 1
    assert matches[0].classification == MatchClassification.CONFLICT
    assert matches[0].normalized_chainage_diff_m == 30
    assert len(matches[0].left_sources) == 1
    assert len(matches[0].right_sources) == 1

    entities = build_canonical_entities(matches)
    assert len(entities) == 1
    assert entities[0].conflict_status == "conflict"
    assert len(entities[0].source_references) == 2


def test_extract_structure_name_helper_from_payload() -> None:
    from backend.normalization.normalizer import _extract_structure_name

    assert _extract_structure_name({"structure_name": "  Bridge 42  "}) == "Bridge 42"
    assert _extract_structure_name({"name": "VUP-12"}) == "VUP-12"
    assert _extract_structure_name({"raw_type": "VUP"}) is None
    assert _extract_structure_name(None) is None


def test_canonical_entity_and_conflict_enum_backward_compatible() -> None:
    ent = CanonicalEntity(
        entity_id="ent_1",
        entity_type="VUP",
        canonical_chainage_m=10000,
        match_confidence=0.92,
        match_rationale=["Exact type and chainage match"],
        conflict_status="resolved",
    )
    rep = MatchingReport(
        matched_at_utc=datetime.now(timezone.utc),
        total_matches_evaluated=0,
        entities=[ent],
    )
    assert rep.entities[0].entity_id == "ent_1"
    assert MatchClassification.CONFLICT.value == "conflict"
