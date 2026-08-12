"""Deterministic local embeddings used for repeatable tests and zero-key demos."""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter


_STOP_WORDS = {
    "a", "an", "and", "are", "at", "be", "by", "does", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "the", "this", "to", "what",
    "which", "with",
}


def tokenize(text: str) -> tuple[str, ...]:
    raw_tokens = re.findall(r"[a-z0-9]+", text.lower())
    normalized: list[str] = []
    for token in raw_tokens:
        if token in _STOP_WORDS or len(token) < 2:
            continue
        if token.endswith("ies") and len(token) > 4:
            token = f"{token[:-3]}y"
        elif token.endswith("s") and len(token) > 3 and not token.endswith("ss"):
            token = token[:-1]
        normalized.append(token)
    return tuple(normalized)


class SparseHashEmbedder:
    """Feature-hashing embedder suitable for local deterministic evaluation.

    This is intentionally not presented as a replacement for production semantic
    embeddings. It gives the repository a real, inspectable retrieval path that
    needs no model download or API key.
    """

    def __init__(self, *, dimensions: int = 384) -> None:
        if dimensions < 16:
            raise ValueError("dimensions must be at least 16")
        self.dimensions = dimensions

    def embed(self, text: str) -> tuple[float, ...]:
        tokens = tokenize(text)
        features = list(tokens)
        features.extend(f"{left}:{right}" for left, right in zip(tokens, tokens[1:]))
        counts = Counter(features)
        vector = [0.0] * self.dimensions
        for feature, count in counts.items():
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            bucket = int.from_bytes(digest, "big") % self.dimensions
            vector[bucket] += 1.0 + math.log(count)
        norm = math.sqrt(sum(value * value for value in vector))
        if norm:
            vector = [value / norm for value in vector]
        return tuple(vector)
