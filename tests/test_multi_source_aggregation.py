"""Tests for multi-source canonical entity aggregation (Task 10b)."""

from backend.inventory.models import DocumentFormat
from backend.matching.matcher import aggregate_canonical_entities
from backend.normalization import (
    ChainageSystem,
    DocumentReference,
    RoadContext,
    StructureEntity,
    StructureLifecycle,
    build_chainage_reference,
)
from backend.provenance.models import SourceLocator


def _st(
    sid: str,
    stype: str,
    ch_m: int,
    dims: str,
    *,
    name: str | None = None,
    fname: str = "Plan.pdf",
    span_cnt: int | None = 2,
    span_len: float | None = 30.0,
) -> StructureEntity:
    ref = DocumentReference(
        document_id=f"doc_{fname}",
        file_name=fname,
        relative_path=fname,
        file_format=DocumentFormat.PDF,
        reference=f"page:1:{sid}",
        source_locator=SourceLocator(page=1),
    )
    return StructureEntity(
        structure_id=sid,
        normalized_type=stype,
        raw_type=stype,
        structure_name=name,
        chainage=build_chainage_reference(
            f"{ch_m // 1000}+{ch_m % 1000:03d}",
            ref,
            chainage_system=ChainageSystem.DESIGN,
            road_context=RoadContext.MAIN_CARRIAGEWAY,
        ),
        lifecycle=StructureLifecycle.PROPOSED,
        dimensions_raw=dims,
        span_count=span_cnt,
        span_length_m=span_len,
        source_refs=[ref],
    )


def test_three_source_aggregation_and_deterministic_ids() -> None:
    pp = [_st("pp_1", "MJB", 12450, "2x30m", name="Bridge 42", fname="Plan.pdf")]
    sb = [_st("sb_1", "MJB", 12450, "2x30m", name="Bridge 42", fname="ScheduleB.pdf")]
    sa = [_st("sa_1", "MJB", 12450, "2x30m", name="Bridge 42", fname="ScheduleA.pdf")]

    e1 = aggregate_canonical_entities(pp, sb, sa)
    e2 = aggregate_canonical_entities(pp, sb, sa)
    assert len(e1) == 1
    assert e1[0].entity_id == "ent_plan_and_profile_pp_1"
    assert e1[0].entity_id == e2[0].entity_id
    assert len(e1[0].claims) == 3
    assert {c.source_category for c in e1[0].claims} == {"plan_and_profile", "schedule_b", "schedule_a"}
    assert e1[0].overall_status == "resolved"


def test_nearby_distinct_names_not_merged_and_unmatched_preserved() -> None:
    pp = [
        _st("pp_1", "MJB", 12450, "2x30m", name="Bridge 42"),
        _st("pp_2", "MJB", 12470, "2x30m", name="Bridge 43"),
    ]
    sb = [_st("sb_1", "MJB", 12460, "2x30m", name="Bridge 42")]
    entities = aggregate_canonical_entities(pp, sb, [])
    assert len(entities) == 2
    assert len(entities[0].claims) == 2
    assert len(entities[1].claims) == 1


def test_chainage_and_dimension_discrepancies_create_unresolved_conflicts() -> None:
    pp = [_st("pp_1", "MJB", 12450, "2x30m", name="Bridge 42", span_cnt=2, span_len=30.0)]
    sb = [_st("sb_1", "MJB", 12480, "3x25m", name="Bridge 42", span_cnt=3, span_len=25.0)]
    entities = aggregate_canonical_entities(pp, sb, [])
    assert len(entities) == 1
    assert entities[0].overall_status == "conflict"
    fields = {c.field for c in entities[0].conflicts}
    assert fields == {"chainage", "dimensions"}


