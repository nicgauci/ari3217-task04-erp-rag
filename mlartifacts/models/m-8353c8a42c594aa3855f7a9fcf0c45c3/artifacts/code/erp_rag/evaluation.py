"""Time-aware evaluation of the unchanged baseline (Entry 2: honest holdout and gate).

The baseline method in baseline.py is not changed. This module only decides
which documents the index may contain and which questions it is scored on:

* question_universe() applies the notebook's own golden-set templates to every
  order and every category stock row, so the holdout is large enough to put a
  confidence interval on each family.
* Each question gets an availability date: the latest date of its relevant
  documents (invoice/purchase order on the order date, shipping order on the
  shipped date, stock report at month end). This is inferred from the
  documents' printed dates, not a recorded publication time.
* forward evaluation scores each month's questions against an index built only
  from documents available by the end of that month (no future documents).
* random evaluation scores a random sample against an index of all documents,
  which is what a time-blind split does.
"""
import hashlib
import json
import re
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from .baseline import build_pipeline

FAMILIES = ["id lookup", "paraphrase", "stock lookup"]


def availability(pipeline):
    """Return {doc_id: Timestamp} using the dates printed on each document."""
    shipped = dict(zip(pipeline.shipping.doc_id, pd.to_datetime(pipeline.shipping.shipped_date)))
    ordered = dict(zip(pipeline.invoices.doc_id, pd.to_datetime(pipeline.invoices.order_date)))
    dates = {}
    for row in pipeline.docs.itertuples():
        if row.doc_type == "stock_report":
            month = re.search(r"Stock Report for (\d{4}-\d{2})", row.text).group(1)
            dates[row.doc_id] = pd.Period(month, freq="M").end_time.normalize()
        elif row.doc_type == "shipping_order":
            dates[row.doc_id] = shipped[row.doc_id]
        elif row.doc_type == "invoice":
            dates[row.doc_id] = ordered[row.doc_id]
        else:
            dates[row.doc_id] = pd.Timestamp(re.search(r"\b\d{4}-\d{2}-\d{2}\b", row.text).group(0))
    return dates


def question_universe(pipeline):
    """The notebook's four order templates and stock template, applied to every record.

    Paraphrase questions list every shipping order that supports the answer
    (same customer, same order date, same shipper), the Trap 3 fix. A paraphrase
    whose same-day orders used different shippers has no single right answer
    and is dropped; the number dropped is returned.
    """
    inv, ship, stock = pipeline.invoices, pipeline.shipping, pipeline.stock
    dates = availability(pipeline)
    rows, ambiguous = [], 0
    by_day = ship.groupby(["customer_name", "order_date"])
    for s in ship.sort_values("order_id").itertuples():
        i = inv[inv.order_id == s.order_id].iloc[0]
        rows += [
            {"family": "id lookup", "question": f"What was the total price of order {s.order_id}?", "relevant": [i.doc_id, s.doc_id], "answer": f"{i.total:g}", "field": "total"},
            {"family": "id lookup", "question": f"Who is the contact name on the invoice for order {s.order_id}?", "relevant": [i.doc_id], "answer": i.contact, "field": "contact"},
            {"family": "id lookup", "question": f"Which shipper delivered order {s.order_id}?", "relevant": [s.doc_id], "answer": s.shipper, "field": "shipper"},
        ]
        same_day = by_day.get_group((s.customer_name, s.order_date))
        if same_day.shipper.nunique() > 1:
            ambiguous += 1
            continue
        rows.append({"family": "paraphrase", "question": f"Which shipping company delivered the order placed on {s.order_date} by {s.customer_name}?",
                     "relevant": sorted(same_day.doc_id), "answer": s.shipper, "field": "shipper"})
    for r in stock[stock.report == "category"].sort_values(["month", "product"]).itertuples():
        relevant = sorted(stock[(stock.month == r.month) & (stock["product"] == r.product)].doc_id)
        rows.append({"family": "stock lookup", "question": f"How many units of {r.product} were in stock in {r.month}?",
                     "relevant": relevant, "answer": str(r.units_in_stock), "field": "units_in_stock"})
    questions = pd.DataFrame(rows).drop_duplicates("question").reset_index(drop=True)
    questions["available_on"] = questions.relevant.map(lambda ids: max(dates[d] for d in ids))
    questions["month"] = questions.available_on.dt.to_period("M").astype(str)
    return questions, ambiguous


def fingerprint(questions):
    """SHA-256 of (question, answer, sorted relevant ids), the notebook's golden-set recipe."""
    records = [[q.question, q.answer, sorted(q.relevant)] for q in questions.itertuples()]
    return hashlib.sha256(json.dumps(records, ensure_ascii=False).encode()).hexdigest()


def data_fingerprint(docs):
    """SHA-256 of every extracted document (id, type, text), independent of row order."""
    digest = hashlib.sha256()
    for row in docs.sort_values("doc_id").itertuples():
        digest.update(json.dumps([row.doc_id, row.doc_type, row.text], ensure_ascii=False).encode())
    return digest.hexdigest()


