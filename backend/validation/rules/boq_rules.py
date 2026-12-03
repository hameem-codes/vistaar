"""BOQ arithmetic, duplicate scoping, and schedule comparison rules (BQ001, BQ002, BQ003)."""

from collections import defaultdict

from backend.validation.base import (
    RuleExecutionResult,
    ValidationContext,
    ValidationRule,
)
from backend.validation.models import (
    RuleMetadata,
    Severity,
    ValidationFinding,
    VerificationStatus,
)

_IGNORED_DESCRIPTIONS = {
    "description",
    "total",
    "grand total",
    "sub total",
    "sub-total",
    "subtotal",
    "sr. no.",
    "sr no",
    "sl. no.",
    "s. no.",
    "particulars",
    "item",
    "unit",
    "quantity",
    "qty",
    "rate",
    "amount",
    "structure",
    "structures",
}


def _is_column_index_sequence(qty: float, rate: float, amount: float) -> bool:
    """Detect spreadsheet column-index rows such as (3, 4, 5) or (4, 5, 6)."""
    if qty != int(qty) or rate != int(rate) or amount != int(amount):
        return False
    q, r, a = int(qty), int(rate), int(amount)
    return 1 <= q <= 20 and r == q + 1 and a == r + 1


def _is_valid_boq_arithmetic_candidate(item: object) -> bool:
    desc = " ".join(str(getattr(item, "item_description", "")).lower().split())
    if not desc or desc in _IGNORED_DESCRIPTIONS or desc.replace(".", "").isdigit():
        return False
    qty = getattr(item, "quantity", None)
    rate = getattr(item, "rate", None)
    amount = getattr(item, "amount", None)
    if qty is None or rate is None or amount is None:
        return False
    if qty <= 0 or rate < 0 or amount < 0:
        return False
    if _is_column_index_sequence(qty, rate, amount):
        return False
    return True