def test_ambiguous_multiple_clusters_not_arbitrarily_merged() -> None:
    pp = [
        _st("pp_1", "BOX", 10000, "1x2m", name="Box Culvert A"),
        _st("pp_2", "BOX", 10020, "1x2m", name="Box Culvert B"),
    ]
    sb = [_st("sb_1", "BOX", 10010, "1x2m")]
    entities = aggregate_canonical_entities(pp, sb, [])
    ambig = [e for e in entities if e.overall_status == "ambiguous"]
    assert len(ambig) == 1
    assert len(ambig[0].alternative_candidates) == 2


def test_identical_structure_ids_across_sources_do_not_collide() -> None:
    pp = [_st("dup_1", "MJB", 10000, "2x30m", name="Bridge 10", fname="Plan.pdf")]
    sa = [_st("dup_1", "VUP", 20000, "1x20m", name="VUP 20", fname="ScheduleA.pdf")]
    entities = aggregate_canonical_entities(pp, [], sa)
    ids = [e.entity_id for e in entities]
    assert len(ids) == 2
    assert len(set(ids)) == 2
    assert ids == ["ent_plan_and_profile_dup_1", "ent_schedule_a_dup_1"]


def test_production_normalization_route_passes_sch_a_structs(tmp_path, monkeypatch) -> None:
    from fastapi.testclient import TestClient
    from backend.config import Settings
    from backend.main import create_app
    from backend.normalization.models import NormalizationSummary, ProjectAlignment

    captured = {}

    def _fake_norm(_dir):
        return {
            "summary": NormalizationSummary(
                normalized_at_utc="2026-12-05T00:00:00Z",
                project_alignment=ProjectAlignment(project_name="Test", highway_number="NH-753B"),
                tcs_segments_raw_count=0,
                tcs_segments_unique_count=0,
                structures_raw_count=1,
                structures_unique_count=1,
                boq_items_count=0,
                unparseable_chainage_count=0,
                ambiguous_context_count=0,
            ),
            "tcs_unique": [],
            "pp_unique": [],
            "sch_a_structs": [_st("sa_only", "VUP", 15000, "1x20m", fname="ScheduleA.pdf")],
            "sch_b_structs": [],
        }

    def _fake_match(_dir, *, tcs_unique, pp_unique, sch_b_structs, sch_a_structs=None):
        captured["sch_a_len"] = len(sch_a_structs or [])
        from backend.matching.models import MatchingReport
        return MatchingReport(matched_at_utc="2026-12-05T00:00:00Z", total_matches_evaluated=0)

    monkeypatch.setattr("backend.api.routes.normalization.run_normalization", _fake_norm)
    monkeypatch.setattr("backend.api.routes.normalization.run_matching", _fake_match)

    app = create_app(Settings(processed_data_dir=tmp_path))
    with TestClient(app) as client:
        resp = client.post("/api/v1/normalization/run")
    assert resp.status_code == 200
    assert captured["sch_a_len"] == 1


def test_same_source_culvert_pairs_never_merge_intra_source() -> None:
    sa_pairs = [
        _st("r7", "CULVERT", 124280, "1x0.9", fname="ScheduleA.pdf"),
        _st("r8", "CULVERT", 124330, "1x1.2", fname="ScheduleA.pdf"),
        _st("r29", "CULVERT", 136440, "1x0.9", fname="ScheduleA.pdf"),
        _st("r30", "CULVERT", 136470, "1x0.9", fname="ScheduleA.pdf"),
        _st("r35", "CULVERT", 138300, "1x0.9", fname="ScheduleA.pdf"),
        _st("r36", "CULVERT", 138350, "1x0.9", fname="ScheduleA.pdf"),
        _st("r17", "CULVERT", 148900, "3x1.2", fname="ScheduleA.pdf"),
        _st("r18", "CULVERT", 148930, "1x0.9", fname="ScheduleA.pdf"),
    ]
    entities = aggregate_canonical_entities([], [], sa_pairs)
    assert len(entities) == 8
    for ent in entities:
        cats = [c.source_category for c in ent.claims]
        assert len(cats) == len(set(cats)) == 1
