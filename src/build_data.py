"""Membangun data/processed/courses.json dari hasil ekstraksi mentah.

Langkah:
1. Baca hasil ekstraksi (data/processed/courses_extracted.json, dibuat src/extract.py).
2. Terapkan koreksi manual dari data/manual_overrides.json.
3. Gabung duplikat (Imk + Interaksi Manusia & Komputer, varian Pendidikan Agama, dst.).
4. Tambah field semester, sks, kode, kategori dari data/kurikulum_sti.json.

Jalankan: python -m src.build_data
"""
import json
import re
from difflib import get_close_matches
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTRACTED = ROOT / "data" / "processed" / "courses_extracted.json"
OUT = ROOT / "data" / "processed" / "courses.json"
OVERRIDES = ROOT / "data" / "manual_overrides.json"
KURIKULUM = ROOT / "data" / "kurikulum_sti.json"

TEXT_FIELDS = ["deskripsi", "cpmk", "pokok_bahasan"]

# Duplikat: nama hasil ekstraksi -> nama entri gabungan
MERGE = {
    "Imk": "Interaksi Manusia & Komputer",
    "Interaksi Manusia & Komputer": "Interaksi Manusia & Komputer",
    "Pai": "Pendidikan Agama",
    "Pendidikan Agama Islam": "Pendidikan Agama",
    "Pendidikan Agama Hindu": "Pendidikan Agama",
    "Pendidikan Agama Katolik": "Pendidikan Agama",
    "Pendidikan Agama Kristen Protestan": "Pendidikan Agama",
    "Pancasila": "Pancasila",
    "Pendidikan Pancasila": "Pancasila",
    "Forensik It": "Forensik TI",
    "Forensik Ti": "Forensik TI",
}

# Nama RPS -> nama di tabel kurikulum, untuk yang tidak tertangkap difflib
ALIAS = {
    "Interaksi Manusia & Komputer": "Interaksi Manusia & Komputer",
    "Pancasila": "Pancasila",
    "Pendidikan Agama": "Pendidikan Agama",
    "Pendidikan Kewarganegaraan": "Kewarganegaraan",
    "Data Science Dan Analytics": "Data dan Analisis (Data Science & Analytics)",
    "Manajemen Proyek": "Manajemen Proyek STI",
    "Seminar Proposal": "Seminar Proposal Skripsi",
    "Perancangan Sistem Terbenam": "Perancangan Sistem Terbenam Mobile",
    "Jaringan Komputasi Awan": "Jaringan Komputer Awan",
    "Proyek Interaksi Manusia Dan Komputer": "Proyek Interaksi Manusia Komputer",
}
TIDAK_DI_KURIKULUM = {"Proyek Aplikasi Perangkat Bergerak", "Dasar Elektronika"}

MKU = {"Pancasila", "Bahasa Indonesia", "Bahasa Inggris", "Pendidikan Agama",
       "Wawasan Pendidikan", "Pendidikan Kewarganegaraan"}


def _norm(name):
    name = name.lower().replace("&", " dan ")
    name = re.sub(r"\(.*?\)", " ", name)
    return re.sub(r"[^a-z ]", " ", re.sub(r"\bti\b", "teknologi informasi", name)).split()


def _key(name):
    return " ".join(_norm(name))


def apply_overrides(docs):
    ov = json.loads(OVERRIDES.read_text(encoding="utf-8"))
    for d in docs:
        for field, value in ov.get(d["nama"], {}).items():
            if not field.startswith("_"):   # kunci "_..." hanya catatan
                d[field] = value
    return docs


def merge_duplicates(docs):
    groups = {}
    for d in docs:
        target = MERGE.get(d["nama"], d["nama"])
        groups.setdefault(target, []).append(d)
    out = []
    for target, members in groups.items():
        if len(members) == 1 and target == members[0]["nama"]:
            out.append(members[0])
            continue
        # Dokumen dengan field terisi terbanyak (lalu teks terpanjang) jadi dasar,
        # field kosong diisi dari anggota lain.
        members.sort(key=lambda m: (sum(bool(m[f]) for f in TEXT_FIELDS), len(m["full_text"])),
                     reverse=True)
        base = dict(members[0])
        for m in members[1:]:
            for f in TEXT_FIELDS:
                if not base[f] and m[f]:
                    base[f] = m[f]
        base["nama"] = target
        base["varian"] = [m["nama"] for m in members]
        base["sumber_lain"] = [m["sumber"] for m in members[1:]]
        if target == "Pendidikan Agama":
            # Gabungkan teks semua agama supaya "agama hindu", "katolik" juga ketemu.
            base["full_text"] = " ".join(m["full_text"] for m in members)
        out.append(base)
    return out


def add_kurikulum(docs):
    kur = json.loads(KURIKULUM.read_text(encoding="utf-8"))
    by_key = {_key(k["nama"]): k for k in kur}
    for d in docs:
        row = None
        if d["nama"] in ALIAS:
            row = by_key.get(_key(ALIAS[d["nama"]]))
        elif d["nama"] not in TIDAK_DI_KURIKULUM:
            hit = get_close_matches(_key(d["nama"]), list(by_key), n=1, cutoff=0.7)
            row = by_key[hit[0]] if hit else None
        d["semester"] = row["semester"] if row else None
        d["sks"] = row["sks"] if row else None
        d["kode"] = (row["kode"] if row and row["kode"] != "MKU" else "") or ""
        d["nama_kurikulum"] = row["nama"] if row else None
        if d["nama"] in MKU:
            d["kategori"] = "mku"
        elif row:
            d["kategori"] = "prodi"
        else:
            d["kategori"] = "pilihan"
        if d["nama"] == "Dasar Elektronika":
            d["catatan"] = "Tidak ada di kurikulum 2024/2025."
        if d["nama"] == "Proyek Aplikasi Perangkat Bergerak":
            d["catatan"] = "Mata kuliah pilihan, tanpa semester tetap."
        # Nama resmi kurikulum dipakai untuk tampilan; nama dari RPS tetap disimpan.
        d["nama_rps"] = d["nama"]
        if row:
            d["nama"] = row["nama"]
        del d["nama_kurikulum"]
    return docs


def drop_junk(docs):
    """Deskripsi yang terlalu pendek (mis. hanya "MK") dianggap kosong."""
    for d in docs:
        if len((d.get("deskripsi") or "").strip()) < 20:
            d["deskripsi"] = ""
    return docs


def build(src=EXTRACTED, out=OUT):
    docs = json.loads(Path(src).read_text(encoding="utf-8"))
    docs = add_kurikulum(merge_duplicates(apply_overrides(drop_junk(docs))))
    docs.sort(key=lambda d: (d["semester"] or 99, d["nama"]))
    for i, d in enumerate(docs):
        d["id"] = i
    Path(out).write_text(json.dumps(docs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(docs)} dokumen -> {out}")
    for d in docs:
        if d["semester"] is None:
            print(f"  tanpa semester: {d['nama']} ({d['kategori']})")
    return docs


if __name__ == "__main__":
    build()
