"""Regression tests for IRC001 provisional/unverified metadata and threshold preservation."""

from fastapi.testclient import TestClient

from backend.inventory.models import DocumentFormat
from backend.main import create_app
from backend.normalization import (
    ChainageSystem,
    DocumentReference,
    RoadContext,
    StructureEntity,
    StructureLifecycle,
    build_chainage_reference,
)
from backend.provenance.models import SourceLocator
from backend.validation import Severity, ValidationContext, VerificationStatus
from backend.validation.rules.irc_rules import Irc001UnderpassHorizontalClearanceRule


def _ref() -> DocumentReference:
    return DocumentReference(
        document_id="sch_b.pdf",
        file_name="Schedule B (NH-753B).pdf",
        relative_path="Schedule B (NH-753B).pdf",
        file_format=DocumentFormat.PDF,
        reference="page:7:table:1",
        source_locator=SourceLocator(page=7, table_index=1),
    )


def _underpass(sid: str, stype: str, span_m: float) -> StructureEntity:
    r = _ref()
    return StructureEntity(
        structure_id=sid,
        normalized_type=stype,
        raw_type=stype,
        chainage=build_chainage_reference(
            "124+400", r, chainage_system=ChainageSystem.DESIGN, road_context=RoadContext.MAIN_CARRIAGEWAY
        ),
        dimensions_raw=f"1X{span_m}m",
        span_count=1,
        span_length_m=span_m,
        lifecycle=StructureLifecycle.PROPOSED,
        source_refs=[r],
    )


def test_irc001_metadata_is_provisional_major_and_unverified() -> None:
    meta = Irc001UnderpassHorizontalClearanceRule.metadata
    assert meta.rule_id == "IRC001"
    assert meta.severity == Severity.HIGH
    assert meta.standard_reference == "IRC:SP:84-2019"
    assert meta.clause_number == "Not independently verified"
    assert meta.standards_verification_status == "Provisional / Unverified"


def test_irc001_preserves_thresholds_and_marks_findings_unverified() -> None:
    rule = Irc001UnderpassHorizontalClearanceRule()
    ctx = ValidationContext(
        pp_structures=[
            _underpass("vup_ok", "VUP", 20.0),
            _underpass("vup_low", "VUP", 18.0),
            _underpass("lvup_ok", "LVUP", 12.0),
            _underpass("svup_low", "SVUP", 6.0),
        ]
    )
    res = rule.evaluate(ctx)
    assert res.status == "executed"
    assert [f.finding_id for f in res.findings] == ["IRC001_vup_low", "IRC001_svup_low"]
    for f in res.findings:
        assert f.verification_status == VerificationStatus.UNVERIFIED
        assert f.severity == Severity.HIGH
        assert f.comparison_value["clause"] == "Not independently verified"
        assert f.comparison_value["verification_status"] == "Provisional / Unverified"


def test_irc001_api_serialization_preserves_provisional_metadata() -> None:
    client = TestClient(create_app())
    r = client.get("/api/v1/validation/rules")
    assert r.status_code == 200
    irc = next(item for item in r.json() if item["rule_id"] == "IRC001")
    assert irc["severity"] == "Major"
    assert irc["standard_reference"] == "IRC:SP:84-2019"
    assert irc["clause_number"] == "Not independently verified"
    assert irc["standards_verification_status"] == "Provisional / Unverified"


