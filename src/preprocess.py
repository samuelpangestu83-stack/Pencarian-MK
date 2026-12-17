"""Pre-processing: case folding, tokenisasi, stopword removal, stemming (Sastrawi).

Untuk kueri ada langkah tambahan (preprocess_query):
1. buang kata pembuka/pengisi (data/query_stopwords.txt),
2. ekspansi sinonim, termasuk frasa seperti "machine learning" (data/sinonim.json),
3. lalu pre-processing biasa.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

DATA = Path(__file__).resolve().parent.parent / "data"

_stemmer = StemmerFactory().create_stemmer()
STOPWORDS = set(StopWordRemoverFactory().get_stop_words()) | {
    "mahasiswa", "mampu", "mata", "kuliah", "pertemuan", "minggu", "sub", "cpmk",
    # Boilerplate template RPS yang muncul di banyak dokumen tanpa terkait topik MK:
    # kutipan SDG di kepala RPS dan keterangan moda kuliah (offline/online, MS Teams).
    "sdg", "sdgs", "offline", "online", "daring", "luring", "microsoft", "teams", "zoom",
}

# Kata yang tidak di-stem karena stem-nya bertabrakan dengan kata lain:
# "menemukan" -> "temu" (bentrok dengan judul Temu Kembali Informasi),
# "buatan" -> "buat" (bentrok dengan "membuat", yang ada di hampir semua RPS).
NO_STEM = {"menemukan", "ditemukan", "penemuan", "temuan", "buatan"}


@lru_cache(maxsize=None)
def _stem(tok):
    # Token yang mengandung angka atau istilah teknis Inggris (learning, computing)
    # tidak diubah oleh Sastrawi, jadi aman dilewatkan langsung.
    if tok in NO_STEM:
        return tok
    return _stemmer.stem(tok)


def normalize(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)   # buang tanda baca/simbol
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text):
    return normalize(text).split()


def keep(tok):
    return tok not in STOPWORDS and len(tok) > 1 and not tok.isdigit()


def preprocess(text):
    return [_stem(t) for t in tokenize(text) if keep(t)]


def _load_stopwords():
    lines = (DATA / "query_stopwords.txt").read_text(encoding="utf-8").splitlines()
    return {l.strip() for l in lines if l.strip() and not l.startswith("#")}


def _load_synonyms():
    raw = json.loads((DATA / "sinonim.json").read_text(encoding="utf-8"))
    return {normalize(k): v for k, v in raw.items() if not k.startswith("_")}


QUERY_STOPWORDS = _load_stopwords()
SYNONYMS = _load_synonyms()
MAX_PHRASE = max(len(k.split()) for k in SYNONYMS)


def expand_synonyms(tokens):
    """Cocokkan frasa terpanjang dulu (maks. MAX_PHRASE kata), lalu tambah sinonimnya.
    Token asli tetap disimpan."""
    out, i = [], 0
    while i < len(tokens):
        for n in range(min(MAX_PHRASE, len(tokens) - i), 0, -1):
            phrase = " ".join(tokens[i:i + n])
            if phrase in SYNONYMS:
                out.extend(tokens[i:i + n])
                for s in SYNONYMS[phrase]:
                    out.extend(tokenize(s))
                i += n
                break
        else:
            out.append(tokens[i])
            i += 1
    return out


def clean_query_tokens(text):
    """Token kueri setelah kata pembuka/pengisi dibuang (belum di-stem)."""
    return [t for t in tokenize(text) if t not in QUERY_STOPWORDS]


def preprocess_query(text, use_synonyms=True):
    toks = clean_query_tokens(text)
    if use_synonyms:
        toks = expand_synonyms(toks)
    return [_stem(t) for t in toks if keep(t)]
