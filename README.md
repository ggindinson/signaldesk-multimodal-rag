# SignalDesk — Multimodal Video RAG Demo

SignalDesk is a small, dependency-free portfolio proof of concept for inspectable multimodal retrieval. It demonstrates how transcript text, OCR, visual frame descriptions, timestamps, and documentation can be searched together and returned as grounded answers with citations.

![SignalDesk interface](assets/signaldesk-overview.png)

## Run locally

```powershell
python -m http.server 8765
```

Open `http://127.0.0.1:8765/` and select one of the example questions.

No package installation, API key, or build step is required. Automated tests use Node's built-in test runner:

```powershell
node --test
```

## Implemented in this PoC

- weighted retrieval over transcript, OCR, visual descriptions, tags, and titles;
- timestamped citations connected to inspectable source segments;
- a representative ingestion trace containing scene-change, audio-cue, visual-event burst, and periodic-frame captures;
- grounded deterministic answers for the included sample index;
- refusal when the index does not contain sufficient evidence;
- responsive and keyboard-accessible interface.

## Deliberately simulated

The sample content is already indexed. This browser PoC does not decode arbitrary videos, call a vision model, create embeddings, or connect to Qdrant/Claude/Gemini. Those services belong in the production implementation and require credentials, compute, storage, and a representative evaluation dataset.

## Production mapping

| PoC element | Production component |
|---|---|
| Sample segment objects | PostgreSQL canonical ingestion records |
| Weighted local retrieval | Qdrant dense/sparse retrieval plus reranking |
| Prepared OCR/frame descriptions | Resumable video workers, OCR, and a vision-capable model |
| Deterministic answer text | Claude/Gemini grounded generation with a citation schema |
| In-browser inspection | Authenticated two-user application with shared collection permissions |

For the architectural rationale and scale path, see [CASE_STUDY.md](CASE_STUDY.md).
