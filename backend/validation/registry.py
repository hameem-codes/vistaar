"""Configurable rule registry for Vistaar's validation engine."""

from backend.validation.base import ValidationRule


class RuleRegistry:
    """Ordered registry of deterministic validation rules."""

    def __init__(self) -> None:
        self._rules: dict[str, ValidationRule] = {}

    def register(self, rule: ValidationRule) -> None:
        """Register a ValidationRule instance by its unique rule_id."""
        rid = rule.metadata.rule_id
        if rid in self._rules:
            raise ValueError(f"Duplicate rule_id registered: {rid}")
        self._rules[rid] = rule

    def get(self, rule_id: str) -> ValidationRule | None:
        return self._rules.get(rule_id)

    def list_rules(self, enabled_ids: list[str] | None = None) -> list[ValidationRule]:
        """Return registered rules in priority order, optionally filtered by ID."""
        if enabled_ids is None:
            return list(self._rules.values())
        wanted = set(enabled_ids)
        return [r for rid, r in self._rules.items() if rid in wanted]
