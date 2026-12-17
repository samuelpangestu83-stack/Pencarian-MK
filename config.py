"""Konfigurasi mesin pencari di satu tempat.

Perubahan nilai di sini dan pengaruhnya dicatat di docs/catatan_tuning.md.
Tuning hanya boleh memakai kueri set dev (data/queries.csv, set=dev).
"""

# Bobot tiap field saat menggabungkan tf antar field (BM25F sederhana).
FIELD_WEIGHTS = {"nama": 3.0, "deskripsi": 2.0, "cpmk": 2.0, "pokok_bahasan": 1.0}

# BM25: k1 mengatur seberapa cepat tf jenuh, b mengatur normalisasi panjang dokumen.
BM25_K1 = 1.5
BM25_B = 0.75

# Title boost: skor dikali (1 + TITLE_BOOST * porsi term kueri yang muncul di nama MK).
TITLE_BOOST = 0.5

# Koreksi typo: jarak edit maksimum, dan panjang kata minimum yang dikoreksi.
TYPO_MAX_DIST = 2
TYPO_MIN_LEN = 4
# Jarak 2 hanya untuk kata yang lebih panjang dari ini; kata <= 8 huruf maksimal jarak 1.
TYPO_LONG_LEN = 8

# Blok MKU ditampilkan bila skor MKU teratas >= rasio ini x skor prodi teratas.
MKU_SHOW_RATIO = 0.5

# Prioritas mata kuliah dasar, hanya untuk kueri umum: paling banyak BASIC_MAX_TERMS term
# inti dan tidak menyebut nama MK lengkap ("saya mau belajar coding" -> [coding]).
# - MK dengan skor >= BASIC_MIN_RATIO x skor teratas blok dianggap relevan.
# - Hanya MK yang mencakup semua topik kueri yang dicakup MK teratas boleh dipindah
#   ("coding buat website": Pemrograman Web tetap di atas Dasar Pemrograman).
# - Di antara yang relevan, MK berawalan "Dasar"/"Pengantar" naik ke depan.
# - Prasyarat (data/prasyarat.csv) dengan skor >= BASIC_PREREQ_RATIO x skor teratas
#   ditaruh tepat sebelum MK lanjutannya.
# Nilai dipilih setelah membandingkan beberapa varian (lihat docs/catatan_tuning.md).
# Dievaluasi sebagai ablation "tanpa prioritas dasar".
BASIC_PRIORITY = True
BASIC_MAX_TERMS = 2
BASIC_MIN_RATIO = 0.5
BASIC_PREREQ_RATIO = 0.75

# Field untuk "mata kuliah serupa". pokok_bahasan tidak dipakai karena banyak berisi
# teks template RPS yang sama, sehingga dokumen yang tidak berhubungan tampak mirip.
SIMILAR_FIELDS = ["nama", "deskripsi", "cpmk"]

# Jumlah hasil per blok.
TOP_K = 10
