"""Seeded ground-truth error tests and deterministic benchmark modeled on NH-753B."""

from datetime import datetime, timezone
from pathlib import Path

from backend.inventory.models import DocumentFormat
from backend.matching import MatchClassification, match_structures_deterministic
from backend.normalization import (
    ChainageSystem,
    DocumentReference,
    RoadContext,
    StructureEntity,
    StructureLifecycle,
    TcsSegment,
    build_chainage_reference,
)
from backend.normalization.models import BoqItem, NormalizationSummary, ProjectAlignment
from backend.provenance.models import SourceLocator
from backend.validation import ValidationContext, run_validation_engine


def _ref(fname: str, ref: str) -> DocumentReference:
    return DocumentReference(
        document_id=fname,
        file_name=fname,
        relative_path=fname,
        file_format=DocumentFormat.XLSX if fname.endswith(".xlsx") else DocumentFormat.PDF,
        reference=ref,
        source_locator=SourceLocator(page=1 if fname.endswith(".pdf") else None, sheet="Abs" if fname.endswith(".xlsx") else None),
    )


def _tcs(sid: str, start: str, end: str, length: int) -> TcsSegment:
    r = _ref("TCS_Schedule_Seed.pdf", f"page:1:{sid}")
    return TcsSegment(
        segment_id=sid,
        sr_no=1,
        start_chainage=build_chainage_reference(start, r, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
        end_chainage=build_chainage_reference(end, r, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
        length_m=length,
        tcs_reference="TCS-1",
        canonical_key=f"{start}|{end}|{length}",
        is_duplicate_representation=True,
        source_refs=[r],
    )


def _struct(
    sid: str,
    stype: str,
    ch: str,
    dims: str,
    cnt: int,
    slen: float,
    *,
    system: ChainageSystem = ChainageSystem.DESIGN,
    fname: str = "PlanProfile_Seed.pdf",
) -> StructureEntity:
    r = _ref(fname, f"page:1:{sid}")
    return StructureEntity(
        structure_id=sid,
        normalized_type=stype,
        raw_type=stype,
        chainage=build_chainage_reference(ch, r, chainage_system=system, road_context=RoadContext.MAIN_CARRIAGEWAY),
        dimensions_raw=dims,
        span_count=cnt,
        span_length_m=slen,
        lifecycle=StructureLifecycle.PROPOSED if system == ChainageSystem.DESIGN else StructureLifecycle.EXISTING,
        source_refs=[r],
    )


def test_seeded_nh753b_benchmark_precision_and_recall(tmp_path: Path) -> None:
    """Verify controlled seeded defects are detected (100% recall) with 0 false positives on valid items."""
    # Seeded TCS segments modeled on NH-753B (116+670 to 118+500):
    # - 100m gap between 117+240 and 117+340 (expected CH001)
    # - 40m overlap between 117+800 and 117+760 (expected CH002)
    tcs_segments = [
        _tcs("t1", "116+670", "117+240", 570),
        _tcs("t2", "117+340", "117+800", 460),
        _tcs("t3", "117+760", "118+500", 740),
    ]

    # Seeded structures:
    # - LVUP @ 124+400 (1x12m) exact match (valid)
    # - VUP @ 130+250 (1x15m vs 1x20m in Schedule B -> XD001 mismatch + IRC001 < 20m)
    # - BOX_CULVERT @ 173+200 outside design limits [116+670, 172+900] -> CH003
    # - MNB @ 174+500 EXISTING inside existing limits [118+745, 175+100] -> valid (must NOT trigger CH003)
    pp_structs = [
        _struct("pp_ok", "LVUP", "124+400", "1X12m", 1, 12.0),
        _struct("pp_bad_vup", "VUP", "130+250", "1X15m", 1, 15.0),
        _struct("pp_out", "BOX_CULVERT", "173+200", "1X2m", 1, 2.0),
    ]
    sb_structs = [
        _struct("sb_ok", "LVUP", "124+400", "1X12m", 1, 12.0, fname="ScheduleB_Seed.pdf"),
        _struct("sb_vup", "VUP", "130+250", "1X20m", 1, 20.0, fname="ScheduleB_Seed.pdf"),
    ]
    sa_structs = [
        _struct("sa_in_existing", "MNB", "174+500", "2X10m", 2, 10.0, system=ChainageSystem.EXISTING, fname="ScheduleA_Seed.pdf"),
    ]

    matches, _ = match_structures_deterministic(pp_structs, sb_structs, chainage_tolerance_m=25)
    by_id = {m.left_entity_id: m for m in matches}
    assert by_id["pp_ok"].classification == MatchClassification.EXACT_MATCH
    assert by_id["pp_bad_vup"].classification == MatchClassification.AMBIGUOUS_MATCH  # dim conflict
    assert by_id["pp_out"].classification == MatchClassification.UNMATCHED

    # Seeded BOQ items:
    # - 1 valid item
    # - 1 arithmetic error (100 * 250 = 25000 != 30000 -> BQ001)
    # - 1 duplicate pair in same sheet (Concrete M40 -> BQ002)
    r_boq = _ref("Cost_Seed.xlsx", "sheet:Abs:row:2")
    boq_items = [
        BoqItem(boq_id="b_ok", item_description="GSB Layer", quantity=10.0, unit="cum", rate=1200.0, amount=12000.0, section_name="Abs", source_refs=[r_boq]),
        BoqItem(boq_id="b_err", item_description="DBM Layer", quantity=100.0, unit="cum", rate=250.0, amount=30000.0, section_name="Abs", source_refs=[r_boq]),
        BoqItem(boq_id="b_dup1", item_description="Concrete M40", quantity=5.0, unit="cum", rate=5000.0, amount=25000.0, section_name="Abs", source_refs=[r_boq]),
        BoqItem(boq_id="b_dup2", item_description="Concrete M40", quantity=5.0, unit="cum", rate=5000.0, amount=25000.0, section_name="Abs", source_refs=[r_boq]),
    ]

    norm_summary = NormalizationSummary(
        normalized_at_utc=datetime.now(timezone.utc),
        project_alignment=ProjectAlignment(
            project_name="Seeded NH-753B",
            highway_number="NH-753B",
            design_start_chainage_m=116670,
            design_end_chainage_m=172900,
            design_length_m=56230,
            existing_start_chainage_m=118745,
            existing_end_chainage_m=175100,
            existing_length_m=56355,
        ),
        tcs_segments_raw_count=3,
        tcs_segments_unique_count=3,
        structures_raw_count=6,
        structures_unique_count=6,
        boq_items_count=4,
        ambiguous_context_count=0,
        unparseable_chainage_count=0,
    )

    from backend.matching.models import MatchingReport
    ctx = ValidationContext(
        normalization_summary=norm_summary,
        tcs_segments=tcs_segments,
        pp_structures=pp_structs,
        schedule_a_structures=sa_structs,
        schedule_b_structures=sb_structs,
        boq_items=boq_items,
        matching_report=MatchingReport(
            matched_at_utc=datetime.now(timezone.utc),
            total_matches_evaluated=len(matches),
            matches=matches,
        ),
    )

    report = run_validation_engine(
        tmp_path,
        context=ctx,
        enabled_rule_ids=["CH001", "CH002", "CH003", "XD001", "BQ001", "BQ002", "IRC001"],
        persist=False,
    )

    by_rule = {rs.rule_id: rs.findings_count for rs in report.rule_summaries}
    assert by_rule == {
        "CH001": 1,
        "CH002": 1,
        "CH003": 1,
        "XD001": 1,
        "BQ001": 1,
        "BQ002": 1,
        "IRC001": 1,
    }
    assert report.evidence_coverage_pct == 100.0


def test_demo_finding_evidence_retrieval_and_missing_404() -> None:
    """Verify evidence retrieval for existing demo finding and 404 for missing finding."""
    from fastapi.testclient import TestClient
    from backend.config import Settings
    from backend.main import create_app

    app = create_app(Settings(demo_mode=True))
    with TestClient(app) as client:
        findings_resp = client.get("/api/v1/workbench/findings")
        assert findings_resp.status_code == 200
        items = findings_resp.json().get("items", [])
        assert len(items) > 0
        finding_id = items[0]["finding"]["finding_id"]

        ev_resp = client.get(f"/api/v1/workbench/findings/{finding_id}/evidence")
        assert ev_resp.status_code == 200
        ev_data = ev_resp.json()
        assert ev_data["finding_id"] == finding_id

        missing_resp = client.get("/api/v1/workbench/findings/NON_EXISTENT_FINDING_999/evidence")
        assert missing_resp.status_code == 404
