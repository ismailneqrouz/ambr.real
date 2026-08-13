"""Embeddings — text → vector.

`EmbeddingProvider` is the swappable interface. The default `LocalHashingEmbedder`
is a deterministic, dependency-free *lexical* vectorizer (feature hashing over
word unigrams+bigrams, L2-normalized). It is honest about what it is: not a neural
model, not "AI" — a utility that turns text into a comparable vector so cosine
similarity approximates lexical overlap. A real embedding model (OpenAI, Cohere,
a local sentence-transformer) implements the same interface and, per Phase 4,
would be brokered as a registered external Tool.
"""

from backend.context_engine.embeddings.provider import (
    EmbeddingProvider,
    LocalHashingEmbedder,
)

__all__ = ["EmbeddingProvider", "LocalHashingEmbedder"]
