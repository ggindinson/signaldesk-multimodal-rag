"""Vector-store contracts and local/Qdrant implementations."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.domain import ParsedSource, Segment
from app.embeddings import SparseHashEmbedder


@dataclass(frozen=True, slots=True)
class VectorMatch:
    segment: Segment
    vector_score: float


class VectorStore(Protocol):
    def replace_source(self, source: ParsedSource) -> None: ...

    def search(
        self,
        vector: tuple[float, ...],
        *,
        limit: int,
        source_ids: set[str] | None = None,
    ) -> list[VectorMatch]: ...


class VectorStoreUnavailable(RuntimeError):
    """Raised when the configured external vector store cannot be reached."""


class InMemoryVectorStore:
    """An idempotent process-local store for development and tests."""

    def __init__(self, embedder: SparseHashEmbedder) -> None:
        self._embedder = embedder
        self._segments: dict[str, tuple[Segment, tuple[float, ...]]] = {}

    @property
    def source_count(self) -> int:
        return len({segment.source_id for segment, _ in self._segments.values()})

    @property
    def segment_count(self) -> int:
        return len(self._segments)

    def replace_source(self, source: ParsedSource) -> None:
        self._segments = {
            segment_id: value
            for segment_id, value in self._segments.items()
            if value[0].source_id != source.source_id
        }
        for segment in source.segments:
            self._segments[segment.segment_id] = (
                segment,
                self._embedder.embed(segment.evidence_text),
            )

    def list_segments(self) -> tuple[Segment, ...]:
        return tuple(
            segment
            for segment, _ in sorted(
                self._segments.values(),
                key=lambda value: (value[0].source_name, value[0].ordinal),
            )
        )

    def search(
        self,
        vector: tuple[float, ...],
        *,
        limit: int,
        source_ids: set[str] | None = None,
    ) -> list[VectorMatch]:
        if limit <= 0:
            return []
        matches = [
            VectorMatch(segment=segment, vector_score=sum(a * b for a, b in zip(vector, stored)))
            for segment, stored in self._segments.values()
            if source_ids is None or segment.source_id in source_ids
        ]
        return sorted(matches, key=lambda match: match.vector_score, reverse=True)[:limit]


class QdrantVectorStore:
    """Small Qdrant REST adapter with explicit failure behavior."""

    def __init__(
        self,
        *,
        base_url: str,
        collection: str,
        embedder: SparseHashEmbedder,
        api_key: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        headers = {"api-key": api_key} if api_key else None
        self._client = client or httpx.Client(headers=headers, timeout=10)
        self._collection = collection
        self._embedder = embedder

    def _request(self, method: str, path: str, *, json: dict | None = None) -> dict:
        try:
            response = self._client.request(method, f"{self._base_url}{path}", json=json)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise VectorStoreUnavailable(f"Qdrant request failed: {method} {path}") from exc
        return payload

    def ensure_collection(self) -> None:
        exists = self._request(
            "GET",
            f"/collections/{self._collection}/exists",
        )
        if exists.get("result", {}).get("exists"):
            return
        self._request(
            "PUT",
            f"/collections/{self._collection}",
            json={
                "vectors": {
                    "size": self._embedder.dimensions,
                    "distance": "Cosine",
                }
            },
        )

    def replace_source(self, source: ParsedSource) -> None:
        base_path = f"/collections/{self._collection}/points"
        self._request(
            "POST",
            f"{base_path}/delete?wait=true",
            json={
                "filter": {
                    "must": [{"key": "source_id", "match": {"value": source.source_id}}]
                }
            },
        )
        points = [
            {
                "id": str(uuid.uuid5(uuid.NAMESPACE_URL, segment.segment_id)),
                "vector": list(self._embedder.embed(segment.evidence_text)),
                "payload": segment.model_dump(mode="json"),
            }
            for segment in source.segments
        ]
        self._request("PUT", f"{base_path}?wait=true", json={"points": points})

    def search(
        self,
        vector: tuple[float, ...],
        *,
        limit: int,
        source_ids: set[str] | None = None,
    ) -> list[VectorMatch]:
        body: dict = {"vector": list(vector), "limit": limit, "with_payload": True}
        if source_ids:
            body["filter"] = {
                "must": [{"key": "source_id", "match": {"any": sorted(source_ids)}}]
            }
        payload = self._request(
            "POST",
            f"/collections/{self._collection}/points/search",
            json=body,
        )
        return [
            VectorMatch(
                segment=Segment.model_validate(item["payload"]),
                vector_score=float(item["score"]),
            )
            for item in payload.get("result", [])
        ]
