# API

Interactive OpenAPI documentation is available at `/docs` when the service is running.

## `GET /api/health`

Returns readiness and the active index mode.

```json
{
  "status": "ready",
  "vector_store": "memory",
  "sources": 3,
  "segments": 6
}
```

## `GET /api/sources`

Lists normalized sources, checksums, source types, and segment counts.

## `POST /api/sources`

Ingests or idempotently replaces one source. Supported formats are `text`, `markdown`, `srt`, `vtt`, and `multimodal_json`.

```bash
curl -X POST http://127.0.0.1:8000/api/sources \
  -H "content-type: application/json" \
  -d '{
    "source_id": "lesson-01",
    "source_name": "EMA lesson",
    "format": "multimodal_json",
    "content": "{\"segments\":[{\"timestamp\":\"08:42\",\"transcript\":\"Wait for candle confirmation.\",\"ocr\":\"Confirm on close\",\"visual\":\"Green candle above both EMA lines\"}]}"
  }'
```

The response includes the canonical checksum, segment count, and whether an existing source was replaced.

## `POST /api/query`

Retrieves evidence and returns either a grounded answer with citations or an explicit refusal.

```bash
curl -X POST http://127.0.0.1:8000/api/query \
  -H "content-type: application/json" \
  -d '{"question":"Which EMA settings are visible?"}'
```

An optional `source_ids` array limits retrieval to specific sources. Every hit exposes its complete provenance and inspectable score.

## Error behavior

- `422` for unsupported formats, malformed timestamps, empty evidence, oversized payloads, and blank questions.
- `503` is the intended production mapping for external vector-store or model-provider unavailability.
- Weak evidence is a successful `200` response with `status: insufficient_evidence`, not a fabricated answer.
