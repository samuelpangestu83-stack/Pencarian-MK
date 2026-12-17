# Analisis kasus gagal

Angka diambil dari `python evaluate.py` setelah lembar penilaian dinilai lengkap oleh dua
anggota kelompok (30 kueri, 317 pasang kueri-MK). Angka per kueri ada di
`eval/hasil_per_kueri.csv`, ringkasan di `eval/hasil_evaluasi.md`. Tanda "-" berarti kueri itu
bukan bagian dari 30 kueri evaluasi, jadi tidak punya label relevansi.

Kategori penyebab yang dipakai:
- **Kosakata beda** (vocabulary mismatch): pengguna dan RPS memakai kata berbeda.
- **Stemming**: Sastrawi menghasilkan stem yang bertabrakan atau salah.
- **Ambigu**: satu kata punya beberapa makna.
- **Data**: isi RPS kosong, terpotong, atau berisi template.
- **Typo**: salah ketik tidak dikoreksi atau salah dikoreksi.
- **Di luar cakupan**: tidak ada MK yang relevan.
- **Model**: kedua model mendapat kata yang sama, tapi cara menghitung skornya membuat urutan beda.

## Ringkasan angka

| Set | Model | P@5 | Batas atas P@5 | nDCG@5 | MAP |
|---|---|---|---|---|---|
| dev (20) | BM25 | 0,470 | 0,650 | 0,850 | 0,751 |
| dev (20) | TF-IDF | 0,440 | 0,650 | 0,828 | 0,749 |
| test (10) | BM25 | 0,460 | 0,600 | 0,860 | 0,808 |
| test (10) | TF-IDF | 0,460 | 0,600 | 0,859 | 0,828 |

**Batas atas P@5** adalah P@5 terbaik yang mungkin: banyak kueri hanya punya 1-4 MK relevan,
jadi walau urutannya sempurna P@5 tidak bisa mencapai 1. Contoh: Q17, T02, dan T09 masing-masing
hanya punya 1 MK relevan, sehingga P@5 maksimalnya 0,2. Karena itu nDCG@5 lebih tepat untuk
menilai kualitas urutan. Dibanding batas atasnya, BM25 mencapai sekitar 72-77% P@5 maksimal.

## Kasus yang sudah diketahui

| Kueri | Kategori | Pengamatan | Penanganan | P@5 BM25 / TF-IDF | nDCG@5 BM25 / TF-IDF |
|---|---|---|---|---|---|
| "cybersecurity" | Kosakata beda | RPS memakai "keamanan siber" | Sinonim -> keamanan siber, security, forensik. Keamanan Siber di posisi 1 | - | - |
| "kemanan informasi" | Typo | Stem "keman" tidak ada di korpus | Koreksi typo -> "keamanan". Keamanan Siber di posisi 1 | - | - |
| "bahasa" | Ambigu | Bahasa manusia vs bahasa pemrograman; urutan TF-IDF dan BM25 beda | Blok MKU (Bahasa Indonesia/Inggris) tampil terpisah di atas karena skornya lebih tinggi; blok prodi berisi MK pemrograman | - | - |
| Q04 "Bagaimana menemukan produk ..." | Stemming | "menemukan" -> "temu" bertabrakan dengan judul Temu Kembali Informasi | `NO_STEM` + stopword kueri | 0,400 / 0,400 | 0,840 / 0,762 |
| "kecerdasan buatan" | Stemming | "buatan" -> "buat" sama dengan "membuat" | `NO_STEM` | - | - |
| Q03 clustering | Kosakata beda | "mengelompokkan pelanggan" vs "clustering" di RPS | Sinonim. Kedua model sekarang Data Mining di posisi 1, tapi Temu Kembali Informasi dan Layanan Sistem & TI (tidak relevan) masih di posisi 2-3, sedangkan Pembelajaran Mesin (nilai 2) baru di posisi 4-5 | 0,400 / 0,400 | 0,682 / 0,662 |
| Q04 market basket | Kosakata beda | "dibeli bersamaan" vs "association rules" | Sinonim; kedua model Data Mining di posisi 1. TF-IDF menaruh Dasar Sistem Terbenam dan Perancangan Jaringan Mandiri di atas Basis Data | 0,400 / 0,400 | 0,840 / 0,762 |
| "keamanan jaringan" (pengamatan penguji) | Perbedaan model + Data | TF-IDF: Keamanan Siber skor tertinggi (tampil di posisi 2 karena Forensik TI, prasyarat disarankannya, ditaruh di depan). BM25: Keamanan Siber baru di posisi 7. RPS Keamanan Siber tidak memuat kata "jaringan" atau "network" sama sekali dan CPMK-nya kosong; deskripsinya dari pedoman. Yang cocok hanya "aman" (8 kali di deskripsi, 1 di nama). Di BM25, TF jenuh (k1): 8 kali "aman" tidak jauh beda dari 1-2 kali, sehingga MK yang cocok dua term (aman + jaringan/network, mis. Pemrograman Jaringan) menang. Di TF-IDF cosine, dokumen pendek yang terpusat pada "aman" punya vektor yang arahnya dekat dengan kueri | Tidak diubah (bukan kueri evaluasi, dan perbaikannya butuh data RPS, bukan sinonim). Dipakai sebagai contoh perbedaan saturasi TF BM25 vs normalisasi panjang vektor pada cosine | - | - |
| "saya mau belajar coding" (pengamatan pengguna, juga ditanyakan saat checkpoint 2) | Kosakata beda + Data | Sinonim coding -> pemrograman/programming/algoritma mengenai banyak RPS, sedangkan deskripsi RPS Dasar Pemrograman salah ketik "permograman" sehingga kata itu tidak cocok. Data dan Analisis (semester 6) di posisi 1 kedua model, Dasar Pemrograman di posisi 5 | Typo data dan sinonim tidak diubah. Ditambah aturan umum prioritas MK dasar untuk kueri pendek yang tidak menyebut nama MK (lihat catatan_tuning.md). Dasar Pemrograman sekarang di posisi 1 kedua model | - | - |
| "how to learn machine learning" | Kosakata beda | Frasa Inggris, "learning" muncul di banyak RPS ("problem based learning") | Sinonim frasa + stopword Inggris; Pembelajaran Mesin di posisi 1 | - | - |

