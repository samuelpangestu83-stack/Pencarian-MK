"""Lapisan pencarian yang dipakai web (app.py), CLI, dan evaluasi.

Alur satu kueri:
  kueri -> koreksi typo -> preprocess_query (stopword kueri, sinonim, stemming)
        -> model ranking (BM25 / TF-IDF) -> dipisah jadi blok prodi dan MKU
        -> (kueri umum) MK dasar didahulukan -> skor dinormalisasi 0-1 untuk tampilan.
"""
import csv
import re
from pathlib import Path

from markupsafe import Markup, escape

from config import (BASIC_MAX_TERMS, BASIC_MIN_RATIO, BASIC_PREREQ_RATIO,
                    BASIC_PRIORITY, MKU_SHOW_RATIO, SIMILAR_FIELDS, TOP_K)
from .index import FIELDS, load_index
from .preprocess import _stem, keep, preprocess, preprocess_query, tokenize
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


def is_dasar(doc):
    """MK pengantar: namanya berawalan "Dasar" atau "Pengantar"."""
    return doc["nama"].lower().startswith(("dasar", "pengantar"))


def basic_first(items, prereq, boleh, ratio=BASIC_MIN_RATIO, pre_ratio=BASIC_PREREQ_RATIO):
    """Prioritas MK dasar untuk satu blok hasil (list sudah urut skor).

    1. MK dengan skor >= ratio x skor teratas blok dianggap relevan. Hanya MK ini yang
       boleh pindah urutan; sisanya tetap urut skor di belakang.
    2. Di antara MK relevan, MK berawalan "Dasar"/"Pengantar" naik ke depan.
    3. Bila MK relevan punya prasyarat (prasyarat.csv) yang skornya juga tinggi
       (>= pre_ratio x skor teratas), prasyarat itu ditaruh tepat sebelum MK tersebut.
    Hanya MK di `boleh` yang dinaikkan (2) atau dipakai sebagai prasyarat (3): MK yang
    mencakup semua topik kueri yang dicakup MK teratas (lihat SearchEngine.topic_cover).
    Skor tidak diubah, hanya urutan.
    """
    if not items:
        return items
    top = items[0]["skor"]
    relevan = [r for r in items if r["skor"] >= ratio * top]
    sisa = [r for r in items if r["skor"] < ratio * top]
    relevan.sort(key=lambda r: not (is_dasar(r["doc"]) and r["id"] in boleh))  # sort stabil: urutan skor tetap
    kuat = {r["id"]: r for r in relevan if r["skor"] >= pre_ratio * top and r["id"] in boleh}

    hasil, sudah = [], set()
    def taruh(r):
        if r["id"] in sudah:
            return
        sudah.add(r["id"])
        pres = [kuat[p] for p in prereq.get(r["id"], ()) if p in kuat]
        for p in sorted(pres, key=lambda x: -x["skor"]):
            taruh(p)  # prasyarat (dan prasyaratnya) dulu
        hasil.append(r)

    for r in relevan:
        taruh(r)
    return hasil + sisa


