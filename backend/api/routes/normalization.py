"""API routes for engineering data normalization and deterministic entity matching."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from backend.api.routes.projects import get_project_scoped_settings
from backend.config import Settings
from backend.matching import MatchingReport, run_matching
from backend.normalization import NormalizationSummary, run_normalization

router = APIRouter(prefix="/api/v1/normalization", tags=["normalization"])


class NormalizationAndMatchingResponse(BaseModel):
    """Combined response for a normalization + deterministic matching run."""

    normalization: NormalizationSummary
    matching_summary: dict[str, object]


@router.post("/run", response_model=NormalizationAndMatchingResponse, summary="Normalize extracted records and run entity matching")
def trigger_normalization_and_matching(
    settings: Settings = Depends(get_project_scoped_settings),
) -> NormalizationAndMatchingResponse:
    """Normalize Phase 2 JSONL outputs and execute deterministic entity matching."""
    norm_out = run_normalization(settings.resolved_processed_data_dir)
    match_report: MatchingReport = run_matching(
        settings.resolved_processed_data_dir,
        tcs_unique=norm_out["tcs_unique"],
        pp_unique=norm_out["pp_unique"],
        sch_b_structs=norm_out["sch_b_structs"],
        sch_a_structs=norm_out.get("sch_a_structs"),
    )
    return NormalizationAndMatchingResponse(
        normalization=norm_out["summary"],
        matching_summary={
            "total_matches_evaluated": match_report.total_matches_evaluated,
            "counts_by_classification": match_report.counts_by_classification,
            "tcs_reconciliation": match_report.tcs_reconciliation,
            "structure_reconciliation": match_report.structure_reconciliation,
        },
    )
