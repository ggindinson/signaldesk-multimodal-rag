# Architecture

SignalDesk is a bounded vertical slice of a multimodal retrieval system. It runs locally without credentials, while the same application contracts support Qdrant and Claude when explicitly configured.

```mermaid
flowchart LR
    A[Text / Markdown / SRT / Multimodal JSON] --> B[Format parsers]
    B --> C[Stable timestamp-aware segments]
    C --> D[Deterministic local embedder]
    D --> E{Vector store}
    E -->|default| F[In-memory index]
    E -->|configured| G[Qdrant]
    H[Question] --> I[Hybrid retrieval]
    F --> I
    G --> I
    I --> J{Evidence threshold}
    J -->|weak| K[Insufficient evidence]
    J -->|strong| L{Generator}
    L -->|default| M[Extractive answer]
    L -->|configured| N[Claude Messages API]
    M --> O[Verified citations]
    N --> O
```

## Implemented boundaries

### Ingestion

`app/ingestion.py` parses plain text, Markdown, SRT/VTT-style subtitle cues, and structured multimodal JSON. Every segment receives a content-derived ID and preserves source, timestamp, modality fields, tags, and capture reason. Re-ingesting the same `source_id` replaces its segments rather than appending duplicates.

### Retrieval

The default `SparseHashEmbedder` uses inspectable feature hashing over tokens and bigrams. It is appropriate for deterministic local tests, not a claim of state-of-the-art semantic quality. Retrieval combines vector similarity with field-aware lexical evidence. OCR and tag matches receive slightly higher weights because short visual labels are otherwise easily diluted by transcript text.

### Vector stores

The in-memory adapter provides a zero-setup runnable path. The Qdrant adapter creates the collection with the configured vector size, replaces sources through payload filtering, upserts provenance-rich payloads, and retrieves with optional source filters. External failures raise an explicit unavailable error; the service never silently changes stores.

### Generation and citations

Extractive generation is the safe default. The optional Claude adapter sends only the bounded retrieved context, instructs the model not to invent evidence, and keeps citations under application control. Returned citation IDs are constructed from retrieved hits rather than accepted from model text.

## Production topology

For a growing library, PostgreSQL should own canonical state: users, shared-collection permissions, source checksums, ingestion jobs, retry state, model versions, and audit events. Object storage should own original media, audio, and sampled frames. Independent workers should perform transcription, scene detection, periodic safety frames, audio-cue capture, OCR, and vision description before posting normalized segments to the same ingestion contract. Qdrant owns searchable vectors and filterable evidence payloads.

This separation matters because a vector store is not a reliable job scheduler or source-of-truth database. It also makes reprocessing one modality or model version possible without losing operational history.

## Scale strategy

The first production benchmark should use 3–5 representative videos. It should measure frame-selection recall, OCR quality, transcript alignment, embedding cost, retrieval accuracy, and end-to-end throughput. Only after segmentation and model versions are locked should the full 622-hour resumable import begin.

## Threat and failure posture

- Weak retrieval returns `insufficient_evidence`.
- Invalid timestamps and empty evidence fail at ingestion.
- Source content is capped at the HTTP boundary.
- Provider keys come only from environment variables.
- Qdrant mode fails closed if the external store is unavailable.
- Citation identifiers are application-generated and provenance-preserving.
- The portfolio dataset is synthetic and contains no client data.
