# Catatan perubahan dan tuning

Aturan: tuning hanya memakai kueri set **dev** (Q01-Q20). Kueri set **test** (T01-T10)
tidak dipakai untuk menyusun sinonim atau memilih parameter. Konfigurasi akhir ada di
`config.py`.

Sampai lembar penilaian diisi, "sebelum/sesudah" di bawah ini hanya pengamatan peringkat
teratas (top-1), **bukan metrik**. Angka P@5/nDCG@5/MAP diisi setelah `evaluate.py`
dijalankan dari penilaian manusia.

## 1. Data

| Perubahan | Alasan | Pengaruh |
|---|---|---|
| Duplikat digabung (Imk + Interaksi Manusia & Komputer, Pai + 4 varian Pendidikan Agama, Pancasila + Pendidikan Pancasila, Forensik It + Forensik Ti) | Dokumen kembar memenuhi top-5 dengan isi yang sama | 60 -> 53 dokumen. Satu MK hanya muncul sekali di hasil |
| Field `semester`, `sks`, `kode`, `kategori` dari kurikulum 2024/2025 | Kebutuhan UI, pemisahan MKU, urutan belajar | Semua 53 dokumen cocok dengan kurikulum; 2 tanpa semester (Dasar Elektronika, Proyek Aplikasi Perangkat Bergerak) |
| Deskripsi Keamanan Siber diisi dari Pedoman Akademik FT 2024/2025 (halaman PDF 309) lewat override, `sumber_deskripsi: "pedoman"` | RPS-nya tidak memuat deskripsi | Keamanan Siber sekarang juga ditemukan lewat "malware", "cyber law", "hacking". Tiga MK lain (Implementasi Sistem IoT, Perancangan Arsitektur IoT, Proyek Data dan Analisis) tidak punya deskripsi di pedoman, jadi tetap kosong |
| Perbaikan data RPS lewat override (setelah review penguji): CPMK dan pokok bahasan Perancangan Sistem Terbenam Mobile dan Implementasi Sistem IoT dikosongkan karena isinya salinan RPS Kecerdasan Buatan; Sub-CPMK Statistika (berisi materi KB) dibuang; deskripsi PSTM dan Komputer Visi (hanya "MK") serta Data Mining (salah ambil) diganti dari pedoman. Deskripsi < 20 karakter dianggap kosong | Kueri "AI" menaruh PSTM dan IoT di atas Kecerdasan Buatan; "MK serupa" ikut kacau | "AI": Kecerdasan Buatan dari #3 ke #1. Alasan tiap override tertulis di kunci `_alasan` |
| Stopword dokumen untuk boilerplate RPS: sdg, sdgs, offline, online, daring, luring, microsoft, teams, zoom | Kata dari template RPS (kutipan SDG, moda kuliah) membuat MK yang tak berhubungan tampak mirip dan membuat kueri ngawur tetap dapat hasil | KB ~ Pemrograman Basis Data turun 0.32 -> 0.20; "les gitar online" kini tanpa hasil. Sisa kata SDG yang juga bermakna topik (inovasi, industri, infrastruktur) dibiarkan |
| Koreksi manual dipindah ke `data/manual_overrides.json` | Ekstraksi ulang dulu menimpa koreksi TKI dan CPMK Kecerdasan Buatan | Diverifikasi: ekstraksi ulang + override menghasilkan isi yang sama untuk kedua entri |

Catatan: di laptop tanpa `pdftotext`, ekstraksi memakai `pdfplumber` dan teks dokumen lain
sedikit berbeda dari snapshot `data/processed/courses_extracted.json` (yang dibuat dengan
`pdftotext`). Karena itu snapshot tersebut disimpan di repo dan dipakai sebagai sumber.

## 2. Pre-processing

| Perubahan | Alasan |
|---|---|
| `NO_STEM = {menemukan, ditemukan, penemuan, temuan, buatan}` | "menemukan" -> "temu" bertabrakan dengan judul Temu Kembali Informasi. "buatan" -> "buat" bertabrakan dengan "membuat" yang ada di hampir semua RPS, sehingga kueri "kecerdasan buatan" ikut mencocokkan dokumen apa saja |
| Sinonim dan stopword kueri dipindah ke `data/sinonim.json` dan `data/query_stopwords.txt` | Mudah diedit tanpa mengubah kode |
| Sinonim frasa (pencocokan frasa terpanjang, maks. 3 kata) | "machine learning", "cyber security", "ui ux", "big data" dikenali sebagai satu konsep |
| Target sinonim diganti ke istilah yang benar-benar ada di RPS | Sinonim lama "klaster" dan "asosiasi" tidak muncul di korpus (df = 0), jadi tidak berpengaruh. Diganti "clustering", "association", "rules", "apriori" |
| Stopword kueri ditambah kata pembuka sehari-hari (pengen, gimana, yg, dong, sih, aja, matkul, how, to, learn, ...) | Kueri gaya mahasiswa tidak tercemar kata yang tidak bermakna topik |
| Kata "dibeli" dihapus dari stopword | Ditambahkan sebelumnya khusus untuk Q04. Stem-nya tidak ada di korpus, jadi tanpa stopword pun tidak berpengaruh |

