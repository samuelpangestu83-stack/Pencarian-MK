# Pencarian Mata Kuliah dari RPS (Kelompok 5, Topik 3)

Tugas project Temu Kembali Informasi. Sistem pencarian dan rekomendasi mata kuliah dari RPS
Prodi Sistem dan Teknologi Informasi (STI) UNJ. Pengguna menulis minatnya ("pengen bisa
bikin aplikasi android"), sistem mengembalikan mata kuliah dan CPMK yang relevan, mata
kuliah serupa, dan urutan belajar.

Kelompok 5: Marsallyna, Samuel Pangestu, Muhammad Nabil Zaydan, Shera Adcya Nabila.

## Cara menjalankan

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

python app.py                                   # web di http://127.0.0.1:5000
python search_cli.py "keamanan informasi"       # demo terminal, kedua model
python run_queries.py                           # 50 kueri -> hasil_query.md
```

## Fitur

- **Pre-processing**: case folding, tokenisasi, stopword Sastrawi, stemming Sastrawi,
  stopword kueri (`data/query_stopwords.txt`), sinonim kata dan frasa (`data/sinonim.json`).
- **Koreksi typo**: jarak edit Levenshtein ke kosakata asli korpus; "kemanan informasi"
  ditampilkan sebagai "Menampilkan hasil untuk keamanan informasi".
- **Inverted index** buatan sendiri, per field: `index[term][doc_id][field] = tf`.
- **Dua model ranking** dari nol: TF-IDF (cosine) dan BM25F sederhana, dengan bobot field,
  title boost, dan pilihan field (nama, deskripsi, CPMK, pokok bahasan).
- **Blok terpisah** untuk mata kuliah prodi dan MKU. MKU tetap muncul bila dicari
  ("pancasila") tanpa mencampuri pencarian topik prodi ("keamanan jaringan").
- **Prioritas mata kuliah dasar** untuk kueri umum (paling banyak 2 term inti dan tidak
  menyebut nama MK, misalnya "saya mau belajar coding"). Di antara MK yang skornya >= 0.5 x
  skor teratas dan mencakup semua topik kueri yang dicakup MK teratas, MK berawalan
  "Dasar"/"Pengantar" naik ke depan, dan prasyarat yang skornya
  juga tinggi (>= 0.75 x skor teratas) ditaruh tepat sebelum MK lanjutannya. Skor tidak
  berubah. Bisa dimatikan lewat `BASIC_PRIORITY` di `config.py`.
- **Mata kuliah serupa**: cosine antar vektor TF-IDF dokumen.
- **Urutan belajar**: prasyarat dari `data/prasyarat.csv` dengan label sumber
  ("resmi (RPS)" bila tertulis di RPS, "disarankan (urutan semester)" bila disimpulkan dari
  kurikulum), mata kuliah lanjutan, dan MK semester lebih awal yang mirip isinya.
- **Web (Flask)**: skor asli dan skor ternormalisasi 0-1, mode bandingkan BM25 vs TF-IDF
  berdampingan, CPMK yang cocok dengan kata kueri disorot, halaman detail per MK, log kueri
  ke `logs/queries.csv`.

## Struktur

```
app.py                  antarmuka web
search_cli.py           demo terminal
run_queries.py          jalankan semua kueri -> hasil_query.md
make_pool.py            buat lembar penilaian relevansi (pooling)
evaluate.py             hitung P@5, nDCG@5, MAP, kappa, ablation
config.py               semua parameter (bobot field, k1, b, title boost, ...)
src/
  extract.py            PDF RPS -> courses_extracted.json, lalu memanggil build_data
  build_data.py         override manual + gabung duplikat + info kurikulum -> courses.json
  preprocess.py         normalisasi, tokenisasi, stopword, stemming, sinonim
  typo.py               koreksi typo
  index.py              inverted index per field
  ranking.py            TF-IDF dan BM25, mata kuliah serupa
  search.py             alur pencarian, blok prodi/MKU, CPMK cocok, urutan belajar
templates/, static/     tampilan web
data/
  raw/                  82 PDF RPS
  processed/            courses_extracted.json (hasil ekstraksi), courses.json (siap pakai)
  kurikulum_sti.json    tabel kurikulum STI (Pedoman Akademik FT 2024/2025)
  manual_overrides.json koreksi manual yang diterapkan setelah ekstraksi
  prasyarat.csv         prasyarat beserta jenis dan sumbernya
  sinonim.json, query_stopwords.txt
  queries.csv           30 kueri evaluasi (20 dev dari proposal, 10 test)
  queries_latihan.csv   20 kueri latihan demo, di luar perhitungan metrik
eval/                   lembar penilaian dan hasil evaluasi
docs/                   catatan tuning dan analisis kegagalan
```

## Data

- Sumber: 82 PDF RPS Prodi STI (beberapa MK punya lebih dari satu versi) dan tabel
  kurikulum di Pedoman Akademik FT UNJ 2024/2025.
- Hasil: 53 dokumen mata kuliah (duplikat sudah digabung, misalnya empat RPS Pendidikan
  Agama menjadi satu entri dengan field `varian`).
- Bangun ulang `courses.json` dari snapshot ekstraksi: `python -m src.build_data`.
- Ekstraksi ulang dari PDF: `python -m src.extract`. Hasil paling sama dengan snapshot bila
  `pdftotext` (Poppler) terpasang; tanpa itu dipakai `pdfplumber` yang teksnya sedikit
  berbeda. Koreksi manual tetap diterapkan lewat `data/manual_overrides.json`.
- Deskripsi Keamanan Siber tidak ada di RPS, jadi diambil dari Pedoman Akademik (field
  `sumber_deskripsi: "pedoman"`). Implementasi Sistem IoT, Perancangan Arsitektur IoT, dan
  Proyek Data dan Analisis tidak punya deskripsi di RPS maupun di pedoman (pedoman hanya
  memuat deskripsi sampai semester 6), jadi dibiarkan kosong.
- Keterbatasan lain: sebagian CPMK tidak terbaca,
  `pokok_bahasan` masih teks mentah yang terpotong 4000 karakter.

## Evaluasi

1. `python make_pool.py`: gabungkan hasil teratas BM25 dan TF-IDF (dan varian ablation) per
   kueri, acak, sembunyikan model dan peringkat -> `eval/lembar_penilaian.csv`.
2. Dua penilai mengisi `nilai_penilai_A` dan `nilai_penilai_B` (0 = tidak relevan,
   1 = agak relevan, 2 = sangat relevan) tanpa melihat hasil sistem. Bila beda 2 poin,
   diskusikan dan isi kolom `nilai_final`.
3. `python evaluate.py` -> `eval/hasil_evaluasi.md` dan `eval/hasil_per_kueri.csv`:
   P@5, nDCG@5, MAP per model dan per set (dev/test), Cohen's kappa, ablation (tanpa
   sinonim, tanpa koreksi typo, tanpa pemisahan MKU, tanpa prioritas dasar).

### Hasil

Dinilai oleh dua anggota kelompok: 30 kueri, 317 pasang kueri-MK, Cohen's kappa 0,623.

| Set | Model | P@5 | nDCG@5 | MAP |
|---|---|---|---|---|
| dev (20 kueri) | BM25 | 0,470 | 0,850 | 0,751 |
| dev (20 kueri) | TF-IDF | 0,440 | 0,828 | 0,749 |
| test (10 kueri) | BM25 | 0,460 | 0,860 | 0,808 |
| test (10 kueri) | TF-IDF | 0,460 | 0,859 | 0,828 |

nDCG@5 dan MAP set test dihitung dari **9 kueri**, bukan 10. T05 ("embeded system dasar")
tidak punya satu pun MK relevan di lembar penilaian karena Dasar Sistem Terbenam tidak pernah
muncul di hasil sistem sehingga tidak masuk pool; nDCG dan AP-nya tidak terdefinisi. P@5
tetap dari 10 kueri. Bila T05 dihitung 0, nDCG@5 test menjadi 0,774 (BM25) / 0,773 (TF-IDF)
dan MAP 0,727 / 0,745. Lihat `docs/analisis_kegagalan.md`.

P@5 terlihat rendah karena banyak kueri hanya punya 1-4 MK relevan (batas atas P@5 rata-rata
0,65 di dev dan 0,60 di test). Sinonim adalah komponen paling berpengaruh: tanpa sinonim
nDCG@5 BM25 turun ke 0,591. Analisis lengkap dan kueri yang gagal ada di
`docs/analisis_kegagalan.md`.

Kueri test (T01-T10) ditulis dari mata kuliah yang diambil acak (`eval/sampel_kueri.py`,
seed 42) dan tidak dipakai untuk menyusun sinonim atau tuning. Perubahan dan alasannya
dicatat di `docs/catatan_tuning.md`.

## Penggunaan AI

Sebagian kode, sinonim, dan dokumentasi disusun dengan bantuan Claude (Anthropic) lalu
diperiksa dan diuji oleh kelompok. Penilaian relevansi untuk evaluasi dilakukan oleh
anggota kelompok.
