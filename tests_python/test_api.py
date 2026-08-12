import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.api import create_app


EXAMPLES = Path(__file__).parents[1] / "examples"


def test_health_reports_ready_local_index() -> None:
    with TestClient(create_app(seed=False)) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "vector_store": "memory",
        "sources": 0,
        "segments": 0,
    }


def test_ingest_list_and_query_multimodal_source_end_to_end() -> None:
    payload = (EXAMPLES / "multimodal-segments.json").read_text(encoding="utf-8")
    with TestClient(create_app(seed=False)) as client:
        ingestion = client.post(
            "/api/sources",
            json={
                "source_id": "ema-video",
                "source_name": "EMA Crossover Lesson",
                "format": "multimodal_json",
                "content": payload,
            },
        )
        sources = client.get("/api/sources")
        answer = client.post(
            "/api/query",
            json={"question": "Which visible settings use fast EMA 9 and slow EMA 21?"},
        )

    assert ingestion.status_code == 201
    assert ingestion.json()["segments"] == 2
    assert ingestion.json()["replaced"] is False
    assert sources.json()[0]["source_id"] == "ema-video"
    assert answer.status_code == 200
    assert answer.json()["status"] == "grounded"
    assert answer.json()["citations"][0]["timestamp"] == "12:16"
    assert answer.json()["hits"][0]["segment"]["ocr"].startswith("Fast EMA 9")


def test_reingesting_source_reports_replacement_without_duplication() -> None:
    payload = (EXAMPLES / "multimodal-segments.json").read_text(encoding="utf-8")
    body = {
        "source_id": "ema-video",
        "source_name": "EMA Crossover Lesson",
        "format": "multimodal_json",
        "content": payload,
    }
    with TestClient(create_app(seed=False)) as client:
        client.post("/api/sources", json=body)
        second = client.post("/api/sources", json=body)
        health = client.get("/api/health")

    assert second.json()["replaced"] is True
    assert health.json()["segments"] == 2


def test_invalid_source_returns_specific_validation_error() -> None:
    invalid_payload = json.dumps(
        {"segments": [{"timestamp": "8:4", "transcript": "Bad time"}]}
    )
    with TestClient(create_app(seed=False)) as client:
        response = client.post(
            "/api/sources",
            json={
                "source_id": "bad-video",
                "source_name": "Bad video",
                "format": "multimodal_json",
                "content": invalid_payload,
            },
        )

    assert response.status_code == 422
    assert "invalid timestamp" in response.json()["detail"]


def test_query_rejects_empty_question_at_request_boundary() -> None:
    with TestClient(create_app(seed=False)) as client:
        response = client.post("/api/query", json={"question": "   "})

    assert response.status_code == 422


def test_static_interface_is_served_by_the_application() -> None:
    with TestClient(create_app(seed=False)) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "SignalDesk" in response.text
    assert "Ask the knowledge base" in response.text
