"""Ambil mata kuliah acak (seed 42) sebagai bahan menulis kueri baru.

30 mata kuliah: 10 pertama untuk kueri set test (data/queries.csv),
18 berikutnya untuk kueri latihan L01-L18 (data/queries_latihan.csv). L19-L20 adalah
kueri tanpa jawaban yang ditulis sendiri, jadi dua sampel terakhir tidak dipakai.
Kueri ditulis manual dari isi deskripsi/CPMK/pokok bahasan dengan kata-kata pengguna.
Kolom target_mk di CSV hanya catatan asal kueri, BUKAN label relevansi.

Jalankan: python eval/sampel_kueri.py
"""
import json
import sys
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
docs = json.loads((ROOT / "data" / "processed" / "courses.json").read_text(encoding="utf-8"))

sys.stdout.reconfigure(encoding="utf-8")
random.seed(42)
sampel = random.sample(docs, 30)
for i, d in enumerate(sampel):
    bagian = "test" if i < 10 else "latihan"
    print(f"[{bagian}] {d['nama']} ({d['kategori']})")
    print("   deskripsi:", (d["deskripsi"] or "-")[:220])
    print("   cpmk     :", (d["cpmk"] or "-")[:220])
    print()
