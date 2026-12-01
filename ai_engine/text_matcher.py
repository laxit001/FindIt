"""Semantic and lexical text similarity matchers for FindIt."""

from __future__ import annotations
from typing import Literal
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DEFAULT_SBERT_MODEL = "all-MiniLM-L6-v2"


class TextMatcher:
    """Computes text similarity using Sentence Transformers or TF-IDF."""

    def __init__(
        self,
        method: Literal["sbert", "tfidf"] = "sbert",
        model_name: str = DEFAULT_SBERT_MODEL,
    ) -> None:
        self.method = method
        self.model_name = model_name
        self._sbert_model = None

    def _load_sbert(self):
        """Lazy-load SentenceTransformer model."""
        if self._sbert_model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError(
                    f"Failed to load sentence-transformers ({exc}). "
                    "Try: pip install --upgrade sentence-transformers datasets"
                ) from exc
            self._sbert_model = SentenceTransformer(self.model_name)
        return self._sbert_model

    def encode(self, texts: list[str]) -> np.ndarray:
        """Encode a list of strings into L2-normalized dense vectors."""
        if not texts:
            return np.empty((0, 0), dtype=np.float32)

        cleaned = [t.strip() if t else "" for t in texts]
        if self.method == "tfidf":
            vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            matrix = vectorizer.fit_transform(cleaned)
            return matrix.toarray().astype(np.float32)

        model = self._load_sbert()
        embeddings = model.encode(
            cleaned,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return embeddings.astype(np.float32)

    def similarity_matrix(
        self, texts_a: list[str], texts_b: list[str]
    ) -> np.ndarray:
        """Compute pairwise cosine similarity matrix clamped to [0.0, 1.0]."""
        if not texts_a or not texts_b:
            return np.zeros((len(texts_a), len(texts_b)), dtype=np.float32)

        if self.method == "tfidf":
            vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            combined = [t.strip() if t else "" for t in texts_a + texts_b]
            tfidf = vectorizer.fit_transform(combined)
            mat_a = tfidf[: len(texts_a)]
            mat_b = tfidf[len(texts_a) :]
            sim = cosine_similarity(mat_a, mat_b)
        else:
            emb_a = self.encode(texts_a)
            emb_b = self.encode(texts_b)
            sim = np.matmul(emb_a, emb_b.T)

        return np.clip(sim, 0.0, 1.0).astype(np.float32)

    def similarity(self, text_a: str, text_b: str) -> float:
        """Compute cosine similarity between two texts in [0.0, 1.0]."""
        mat = self.similarity_matrix([text_a], [text_b])
        return float(mat[0, 0])
