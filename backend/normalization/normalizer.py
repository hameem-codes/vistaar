"""Normalizers for TCS segments, structures, BOQ items, and project alignment."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re

from backend.extraction import load_manifest
from backend.extraction.models import ContentType
from backend.normalization.chainage import (
    build_chainage_reference,
    parse_chainage_to_metres,
)
from backend.normalization.models import (
    BoqItem,
    ChainageSystem,
    DocumentReference,
    NormalizationSummary,
    ProjectAlignment,
    RoadContext,
    StructureEntity,
    StructureLifecycle,
    TcsSegment,
)
from backend.provenance.models import SourceLocator

_SPAN_RE = re.compile(r"(\d+)\s*[xX×]\s*(\d+(?:\.\d+)?)")
_CHAINAGE_SEARCH_RE = re.compile(r"\b\d{2,3}\+\d{3}(?:\.\d+)?\b")

_STRUCTURE_TYPE_ALIASES: dict[str, str] = {
    "mjb": "MJB",
    "major bridge": "MJB",
    "mnb": "MNB",
    "minor bridge": "MNB",
    "lvup": "LVUP",
    "vup": "VUP",
    "pup": "PUP",
    "cup": "PUP",
    "flyover": "FLYOVER",
    "rob": "ROB",
    "box culvert": "BOX_CULVERT",
    "box type": "BOX_CULVERT",
    "b.c": "BOX_CULVERT",
    "bc": "BOX_CULVERT",
    "hpc": "PIPE_CULVERT",
    "pipe culvert": "PIPE_CULVERT",
    "p.c": "PIPE_CULVERT",
    "slab culvert": "SLAB_CULVERT",
}


def normalize_structure_type(raw_type: str) -> str:
    """Map raw structure type strings to canonical codes without losing raw_type."""
    cleaned = re.sub(r"\s+", " ", raw_type.strip().lower())
    for key, canonical in _STRUCTURE_TYPE_ALIASES.items():
        if key == cleaned or key in cleaned:
            return canonical
    return "OTHER"


def parse_span_dimensions(dim_raw: str | None) -> tuple[int | None, float | None, str]:
    """Extract (span_count, span_length_m, canonical_dim_key) from dimension text."""
    if not dim_raw:
        return None, None, ""
    cleaned = dim_raw.strip()
    m = _SPAN_RE.search(cleaned)
    if m:
        cnt = int(m.group(1))
        ln = float(m.group(2))
        ln_str = f"{ln:g}"
        return cnt, ln, f"{cnt}x{ln_str}"
    return None, None, re.sub(r"\s+", "", cleaned.lower())


def _extract_structure_name(payload: object) -> str | None:
    if isinstance(payload, dict):
        for key in ("structure_name", "name"):
            val = payload.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def _to_doc_ref(rec: dict) -> DocumentReference:
    return DocumentReference(
        document_id=rec["document_id"],
        file_name=rec["file_name"],
        relative_path=rec["relative_path"],
        file_format=rec["file_format"],
        reference=rec["reference"],
        source_locator=SourceLocator.model_validate(rec["source_locator"]),
        document_version_hash=rec.get("document_version_hash"),
        extraction_method=rec.get("extraction_method"),
        tool_version=rec.get("tool_version"),
        extracted_at_utc=rec.get("extracted_at_utc"),
        confidence=rec.get("confidence"),
        confidence_source=rec.get("confidence_source"),
    )


def _to_float(val: object) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace(",", "").replace("Rs.", "").strip()
    if not s or s.startswith("#"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _extract_structures_from_schedule_a(rec: dict) -> list[StructureEntity]:
    """Extract existing structures from Schedule A PDF tables."""
    rows: list[list[str | None]] = rec["content"]
    if len(rows) < 2:
        return []
    header_blob = " ".join(str(c or "") for r in rows[:2] for c in r).lower()
    if "chainage" not in header_blob:
        return []

    is_culvert = "culvert" in header_blob
    is_bridge = ("span" in header_blob and ("deck width" in header_blob or "river" in header_blob or "super" in header_blob))
    if not (is_culvert or is_bridge):
        return []

    doc_ref = _to_doc_ref(rec)
    entities: list[StructureEntity] = []
    for r_idx, row in enumerate(rows[1:], 2):
        cells = [str(c).replace("\n", " ").strip() if c is not None else "" for c in row]
        if not any(cells) or any(c.lower() == "nil" for c in cells):
            continue
        ch_tok = next((c for c in cells if _CHAINAGE_SEARCH_RE.search(c)), None)
        if not ch_tok:
            continue
        ch_match = _CHAINAGE_SEARCH_RE.search(ch_tok).group(0)

        if is_culvert:
            raw_type = next((c for c in cells if "culvert" in c.lower()), "Culvert")
            nos = next((c for c in cells[3:5] if c.isdigit()), None) if len(cells) >= 5 else None
            dia = next((c for c in cells[4:6] if re.match(r"^\d+(?:\.\d+)?$", c)), None) if len(cells) >= 6 else None
            dim_raw = f"{nos}x{dia}" if nos and dia else " ".join(cells[3:5]).strip()
        else:
            raw_type = "Major Bridge" if "river" in header_blob else (
                next((c for c in cells if "type" in c.lower() or "box" in c.lower() or "rcc" in c.lower() or "psc" in c.lower()), "Minor Bridge")
            )
            dim_raw = next((c for c in cells if _SPAN_RE.search(c)), "")

        norm_type = normalize_structure_type(raw_type)
        if norm_type == "OTHER" and not is_culvert:
            norm_type = "MJB" if "river" in header_blob else "MNB"
        span_cnt, span_len, dim_key = parse_span_dimensions(dim_raw)
        ch_ref = build_chainage_reference(
            ch_match,
            doc_ref,
            chainage_system=ChainageSystem.EXISTING,
            road_context=RoadContext.MAIN_CARRIAGEWAY,
        )
        entities.append(
            StructureEntity(
                structure_id=f"schA_{doc_ref.document_id}_p{doc_ref.source_locator.page}_t{doc_ref.source_locator.table_index}_r{r_idx}",
                normalized_type=norm_type,
                raw_type=raw_type,
                chainage=ch_ref,
                dimensions_raw=dim_raw or None,
                span_count=span_cnt,
                span_length_m=span_len,
                lifecycle=StructureLifecycle.EXISTING,
                canonical_key=f"{norm_type}|{ch_ref.normalized_metres}|{dim_key}" if ch_ref.normalized_metres is not None else None,
                source_refs=[doc_ref],
            )
        )
    return entities


def _infer_schedule_b_page_type(page_num: int | None, table_idx: int | None, page_text: str) -> str | None:
    """Infer structure type from Schedule B page headings first, falling back to page-number heuristics."""
    lower = page_text.lower()
    if "pipe culvert" in lower and "box culvert" not in lower:
        return "Pipe Culvert"
    if "box culvert" in lower and "pipe culvert" not in lower:
        return "Box Culvert"
    if "major bridges" in lower and "minor bridges" not in lower:
        return "Major Bridge"
    if "minor bridges" in lower and "major bridges" not in lower:
        return "Minor Bridge"
    for kw, label in [("flyover", "FLYOVER"), ("lvup", "LVUP"), ("svup", "SVUP"), ("vup", "VUP"), ("pup", "PUP")]:
        if kw in lower:
            return label
    if page_num == 11:
        return "VUP" if table_idx == 1 else "LVUP"
    if page_num == 12:
        return "LVUP" if table_idx == 1 else "SVUP"
    if page_num == 13:
        return "PUP" if table_idx == 1 else "FLYOVER"
    if page_num == 14 and table_idx == 1:
        return "FLYOVER"
    return None


def _extract_structures_from_schedule_b(rec: dict, page_text: str = "") -> list[StructureEntity]:
    """Extract proposed structures from Schedule B PDF tables."""
    rows: list[list[str | None]] = rec["content"]
    if len(rows) < 2:
        return []
    header_blob = " ".join(str(c or "") for r in rows[:4] for c in r).lower()
    if "chainage" not in header_blob:
        return []

    # Skip TCS schedule tables (handled separately) and non-structure tables
    if "tcs no" in header_blob or "median drain" in header_blob or "service road" in header_blob:
        return []

    is_bridge_or_gs = "clear span" in header_blob or ("super" in header_blob and "skew" in header_blob)
    is_culvert = ("span" in header_blob or "culvert" in header_blob or "dia" in header_blob) and (
        "culvert" in header_blob or "span arrangement" in header_blob or "proposed" in header_blob
    )
    if not (is_bridge_or_gs or is_culvert):
        return []

    doc_ref = _to_doc_ref(rec)
    pg_type = _infer_schedule_b_page_type(doc_ref.source_locator.page, doc_ref.source_locator.table_index, page_text)
    entities: list[StructureEntity] = []
    for r_idx, row in enumerate(rows[1:], 2):
        cells = [str(c).replace("\n", " ").strip() if c is not None else "" for c in row]
        if not any(cells) or any(c.lower() == "nil" for c in cells):
            continue
        ch_tok = next((c for c in cells if _CHAINAGE_SEARCH_RE.search(c)), None)
        if not ch_tok:
            continue
        ch_match = _CHAINAGE_SEARCH_RE.search(ch_tok).group(0)

        dim_cell = next((c for c in cells if _SPAN_RE.search(c)), "")
        row_blob = " ".join(cells).lower()
        if "pipe culvert" in row_blob or "hpc" in row_blob:
            raw_type = "Pipe Culvert"
        elif "box culvert" in row_blob or "box" in row_blob:
            raw_type = "Box Culvert"
        elif "major bridge" in row_blob or "mjb" in row_blob:
            raw_type = "Major Bridge"
        elif "minor bridge" in row_blob or "mnb" in row_blob:
            raw_type = "Minor Bridge"
        elif any(k in row_blob for k in ("lvup", "vup", "svup", "pup", "flyover")):
            raw_type = next(
                c for c in cells if any(k in c.lower() for k in ("lvup", "vup", "svup", "pup", "flyover"))
            )
        elif pg_type is not None:
            raw_type = pg_type
        else:
            raw_type = "Bridge/GradeSeparator"

        norm_type = normalize_structure_type(raw_type)
        span_cnt, span_len, dim_key = parse_span_dimensions(dim_cell)
        ch_ref = build_chainage_reference(
            ch_match,
            doc_ref,
            chainage_system=ChainageSystem.DESIGN,
            road_context=RoadContext.MAIN_CARRIAGEWAY,
        )
        entities.append(
            StructureEntity(
                structure_id=f"schB_{doc_ref.document_id}_p{doc_ref.source_locator.page}_t{doc_ref.source_locator.table_index}_r{r_idx}",
                normalized_type=norm_type,
                raw_type=raw_type,
                chainage=ch_ref,
                dimensions_raw=dim_cell or None,
                span_count=span_cnt,
                span_length_m=span_len,
                lifecycle=StructureLifecycle.PROPOSED,
                canonical_key=f"{norm_type}|{ch_ref.normalized_metres}|{dim_key}" if ch_ref.normalized_metres is not None else None,
                source_refs=[doc_ref],
            )
        )
    return entities


def run_normalization(processed_data_dir: Path) -> dict[str, object]:
    """Normalize Phase 2 JSONL records into canonical engineering entities."""
    resolved = processed_data_dir.resolve()
    manifest = load_manifest(resolved)

    tcs_raw: list[TcsSegment] = []
    tcs_by_key: dict[str, TcsSegment] = {}
    pp_raw_structs: list[StructureEntity] = []
    pp_by_key: dict[str, StructureEntity] = {}
    sch_a_structs: list[StructureEntity] = []
    sch_b_structs: list[StructureEntity] = []
    boq_items: list[BoqItem] = []

    kmz_placemarks = 0
    kmz_refs: list[DocumentReference] = []
    all_page_texts: list[str] = []

    for _doc_id, meta in manifest.items():
        jsonl_path = meta.output_jsonl_path
        if not jsonl_path or not Path(jsonl_path).exists():
            continue

        fname = meta.file_name
        page_texts: dict[int, str] = {}
        with Path(jsonl_path).open("r", encoding="utf-8") as fh:
            for line in fh:
                rec = json.loads(line)
                ctype = rec["content_type"]

                if ctype == ContentType.PAGE_TEXT.value:
                    pg = rec["source_locator"].get("page")
                    if pg is not None:
                        page_texts[pg] = rec["content"]
                    all_page_texts.append(rec["content"])

                elif ctype == ContentType.PLACEMARK.value:
                    kmz_placemarks += 1
                    if len(kmz_refs) < 2:
                        kmz_refs.append(_to_doc_ref(rec))

                elif ctype == ContentType.ENGINEERING_CANDIDATE.value:
                    c = rec["content"]
                    doc_ref = _to_doc_ref(rec)

                    if "tcs_reference" in c:
                        # TCS segments in TCS Schedule & Schedule B are main carriageway design chainages
                        s_ref = build_chainage_reference(
                            c["start_chainage"],
                            doc_ref,
                            chainage_system=ChainageSystem.DESIGN,
                            road_context=RoadContext.MAIN_CARRIAGEWAY,
                        )
                        e_ref = build_chainage_reference(
                            c["end_chainage"],
                            doc_ref,
                            chainage_system=ChainageSystem.DESIGN,
                            road_context=RoadContext.MAIN_CARRIAGEWAY,
                        )
                        key = f"{s_ref.normalized_metres}|{e_ref.normalized_metres}|{c['segment_length_m']}|{c['tcs_reference']}"
                        seg = TcsSegment(
                            segment_id=f"tcs_{len(tcs_raw) + 1}",
                            sr_no=c.get("sr_no"),
                            start_chainage=s_ref,
                            end_chainage=e_ref,
                            length_m=int(c["segment_length_m"]),
                            tcs_reference=c["tcs_reference"],
                            road_context=RoadContext.MAIN_CARRIAGEWAY,
                            canonical_key=key,
                            source_refs=[doc_ref],
                        )
                        tcs_raw.append(seg)
                        if key in tcs_by_key:
                            existing = tcs_by_key[key]
                            existing.is_duplicate_representation = True
                            existing.source_refs.append(doc_ref)
                        else:
                            tcs_by_key[key] = seg.model_copy(deep=True)

                    elif "structure_chainage" in c:
                        raw_type = c["structure_type"]
                        norm_type = normalize_structure_type(raw_type)
                        dim_raw = c.get("structure_dimensions")
                        span_cnt, span_len, dim_key = parse_span_dimensions(dim_raw)
                        ch_ref = build_chainage_reference(
                            c["structure_chainage"],
                            doc_ref,
                            chainage_system=ChainageSystem.DESIGN,
                            road_context=RoadContext.MAIN_CARRIAGEWAY,
                        )
                        key = f"{norm_type}|{ch_ref.normalized_metres}|{dim_key}"
                        st = StructureEntity(
                            structure_id=f"pp_{len(pp_raw_structs) + 1}",
                            normalized_type=norm_type,
                            raw_type=raw_type,
                            structure_name=_extract_structure_name(content),
                            chainage=ch_ref,
                            dimensions_raw=dim_raw,
                            span_count=span_cnt,
                            span_length_m=span_len,
                            lifecycle=StructureLifecycle.PROPOSED,
                            canonical_key=key,
                            source_refs=[doc_ref],
                        )
                        pp_raw_structs.append(st)
                        if key in pp_by_key:
                            existing_st = pp_by_key[key]
                            existing_st.duplicate_occurrence_count += 1
                            existing_st.source_refs.append(doc_ref)
                        else:
                            pp_by_key[key] = st.model_copy(deep=True)

                    elif "boq_item_description" in c:
                        boq_items.append(
                            BoqItem(
                                boq_id=f"boq_{len(boq_items) + 1}",
                                item_description=c["boq_item_description"],
                                quantity=_to_float(c.get("quantity")),
                                unit=str(c["unit"]).strip() if c.get("unit") is not None else None,
                                rate=_to_float(c.get("rate")),
                                amount=_to_float(c.get("amount")),
                                section_name=doc_ref.source_locator.sheet,
                                source_refs=[doc_ref],
                            )
                        )

                elif ctype == ContentType.TABLE.value:
                    fname_lower = fname.lower()
                    if "schedule a" in fname_lower or "schedule_a" in fname_lower:
                        sch_a_structs.extend(_extract_structures_from_schedule_a(rec))
                    elif "schedule b" in fname_lower or "schedule_b" in fname_lower:
                        pg = rec["source_locator"].get("page")
                        sch_b_structs.extend(_extract_structures_from_schedule_b(rec, page_texts.get(pg, "")))

    tcs_unique = list(tcs_by_key.values())
    pp_unique = list(pp_by_key.values())

    design_starts = [s.start_chainage.normalized_metres for s in tcs_unique if s.start_chainage.normalized_metres is not None]
    design_ends = [s.end_chainage.normalized_metres for s in tcs_unique if s.end_chainage.normalized_metres is not None]
    d_start = min(design_starts) if design_starts else None
    d_end = max(design_ends) if design_ends else None

    existing_vals = [s.chainage.normalized_metres for s in sch_a_structs if s.chainage.normalized_metres is not None]
    e_start = min(existing_vals) if existing_vals else None
    e_end = max(existing_vals) if existing_vals else None

    hw_match = None
    for txt in all_page_texts:
        m = re.search(r"\b(NH-\d+[A-Z]*|SH-\d+[A-Z]*)\b", txt)
        if m:
            hw_match = m.group(1)
            break

    all_struct_vals = [
        s.chainage.normalized_metres
        for s in (pp_unique + sch_a_structs + sch_b_structs)
        if s.chainage.normalized_metres is not None
    ]
    struct_min = min(all_struct_vals) if all_struct_vals else None
    struct_max = max(all_struct_vals) if all_struct_vals else None

    alignment = ProjectAlignment(
        project_name="Unresolved Project",
        highway_number=hw_match or "UNRESOLVED",
        design_start_chainage_m=d_start,
        design_end_chainage_m=d_end,
        design_length_m=(d_end - d_start) if (d_start is not None and d_end is not None) else None,
        existing_start_chainage_m=e_start,
        existing_end_chainage_m=e_end,
        existing_length_m=(e_end - e_start) if (e_start is not None and e_end is not None) else None,
        corridor_start_chainage_m=None,
        corridor_end_chainage_m=None,
        structure_chainage_min_m=struct_min,
        structure_chainage_max_m=struct_max,
        alignment_chainage_min_m=d_start,
        alignment_chainage_max_m=d_end,
        chainage_provenance={
            "structure_range": "observed_from_structures",
            "alignment_range": "derived_from_tcs",
            "corridor_range": "unresolved",
        },
        kmz_placemark_count=kmz_placemarks,
        source_refs=kmz_refs,
    )

    all_structs_raw = pp_raw_structs + sch_a_structs + sch_b_structs
    all_structs_unique = pp_unique + sch_a_structs + sch_b_structs
    ambig_count = sum(1 for st in all_structs_unique if st.chainage.is_ambiguous)
    unparseable_count = sum(1 for st in all_structs_unique if st.chainage.normalized_metres is None)

    summary = NormalizationSummary(
        normalized_at_utc=datetime.now(timezone.utc),
        project_alignment=alignment,
        tcs_segments_raw_count=len(tcs_raw),
        tcs_segments_unique_count=len(tcs_unique),
        structures_raw_count=len(all_structs_raw),
        structures_unique_count=len(all_structs_unique),
        boq_items_count=len(boq_items),
        ambiguous_context_count=ambig_count,
        unparseable_chainage_count=unparseable_count,
    )

    norm_dir = resolved / "normalized"
    norm_dir.mkdir(parents=True, exist_ok=True)
    (norm_dir / "summary.json").write_text(summary.model_dump_json(indent=2), encoding="utf-8")
    (norm_dir / "tcs_segments.json").write_text(
        json.dumps([s.model_dump(mode="json") for s in tcs_unique], indent=2), encoding="utf-8"
    )
    (norm_dir / "structures_plan_profile.json").write_text(
        json.dumps([s.model_dump(mode="json") for s in pp_unique], indent=2), encoding="utf-8"
    )
    (norm_dir / "structures_schedule_a.json").write_text(
        json.dumps([s.model_dump(mode="json") for s in sch_a_structs], indent=2), encoding="utf-8"
    )
    (norm_dir / "structures_schedule_b.json").write_text(
        json.dumps([s.model_dump(mode="json") for s in sch_b_structs], indent=2), encoding="utf-8"
    )
    (norm_dir / "boq_items.json").write_text(
        json.dumps([b.model_dump(mode="json") for b in boq_items], indent=2), encoding="utf-8"
    )

    return {
        "summary": summary,
        "tcs_raw": tcs_raw,
        "tcs_unique": tcs_unique,
        "pp_raw": pp_raw_structs,
        "pp_unique": pp_unique,
        "sch_a_structs": sch_a_structs,
        "sch_b_structs": sch_b_structs,
        "boq_items": boq_items,
    }
