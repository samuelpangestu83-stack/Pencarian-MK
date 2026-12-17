"""Evaluasi dari lembar penilaian yang sudah diisi manusia.

Input : eval/lembar_penilaian.csv (nilai_penilai_A, nilai_penilai_B: 0/1/2;
        kolom opsional nilai_final untuk hasil diskusi bila kedua penilai berbeda jauh)
Output: eval/hasil_evaluasi.md, eval/hasil_per_kueri.csv

Nilai akhir per dokumen: nilai_final bila diisi, kalau tidak rata-rata A dan B
(atau salah satunya bila hanya satu yang mengisi).
Relevan (untuk P@5 dan MAP) = nilai akhir >= 1. Gain nDCG = nilai akhir (0-2).
Kueri yang belum dinilai lengkap dilaporkan sebagai "belum dinilai", bukan nol.

Jalankan: python evaluate.py
"""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

from src.search import SearchEngine

ROOT = Path(__file__).resolve().parent
SHEET = ROOT / "eval" / "lembar_penilaian.csv"
QUERIES = ROOT / "data" / "queries.csv"
OUT_MD = ROOT / "eval" / "hasil_evaluasi.md"
OUT_CSV = ROOT / "eval" / "hasil_per_kueri.csv"

MODELS = {"bm25": "BM25", "tfidf": "TF-IDF"}
ABLATIONS = [
    ("utama", {}),
    ("tanpa sinonim", {"use_synonyms": False}),
    ("tanpa koreksi typo", {"use_typo": False}),
    ("tanpa pemisahan MKU", {"split_mku": False}),
    ("tanpa prioritas dasar", {"use_basic": False}),
]


def parse(v):
    v = (v or "").strip().replace(",", ".")
    return float(v) if v in {"0", "1", "2", "0.5", "1.5", "0.0", "1.0", "2.0"} else None


# ---------- metrik ----------
def precision_at(ranked, grades, k=5):
    # P@k = jumlah dokumen relevan di k teratas / k
    return sum(1 for d in ranked[:k] if grades.get(d, 0) >= 1) / k


