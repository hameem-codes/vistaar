"""Deterministic entity matching and duplicate reconciliation engine."""

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from backend.matching.models import (
    CanonicalEntity,
    EntityConflict,
    EntityMatch,
    MatchClassification,
    MatchingReport,
    SourceClaim,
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


def _normalize_structure_name(name: str | None) -> str:
    """Normalize structure name by lowercasing, removing punctuation, and collapsing whitespace."""
    if not name:
        return ""
    import re
    cleaned = re.sub(r"[^\w\s]", " ", name.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _compute_match_score(
    diff_m: int,
    tolerance_m: int,
    left: StructureEntity,
    right: StructureEntity,
) -> tuple[float, dict[str, float | str | None]]:
    """Compute bounded [0.0, 1.0] heuristic match score and factor breakdown."""
    from difflib import SequenceMatcher

    type_score = 0.30 if left.normalized_type == right.normalized_type else 0.0
    prox_ratio = max(0.0, 1.0 - (diff_m / max(1, tolerance_m)))
    prox_score = round(0.35 * prox_ratio, 4)
    left_name = _normalize_structure_name(left.structure_name)
    right_name = _normalize_structure_name(right.structure_name)
    if left_name and right_name:
        name_sim = SequenceMatcher(None, left_name, right_name).ratio()
        name_score = round(0.15 * name_sim, 4)
    else:
        name_sim = None
        name_score = 0.0
    if left.dimensions_raw and right.dimensions_raw:
        dim_sim = SequenceMatcher(
            None, left.dimensions_raw.strip().lower(), right.dimensions_raw.strip().lower()
        ).ratio()
        dim_score = round(0.20 * dim_sim, 4)
    else:
        dim_sim = None
        dim_score = 0.0
    total = round(min(1.0, max(0.0, type_score + prox_score + name_score + dim_score)), 4)
    factors: dict[str, float | str | None] = {
        "type_compatibility": type_score,
        "chainage_proximity": prox_score,
        "name_similarity": name_score if name_sim is not None else "missing_name",
        "dimension_similarity": dim_score if dim_sim is not None else "missing_dimension",
        "effective_tolerance_m": float(tolerance_m),
    }
    return total, factors


def match_structures_deterministic(
    left_structs: list[StructureEntity],
    right_structs: list[StructureEntity],
    *,
    chainage_tolerance_m: int = 50,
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
            conflict_cands: list[tuple[StructureEntity, int]] = []
            for right in right_structs:
                if right.structure_id in matched_right_ids:
                    continue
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
                if diff > chainage_tolerance_m and _dims_compatible(left, right)[0]:
                    conflict_cands.append((right, diff))

            if conflict_cands:
                right, diff = min(conflict_cands, key=lambda c: c[1])
                matches.append(
                    EntityMatch(
                        match_id=f"match_st_{left.structure_id}",
                        entity_kind="structure",
                        classification=MatchClassification.CONFLICT,
                        left_entity_id=left.structure_id,
                        right_entity_id=right.structure_id,
                        left_summary=f"{left.normalized_type} @ {left.chainage.raw_value} ({left.dimensions_raw or 'no dim'})",
                        right_summary=f"{right.normalized_type} @ {right.chainage.raw_value} ({right.dimensions_raw or 'no dim'})",
                        left_sources=left.source_refs,
                        right_sources=right.source_refs,
                        normalized_chainage_diff_m=diff,
                        effective_tolerance_m=chainage_tolerance_m,
                        ambiguity_reasons=[
                            f"Chainage conflict: {left.chainage.raw_value} vs {right.chainage.raw_value} (diff {diff} m > {chainage_tolerance_m} m)"
                        ],
                    )
                )
                continue

            matches.append(
                EntityMatch(
                    match_id=f"match_st_{left.structure_id}",
                    entity_kind="structure",
                    classification=MatchClassification.UNMATCHED,
                    left_entity_id=left.structure_id,
                    left_summary=f"{left.normalized_type} @ {left.chainage.raw_value} ({left.dimensions_raw or 'no dim'})",
                    left_sources=left.source_refs,
                    effective_tolerance_m=chainage_tolerance_m,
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
                    effective_tolerance_m=chainage_tolerance_m,
                    match_score=_compute_match_score(0, chainage_tolerance_m, left, right)[0],
                    confidence_factors=_compute_match_score(0, chainage_tolerance_m, left, right)[1],
                    match_reasons=["Exact match on structure_type, chainage_m, chainage_system, road_context, and span dimensions"],
                )
            )
            continue

        compat_cands = [c for c in candidates if c[3]]
        if len(compat_cands) == 1 and len(candidates) == 1:
            right, diff, dim_exact, _ = compat_cands[0]
            left_name = _normalize_structure_name(left.structure_name)
            right_name = _normalize_structure_name(right.structure_name)
            if diff > 0 and left_name and right_name and left_name == right_name:
                matches.append(
                    EntityMatch(
                        match_id=f"match_st_{left.structure_id}",
                        entity_kind="structure",
                        classification=MatchClassification.CONFLICT,
                        left_entity_id=left.structure_id,
                        right_entity_id=right.structure_id,
                        left_summary=f"{left.normalized_type} @ {left.chainage.raw_value} ({left.dimensions_raw or ''})",
                        right_summary=f"{right.normalized_type} @ {right.chainage.raw_value} ({right.dimensions_raw or ''})",
                        left_sources=left.source_refs,
                        right_sources=right.source_refs,
                        normalized_chainage_diff_m=diff,
                        effective_tolerance_m=chainage_tolerance_m,
                        match_score=_compute_match_score(diff, chainage_tolerance_m, left, right)[0],
                        confidence_factors=_compute_match_score(diff, chainage_tolerance_m, left, right)[1],
                        ambiguity_reasons=[
                            f"Chainage conflict for '{left.structure_name}': {left.chainage.raw_value} vs {right.chainage.raw_value} (diff {diff} m)"
                        ],
                    )
                )
                continue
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
                    effective_tolerance_m=chainage_tolerance_m,
                    match_score=_compute_match_score(diff, chainage_tolerance_m, left, right)[0],
                    confidence_factors=_compute_match_score(diff, chainage_tolerance_m, left, right)[1],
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


def _to_source_claim(st: StructureEntity, source_category: str) -> SourceClaim:
    norm_name = _normalize_structure_name(st.structure_name)
    return SourceClaim(
        claim_id=st.structure_id,
        source_category=source_category,
        source_file=st.source_refs[0].file_name if st.source_refs else None,
        raw_name=st.structure_name,
        normalized_name=norm_name or None,
        raw_chainage=st.chainage.raw_value,
        canonical_chainage_m=st.chainage.normalized_metres,
        raw_dimensions=st.dimensions_raw,
        span_count=st.span_count,
        span_length_m=st.span_length_m,
        doc_ref=st.source_refs[0] if st.source_refs else None,
    )


def aggregate_canonical_entities(
    pp_structs: list[StructureEntity],
    sch_b_structs: list[StructureEntity],
    sch_a_structs: list[StructureEntity] | None = None,
    *,
    chainage_tolerance_m: int = 50,
    chainage_rounding_tolerance_m: int = 1,
) -> list[CanonicalEntity]:
    """Aggregate structure claims from Plan & Profile, Schedule B, and Schedule A."""
    tagged_sources: list[tuple[StructureEntity, str]] = (
        [(s, "plan_and_profile") for s in pp_structs]
        + [(s, "schedule_b") for s in sch_b_structs]
        + [(s, "schedule_a") for s in (sch_a_structs or [])]
    )

    clusters: list[list[tuple[StructureEntity, str, SourceClaim]]] = []
    ambiguous_entities: list[CanonicalEntity] = []

    for st, cat in tagged_sources:
        claim = _to_source_claim(st, cat)
        lm = st.chainage.normalized_metres
        if lm is None or st.chainage.road_context == RoadContext.AMBIGUOUS:
            ambiguous_entities.append(
                CanonicalEntity(
                    entity_id=f"ent_{cat}_{st.structure_id}",
                    entity_type=st.normalized_type,
                    canonical_chainage_m=lm,
                    source_references=list(st.source_refs),
                    match_rationale=[st.chainage.ambiguity_reason or "Unparseable chainage or ambiguous road context"],
                    conflict_status="ambiguous",
                    overall_status="ambiguous",
                    claims=[claim],
                )
            )
            continue

        matching_cluster_indices: list[int] = []
        for idx, cluster in enumerate(clusters):
            # Transitive merge protection: check against ALL members in cluster
            compatible_all = True
            for member_st, member_cat, _ in cluster:
                if member_cat == cat:
                    compatible_all = False
                    break
                if member_st.chainage.chainage_system != st.chainage.chainage_system:
                    compatible_all = False
                    break
                if member_st.chainage.road_context != st.chainage.road_context:
                    compatible_all = False
                    break
                if member_st.normalized_type != st.normalized_type:
                    compatible_all = False
                    break
                rm = member_st.chainage.normalized_metres
                if rm is None or abs(lm - rm) > chainage_tolerance_m:
                    compatible_all = False
                    break
                m_name = _normalize_structure_name(member_st.structure_name)
                s_name = _normalize_structure_name(st.structure_name)
                if m_name and s_name and m_name != s_name:
                    compatible_all = False
                    break
            if compatible_all:
                matching_cluster_indices.append(idx)

        if len(matching_cluster_indices) == 1:
            clusters[matching_cluster_indices[0]].append((st, cat, claim))
        elif len(matching_cluster_indices) > 1:
            alt_ids = [f"ent_{clusters[i][0][1]}_{clusters[i][0][0].structure_id}" for i in matching_cluster_indices]
            ambiguous_entities.append(
                CanonicalEntity(
                    entity_id=f"ent_{cat}_{st.structure_id}",
                    entity_type=st.normalized_type,
                    canonical_chainage_m=lm,
                    source_references=list(st.source_refs),
                    match_rationale=[f"Multiple plausible clusters ({len(alt_ids)}) within {chainage_tolerance_m} m"],
                    alternative_candidates=alt_ids,
                    conflict_status="ambiguous",
                    overall_status="ambiguous",
                    claims=[claim],
                )
            )
        else:
            clusters.append([(st, cat, claim)])

    entities: list[CanonicalEntity] = []
    for cluster in clusters:
        anchor_st, anchor_cat, _ = cluster[0]
        claims = [c for _, _, c in cluster]
        refs = [ref for st, _, _ in cluster for ref in st.source_refs]
        conflicts: list[EntityConflict] = []

        chainages = [c.canonical_chainage_m for c in claims if c.canonical_chainage_m is not None]
        if len(chainages) >= 2 and (max(chainages) - min(chainages)) > chainage_rounding_tolerance_m:
            delta = float(max(chainages) - min(chainages))
            conflicts.append(
                EntityConflict(
                    conflict_id=f"conf_ch_{anchor_st.structure_id}",
                    field="chainage",
                    claim_ids=[c.claim_id for c in claims],
                    status="unresolved",
                    description=f"Chainage differs by {int(delta)} m across linked claims (rounding tolerance {chainage_rounding_tolerance_m} m)",
                    difference=delta,
                    unit="m",
                )
            )

        dims = [(c.span_count, c.span_length_m) for c in claims if c.span_count is not None and c.span_length_m is not None]
        if len(dims) >= 2:
            base_cnt, base_len = dims[0]
            if any(cnt != base_cnt or abs(ln - base_len) >= 0.05 for cnt, ln in dims[1:]):
                conflicts.append(
                    EntityConflict(
                        conflict_id=f"conf_dim_{anchor_st.structure_id}",
                        field="dimensions",
                        claim_ids=[c.claim_id for c in claims],
                        status="unresolved",
                        description="Comparable span dimensions differ across linked claims",
                    )
                )

        status = "conflict" if conflicts else "resolved"
        entities.append(
            CanonicalEntity(
                entity_id=f"ent_{anchor_cat}_{anchor_st.structure_id}",
                entity_type=anchor_st.normalized_type,
                canonical_chainage_m=anchor_st.chainage.normalized_metres,
                source_references=refs,
                match_rationale=[f"Aggregated {len(claims)} source claim(s) within {chainage_tolerance_m} m window"],
                conflict_status=status,
                overall_status=status,
                claims=claims,
                conflicts=conflicts,
            )
        )

    return entities + ambiguous_entities


def build_canonical_entities(matches: list[EntityMatch]) -> list[CanonicalEntity]:
    """Build entity-centric CanonicalEntity records from match results."""
    entities: list[CanonicalEntity] = []
    for m in matches:
        conflict_status = (
            "conflict"
            if m.classification == MatchClassification.CONFLICT
            else ("ambiguous" if m.classification == MatchClassification.AMBIGUOUS_MATCH else "resolved")
        )
        entities.append(
            CanonicalEntity(
                entity_id=f"ent_{m.left_entity_id}",
                entity_type=m.entity_kind,
                canonical_chainage_m=None,
                source_references=list(m.left_sources) + list(m.right_sources),
                match_confidence=m.match_score,
                match_rationale=list(m.match_reasons) if m.match_reasons else list(m.ambiguity_reasons),
                alternative_candidates=list(m.candidate_alternatives),
                conflict_status=conflict_status,
            )
        )
    return entities


def run_matching(
    processed_data_dir: Path,
    tcs_unique: list[TcsSegment],
    pp_unique: list[StructureEntity],
    sch_b_structs: list[StructureEntity],
    sch_a_structs: list[StructureEntity] | None = None,
) -> MatchingReport:
    """Run deterministic entity matching and persist matching_report.json."""
    tcs_matches, tcs_rec = match_tcs_segments(tcs_unique)
    st_matches, st_rec = match_structures_deterministic(pp_unique, sch_b_structs)

    all_matches = tcs_matches + st_matches
    counts = dict(sorted(Counter(m.classification.value for m in all_matches).items()))
    aggregated_entities = aggregate_canonical_entities(pp_unique, sch_b_structs, sch_a_structs)

    report = MatchingReport(
        matched_at_utc=datetime.now(timezone.utc),
        total_matches_evaluated=len(all_matches),
        counts_by_classification=counts,
        tcs_reconciliation=tcs_rec,
        structure_reconciliation=st_rec,
        matches=all_matches,
        entities=aggregated_entities,
    )

    out_dir = processed_data_dir.resolve() / "normalized"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "matching_report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