## Kueri evaluasi dengan nilai terendah

| Kueri | Kategori | Pengamatan | P@5 BM25 / TF-IDF | nDCG@5 BM25 / TF-IDF |
|---|---|---|---|---|
| Q14 "mengelola perubahan kebutuhan saat mengembangkan aplikasi" | Kosakata beda | Rekayasa Perangkat Lunak benar di posisi 1, tapi Layanan Sistem & TI (nilai 2) tidak masuk 5 besar BM25. Kata umum "kembang", "butuh", dan "aplikasi" juga cocok dengan Jaringan Komputer Awan, Proyek Aplikasi Perangkat Bergerak, dan Komputasi Awan, sehingga mereka menyalip. Hanya RPS Rekayasa Perangkat Lunak yang memuat "requirement" | 0,200 / 0,400 | 0,477 / 0,716 |
| T07 "cara baca sebaran data sama kemiringan diagram" | Ambigu + Kosakata beda | Statistika benar di posisi 1 (cocok semua kata: sebar, miring, diagram, data). Data dan Analisis (nilai 2) tidak masuk 5 besar karena RPS-nya tidak memuat "sebar" maupun "miring". Sisa 5 besar diisi MK yang cocok satu kata saja: Rekayasa Perangkat Lunak lewat "diagram" (47 kali, maksudnya diagram UML, bukan grafik statistik) dan Etika dan Profesionalisme lewat "baca" | 0,200 / 0,200 | 0,477 / 0,477 |
| Q10 "membuat situs dinamis yang menyimpan data pengguna" | Kosakata beda | Pemrograman Web benar di posisi 1, tapi Basis Data (relevan) tidak masuk 5 besar. Kata "menyimpan data" tidak cukup kuat menarik Basis Data; Paradigma Sistem dan Dasar Elektronika ikut masuk | 0,400 / 0,200 | 0,670 / 0,562 |
| Q13 "merancang pengujian sebelum perangkat lunak dirilis" | Model | BM25 menaruh Rekayasa Perangkat Lunak di posisi 1 (nDCG 0,93). TF-IDF menaruh Proyek Aplikasi Perangkat Bergerak di atasnya dan memasukkan Skripsi. Kata kuerinya sama untuk kedua model. Proyek Aplikasi Perangkat Bergerak memuat "testing" 8 kali dan RPS-nya jauh lebih pendek (sekitar 7.700 karakter, Rekayasa Perangkat Lunak sekitar 28.900). Cosine pada TF-IDF menguntungkan dokumen pendek yang padat satu kata, sedangkan BM25 membatasi efek itu lewat parameter b dan saturasi k1 | 0,800 / 0,600 | 0,931 / 0,603 |
| T03 "nulis karya ilmiah pake bahasa indonesia yg bener" | Logika blok MKU | Bahasa Indonesia benar di posisi 1, tapi karena blok MKU tampil di atas, MKU lain (Pancasila, Wawasan Pendidikan, Kewarganegaraan) ikut mengisi 5 besar dan Metodologi Penelitian (relevan) terdorong keluar. Tanpa pemisahan MKU, nDCG@5 menjadi 1,000 | 0,200 / 0,200 | 0,760 / 0,760 |
| T05 "embeded system dasar" | Typo + Kosakata beda | Gagal total: tidak ada MK sistem terbenam di 5 besar. "embeded" tidak dikoreksi karena koreksi typo hanya mengusulkan kata yang ada di korpus, sedangkan "embedded" hanya ada di kamus sinonim (RPS memakai "sistem terbenam"). Saat proposal, kueri ini sempat berhasil secara kebetulan karena RPS dua MK IoT/terbenam berisi salinan CPMK Kecerdasan Buatan yang memuat kata "embedded"; salinan itu sudah dibuang lewat override. Karena Dasar Sistem Terbenam tidak pernah muncul di hasil, MK itu tidak masuk lembar penilaian sama sekali, sehingga T05 tidak punya MK relevan (keterbatasan metode pooling) | 0,000 / 0,000 | - / - |

