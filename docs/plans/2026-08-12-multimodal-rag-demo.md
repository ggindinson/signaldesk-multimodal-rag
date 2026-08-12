# Multimodal Video RAG Demo Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a dependency-free portfolio PoC that demonstrates timestamped multimodal retrieval and cited answers over representative video and Pine Script content.

**Architecture:** A static single-page UI imports a small JavaScript retrieval module and representative indexed segments. Retrieval ranks transcript, OCR, visual-description, and tag fields; answer generation is deterministic and evidence-bound. A README clearly maps the PoC to the proposed Qdrant production architecture.

**Tech Stack:** HTML5, CSS, vanilla JavaScript ES modules, Node's built-in test runner, Python's built-in HTTP server for local preview.

---

### Task 1: Evidence-bound retrieval core

**Files:**
- Create: `tests/retrieval.test.mjs`
- Create: `src/retrieval.mjs`
- Create: `src/sample-data.mjs`

1. Write failing tests for ranked multimodal search, timestamped citations, and an insufficient-evidence response.
2. Run `node --test tests/retrieval.test.mjs` and confirm it fails because the module is missing.
3. Implement the smallest weighted retrieval and cited-answer API that passes.
4. Run the tests and confirm all pass.

### Task 2: Interactive portfolio UI

**Files:**
- Create: `index.html`
- Create: `styles.css`
- Create: `src/app.mjs`
- Create: `tests/static-app.test.mjs`

1. Write a failing static contract test for the required product labels and module references.
2. Implement the responsive knowledge-base, ingestion trace, segment inspector, example prompts, grounded answer, and citation interactions.
3. Run the complete test suite.

### Task 3: Honest case documentation

**Files:**
- Create: `README.md`
- Create: `CASE_STUDY.md`

1. Document what the PoC implements and what is simulated.
2. Describe the production Qdrant architecture, scaling path, and how to run the demo.
3. Run tests and a browser smoke test at desktop and mobile widths.
4. Commit the finished case.
