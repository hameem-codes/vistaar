"""Entity matching package."""

from backend.matching.matcher import (
    match_structures_deterministic,
    match_tcs_segments,
    run_matching,
)
from backend.matching.models import (
    EntityMatch,
    MatchClassification,
    MatchingReport,
)

__all__ = [
    "EntityMatch",
    "MatchClassification",
    "MatchingReport",
    "match_structures_deterministic",
    "match_tcs_segments",
    "run_matching",
]
