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

# Blok MKU ditampilkan bila skor MKU teratas >= rasio ini x skor prodi teratas.
MKU_SHOW_RATIO = 0.5

# Field untuk "mata kuliah serupa". pokok_bahasan tidak dipakai karena banyak berisi
# teks template RPS yang sama, sehingga dokumen yang tidak berhubungan tampak mirip.
SIMILAR_FIELDS = ["nama", "deskripsi", "cpmk"]

# Jumlah hasil per blok.
TOP_K = 10
