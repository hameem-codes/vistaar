"""Reproducible benchmark runner for Vistaar (Seeded Ground-Truth + NH-753B Performance)."""

from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import time
import tracemalloc

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app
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
from backend.inventory.models import DocumentFormat
from backend.provenance.models import SourceLocator
from backend.validation import ValidationContext, run_validation_engine
from backend.matching.models import MatchingReport


def _ref(fname: str, ref: str) -> DocumentReference:
    return DocumentReference(
        document_id=fname,
        file_name=fname,
        relative_path=fname,
        file_format=DocumentFormat.XLSX if fname.endswith(".xlsx") else DocumentFormat.PDF,
        reference=ref,
        source_locator=SourceLocator(page=1 if fname.endswith(".pdf") else None, sheet="Abs" if fname.endswith(".xlsx") else None),
    )


def run_seeded_benchmark() -> dict:
    """Run controlled seeded benchmark with known ground-truth expectations."""
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        r_tcs = _ref("TCS_Seed.pdf", "page:1")
        tcs = [
            TcsSegment(
                segment_id="t1", sr_no=1,
                start_chainage=build_chainage_reference("116+670", r_tcs, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
                end_chainage=build_chainage_reference("117+240", r_tcs, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
                length_m=570, tcs_reference="TCS-1", canonical_key="1", is_duplicate_representation=True, source_refs=[r_tcs],
            ),
            TcsSegment(
                segment_id="t2", sr_no=2,
                start_chainage=build_chainage_reference("117+340", r_tcs, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
                end_chainage=build_chainage_reference("117+800", r_tcs, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
                length_m=460, tcs_reference="TCS-1", canonical_key="2", is_duplicate_representation=True, source_refs=[r_tcs],
            ),
            TcsSegment(
                segment_id="t3", sr_no=3,
                start_chainage=build_chainage_reference("117+760", r_tcs, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
                end_chainage=build_chainage_reference("118+500", r_tcs, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY),
                length_m=740, tcs_reference="TCS-1", canonical_key="3", is_duplicate_representation=True, source_refs=[r_tcs],
            ),
        ]

        r_pp = _ref("PP_Seed.pdf", "page:1")
        r_sb = _ref("SB_Seed.pdf", "page:1")
        r_sa = _ref("SA_Seed.pdf", "page:1")
        pp = [
            StructureEntity(structure_id="pp_ok", normalized_type="LVUP", raw_type="LVUP", chainage=build_chainage_reference("124+400", r_pp, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY), dimensions_raw="1X12m", span_count=1, span_length_m=12.0, lifecycle=StructureLifecycle.PROPOSED, source_refs=[r_pp]),
            StructureEntity(structure_id="pp_bad_vup", normalized_type="VUP", raw_type="VUP", chainage=build_chainage_reference("130+250", r_pp, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY), dimensions_raw="1X15m", span_count=1, span_length_m=15.0, lifecycle=StructureLifecycle.PROPOSED, source_refs=[r_pp]),
            StructureEntity(structure_id="pp_out", normalized_type="BOX_CULVERT", raw_type="BOX_CULVERT", chainage=build_chainage_reference("173+200", r_pp, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY), dimensions_raw="1X2m", span_count=1, span_length_m=2.0, lifecycle=StructureLifecycle.PROPOSED, source_refs=[r_pp]),
        ]
        sb = [
            StructureEntity(structure_id="sb_ok", normalized_type="LVUP", raw_type="LVUP", chainage=build_chainage_reference("124+400", r_sb, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY), dimensions_raw="1X12m", span_count=1, span_length_m=12.0, lifecycle=StructureLifecycle.PROPOSED, source_refs=[r_sb]),
            StructureEntity(structure_id="sb_vup", normalized_type="VUP", raw_type="VUP", chainage=build_chainage_reference("130+250", r_sb, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY), dimensions_raw="1X20m", span_count=1, span_length_m=20.0, lifecycle=StructureLifecycle.PROPOSED, source_refs=[r_sb]),
        ]
        sa = [
            StructureEntity(structure_id="sa_ok", normalized_type="MNB", raw_type="MNB", chainage=build_chainage_reference("174+500", r_sa, chainage_system=ChainageSystem.EXISTING, road_context=RoadContext.MAIN_CARRIAGEWAY), dimensions_raw="2X10m", span_count=2, span_length_m=10.0, lifecycle=StructureLifecycle.EXISTING, source_refs=[r_sa]),
        ]

        matches, _ = match_structures_deterministic(pp, sb, chainage_tolerance_m=25)
        r_boq = _ref("Cost_Seed.xlsx", "sheet:Abs:row:2")
        boq = [
            BoqItem(boq_id="b_ok", item_description="GSB Layer", quantity=10.0, unit="cum", rate=1200.0, amount=12000.0, section_name="Abs", source_refs=[r_boq]),
            BoqItem(boq_id="b_err", item_description="DBM Layer", quantity=100.0, unit="cum", rate=250.0, amount=30000.0, section_name="Abs", source_refs=[r_boq]),
            BoqItem(boq_id="b_dup1", item_description="Concrete M40", quantity=5.0, unit="cum", rate=5000.0, amount=25000.0, section_name="Abs", source_refs=[r_boq]),
            BoqItem(boq_id="b_dup2", item_description="Concrete M40", quantity=5.0, unit="cum", rate=5000.0, amount=25000.0, section_name="Abs", source_refs=[r_boq]),
        ]
        ns = NormalizationSummary(
            normalized_at_utc=datetime.now(timezone.utc),
            project_alignment=ProjectAlignment(
                project_name="Seeded NH-753B", highway_number="NH-753B",
                design_start_chainage_m=116670, design_end_chainage_m=172900, design_length_m=56230,
                existing_start_chainage_m=118745, existing_end_chainage_m=175100, existing_length_m=56355,
            ),
            tcs_segments_raw_count=3, tcs_segments_unique_count=3, structures_raw_count=6,
            structures_unique_count=6, boq_items_count=4, ambiguous_context_count=0, unparseable_chainage_count=0,
        )
        ctx = ValidationContext(
            normalization_summary=ns, tcs_segments=tcs, pp_structures=pp,
            schedule_a_structures=sa, schedule_b_structures=sb, boq_items=boq,
            matching_report=MatchingReport(matched_at_utc=datetime.now(timezone.utc), total_matches_evaluated=len(matches), matches=matches),
        )
        expected = {"CH001": 1, "CH002": 1, "CH003": 1, "XD001": 1, "BQ001": 1, "BQ002": 1, "IRC001": 1}
        rep = run_validation_engine(tmp_path, context=ctx, enabled_rule_ids=list(expected.keys()), persist=False)

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    per_rule = {}
    for rs in rep.rule_summaries:
        exp = expected[rs.rule_id]
        obs = rs.findings_count
        tp = min(exp, obs)
        fp = max(0, obs - exp)
        fn = max(0, exp - obs)
        prec = round(tp / (tp + fp), 4) if (tp + fp) else 1.0
        rec = round(tp / (tp + fn), 4) if (tp + fn) else 1.0
        per_rule[rs.rule_id] = {"expected": exp, "observed": obs, "tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec}

    return {
        "elapsed_ms": elapsed_ms,
        "evidence_coverage_pct": rep.evidence_coverage_pct,
        "matching_outcomes": {
            "exact_match": sum(1 for m in matches if m.classification == MatchClassification.EXACT_MATCH),
            "probable_match": sum(1 for m in matches if m.classification == MatchClassification.PROBABLE_MATCH),
            "ambiguous_match": sum(1 for m in matches if m.classification == MatchClassification.AMBIGUOUS_MATCH),
            "unmatched": sum(1 for m in matches if m.classification == MatchClassification.UNMATCHED),
        },
        "per_rule_metrics": per_rule,
    }


def run_performance_benchmark() -> dict:
    """Measure startup, API latency, export generation time, and peak Python memory on NH-753B."""
    tracemalloc.start()
    timings_ms = {}

    t0 = time.perf_counter()
    app_normal = create_app(Settings(demo_mode=False))
    with TestClient(app_normal):
        pass
    timings_ms["cold_startup_ms"] = round((time.perf_counter() - t0) * 1000, 2)

    t0 = time.perf_counter()
    app_demo = create_app(Settings(demo_mode=True))
    with TestClient(app_demo) as client:
        timings_ms["cached_demo_startup_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        for name, method, url in [
            ("get_health_ms", "GET", "/health"),
            ("get_inventory_ms", "GET", "/api/v1/inventory"),
            ("get_demo_status_ms", "GET", "/api/v1/demo/status"),
            ("get_dashboard_ms", "GET", "/api/v1/workbench/dashboard"),
            ("get_findings_ms", "GET", "/api/v1/workbench/findings"),
        ]:
            ts = time.perf_counter()
            resp = client.request(method, url)
            timings_ms[name] = round((time.perf_counter() - ts) * 1000, 2)
            assert resp.status_code == 200, f"{url} returned {resp.status_code}"
            if name == "get_findings_ms":
                findings_items = resp.json().get("items", [])
                assert findings_items, "Expected at least one finding in cached demo mode"
                first_finding_id = findings_items[0]["finding"]["finding_id"]

        for name, method, url in [
            ("get_evidence_ms", "GET", f"/api/v1/workbench/findings/{first_finding_id}/evidence"),
            ("post_pdf_export_ms", "POST", "/api/v1/reports/pdf"),
            ("post_excel_export_ms", "POST", "/api/v1/reports/excel"),
            ("post_audit_export_ms", "POST", "/api/v1/reports/audit"),
        ]:
            ts = time.perf_counter()
            resp = client.request(method, url)
            timings_ms[name] = round((time.perf_counter() - ts) * 1000, 2)
            assert resp.status_code == 200, f"{url} returned {resp.status_code}"

    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "timings_ms": timings_ms,
        "memory_current_mb": round(current_bytes / (1024 * 1024), 3),
        "memory_peak_mb": round(peak_bytes / (1024 * 1024), 3),
    }


def main() -> None:
    results = {
        "benchmark_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "seeded_ground_truth_benchmark": run_seeded_benchmark(),
        "nh753b_performance_benchmark": run_performance_benchmark(),
    }
    out_path = Path(__file__).resolve().parent / "latest_benchmark_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
