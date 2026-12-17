"""Antarmuka web (Flask): cari mata kuliah dari RPS, tampilkan skor, CPMK yang cocok,
mata kuliah serupa, dan urutan belajar."""
import csv
import json
import re
import time
from datetime import datetime
from itertools import zip_longest
from pathlib import Path

from flask import Flask, abort, render_template, request

from src.index import FIELDS
from src.search import SearchEngine, highlight, split_sentences

app = Flask(__name__)
engine = SearchEngine()

MODEL_LABELS = {"bm25": "BM25", "tfidf": "TF-IDF", "both": "Bandingkan"}
FIELD_LABELS = {"nama": "Nama", "deskripsi": "Deskripsi", "cpmk": "CPMK",
                "pokok_bahasan": "Pokok bahasan"}
EXAMPLES = ["pengen bisa bikin aplikasi android", "kemanan informasi",
            "how to learn machine learning", "cara ngolah data penjualan biar keliatan polanya",
            "matkul yg bahas jaringan sensor", "pancasila"]
BASE = Path(__file__).resolve().parent
LOG = BASE / "logs" / "queries.csv"
JENIS = {"prodi": "Wajib prodi", "pilihan": "Pilihan", "mku": "MKU"}


def load_rumpun():
    """Rumpun mata kuliah (dikelompokkan manual) untuk menu "Jelajah per bidang"."""
    data = json.loads((BASE / "data" / "rumpun.json").read_text(encoding="utf-8"))
    groups, of_doc = [], {}
    for g in data["rumpun"]:
        docs = [engine.idx.by_name(n) for n in g["mk"]]
        groups.append({"slug": g["slug"], "nama": g["nama"], "docs": docs})
        for d in docs:
            of_doc[d["id"]] = g["nama"]
    return groups, of_doc


RUMPUN, RUMPUN_OF = load_rumpun()


def facets(results):
    """Jumlah hasil per semester, SKS, dan jenis untuk sidebar filter.
    Dihitung dari hasil yang tampil saja; ranking tidak berubah."""
    seen = {}
    for res in results.values():
        for r in res["prodi"] + res["mku"]:
            seen[r["id"]] = r["doc"]
    count = {"semester": {}, "sks": {}, "jenis": {}}
    for d in seen.values():
        for key, val in (("semester", d.get("semester")), ("sks", d.get("sks")),
                         ("jenis", d["kategori"])):
            count[key][val] = count[key].get(val, 0) + 1
    order = lambda kv: (kv[0] is None, kv[0] if isinstance(kv[0], int) else 0)
    return {k: sorted(v.items(), key=order) for k, v in count.items()}, len(seen)


def rank_changes(results):
    """Mode Bandingkan: selisih peringkat TF-IDF terhadap BM25 per blok.
    Positif = naik di TF-IDF, None = tidak ada di daftar BM25."""
    if set(results) != {"bm25", "tfidf"}:
        return {}, 0
    change, same = {}, 0
    for block in ("prodi", "mku"):
        pos = {r["id"]: i for i, r in enumerate(results["bm25"][block])}
        for i, r in enumerate(results["tfidf"][block]):
            change[r["id"]] = pos[r["id"]] - i if r["id"] in pos else None
            same += r["id"] in pos
    return change, same


def compare_rows(results):
    """Mode Bandingkan: pasangkan hasil BM25 dan TF-IDF per peringkat, per blok,
    untuk tabel berdampingan. Urutan dan skor tiap model tidak diubah."""
    if set(results) != {"bm25", "tfidf"}:
        return []
    bm, tf = results["bm25"], results["tfidf"]
    groups = []
    for block in (("mku", "prodi") if bm.get("mku_first") else ("prodi", "mku")):
        if block == "mku" and not (bm["mku"] or tf["mku"]):
            continue
        # baris ke-i = peringkat i di BM25 dan di TF-IDF; yang lebih pendek diisi None
        groups.append({"block": block, "rows": list(zip_longest(bm[block], tf[block]))})
    return groups


def log_query(q, res, model):
    LOG.parent.mkdir(exist_ok=True)
    new = not LOG.exists()
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["waktu", "kueri", "kueri_terkoreksi", "model", "top3"])
        top3 = " | ".join(r["doc"]["nama"] for r in res["flat"][:3])
        w.writerow([datetime.now().isoformat(timespec="seconds"), q,
                    res["corrected"] or "", model, top3])


def snippet(text, n=240):
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= n:
        return text
    return text[:n].rsplit(" ", 1)[0] + "…"


@app.template_filter("hl")
def hl_filter(text, terms):
    return highlight(text, terms)


@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    model = request.args.get("model", "bm25")
    model = model if model in MODEL_LABELS else "bm25"
    fields = [f for f in request.args.getlist("f") if f in FIELDS] or list(FIELDS)
    use_typo = request.args.get("asli") != "1"   # ?asli=1: cari persis yang diketik

    results, ms = {}, 0
    if q:
        start = time.perf_counter()
        for m in (["bm25", "tfidf"] if model == "both" else [model]):
            results[m] = engine.search(q, model=m, fields=fields, use_typo=use_typo)
        ms = (time.perf_counter() - start) * 1000
        log_query(q, next(iter(results.values())), model)
    first = next(iter(results.values()), None)
    facet, total = facets(results)
    change, same = rank_changes(results)
    pairs = compare_rows(results)
    return render_template("index.html", q=q, model=model, fields=fields, results=results,
                           first=first, models=MODEL_LABELS, field_labels=FIELD_LABELS,
                           examples=EXAMPLES, snippet=snippet, use_typo=use_typo,
                           ms=ms, facet=facet, total=total, change=change, same=same, pairs=pairs,
                           jenis=JENIS, rumpun=RUMPUN, n_docs=len(engine.idx.docs))


@app.route("/mk/<int:doc_id>")
def detail(doc_id):
    if doc_id not in engine.idx.docs:
        abort(404)
    q = request.args.get("q", "").strip()
    terms = engine.search(q)["terms"] if q else []
    doc = engine.doc(doc_id)
    return render_template("detail.html", doc=doc, q=q, terms=terms,
                           cpmk=split_sentences(doc.get("cpmk", "")),
                           similar=[(engine.doc(d), s) for d, s in engine.similar(doc_id)],
                           path=engine.learning_path(doc_id), engine=engine,
                           jenis=JENIS, rumpun=RUMPUN_OF.get(doc_id))


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=False)
