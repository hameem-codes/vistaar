"""Tests for Task 09E-4C Finding Confidence Inheritance & Validation Gates."""

from backend.config import Settings
from backend.validation.models import (
    Severity,
    ValidationFinding,
    VerificationStatus,
    apply_confidence_gate,
    compute_finding_confidence,
)


def _base_finding(status: VerificationStatus = VerificationStatus.CONFIRMED) -> ValidationFinding:
    return ValidationFinding(
        finding_id="fnd-conf-1",
        rule_id="XD001",
        rule_version="1.0",
        severity=Severity.HIGH,
        verification_status=status,
        extracted_value="10",
        explanation="Test finding",
        suggested_officer_action="Inspect",
    )


def test_compute_finding_confidence_min_and_missing() -> None:
    assert compute_finding_confidence([0.95, 0.85, 0.90]) == 0.85
    assert compute_finding_confidence([0.95, None]) is None
    assert compute_finding_confidence([]) is None


def test_confidence_gate_threshold_and_ambiguity() -> None:
    threshold = Settings(_env_file=None).verification_confidence_threshold
    assert threshold == 0.80

    # Above threshold -> remains CONFIRMED
    f_ok = apply_confidence_gate(
        _base_finding(),
        contributing_confidences=[0.95, 0.85],
        entity_match_confidence=0.82,
        threshold=threshold,
    )
    assert f_ok.confidence == 0.82
    assert f_ok.verification_status == VerificationStatus.CONFIRMED

    # Below threshold -> downgraded to UNVERIFIED
    f_low = apply_confidence_gate(
        _base_finding(),
        contributing_confidences=[0.95, 0.72],
        threshold=threshold,
    )
    assert f_low.confidence == 0.72
    assert f_low.verification_status == VerificationStatus.UNVERIFIED
    assert "below threshold" in (f_low.confidence_gate_reason or "")

    # Missing confidence -> downgraded to UNVERIFIED
    f_miss = apply_confidence_gate(
        _base_finding(),
        contributing_confidences=[0.95, None],
        threshold=threshold,
    )
    assert f_miss.confidence is None
    assert f_miss.verification_status == VerificationStatus.UNVERIFIED

    # Ambiguous match -> downgraded to UNVERIFIED even if confidence >= threshold
    f_amb = apply_confidence_gate(
        _base_finding(),
        contributing_confidences=[0.95],
        entity_match_confidence=0.90,
        threshold=threshold,
        has_ambiguous_match=True,
    )
    assert f_amb.verification_status == VerificationStatus.UNVERIFIED
    assert "Ambiguous" in (f_amb.confidence_gate_reason or "")


def test_validation_engine_central_confidence_gating(tmp_path) -> None:
    from backend.validation.engine import RuleRegistry, ValidationContext, run_validation_engine
    from backend.validation.models import RuleExecutionSummary

    class _DummyRule:
        class metadata:
            rule_id = "TEST001"
            rule_name = "Dummy Confidence Rule"
            rule_version = "1.0"
            severity = Severity.HIGH
            applicable_scope = "test"
            standard_reference = None
            clause_number = None
            standards_verification_status = "not_applicable"

        def evaluate(self, ctx):
            class _Res:
                status = "executed"
                skip_reason = None
                findings = [
                    ValidationFinding(
                        finding_id="f-hi",
                        rule_id="TEST001",
                        rule_version="1.0",
                        severity=Severity.HIGH,
                        verification_status=VerificationStatus.CONFIRMED,
                        confidence=0.90,
                        extracted_value="10",
                        explanation="High conf",
                        suggested_officer_action="Check",
                    ),
                    ValidationFinding(
                        finding_id="f-lo",
                        rule_id="TEST001",
                        rule_version="1.0",
                        severity=Severity.HIGH,
                        verification_status=VerificationStatus.CONFIRMED,
                        confidence=0.65,
                        extracted_value="20",
                        explanation="Low conf",
                        suggested_officer_action="Check",
                    ),
                ]
            return _Res()

    reg = RuleRegistry()
    reg.register(_DummyRule())
    ctx = ValidationContext()
    report = run_validation_engine(
        tmp_path,
        context=ctx,
        registry=reg,
        persist=False,
        verification_confidence_threshold=0.80,
    )
    assert report.rule_summaries[0].confirmed_count == 1
    assert report.rule_summaries[0].unverified_count == 1
    by_id = {f.finding_id: f for f in report.findings}
    assert by_id["f-hi"].verification_status == VerificationStatus.CONFIRMED
    assert by_id["f-lo"].verification_status == VerificationStatus.UNVERIFIED
    assert "below threshold" in (by_id["f-lo"].confidence_gate_reason or "")