T05 adalah kueri test, jadi sistem sengaja tidak diubah setelah melihat hasilnya. Perbaikan yang
masuk akal untuk pengembangan berikutnya: koreksi typo juga mengusulkan kata dari kamus sinonim
("embeded" -> "embedded" -> "benam"), lalu dievaluasi ulang dengan kueri baru.

## Kasus dari kueri test dan latihan (tidak dipakai untuk tuning)

| Kueri | Kategori | Pengamatan | P@5 BM25 / TF-IDF | nDCG@5 BM25 / TF-IDF |
|---|---|---|---|---|
| T05 "embeded system dasar" | Typo | Lihat tabel di atas | 0,000 / 0,000 | - / - |
| T06 "hakikat pendidikan dan karakter pendidik" | Logika blok MKU | Wawasan Pendidikan (MKU) skornya tertinggi, tapi awalnya ditaruh di bawah blok prodi (Technopreneurship & Inovasi di posisi 1) karena kueri tidak memuat kata kunci MKU. Sudah diperbaiki: MKU di atas bila skornya melebihi prodi (lihat catatan_tuning.md). Pemisahan MKU sekarang menaikkan nDCG@5 kueri ini dari 0,847 menjadi 0,968 | 0,800 / 0,800 | 0,968 / 0,968 |
| L05 "... buat maba" | Typo | "maba" (slang) salah dikoreksi jadi "maya" | - | - |
| L17 "naive bayes sama svm" | Data | Temu Kembali Informasi di atas Pembelajaran Mesin (naive bayes juga ada di RPS TKI) | - | - |
| L19 "les gitar online", L20 "resep kue kering" | Di luar cakupan | Awalnya L19 tetap dapat hasil karena "online" dari template RPS cocok. Setelah boilerplate RPS jadi stopword, keduanya tanpa hasil. Belum ada ambang skor minimum, jadi kueri ngawur lain masih bisa dapat hasil lemah | - | - |
| "AI", "sistem pakar" (uji penguji) | Data | RPS Perancangan Sistem Terbenam Mobile dan Implementasi Sistem IoT berisi salinan CPMK dan bahan kajian Kecerdasan Buatan, sehingga keduanya di atas KB. Setelah override: "AI" -> KB #1. "sistem pakar" masih gagal (istilah ini tidak ada di RPS KB yang terbaca) | - | - |
| "jarkom" (uji penguji) | Kosakata beda | Singkatan belum ada di sinonim, hasil kosong | - | - |
| Kueri dev/test berkalimat natural (Q01, Q04, Q07, Q13, Q17, T04) | Typo (koreksi palsu) | Kata benar berimbuhan sempat "dikoreksi" ("pelanggan" -> "pelanggaran"). Sudah diperbaiki, lihat catatan_tuning.md. Ablation "tanpa koreksi typo" sekarang memberi angka sama persis dengan konfigurasi utama, artinya koreksi typo tidak lagi mengubah satu pun kueri evaluasi | lihat per kueri | lihat per kueri |

