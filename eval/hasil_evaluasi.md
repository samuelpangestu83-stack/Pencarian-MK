# Hasil evaluasi

Kueri dinilai lengkap: 30 dari 30. Belum dinilai: -.

Relevan = nilai akhir >= 1 (skala 0/1/2). nDCG memakai nilai 0-2 sebagai gain. MAP dihitung dari 10 teratas.

## Perbandingan model (konfigurasi utama)

| Set | Model | Kueri | P@5 | nDCG@5 | MAP |
|---|---|---|---|---|---|
| dev | BM25 | 20 | 0.470 | 0.850 | 0.751 |
| dev | TF-IDF | 20 | 0.440 | 0.828 | 0.749 |
| test | BM25 | 10 (nDCG/MAP: 9) | 0.460 | 0.860 | 0.808 |
| test | TF-IDF | 10 (nDCG/MAP: 9) | 0.460 | 0.859 | 0.828 |
| semua | BM25 | 30 (nDCG/MAP: 29) | 0.467 | 0.853 | 0.769 |
| semua | TF-IDF | 30 (nDCG/MAP: 29) | 0.447 | 0.838 | 0.774 |

Catatan: T05 tidak punya satu pun MK relevan di lembar penilaian, sehingga nDCG@5 dan AP tidak terdefinisi dan kueri itu tidak ikut rata-rata nDCG@5 dan MAP. P@5 tetap dihitung dari semua kueri (kueri itu bernilai 0).

## Ablation (semua kueri)

| Model | Varian | P@5 | nDCG@5 | MAP |
|---|---|---|---|---|
| BM25 | utama | 0.467 | 0.853 | 0.769 |
| BM25 | tanpa sinonim | 0.327 | 0.591 | 0.513 |
| BM25 | tanpa koreksi typo | 0.467 | 0.853 | 0.769 |
| BM25 | tanpa pemisahan MKU | 0.467 | 0.857 | 0.775 |
| BM25 | tanpa prioritas dasar | 0.467 | 0.853 | 0.769 |
| TF-IDF | utama | 0.447 | 0.838 | 0.774 |
| TF-IDF | tanpa sinonim | 0.333 | 0.607 | 0.522 |
| TF-IDF | tanpa koreksi typo | 0.447 | 0.838 | 0.774 |
| TF-IDF | tanpa pemisahan MKU | 0.440 | 0.834 | 0.761 |
| TF-IDF | tanpa prioritas dasar | 0.447 | 0.838 | 0.774 |

## Kesepakatan penilai

Cohen's kappa (A vs B, 317 pasang nilai): 0.623

## Per kueri (konfigurasi utama)

