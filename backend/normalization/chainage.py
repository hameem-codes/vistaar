"""Chainage parsing and row/block-level roadway context classification."""

import re

from backend.normalization.models import (
    ChainageReference,
    ChainageSystem,
    DocumentReference,
    RoadContext,
)

_PLUS_RE = re.compile(r"^(?:km\.?\s*)?(\d{1,3})\+(\d{3})(?:\.(\d+))?$", re.IGNORECASE)
_SLASH_RE = re.compile(r"^(?:km\.?\s*)?(\d{1,3})/(\d{3})(?:\.(\d+))?$", re.IGNORECASE)
_METRES_RE = re.compile(r"^(\d{5,6})(?:\.(\d+))?$")
_DECIMAL_KM_RE = re.compile(r"^(?:km\.?\s*)?(\d{1,3}\.\d{1,4})\s*(?:km)?$", re.IGNORECASE)


def parse_chainage_to_metres(
    raw_value: str,
    *,
    allow_decimal_km: bool = False,
) -> tuple[int | None, str]:
    """Parse an explicit chainage string into integer metres.

    Supported formats:
    - `116+670` or `116+670.5` -> `plus_format`
    - `118/745` -> `slash_km`
    - `116670` (5-6 digits) -> `numeric_metres`
    - `116.670` (only when `allow_decimal_km=True`) -> `decimal_km`
    """
    cleaned = raw_value.strip()
    if not cleaned:
        return None, "unparseable"

    m = _PLUS_RE.match(cleaned)
    if m:
        km, metres, frac = m.groups()
        val = int(km) * 1000 + int(metres)
        if frac is not None:
            val = int(round(val + float(f"0.{frac}")))
        return val, "plus_format"

    m = _SLASH_RE.match(cleaned)
    if m:
        km, metres, frac = m.groups()
        val = int(km) * 1000 + int(metres)
        if frac is not None:
            val = int(round(val + float(f"0.{frac}")))
        return val, "slash_km"

    m = _METRES_RE.match(cleaned)
    if m:
        whole, frac = m.groups()
        val = int(whole)
        if frac is not None:
            val = int(round(val + float(f"0.{frac}")))
        return val, "numeric_metres"

    if allow_decimal_km:
        m = _DECIMAL_KM_RE.match(cleaned)
        if m:
            km_val = float(m.group(1))
            return int(round(km_val * 1000)), "decimal_km"

    return None, "unparseable"


def classify_local_road_context(
    local_text: str,
    *,
    default_context: RoadContext = RoadContext.UNSPECIFIED,
) -> tuple[RoadContext, bool, str | None]:
    """Classify roadway context from row/table/block text without silent merging.

    Detects conflicts (e.g. both service road and cross road in the same block)
    and marks them as AMBIGUOUS rather than forcing a single context.
    """
    lower = local_text.lower()
    signals: set[RoadContext] = set()

    if "nh-56" in lower or "nh 56" in lower or "cross road" in lower or "cross-road" in lower:
        signals.add(RoadContext.CROSS_ROAD)
    if "service road" in lower:
        signals.add(RoadContext.SERVICE_ROAD)
    if "slip road" in lower:
        signals.add(RoadContext.SLIP_ROAD)
    if "main carriageway" in lower or "mcw" in lower:
        signals.add(RoadContext.MAIN_CARRIAGEWAY)

    if len(signals) > 1:
        names = ", ".join(sorted(s.value for s in signals))
        return (
            RoadContext.AMBIGUOUS,
            True,
            f"Multiple roadway context signals in local text: {names}",
        )
    if len(signals) == 1:
        return next(iter(signals)), False, None

    if default_context == RoadContext.UNSPECIFIED:
        return RoadContext.UNSPECIFIED, True, "Roadway context not explicitly specified."
    return default_context, False, None


def build_chainage_reference(
    raw_value: str,
    source_ref: DocumentReference,
    *,
    chainage_system: ChainageSystem = ChainageSystem.UNKNOWN,
    road_context: RoadContext = RoadContext.UNSPECIFIED,
    is_ambiguous: bool = False,
    ambiguity_reason: str | None = None,
    allow_decimal_km: bool = False,
) -> ChainageReference:
    """Construct a normalized ChainageReference preserving raw input and provenance."""
    metres, fmt = parse_chainage_to_metres(raw_value, allow_decimal_km=allow_decimal_km)
    ambig = is_ambiguous or (metres is None)
    reason = ambiguity_reason
    if metres is None and reason is None:
        reason = f"Unable to parse chainage '{raw_value}'"
    return ChainageReference(
        raw_value=raw_value,
        normalized_metres=metres,
        chainage_format=fmt,
        chainage_system=chainage_system,
        road_context=road_context,
        is_ambiguous=ambig,
        ambiguity_reason=reason,
        source_ref=source_ref,
    )
