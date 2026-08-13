"""Embedding provider.

`LocalHashingEmbedder` maps text to a fixed-dimension vector using stable feature
hashing (md5-based, so it is deterministic across processes — unlike Python's
salted `hash()`). Tokens are word unigrams and bigrams; each hashes to a bucket
with a signed contribution, and the vector is L2-normalized so a dot product
equals cosine similarity.

This is a lexical embedder: similarity reflects shared vocabulary, not learned
semantics. That is sufficient for grounding/retrieval in the foundation phase and
is swapped for a real model behind the same interface.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Protocol, Sequence

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class EmbeddingProvider(Protocol):
    @property
    def dimension(self) -> int: ...

    def embed(self, text: str) -> list[float]: ...

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]: ...


def _stable_hash(token: str) -> int:
    return int.from_bytes(hashlib.md5(token.encode("utf-8")).digest()[:8], "big")


class LocalHashingEmbedder:
    def __init__(self, dimension: int = 256) -> None:
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    def _tokens(self, text: str) -> list[str]:
        words = _TOKEN_RE.findall(text.lower())
        bigrams = [f"{a}_{b}" for a, b in zip(words, words[1:])]
        return words + bigrams

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self._dimension
        for token in self._tokens(text):
            h = _stable_hash(token)
            bucket = h % self._dimension
            sign = 1.0 if (h >> 63) & 1 else -1.0
            vec[bucket] += sign
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return vec
        return [v / norm for v in vec]

    def embed_batch(self, texts: Sequence[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    """Dot product of two vectors. If both are L2-normalized this is cosine."""
    return sum(x * y for x, y in zip(a, b))
