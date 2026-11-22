"""Metode retrieval (Tugas 3): TF-IDF, BM25, dense embedding, dan gabungan RRF.

Semua retriever punya antarmuka yang sama:
    r.fit(dokumen)            dokumen = list teks
    r.search(query, k) -> [(indeks_dokumen, skor), ...] terurut dari skor tertinggi
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import numpy as np

from .normalisasi import normalisasi_teks

STOPWORDS = set("""
aku saya gue gw kami kita kamu punya punyaku ada nih sih dong deh ya yah mau ingin pengen pingin masak memasak
dimasak masakan apa apaan enak enaknya bikin dibikin buat dibuat membuat resep resepnya pakai sama dan atau dengan
di ke dari jadi bisa gimana bagaimana kalau cuma saja tapi tolong kasih rekomendasi rekomendasiin ide menu hari ini
itu untuk lagi nya rumah kulkas sisa bahan bahannya doang tinggal tersisa mending sebaiknya cocok kira yang tidak
the a
""".split())


def token_mentah(teks: str) -> list[str]:
    """Tanpa normalisasi: huruf kecil, hanya huruf, buang stopword."""
    return [t for t in re.sub(r"[^a-z ]", " ", teks.lower()).split() if t not in STOPWORDS and len(t) > 1]


def token_norm(teks: str) -> list[str]:
    """Dengan normalisasi: nama bahan diganti bentuk baku dan bahan multi-kata jadi satu token."""
    return [t for t in normalisasi_teks(teks, gabung="_").split() if t not in STOPWORDS and len(t) > 1]


class TfidfRetriever:
    def __init__(self, tokenizer):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vec = TfidfVectorizer(tokenizer=tokenizer, lowercase=False, token_pattern=None, sublinear_tf=True)

    def fit(self, dokumen: list[str]):
        self.X = self.vec.fit_transform(dokumen)
        return self

    def search(self, query: str, k: int = 10):
        q = self.vec.transform([query])
        skor = (self.X @ q.T).toarray().ravel()  # vektor TF-IDF sudah ternormalisasi L2 -> cosine
        return _top(skor, k)


class BM25Retriever:
    def __init__(self, tokenizer, k1: float = 1.5, b: float = 0.75):
        self.tokenizer, self.k1, self.b = tokenizer, k1, b

    def fit(self, dokumen: list[str]):
        from rank_bm25 import BM25Okapi
        self.bm25 = BM25Okapi([self.tokenizer(d) for d in dokumen], k1=self.k1, b=self.b)
        return self

    def search(self, query: str, k: int = 10):
        return _top(self.bm25.get_scores(self.tokenizer(query)), k)


class DenseRetriever:
    """Embedding multilingual-e5. Butuh awalan 'query: ' dan 'passage: '."""

    def __init__(self, model_name: str = "intfloat/multilingual-e5-small", cache: Path | None = None,
                 max_seq_length: int = 256, prep_query=None):
        import torch
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name, device="cuda" if torch.cuda.is_available() else "cpu")
        self.model.max_seq_length = max_seq_length
        self.cache = Path(cache) if cache else None
        self.prep_query = prep_query or (lambda q: q)

    def fit(self, dokumen: list[str], batch_size: int = 64):
        # Nama file cache memuat hash isi dokumen, jadi cache lama tidak terpakai kalau data berubah
        path = None
        if self.cache:
            h = hashlib.md5("\n".join(dokumen).encode("utf-8")).hexdigest()[:10]
            path = self.cache.with_name(f"{self.cache.stem}_{h}.npy")
            if path.exists():
                self.E = np.load(path)
                return self
        self.E = self.model.encode([f"passage: {d}" for d in dokumen], batch_size=batch_size,
                                   normalize_embeddings=True, show_progress_bar=False).astype(np.float32)
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            np.save(path, self.E)
        return self

    def search(self, query: str, k: int = 10):
        q = self.model.encode([f"query: {self.prep_query(query)}"], normalize_embeddings=True)[0]
        return _top(self.E @ q, k)


class RRFRetriever:
    """Reciprocal Rank Fusion: skor(d) = sum 1 / (c + peringkat_d) dari beberapa retriever."""

    def __init__(self, retrievers: list, c: int = 60, kedalaman: int = 100):
        self.retrievers, self.c, self.kedalaman = retrievers, c, kedalaman

    def search(self, query: str, k: int = 10):
        skor: dict[int, float] = {}
        for r in self.retrievers:
            for rank, (idx, _) in enumerate(r.search(query, self.kedalaman), start=1):
                skor[idx] = skor.get(idx, 0.0) + 1.0 / (self.c + rank)
        return sorted(skor.items(), key=lambda x: -x[1])[:k]


def _top(skor: np.ndarray, k: int):
    k = min(k, len(skor))
    idx = np.argpartition(-skor, k - 1)[:k]
    idx = idx[np.argsort(-skor[idx])]
    return [(int(i), float(skor[i])) for i in idx]
