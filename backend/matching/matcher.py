"""Deterministic entity matching and duplicate reconciliation engine."""

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from backend.matching.models import (
    EntityMatch,
    MatchClassification,
    MatchingReport,
)
from backend.normalization.models import (
    RoadContext,
    StructureEntity,
    TcsSegment,
)


def match_tcs_segments(tcs_unique: list[TcsSegment]) -> tuple[list[EntityMatch], dict[str, int | bool | str]]:
    """Reconcile TCS segments across TCS Schedule and Schedule B."""
    matches: list[EntityMatch] = []
    exact_dups = 0
    single_source = 0

    for seg in tcs_unique:
        docs = {ref.file_name for ref in seg.source_refs}
        if len(docs) >= 2 and seg.is_duplicate_representation:
            exact_dups += 1
            matches.append(
                EntityMatch(
                    match_id=f"match_tcs_{seg.canonical_key}",
                    entity_kind="tcs_segment",
                    classification=MatchClassification.EXACT_MATCH,
                    left_entity_id=seg.segment_id,
                    right_entity_id=seg.segment_id,
                    left_summary=f"{seg.start_chainage.raw_value}–{seg.end_chainage.raw_value} ({seg.length_m}m) {seg.tcs_reference}",
                    right_summary=f"{seg.start_chainage.raw_value}–{seg.end_chainage.raw_value} ({seg.length_m}m) {seg.tcs_reference}",
                    left_sources=[r for r in seg.source_refs if "TCS Schedule" in r.file_name],
                    right_sources=[r for r in seg.source_refs if "Schedule B" in r.file_name],
                    normalized_chainage_diff_m=0,
                    match_reasons=[
                        "Exact match on start_chainage_m, end_chainage_m, length_m, and tcs_reference",
                        "Duplicate source representation across TCS Schedule and Schedule B",
                    ],
                )
            )
        else:
            single_source += 1
            matches.append(
                EntityMatch(
                    match_id=f"match_tcs_{seg.canonical_key}",
                    entity_kind="tcs_segment",
                    classification=MatchClassification.UNMATCHED,
                    left_entity_id=seg.segment_id,
                    left_summary=f"{seg.start_chainage.raw_value}–{seg.end_chainage.raw_value} ({seg.length_m}m) {seg.tcs_reference}",
                    left_sources=seg.source_refs,
                    ambiguity_reasons=["Present in only one source document"],
                )
            )

    summary = {
        "unique_segments": len(tcs_unique),
        "exact_duplicate_across_tcs_schedule_and_schedule_b": exact_dups,
        "single_source_only": single_source,
        "all_segments_reconciled": single_source == 0 and exact_dups == len(tcs_unique),
    }
    return matches, summary


def _dims_compatible(a: StructureEntity, b: StructureEntity) -> tuple[bool, bool]:
    """Return (exact_dim_match, compatible_dim_match) using compound-span totals when parseable."""
    from backend.validation.rules.cross_doc_rules import parse_compound_span_total_m

    a_compound = parse_compound_span_total_m(a.dimensions_raw)
    b_compound = parse_compound_span_total_m(b.dimensions_raw)
    if a_compound is not None and b_compound is not None:
        exact = abs(a_compound[1] - b_compound[1]) < 0.05
        return exact, exact

    if a.span_count is not None and b.span_count is not None and a.span_length_m is not None and b.span_length_m is not None:
        exact = (a.span_count == b.span_count) and (abs(a.span_length_m - b.span_length_m) < 0.05)
        return exact, exact
    return False, (a.span_count is None or b.span_count is None)