def save_questions(questions, path):
    out = questions.copy()
    out["available_on"] = out.available_on.dt.strftime("%Y-%m-%d")
    Path(path).write_text(json.dumps(out.to_dict(orient="records"), indent=1, ensure_ascii=False) + "\n")


def load_questions(path):
    questions = pd.DataFrame(json.loads(Path(path).read_text()))
    questions["available_on"] = pd.to_datetime(questions.available_on)
    return questions


def score_questions(pipeline, questions, retriever_name, k=5):
    """One record per question: retrieval hits and the reader's answer."""
    retriever = pipeline.retrievers[retriever_name]
    ids = pipeline.docs.doc_id.values
    records = []
    for q in questions.itertuples():
        relevant = set(q.relevant)
        ranking = retriever(q.question)
        top = [ids[i] for i in ranking[:k]]
        hits = [d in relevant for d in top]
        answer, citation = pipeline.answer(q.question, q.field, retriever, k=1)
        records.append({"family": q.family, "month": q.month, "question": q.question,
                        "recall@1": float(hits[0]), f"recall@{k}": float(any(hits)),
                        "MRR": next((1 / (r + 1) for r, h in enumerate(hits) if h), 0.0),
                        "exact match": float(answer == q.answer),
                        "grounded exact match": float(answer == q.answer and citation in relevant),
                        "refused": float(answer is None), "answer": answer, "citation": citation})
    return pd.DataFrame(records)


def _snapshot_pipeline(settings, docs, workdir, name):
    data = Path(workdir) / name
    (data / "processed").mkdir(parents=True)
    docs.to_parquet(data / "processed/northwind_docs.parquet")
    # The baseline also draws its own 200-question golden set while building; an
    # early snapshot may hold fewer than 40 shipped orders, so cap the draw. That
    # internal golden set is not used for forward scoring.
    shipped = int((docs.doc_type == "shipping_order").sum())
    capped = {**settings, "n_gold_orders": min(int(settings["n_gold_orders"]), shipped),
              "n_gold_stock": min(int(settings["n_gold_stock"]), 20)}
    return build_pipeline(capped, data)


def forward_scores(settings, full, questions, retriever_name, months=None):
    """Score each month's questions on an index of documents available by that month's end."""
    dates = availability(full)
    docs = full.docs.copy()
    docs["available_on"] = docs.doc_id.map(dates)
    parts, sizes = [], {}
    with tempfile.TemporaryDirectory(prefix="ari3217-forward-") as workdir:
        for month, group in questions.groupby("month"):
            if months is not None and month not in months:
                continue
            end = pd.Period(month, freq="M").end_time
            snapshot = docs.loc[docs.available_on <= end].drop(columns="available_on")
            pipeline = _snapshot_pipeline(settings, snapshot, workdir, month)
            parts.append(score_questions(pipeline, group, retriever_name))
            sizes[month] = int(len(snapshot))
    return pd.concat(parts, ignore_index=True), sizes


def bootstrap(values, n=2000, seed=3217, level=0.95):
    """Percentile bootstrap interval for the mean of 0/1 (or bounded) values."""
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(values, size=(n, len(values)), replace=True).mean(axis=1)
    lo, hi = np.quantile(means, [(1 - level) / 2, 1 - (1 - level) / 2])
    return float(values.mean()), float(lo), float(hi)


def family_summary(records, metrics=("recall@1", "recall@5", "MRR", "exact match", "grounded exact match")):
    out = {}
    for family, group in records.groupby("family"):
        out[family] = {"n": int(len(group))}
        for metric in metrics:
            mean, lo, hi = bootstrap(group[metric])
            out[family][metric] = {"mean": mean, "ci95": [lo, hi]}
    return out


def psi(reference, current, eps=1e-4):
    """Population stability index between two categorical samples."""
    categories = sorted(set(reference) | set(current))
    ref = pd.Series(reference).value_counts(normalize=True).reindex(categories, fill_value=0) + eps
    cur = pd.Series(current).value_counts(normalize=True).reindex(categories, fill_value=0) + eps
    ref, cur = ref / ref.sum(), cur / cur.sum()
    return float(((cur - ref) * np.log(cur / ref)).sum())


def classifier_accuracy(docs, train_mask, seed=3217):
    """The notebook's document-type classifier, unchanged, on a caller-chosen split.

    Same features and learner as baseline.py (char 3-5 grams, min_df=3,
    sublinear tf, LinearSVC C=1); only which documents train and test differs.
    """
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.svm import LinearSVC

    train, test = docs[train_mask], docs[~train_mask]
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True)
    clf = LinearSVC(C=1.0).fit(vec.fit_transform(train.text), train.doc_type)
    pred = clf.predict(vec.transform(test.text))
    return float((pred == test.doc_type.values).mean()), int(len(train)), int(len(test))


def reword_paraphrases(pipeline, questions):
    """Trap 4: the same paraphrase questions with the ISO date written out."""
    out = questions[questions.family == "paraphrase"].copy()
    out["question"] = out.question.map(pipeline.reword_date)
    out["family"] = "paraphrase, date in words"
    return out
