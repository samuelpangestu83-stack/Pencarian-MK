"""Koreksi typo kueri berbasis jarak edit (Levenshtein).

Kosakata diambil dari kata asli korpus sebelum stemming (lihat InvertedIndex.vocab).
Kata kueri yang tidak dikenal dicocokkan ke kata korpus terdekat.
"""
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

from config import TYPO_LONG_LEN, TYPO_MAX_DIST, TYPO_MIN_LEN
from .preprocess import QUERY_STOPWORDS, STOPWORDS, SYNONYMS, _stem, tokenize

# Kamus kata dasar bahasa Indonesia bawaan Sastrawi (~30 ribu kata). Kata yang ada di
# kamus ini dianggap benar walau tidak muncul di RPS (mis. "kering", "investigasi"),
# supaya tidak "dikoreksi" ke kata korpus yang mirip tulisannya.
KAMUS = set(StemmerFactory().get_words_from_file())


def edit_distance(a, b, limit=None):
    """Jarak Levenshtein: jumlah minimum sisip/hapus/ganti huruf dari a ke b."""
    if limit is not None and abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1,                 # hapus
                           cur[j - 1] + 1,              # sisip
                           prev[j - 1] + (ca != cb)))   # ganti
        prev = cur
    return prev[-1]


class TypoCorrector:
    def __init__(self, vocab, index_terms=()):
        self.vocab = vocab   # kata -> frekuensi di korpus
        self.index_terms = set(index_terms)  # term hasil stemming di indeks
        self.known = set(vocab) | QUERY_STOPWORDS | STOPWORDS | KAMUS
        for phrase in SYNONYMS:
            self.known.update(phrase.split())

    def suggest(self, word):
        if word in self.known or len(word) < TYPO_MIN_LEN or not word.isalpha():
            return None
        # Kata berimbuhan yang stem-nya ada di indeks (mis. "bahas" dari "membahas")
        # bukan typo.
        if _stem(word) in self.index_terms:
            return None
        # Kata <= 8 huruf hanya boleh beda 1 huruf. Kalau boleh 2, kata Inggris yang benar
        # ikut "dikoreksi" ke kata korpus yang mirip ("engineer" -> "engine",
        # "designer" -> "design", "scraping" -> "scaling").
        # Kata berimbuhan yang kata dasarnya ada di kamus ("pelanggan", "dibeli") hanya
        # boleh beda 1 huruf, supaya tidak "dikoreksi" jadi kata lain ("pelanggaran").
        max_d = 1 if len(word) <= TYPO_LONG_LEN or _stem(word) in KAMUS else TYPO_MAX_DIST
        best = None
        for cand, freq in self.vocab.items():
            if cand[0] != word[0] or len(cand) < TYPO_MIN_LEN:
                continue
            d = edit_distance(word, cand, max_d)
            if d <= max_d:
                key = (d, -freq)
                if best is None or key < best[0]:
                    best = (key, cand)
        return best[1] if best else None

    def correct(self, text):
        """Kembalikan (kueri terkoreksi, daftar (kata asli, koreksi))."""
        out, changes = [], []
        for tok in tokenize(text):
            fix = self.suggest(tok)
            if fix:
                changes.append((tok, fix))
            out.append(fix or tok)
        return " ".join(out), changes