class Bq001QuantityRateArithmeticRule(ValidationRule):
    """BQ001: Verify Quantity * Rate == Amount on BOQ items where all three are present."""

    metadata = RuleMetadata(
        rule_id="BQ001",
        rule_name="Quantity × Rate Arithmetic",
        description="Checks whether Quantity × Rate equals Amount (within 0.5% or 1.0 unit rounding tolerance) for BOQ items with all three numeric fields.",
        severity=Severity.HIGH,
        required_inputs=["boq_items"],
        applicable_scope="boq_items with explicit quantity, rate, and amount",
        evidence_requirements=["quantity", "rate", "amount", "source_refs"],
        rule_version="1.0.0",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        eligible = [b for b in context.boq_items if _is_valid_boq_arithmetic_candidate(b)]
        if not eligible:
            return RuleExecutionResult(
                status="skipped",
                skip_reason="No BOQ items contain all three numeric fields (quantity, rate, amount).",
            )

        findings: list[ValidationFinding] = []
        for item in eligible:
            expected = round(item.quantity * item.rate, 2)
            diff = abs(expected - item.amount)
            tol = max(1.0, 0.005 * abs(expected))
            if diff > tol:
                findings.append(
                    self.make_finding(
                        finding_id=f"BQ001_{item.boq_id}",
                        verification_status=VerificationStatus.CONFIRMED,
                        source_documents=item.source_refs,
                        extracted_value={
                            "description": item.item_description,
                            "quantity": item.quantity,
                            "rate": item.rate,
                            "amount": item.amount,
                        },
                        comparison_value=expected,
                        explanation=(
                            f"BOQ arithmetic mismatch for '{item.item_description[:60]}': "
                            f"{item.quantity} × {item.rate} = {expected}, but extracted amount is {item.amount}."
                        ),
                        suggested_officer_action="Check spreadsheet formula or unit conversion (e.g. Rs. vs Rs. Cr.) in source BOQ sheet.",
                    )
                )
        return RuleExecutionResult(status="executed", findings=findings)


class Bq002DuplicateBoqItemsRule(ValidationRule):
    """BQ002: Detect duplicate BOQ line items scoped within the same document and sheet/section."""

    metadata = RuleMetadata(
        rule_id="BQ002",
        rule_name="Duplicate BOQ Items",
        description="Detects identical BOQ descriptions with matching unit/rate/amount repeated within the same document and sheet/section.",
        severity=Severity.MEDIUM,
        required_inputs=["boq_items"],
        applicable_scope="intra-sheet / intra-section BOQ items",
        evidence_requirements=["item_description", "section_name", "source_refs"],
        rule_version="1.0.0",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not context.boq_items:
            return RuleExecutionResult(status="skipped", skip_reason="No normalized BOQ items available.")

        grouped: dict[
            tuple[str, str, str, str, str, float | None, float | None, float | None],
            list,
        ] = defaultdict(list)
        for item in context.boq_items:
            desc_norm = " ".join(item.item_description.lower().split())
            if (
                desc_norm in _IGNORED_DESCRIPTIONS
                or len(desc_norm) < 4
                or desc_norm.replace(".", "").replace("-", "").isdigit()
            ):
                continue
            if item.rate is None and item.amount is None:
                continue
            fname = item.source_refs[0].file_name if item.source_refs else "unknown"
            sec = item.section_name or "unspecified"
            item_code = (getattr(item, "item_code", None) or "").lower().strip()
            unit = (item.unit or "").lower().strip()
            key = (fname, sec, item_code, desc_norm, unit, item.quantity, item.rate, item.amount)
            grouped[key].append(item)

        findings: list[ValidationFinding] = []
        for (fname, sec, _item_code, desc_norm, _unit, _qty, rate, amount), items in grouped.items():
            if len(items) > 1:
                refs = [r for it in items for r in it.source_refs]
                findings.append(
                    self.make_finding(
                        finding_id=f"BQ002_{items[0].boq_id}",
                        verification_status=VerificationStatus.UNVERIFIED,
                        source_documents=refs,
                        extracted_value={
                            "file_name": fname,
                            "section": sec,
                            "description": items[0].item_description,
                            "occurrences": len(items),
                            "rate": rate,
                            "amount": amount,
                        },
                        comparison_value=1,
                        explanation=(
                            f"BOQ item '{items[0].item_description[:60]}' appears {len(items)} times "
                            f"within {fname} [{sec}]."
                        ),
                        suggested_officer_action="Verify whether repeated rows are distinct sub-locations or accidental double-counting.",
                    )
                )
        return RuleExecutionResult(status="executed", findings=findings)


class Bq003BoqVsScheduleQuantityRule(ValidationRule):
    """BQ003: Compare BOQ structure/length quantities against normalized schedules when mapped."""

    metadata = RuleMetadata(
        rule_id="BQ003",
        rule_name="BOQ Quantity vs Schedule",
        description="Compares explicit BOQ item quantities against normalized Schedule B / TCS quantities when unambiguous 1:1 mappings exist.",
        severity=Severity.MEDIUM,
        required_inputs=["boq_items", "schedule_b_structures", "tcs_segments"],
        applicable_scope="unambiguously mapped BOQ-to-schedule quantities",
        evidence_requirements=["boq_quantity", "schedule_quantity", "source_refs"],
        rule_version="1.0.0",
    )

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        # Check if any BOQ item explicitly carries unit='km' or 'nos' mapped to total highway length or structure counts
        km_items = [
            b for b in context.boq_items
            if b.unit and b.unit.lower() in ("km", "kms") and b.quantity is not None
            and "total" in b.item_description.lower() and "length" in b.item_description.lower()
        ]
        if not km_items or not context.tcs_segments:
            return RuleExecutionResult(
                status="skipped",
                skip_reason="No unambiguous BOQ total-length or per-structure-count items mapped to Schedule B/TCS quantities.",
            )

        tcs_km = round(sum(s.length_m for s in context.tcs_segments) / 1000.0, 3)
        findings: list[ValidationFinding] = []
        for item in km_items:
            if abs(item.quantity - tcs_km) > 0.05:
                findings.append(
                    self.make_finding(
                        finding_id=f"BQ003_{item.boq_id}",
                        verification_status=VerificationStatus.CONFIRMED,
                        source_documents=item.source_refs + context.tcs_segments[0].source_refs[:1],
                        extracted_value=item.quantity,
                        comparison_value=tcs_km,
                        explanation=f"BOQ length ({item.quantity} km) differs from TCS Schedule total ({tcs_km} km).",
                        suggested_officer_action="Reconcile BOQ length basis against TCS Schedule.",
                    )
                )
        return RuleExecutionResult(status="executed", findings=findings)
