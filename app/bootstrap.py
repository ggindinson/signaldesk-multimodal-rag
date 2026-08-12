"""Application composition and deterministic sample seeding."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from app.domain import ParsedSource
from app.embeddings import SparseHashEmbedder
from app.generation import ClaudeGenerator, ExtractiveGenerator
from app.ingestion import parse_multimodal_json, parse_srt, parse_text
from app.retrieval import RetrievalService
from app.vectorstores import InMemoryVectorStore, QdrantVectorStore, VectorStore


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(slots=True)
class Runtime:
    embedder: SparseHashEmbedder
    store: VectorStore
    retrieval: RetrievalService
    sources: dict[str, ParsedSource] = field(default_factory=dict)
    vector_store_name: str = "memory"

    def ingest(self, source: ParsedSource) -> bool:
        replaced = source.source_id in self.sources
        self.store.replace_source(source)
        self.sources[source.source_id] = source
        return replaced

    @property
    def segment_count(self) -> int:
        return sum(len(source.segments) for source in self.sources.values())


def build_runtime(*, seed: bool = True) -> Runtime:
    embedder = SparseHashEmbedder(dimensions=384)
    vector_store_name = os.getenv("SIGNALDESK_VECTOR_STORE", "memory").strip().lower()
    if vector_store_name == "qdrant":
        store: VectorStore = QdrantVectorStore(
            base_url=os.getenv("QDRANT_URL", "http://127.0.0.1:6333"),
            collection=os.getenv("QDRANT_COLLECTION", "signaldesk"),
            api_key=os.getenv("QDRANT_API_KEY") or None,
            embedder=embedder,
        )
        store.ensure_collection()
    elif vector_store_name == "memory":
        store = InMemoryVectorStore(embedder)
    else:
        raise ValueError(f"unsupported SIGNALDESK_VECTOR_STORE: {vector_store_name}")
    generator_name = os.getenv("SIGNALDESK_GENERATOR", "extractive").strip().lower()
    if generator_name == "claude":
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        generator = ClaudeGenerator(
            api_key=api_key,
            model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929"),
        )
    elif generator_name == "extractive":
        generator = ExtractiveGenerator()
    else:
        raise ValueError(f"unsupported SIGNALDESK_GENERATOR: {generator_name}")
    runtime = Runtime(
        embedder=embedder,
        store=store,
        retrieval=RetrievalService(store=store, embedder=embedder, generator=generator),
        vector_store_name=vector_store_name,
    )
    if seed:
        examples = PROJECT_ROOT / "examples"
        runtime.ingest(
            parse_multimodal_json(
                "ema-video",
                "EMA Crossover: From Signal to Strategy",
                (examples / "multimodal-segments.json").read_text(encoding="utf-8"),
            )
        )
        runtime.ingest(
            parse_text(
                "pine-docs",
                "Pine Script Strategy Concepts",
                (examples / "pine-strategy.md").read_text(encoding="utf-8"),
            )
        )
        runtime.ingest(
            parse_srt(
                "ema-subtitles",
                "EMA Crossover Transcript",
                (examples / "ema-crossover.srt").read_text(encoding="utf-8"),
            )
        )
    return runtime