## Kesimpulan

**Model mana yang lebih baik?** BM25 sedikit lebih baik di set dev (nDCG@5 0,850 vs 0,828;
P@5 0,470 vs 0,440). Di set test keduanya hampir sama (nDCG@5 0,860 vs 0,859; P@5 sama 0,460),
dan TF-IDF malah sedikit unggul di MAP (0,828 vs 0,808). Per kueri, BM25 menang di 7 kueri, kalah
di 4, dan seri di 18 (29 kueri yang punya MK relevan). Jadi BM25 lebih stabil, tapi selisihnya
kecil dan tidak konsisten di set test. Dengan hanya 10 kueri test, selisih sekecil ini belum bisa
disebut signifikan. BM25 dipakai sebagai model bawaan di web.

**Pengaruh sinonim, koreksi typo, dan pemisahan MKU (ablation):**
- **Sinonim** paling berpengaruh. Tanpa sinonim, nDCG@5 BM25 turun dari 0,853 ke 0,591. Efeknya
  jauh lebih besar di set dev (0,850 -> 0,500) daripada di set test (0,860 -> 0,793). Ini tanda
  *overfitting*: sebagian sinonim ditambahkan setelah melihat kegagalan kueri dev
  (dicatat di catatan_tuning.md), jadi angka dev terlalu optimis. Set test memberi gambaran yang
  lebih jujur: sinonim tetap membantu, sekitar +0,07 nDCG@5.
- **Koreksi typo** tidak mengubah angka sama sekali, karena 30 kueri evaluasi hampir tidak
  mengandung typo yang bisa dikoreksi (satu-satunya, T05, tidak terkoreksi). Fitur ini berguna
  untuk kueri bebas saat demo ("kemanan informasi"), tapi belum terukur di evaluasi.
- **Pemisahan MKU** hampir netral di angka (BM25 0,853 vs 0,857 tanpa pemisahan). Ia membantu T06
  tapi merugikan T03, karena blok MKU yang tampil di atas ikut mendorong MK prodi yang relevan
  keluar dari 5 besar. Pemisahan tetap dipertahankan karena tujuannya tampilan (MK umum tidak
  bercampur dengan MK prodi), bukan menaikkan skor.
- **Prioritas MK dasar** tidak mengubah angka, karena semua kueri evaluasi lebih dari dua kata
  inti sehingga aturannya tidak aktif. Efeknya hanya terlihat pada kueri pendek seperti
  "saya mau belajar coding" (lihat catatan_tuning.md).

**Kesepakatan penilai:** Cohen's kappa 0,623 (penilai A vs B, 317 pasang). Menurut skala Landis
dan Koch, ini termasuk *substantial agreement* (0,61-0,80). Dari 317 pasang, 69 berbeda nilai,
dan tidak ada yang berbeda 2 poin (0 vs 2). Penilai B lebih longgar: B memberi nilai 0 pada 157
pasang, A pada 217 pasang. Nilai akhir diputuskan lewat diskusi.

**Penyebab kegagalan paling sering:** kosakata beda. Pada hampir semua kueri dengan nilai rendah
(Q03, Q10, Q14, T05, T07), MK teratas sudah benar, tapi MK relevan berikutnya tidak masuk 5 besar
karena RPS MK itu tidak memuat istilah yang dipakai kueri (contoh: RPS Data dan Analisis tidak
memuat "sebar"/"miring", hanya RPS Rekayasa Perangkat Lunak yang memuat "requirement"). Kata
umum seperti "data", "aplikasi", "kembang", dan "diagram" lalu menarik MK yang tidak relevan.
Penyebab kedua adalah kualitas data RPS (teks template, salinan CPMK dari MK lain, deskripsi
kosong). Keterbatasan evaluasi: kandidat penilaian diambil dari hasil kedua model (pooling), jadi
MK relevan yang tidak pernah ditemukan sistem (contoh: Dasar Sistem Terbenam untuk T05) tidak
pernah dinilai dan dianggap tidak relevan.