def ndcg_at(ranked, grades, k=5):
    # DCG = sum gain_i / log2(i + 1); nDCG = DCG / DCG ideal
    dcg = sum(grades.get(d, 0) / math.log2(i + 2) for i, d in enumerate(ranked[:k]))
    ideal = sorted(grades.values(), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg else None


def average_precision(ranked, grades, k=10):
    # AP = rata-rata P@i pada posisi i yang relevan, dibagi jumlah dokumen relevan yang diketahui
    n_rel = sum(1 for g in grades.values() if g >= 1)
    if not n_rel:
        return None
    hits, total = 0, 0.0
    for i, d in enumerate(ranked[:k], 1):
        if grades.get(d, 0) >= 1:
            hits += 1
            total += hits / i
    return total / n_rel


def cohen_kappa(pairs):
    # kappa = (p_o - p_e) / (1 - p_e): kesepakatan di luar kebetulan
    if not pairs:
        return None
    cats = [0.0, 1.0, 2.0]
    n = len(pairs)
    po = sum(1 for a, b in pairs if a == b) / n
    pe = sum((sum(1 for a, _ in pairs if a == c) / n) * (sum(1 for _, b in pairs if b == c) / n) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fmt(x):
    return "-" if x is None else f"{x:.3f}"


# ---------- utama ----------
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sheet = Path(sys.argv[1]) if len(sys.argv) > 1 else SHEET   # opsional: path lembar lain
    if not sheet.exists():
        sys.exit("Lembar penilaian belum ada. Jalankan dulu: python make_pool.py")
    engine = SearchEngine()
    queries = {q["id"]: q for q in csv.DictReader(open(QUERIES, encoding="utf-8"))}

    grades = defaultdict(dict)        # qid -> doc_id -> nilai akhir
    complete = defaultdict(lambda: True)
    pairs, disagree = [], []
    for r in csv.DictReader(open(sheet, encoding="utf-8-sig")):
        doc = engine.idx.by_name(r["mata_kuliah"])
        if not doc:
            print("Mata kuliah tidak dikenal di lembar:", r["mata_kuliah"])
            continue
        a, b, fin = parse(r.get("nilai_penilai_A")), parse(r.get("nilai_penilai_B")), parse(r.get("nilai_final"))
        if a is not None and b is not None:
            pairs.append((a, b))
            if abs(a - b) >= 2 and fin is None:
                disagree.append((r["query_id"], r["mata_kuliah"], a, b))
        vals = [v for v in (a, b) if v is not None]
        if fin is not None:
            grades[r["query_id"]][doc["id"]] = fin
        elif vals:
            grades[r["query_id"]][doc["id"]] = sum(vals) / len(vals)
        else:
            complete[r["query_id"]] = False

    judged = [q for q in queries if q in grades and complete[q]]
    unjudged = [q for q in queries if q not in judged]

    # hitung metrik per kueri, per model, per varian
    per_query = []
    unpooled = 0
    for qid in judged:
        q = queries[qid]
        for model in MODELS:
            for name, kw in ABLATIONS:
                ranked = engine.ranking(q["teks"], model=model, k=10, **kw)
                unpooled += sum(1 for d in ranked[:5] if d not in grades[qid])
                per_query.append({
                    "query_id": qid, "set": q["set"], "model": model, "varian": name,
                    "P@5": precision_at(ranked, grades[qid]),
                    "nDCG@5": ndcg_at(ranked, grades[qid]),
                    "AP@10": average_precision(ranked, grades[qid]),
                    "top5": " | ".join(engine.doc(d)["nama"] for d in ranked[:5]),
                })

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["query_id", "set", "model", "varian", "P@5", "nDCG@5", "AP@10", "top5"])
        w.writeheader()
        for r in per_query:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else ("" if v is None else v)) for k, v in r.items()})

    def agg(model, varian, sets):
        rows = [r for r in per_query if r["model"] == model and r["varian"] == varian and r["set"] in sets]
        return (mean(r["P@5"] for r in rows), mean(r["nDCG@5"] for r in rows),
                mean(r["AP@10"] for r in rows), len({r["query_id"] for r in rows}))

    # Kueri tanpa satu pun MK relevan di lembar: nDCG dan AP tidak terdefinisi (dibagi 0),
    # jadi tidak ikut dirata-rata. P@5 tetap ikut (bernilai 0).
    tanpa_rel = sorted({r["query_id"] for r in per_query
                        if r["varian"] == "utama" and r["nDCG@5"] is None})

    def kolom_kueri(sets):
        q_all = {r["query_id"] for r in per_query if r["varian"] == "utama" and r["set"] in sets}
        n_def = len(q_all - set(tanpa_rel))
        return str(len(q_all)) if n_def == len(q_all) else f"{len(q_all)} (nDCG/MAP: {n_def})"

    L = ["# Hasil evaluasi", "",
         f"Kueri dinilai lengkap: {len(judged)} dari {len(queries)}. "
         f"Belum dinilai: {', '.join(unjudged) if unjudged else '-'}.", "",
         "Relevan = nilai akhir >= 1 (skala 0/1/2). nDCG memakai nilai 0-2 sebagai gain. "
         "MAP dihitung dari 10 teratas.", ""]
    L += ["## Perbandingan model (konfigurasi utama)", "",
          "| Set | Model | Kueri | P@5 | nDCG@5 | MAP |", "|---|---|---|---|---|---|"]
    for label, sets in (("dev", {"dev"}), ("test", {"test"}), ("semua", {"dev", "test"})):
        for m, mn in MODELS.items():
            p, n, ap, cnt = agg(m, "utama", sets)
            L.append(f"| {label} | {mn} | {kolom_kueri(sets)} | {fmt(p)} | {fmt(n)} | {fmt(ap)} |")
    if tanpa_rel:
        L += ["", f"Catatan: {', '.join(tanpa_rel)} tidak punya satu pun MK relevan di lembar "
              "penilaian, sehingga nDCG@5 dan AP tidak terdefinisi dan kueri itu tidak ikut "
              "rata-rata nDCG@5 dan MAP. P@5 tetap dihitung dari semua kueri (kueri itu bernilai 0)."]
    L += ["", "## Ablation (semua kueri)", "",
          "| Model | Varian | P@5 | nDCG@5 | MAP |", "|---|---|---|---|---|"]
    for m, mn in MODELS.items():
        for name, _ in ABLATIONS:
            p, n, ap, _ = agg(m, name, {"dev", "test"})
            L.append(f"| {mn} | {name} | {fmt(p)} | {fmt(n)} | {fmt(ap)} |")
    k = cohen_kappa(pairs)
    L += ["", "## Kesepakatan penilai", "",
          f"Cohen's kappa (A vs B, {len(pairs)} pasang nilai): {fmt(k)}", ""]
    if disagree:
        L += ["Pasangan yang berbeda 2 poin dan perlu didiskusikan (isi kolom `nilai_final`):", ""]
        L += [f"- {q}: {mk} (A={a:g}, B={b:g})" for q, mk, a, b in disagree]
        L.append("")
    if unpooled:
        L += [f"Catatan: {unpooled} dokumen di top-5 tidak ada di lembar penilaian dan dihitung tidak relevan.", ""]
    L += ["## Per kueri (konfigurasi utama)", "",
          "| Kueri | Set | Model | P@5 | nDCG@5 | AP@10 |", "|---|---|---|---|---|---|"]
    for r in per_query:
        if r["varian"] == "utama":
            L.append(f"| {r['query_id']} | {r['set']} | {MODELS[r['model']]} | {fmt(r['P@5'])} | {fmt(r['nDCG@5'])} | {fmt(r['AP@10'])} |")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:30]))
    print(f"\nTersimpan: {OUT_MD} dan {OUT_CSV}")


if __name__ == "__main__":
    main()
