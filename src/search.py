"""Lapisan pencarian yang dipakai web (app.py), CLI, dan evaluasi.

Alur satu kueri:
  kueri -> koreksi typo -> preprocess_query (stopword kueri, sinonim, stemming)
        -> model ranking (BM25 / TF-IDF) -> dipisah jadi blok prodi dan MKU
        -> skor dinormalisasi 0-1 untuk tampilan.
"""
import csv
import re
from pathlib import Path

from markupsafe import Markup, escape

from config import MKU_SHOW_RATIO, TOP_K
from .index import FIELDS, load_index
from .preprocess import _stem, keep, preprocess_query, tokenize
from .ranking import BM25Model, TfidfModel
from .typo import TypoCorrector

PRASYARAT = Path(__file__).resolve().parent.parent / "data" / "prasyarat.csv"

# Kata yang jelas menandakan pengguna mencari MKU.
MKU_TERMS = {"pancasila", "inggris", "english", "toefl", "grammar", "agama", "islam",
             "kristen", "katolik", "hindu", "buddha", "pai", "kewarganegaraan", "pkn",
             "ppkn", "wawasan"}
MKU_PHRASES = {"bahasa indonesia", "bela negara", "wawasan pendidikan"}


def split_sentences(text):
    parts = re.split(r"\s*;\s*|(?<=[.!?])\s+(?=[A-Z])|\s+(?=(?:Sub-?)?CPMK[\s-]*\d)", text or "")
    return [p.strip(" ;") for p in parts if len(p.strip()) > 15]


def highlight(text, terms):
    """Bungkus kata yang stem-nya cocok dengan term kueri dengan <mark>. Teks di-escape."""
    terms = set(terms)
    out = []
    for piece in re.split(r"(\w+)", text or ""):
        low = piece.lower()
        if piece and low.isalnum() and keep(low) and _stem(low) in terms:
            out.append(Markup("<mark>%s</mark>") % piece)
        else:
            out.append(escape(piece))
    return Markup("").join(out)


class SearchEngine:
    def __init__(self, path=None):
        self.idx = load_index(path) if path else load_index()
        self.models = {"bm25": BM25Model(self.idx), "tfidf": TfidfModel(self.idx)}
        self.typo = TypoCorrector(self.idx.vocab, self.idx.index.keys())
        self.prasyarat = self._load_prasyarat()

    # ---------- data pendukung ----------
    def _load_prasyarat(self):
        rows = []
        with open(PRASYARAT, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                mk, pre = self.idx.by_name(r["mk"]), self.idx.by_name(r["prasyarat"])
                if not mk or not pre:
                    print(f"[prasyarat] nama tidak dikenal, dilewati: {r['mk']} <- {r['prasyarat']}")
                    continue
                rows.append({"mk": mk["id"], "prasyarat": pre["id"],
                             "jenis": r["jenis"], "sumber": r["sumber"]})
        return rows

    def doc(self, doc_id):
        return self.idx.docs[doc_id]

    # ---------- pencarian ----------
    def is_mku_query(self, text):
        toks = tokenize(text)
        joined = " ".join(toks)
        return bool(MKU_TERMS & set(toks)) or any(p in joined for p in MKU_PHRASES)

    def search(self, query, model="bm25", fields=None, k=TOP_K,
               use_typo=True, use_synonyms=True, split_mku=True):
        fields = [f for f in (fields or FIELDS) if f in FIELDS] or FIELDS
        corrected, changes = self.typo.correct(query) if use_typo else (query, [])
        terms = preprocess_query(corrected, use_synonyms=use_synonyms)
        ranked = self.models[model].search(corrected, k=self.idx.N, fields=fields, terms=terms)

        top = ranked[0][1] if ranked else 1.0
        def item(did, s):
            d = self.idx.docs[did]
            return {"doc": d, "id": did, "skor": s, "skor_norm": s / top if top else 0.0,
                    "cpmk_cocok": self.cpmk_hits(d, terms)}

        prodi = [item(d, s) for d, s in ranked if self.idx.docs[d]["kategori"] != "mku"]
        mku = [item(d, s) for d, s in ranked if self.idx.docs[d]["kategori"] == "mku"]
        explicit_mku = self.is_mku_query(corrected)
        if not split_mku:
            show_mku, mku_first, flat = False, False, [item(d, s) for d, s in ranked]
        else:
            show_mku = bool(mku) and (explicit_mku or not prodi
                                      or mku[0]["skor"] >= MKU_SHOW_RATIO * prodi[0]["skor"])
            # Blok MKU di atas bila kueri jelas menyebut MKU, atau skor MKU teratas
            # mengalahkan skor prodi teratas.
            mku_first = show_mku and (explicit_mku or not prodi or mku[0]["skor"] > prodi[0]["skor"])
            # Urutan gabungan (untuk evaluasi): blok yang ditampilkan di atas lebih dulu.
            if mku_first:
                flat = mku + prodi
            else:
                flat = prodi + (mku if show_mku else [])
        return {
            "query": query,
            "corrected": corrected if changes else None,
            "changes": changes,
            "terms": terms,
            "prodi": prodi[:k],
            "mku": mku[:k] if show_mku else [],
            "mku_first": mku_first,
            "flat": flat[:k],
        }

    def ranking(self, query, model="bm25", k=TOP_K, **kw):
        """Daftar doc_id berurutan, dipakai evaluasi."""
        return [r["id"] for r in self.search(query, model=model, k=k, **kw)["flat"]]

    def cpmk_hits(self, doc, terms, limit=3):
        """Kalimat CPMK yang memuat term kueri, paling banyak `limit`."""
        terms = set(terms)
        hits = []
        for sent in split_sentences(doc.get("cpmk", "")):
            stems = {_stem(t) for t in tokenize(sent) if keep(t)}
            n = len(stems & terms)
            if n:
                hits.append((n, sent))
        hits.sort(key=lambda x: -x[0])
        return [s for _, s in hits[:limit]]

    # ---------- rekomendasi ----------
    def similar(self, doc_id, k=5):
        """Mata kuliah serupa (cosine TF-IDF). MKU hanya direkomendasikan untuk MKU."""
        is_mku = self.idx.docs[doc_id]["kategori"] == "mku"
        cand = {d for d, x in self.idx.docs.items() if (x["kategori"] == "mku") == is_mku}
        return self.models["tfidf"].similar(doc_id, k=k, candidates=cand)

    def learning_path(self, doc_id, k_similar=3):
        """Urutan belajar:
        - prasyarat: dari prasyarat.csv, dengan label resmi (RPS) / disarankan (urutan semester)
        - lanjutan: mata kuliah yang mencantumkan MK ini sebagai prasyarat
        - mirip_awal: MK semester lebih rendah yang paling mirip isinya (bukan prasyarat)
        """
        doc = self.idx.docs[doc_id]
        pre = [r for r in self.prasyarat if r["mk"] == doc_id]
        nxt = [r for r in self.prasyarat if r["prasyarat"] == doc_id]
        listed = {r["prasyarat"] for r in pre}
        mirip = []
        if doc["semester"]:
            for did, s in self.similar(doc_id, k=self.idx.N):
                d = self.idx.docs[did]
                if d["semester"] and d["semester"] < doc["semester"] and did not in listed:
                    mirip.append((did, s))
                if len(mirip) >= k_similar:
                    break
        pre.sort(key=lambda r: (r["jenis"] != "resmi (RPS)", self.idx.docs[r["prasyarat"]]["semester"] or 0))
        return {"prasyarat": pre, "lanjutan": nxt, "mirip_awal": mirip}
