# SignalDesk Production Vertical Slice Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the prepared-index browser demo with a runnable API-backed RAG vertical slice that ingests timestamped sources, retrieves multimodal evidence, returns citations, and documents a credible Qdrant production path.

**Architecture:** A Python package owns format parsing, stable chunking, indexing, hybrid retrieval, and answer contracts. FastAPI exposes the application and serves the existing static UI; an in-memory index keeps local review immediate while a Qdrant HTTP adapter and Docker Compose describe the deployment path. Tests drive each behavior before implementation.

**Tech Stack:** Python 3.12, FastAPI, Pydantic, pytest, HTTPX, vanilla JavaScript, Qdrant REST API, Docker Compose, GitHub Actions.

---

### Task 1: Domain models and timestamp-aware ingestion

**Files:**
- Create: `pyproject.toml`
- Create: `app/__init__.py`
- Create: `app/domain.py`
- Create: `app/ingestion.py`
- Create: `tests_python/test_ingestion.py`
- Create: `examples/ema-crossover.srt`
- Create: `examples/pine-strategy.md`
- Create: `examples/multimodal-segments.json`

1. Write failing tests for SRT parsing, text chunking, structured multimodal parsing, stable segment IDs, and invalid timestamps.
2. Run `python -m pytest tests_python/test_ingestion.py -q` and confirm the imports fail.
3. Implement immutable models, parsers, validation, and deterministic segment IDs.
4. Run the ingestion tests and commit when green.

### Task 2: Index contract and evidence-bound retrieval

**Files:**
- Create: `app/embeddings.py`
- Create: `app/vectorstores.py`
- Create: `app/retrieval.py`
- Create: `tests_python/test_retrieval.py`
- Create: `tests_python/test_qdrant.py`

1. Write failing tests for idempotent replacement, multimodal ranking, weak-evidence refusal, citation integrity, and Qdrant request payloads.
2. Run the focused tests and confirm expected failures.
3. Implement deterministic sparse embeddings, hybrid scoring, the in-memory store, cited-answer service, and Qdrant adapter.
4. Run the focused tests and commit when green.

### Task 3: FastAPI application and end-to-end contract

**Files:**
- Create: `app/api.py`
- Create: `app/bootstrap.py`
- Create: `tests_python/test_api.py`
- Modify: `src/app.mjs`
- Modify: `index.html`

1. Write failing API tests for health, source ingestion/listing, querying, validation errors, and static delivery.
2. Implement the application factory, dependency wiring, endpoints, seed data, and static hosting.
3. Replace the browser-only retrieval call with API requests while keeping a visible failure state.
4. Run Python and Node tests, then commit.

### Task 4: Deployment, CI, and engineering documentation

**Files:**
- Create: `Dockerfile`
- Create: `docker-compose.yml`
- Create: `.dockerignore`
- Create: `.env.example`
- Create: `.github/workflows/ci.yml`
- Create: `docs/architecture.md`
- Create: `docs/api.md`
- Modify: `README.md`
- Modify: `CASE_STUDY.md`

1. Add tests or static assertions for required deployment and CI contracts.
2. Add Qdrant health checks, environment configuration, non-root container execution, and CI commands.
3. Rewrite documentation around verified functionality, quick start, architecture boundaries, API examples, and honest limitations.
4. Run all tests, lint-like checks, and browser smoke tests; commit.

### Task 5: GitHub publication

1. Review the complete diff for secrets, generated files, misleading claims, and broken links.
2. Run all tests from a clean command invocation and record results.
3. Create the public GitHub repository `ggindinson/signaldesk-multimodal-rag` with a clear description and topics.
4. Push `codex/multimodal-rag-demo` as the repository's `main` branch.
5. Verify the public README and repository URL.
