# Case Study: Evidence Before Generation

## The failure mode

Technical training videos distribute meaning across speech and pixels. A transcript might say “use these settings” while the values exist only inside a chart panel. Plain transcript RAG retrieves the sentence but loses the answer.

## The engineering decision

SignalDesk treats one timestamp-linked segment as the atomic unit of provenance. A segment may contain transcript, OCR, visual description, tags, and the reason a frame was captured. Retrieval scores these modalities separately and the interface makes the selected evidence visible instead of hiding it behind an answer.

The key safety rule is simple: missing evidence is not permission to improvise. Weak retrieval returns `insufficient_evidence`. When evidence is strong, the application—not the language model—constructs citations from retrieved segment IDs.

## Implemented vertical slice

The project includes real parsers for SRT, Markdown/text, and structured multimodal payloads; deterministic chunking and IDs; idempotent source replacement; hybrid retrieval; a Qdrant adapter; FastAPI endpoints; an optional Claude adapter; and an API-backed inspector. Provider contracts are tested with intercepted HTTP requests, and the default path runs without downloads, API keys, or external infrastructure.

## Production bridge

In production, resumable media workers would populate the same ingestion contract after transcription, scene-change detection, periodic safety frames, audio-cue capture, OCR, and vision description. PostgreSQL would own job state, permissions, checksums, and model versions; object storage would own media and frames; Qdrant would own searchable vectors and evidence payloads.

The first benchmark should use 3–5 representative videos, not the full 622-hour library. That sample establishes capture recall, OCR quality, alignment accuracy, retrieval metrics, throughput, and cost before the bulk job is allowed to run.

## Honest boundary

This repository demonstrates the end-to-end application contract from normalized evidence through a cited answer. It is not presented as evidence that every upstream video-processing worker or the full corpus migration has already been completed.
