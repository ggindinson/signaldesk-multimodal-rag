import json

import pytest

from app.ingestion import (
    parse_multimodal_json,
    parse_srt,
    parse_text,
    parse_timestamp,
    parse_vtt,
)


SRT_SAMPLE = """1
00:00:08,420 --> 00:00:12,000
Wait for the confirmation candle to close.

2
00:00:12,160 --> 00:00:16,000
The fast EMA is nine and the slow EMA is twenty-one.
"""


def test_srt_parser_preserves_timestamps_and_source_provenance() -> None:
    source = parse_srt("lesson-1", "EMA lesson", SRT_SAMPLE)

    assert source.source_id == "lesson-1"
    assert source.source_type == "transcript"
    assert [segment.timestamp for segment in source.segments] == ["00:08", "00:12"]
    assert source.segments[0].start_seconds == pytest.approx(8.42)
    assert source.segments[0].transcript == "Wait for the confirmation candle to close."


def test_vtt_parser_accepts_webvtt_without_numeric_cue_ids() -> None:
    source = parse_vtt(
        "lesson-vtt",
        "Browser captions",
        """WEBVTT

00:08.420 --> 00:12.000 align:start
Wait for the confirmation candle.

settings
00:12.160 --> 00:16.000
Fast EMA nine; slow EMA twenty-one.
""",
    )

    assert [segment.timestamp for segment in source.segments] == ["00:08", "00:12"]
    assert source.segments[1].transcript.startswith("Fast EMA")
    assert source.source_type == "transcript"


def test_text_parser_chunks_content_without_losing_source_name() -> None:
    content = " ".join(f"word{i}" for i in range(23))

    source = parse_text("docs-1", "Pine strategy notes", content, max_words=10)

    assert len(source.segments) == 3
    assert all(segment.source_name == "Pine strategy notes" for segment in source.segments)
    assert source.segments[-1].transcript == "word20 word21 word22"


def test_multimodal_parser_keeps_transcript_ocr_visual_and_capture_reason() -> None:
    payload = json.dumps(
        {
            "segments": [
                {
                    "timestamp": "08:42",
                    "transcript": "Notice this candle close.",
                    "ocr": "Volume > 20-bar median",
                    "visual": "A green candle closes above two EMA lines.",
                    "tags": ["confirmation", "volume"],
                    "capture_reason": "audio cue",
                }
            ]
        }
    )

    source = parse_multimodal_json("video-1", "EMA lesson", payload)
    segment = source.segments[0]

    assert segment.timestamp == "08:42"
    assert segment.start_seconds == 522
    assert segment.ocr == "Volume > 20-bar median"
    assert segment.visual.startswith("A green candle")
    assert segment.tags == ("confirmation", "volume")
    assert segment.capture_reason == "audio cue"


def test_segment_ids_are_stable_for_identical_source_content() -> None:
    first = parse_srt("lesson-1", "EMA lesson", SRT_SAMPLE)
    second = parse_srt("lesson-1", "EMA lesson", SRT_SAMPLE)

    assert [segment.segment_id for segment in first.segments] == [
        segment.segment_id for segment in second.segments
    ]
    assert first.checksum == second.checksum


@pytest.mark.parametrize("value", ["8:4", "not-a-time", "00:72:00", "-01:00"])
def test_invalid_timestamps_are_rejected(value: str) -> None:
    with pytest.raises(ValueError, match="timestamp"):
        parse_timestamp(value)
