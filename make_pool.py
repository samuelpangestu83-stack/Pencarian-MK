"""Buat lembar penilaian relevansi (pooling) -> eval/lembar_penilaian.csv

Per kueri di data/queries.csv:
- top-10 BM25 dan TF-IDF (konfigurasi utama), ditambah
- top-5 tiap varian ablation (tanpa sinonim, tanpa koreksi typo, tanpa pemisahan MKU,
  tanpa prioritas MK dasar),
digabung tanpa duplikat, diacak, dan model/peringkat disembunyikan.

Kolom nilai dikosongkan dan diisi oleh dua penilai (manusia) dengan skala:
  0 = tidak relevan, 1 = agak relevan, 2 = sangat relevan.

Jalankan: python make_pool.py          (menolak menimpa lembar yang sudah ada)
          python make_pool.py --force  (menimpa)
"""
import csv
import random
import sys
from pathlib import Path

from src.search import SearchEngine

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "eval" / "lembar_penilaian.csv"
QUERIES = ROOT / "data" / "queries.csv"

# (nama varian, argumen search, kedalaman pool)
VARIANTS = [
    ("utama", {}, 10),
    ("tanpa_sinonim", {"use_synonyms": False}, 5),
    ("tanpa_typo", {"use_typo": False}, 5),
    ("tanpa_pisah_mku", {"split_mku": False}, 5),
    ("tanpa_prioritas_dasar", {"use_basic": False}, 5),
]


def short(text, n=200):
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + " ..."


def main():
    if OUT.exists() and "--force" not in sys.argv:
        sys.exit(f"{OUT} sudah ada. Pakai --force kalau memang mau menimpa (nilai yang sudah diisi akan hilang).")
    engine = SearchEngine()
    queries = list(csv.DictReader(open(QUERIES, encoding="utf-8")))
    rng = random.Random(42)
    rows = []
    for q in queries:
        pool = set()
        for _, kw, depth in VARIANTS:
            for model in ("bm25", "tfidf"):
                pool.update(engine.ranking(q["teks"], model=model, k=depth, **kw))
        pool = sorted(pool)
        rng.shuffle(pool)
        for did in pool:
            d = engine.doc(did)
            rows.append({"query_id": q["id"], "teks_kueri": q["teks"], "mata_kuliah": d["nama"],
                         "deskripsi_singkat": short(d["deskripsi"] or d["cpmk"]),
                         "nilai_penilai_A": "", "nilai_penilai_B": ""})
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig supaya rapi di Excel
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} baris untuk {len(queries)} kueri -> {OUT}")


if __name__ == "__main__":
    main()
