"""Inverted index buatan sendiri, field-aware.

Struktur: index[term][doc_id][field] = tf
Disimpan juga panjang tiap field per dokumen (untuk normalisasi BM25) dan
kosakata asli sebelum stemming (untuk koreksi typo).
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from .preprocess import keep, preprocess, tokenize

FIELDS = ["nama", "deskripsi", "cpmk", "pokok_bahasan"]
COURSES = Path(__file__).resolve().parent.parent / "data" / "processed" / "courses.json"


class InvertedIndex:
    def __init__(self):
        self.index = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
        self.doc_len = {}      # doc_id -> {field: jumlah token}
        self.docs = {}         # doc_id -> metadata dokumen
        self.vocab = Counter() # kata asli (belum di-stem) -> frekuensi
        self.N = 0

    def add(self, doc):
        did = doc["id"]
        self.docs[did] = doc
        self.doc_len[did] = {}
        for f in FIELDS:
            text = doc.get(f, "") or ""
            self.vocab.update(t for t in tokenize(text) if keep(t))
            toks = preprocess(text)
            self.doc_len[did][f] = len(toks)
            for t in toks:
                self.index[t][did][f] += 1
        self.N += 1

    def build(self, docs):
        for d in docs:
            self.add(d)
        return self

    def df(self, term):
        return len(self.index.get(term, {}))

    def postings(self, term):
        return self.index.get(term, {})

    def by_name(self, nama):
        return next((d for d in self.docs.values() if d["nama"] == nama), None)


def load_index(path=COURSES):
    docs = json.loads(Path(path).read_text(encoding="utf-8"))
    return InvertedIndex().build(docs)
