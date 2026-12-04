"""Tests for Task 09C-1 AI Document Intelligence Foundation."""

from pathlib import Path
from fastapi.testclient import TestClient

from backend.ai.provider import AIProviderError, GeminiFreeProvider
from backend.config import Settings
from backend.main import create_app


class _MockProvider:
    provider_name = "gemini"
    model_name = "gemini-2.0-flash"

    def generate_structured(self, prompt: str, *, timeout_s: float = 20.0):
        return {
            "document_category": "technical_schedule",
            "engineering_entities": ["Box Culvert at Ch. 12+400"],
            "sections_and_tables": ["Table 1: Culverts"],
            "cross_document_references": ["BOQ Section 3"],
            "missing_or_ambiguous": [],
            "observations": [
                {
                    "observation_type": "direct_extraction",
                    "extracted_value": "Box Culvert 2x2m",
                    "supporting_evidence": "Row 1: Box Culvert at Ch. 12+400",
                    "model_confidence": 0.91,
                }
            ],
        }


def test_ai_disabled_by_default_and_unapproved_model_rejected(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("VISTAAR_AI_PROVIDER", raising=False)
    monkeypatch.delenv("VISTAAR_AI_API_KEY", raising=False)
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    st = client.get("/api/v1/ai/status")
    assert st.status_code == 200
    assert st.json()["enabled"] is False

    try:
        GeminiFreeProvider(api_key="dummy", model_name="gpt-4o-paid")
        assert False, "Expected unapproved model rejection"
    except AIProviderError as exc:
        assert exc.status_code == 403


def test_ai_understand_and_project_isolation(monkeypatch, tmp_path: Path) -> None:
    import backend.api.routes.ai as ai_routes

    monkeypatch.setattr(ai_routes, "get_configured_provider", lambda: _MockProvider())
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    client.post("/api/v1/projects", json={"project_id": "proj-a", "project_name": "Alpha", "dpr_identifier": "A-1"})
    client.post("/api/v1/projects", json={"project_id": "proj-b", "project_name": "Beta", "dpr_identifier": "B-1"})

    res = client.post(
        "/api/v1/ai/understand?project_id=proj-a",
        json={
            "document_id": "doc-1",
            "source_document": "Schedule_B.pdf",
            "extracted_text": "Row 1: Box Culvert at Ch. 12+400",
            "source_page": 3,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["document_category"] == "technical_schedule"
    assert len(body["observations"]) == 1
    assert body["observations"][0]["verification_status"] == "unverified"
    assert body["observations"][0]["project_id"] == "proj-a"

    obs_a = client.get("/api/v1/ai/observations?project_id=proj-a").json()
    obs_b = client.get("/api/v1/ai/observations?project_id=proj-b").json()
    assert len(obs_a) == 1
    assert len(obs_b) == 0


def test_ai_deduplication_and_cross_document_candidates(monkeypatch, tmp_path: Path) -> None:
    import backend.api.routes.ai as ai_routes

    monkeypatch.setattr(ai_routes, "get_configured_provider", lambda: _MockProvider())
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    payload = {
        "document_id": "doc-sch-b",
        "source_document": "Schedule_B.pdf",
        "extracted_text": "Row 1: Box Culvert 2x2m at Ch. 12+400",
        "source_page": 3,
    }
    # Repeated processing should not duplicate observations
    assert client.post("/api/v1/ai/understand", json=payload).status_code == 200
    assert client.post("/api/v1/ai/understand", json=payload).status_code == 200
    assert len(client.get("/api/v1/ai/observations").json()) == 1

    # Second document with matching entity -> candidate match
    assert client.post(
        "/api/v1/ai/understand",
        json={
            "document_id": "doc-boq",
            "source_document": "BOQ.xlsx",
            "extracted_text": "Item 4: Box Culvert 2x2m",
            "source_sheet": "Culverts",
        },
    ).status_code == 200
    cands = client.get("/api/v1/ai/candidates").json()
    assert len(cands) == 1
    assert cands[0]["verification_status"] == "unverified"


class _StructuredEntityMockProvider:
    provider_name = "gemini"
    model_name = "gemini-2.0-flash"

    def generate_structured(self, prompt: str, *, timeout_s: float = 20.0):
        return {
            "document_category": "boq_and_schedule",
            "engineering_entities": ["NH-753B", "Box Culvert 2x2m"],
            "structured_entities": [
                {
                    "entity_type": "structure",
                    "name": "Box Culvert 2x2m",
                    "chainage": "12+400",
                    "dimensions": "2x2m",
                    "source_excerpt": "Box Culvert 2x2m at Ch. 12+400",
                    "source_page": 3,
                    "extraction_type": "direct",
                    "is_ambiguous": False,
                },
                {
                    "entity_type": "boq_item",
                    "name": "PCC M15",
                    "quantity": 120.5,
                    "unit": "cum",
                    "rate": 4500.0,
                    "amount": 542250.0,
                    "source_excerpt": "PCC M15 | 120.5 | cum | 4500 | 542250",
                    "source_sheet": "BOQ",
                    "source_cell_or_range": "A5:E5",
                    "extraction_type": "direct",
                    "is_ambiguous": False,
                },
                {"entity_type": "invalid_type", "name": "Bad"},  # Should be rejected
            ],
            "observations": [],
        }


def test_structured_engineering_entity_extraction(monkeypatch, tmp_path: Path) -> None:
    import backend.api.routes.ai as ai_routes

    monkeypatch.setattr(ai_routes, "get_configured_provider", lambda: _StructuredEntityMockProvider())
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    res = client.post(
        "/api/v1/ai/understand",
        json={
            "document_id": "doc-struct-1",
            "source_document": "BOQ_and_Schedule.xlsx",
            "extracted_text": "Box Culvert 2x2m at Ch. 12+400; PCC M15 | 120.5 | cum | 4500 | 542250",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["schema_version"] == "1.0"
    assert len(body["structured_entities"]) == 2
    assert body["structured_entities"][0]["entity_type"] == "structure"
    assert body["structured_entities"][1]["quantity"] == 120.5


def test_cross_document_matching_scenarios_and_dedup(monkeypatch, tmp_path: Path) -> None:
    import backend.api.routes.ai as ai_routes

    monkeypatch.setattr(ai_routes, "get_configured_provider", lambda: _MockProvider())
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    client.post(
        "/api/v1/ai/understand",
        json={"document_id": "sch-a", "source_document": "Schedule_A.pdf", "extracted_text": "Box Culvert 2x2m"},
    )
    client.post(
        "/api/v1/ai/understand",
        json={"document_id": "sch-b", "source_document": "Schedule_B.pdf", "extracted_text": "Box Culvert 2x2m"},
    )

    c1 = client.get("/api/v1/ai/candidates").json()
    c2 = client.get("/api/v1/ai/candidates").json()
    assert len(c1) == 1
    assert c1[0]["matching_method"] == "exact"
    assert c1[0]["is_ambiguous"] is False
    assert c1[0]["verification_status"] == "unverified"
    assert c1[0]["source_evidence"]
    assert c1[0]["target_evidence"]
    assert c1[0]["candidate_id"] == c2[0]["candidate_id"]


def test_cross_document_matching_regression_matrix(monkeypatch, tmp_path: Path) -> None:
    import backend.api.routes.ai as ai_routes

    class _MissingEvidenceProvider:
        provider_name = "gemini"
        model_name = "gemini-2.0-flash"

        def generate_structured(self, prompt: str, *, timeout_s: float = 20.0):
            return {
                "document_category": "technical_schedule",
                "observations": [
                    {"observation_type": "direct_extraction", "extracted_value": "Culvert", "supporting_evidence": ""},
                ],
            }

    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))
    client.post("/api/v1/projects", json={"project_id": "proj-m1", "project_name": "M1", "dpr_identifier": "M-1"})
    client.post("/api/v1/projects", json={"project_id": "proj-m2", "project_name": "M2", "dpr_identifier": "M-2"})

    # Missing supporting_evidence -> 0 observations, 0 candidates
    monkeypatch.setattr(ai_routes, "get_configured_provider", lambda: _MissingEvidenceProvider())
    client.post(
        "/api/v1/ai/understand?project_id=proj-m1",
        json={"document_id": "d1", "source_document": "S1.pdf", "extracted_text": "Culvert"},
    )
    assert client.get("/api/v1/ai/observations?project_id=proj-m1").json() == []
    assert client.get("/api/v1/ai/candidates?project_id=proj-m1").json() == []

    # Valid observations in proj-m1 -> candidates isolated from proj-m2, and 0 validation findings created
    monkeypatch.setattr(ai_routes, "get_configured_provider", lambda: _MockProvider())
    client.post("/api/v1/ai/understand?project_id=proj-m1", json={"document_id": "d2", "source_document": "A.pdf", "extracted_text": "Box Culvert"})
    client.post("/api/v1/ai/understand?project_id=proj-m1", json={"document_id": "d3", "source_document": "B.pdf", "extracted_text": "Box Culvert"})
    assert len(client.get("/api/v1/ai/candidates?project_id=proj-m1").json()) == 1
    assert client.get("/api/v1/ai/candidates?project_id=proj-m2").json() == []
    assert client.get("/api/v1/workbench/findings?project_id=proj-m1").json()["items"] == []


def test_remaining_cross_document_matching_scenarios(monkeypatch, tmp_path: Path) -> None:
    import backend.api.routes.ai as ai_routes

    class _DynamicProvider:
        provider_name = "gemini"
        model_name = "gemini-2.0-flash"

        def generate_structured(self, prompt: str, *, timeout_s: float = 20.0):
            if "TCS" in prompt:
                val = "Ch. 12+400 Box Culvert"
            elif "Schedule_B" in prompt and "Alpha" in prompt:
                val = "Box Culvert"
            else:
                val = "Pipe Culvert Beta"
            return {
                "document_category": "technical_schedule",
                "observations": [
                    {
                        "observation_type": "direct_extraction",
                        "extracted_value": val,
                        "supporting_evidence": f"Excerpt: {val}",
                    }
                ],
            }

    monkeypatch.setattr(ai_routes, "get_configured_provider", lambda: _DynamicProvider())
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))
    client.post("/api/v1/projects", json={"project_id": "proj-x", "project_name": "X", "dpr_identifier": "X-1"})
    client.post("/api/v1/projects", json={"project_id": "proj-y", "project_name": "Y", "dpr_identifier": "Y-1"})

    # Project X: Schedule_B (Alpha) <-> TCS -> heuristic match
    client.post("/api/v1/ai/understand?project_id=proj-x", json={"document_id": "xb", "source_document": "Schedule_B.pdf", "extracted_text": "Alpha"})
    client.post("/api/v1/ai/understand?project_id=proj-x", json={"document_id": "xt", "source_document": "TCS.pdf", "extracted_text": "TCS"})
    c_x = client.get("/api/v1/ai/candidates?project_id=proj-x").json()
    assert len(c_x) == 1
    assert c_x[0]["matching_method"] == "deterministic_heuristic"
    assert c_x[0]["is_ambiguous"] is True
    assert c_x[0]["verification_status"] == "unverified"

    # Project Y: overlapping document name Schedule_B.pdf with different content -> isolated
    client.post("/api/v1/ai/understand?project_id=proj-y", json={"document_id": "yb", "source_document": "Schedule_B.pdf", "extracted_text": "Beta"})
    assert client.get("/api/v1/ai/candidates?project_id=proj-y").json() == []


def test_ai_observation_review_lifecycle_and_isolation(monkeypatch, tmp_path: Path) -> None:
    import backend.api.routes.ai as ai_routes

    monkeypatch.setattr(ai_routes, "get_configured_provider", lambda: _MockProvider())
    settings = Settings(_env_file=None, datasets_dir=tmp_path, processed_data_dir=tmp_path)
    client = TestClient(create_app(settings))

    client.post("/api/v1/projects", json={"project_id": "proj-r1", "project_name": "R1", "dpr_identifier": "R-1"})
    client.post("/api/v1/projects", json={"project_id": "proj-r2", "project_name": "R2", "dpr_identifier": "R-2"})

    u = client.post(
        "/api/v1/ai/understand?project_id=proj-r1",
        json={"document_id": "doc-r1", "source_document": "Sch_B.pdf", "extracted_text": "Box Culvert"},
    )
    obs_id = u.json()["observations"][0]["observation_id"]

    # Unknown observation & cross-project access -> 404
    assert client.get("/api/v1/ai/observations/obs-missing?project_id=proj-r1").status_code == 404
    assert client.get(f"/api/v1/ai/observations/{obs_id}?project_id=proj-r2").status_code == 404
    assert client.post(
        f"/api/v1/ai/observations/{obs_id}/review?project_id=proj-r2",
        json={"decision": "accepted", "notes": "Cross-project"},
    ).status_code == 404

    # All four decisions + append-only history + verification_status stays unverified
    for dec in ["accepted", "rejected", "needs_clarification", "deferred"]:
        r = client.post(
            f"/api/v1/ai/observations/{obs_id}/review?project_id=proj-r1",
            json={"decision": dec, "notes": f"Note {dec}"},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["review"]["decision"] == dec
        assert body["observation"]["verification_status"] == "unverified"

    detail = client.get(f"/api/v1/ai/observations/{obs_id}?project_id=proj-r1").json()
    assert len(detail["history"]) == 4
    assert detail["history"][0]["new_decision"] == "deferred"
    assert detail["history"][-1]["new_decision"] == "accepted"
