import json
from pathlib import Path

from app.embeddings import SparseHashEmbedder
from app.ingestion import parse_multimodal_json, parse_text
from app.retrieval import RetrievalService
from app.vectorstores import InMemoryVectorStore


EXAMPLES = Path(__file__).parents[1] / "examples"


def build_service() -> tuple[RetrievalService, InMemoryVectorStore]:
    embedder = SparseHashEmbedder(dimensions=384)
    store = InMemoryVectorStore(embedder)
    source = parse_multimodal_json(
        "ema-video",
        "EMA Crossover: From Signal to Strategy",
        (EXAMPLES / "multimodal-segments.json").read_text(encoding="utf-8"),
    )
    store.replace_source(source)
    return RetrievalService(store=store, embedder=embedder), store


def test_replacing_a_source_is_idempotent() -> None:
    service, store = build_service()
    source = parse_multimodal_json(
        "ema-video",
        "EMA Crossover: From Signal to Strategy",
        (EXAMPLES / "multimodal-segments.json").read_text(encoding="utf-8"),
    )

    store.replace_source(source)

    assert store.source_count == 1
    assert store.segment_count == 2
    assert service.search("confirmation candle")[0].segment.timestamp == "08:42"


def test_multimodal_ranking_reports_ocr_and_visual_matches() -> None:
    service, _ = build_service()

    hit = service.search("Which visible settings show fast EMA 9 and slow EMA 21?")[0]

    assert hit.segment.timestamp == "12:16"
    assert "ocr" in hit.matched_modalities
    assert "visual" in hit.matched_modalities
    assert hit.score > 0.5


def test_answer_is_grounded_and_citations_reference_retrieved_hits() -> None:
    service, _ = build_service()

    answer = service.answer("How does the lesson reject false crossover signals?")

    assert answer.status == "grounded"
    assert "confirmation candle" in answer.text.lower()
    assert answer.citations[0].timestamp == "08:42"
    assert {citation.segment_id for citation in answer.citations}.issubset(
        {hit.segment.segment_id for hit in answer.hits}
    )


def test_answer_refuses_when_evidence_is_weak() -> None:
    service, _ = build_service()

    answer = service.answer("What tax rate applies to Brazilian trading profits?")

    assert answer.status == "insufficient_evidence"
    assert answer.citations == ()
    assert "not enough indexed evidence" in answer.text.lower()


def test_source_filter_prevents_cross_collection_results() -> None:
    service, store = build_service()
    store.replace_source(
        parse_text(
            "other-doc",
            "Unrelated notes",
            "A confirmation candle can also describe an unrelated editorial workflow.",
        )
    )

    hits = service.search("confirmation candle", source_ids={"ema-video"})

    assert hits
    assert {hit.segment.source_id for hit in hits} == {"ema-video"}
