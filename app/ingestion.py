"""Timestamp-aware parsers for documents, subtitles, and multimodal payloads."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from typing import Any

from app.domain import ParsedSource, Segment, SourceType


_SRT_BLOCK = re.compile(
    r"(?:^|\n\s*\n)\s*(?P<ordinal>\d+)\s*\n"
    r"(?P<start>[^\s]+)\s*-->\s*(?P<end>[^\s]+)\s*\n"
    r"(?P<text>.*?)(?=\n\s*\n|\Z)",
    re.DOTALL,
)


def _checksum(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _stable_segment_id(
    source_id: str,
    ordinal: int,
    timestamp: str | None,
    fields: Iterable[str],
) -> str:
    material = "\x1f".join((source_id, str(ordinal), timestamp or "", *fields))
    digest = hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]
    return f"{source_id}:{ordinal}:{digest}"


def parse_timestamp(value: str) -> float:
    """Parse an SRT or display timestamp into seconds, rejecting ambiguity."""

    raw = value.strip().replace(",", ".")
    if not re.fullmatch(r"(?:\d{2}:)?\d{2}:\d{2}(?:\.\d{1,3})?", raw):
        raise ValueError(f"invalid timestamp: {value!r}")
    parts = raw.split(":")
    if len(parts) not in (2, 3) or any(not part for part in parts):
        raise ValueError(f"invalid timestamp: {value!r}")

    try:
        if len(parts) == 2:
            hours = 0
            minutes = int(parts[0])
            seconds = float(parts[1])
        else:
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = float(parts[2])
    except ValueError as exc:
        raise ValueError(f"invalid timestamp: {value!r}") from exc

    if hours < 0 or not 0 <= minutes < 60 or not 0 <= seconds < 60:
        raise ValueError(f"invalid timestamp: {value!r}")
    return hours * 3600 + minutes * 60 + seconds


def format_timestamp(seconds: float) -> str:
    whole = int(seconds)
    hours, remainder = divmod(whole, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _build_segment(
    *,
    source_id: str,
    source_name: str,
    source_type: SourceType,
    ordinal: int,
    start_seconds: float | None = None,
    transcript: str = "",
    ocr: str = "",
    visual: str = "",
    tags: tuple[str, ...] = (),
    capture_reason: str = "source chunk",
) -> Segment:
    timestamp = format_timestamp(start_seconds) if start_seconds is not None else None
    segment_id = _stable_segment_id(
        source_id,
        ordinal,
        timestamp,
        (transcript, ocr, visual, "|".join(tags), capture_reason),
    )
    return Segment(
        segment_id=segment_id,
        source_id=source_id,
        source_name=source_name,
        source_type=source_type,
        ordinal=ordinal,
        timestamp=timestamp,
        start_seconds=start_seconds,
        transcript=transcript,
        ocr=ocr,
        visual=visual,
        tags=tags,
        capture_reason=capture_reason,
    )


def parse_srt(source_id: str, source_name: str, content: str) -> ParsedSource:
    normalized = content.replace("\r\n", "\n").strip()
    segments: list[Segment] = []
    for fallback_ordinal, match in enumerate(_SRT_BLOCK.finditer(normalized)):
        text = " ".join(match.group("text").split())
        if not text:
            continue
        start_seconds = parse_timestamp(match.group("start"))
        segments.append(
            _build_segment(
                source_id=source_id,
                source_name=source_name,
                source_type="transcript",
                ordinal=fallback_ordinal,
                start_seconds=start_seconds,
                transcript=text,
                capture_reason="subtitle cue",
            )
        )
    if not segments:
        raise ValueError("SRT source contains no valid subtitle segments")
    return ParsedSource(
        source_id=source_id,
        source_name=source_name,
        source_type="transcript",
        checksum=_checksum(normalized),
        segments=tuple(segments),
    )


def parse_vtt(source_id: str, source_name: str, content: str) -> ParsedSource:
    normalized = content.replace("\r\n", "\n").lstrip("\ufeff").strip()
    if not normalized.startswith("WEBVTT"):
        raise ValueError("VTT source must start with WEBVTT")
    blocks = re.split(r"\n\s*\n", normalized[len("WEBVTT") :].strip())
    segments: list[Segment] = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        timing_index = next((index for index, line in enumerate(lines) if "-->" in line), None)
        if timing_index is None:
            continue
        start = lines[timing_index].split("-->", 1)[0].strip()
        text = " ".join(lines[timing_index + 1 :]).strip()
        if not text:
            continue
        start_seconds = parse_timestamp(start)
        segments.append(
            _build_segment(
                source_id=source_id,
                source_name=source_name,
                source_type="transcript",
                ordinal=len(segments),
                start_seconds=start_seconds,
                transcript=text,
                capture_reason="WebVTT cue",
            )
        )
    if not segments:
        raise ValueError("VTT source contains no valid subtitle segments")
    return ParsedSource(
        source_id=source_id,
        source_name=source_name,
        source_type="transcript",
        checksum=_checksum(normalized),
        segments=tuple(segments),
    )


def parse_text(
    source_id: str,
    source_name: str,
    content: str,
    *,
    max_words: int = 120,
) -> ParsedSource:
    if max_words <= 0:
        raise ValueError("max_words must be positive")
    normalized = " ".join(content.split())
    words = normalized.split()
    if not words:
        raise ValueError("text source is empty")
    segments = tuple(
        _build_segment(
            source_id=source_id,
            source_name=source_name,
            source_type="text",
            ordinal=ordinal,
            transcript=" ".join(words[offset : offset + max_words]),
            capture_reason="document chunk",
        )
        for ordinal, offset in enumerate(range(0, len(words), max_words))
    )
    return ParsedSource(
        source_id=source_id,
        source_name=source_name,
        source_type="text",
        checksum=_checksum(normalized),
        segments=segments,
    )


def parse_multimodal_json(
    source_id: str,
    source_name: str,
    content: str,
) -> ParsedSource:
    try:
        payload: Any = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("multimodal source must be valid JSON") from exc
    raw_segments = payload.get("segments") if isinstance(payload, dict) else None
    if not isinstance(raw_segments, list) or not raw_segments:
        raise ValueError("multimodal source requires a non-empty segments list")

    segments: list[Segment] = []
    for ordinal, item in enumerate(raw_segments):
        if not isinstance(item, dict):
            raise ValueError(f"segment {ordinal} must be an object")
        timestamp = item.get("timestamp")
        start_seconds = parse_timestamp(timestamp) if isinstance(timestamp, str) else None
        transcript = str(item.get("transcript", "")).strip()
        ocr = str(item.get("ocr", "")).strip()
        visual = str(item.get("visual", "")).strip()
        if not any((transcript, ocr, visual)):
            raise ValueError(f"segment {ordinal} contains no evidence")
        raw_tags = item.get("tags", [])
        if not isinstance(raw_tags, list) or not all(isinstance(tag, str) for tag in raw_tags):
            raise ValueError(f"segment {ordinal} tags must be strings")
        segments.append(
            _build_segment(
                source_id=source_id,
                source_name=source_name,
                source_type="multimodal",
                ordinal=ordinal,
                start_seconds=start_seconds,
                transcript=transcript,
                ocr=ocr,
                visual=visual,
                tags=tuple(tag.strip() for tag in raw_tags if tag.strip()),
                capture_reason=str(item.get("capture_reason", "multimodal segment")).strip(),
            )
        )
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return ParsedSource(
        source_id=source_id,
        source_name=source_name,
        source_type="multimodal",
        checksum=_checksum(canonical),
        segments=tuple(segments),
    )
