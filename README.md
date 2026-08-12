# SignalDesk — Multimodal Video RAG

[![CI](https://github.com/ggindinson/signaldesk-multimodal-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/ggindinson/signaldesk-multimodal-rag/actions/workflows/ci.yml)

A runnable vertical slice for timestamp-aware retrieval across transcripts, OCR, visual frame descriptions, and technical documents. SignalDesk ingests real source payloads, performs hybrid evidence retrieval, refuses unsupported questions, and returns citations that open the exact retrieved segment.

![SignalDesk evidence inspector](assets/signaldesk-overview.png)

## Why this repository exists

Transcript-only RAG loses information that lives on screen: settings panels, chart state, code, labels, and diagrams. SignalDesk uses one provenance-preserving segment contract that joins transcript text, OCR, visual description, timestamp, capture reason, and tags. That contract can be populated by a production video pipeline without coupling retrieval to a specific vision provider.

## What is real

- FastAPI service with health, ingestion, source-listing, query, and OpenAPI endpoints.
- SRT, Markdown/text, and structured multimodal JSON ingestion.
- Stable content-derived segment IDs and idempotent source replacement.
- Deterministic local embeddings plus field-aware hybrid retrieval.
- A tested Qdrant REST adapter with collection setup, payload filtering, upsert, and search.
- Evidence thresholds, explicit refusal, and application-controlled citations.
- Optional Claude Messages API generation over bounded retrieved context.
- API-backed responsive evidence inspector.
- Python and Node test suites, Docker Compose, and GitHub Actions CI.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.api:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). No model key or vector database is required in the default mode.

Run all tests:

```bash
python -m pytest -q
node --test
```

## Qdrant mode

```bash
docker compose up --build
```

The Compose stack waits for Qdrant health, creates a 384-dimensional cosine collection when absent, and starts SignalDesk at [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Optional Claude generation

The safe local default is extractive generation. To exercise the real Claude adapter, configure:

```bash
SIGNALDESK_GENERATOR=claude
ANTHROPIC_API_KEY=your-key
ANTHROPIC_MODEL=claude-sonnet-4-5-20250929
```

Retrieval and citation selection remain application-controlled. Claude receives only the bounded retrieved segments and cannot introduce citation IDs.

## Source formats

- `text` / `markdown` — deterministic word-bounded document chunks.
- `srt` / `vtt` — subtitle cues with normalized timestamps.
- `multimodal_json` — transcript, OCR, visual description, timestamp, tags, and capture reason.

See [API examples](docs/api.md) and the [architecture rationale](docs/architecture.md).

## What is not implemented

This repository does not pretend to be a completed 622-hour video deployment. It does not decode arbitrary videos, run Whisper, perform scene detection, OCR frames, or call a vision model. Those belong in resumable workers that produce the implemented multimodal ingestion contract. Authentication and two-user shared-collection permissions are also production milestones, not fabricated portfolio features.

The included dataset is synthetic. The local embedder favors reproducibility and inspectability over semantic benchmark quality. A production deployment should benchmark an embedding/reranking stack on representative questions before processing the entire corpus.

## Repository map

```text
app/                 Domain, ingestion, retrieval, generation, vector stores, API
examples/            Synthetic SRT, Markdown, and multimodal source payloads
src/ + index.html    API-backed evidence inspector
tests_python/        Unit, integration, provider-contract, and repository tests
tests/               Browser-client contract tests
docs/                Architecture and API documentation
```

## License

MIT
