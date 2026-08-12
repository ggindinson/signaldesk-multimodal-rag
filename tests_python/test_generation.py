import json

import httpx

from app.domain import SearchHit
from app.generation import ClaudeGenerator, ExtractiveGenerator
from app.ingestion import parse_text


def sample_hit() -> SearchHit:
    segment = parse_text(
        "docs-1",
        "Pine notes",
        "Wait for the confirmation candle before entering.",
    ).segments[0]
    return SearchHit(segment=segment, score=0.84, matched_modalities=("transcript",))


def test_extractive_generator_returns_strongest_evidence_without_network() -> None:
    text = ExtractiveGenerator().generate("How is entry confirmed?", (sample_hit(),))

    assert text == "Wait for the confirmation candle before entering."


def test_claude_generator_sends_bounded_citation_context() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "content": [
                    {
                        "type": "text",
                        "text": "The entry waits for candle confirmation.",
                    }
                ]
            },
        )

    generator = ClaudeGenerator(
        api_key="test-key",
        model="claude-test",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    text = generator.generate("How is entry confirmed?", (sample_hit(),))

    request = requests[0]
    payload = json.loads(request.content)
    assert request.url == "https://api.anthropic.com/v1/messages"
    assert request.headers["x-api-key"] == "test-key"
    assert payload["model"] == "claude-test"
    assert "docs-1:0:" in payload["messages"][0]["content"]
    assert "Use only the supplied evidence" in payload["system"]
    assert text == "The entry waits for candle confirmation."


def test_claude_generator_rejects_empty_provider_response() -> None:
    generator = ClaudeGenerator(
        api_key="test-key",
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, json={"content": []})
            )
        ),
    )

    try:
        generator.generate("question", (sample_hit(),))
    except RuntimeError as exc:
        assert "no text" in str(exc).lower()
    else:
        raise AssertionError("empty Claude response should fail closed")
