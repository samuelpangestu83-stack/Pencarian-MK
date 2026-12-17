"""Ekstraksi teks RPS (PDF) -> koleksi dokumen terstruktur (data/processed/courses_extracted.json).

Field per dokumen: id, nama, deskripsi, cpmk, pokok_bahasan, full_text, sumber.
Format RPS tiap dosen beda-beda, jadi ekstraksi memakai heuristik regex + fallback.

Satu perintah untuk membangun ulang data: python -m src.extract
Hasil mentah ditulis ke courses_extracted.json, lalu src/build_data.py menerapkan
koreksi manual (data/manual_overrides.json), menggabung duplikat, dan menambah
info kurikulum -> courses.json. Koreksi manual tidak hilang saat ekstraksi diulang.
"""
import json, re, shutil, subprocess, sys
from pathlib import Path
from difflib import SequenceMatcher

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "courses_extracted.json"

def pdf_text(path):
    if shutil.which("pdftotext"):
        res = subprocess.run(["pdftotext", "-layout", str(path), "-"],
                             capture_output=True, text=True)
        return res.stdout
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        return "\f".join((p.extract_text(layout=True) or "") for p in pdf.pages)

def squash(s):
    return re.sub(r"\s+", " ", s).strip()

TYPO_FIXES = {
    "pemorgraman": "pemrograman",
    "permrograman": "pemrograman",
}

def tidy_name(n):
    n = re.sub(r"\([^)]*\)", " ", n)
    n = re.sub(r"(?i)\b(ttd|unj|rps|sti|mku|mkwu|sfd|revisi)\b", " ", n)
    for wrong, right in TYPO_FIXES.items():
        n = re.sub(wrong, right, n, flags=re.I)
    n = re.sub(r"[:\-]+\s*$", "", squash(n))
    return squash(n).title()

def clean_name(filename):
    n = Path(filename).stem.replace("_", " ")
    n = re.sub(r"\(\d+\)", "", n)
    n = re.sub(r"(?i)\b(SFD[-\s]*(WR1[-\s]*)?|semester\s*\d+|prodi sti|sti\s*\d+|s123|2\d{3}\w*|\d+\s*sks)\b", " ", n)
    n = re.sub(r"^[\d.\s-]+", "", n)
    n = re.sub(r"-+", " ", n)
    return tidy_name(n)

def get_name(text, filename):
    m = re.search(r"MATA KULIAH\s*:\s*(.+)", text)
    if m and len(m.group(1).strip()) > 3:
        return tidy_name(squash(m.group(1)))
    return clean_name(filename)

def get_deskripsi(text):
    m = re.search(r"(?is)(?:DESKRIPSI(?: MATA KULIAH)?|Diskripsi Singkat)\s*:?\s*(.{80,1500}?)(?:\n\s*\n\s*\n|CAPAIAN|BAHAN KAJIAN|Capaian|\f)", text)
    return squash(m.group(1)) if m else ""

def get_cpmk(text):
    lines = [squash(l) for l in text.splitlines()]
    out, seen = [], set()
    for l in lines:
        if re.match(r"(?i)^(CPMK|Sub[- ]?CPMK)[\s-]*\d", l) and len(l) > 25:
            l = re.sub(r"\[[^\]]*\]", "", l)
            if l not in seen:
                seen.add(l); out.append(l)
    if out:
        return " ; ".join(out)
    # Fallback: blok teks setelah header "CAPAIAN PEMBELAJARAN MATA KULIAH (CPMK)"
    m = re.search(r"(?is)CAPAIAN PEMBELAJARAN MATA KULIAH(?: \(CPMK\))?(.{40,1800}?)(?:\f|A\. INFORMASI|INFORMASI MATA KULIAH)", text)
    return squash(m.group(1)) if m else ""

def get_pokok_bahasan(text):
    # Ambil baris materi pembelajaran dari tabel rencana mingguan (heuristik awal).
    m = re.search(r"(?is)(BAHAN KAJIAN|Materi Pembelajaran|MATERI PEMBELAJARAN)(.*)", text)
    body = m.group(2) if m else text
    body = re.sub(r"https?://\S+", " ", body)
    return squash(body)[:4000]

def dedup(docs):
    best = {}
    for d in docs:
        k = re.sub(r"[^a-z]", "", d["nama"].lower())
        match = next((kk for kk in best
                      if SequenceMatcher(None, k, kk).ratio() >= 0.92), None)
        if match is None:
            best[k] = d
        elif len(d["full_text"]) > len(best[match]["full_text"]):
            best[match] = d
    out = list(best.values())
    for i, d in enumerate(out):
        d["id"] = i
    print(f"dedup: {len(docs)} -> {len(out)} dokumen")
    return out

def main(out=OUT, final=None):
    from .build_data import build, OUT as FINAL
    docs = []
    for p in sorted(RAW.glob("*.pdf")):
        if p.stat().st_size < 1000:
            print(f"SKIP (file rusak/kosong): {p.name}")
            continue
        text = pdf_text(p)
        if len(text.strip()) < 200:
            print(f"SKIP (tanpa teks, mungkin scan): {p.name}")
            continue
        docs.append({
            "id": len(docs),
            "nama": get_name(text, p.name),
            "deskripsi": get_deskripsi(text),
            "cpmk": get_cpmk(text),
            "pokok_bahasan": get_pokok_bahasan(text),
            "full_text": squash(re.sub(r"https?://\S+", " ", text)),
            "sumber": p.name,
        })
    docs = dedup(docs)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(docs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(docs)} dokumen mentah -> {out}")
    build(out, final or FINAL)

if __name__ == "__main__":
    # Opsional: python -m src.extract <mentah.json> <akhir.json> (untuk uji tanpa menimpa data)
    main(*sys.argv[1:3])