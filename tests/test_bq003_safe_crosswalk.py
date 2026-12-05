"""Tests for BQ003 safe crosswalk & skipped-check evidence (Task 16)."""

from pathlib import Path

from backend.inventory.models import DocumentFormat
from backend.normalization import ChainageSystem, RoadContext, build_chainage_reference
from backend.normalization.models import BoqItem, DocumentReference, TcsSegment
from backend.provenance.models import SourceLocator
from backend.validation.base import ValidationContext
from backend.validation.engine import run_validation_engine
from backend.validation.models import Severity, VerificationStatus


def _ref(fname: str) -> DocumentReference:
    return DocumentReference(
        document_id=fname,
        file_name=fname,
        relative_path=fname,
        file_format=DocumentFormat.XLSX if fname.endswith(".xlsx") else DocumentFormat.PDF,
        reference="page:1",
        confidence=0.95,
        source_locator=SourceLocator(page=1),
    )


def _tcs(sid: str, start: str, end: str, length: int) -> TcsSegment:
    r = _ref("TCS.pdf")
    return TcsSegment(
        segment_id=sid,
        sr_no=1,
        start_chainage=build_chainage_reference(start, r, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
        end_chainage=build_chainage_reference(end, r, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
        length_m=length,
        tcs_reference="TCS-1",
        canonical_key=f"{start}|{end}|{length}",
        source_refs=[r],
    )


def test_bq003_reliable_crosswalk_detects_major_discrepancy(tmp_path: Path) -> None:
    boq = [BoqItem(boq_id="b1", item_description="Total project highway length", quantity=12.0, unit="km", source_refs=[_ref("BOQ.xlsx")])]
    tcs = [_tcs("s1", "100+000", "110+000", 10000)]  # 10.0 km vs 12.0 km
    rep = run_validation_engine(tmp_path, context=ValidationContext(boq_items=boq, tcs_segments=tcs), enabled_rule_ids=["BQ003"], persist=False)
    assert rep.total_findings == 1
    assert rep.findings[0].severity == Severity.MAJOR
    assert rep.findings[0].verification_status == VerificationStatus.CONFIRMED


def test_bq003_ambiguous_or_recap_skips_with_explicit_reason(tmp_path: Path) -> None:
    boq_ambig = [
        BoqItem(boq_id="b1", item_description="Total highway length A", quantity=10.0, unit="km", source_refs=[_ref("BOQ.xlsx")]),
        BoqItem(boq_id="b2", item_description="Total highway length B", quantity=11.0, unit="km", source_refs=[_ref("BOQ.xlsx")]),
    ]
    tcs = [_tcs("s1", "100+000", "110+000", 10000)]
    rep = run_validation_engine(tmp_path, context=ValidationContext(boq_items=boq_ambig, tcs_segments=tcs), enabled_rule_ids=["BQ003"], persist=False)
    assert rep.skipped_rules == 1
    assert "Ambiguous BOQ-to-TCS" in (rep.rule_summaries[0].skip_reason or "")

    boq_recap = [BoqItem(boq_id="b_ls", item_description="RECAP Road Works", quantity=1.0, unit="LS", source_refs=[_ref("BOQ.xlsx")])]
    rep2 = run_validation_engine(tmp_path, context=ValidationContext(boq_items=boq_recap, tcs_segments=tcs), enabled_rule_ids=["BQ003"], persist=False)
    assert rep2.skipped_rules == 1
    assert "RECAP/lump-sum" in (rep2.rule_summaries[0].skip_reason or "")
