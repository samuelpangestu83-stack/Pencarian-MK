"""Jalankan semua kueri (data/queries.csv + data/queries_latihan.csv) -> hasil_query.md

Untuk memeriksa hasil secara cepat dan memastikan tidak ada yang rusak setelah perubahan.
Ini bukan evaluasi; metrik dihitung evaluate.py dari penilaian manusia.
"""
import csv
import sys
from pathlib import Path

from src.search import SearchEngine

K = 5
ROOT = Path(__file__).resolve().parent


def load(path, default_set):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in rows:
        r.setdefault("set", default_set)
    return rows


def cell(res, i):
    flat = res["flat"]
    if i >= len(flat):
        return "-"
    r = flat[i]
    tag = " [MKU]" if r["doc"]["kategori"] == "mku" else ""
    return f"{r['doc']['nama']}{tag} ({r['skor']:.3f})"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    engine = SearchEngine()
    queries = load(ROOT / "data" / "queries.csv", "?") + load(ROOT / "data" / "queries_latihan.csv", "latihan")
    lines = [f"# Hasil {len(queries)} kueri (top-{K})", "",
             f"Korpus: {engine.idx.N} dokumen. Skor TF-IDF (cosine) dan BM25 tidak bisa dibandingkan "
             "langsung antarmodel; yang dibandingkan urutannya. Kolom set: dev = kueri proposal, "
             "test = kueri baru untuk evaluasi, latihan = di luar perhitungan metrik.", ""]
    for q in queries:
        b = engine.search(q["teks"], model="bm25", k=K)
        t = engine.search(q["teks"], model="tfidf", k=K)
        lines += [f"## {q['id']} ({q['set']}). {q['teks']}", ""]
        if b["corrected"]:
            lines += [f"Koreksi typo: *{b['corrected']}*", ""]
        lines += ["| Peringkat | BM25 | TF-IDF (cosine) |", "|---|---|---|"]
        lines += [f"| {i + 1} | {cell(b, i)} | {cell(t, i)} |" for i in range(K)]
        lines.append("")
        top_b = b["flat"][0]["doc"]["nama"] if b["flat"] else "-"
        top_t = t["flat"][0]["doc"]["nama"] if t["flat"] else "-"
        print(f"{q['id']:4} BM25: {top_b:34.34}  TF-IDF: {top_t}")
    (ROOT / "hasil_query.md").write_text("\n".join(lines), encoding="utf-8")
    print("\nTersimpan: hasil_query.md")


if __name__ == "__main__":
    main()
