# Analisis kasus gagal (kerangka)

Isi kolom angka setelah `python evaluate.py` dijalankan dari lembar penilaian yang sudah
dinilai. Angka per kueri ada di `eval/hasil_per_kueri.csv`. Pengamatan di bawah berasal dari
`hasil_query.md` (peringkat, bukan metrik).

Kategori penyebab yang dipakai:
- **Kosakata beda** (vocabulary mismatch): pengguna dan RPS memakai kata berbeda.
- **Stemming**: Sastrawi menghasilkan stem yang bertabrakan atau salah.
- **Ambigu**: satu kata punya beberapa makna.
- **Data**: isi RPS kosong, terpotong, atau berisi template.
- **Typo**: salah ketik tidak dikoreksi atau salah dikoreksi.
- **Di luar cakupan**: tidak ada MK yang relevan.

## Kasus yang sudah diketahui

| Kueri | Kategori | Pengamatan | Penanganan | P@5 BM25 / TF-IDF | nDCG@5 BM25 / TF-IDF |
|---|---|---|---|---|---|
| "cybersecurity" | Kosakata beda | RPS memakai "keamanan siber" | Sinonim -> keamanan siber, security, forensik. Keamanan Siber di posisi 1 | | |
| "kemanan informasi" | Typo | Stem "keman" tidak ada di korpus | Koreksi typo -> "keamanan". Keamanan Siber di posisi 1 | | |
| "bahasa" | Ambigu | Bahasa manusia vs bahasa pemrograman; urutan TF-IDF dan BM25 beda | Blok MKU (Bahasa Indonesia/Inggris) tampil terpisah di atas karena skornya lebih tinggi; blok prodi berisi MK pemrograman | | |
| "menemukan ..." | Stemming | "menemukan" -> "temu" bertabrakan dengan judul Temu Kembali Informasi | `NO_STEM` + stopword kueri | | |
| "kecerdasan buatan" | Stemming | "buatan" -> "buat" sama dengan "membuat" | `NO_STEM` | | |
| Q03 clustering | Kosakata beda | "mengelompokkan pelanggan" vs "clustering" di RPS | Sinonim; BM25 benar, TF-IDF masih Layanan Sistem & TI di posisi 1 | | |
| Q04 market basket | Kosakata beda | "dibeli bersamaan" vs "association rules" | Sinonim; kedua model sekarang Data Mining di posisi 1 | | |
| "saya mau belajar coding" (pengamatan pengguna, juga ditanyakan saat checkpoint 2) | Kosakata beda + Data | Sinonim coding -> pemrograman/programming/algoritma mengenai banyak RPS, sedangkan deskripsi RPS Dasar Pemrograman salah ketik "permograman" sehingga kata itu tidak cocok. Data dan Analisis (semester 6) di posisi 1 kedua model, Dasar Pemrograman di posisi 5 | Typo data dan sinonim tidak diubah. Ditambah aturan umum prioritas MK dasar untuk kueri pendek yang tidak menyebut nama MK (lihat catatan_tuning.md). Dasar Pemrograman sekarang di posisi 1 kedua model | | |
| "how to learn machine learning" | Kosakata beda | Frasa Inggris, "learning" muncul di banyak RPS ("problem based learning") | Sinonim frasa + stopword Inggris; Pembelajaran Mesin di posisi 1 | | |

## Kasus dari kueri test dan latihan (tidak dipakai untuk tuning)

| Kueri | Kategori | Pengamatan | P@5 BM25 / TF-IDF | nDCG@5 BM25 / TF-IDF |
|---|---|---|---|---|
| T05 "embeded system dasar" | Typo | Dikoreksi ke "embedded"; Perancangan Sistem Terbenam Mobile di atas Dasar Sistem Terbenam | | |
| T06 "hakikat pendidikan dan karakter pendidik" | Logika blok MKU | Wawasan Pendidikan (MKU) skornya tertinggi, tapi awalnya ditaruh di bawah blok prodi (Technopreneurship & Inovasi di posisi 1) karena kueri tidak memuat kata kunci MKU. Sudah diperbaiki: MKU di atas bila skornya melebihi prodi (lihat catatan_tuning.md) | | |
| L05 "... buat maba" | Typo | "maba" (slang) salah dikoreksi jadi "maya" | - | - |
| L17 "naive bayes sama svm" | Data | Temu Kembali Informasi di atas Pembelajaran Mesin (naive bayes juga ada di RPS TKI) | - | - |
| L19 "les gitar online", L20 "resep kue kering" | Di luar cakupan | Awalnya L19 tetap dapat hasil karena "online" dari template RPS cocok. Setelah boilerplate RPS jadi stopword, keduanya tanpa hasil. Belum ada ambang skor minimum, jadi kueri ngawur lain masih bisa dapat hasil lemah | - | - |
| "AI", "sistem pakar" (uji penguji) | Data | RPS Perancangan Sistem Terbenam Mobile dan Implementasi Sistem IoT berisi salinan CPMK dan bahan kajian Kecerdasan Buatan, sehingga keduanya di atas KB. Setelah override: "AI" -> KB #1. "sistem pakar" masih gagal (istilah ini tidak ada di RPS KB yang terbaca) | - | - |
| "jarkom" (uji penguji) | Kosakata beda | Singkatan belum ada di sinonim, hasil kosong | - | - |
| Kueri dev/test berkalimat natural (Q01, Q04, Q07, Q13, Q17, T04) | Typo (koreksi palsu) | Kata benar berimbuhan sempat "dikoreksi" ("pelanggan" -> "pelanggaran"). Sudah diperbaiki, lihat catatan_tuning.md | | |

## Kesimpulan (isi setelah evaluasi)

- Model mana yang lebih baik di set test, dan apakah sama dengan di set dev?
- Seberapa besar pengaruh sinonim, koreksi typo, dan pemisahan MKU (tabel ablation)?
- Kappa antar penilai: seberapa konsisten penilaian?
- Penyebab kegagalan paling sering?
