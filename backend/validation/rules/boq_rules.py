"""BOQ arithmetic, duplicate scoping, and schedule comparison rules (BQ001, BQ002, BQ003)."""

from collections import defaultdict
from difflib import SequenceMatcher

from backend.validation.base import (
    RuleExecutionResult,
    ValidationContext,
    ValidationRule,
    resolve_severity_with_precedence,
)
from backend.validation.config_loader import RuleConfig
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

    def __init__(self, config: RuleConfig | None = None) -> None:
        cfg = self.init_from_config("BQ001", config)
        if cfg.tolerance is None:
            raise ValueError("BQ001 RuleConfig must define a tolerance.")
        self.abs_tol = float(cfg.tolerance.value)
        self.rel_pct = float(cfg.tolerance.relative_pct or 0.0) / 100.0
        self.escalation_diff_inr = float(cfg.parameters.get("major_escalation_diff_inr", 10000.0))
        self.escalated_severity = Severity(cfg.parameters.get("escalated_severity", "Major"))

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not self.config.enabled:
            return RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")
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
            tol = max(self.abs_tol, self.rel_pct * abs(expected))
            if diff > tol:
                rel_diff_pct = (diff / abs(expected)) if expected != 0 else 0.0
                cands = []
                reasons = []
                if diff > self.escalation_diff_inr:
                    cands.append(self.escalated_severity)
                    reasons.append(f"arithmetic error Rs {diff:,.2f} > Rs {self.escalation_diff_inr:,.2f}")
                if rel_diff_pct >= 0.05:
                    cands.append(self.escalated_severity)
                    reasons.append(f"variance {rel_diff_pct * 100:.2f}% >= 5.0%")
                sev = resolve_severity_with_precedence(self.metadata.severity, cands)
                rationale = (
                    f"Escalated to {sev.value} per BQ001 rubric: {'; '.join(reasons)}."
                    if reasons
                    else f"Assigned default {sev.value} per BQ001 rubric: arithmetic error Rs {diff:,.2f} ({rel_diff_pct * 100:.2f}%) within escalation thresholds."
                )
                findings.append(
                    self.make_finding(
                        finding_id=f"BQ001_{item.boq_id}",
                        verification_status=VerificationStatus.CONFIRMED,
                        severity=sev,
                        severity_rationale=rationale,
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

    def __init__(self, config: RuleConfig | None = None) -> None:
        cfg = self.init_from_config("BQ002", config)
        if "min_description_length" not in cfg.parameters:
            raise ValueError("BQ002 RuleConfig must define parameters.min_description_length.")
        if "fuzzy_threshold" not in cfg.parameters:
            raise ValueError("BQ002 RuleConfig must define parameters.fuzzy_threshold.")
        if "item_code_severity" not in cfg.parameters:
            raise ValueError("BQ002 RuleConfig must define parameters.item_code_severity.")
        self.min_desc_len = int(cfg.parameters["min_description_length"])
        self.fuzzy_threshold = float(cfg.parameters["fuzzy_threshold"])
        self.item_code_severity = Severity(cfg.parameters["item_code_severity"])

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not self.config.enabled:
            return RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")
        if not context.boq_items:
            return RuleExecutionResult(status="skipped", skip_reason="No normalized BOQ items available.")

        # Tier 1: Exact item_code duplicates within same document/section -> Major
        by_code: dict[tuple[str, str, str], list] = defaultdict(list)
        eligible = []
        for item in context.boq_items:
            desc_norm = " ".join(item.item_description.lower().split())
            if (
                desc_norm in _IGNORED_DESCRIPTIONS
                or len(desc_norm) < self.min_desc_len
                or desc_norm.replace(".", "").replace("-", "").isdigit()
            ):
                continue
            if item.rate is None and item.amount is None:
                continue
            fname = item.source_refs[0].file_name if item.source_refs else "unknown"
            sec = item.section_name or "unspecified"
            item_code = (getattr(item, "item_code", None) or "").lower().strip()
            if item_code:
                by_code[(fname, sec, item_code)].append(item)
            else:
                eligible.append((item, fname, sec, desc_norm))

        findings: list[ValidationFinding] = []
        for (fname, sec, item_code), items in by_code.items():
            if len(items) > 1:
                refs = [r for it in items for r in it.source_refs]
                findings.append(
                    self.make_finding(
                        finding_id=f"BQ002_code_{items[0].boq_id}",
                        verification_status=VerificationStatus.UNVERIFIED,
                        severity=self.item_code_severity,
                        source_documents=refs,
                        extracted_value={
                            "file_name": fname,
                            "section": sec,
                            "item_code": item_code,
                            "occurrences": len(items),
                        },
                        comparison_value=1,
                        explanation=f"BOQ item_code '{item_code}' appears {len(items)} times within {fname} [{sec}].",
                        suggested_officer_action=self.config.suggested_action,
                    )
                )

        # Tier 2: Description/unit/rate or fuzzy > 0.95 within same document/section -> Advisory
        by_scope: dict[tuple[str, str], list[tuple]] = defaultdict(list)
        for item, fname, sec, desc_norm in eligible:
            by_scope[(fname, sec)].append((item, desc_norm))

        seen_pairs: set[tuple[str, str]] = set()
        for (fname, sec), scoped in by_scope.items():
            for i in range(len(scoped)):
                it_a, desc_a = scoped[i]
                unit_a = (it_a.unit or "").lower().strip()
                for j in range(i + 1, len(scoped)):
                    it_b, desc_b = scoped[j]
                    if it_a.boq_id == it_b.boq_id:
                        continue
                    pair_key = (min(it_a.boq_id, it_b.boq_id), max(it_a.boq_id, it_b.boq_id))
                    if pair_key in seen_pairs:
                        continue
                    unit_b = (it_b.unit or "").lower().strip()
                    if unit_a != unit_b or it_a.rate != it_b.rate:
                        continue
                    sim = 1.0 if desc_a == desc_b else SequenceMatcher(None, desc_a, desc_b).ratio()
                    if sim > self.fuzzy_threshold:
                        seen_pairs.add(pair_key)
                        findings.append(
                            self.make_finding(
                                finding_id=f"BQ002_{it_a.boq_id}_{it_b.boq_id}",
                                verification_status=VerificationStatus.UNVERIFIED,
                                severity=self.metadata.severity,
                                source_documents=it_a.source_refs + it_b.source_refs,
                                extracted_value={
                                    "file_name": fname,
                                    "section": sec,
                                    "description_a": it_a.item_description,
                                    "description_b": it_b.item_description,
                                    "similarity_score": round(sim, 4),
                                    "rate": it_a.rate,
                                },
                                comparison_value=1,
                                explanation=(
                                    f"Potential duplicate BOQ item (similarity={sim:.4f}) within {fname} [{sec}]: "
                                    f"'{it_a.item_description[:50]}'."
                                ),
                                suggested_officer_action=self.config.suggested_action,
                            )
                        )
        return RuleExecutionResult(status="executed", findings=findings)


class Bq003BoqVsScheduleQuantityRule(ValidationRule):
    """BQ003: Compare BOQ structure/length quantities against normalized schedules when mapped."""

    def __init__(self, config: RuleConfig | None = None) -> None:
        cfg = self.init_from_config("BQ003", config)
        if cfg.tolerance is None:
            raise ValueError("BQ003 RuleConfig must define a tolerance.")
        self.tolerance_km = float(cfg.tolerance.value)

    def evaluate(self, context: ValidationContext) -> RuleExecutionResult:
        if not self.config.enabled:
            return RuleExecutionResult(status="skipped", skip_reason="Rule disabled in configuration.")
        # Check if any BOQ item explicitly carries unit='km' or 'nos' mapped to total highway length or structure counts
        km_items = [
            b for b in context.boq_items
            if b.unit and b.unit.lower() in ("km", "kms") and b.quantity is not None
            and "total" in b.item_description.lower() and "length" in b.item_description.lower()
        ]
        if not km_items or not context.tcs_segments:
            return RuleExecutionResult(
                status="skipped",
                skip_reason="No unambiguous BOQ total-length or per-structure-count items mapped to Schedule B/TCS quantities (RECAP/lump-sum items excluded).",
            )
        if len(km_items) > 1:
            ids = ", ".join(b.boq_id for b in km_items[:5])
            return RuleExecutionResult(
                status="skipped",
                skip_reason=f"Ambiguous BOQ-to-TCS total-length mapping: {len(km_items)} competing candidates ({ids}).",
            )

        tcs_km = round(sum(s.length_m for s in context.tcs_segments) / 1000.0, 3)
        findings: list[ValidationFinding] = []
        for item in km_items:
            if abs(item.quantity - tcs_km) > self.tolerance_km:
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