def match_structures_deterministic(
    left_structs: list[StructureEntity],
    right_structs: list[StructureEntity],
    *,
    chainage_tolerance_m: int = 25,
) -> tuple[list[EntityMatch], dict[str, int | str]]:
    """Deterministically match structures sharing chainage_system and road_context.

    Never silently merges ambiguous matches or distinct chainage systems.
    """
    matches: list[EntityMatch] = []
    matched_right_ids: set[str] = set()

    for left in left_structs:
        lm = left.chainage.normalized_metres
        if lm is None or left.chainage.road_context == RoadContext.AMBIGUOUS:
            matches.append(
                EntityMatch(
                    match_id=f"match_st_{left.structure_id}",
                    entity_kind="structure",
                    classification=MatchClassification.AMBIGUOUS_MATCH,
                    left_entity_id=left.structure_id,
                    left_summary=f"{left.normalized_type} @ {left.chainage.raw_value} ({left.dimensions_raw or 'no dim'})",
                    left_sources=left.source_refs,
                    ambiguity_reasons=[
                        left.chainage.ambiguity_reason or "Unparseable chainage or ambiguous road context"
                    ],
                )
            )
            continue

        # Filter strictly by same chainage_system, compatible road_context, and same normalized_type
        candidates: list[tuple[StructureEntity, int, bool, bool]] = []
        for right in right_structs:
            if right.chainage.chainage_system != left.chainage.chainage_system:
                continue
            if right.chainage.road_context != left.chainage.road_context:
                continue
            if right.normalized_type != left.normalized_type:
                continue
            rm = right.chainage.normalized_metres
            if rm is None:
                continue
            diff = abs(lm - rm)
            if diff <= chainage_tolerance_m:
                dim_exact, dim_compat = _dims_compatible(left, right)
                candidates.append((right, diff, dim_exact, dim_compat))

        if not candidates:
            matches.append(
                EntityMatch(
                    match_id=f"match_st_{left.structure_id}",
                    entity_kind="structure",
                    classification=MatchClassification.UNMATCHED,
                    left_entity_id=left.structure_id,
                    left_summary=f"{left.normalized_type} @ {left.chainage.raw_value} ({left.dimensions_raw or 'no dim'})",
                    left_sources=left.source_refs,
                    ambiguity_reasons=["No matching structure in target dataset within tolerance and same context"],
                )
            )
            continue

        exact_cands = [c for c in candidates if c[1] == 0 and c[2]]
        if len(exact_cands) == 1:
            right, diff, _, _ = exact_cands[0]
            matched_right_ids.add(right.structure_id)
            matches.append(
                EntityMatch(
                    match_id=f"match_st_{left.structure_id}",
                    entity_kind="structure",
                    classification=MatchClassification.EXACT_MATCH,
                    left_entity_id=left.structure_id,
                    right_entity_id=right.structure_id,
                    left_summary=f"{left.normalized_type} @ {left.chainage.raw_value} ({left.dimensions_raw or ''})",
                    right_summary=f"{right.normalized_type} @ {right.chainage.raw_value} ({right.dimensions_raw or ''})",
                    left_sources=left.source_refs,
                    right_sources=right.source_refs,
                    normalized_chainage_diff_m=0,
                    match_reasons=["Exact match on structure_type, chainage_m, chainage_system, road_context, and span dimensions"],
                )
            )
            continue

        compat_cands = [c for c in candidates if c[3]]
        if len(compat_cands) == 1 and len(candidates) == 1:
            right, diff, dim_exact, _ = compat_cands[0]
            matched_right_ids.add(right.structure_id)
            reasons = [
                f"Same structure_type ({left.normalized_type}), chainage_system, and road_context",
                f"Chainage delta = {diff} m (<= {chainage_tolerance_m} m)",
            ]
            if dim_exact:
                reasons.append("Exact span dimensions match")
            else:
                reasons.append("Span dimensions missing on one side (not contradicted)")
            matches.append(
                EntityMatch(
                    match_id=f"match_st_{left.structure_id}",
                    entity_kind="structure",
                    classification=MatchClassification.PROBABLE_MATCH,
                    left_entity_id=left.structure_id,
                    right_entity_id=right.structure_id,
                    left_summary=f"{left.normalized_type} @ {left.chainage.raw_value} ({left.dimensions_raw or ''})",
                    right_summary=f"{right.normalized_type} @ {right.chainage.raw_value} ({right.dimensions_raw or ''})",
                    left_sources=left.source_refs,
                    right_sources=right.source_refs,
                    normalized_chainage_diff_m=diff,
                    match_reasons=reasons,
                )
            )
        else:
            ambig_reasons = []
            if len(candidates) > 1:
                ambig_reasons.append(f"{len(candidates)} candidate structures within {chainage_tolerance_m} m")
            if not compat_cands:
                ambig_reasons.append("Span dimensions conflict with nearby candidate(s)")
            matches.append(
                EntityMatch(
                    match_id=f"match_st_{left.structure_id}",
                    entity_kind="structure",
                    classification=MatchClassification.AMBIGUOUS_MATCH,
                    left_entity_id=left.structure_id,
                    left_summary=f"{left.normalized_type} @ {left.chainage.raw_value} ({left.dimensions_raw or ''})",
                    left_sources=left.source_refs,
                    right_sources=[ref for c in candidates for ref in c[0].source_refs],
                    ambiguity_reasons=ambig_reasons,
                )
            )

    summary = {
        "left_structures_evaluated": len(left_structs),
        "right_structures_available": len(right_structs),
        "right_structures_matched": len(matched_right_ids),
        "right_structures_unmatched": len(right_structs) - len(matched_right_ids),
    }
    return matches, summary


def run_matching(
    processed_data_dir: Path,
    tcs_unique: list[TcsSegment],
    pp_unique: list[StructureEntity],
    sch_b_structs: list[StructureEntity],
) -> MatchingReport:
    """Run deterministic entity matching and persist matching_report.json."""
    tcs_matches, tcs_rec = match_tcs_segments(tcs_unique)
    st_matches, st_rec = match_structures_deterministic(pp_unique, sch_b_structs)

    all_matches = tcs_matches + st_matches
    counts = dict(sorted(Counter(m.classification.value for m in all_matches).items()))

    report = MatchingReport(
        matched_at_utc=datetime.now(timezone.utc),
        total_matches_evaluated=len(all_matches),
        counts_by_classification=counts,
        tcs_reconciliation=tcs_rec,
        structure_reconciliation=st_rec,
        matches=all_matches,
    )

    out_dir = processed_data_dir.resolve() / "normalized"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "matching_report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
