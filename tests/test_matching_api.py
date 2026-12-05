"""Regression tests for read-only /api/v1/matching/entities and /ambiguous endpoints."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from backend.config import Settings
from backend.inventory.models import DocumentFormat
from backend.main import create_app
from backend.matching.models import CanonicalEntity, EntityMatch, MatchClassification, MatchingReport
from backend.normalization.models import DocumentReference
from backend.provenance.models import SourceLocator


def _ref(doc_id: str, fname: str) -> DocumentReference:
    return DocumentReference(
        document_id=doc_id,
        file_name=fname,
        relative_path=fname,
        file_format=DocumentFormat.PDF,
        reference="page:1",
        source_locator=SourceLocator(page=1),
    )


def _write_report(tmp_path: Path, report: MatchingReport) -> Path:
    norm_dir = tmp_path / "normalized"
    norm_dir.mkdir(parents=True, exist_ok=True)
    p = norm_dir / "matching_report.json"
    p.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return p


def test_matching_api_missing_report_returns_empty(tmp_path: Path) -> None:
    app = create_app(Settings(processed_data_dir=tmp_path))
    with TestClient(app) as client:
        r1 = client.get("/api/v1/matching/entities")
        r2 = client.get("/api/v1/matching/ambiguous")
    assert r1.status_code == 200
    assert r1.json() == {"report_available": False, "total": 0, "items": []}
    assert r2.status_code == 200
    assert r2.json() == {
        "report_available": False,
        "total": 0,
        "candidate_scores_available": False,
        "items": [],
    }


def test_matching_api_malformed_report_no_path_leak(tmp_path: Path) -> None:
    norm_dir = tmp_path / "normalized"
    norm_dir.mkdir(parents=True, exist_ok=True)
    (norm_dir / "matching_report.json").write_text("{bad json", encoding="utf-8")

    app = create_app(Settings(processed_data_dir=tmp_path))
    with TestClient(app) as client:
        r1 = client.get("/api/v1/matching/entities")
        r2 = client.get("/api/v1/matching/ambiguous")
    assert r1.status_code == 500
    assert r2.status_code == 500
    assert str(tmp_path) not in r1.text
    assert str(tmp_path) not in r2.text


def test_matching_api_entities_and_ambiguous_filtering(tmp_path: Path, monkeypatch) -> None:
    def _forbid(*args, **kwargs):
        raise AssertionError("GET endpoint must not trigger matching or normalization")

    monkeypatch.setattr("backend.matching.matcher.run_matching", _forbid)

    report = MatchingReport(
        matched_at_utc=datetime.now(timezone.utc),
        total_matches_evaluated=3,
        matches=[
            EntityMatch(
                match_id="m1",
                entity_kind="structure",
                classification=MatchClassification.EXACT_MATCH,
                left_entity_id="L1",
                right_entity_id="R1",
                left_summary="VUP @ 10+000",
                right_summary="VUP @ 10+000",
                left_sources=[_ref("d1", "Plan.pdf")],
                right_sources=[_ref("d2", "SchB.pdf")],
                match_score=1.0,
            ),
            EntityMatch(
                match_id="m2",
                entity_kind="structure",
                classification=MatchClassification.AMBIGUOUS_MATCH,
                left_entity_id="L2",
                left_summary="BOX @ 12+000",
                left_sources=[_ref("d1", "Plan.pdf")],
                candidate_alternatives=["R2a", "R2b"],
                ambiguity_reasons=["2 candidate structures within 50 m"],
            ),
            EntityMatch(
                match_id="m3",
                entity_kind="structure",
                classification=MatchClassification.AMBIGUOUS_MATCH,
                left_entity_id="L3",
                left_summary="MJB @ 15+000",
                left_sources=[_ref("d1", "Plan.pdf")],
                ambiguity_reasons=["Ambiguous road context"],
            ),
        ],
        entities=[
            CanonicalEntity(
                entity_id="ent_L1",
                entity_type="structure",
                source_references=[_ref("d1", "Plan.pdf"), _ref("d2", "SchB.pdf")],
                match_confidence=1.0,
                conflict_status="resolved",
            ),
            CanonicalEntity(
                entity_id="ent_L2",
                entity_type="structure",
                source_references=[_ref("d1", "Plan.pdf")],
                alternative_candidates=["R2a", "R2b"],
                conflict_status="ambiguous",
            ),
            CanonicalEntity(
                entity_id="ent_L3",
                entity_type="structure",
                source_references=[_ref("d1", "Plan.pdf")],
                conflict_status="ambiguous",
            ),
        ],
    )
    _write_report(tmp_path, report)

    app = create_app(Settings(processed_data_dir=tmp_path))
    with TestClient(app) as client:
        ent_resp = client.get("/api/v1/matching/entities")
        amb_resp = client.get("/api/v1/matching/ambiguous")

    assert ent_resp.status_code == 200
    ent_data = ent_resp.json()
    assert ent_data["report_available"] is True
    assert ent_data["total"] == 3
    assert ent_data["items"][0]["match_score"] == 1.0
    assert len(ent_data["items"][0]["source_references"]) == 2

    assert amb_resp.status_code == 200
    amb_data = amb_resp.json()
    assert amb_data["report_available"] is True
    assert amb_data["total"] == 2
    assert amb_data["candidate_scores_available"] is False
    assert all(item["classification"] == "ambiguous_match" for item in amb_data["items"])


def test_matching_api_multi_source_claims_and_conflicts(tmp_path: Path) -> None:
    from backend.matching.models import EntityConflict, SourceClaim

    report = MatchingReport(
        matched_at_utc=datetime.now(timezone.utc),
        total_matches_evaluated=0,
        entities=[
            CanonicalEntity(
                entity_id="ent_plan_and_profile_pp_1",
                entity_type="MJB",
                overall_status="conflict",
                conflict_status="conflict",
                claims=[
                    SourceClaim(claim_id="pp_1", source_category="plan_and_profile", source_file="Plan.pdf", raw_name="Bridge 42", raw_chainage="12+450", canonical_chainage_m=12450),
                    SourceClaim(claim_id="sb_1", source_category="schedule_b", source_file="SchB.pdf", raw_name="Bridge 42", raw_chainage="12+480", canonical_chainage_m=12480),
                    SourceClaim(claim_id="sa_1", source_category="schedule_a", source_file="SchA.pdf", raw_name="Bridge 42", raw_chainage="12+450", canonical_chainage_m=12450),
                ],
                conflicts=[
                    EntityConflict(
                        conflict_id="conf_ch_pp_1",
                        field="chainage",
                        claim_ids=["pp_1", "sb_1", "sa_1"],
                        status="unresolved",
                        description="Chainage differs by 30 m",
                        difference=30.0,
                        unit="m",
                    )
                ],
            )
        ],
    )
    _write_report(tmp_path, report)
    app = create_app(Settings(processed_data_dir=tmp_path))
    with TestClient(app) as client:
        resp = client.get("/api/v1/matching/entities")
    assert resp.status_code == 200
    item = resp.json()["items"][0]
    assert item["overall_status"] == "conflict"
    assert len(item["claims"]) == 3
    assert len(item["conflicts"]) == 1
    assert item["conflicts"][0]["difference"] == 30.0