def test_irc001_catalogue_and_zero_finding_exports(tmp_path) -> None:
    import json
    from pathlib import Path
    import unicodedata
    import openpyxl
    import pymupdf
    from backend.reporting.audit_export import generate_audit_export
    from backend.reporting.excel_export import generate_excel_export
    from backend.reporting.models import ReportSnapshot
    from backend.reporting.pdf_report import generate_pdf_report
    from backend.validation import RuleExecutionSummary, run_validation_engine
    from backend.workbench.models import DashboardSummary

    catalogue = Path("docs/VALIDATION_RULE_CATALOGUE.md").read_text(encoding="utf-8")
    assert "IRC001" in catalogue
    assert "Major" in catalogue
    assert "Provisional / Unverified" in catalogue
    assert "Not independently verified" in catalogue

    # Run validation with a compliant VUP (>= 20m) so IRC001 executes with 0 findings
    ctx = ValidationContext(pp_structures=[_underpass("vup_ok", "VUP", 20.0)])
    val_run = run_validation_engine(tmp_path, context=ctx, enabled_rule_ids=["IRC001"], persist=False)
    irc_sum = val_run.rule_summaries[0]
    assert irc_sum.rule_id == "IRC001"
    assert irc_sum.findings_count == 0
    assert irc_sum.severity == Severity.HIGH
    assert irc_sum.standard_reference == "IRC:SP:84-2019"
    assert irc_sum.clause_number == "Not independently verified"
    assert irc_sum.standards_verification_status == "Provisional / Unverified"

    # Backward compatibility: RuleExecutionSummary without new optional fields defaults to "Not recorded"
    legacy = RuleExecutionSummary(
        rule_id="CH001",
        rule_name="Legacy",
        rule_version="1.0.0",
        severity=Severity.HIGH,
        applicable_scope="test",
        status="executed",
    )
    assert legacy.standards_verification_status == "Not recorded"

    explicit_verified = RuleExecutionSummary(
        rule_id="CH002",
        rule_name="Explicit Verified",
        rule_version="1.0.0",
        severity=Severity.HIGH,
        applicable_scope="test",
        status="executed",
        standards_verification_status="Verified",
    )
    assert explicit_verified.standards_verification_status == "Verified"

    all_summaries = [*val_run.rule_summaries, legacy, explicit_verified]
    snapshot = ReportSnapshot(
        validation_run=val_run,
        rule_summaries=all_summaries,
        dashboard=DashboardSummary(
            total_findings=0,
            confirmed_findings=0,
            unverified_findings=0,
            skipped_validation_checks=0,
            pending_review=0,
            accepted_findings=0,
            rejected_findings=0,
            investigating_findings=0,
            findings_by_severity={},
            findings_by_rule={},
            evidence_coverage_pct=100.0,
            total_manual_corrections=0,
            total_audit_entries=0,
        ),
    )

    # PDF export preserves IRC001 metadata even with 0 findings
    pdf_meta = generate_pdf_report(snapshot, tmp_path)
    doc = pymupdf.open(pdf_meta.file_path)
    pdf_text = unicodedata.normalize("NFKC", "\n".join(page.get_text() for page in doc))
    doc.close()
    assert "IRC001" in pdf_text
    assert "Major" in pdf_text
    assert "Provisional / Unverified" in pdf_text
    assert "Not independently verified" in pdf_text
    assert "Not recorded" in pdf_text

    # Excel export preserves Rule Summary sheet with IRC001 metadata and legacy "Not recorded"
    xl_meta = generate_excel_export(snapshot, tmp_path)
    wb = openpyxl.load_workbook(xl_meta.file_path)
    assert "Rule Summary" in wb.sheetnames
    rows = list(wb["Rule Summary"].iter_rows(values_only=True))
    irc_row = next(r for r in rows if r[0] == "IRC001")
    legacy_row = next(r for r in rows if r[0] == "CH001")
    verified_row = next(r for r in rows if r[0] == "CH002")
    assert irc_row[3] == "Major"
    assert irc_row[4] == "IRC:SP:84-2019"
    assert irc_row[5] == "Not independently verified"
    assert irc_row[6] == "Provisional / Unverified"
    assert legacy_row[6] == "Not recorded"
    assert verified_row[6] == "Verified"

    # JSON audit export preserves rule_summaries
    pkg, audit_meta = generate_audit_export(snapshot, tmp_path)
    assert len(pkg.rule_summaries) == 3
    raw = json.loads(Path(audit_meta.file_path).read_text(encoding="utf-8"))
    assert raw["rule_summaries"][0]["standards_verification_status"] == "Provisional / Unverified"
    assert raw["rule_summaries"][1]["standards_verification_status"] == "Not recorded"
    assert raw["rule_summaries"][2]["standards_verification_status"] == "Verified"
