"""Tests for Task 14: severity precedence and condition-specific rationale."""

from backend.validation.base import resolve_severity_with_precedence
from backend.validation.models import Severity


def test_severity_precedence_highest_wins() -> None:
    assert resolve_severity_with_precedence(Severity.MINOR, [Severity.MAJOR]) == Severity.MAJOR
    assert resolve_severity_with_precedence(Severity.MAJOR, [Severity.MINOR, Severity.CRITICAL]) == Severity.CRITICAL
    assert resolve_severity_with_precedence(Severity.ADVISORY, []) == Severity.ADVISORY
    assert resolve_severity_with_precedence(Severity.MAJOR, [Severity.ADVISORY]) == Severity.MAJOR


def test_bq001_5pct_and_amount_escalation_and_rationale(tmp_path) -> None:
    from backend.inventory.models import DocumentFormat
    from backend.normalization.models import BoqItem, DocumentReference
    from backend.provenance.models import SourceLocator
    from backend.validation.base import ValidationContext
    from backend.validation.engine import run_validation_engine

    ref = DocumentReference(
        document_id="d1",
        file_name="BOQ.xlsx",
        relative_path="BOQ.xlsx",
        file_format=DocumentFormat.XLSX,
        reference="sheet:Abs:cell:D1",
        confidence=0.95,
        source_locator=SourceLocator(sheet="Abs", cell="D1"),
    )
    items = [
        BoqItem(boq_id="b_minor", item_description="Item 1", quantity=100.0, unit="cum", rate=10.0, amount=1020.0, source_refs=[ref]),  # 2% < 5%, Rs 20 <= 10k -> Minor
        BoqItem(boq_id="b_5pct", item_description="Item 2", quantity=100.0, unit="cum", rate=10.0, amount=1050.0, source_refs=[ref]),   # 5% >= 5% -> Major
    ]
    rep = run_validation_engine(tmp_path, context=ValidationContext(boq_items=items), enabled_rule_ids=["BQ001"], persist=False)
    by_id = {f.finding_id: f for f in rep.findings}
    assert by_id["BQ001_b_minor"].severity == Severity.MINOR
    assert "within escalation thresholds" in (by_id["BQ001_b_minor"].severity_rationale or "")
    assert by_id["BQ001_b_5pct"].severity == Severity.MAJOR
    assert ">= 5.0%" in (by_id["BQ001_b_5pct"].severity_rationale or "")