Sinonim yang ditambah **setelah melihat kueri dev gagal** (perlu disebut di laporan):
- "bersamaan" -> association, rules, apriori (Q04)
- "mengelompokkan", "pengelompokan" -> clustering (Q03)
- "heuristik" -> heuristic (Q05; RPS memakai dua ejaan)
- "buram", "objek", "foto", "gambar" -> citra (Q06, Q07)
- "mengurutkan", "pencari" -> ranking, temu kembali informasi (Q08)
- "kontainer", "iaas/paas/saas" -> komputasi awan (Q15, Q16)
- "insiden", "bukti" -> forensik (Q17, Q18)
- "usaha", "bisnis" -> technopreneurship (Q19, Q20)

Sinonim lainnya disusun dari daftar topik umum prodi (AI, ML, web, mobile, IoT, cloud, UI/UX,
dll.) sebelum kueri test ditulis.

## 3. Koreksi typo

- Jarak edit Levenshtein <= 2 (<= 1 untuk kata <= 5 huruf), huruf pertama harus sama,
  pilih jarak terkecil lalu kata paling sering di korpus.
- Kata **tidak** dikoreksi bila: ada di kosakata korpus, stopword, kunci sinonim, kamus
  kata dasar Sastrawi (~30 ribu kata), atau stem-nya ada di indeks ("bahas" dari "membahas").
- Kamus Sastrawi ditambahkan setelah melihat kueri **latihan** (bukan test): "kering" sempat
  dikoreksi jadi "kevin" (nama di RPS), "investigasi" jadi "investasi". Ini perbaikan umum
  pada korektor, bukan penyesuaian untuk satu kueri.
- Setelah review penguji: kata berimbuhan yang kata dasarnya ada di kamus hanya boleh
  dikoreksi dengan jarak 1. Sebelumnya kueri dev/test natural kena koreksi palsu:
  "pelanggan" -> "pelanggaran" (Q01, Q03), "dibeli" -> "dibagi" (Q04), "memisahkan" ->
  "memecahkan" (Q07), "dirilis" -> "dipilih" (Q13), "menyalin" -> "menjamin" (Q17).
  "sampe", "sampai", "maba" ditambahkan ke stopword kueri (T04, L05, L11). Karena ditemukan
  dari kueri dev **dan test**, perubahan ini dicatat terbuka. Sisa: "linked" -> "link" (T09).

## 4. Ranking

| Perubahan | Nilai | Alasan |
|---|---|---|
| Title boost | skor x (1 + 0.5 x porsi term kueri yang ada di nama MK) | MK yang namanya memuat kata kueri seharusnya di atas MK yang hanya menyebutnya sekilas |
| Pencarian per field | parameter `fields` | Kebutuhan Topik 3; dipakai di UI lewat centang field |
| Normalisasi skor tampilan | skor / skor teratas (0-1) | Skor BM25 (tak terbatas) dan cosine (0-1) bisa dilihat berdampingan |
| Mata kuliah serupa memakai field nama, deskripsi, CPMK saja | `SIMILAR_FIELDS` | Dengan `pokok_bahasan`, Keamanan Siber "mirip" Proyek Data dan Analisis (cosine 0.74) hanya karena template RPS kosongnya sama |
| Blok MKU di atas bila skor MKU teratas > skor prodi teratas | `src/search.py` | Ditemukan dari kueri **test** T06 ("hakikat pendidikan ..."): Wawasan Pendidikan skornya 3x skor prodi teratas tapi tampil di bawah blok prodi karena kueri tidak memuat kata kunci MKU. Ini perbaikan logika urutan blok, bukan sinonim atau parameter, tapi tetap dicatat karena asalnya dari set test. Kalau kelompok ingin set test benar-benar bersih, kembalikan baris `mku_first` ke versi lama (hanya `explicit_mku`) |
| Bobot field, k1, b | belum diubah (3/2/2/1, k1 = 1.5, b = 0.75) | Tuning butuh label relevansi set dev. Akan dilakukan setelah lembar penilaian diisi |

## 5. Sebelum / sesudah (top-1, kueri dev)

Dibandingkan dengan `hasil_query.md` di commit `06c5c2b`.

| Kueri | Sebelum BM25 | Sebelum TF-IDF | Sesudah BM25 | Sesudah TF-IDF |
|---|---|---|---|---|
| Q04 | Data Mining | Layanan Sistem & TI | Data Mining | **Data Mining** |
| Q10 | Pemrograman Aplikasi Bergerak | Pemrograman Web | **Pemrograman Web** | Pemrograman Web |
| Q13 | Rekayasa Perangkat Lunak | Skripsi | Rekayasa Perangkat Lunak | Proyek Aplikasi Perangkat Bergerak |
| Q14 | Rekayasa Perangkat Lunak | Layanan Sistem & TI | Rekayasa Perangkat Lunak | **Rekayasa Perangkat Lunak** |

Top-1 16 kueri dev lainnya tidak berubah. Q03 TF-IDF masih meleset (Layanan Sistem & TI).
