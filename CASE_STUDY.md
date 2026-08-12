# Case Study: Inspectable Multimodal Retrieval

## Problem

Long technical videos contain evidence in several places at once: spoken explanation, text rendered inside tools, changing charts, and official documentation. Transcript-only RAG loses the visual settings and chart state that give many answers their meaning.

## Demonstrated approach

SignalDesk represents each indexed segment as one timestamp-linked unit containing:

- transcript text;
- OCR captured from the frame;
- a visual frame description;
- capture reason and semantic tags;
- canonical source and timestamp.

The PoC ranks these fields with different weights. The assistant then answers only when the strongest retrieved segment crosses an evidence threshold. Each answer carries source metadata back into the evidence inspector. This keeps the retrieval process visible and makes incorrect evidence easier to diagnose.

## Production design for a growing video library

For hundreds and eventually thousands of video hours, I would separate canonical ingestion state from retrieval:

1. PostgreSQL owns videos, files, checksums, jobs, segments, model versions, permissions, and retry state.
2. Object storage owns original media, extracted audio, and selected frames.
3. Resumable workers run transcript alignment, scene-change detection, periodic safety frames, audio-cue capture, burst selection, OCR, and visual description.
4. Qdrant stores transcript, OCR, and visual-description vectors with video, timestamp, modality, version, and access payloads.
5. Retrieval combines dense similarity, keyword evidence, payload filters, diversity rules, and reranking.
6. Claude or Gemini receives a bounded context schema and must return citation IDs that exist in the retrieved set.

Qdrant makes sense at this scale because payload filtering, multiple vector representations, collection management, and independent vector scaling are useful. PostgreSQL should still remain the source of truth rather than forcing operational ingestion state into the vector store.

## Scaling safeguard

The complete 622-hour import should not be the first run. I would benchmark a representative 3–5-video set, measure transcription/OCR/vision cost and throughput, evaluate retrieval questions, and lock model and segmentation versions before starting the resumable bulk job.

## Scope boundary

This repository is a portfolio PoC, not evidence of a completed 622-hour production deployment. It demonstrates the data model, retrieval behavior, citation contract, failure posture, and user experience that would guide that implementation.
