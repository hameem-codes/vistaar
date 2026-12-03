"""Deterministic formula-error classification and dependency evidence audit (Task 02C)."""

from __future__ import annotations

from collections import Counter
import csv
import json
from pathlib import Path
import re
from typing import Any

from backend.config import Settings

_CELL_REF_RE = re.compile(
    r"(?:'([^']+)'!|([A-Za-z0-9_.-]+)!)?\$?([A-Z]{1,3})\$?([0-9]{1,7})"
)
_RANGE_REF_RE = re.compile(
    r"(?:'([^']+)'!|([A-Za-z0-9_.-]+)!)?\$?([A-Z]{1,3})\$?([0-9]{1,7}):\$?([A-Z]{1,3})\$?([0-9]{1,7})"
)
_LOOKUP_RE = re.compile(r"\b(VLOOKUP|HLOOKUP|XLOOKUP|INDEX|MATCH|LOOKUP)\s*\(", re.IGNORECASE)
_GUARD_RE = re.compile(r"\b(IFERROR|IFNA|IF)\s*\(", re.IGNORECASE)
_EXTERNAL_REF_RE = re.compile(r"\[[^\]]+\]")
_STRING_LITERAL_RE = re.compile(r'"[^"]*"')

MAX_RANGE_CELLS = 500


def _col_to_idx(col: str) -> int:
    idx = 0
    for ch in col.upper():
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx


def _idx_to_col(idx: int) -> str:
    chars: list[str] = []
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        chars.append(chr(ord("A") + rem))
    return "".join(reversed(chars))


def parse_formula_references(
    formula: str, default_sheet: str
) -> tuple[list[tuple[str, str]], list[str]]:
    """Extract normalized (sheet, cell) references including bounded range expansion."""
    if not formula:
        return [], []
    cleaned_formula = _STRING_LITERAL_RE.sub('""', formula)
    refs: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    notes: list[str] = []

    for m in _RANGE_REF_RE.finditer(cleaned_formula):
        quoted_sh, plain_sh, c1, r1, c2, r2 = m.groups()
        sheet = quoted_sh or plain_sh or default_sheet
        col1, col2 = _col_to_idx(c1), _col_to_idx(c2)
        row1, row2 = int(r1), int(r2)
        if col1 > col2:
            col1, col2 = col2, col1
        if row1 > row2:
            row1, row2 = row2, row1
        size = (col2 - col1 + 1) * (row2 - row1 + 1)
        if size > MAX_RANGE_CELLS:
            notes.append(f"range_too_large:{sheet}!{c1}{r1}:{c2}{r2}({size})")
            continue
        for c in range(col1, col2 + 1):
            col_str = _idx_to_col(c)
            for r in range(row1, row2 + 1):
                key = (sheet, f"{col_str}{r}")
                if key not in seen:
                    seen.add(key)
                    refs.append(key)

    for m in _CELL_REF_RE.finditer(cleaned_formula):
        quoted_sh, plain_sh, col, row = m.groups()
        sheet = quoted_sh or plain_sh or default_sheet
        key = (sheet, f"{col.upper()}{row}")
        if key not in seen:
            seen.add(key)
            refs.append(key)

    return refs, notes