class SearchEngine:
    def __init__(self, path=None):
        self.idx = load_index(path) if path else load_index()
        self.models = {"bm25": BM25Model(self.idx), "tfidf": TfidfModel(self.idx)}
        self.typo = TypoCorrector(self.idx.vocab, self.idx.index.keys())
        self.prasyarat = self._load_prasyarat()
        self.prereq_of = {}  # doc_id -> daftar doc_id prasyaratnya
        for r in self.prasyarat:
            self.prereq_of.setdefault(r["mk"], []).append(r["prasyarat"])
        # Term nama tiap MK (diproses sama seperti dokumen), untuk cek kueri eksplisit.
        self.name_terms = {did: set(preprocess(d["nama"])) for did, d in self.idx.docs.items()}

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

    def is_broad_query(self, text):
        """Kueri umum = paling banyak BASIC_MAX_TERMS term inti (sesudah stopword kueri,
        tanpa sinonim) dan tidak menyebut nama satu MK secara lengkap.
        Contoh umum: "saya mau belajar coding" -> [coding]. Contoh spesifik:
        "data mining" (nama MK), "cara normalisasi tabel database" (lebih dari 2 term)."""
        q = preprocess_query(text, use_synonyms=False)
        if not q or len(q) > BASIC_MAX_TERMS:
            return False
        return not any(name and name <= set(q) for name in self.name_terms.values())

    def topic_cover(self, text, items, fields):
        """MK yang boleh dipindah oleh prioritas dasar.

        Tiap kata inti kueri = satu topik (beserta sinonimnya). MK hanya boleh dipindah bila
        mencakup semua topik yang dicakup MK teratas blok. Contoh "coding buat website":
        Pemrograman Web (teratas) memuat coding dan website, Dasar Pemrograman hanya coding,
        jadi Dasar Pemrograman tidak dinaikkan."""
        topik = []
        for tok in tokenize(text):
            inti = preprocess_query(tok, use_synonyms=False)
            if inti:
                topik.append(set(inti) | set(preprocess_query(tok)))
        # Kata yang dipakai bersama beberapa topik (mis. sinonim "pemrograman" untuk coding
        # dan website) tidak membedakan topik, jadi dibuang dari tiap topik.
        khas = [g - set().union(*(h for j, h in enumerate(topik) if j != i)) or g
                for i, g in enumerate(topik)]
        # pokok_bahasan tidak dipakai: banyak berisi teks template RPS (sama seperti SIMILAR_FIELDS).
        bidang = [f for f in fields if f in SIMILAR_FIELDS] or fields
        def cakup(did):
            return {i for i, g in enumerate(khas)
                    if any(f in self.idx.index.get(t, {}).get(did, {}) for t in g for f in bidang)}
        if not items:
            return set()
        perlu = cakup(items[0]["id"])
        return {r["id"] for r in items if cakup(r["id"]) >= perlu}

    def search(self, query, model="bm25", fields=None, k=TOP_K,
               use_typo=True, use_synonyms=True, split_mku=True, use_basic=BASIC_PRIORITY):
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
        # Kueri umum ("saya mau belajar coding"): MK dasar dan prasyarat didahulukan.
        basic = use_basic and self.is_broad_query(corrected)
        prioritas_dasar = False

        def ids(rows):
            return [r["id"] for r in rows[:k]]

        if not split_mku:
            show_mku, mku_first, flat = False, False, [item(d, s) for d, s in ranked]
            if basic:
                new = basic_first(flat, self.prereq_of, self.topic_cover(corrected, flat, fields))
                prioritas_dasar = ids(new) != ids(flat)
                flat = new
        else:
            # Keputusan blok MKU memakai skor teratas, jadi dihitung sebelum urutan diubah.
            show_mku = bool(mku) and (explicit_mku or not prodi
                                      or mku[0]["skor"] >= MKU_SHOW_RATIO * prodi[0]["skor"])
            # Blok MKU di atas bila kueri jelas menyebut MKU, atau skor MKU teratas
            # mengalahkan skor prodi teratas.
            mku_first = show_mku and (explicit_mku or not prodi or mku[0]["skor"] > prodi[0]["skor"])
            if basic:
                new_prodi = basic_first(prodi, self.prereq_of, self.topic_cover(corrected, prodi, fields))
                new_mku = basic_first(mku, self.prereq_of, self.topic_cover(corrected, mku, fields))
                # Dicatat hanya bila urutan yang benar-benar tampil (k teratas) berubah.
                prioritas_dasar = (ids(new_prodi) != ids(prodi)
                                   or (show_mku and ids(new_mku) != ids(mku)))
                prodi, mku = new_prodi, new_mku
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
            "prioritas_dasar": prioritas_dasar,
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
