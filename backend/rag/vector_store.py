"""Lightweight pure-Python TF-IDF + cosine similarity vector store.

Zero native dependencies (no scikit-learn/numpy/scipy required), keeping serverless
bundles lean while preserving standard TF-IDF retrieval quality.
"""

from __future__ import annotations

from collections import Counter
import math
import re
from typing import Dict, List

_TOKEN_RE = re.compile(r"[a-z0-9]+")

_ENGLISH_STOP_WORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do",
        "does", "for", "from", "has", "have", "how", "i", "if", "in", "into",
        "is", "it", "its", "me", "my", "of", "on", "or", "our", "should",
        "so", "that", "the", "their", "them", "there", "these", "they", "this",
        "to", "us", "was", "we", "what", "when", "where", "which", "who",
        "will", "with", "would", "you", "your",
    }
)


def _tokenize(text: str) -> List[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _ENGLISH_STOP_WORDS]


class LocalTFIDFStore:
    def __init__(self, docs: List[Dict]):
        self.docs = docs
        self.texts = [d["text"] for d in docs]
        self._doc_tokens = [_tokenize(t) for t in self.texts]
        self._idf = self._compute_idf(self._doc_tokens)
        self._doc_vectors = [self._vectorize(tokens) for tokens in self._doc_tokens]

    @staticmethod
    def _compute_idf(doc_tokens: List[List[str]]) -> Dict[str, float]:
        n_docs = len(doc_tokens)
        df: Counter[str] = Counter()
        for tokens in doc_tokens:
            for term in set(tokens):
                df[term] += 1
        return {
            term: math.log((1.0 + n_docs) / (1.0 + count)) + 1.0
            for term, count in df.items()
        }

    def _vectorize(self, tokens: List[str]) -> Dict[str, float]:
        if not tokens:
            return {}
        tf = Counter(tokens)
        vec = {
            term: float(count) * self._idf[term]
            for term, count in tf.items()
            if term in self._idf
        }
        norm = math.sqrt(sum(v * v for v in vec.values()))
        if norm == 0.0:
            return {}
        return {term: val / norm for term, val in vec.items()}

    @staticmethod
    def _cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
        if not a or not b:
            return 0.0
        if len(a) > len(b):
            a, b = b, a
        return sum(val * b.get(term, 0.0) for term, val in a.items())

    def search(self, query: str, top_k: int = 3) -> List[Dict]:
        q_vec = self._vectorize(_tokenize(query))
        scored = [
            (self._cosine(q_vec, doc_vec), idx)
            for idx, doc_vec in enumerate(self._doc_vectors)
        ]
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [self.docs[idx] for _, idx in scored[:top_k]]
