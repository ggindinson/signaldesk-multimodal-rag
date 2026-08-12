"""Hybrid evidence scoring and citation-safe answer assembly."""

from __future__ import annotations

from app.domain import Answer, Citation, SearchHit, Segment
from app.embeddings import SparseHashEmbedder, tokenize
from app.generation import AnswerGenerator, ExtractiveGenerator
from app.vectorstores import VectorStore


_FIELD_WEIGHTS = {
    "transcript": 1.0,
    "ocr": 1.25,
    "visual": 1.1,
    "tags": 1.35,
}


def _field_tokens(segment: Segment, field: str) -> set[str]:
    value = segment.tags if field == "tags" else getattr(segment, field)
    text = " ".join(value) if isinstance(value, tuple) else value
    return set(tokenize(text))


class RetrievalService:
    def __init__(
        self,
        *,
        store: VectorStore,
        embedder: SparseHashEmbedder,
        generator: AnswerGenerator | None = None,
        evidence_threshold: float = 0.24,
    ) -> None:
        self._store = store
        self._embedder = embedder
        self._generator = generator or ExtractiveGenerator()
        self._evidence_threshold = evidence_threshold

    def search(
        self,
        question: str,
        *,
        limit: int = 4,
        source_ids: set[str] | None = None,
    ) -> tuple[SearchHit, ...]:
        question_tokens = set(tokenize(question))
        if not question_tokens:
            return ()
        vector_matches = self._store.search(
            self._embedder.embed(question),
            limit=max(limit * 3, limit),
            source_ids=source_ids,
        )
        hits: list[SearchHit] = []
        for match in vector_matches:
            matched_modalities: list[str] = []
            weighted_matches = 0.0
            for field, weight in _FIELD_WEIGHTS.items():
                overlap = question_tokens & _field_tokens(match.segment, field)
                if overlap:
                    weighted_matches += len(overlap) * weight
                    if field in {"transcript", "ocr", "visual"}:
                        matched_modalities.append(field)
            lexical_score = min(1.0, weighted_matches / max(2.0, len(question_tokens) * 0.65))
            score = max(0.0, 0.58 * match.vector_score + 0.72 * lexical_score)
            hits.append(
                SearchHit(
                    segment=match.segment,
                    score=score,
                    matched_modalities=tuple(matched_modalities),
                )
            )
        return tuple(sorted(hits, key=lambda hit: hit.score, reverse=True)[:limit])

    def answer(
        self,
        question: str,
        *,
        source_ids: set[str] | None = None,
    ) -> Answer:
        hits = self.search(question, source_ids=source_ids)
        if not hits or hits[0].score < self._evidence_threshold:
            return Answer(
                status="insufficient_evidence",
                text=(
                    "There is not enough indexed evidence to answer that question. "
                    "Add a relevant source or refine the query."
                ),
                hits=hits,
            )

        cited_hits = tuple(hit for hit in hits[:2] if hit.score >= self._evidence_threshold)
        citations = tuple(
            Citation(
                segment_id=hit.segment.segment_id,
                source_id=hit.segment.source_id,
                source_name=hit.segment.source_name,
                timestamp=hit.segment.timestamp,
                modalities=hit.matched_modalities,
            )
            for hit in cited_hits
        )
        return Answer(
            status="grounded",
            text=self._generator.generate(question, cited_hits),
            citations=citations,
            hits=hits,
        )
