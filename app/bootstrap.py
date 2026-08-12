"""Application composition and deterministic sample seeding."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.domain import ParsedSource
from app.embeddings import SparseHashEmbedder
from app.ingestion import parse_multimodal_json, parse_srt, parse_text
from app.retrieval import RetrievalService
from app.vectorstores import InMemoryVectorStore


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(slots=True)
class Runtime:
    embedder: SparseHashEmbedder
    store: InMemoryVectorStore
    retrieval: RetrievalService
    sources: dict[str, ParsedSource] = field(default_factory=dict)
    vector_store_name: str = "memory"

    def ingest(self, source: ParsedSource) -> bool:
        replaced = source.source_id in self.sources
        self.store.replace_source(source)
        self.sources[source.source_id] = source
        return replaced


def build_runtime(*, seed: bool = True) -> Runtime:
    embedder = SparseHashEmbedder(dimensions=384)
    store = InMemoryVectorStore(embedder)
    runtime = Runtime(
        embedder=embedder,
        store=store,
        retrieval=RetrievalService(store=store, embedder=embedder),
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
