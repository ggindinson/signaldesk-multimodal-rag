import json

import httpx

from app.embeddings import SparseHashEmbedder
from app.ingestion import parse_text
from app.vectorstores import QdrantVectorStore


def test_qdrant_collection_configuration_matches_embedding_dimensions() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "GET":
            return httpx.Response(200, json={"status": "ok", "result": {"exists": False}})
        return httpx.Response(200, json={"status": "ok", "result": True})

    store = QdrantVectorStore(
        base_url="http://qdrant:6333",
        collection="signaldesk",
        embedder=SparseHashEmbedder(dimensions=48),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    store.ensure_collection()

    assert [request.method for request in requests] == ["GET", "PUT"]
    assert requests[0].url.path == "/collections/signaldesk/exists"
    assert requests[1].url.path == "/collections/signaldesk"
    assert json.loads(requests[1].content) == {
        "vectors": {"size": 48, "distance": "Cosine"}
    }


def test_qdrant_does_not_recreate_an_existing_collection() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"status": "ok", "result": {"exists": True}})

    store = QdrantVectorStore(
        base_url="http://qdrant:6333",
        collection="signaldesk",
        embedder=SparseHashEmbedder(dimensions=48),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    store.ensure_collection()

    assert [request.method for request in requests] == ["GET"]


def test_qdrant_replaces_source_with_filter_then_upserts_vector_payloads() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"status": "ok", "result": {}})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    embedder = SparseHashEmbedder(dimensions=32)
    store = QdrantVectorStore(
        base_url="http://qdrant:6333",
        collection="signaldesk",
        embedder=embedder,
        client=client,
    )
    source = parse_text("docs-1", "Pine notes", "Orders are created during calculation.")

    store.replace_source(source)

    assert [request.method for request in requests] == ["POST", "PUT"]
    delete_body = json.loads(requests[0].content)
    upsert_body = json.loads(requests[1].content)
    assert delete_body["filter"]["must"][0]["key"] == "source_id"
    assert delete_body["filter"]["must"][0]["match"]["value"] == "docs-1"
    assert len(upsert_body["points"][0]["vector"]) == 32
    assert upsert_body["points"][0]["payload"]["segment_id"].startswith("docs-1:")
    assert upsert_body["points"][0]["payload"]["source_name"] == "Pine notes"


def test_qdrant_search_includes_source_filter_and_decodes_payload() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["filter"]["must"][0]["match"]["any"] == ["video-1"]
        return httpx.Response(
            200,
            json={
                "result": [
                    {
                        "id": "51c276d2-d7e4-5c1d-aac5-c6367bfe0214",
                        "score": 0.91,
                        "payload": {
                            "segment_id": "video-1:0:abc",
                            "source_id": "video-1",
                            "source_name": "EMA lesson",
                            "source_type": "multimodal",
                            "ordinal": 0,
                            "timestamp": "08:42",
                            "start_seconds": 522,
                            "transcript": "Wait for candle confirmation.",
                            "ocr": "Confirm on close",
                            "visual": "Green candle above EMA lines",
                            "tags": ["confirmation"],
                            "capture_reason": "audio cue",
                        },
                    }
                ]
            },
        )

    embedder = SparseHashEmbedder(dimensions=16)
    store = QdrantVectorStore(
        base_url="http://qdrant:6333",
        collection="signaldesk",
        embedder=embedder,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    matches = store.search(embedder.embed("confirmation"), limit=3, source_ids={"video-1"})

    assert matches[0].segment.timestamp == "08:42"
    assert matches[0].vector_score == 0.91
