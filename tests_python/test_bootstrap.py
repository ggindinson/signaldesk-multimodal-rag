from app.bootstrap import build_runtime


def test_runtime_uses_qdrant_only_when_explicitly_configured(monkeypatch) -> None:
    calls: list[str] = []

    class FakeQdrantStore:
        def __init__(self, **kwargs) -> None:
            calls.append(f"init:{kwargs['base_url']}:{kwargs['collection']}")

        def ensure_collection(self) -> None:
            calls.append("ensure")

        def replace_source(self, source) -> None:
            calls.append(f"replace:{source.source_id}")

        def search(self, vector, *, limit, source_ids=None):
            return []

    monkeypatch.setenv("SIGNALDESK_VECTOR_STORE", "qdrant")
    monkeypatch.setenv("QDRANT_URL", "http://vector-db:6333")
    monkeypatch.setenv("QDRANT_COLLECTION", "knowledge")
    monkeypatch.setattr("app.bootstrap.QdrantVectorStore", FakeQdrantStore)

    runtime = build_runtime(seed=False)

    assert runtime.vector_store_name == "qdrant"
    assert calls == ["init:http://vector-db:6333:knowledge", "ensure"]
