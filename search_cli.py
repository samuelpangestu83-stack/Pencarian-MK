"""Demo cepat di terminal: python search_cli.py "belajar data engineering" """
import sys

from src.search import SearchEngine

sys.stdout.reconfigure(encoding="utf-8")
engine = SearchEngine()
q = " ".join(sys.argv[1:]) or "belajar machine learning"

for model, label in (("tfidf", "TF-IDF (cosine)"), ("bm25", "BM25")):
    res = engine.search(q, model=model, k=5)
    print(f"\n== {label} | kueri: {q}")
    if res["corrected"]:
        print(f"   (menampilkan hasil untuk: {res['corrected']})")
    print(f"   term: {' '.join(res['terms'])}")
    blocks = [("MKU", res["mku"]), ("Prodi", res["prodi"])] if res["mku_first"] else \
             [("Prodi", res["prodi"]), ("MKU", res["mku"])]
    found = False
    for name, items in blocks:
        if not items:
            continue
        found = True
        print(f"   [{name}]")
        for r in items:
            d = r["doc"]
            sem = f"smt {d['semester']}" if d["semester"] else "pilihan"
            print(f"   {r['skor']:8.4f}  {r['skor_norm']:.2f}  {d['nama']} ({sem})")
    if not found:
        print("   (tidak ada dokumen yang cocok)")
