"""Domain models shared by ingestion, retrieval, and the HTTP API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


SourceType = Literal["text", "transcript", "multimodal"]


class Segment(BaseModel):
    """One independently retrievable, provenance-preserving evidence unit."""

    model_config = ConfigDict(frozen=True)

    segment_id: str
    source_id: str
    source_name: str
    source_type: SourceType
    ordinal: int = Field(ge=0)
    timestamp: str | None = None
    start_seconds: float | None = Field(default=None, ge=0)
    transcript: str = ""
    ocr: str = ""
    visual: str = ""
    tags: tuple[str, ...] = ()
    capture_reason: str = "source chunk"

    @property
    def evidence_text(self) -> str:
        return " ".join(
            part
            for part in (
                self.source_name,
                self.transcript,
                self.ocr,
                self.visual,
                " ".join(self.tags),
            )
            if part
        )


class ParsedSource(BaseModel):
    """A validated source and the segments produced from it."""

    model_config = ConfigDict(frozen=True)

    source_id: str
    source_name: str
    source_type: SourceType
    checksum: str
    segments: tuple[Segment, ...]


class SearchHit(BaseModel):
    """A retrieved segment plus inspectable scoring details."""

    model_config = ConfigDict(frozen=True)

    segment: Segment
    score: float = Field(ge=0)
    matched_modalities: tuple[str, ...] = ()


class Citation(BaseModel):
    """A client-safe citation derived from a retrieved segment."""

    model_config = ConfigDict(frozen=True)

    segment_id: str
    source_id: str
    source_name: str
    timestamp: str | None
    modalities: tuple[str, ...]


class Answer(BaseModel):
    """An evidence-bound answer or an explicit refusal."""

    model_config = ConfigDict(frozen=True)

    status: Literal["grounded", "insufficient_evidence"]
    text: str
    citations: tuple[Citation, ...] = ()
    hits: tuple[SearchHit, ...] = ()