| Kueri | Set | Model | P@5 | nDCG@5 | AP@10 |
|---|---|---|---|---|---|
| Q01 | dev | BM25 | 0.600 | 0.881 | 0.812 |
| Q01 | dev | TF-IDF | 0.600 | 0.881 | 0.799 |
| Q02 | dev | BM25 | 0.600 | 1.000 | 1.000 |
| Q02 | dev | TF-IDF | 0.600 | 1.000 | 1.000 |
| Q03 | dev | BM25 | 0.400 | 0.682 | 0.643 |
| Q03 | dev | TF-IDF | 0.400 | 0.662 | 0.618 |
| Q04 | dev | BM25 | 0.400 | 0.840 | 0.778 |
| Q04 | dev | TF-IDF | 0.400 | 0.762 | 0.578 |
| Q05 | dev | BM25 | 0.400 | 0.840 | 0.667 |
| Q05 | dev | TF-IDF | 0.400 | 0.840 | 0.767 |
| Q06 | dev | BM25 | 0.400 | 1.000 | 1.000 |
| Q06 | dev | TF-IDF | 0.400 | 1.000 | 1.000 |
| Q07 | dev | BM25 | 0.400 | 1.000 | 1.000 |
| Q07 | dev | TF-IDF | 0.400 | 1.000 | 1.000 |
| Q08 | dev | BM25 | 0.600 | 0.879 | 0.917 |
| Q08 | dev | TF-IDF | 0.600 | 0.879 | 0.917 |
| Q09 | dev | BM25 | 0.400 | 0.924 | 0.750 |
| Q09 | dev | TF-IDF | 0.400 | 0.950 | 0.833 |
| Q10 | dev | BM25 | 0.400 | 0.670 | 0.350 |
| Q10 | dev | TF-IDF | 0.200 | 0.562 | 0.396 |
| Q11 | dev | BM25 | 0.400 | 0.907 | 0.700 |
| Q11 | dev | TF-IDF | 0.200 | 0.760 | 0.667 |
| Q12 | dev | BM25 | 1.000 | 1.000 | 0.921 |
| Q12 | dev | TF-IDF | 0.600 | 0.821 | 0.699 |
| Q13 | dev | BM25 | 0.800 | 0.931 | 0.804 |
| Q13 | dev | TF-IDF | 0.600 | 0.603 | 0.442 |
| Q14 | dev | BM25 | 0.200 | 0.477 | 0.306 |
| Q14 | dev | TF-IDF | 0.400 | 0.716 | 0.624 |
| Q15 | dev | BM25 | 0.400 | 0.778 | 0.625 |
| Q15 | dev | TF-IDF | 0.400 | 0.778 | 0.725 |
| Q16 | dev | BM25 | 0.400 | 1.000 | 1.000 |
| Q16 | dev | TF-IDF | 0.400 | 1.000 | 1.000 |
| Q17 | dev | BM25 | 0.200 | 1.000 | 1.000 |
| Q17 | dev | TF-IDF | 0.200 | 1.000 | 1.000 |
| Q18 | dev | BM25 | 0.800 | 0.840 | 0.600 |
| Q18 | dev | TF-IDF | 0.800 | 0.840 | 0.697 |
| Q19 | dev | BM25 | 0.200 | 0.639 | 0.544 |
| Q19 | dev | TF-IDF | 0.400 | 0.776 | 0.600 |
| Q20 | dev | BM25 | 0.400 | 0.702 | 0.600 |
| Q20 | dev | TF-IDF | 0.400 | 0.739 | 0.625 |
| T01 | test | BM25 | 0.800 | 0.891 | 0.915 |
| T01 | test | TF-IDF | 0.800 | 0.891 | 0.915 |
| T02 | test | BM25 | 0.200 | 1.000 | 1.000 |
| T02 | test | TF-IDF | 0.200 | 1.000 | 1.000 |
| T03 | test | BM25 | 0.200 | 0.760 | 0.643 |
| T03 | test | TF-IDF | 0.200 | 0.760 | 0.611 |
| T04 | test | BM25 | 0.600 | 0.640 | 0.598 |
| T04 | test | TF-IDF | 0.600 | 0.630 | 0.687 |
| T05 | test | BM25 | 0.000 | - | - |
| T05 | test | TF-IDF | 0.000 | - | - |
| T06 | test | BM25 | 0.800 | 0.968 | 0.887 |
| T06 | test | TF-IDF | 0.800 | 0.968 | 0.887 |
| T07 | test | BM25 | 0.200 | 0.477 | 0.396 |
| T07 | test | TF-IDF | 0.200 | 0.477 | 0.388 |
| T08 | test | BM25 | 1.000 | 1.000 | 0.837 |
| T08 | test | TF-IDF | 1.000 | 1.000 | 0.968 |
| T09 | test | BM25 | 0.200 | 1.000 | 1.000 |
| T09 | test | TF-IDF | 0.200 | 1.000 | 1.000 |
| T10 | test | BM25 | 0.600 | 1.000 | 1.000 |
| T10 | test | TF-IDF | 0.600 | 1.000 | 1.000 |
