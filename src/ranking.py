"""Dua model ranking dari nol: TF-IDF (VSM, cosine) dan BM25F sederhana.

Bobot field dipakai untuk menggabungkan tf antar field. Parameter `fields` membatasi
pencarian ke sebagian field (mis. hanya CPMK). Semua parameter ada di config.py.
"""
import math
from collections import defaultdict

from config import BM25_B, BM25_K1, FIELD_WEIGHTS, SIMILAR_FIELDS, TITLE_BOOST
from .index import FIELDS
from .preprocess import preprocess_query


def weighted_tf(postings_for_doc, weights):
    # tf gabungan = jumlah (bobot field x tf di field itu)
    return sum(weights.get(f, 0.0) * tf for f, tf in postings_for_doc.items())


def weighted_len(doc_len, weights):
    return sum(weights.get(f, 0.0) * l for f, l in doc_len.items())


class BaseModel:
    def __init__(self, idx, weights=None, title_boost=TITLE_BOOST):
        self.idx = idx
        self.base_w = dict(weights or FIELD_WEIGHTS)
        self.title_boost = title_boost

    def weights(self, fields=None):
        fields = fields or FIELDS
        return {f: w for f, w in self.base_w.items() if f in fields}

    def apply_title_boost(self, scores, terms, w):
        """Skor x (1 + TITLE_BOOST x porsi term kueri yang muncul di nama MK)."""
        if not self.title_boost or "nama" not in w or not terms:
            return scores
        for did in scores:
            hit = sum(1 for t in terms if "nama" in self.idx.postings(t).get(did, {}))
            scores[did] *= 1 + self.title_boost * hit / len(terms)
        return scores

    def search(self, query, k=10, fields=None, terms=None):
        """terms: term hasil preprocess_query (boleh diberikan dari luar,
        mis. tanpa sinonim untuk ablation)."""
        if terms is None:
            terms = preprocess_query(query)
        w = self.weights(fields)
        scores = self.score(terms, w)
        scores = self.apply_title_boost(scores, set(terms), w)
        ranked = sorted(((s, d) for d, s in scores.items() if s > 0), reverse=True)
        return [(d, s) for s, d in ranked[:k]]


class TfidfModel(BaseModel):
    name = "TF-IDF (cosine)"

    def __init__(self, idx, weights=None, title_boost=TITLE_BOOST):
        super().__init__(idx, weights, title_boost)
        self._vectors = {}

    def idf(self, term):
        # IDF = log10(N / df): term yang jarang muncul di koleksi bobotnya besar
        df = self.idx.df(term)
        return math.log10(self.idx.N / df) if df else 0.0

    def doc_vectors(self, w):
        """Vektor TF-IDF tiap dokumen untuk satu kombinasi field (disimpan di cache)."""
        key = tuple(sorted(w))
        if key not in self._vectors:
            vecs = defaultdict(dict)
            for term, plist in self.idx.index.items():
                idf = self.idf(term)
                for did, fl in plist.items():
                    tf = weighted_tf(fl, w)
                    if tf > 0:
                        # bobot = (1 + log10 tf) x idf  (tf disublinearkan)
                        vecs[did][term] = (1 + math.log10(tf)) * idf
            norms = {d: math.sqrt(sum(x * x for x in v.values())) or 1.0 for d, v in vecs.items()}
            self._vectors[key] = (vecs, norms)
        return self._vectors[key]

    def score(self, terms, w):
        vecs, norms = self.doc_vectors(w)
        qtf = defaultdict(int)
        for t in terms:
            qtf[t] += 1
        qvec = {t: (1 + math.log10(c)) * self.idf(t) for t, c in qtf.items()}
        qnorm = math.sqrt(sum(x * x for x in qvec.values())) or 1.0
        scores = defaultdict(float)
        for t, wq in qvec.items():
            for did in self.idx.postings(t):
                # Term bisa ada di dokumen tapi bukan di field yang dipilih: lewati.
                wd = vecs.get(did, {}).get(t, 0.0)
                if wd:
                    scores[did] += wq * wd
        # cosine = (q . d) / (|q| x |d|)
        return {d: s / (norms[d] * qnorm) for d, s in scores.items()}

    def similar(self, doc_id, k=5, candidates=None):
        """Mata kuliah serupa: cosine antar vektor TF-IDF dokumen (field SIMILAR_FIELDS)."""
        vecs, norms = self.doc_vectors(self.weights(SIMILAR_FIELDS))
        a = vecs.get(doc_id, {})
        if not a:
            return []
        out = []
        for did, b in vecs.items():
            if did == doc_id or (candidates is not None and did not in candidates):
                continue
            dot = sum(x * b.get(t, 0.0) for t, x in a.items())
            if dot > 0:
                out.append((did, dot / (norms[doc_id] * norms[did])))
        return sorted(out, key=lambda x: -x[1])[:k]


class BM25Model(BaseModel):
    name = "BM25"

    def __init__(self, idx, weights=None, k1=BM25_K1, b=BM25_B, title_boost=TITLE_BOOST):
        super().__init__(idx, weights, title_boost)
        self.k1, self.b = k1, b
        self._lens = {}

    def lengths(self, w):
        key = tuple(sorted(w))
        if key not in self._lens:
            lens = {d: weighted_len(l, w) for d, l in self.idx.doc_len.items()}
            self._lens[key] = (lens, sum(lens.values()) / max(len(lens), 1))
        return self._lens[key]

    def idf(self, term):
        # IDF BM25 = ln(1 + (N - n + 0.5) / (n + 0.5)), selalu positif
        n = self.idx.df(term)
        return math.log(1 + (self.idx.N - n + 0.5) / (n + 0.5))

    def score(self, terms, w):
        lens, avg = self.lengths(w)
        scores = defaultdict(float)
        for t in set(terms):
            idf = self.idf(t)
            for did, fl in self.idx.postings(t).items():
                tf = weighted_tf(fl, w)
                if tf == 0:
                    continue
                # k1: titik jenuh tf; b: seberapa kuat dokumen panjang dihukum
                denom = tf + self.k1 * (1 - self.b + self.b * lens[did] / (avg or 1))
                scores[did] += idf * tf * (self.k1 + 1) / denom
        return scores
