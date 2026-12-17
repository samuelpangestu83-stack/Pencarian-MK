"""Antarmuka web (Flask): cari mata kuliah dari RPS, tampilkan skor, CPMK yang cocok,
mata kuliah serupa, dan urutan belajar."""
import csv
import re
from datetime import datetime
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
LOG = Path(__file__).resolve().parent / "logs" / "queries.csv"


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
    return text[:n].rsplit(" ", 1)[0] + " ..."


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

    results = {}
    if q:
        for m in (["bm25", "tfidf"] if model == "both" else [model]):
            results[m] = engine.search(q, model=m, fields=fields, use_typo=use_typo)
        log_query(q, next(iter(results.values())), model)
    first = next(iter(results.values()), None)
    return render_template("index.html", q=q, model=model, fields=fields, results=results,
                           first=first, models=MODEL_LABELS, field_labels=FIELD_LABELS,
                           examples=EXAMPLES, snippet=snippet, use_typo=use_typo)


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
                           path=engine.learning_path(doc_id), engine=engine)


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=False)
