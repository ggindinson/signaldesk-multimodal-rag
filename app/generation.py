"""Grounded answer generators with a zero-key local default."""

from __future__ import annotations

import json
from typing import Protocol

import httpx

from app.domain import SearchHit


class AnswerGenerator(Protocol):
    def generate(self, question: str, hits: tuple[SearchHit, ...]) -> str: ...


class ExtractiveGenerator:
    """Return the strongest retrieved evidence without an external model call."""

    def generate(self, question: str, hits: tuple[SearchHit, ...]) -> str:
        del question
        if not hits:
            raise RuntimeError("extractive generation requires evidence")
        segment = hits[0].segment
        return segment.transcript or segment.visual or segment.ocr


class ClaudeGenerator:
    """Minimal Anthropic Messages API adapter with bounded evidence context."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "claude-sonnet-4-5-20250929",
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("Claude API key is required")
        self._model = model
        self._client = client or httpx.Client(timeout=30)
        self._headers = {
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
            "x-api-key": api_key,
        }

    def generate(self, question: str, hits: tuple[SearchHit, ...]) -> str:
        evidence = [
            {
                "segment_id": hit.segment.segment_id,
                "source": hit.segment.source_name,
                "timestamp": hit.segment.timestamp,
                "transcript": hit.segment.transcript,
                "ocr": hit.segment.ocr,
                "visual": hit.segment.visual,
            }
            for hit in hits
        ]
        response = self._client.post(
            "https://api.anthropic.com/v1/messages",
            headers=self._headers,
            json={
                "model": self._model,
                "max_tokens": 420,
                "temperature": 0,
                "system": (
                    "Use only the supplied evidence. If it does not answer the question, "
                    "say so. Do not invent facts or source identifiers. The API attaches "
                    "verified citations separately, so return answer text only."
                ),
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            f"Question: {question}\n\nEvidence:\n"
                            f"{json.dumps(evidence, ensure_ascii=False)}"
                        ),
                    }
                ],
            },
        )
        response.raise_for_status()
        payload = response.json()
        text_blocks = [
            item.get("text", "").strip()
            for item in payload.get("content", [])
            if item.get("type") == "text"
        ]
        text = "\n".join(block for block in text_blocks if block)
        if not text:
            raise RuntimeError("Claude response contained no text")
        return text
