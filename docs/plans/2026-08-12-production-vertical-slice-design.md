# SignalDesk Production Vertical Slice Design

## Goal

Turn the existing browser-only portfolio proof of concept into a credible, runnable vertical slice of a multimodal RAG system. A technical reviewer should be able to inspect the code, run the tests without paid credentials, start the service locally, ingest representative sources, and verify evidence-bound retrieval through the API and interface.

## Scope

The vertical slice implements real ingestion for UTF-8 text, Markdown, SRT/VTT transcripts, and structured multimodal JSON. Each source is normalized into timestamp-aware segments, chunked deterministically, indexed through a replaceable vector-store contract, and exposed through a FastAPI service. The default local mode uses an in-process sparse embedding and cosine search so the repository works immediately. A Qdrant adapter and Docker Compose configuration demonstrate the production storage path without making Qdrant mandatory for tests or review.

The existing interface becomes an API client. It lists sources, submits questions, shows returned citations, and inspects transcript, OCR, and visual-description evidence.

## Architecture

- `app/domain`: immutable source, segment, citation, and answer models.
- `app/ingestion`: format parsers, deterministic chunking, multimodal normalization, and idempotent source replacement.
- `app/retrieval`: token embeddings, hybrid scoring, evidence thresholds, and cited answer assembly.
- `app/vectorstores`: a protocol, in-memory implementation, and Qdrant HTTP adapter.
- `app/api`: FastAPI application, request validation, health/readiness, source ingestion, listing, and query endpoints.
- `web`: the existing static interface adapted to the API.

PostgreSQL remains the recommended canonical store for a full deployment, but is not added to this bounded demo because the essential source and job-state contracts can be shown without duplicating infrastructure. The architecture documentation explains where it belongs.

## Data flow

1. A client posts a source document or structured multimodal payload.
2. The parser validates the format, normalizes timestamps and modality fields, and derives a stable checksum.
3. The chunker produces stable segment IDs and preserves provenance.
4. The index replaces all segments for that source idempotently.
5. A query is embedded and scored across transcript, OCR, visual, title, and tag evidence.
6. The answer service rejects weak retrieval or returns a concise evidence-bound synthesis with timestamped citations.

## Production extension points

Real video processing enters through the same structured multimodal contract. Separate workers would perform scene detection, periodic safety-frame sampling, audio-cue detection, OCR, and vision description before posting normalized segments. Qdrant stores vectors and filterable payloads; PostgreSQL owns source, ingestion-job, permission, model-version, retry, and audit state.

## Reliability and security

- Payload sizes and supported formats are validated.
- Source replacement is idempotent and does not duplicate chunks.
- Missing or weak evidence returns `insufficient_evidence`.
- Citations can reference only retrieved segments.
- Qdrant failures are surfaced as unavailable rather than silently changing stores.
- API secrets and model credentials remain outside the repository.
- The demo contains no upload of client data and no fabricated production metrics.

## Verification

Tests cover parsers, timestamp preservation, deterministic IDs, idempotent replacement, multimodal ranking, evidence refusal, Qdrant request shape, and API end-to-end behavior. GitHub Actions runs the dependency-free domain tests and the Python API suite. Browser smoke tests verify the existing frontend against the running API at desktop and mobile sizes.
