"""Tests for additive multi-source entity data models (Task 10a)."""

from datetime import datetime, timezone

from backend.inventory.models import DocumentFormat
from backend.matching.models import CanonicalEntity, EntityConflict, MatchingReport, SourceClaim
from backend.normalization.models import DocumentReference
from backend.provenance.models import SourceLocator


def test_source_claim_with_complete_and_minimal_provenance() -> None:
    ref = DocumentReference(
        document_id="doc_1",
        file_name="Schedule_B.pdf",
        relative_path="Schedule_B.pdf",
        file_format=DocumentFormat.PDF,
        reference="page:14:table:1",
        source_locator=SourceLocator(page=14, table_index=1),
    )
    full = SourceClaim(
        claim_id="clm_1",
        source_category="schedule_b",
        source_file="Schedule_B.pdf",
        raw_name="Bridge 42",
        normalized_name="bridge 42",
        raw_chainage="12+450",
        canonical_chainage_m=12450,
        raw_dimensions="2x30m",
        span_count=2,
        span_length_m=30.0,
        doc_ref=ref,
    )
    assert full.claim_id == "clm_1"
    assert full.doc_ref is not None

    minimal = SourceClaim(claim_id="clm_min")
    assert minimal.raw_name is None
    assert minimal.canonical_chainage_m is None
    assert minimal.doc_ref is None


def test_entity_conflict_and_extended_canonical_entity_roundtrip() -> None:
    conflict = EntityConflict(
        conflict_id="conf_1",
        field="chainage",
        claim_ids=["clm_1", "clm_2"],
        status="unresolved",
        description="Chainage differs by 30 m",
        difference=30.0,
        unit="m",
    )
    ent = CanonicalEntity(
        entity_id="ent_1",
        entity_type="structure",
        claims=[SourceClaim(claim_id="clm_1"), SourceClaim(claim_id="clm_2")],
        conflicts=[conflict],
        overall_status="conflict",
    )
    loaded = CanonicalEntity.model_validate_json(ent.model_dump_json())
    assert len(loaded.claims) == 2
    assert len(loaded.conflicts) == 1
    assert loaded.overall_status == "conflict"


def test_legacy_canonical_entity_and_matching_report_compatibility() -> None:
    legacy_ent = CanonicalEntity.model_validate({"entity_id": "ent_old", "entity_type": "structure"})
    assert legacy_ent.claims == []
    assert legacy_ent.conflicts == []
    assert legacy_ent.overall_status is None

    legacy_report = MatchingReport.model_validate(
        {
            "matched_at_utc": datetime.now(timezone.utc).isoformat(),
            "total_matches_evaluated": 0,
        }
    )
    assert legacy_report.entities == []
