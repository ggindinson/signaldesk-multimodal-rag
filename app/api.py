"""FastAPI boundary for ingestion, retrieval, and the portfolio interface."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.bootstrap import PROJECT_ROOT, Runtime, build_runtime
from app.domain import Answer
from app.ingestion import parse_multimodal_json, parse_srt, parse_text, parse_vtt


NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class SourceRequest(BaseModel):
    source_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    source_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
    format: Literal["text", "markdown", "srt", "vtt", "multimodal_json"]
    content: Annotated[str, StringConstraints(min_length=1, max_length=2_000_000)]


class SourceResult(BaseModel):
    source_id: str
    source_name: str
    source_type: str
    checksum: str
    segments: int
    replaced: bool


class SourceSummary(BaseModel):
    source_id: str
    source_name: str
    source_type: str
    checksum: str
    segments: int


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2_000)
    source_ids: list[str] | None = None

    @field_validator("question")
    @classmethod
    def question_must_contain_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("question must contain text")
        return value


def _runtime(request: Request) -> Runtime:
    return request.app.state.runtime


def create_app(*, seed: bool = True) -> FastAPI:
    app = FastAPI(
        title="SignalDesk Multimodal RAG",
        version="0.2.0",
        summary="Inspectable multimodal retrieval with timestamped citations",
    )
    app.state.runtime = build_runtime(seed=seed)

    @app.get("/api/health")
    def health(request: Request) -> dict:
        runtime = _runtime(request)
        return {
            "status": "ready",
            "vector_store": runtime.vector_store_name,
            "sources": len(runtime.sources),
            "segments": runtime.segment_count,
        }

    @app.get("/api/sources", response_model=list[SourceSummary])
    def list_sources(request: Request) -> list[SourceSummary]:
        runtime = _runtime(request)
        return [
            SourceSummary(
                source_id=source.source_id,
                source_name=source.source_name,
                source_type=source.source_type,
                checksum=source.checksum,
                segments=len(source.segments),
            )
            for source in sorted(runtime.sources.values(), key=lambda item: item.source_name)
        ]

    @app.post(
        "/api/sources",
        response_model=SourceResult,
        status_code=status.HTTP_201_CREATED,
    )
    def ingest_source(payload: SourceRequest, request: Request) -> SourceResult:
        try:
            if payload.format in {"text", "markdown"}:
                source = parse_text(payload.source_id, payload.source_name, payload.content)
            elif payload.format == "srt":
                source = parse_srt(payload.source_id, payload.source_name, payload.content)
            elif payload.format == "vtt":
                source = parse_vtt(payload.source_id, payload.source_name, payload.content)
            else:
                source = parse_multimodal_json(
                    payload.source_id,
                    payload.source_name,
                    payload.content,
                )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        replaced = _runtime(request).ingest(source)
        return SourceResult(
            source_id=source.source_id,
            source_name=source.source_name,
            source_type=source.source_type,
            checksum=source.checksum,
            segments=len(source.segments),
            replaced=replaced,
        )

    @app.post("/api/query", response_model=Answer)
    def query(payload: QueryRequest, request: Request) -> Answer:
        source_ids = set(payload.source_ids) if payload.source_ids else None
        return _runtime(request).retrieval.answer(payload.question, source_ids=source_ids)

    @app.get("/", include_in_schema=False)
    def interface() -> FileResponse:
        return FileResponse(PROJECT_ROOT / "index.html", media_type="text/html")

    @app.get("/styles.css", include_in_schema=False)
    def stylesheet() -> FileResponse:
        return FileResponse(PROJECT_ROOT / "styles.css", media_type="text/css")

    @app.get("/src/app.mjs", include_in_schema=False)
    def application_script() -> FileResponse:
        return FileResponse(PROJECT_ROOT / "src" / "app.mjs", media_type="text/javascript")

    app.mount("/assets", StaticFiles(directory=PROJECT_ROOT / "assets"), name="assets")
    return app


app = create_app()