def classify_formula_errors(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Classify formula_error records into 5 evidence-backed categories."""
    cell_index: dict[tuple[str, str, str], dict[str, Any]] = {}
    duplicates = 0
    missing_meta = 0
    by_workbook: Counter[str] = Counter()
    by_cached_value: Counter[str] = Counter()

    for r in records:
        fn = str(r.get("file_name") or "")
        loc = r.get("source_locator") or {}
        sheet = str(loc.get("sheet") or "")
        cell = str(loc.get("cell") or "").upper()
        if not fn or not sheet or not cell:
            missing_meta += 1
        key = (fn, sheet, cell)
        if key in cell_index:
            duplicates += 1
            continue
        cell_index[key] = r
        by_workbook[fn] += 1
        cnt = r.get("content") or {}
        val = str(cnt.get("value", "")) if isinstance(cnt, dict) else str(cnt)
        by_cached_value[val] += 1

    details: list[dict[str, Any]] = []
    by_class: Counter[str] = Counter()
    unresolved_by_reason: Counter[str] = Counter()

    for (fn, sheet, cell), r in cell_index.items():
        cnt = r.get("content") or {}
        val = str(cnt.get("value", "")) if isinstance(cnt, dict) else str(cnt)
        formula = str(cnt.get("formula", "")) if isinstance(cnt, dict) else ""
        refs, range_notes = parse_formula_references(formula, sheet)
        upstream_pairs = [
            (sh, c) for (sh, c) in refs if (fn, sh, c) in cell_index and (sh, c) != (sheet, cell)
        ]
        upstream_errors = [f"{sh}!{c}" for (sh, c) in upstream_pairs]
        upstream_vals = [
            str((cell_index[(fn, sh, c)].get("content") or {}).get("value", ""))
            for (sh, c) in upstream_pairs
        ]

        dep_type = ""
        reason_code = ""
        if "#REF!" in formula or "#NAME?" in formula:
            cls = "direct_broken_reference"
            token = "#REF!" if "#REF!" in formula else "#NAME?"
            evidence = f"Formula text contains literal {token} broken-reference token."
        elif not formula.strip():
            cls = "unresolved"
            reason_code = "missing_formula"
            evidence = "Missing formula text."
        elif _EXTERNAL_REF_RE.search(formula):
            cls = "unresolved"
            reason_code = "external_workbook_reference"
            evidence = "External workbook reference cannot be resolved."
        elif upstream_errors:
            cls = "dependency_linked"
            has_cross = any(sh != sheet for (sh, _c) in upstream_pairs)
            has_range = bool(_RANGE_REF_RE.search(formula))
            dep_type = "cross-sheet" if has_cross else ("range-derived" if has_range else "same-sheet")
            evidence = (
                f"Static {dep_type} dependency on upstream error cell(s): {', '.join(upstream_errors[:5])}. "
                "Runtime propagation not verified (Excel recalculation not performed)."
            )
        elif (val == "#DIV/0!" and "/" in formula) or (
            val == "#N/A" and (_LOOKUP_RE.search(formula) or "#N/A" in formula)
        ) or val == "#VALUE!":
            cls = "independent_evaluation_error"
            kind = "division-by-zero" if val == "#DIV/0!" else ("lookup-related" if val == "#N/A" else "evaluation-error")
            evidence = f"Self-contained {kind} ({val}) without upstream error cell."
        else:
            cls = "unresolved"
            reason_code = "oversized_range" if range_notes else "missing_upstream_evidence"
            evidence = "; ".join(range_notes) if range_notes else "No upstream error cell found in extracted error set."

        by_class[cls] += 1
        if reason_code:
            unresolved_by_reason[reason_code] += 1
        details.append(
            {
                "file_name": fn,
                "sheet": sheet,
                "cell": cell,
                "cached_value": val,
                "formula": formula,
                "referenced_cells": ";".join(f"{sh}!{c}" for sh, c in refs[:20]),
                "upstream_error_cells": ";".join(upstream_errors),
                "upstream_cached_values": ";".join(upstream_vals),
                "dependency_type": dep_type,
                "unresolved_reason_code": reason_code,
                "classification": cls,
                "evidence": evidence,
            }
        )

    return {
        "total_records": len(records),
        "unique_cells": len(cell_index),
        "duplicates": duplicates,
        "missing_metadata": missing_meta,
        "by_workbook": dict(by_workbook),
        "by_cached_value": dict(by_cached_value),
        "by_classification": dict(by_class),
        "unresolved_by_reason": dict(unresolved_by_reason),
        "details": details,
    }


def main() -> None:
    pdir = Settings().resolved_processed_data_dir
    records: list[dict[str, Any]] = []
    for fp in sorted(pdir.rglob("*.jsonl")):
        with fp.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("content_type") == "formula_error":
                    records.append(rec)

    if not records:
        print("No formula_error records found in", pdir)
        return

    report = classify_formula_errors(records)
    out_dir = pdir / "audits"
    out_dir.mkdir(parents=True, exist_ok=True)

    summary_path = out_dir / "formula_error_classification_summary.json"
    details_path = out_dir / "formula_error_classification_details.csv"

    summary = {k: v for k, v in report.items() if k != "details"}
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    with details_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "file_name",
                "sheet",
                "cell",
                "cached_value",
                "formula",
                "referenced_cells",
                "upstream_error_cells",
                "upstream_cached_values",
                "dependency_type",
                "unresolved_reason_code",
                "classification",
                "evidence",
            ],
        )
        w.writeheader()
        w.writerows(report["details"])

    print("SUMMARY:", json.dumps(summary))


if __name__ == "__main__":
    main()
