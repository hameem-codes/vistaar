"""Comprehensive unit and API tests for Phase 4 deterministic validation rules."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.extraction.models import DocumentExtractionSummary, ExtractionStatus
from backend.inventory.models import DocumentCategory, DocumentFormat
from backend.main import create_app
from backend.matching.models import EntityMatch, MatchClassification, MatchingReport
from backend.normalization.models import (
    BoqItem,
    ChainageSystem,
    DocumentReference,
    NormalizationSummary,
    ProjectAlignment,
    RoadContext,
    StructureEntity,
    StructureLifecycle,
    TcsSegment,
)
from backend.normalization import build_chainage_reference
from backend.provenance.models import SourceLocator
from backend.validation import (
    OfficerDecision,
    ValidationContext,
    VerificationStatus,
    run_validation_engine,
)


def _ref(fname: str = "ScheduleB.pdf", page: int = 1, sheet: str | None = None) -> DocumentReference:
    return DocumentReference(
        document_id=fname,
        file_name=fname,
        relative_path=fname,
        confidence=0.95,
        file_format=DocumentFormat.XLSX if sheet else DocumentFormat.PDF,
        reference=f"sheet:{sheet}" if sheet else f"page:{page}",
        source_locator=SourceLocator(page=None if sheet else page, sheet=sheet),
    )


def _seg(sid: str, start: str, end: str, length: int, dup: bool = True) -> TcsSegment:
    r = _ref("TCS.pdf", 1)
    return TcsSegment(
        segment_id=sid,
        sr_no=1,
        start_chainage=build_chainage_reference(start, r, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
        end_chainage=build_chainage_reference(end, r, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
        length_m=length,
        tcs_reference="TCS-1",
        canonical_key=f"{start}|{end}|{length}",
        is_duplicate_representation=dup,
        source_refs=[r],
    )


def _struct(
    sid: str,
    stype: str,
    ch: str,
    dims: str | None,
    cnt: int | None,
    slen: float | None,
    *,
    system: ChainageSystem = ChainageSystem.DESIGN,
    ambig: bool = False,
) -> StructureEntity:
    r = _ref("PlanProfile.pdf", 2)
    ch_ref = build_chainage_reference(ch, r, chainage_system=system, road_context=RoadContext.MAIN_CARRIAGEWAY, is_ambiguous=ambig)
    return StructureEntity(
        structure_id=sid,
        normalized_type=stype,
        raw_type=stype,
        chainage=ch_ref,
        dimensions_raw=dims,
        span_count=cnt,
        span_length_m=slen,
        lifecycle=StructureLifecycle.PROPOSED if system == ChainageSystem.DESIGN else StructureLifecycle.EXISTING,
        source_refs=[r],
    )


def _norm_summary(d_start: int = 116670, d_end: int = 172900) -> NormalizationSummary:
    return NormalizationSummary(
        normalized_at_utc=datetime.now(timezone.utc),
        project_alignment=ProjectAlignment(
            project_name="NH-753B",
            highway_number="NH-753B",
            design_start_chainage_m=d_start,
            design_end_chainage_m=d_end,
            design_length_m=d_end - d_start,
            existing_start_chainage_m=118745,
            existing_end_chainage_m=175100,
            existing_length_m=56355,
        ),
        tcs_segments_raw_count=2,
        tcs_segments_unique_count=2,
        structures_raw_count=1,
        structures_unique_count=1,
        boq_items_count=0,
        ambiguous_context_count=0,
        unparseable_chainage_count=0,
    )


def test_ch001_and_ch002_gap_overlap_and_boundary(tmp_path: Path) -> None:
    ctx_clean = ValidationContext(tcs_segments=[_seg("s1", "116+670", "117+000", 330), _seg("s2", "117+000", "117+500", 500)])
    rep_clean = run_validation_engine(tmp_path, context=ctx_clean, enabled_rule_ids=["CH001", "CH002"], persist=False)
    assert rep_clean.total_findings == 0

    ctx_bad = ValidationContext(tcs_segments=[
        _seg("s1", "116+670", "117+000", 330),
        _seg("s2", "117+100", "117+500", 400),  # 100m gap
        _seg("s3", "117+450", "117+800", 350),  # 50m overlap
    ])
    rep_bad = run_validation_engine(tmp_path, context=ctx_bad, enabled_rule_ids=["CH001", "CH002"], persist=False)
    assert rep_bad.confirmed_findings == 2
    assert {f.rule_id for f in rep_bad.findings} == {"CH001", "CH002"}


def test_ch001_and_ch002_one_metre_tolerance_and_edge_cases(tmp_path: Path) -> None:
    # Gap == 1m and Overlap == 1m must NOT be flagged; > 1m MUST be flagged as HIGH
    ctx_exact_1m = ValidationContext(tcs_segments=[
        _seg("s1", "116+000", "116+500", 500),
        _seg("s2", "116+501", "117+000", 499),  # 1m gap
        _seg("s3", "116+999", "117+500", 501),  # 1m overlap
    ])
    rep_1m = run_validation_engine(tmp_path, context=ctx_exact_1m, enabled_rule_ids=["CH001", "CH002"], persist=False)
    assert rep_1m.total_findings == 0

    ctx_over_1m = ValidationContext(tcs_segments=[
        _seg("s1", "116+000", "116+500", 500),
        _seg("s2", "116+502", "117+000", 498),  # 2m gap (> 1m)
        _seg("s3", "116+998", "117+500", 502),  # 2m overlap (> 1m)
    ])
    rep_over = run_validation_engine(tmp_path, context=ctx_over_1m, enabled_rule_ids=["CH001", "CH002"], persist=False)
    assert rep_over.total_findings == 2
    assert {f.rule_id for f in rep_over.findings} == {"CH001", "CH002"}
    assert all(f.severity.value == "Major" for f in rep_over.findings)
    assert all(f.verification_status.value == "confirmed" for f in rep_over.findings)

    # Missing inputs -> skipped
    rep_empty = run_validation_engine(tmp_path, context=ValidationContext(), enabled_rule_ids=["CH001", "CH002"], persist=False)
    assert all(r.status == "skipped" for r in rep_empty.rule_summaries)

    # Invalid/unparseable chainages -> skipped
    bad_seg = _seg("s_bad", "invalid", "also_invalid", 0)
    bad_seg.start_chainage.normalized_metres = None
    bad_seg.end_chainage.normalized_metres = None
    rep_invalid = run_validation_engine(tmp_path, context=ValidationContext(tcs_segments=[bad_seg]), enabled_rule_ids=["CH001", "CH002"], persist=False)
    assert all(r.status == "skipped" for r in rep_invalid.rule_summaries)

    # Confidence gate behavior: default threshold 0.80 preserves CONFIRMED
    ctx_low = ValidationContext(tcs_segments=[_seg("s1", "116+000", "116+500", 500), _seg("s2", "116+505", "117+000", 495)])
    rep_low = run_validation_engine(tmp_path, context=ctx_low, enabled_rule_ids=["CH001"], persist=False, verification_confidence_threshold=0.80)
    assert rep_low.total_findings == 1
    assert rep_low.findings[0].verification_status.value == "confirmed"


def test_ch003_respects_existing_vs_design_and_ambiguity(tmp_path: Path) -> None:
    ctx = ValidationContext(
        normalization_summary=_norm_summary(116670, 172900),
        pp_structures=[
            _struct("p_in", "LVUP", "116+670", "1X12m", 1, 12.0),  # boundary pass
            _struct("p_out", "LVUP", "173+000", "1X12m", 1, 12.0),  # outside design
            _struct("p_amb", "LVUP", "120+000", "1X12m", 1, 12.0, ambig=True),  # ambiguous -> unverified
        ],
        schedule_a_structures=[
            # 174+500 is > 172+900 (design) but INSIDE existing [118+745, 175+100] -> must PASS!
            _struct("a_in", "MNB", "174+500", "2X10m", 2, 10.0, system=ChainageSystem.EXISTING),
        ],
    )
    rep = run_validation_engine(tmp_path, context=ctx, enabled_rule_ids=["CH003"], persist=False)
    by_id = {f.finding_id: f for f in rep.findings}
    assert "CH003_p_out" in by_id and by_id["CH003_p_out"].verification_status == VerificationStatus.CONFIRMED
    assert "CH003_unverified_p_amb" in by_id and by_id["CH003_unverified_p_amb"].verification_status == VerificationStatus.UNVERIFIED
    assert "CH003_a_in" not in by_id


def test_xd001_and_xd002_cross_document_rules(tmp_path: Path) -> None:
    pp = _struct("pp1", "MNB", "126+133", "3X7m", 3, 7.0)
    sb = _struct("sb1", "MNB", "126+135", "2X7m", 2, 7.0)
    m = EntityMatch(
        match_id="m1",
        entity_kind="structure",
        classification=MatchClassification.PROBABLE_MATCH,
        left_entity_id="pp1",
        right_entity_id="sb1",
        left_summary="MNB @ 126+133 (3X7m)",
        right_summary="MNB @ 126+135 (2X7m)",
        left_sources=pp.source_refs,
        right_sources=sb.source_refs,
    )
    ctx = ValidationContext(
        normalization_summary=_norm_summary(116670, 117670),  # 1000m
        tcs_segments=[_seg("s1", "116+670", "117+670", 950)],  # sum 950 != 1000
        pp_structures=[pp],
        schedule_b_structures=[sb],
        matching_report=MatchingReport(
            matched_at_utc=datetime.now(timezone.utc),
            total_matches_evaluated=1,
            matches=[m],
        ),
    )
    rep = run_validation_engine(tmp_path, context=ctx, enabled_rule_ids=["XD001", "XD002"], persist=False)
    assert rep.confirmed_findings == 2
    assert {f.rule_id for f in rep.findings} == {"XD001", "XD002"}


def test_bq001_bq002_bq003_and_missing_data_skips(tmp_path: Path) -> None:
    r_sheet = _ref("Cost.xlsx", sheet="Abs-Road")
    ctx = ValidationContext(
        tcs_segments=[_seg("s1", "116+670", "117+670", 1000)],
        boq_items=[
            BoqItem(boq_id="b1", item_description="Excavation", quantity=10.0, unit="cum", rate=50.0, amount=600.0, section_name="Abs-Road", source_refs=[r_sheet]),
            BoqItem(boq_id="b2", item_description="Concrete M30", quantity=5.0, unit="cum", rate=100.0, amount=500.0, section_name="Abs-Road", source_refs=[r_sheet]),
            BoqItem(boq_id="b3", item_description="Concrete M30", quantity=5.0, unit="cum", rate=100.0, amount=500.0, section_name="Abs-Road", source_refs=[r_sheet]),
        ],
    )
    rep = run_validation_engine(tmp_path, context=ctx, enabled_rule_ids=["BQ001", "BQ002", "BQ003"], persist=False)
    summaries = {s.rule_id: s for s in rep.rule_summaries}
    assert summaries["BQ001"].confirmed_count == 1
    assert summaries["BQ002"].unverified_count == 1
    assert summaries["BQ003"].status == "skipped"


def test_cp001_and_irc001_and_never_auto_accepted(tmp_path: Path) -> None:
    bad_vup = _struct("v1", "VUP", "130+000", "1X12m", 1, 12.0)  # < 20.0m required by IRC:SP:84-2019
    ok_vup = _struct("v2", "VUP", "131+000", "1X20m", 1, 20.0)   # exact boundary 20.0m
    ctx = ValidationContext(
        pp_structures=[bad_vup, ok_vup],
        tcs_segments=[_seg("s1", "116+670", "117+000", 330, dup=False)],
        document_manifest={
            "d1": DocumentExtractionSummary(
                document_id="d1",
                file_name="broken.pdf",
                relative_path="broken.pdf",
                file_format=DocumentFormat.PDF,
                category=DocumentCategory.DPR_REPORT,
                size_bytes=10,
                file_fingerprint="fp",
                status=ExtractionStatus.ERROR,
                error_message="corrupt",
                extracted_at_utc=datetime.now(timezone.utc),
            )
        },
    )
    rep = run_validation_engine(tmp_path, context=ctx, enabled_rule_ids=["CP001", "IRC001"], persist=False)
    irc_findings = [f for f in rep.findings if f.rule_id == "IRC001"]
    assert len(irc_findings) == 1
    assert irc_findings[0].verification_status == VerificationStatus.UNVERIFIED
    assert all(f.officer_decision == OfficerDecision.PENDING for f in rep.findings)


def test_validation_api_endpoints(tmp_path: Path) -> None:
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))
    rules_resp = client.get("/api/v1/validation/rules")
    assert rules_resp.status_code == 200
    assert len(rules_resp.json()) == 11

    run_resp = client.post("/api/v1/validation/run", json={})
    assert run_resp.status_code == 200
    assert run_resp.json()["total_rules"] == 11
    assert run_resp.json()["skipped_rules"] == 11


def test_xd002_tolerance_boundaries_and_edge_cases(tmp_path: Path) -> None:
    # Tolerance = max(10.0, 0.005 * design_length_m)
    cases = [
        (1000, 991, False),   # diff 9m <= 10m
        (1000, 1010, False),  # diff 10m == 10m
        (1000, 1011, True),   # diff 11m > 10m
        (2000, 1990, False),  # diff 10m == 10m
        (5000, 4976, False),  # diff 24m <= 25m
        (5000, 5025, False),  # diff 25m == 25m
        (5000, 5026, True),   # diff 26m > 25m
    ]
    for ref_len, tcs_len, should_flag in cases:
        ctx = ValidationContext(
            normalization_summary=_norm_summary(100000, 100000 + ref_len),
            tcs_segments=[_seg("s1", "100+000", "101+000", tcs_len)],
        )
        rep = run_validation_engine(tmp_path, context=ctx, enabled_rule_ids=["XD002"], persist=False)
        if should_flag:
            assert rep.total_findings == 1
            assert rep.findings[0].rule_id == "XD002"
            assert rep.findings[0].severity.value == "Critical"
            assert rep.findings[0].verification_status.value == "confirmed"
        else:
            assert rep.total_findings == 0

    # Missing / invalid design_length_m -> skipped
    rep_missing = run_validation_engine(tmp_path, context=ValidationContext(), enabled_rule_ids=["XD002"], persist=False)
    assert rep_missing.rule_summaries[0].status == "skipped"

    rep_invalid = run_validation_engine(
        tmp_path,
        context=ValidationContext(
            normalization_summary=_norm_summary(100000, 100000),
            tcs_segments=[_seg("s1", "100+000", "101+000", 1000)],
        ),
        enabled_rule_ids=["XD002"],
        persist=False,
    )
    assert rep_invalid.rule_summaries[0].status == "skipped"

    # Confidence-gate behavior
    ctx_gate = ValidationContext(
        normalization_summary=_norm_summary(100000, 101000),
        tcs_segments=[_seg("s1", "100+000", "101+000", 1020)],
    )
    rep_gate = run_validation_engine(
        tmp_path,
        context=ctx_gate,
        enabled_rule_ids=["XD002"],
        persist=False,
        verification_confidence_threshold=0.80,
    )
    assert rep_gate.total_findings == 1
    assert rep_gate.findings[0].verification_status.value == "confirmed"
