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
    assert irc["severity"] == "high"
    assert irc["standard_reference"] == "IRC:SP:84-2019"
    assert irc["clause_number"] == "Not independently verified"
    assert irc["standards_verification_status"] == "Provisional / Unverified"
