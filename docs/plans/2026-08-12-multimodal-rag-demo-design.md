# Multimodal Video RAG Demo Design

## Purpose

Create a small, self-contained portfolio demo for a prospective client. The demo must make the retrieval flow tangible without claiming that a browser-only proof of concept is the production pipeline.

## Product surface

The application presents a shared knowledge base containing a sample trading lesson and Pine Script documentation. A user can inspect indexed segments, see the transcript, OCR text, visual frame description, and timestamp, then ask questions. Answers cite the exact source segments and jump back to their timestamps.

The interface also shows an ingestion trace covering scene changes, periodic safety frames, audio-cue capture, OCR, vision description, semantic segmentation, and indexing. This trace is representative sample data so the application can run without external services or downloaded dependencies.

## Architecture

The deliverable is a static HTML/CSS/JavaScript application. Its retrieval layer tokenizes the question and ranks sample multimodal segments by weighted overlap across transcript, OCR, visual description, tags, and title. Answers are assembled only from retrieved segments and retain source citations.

The README maps the PoC components to a production architecture: resumable Python workers, object storage, PostgreSQL for canonical state, Qdrant for vectors and payload filtering, Claude/Gemini for grounded answer generation, and a vision-capable model for frame descriptions.

## Safety and honesty

- The UI labels the project as a portfolio PoC.
- It does not claim to process arbitrary uploaded video in the browser.
- Unknown questions return an insufficient-evidence response.
- Every supported answer includes timestamped citations.
- The production architecture is described separately from implemented PoC behavior.

## Verification

Automated Node tests cover multimodal ranking, source citations, and insufficient-evidence behavior. A browser smoke test verifies the main user flow and visual layout at desktop and mobile widths.
