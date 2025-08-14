from __future__ import annotations

import os
from typing import List, Dict

import numpy as np
import os

try:
    import httpx  # type: ignore
except Exception:  # pragma: no cover
    httpx = None

try:
    import torch  # type: ignore
    from transformers import AutoTokenizer, AutoModel  # type: ignore
except Exception:  # pragma: no cover
    torch = None
    AutoTokenizer = None
    AutoModel = None


class EmbeddingModel:
    """Wrapper supporting BioBERT or TF‑IDF fallback for embeddings."""

    def __init__(self, backend: str = "biobert") -> None:
        self.backend = backend
        self._device = "cpu"

        if backend in {"hf", "huggingface", "inference"}:
            # Remote Hugging Face Inference API client
            self._hf_model_name = os.getenv("BIOBERT_MODEL", "dmis-lab/biobert-v1.1")
            self._hf_token = os.getenv("HF_API_TOKEN", "")
            if httpx is None:
                raise RuntimeError("httpx is required for Hugging Face backend. Install httpx.")
            self._http_client = httpx.Client(
                base_url="https://api-inference.huggingface.co",
                headers={
                    "Authorization": f"Bearer {self._hf_token}" if self._hf_token else "",
                },
                timeout=20.0,
            )
            self.name = f"{self._hf_model_name} (HF Inference API)"
        elif backend == "biobert" and torch is not None and AutoModel is not None:
            model_name = os.getenv("BIOBERT_MODEL", "dmis-lab/biobert-v1.1")
            self._tokenizer = AutoTokenizer.from_pretrained(model_name)
            self._model = AutoModel.from_pretrained(model_name)
            self._model.eval()
            self.name = f"{model_name} (mean-pooled)"
        else:
            # Lightweight TF-IDF fallback implemented locally (no sklearn)
            self._vectorizer = _SimpleTfidfVectorizer()
            self._tfidf_fitted = False
            self.name = "tfidf-simple"

    def fit(self, texts: List[str]) -> None:
        if hasattr(self, "_vectorizer"):
            self._vectorizer.fit(texts)
            self._tfidf_fitted = True

    def encode(self, texts: List[str]) -> np.ndarray:
        if hasattr(self, "_http_client"):
            # Hugging Face Inference API: feature-extraction returns [tokens x hidden]
            vectors: List[np.ndarray] = []
            for text in texts:
                try:
                    resp = self._http_client.post(
                        f"/pipeline/feature-extraction/{self._hf_model_name}",
                        json={"inputs": text},
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    arr = np.array(data, dtype="float32")
                    if arr.ndim == 3:
                        # batch of one → [1, T, H]
                        arr = arr[0]
                    if arr.ndim == 2:
                        mean_vec = arr.mean(axis=0)
                    else:
                        # unexpected; fallback to zeros
                        mean_vec = np.zeros((768,), dtype="float32")
                except Exception:
                    mean_vec = np.zeros((768,), dtype="float32")
                vectors.append(mean_vec)
            return np.vstack(vectors)
        if hasattr(self, "_model"):
            # BioBERT embeddings: mean pool last hidden states
            with torch.no_grad():
                encoded = self._tokenizer(
                    texts,
                    padding=True,
                    truncation=True,
                    max_length=128,
                    return_tensors="pt",
                )
                outputs = self._model(**encoded)
                last_hidden = outputs.last_hidden_state  # [B, T, H]
                # Mask padding when averaging
                attention_mask = encoded["attention_mask"].unsqueeze(-1)  # [B, T, 1]
                masked = last_hidden * attention_mask
                sum_hidden = masked.sum(dim=1)
                lengths = attention_mask.sum(dim=1).clamp(min=1)
                mean_pooled = sum_hidden / lengths
                return mean_pooled.cpu().numpy().astype("float32")
        else:
            if not getattr(self, "_tfidf_fitted", False):
                # first call fits on provided texts
                self.fit(texts)
            return self._vectorizer.transform(texts).astype("float32")


class _SimpleTfidfVectorizer:
    """Extremely small TF‑IDF vectorizer for demo usage.

    - Builds vocabulary from training texts
    - Uses log-smoothing IDF and L2 normalization
    - Tokenizes by word characters; lowercases; basic stopword removal
    """

    def __init__(self) -> None:
        self.vocabulary: Dict[str, int] = {}
        self.idf: np.ndarray | None = None
        self.stopwords = {
            "the",
            "and",
            "to",
            "of",
            "a",
            "in",
            "is",
            "for",
            "on",
            "with",
            "by",
            "an",
            "as",
            "at",
        }

    def _tokenize(self, text: str) -> List[str]:
        import re

        tokens = re.findall(r"[A-Za-z][A-Za-z\-']+", text.lower())
        return [t for t in tokens if t not in self.stopwords]

    def fit(self, texts: List[str]) -> None:
        doc_freq: Dict[str, int] = {}
        for text in texts:
            seen: set[str] = set()
            for tok in self._tokenize(text):
                if tok not in seen:
                    doc_freq[tok] = doc_freq.get(tok, 0) + 1
                    seen.add(tok)
        # sort vocabulary for stable indexing
        terms = sorted(doc_freq.keys())
        self.vocabulary = {term: i for i, term in enumerate(terms)}
        n_docs = max(len(texts), 1)
        df = np.array([doc_freq[t] for t in terms], dtype=float)
        # smoothed idf: log((1+n_docs)/(1+df)) + 1
        self.idf = np.log((1.0 + n_docs) / (1.0 + df)) + 1.0

    def transform(self, texts: List[str]) -> np.ndarray:
        if self.idf is None:
            self.fit(texts)
        vocab = self.vocabulary
        idf = self.idf if self.idf is not None else np.ones((0,), dtype=float)
        mat = np.zeros((len(texts), len(vocab)), dtype=float)
        for row, text in enumerate(texts):
            counts: Dict[int, int] = {}
            for tok in self._tokenize(text):
                idx = vocab.get(tok)
                if idx is not None:
                    counts[idx] = counts.get(idx, 0) + 1
            if not counts:
                continue
            idxs = np.fromiter(counts.keys(), dtype=int)
            vals = np.fromiter(counts.values(), dtype=float)
            # term frequency
            tf = vals / max(vals.sum(), 1.0)
            mat[row, idxs] = tf * idf[idxs]
        # L2 normalize rows
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return (mat / norms).astype("float32")


