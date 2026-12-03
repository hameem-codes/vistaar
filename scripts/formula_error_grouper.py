"""Deterministic formula-error root-cause grouping engine (Task 03A)."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

from backend.config import Settings

CellKey = tuple[str, str, str]


def _stable_group_id(prefix: str, keys: list[CellKey]) -> str:
    payload = "|".join(f"{fn}::{sh}::{c}" for fn, sh, c in sorted(keys))
    digest = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:10]
    return f"{prefix}_{digest}"


def _has_cycle(nodes: list[CellKey], adj: dict[CellKey, set[CellKey]]) -> bool:
    state: dict[CellKey, int] = {}  # 0=unvisited, 1=visiting, 2=done

    def dfs(u: CellKey) -> bool:
        state[u] = 1
        for v in adj.get(u, ()):
            if v not in nodes:
                continue
            st = state.get(v, 0)
            if st == 1:
                return True
            if st == 0 and dfs(v):
                return True
        state[u] = 2
        return False

    return any(state.get(n, 0) == 0 and dfs(n) for n in nodes)


def group_formula_errors(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Group classified formula-error rows into deterministic structural dependency groups."""
    node_map: dict[CellKey, dict[str, Any]] = {}
    duplicates_removed = 0
    for r in rows:
        key: CellKey = (
            str(r.get("file_name") or ""),
            str(r.get("sheet") or ""),
            str(r.get("cell") or "").upper(),
        )
        if key in node_map:
            duplicates_removed += 1
            continue
        node_map[key] = r

    # Build undirected & directed adjacency for direct_broken_reference + dependency_linked
    dep_classes = {"direct_broken_reference", "dependency_linked"}
    dep_nodes = sorted(k for k, r in node_map.items() if r.get("classification") in dep_classes)
    undirected: dict[CellKey, set[CellKey]] = defaultdict(set)
    directed_down: dict[CellKey, set[CellKey]] = defaultdict(set)
    upstream_of: dict[CellKey, list[CellKey]] = defaultdict(list)

    for k in dep_nodes:
        fn, _sh, _c = k
        raw_up = str(node_map[k].get("upstream_error_cells") or "")
        for tok in raw_up.split(";"):
            tok = tok.strip()
            if not tok or "!" not in tok:
                continue
            up_sh, up_c = tok.split("!", 1)
            up_key: CellKey = (fn, up_sh, up_c.upper())
            if up_key in node_map and up_key != k and node_map[up_key].get("classification") in dep_classes:
                if up_key not in upstream_of[k]:
                    upstream_of[k].append(up_key)
                directed_down[up_key].add(k)
                undirected[k].add(up_key)
                undirected[up_key].add(k)

    visited: set[CellKey] = set()
    groups: list[dict[str, Any]] = []
    members_csv: list[dict[str, Any]] = []

    total_root_candidates = 0
    total_dep_members = 0
    total_cyclic_groups = 0

    for start in dep_nodes:
        if start in visited:
            continue
        comp: list[CellKey] = []
        q: deque[CellKey] = deque([start])
        visited.add(start)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for nxt in sorted(undirected.get(cur, ())):
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        comp.sort()
        cyclic = _has_cycle(comp, directed_down)
        if cyclic:
            total_cyclic_groups += 1

        roots = [k for k in comp if not upstream_of.get(k)]
        deps = [k for k in comp if upstream_of.get(k)]
        total_root_candidates += len(roots)
        total_dep_members += len(deps)

        edges = sorted(
            {
                (f"{u[1]}!{u[2]}", f"{v[1]}!{v[2]}")
                for v in comp
                for u in upstream_of.get(v, ())
            }
        )
        gid = _stable_group_id("cyc" if cyclic else "grp", comp)
        gtype = "cyclic_group" if cyclic else "dependency_group"
        workbooks = sorted({k[0] for k in comp})
        worksheets = sorted({f"{k[0]}::{k[1]}" for k in comp})
        err_types = sorted({str(node_map[k].get("cached_value") or "") for k in comp})

        groups.append(
            {
                "group_id": gid,
                "group_type": gtype,
                "root_candidates": [f"{k[1]}!{k[2]}" for k in roots],
                "member_cells": [
                    {
                        "workbook": k[0],
                        "worksheet": k[1],
                        "cell": k[2],
                        "formula": node_map[k].get("formula", ""),
                        "cached_value": node_map[k].get("cached_value", ""),
                        "original_classification": node_map[k].get("classification", ""),
                        "role": "root_candidate" if k in roots else "dependency_member",
                    }
                    for k in comp
                ],
                "member_count": len(comp),
                "dependency_edges": [{"from": u, "to": v} for u, v in edges],
                "workbooks": workbooks,
                "worksheets": worksheets,
                "error_types": err_types,
                "evidence_summary": f"{len(roots)} root candidate(s), {len(deps)} dependency member(s), {len(edges)} edge(s).",
                "confidence_label": "structural_dependency_only",
                "limitations": "Static dependency graph only; runtime Excel propagation not verified.",
            }
        )
        for k in comp:
            members_csv.append(
                {
                    "group_id": gid,
                    "group_type": gtype,
                    "role": "root_candidate" if k in roots else "dependency_member",
                    "file_name": k[0],
                    "sheet": k[1],
                    "cell": k[2],
                    "cached_value": node_map[k].get("cached_value", ""),
                    "classification": node_map[k].get("classification", ""),
                }
            )

    # Standalone & Unresolved records
    total_standalone = 0
    total_unresolved = 0
    for k in sorted(node_map.keys()):
        r = node_map[k]
        cls = r.get("classification")
        if cls in dep_classes:
            continue
        if cls == "independent_evaluation_error":
            gtype = "standalone_error"
            prefix = "std"
            total_standalone += 1
        else:
            gtype = "unresolved"
            prefix = "unr"
            total_unresolved += 1
        gid = _stable_group_id(prefix, [k])
        groups.append(
            {
                "group_id": gid,
                "group_type": gtype,
                "root_candidates": [],
                "member_cells": [
                    {
                        "workbook": k[0],
                        "worksheet": k[1],
                        "cell": k[2],
                        "formula": r.get("formula", ""),
                        "cached_value": r.get("cached_value", ""),
                        "original_classification": cls,
                        "role": gtype,
                    }
                ],
                "member_count": 1,
                "dependency_edges": [],
                "workbooks": [k[0]],
                "worksheets": [f"{k[0]}::{k[1]}"],
                "error_types": [str(r.get("cached_value") or "")],
                "evidence_summary": str(r.get("evidence") or ""),
                "confidence_label": "static_classification_only",
                "limitations": "No upstream dependency group established.",
            }
        )
        members_csv.append(
            {
                "group_id": gid,
                "group_type": gtype,
                "role": gtype,
                "file_name": k[0],
                "sheet": k[1],
                "cell": k[2],
                "cached_value": r.get("cached_value", ""),
                "classification": cls,
            }
        )

    largest = max((g["member_count"] for g in groups), default=0)
    by_wb = Counter(m["file_name"] for m in members_csv)
    by_err = Counter(m["cached_value"] for m in members_csv)

    summary = {
        "total_input_records": len(rows),
        "unique_records_grouped": len(node_map),
        "duplicates_removed": duplicates_removed,
        "total_groups": len(groups),
        "total_root_candidates": total_root_candidates,
        "total_dependency_members": total_dep_members,
        "total_standalone_errors": total_standalone,
        "total_unresolved_records": total_unresolved,
        "total_cyclic_groups": total_cyclic_groups,
        "largest_group_size": largest,
        "distribution_by_workbook": dict(by_wb),
        "distribution_by_error_type": dict(by_err),
    }
    return {"summary": summary, "groups": groups, "members_csv": members_csv}


def main() -> None:
    pdir = Settings().resolved_processed_data_dir
    audits = pdir / "audits"
    details_path = audits / "formula_error_classification_details.csv"
    if not details_path.exists():
        raise FileNotFoundError(f"Missing {details_path}")

    with details_path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    res = group_formula_errors(rows)
    (audits / "formula_error_groups.json").write_text(
        json.dumps(res["groups"], indent=2), encoding="utf-8"
    )
    (audits / "formula_error_group_summary.json").write_text(
        json.dumps(res["summary"], indent=2), encoding="utf-8"
    )
    with (audits / "formula_error_group_members.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "group_id",
                "group_type",
                "role",
                "file_name",
                "sheet",
                "cell",
                "cached_value",
                "classification",
            ],
        )
        w.writeheader()
        w.writerows(res["members_csv"])

    print("GROUP_SUMMARY:", json.dumps(res["summary"]))


if __name__ == "__main__":
    main()
