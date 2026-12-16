"""Supplied baseline method, packaged without notebook presentation code.

Functions and algorithm statements are copied from the lecturer notebook.
Each build owns its state so separate builds cannot share notebook hidden state.
"""
import json
import re
import time
import unicodedata
from types import SimpleNamespace

import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split

from . import extract
from .checks import check_invoice_totals


def build_pipeline(settings, data_dir):
    SEED = int(settings['seed'])
    N_GOLD_ORDERS = int(settings['n_gold_orders'])
    N_GOLD_STOCK = int(settings['n_gold_stock'])
    K = int(settings['k'])
    extract.configure(data_dir, settings['kaggle_handle'])
    docs = extract.extract_all()
    check_invoice_totals(docs)
    build_started = time.perf_counter()
    rng = np.random.default_rng(SEED)

    classifier_started = time.perf_counter()

    X_train, X_test, y_train, y_test = train_test_split(docs.text, docs.doc_type, test_size=0.3, random_state=SEED, stratify=docs.doc_type)

    type_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True)

    type_clf = LinearSVC(C=1.0).fit(type_vec.fit_transform(X_train), y_train)

    pred = type_clf.predict(type_vec.transform(X_test))

    classifier_training_seconds = time.perf_counter() - classifier_started

    CATEGORIES = ["Beverages", "Condiments", "Confections", "Dairy Products", "Grains/Cereals", "Meat/Poultry", "Produce", "Seafood"]

    def parse_invoice(t):
        g = lambda pat: (re.search(pat, t) or [None, None])[1]
        return {"order_id": int(g(r"Order ID:\s*(\d{5})")), "customer_id": g(r"Customer ID:\s*(\w+)"), "order_date": g(r"Order Date:\s*(\S+)"),
                "contact": g(r"Contact Name:\s*(.+)"), "country": g(r"Country:\s*(.+)"), "total": float(g(r"TotalPrice\s+([\d.]+)"))}

    def parse_shipping(t):
        g = lambda pat: (re.search(pat, t) or [None, None])[1]
        return {"order_id": int(g(r"Order ID:\s*(\d{5})")), "customer_id": g(r"Customer ID:\s*(\w+)"), "customer_name": g(r"Customer Name:\s*(.+)"),
                "employee": g(r"Employee Name:\s*(.+)"), "shipper": g(r"Shipper Name:\s*(.+)"), "ship_country": g(r"Ship Country:\s*(.+)"),
                "order_date": g(r"Order Date:\s*(\S+)"), "shipped_date": g(r"Shipped Date:\s*(\S+)"), "total": float(g(r"Total Price:\s*([\d.]+)"))}

    def parse_stock(t, path):
        month = re.search(r"Stock Report for (\d{4}-\d{2})", t).group(1)
        kind = "monthly" if "/monthly/" in path else "category"
        rows = []
        for line in t.splitlines():
            m = re.match(r"^(.+?)\s+(\d+)\s+(\d+)\s+([\d.]+)$", line)
            if not m or line.startswith(("Product", "Category")):
                continue
            name = m.group(1).strip()
            if kind == "monthly":
                for c in CATEGORIES:
                    if name.startswith(c + " "):
                        name = name[len(c) + 1:]; break
            rows.append({"month": month, "report": kind, "product": name, "units_sold": int(m.group(2)),
                         "units_in_stock": int(m.group(3)), "unit_price": float(m.group(4))})
        return rows

    t0 = time.time()

    invoices = pd.DataFrame([{"doc_id": r.doc_id, **parse_invoice(r.text)} for r in docs[docs.doc_type == "invoice"].itertuples()])

    shipping = pd.DataFrame([{"doc_id": r.doc_id, **parse_shipping(r.text)} for r in docs[docs.doc_type == "shipping_order"].itertuples()])

    stock = pd.DataFrame([{"doc_id": r.doc_id, **row} for r in docs[docs.doc_type == "stock_report"].itertuples() for row in parse_stock(r.text, r.path)])

    docs["order_id"] = docs.text.str.extract(r"Order ID:?\s*(\d{5})")[0].fillna(docs.text.str.extract(r"^(\d{5})\s+\d{4}-\d{2}-\d{2}", flags=re.M)[0]).astype(float)

    both = invoices.merge(shipping, on="order_id", suffixes=("_inv", "_ship"))

    assert np.isclose(both.total_inv, both.total_ship).all(), "invoice and shipping-order totals disagree"

    m = stock[stock.report == "monthly"].merge(stock[stock.report == "category"], on=["month", "product"], suffixes=("_m", "_c"))

    assert (m.units_in_stock_m == m.units_in_stock_c).all(), "monthly and category stock reports disagree"

    truncated = sorted(set(stock.loc[stock.report == "monthly", "product"]) - set(stock.loc[stock.report == "category", "product"]))

    gold = []

    order_ids = rng.choice(shipping.order_id.values, N_GOLD_ORDERS, replace=False)

    for oid in order_ids:
        i = invoices[invoices.order_id == oid].iloc[0]; s = shipping[shipping.order_id == oid].iloc[0]
        gold += [
            {"family": "id lookup", "question": f"What was the total price of order {oid}?", "relevant": {i.doc_id, s.doc_id}, "answer": f"{i.total:g}", "field": "total"},
            {"family": "id lookup", "question": f"Who is the contact name on the invoice for order {oid}?", "relevant": {i.doc_id}, "answer": i.contact, "field": "contact"},
            {"family": "id lookup", "question": f"Which shipper delivered order {oid}?", "relevant": {s.doc_id}, "answer": s.shipper, "field": "shipper"},
            {"family": "paraphrase", "question": f"Which shipping company delivered the order placed on {s.order_date} by {s.customer_name}?", "relevant": {s.doc_id}, "answer": s.shipper, "field": "shipper"},
        ]

    for r in stock[stock.report == "category"].sample(N_GOLD_STOCK, random_state=SEED).itertuples():
        rel = set(stock[(stock.month == r.month) & (stock["product"] == r.product)].doc_id)
        gold.append({"family": "stock lookup", "question": f"How many units of {r.product} were in stock in {r.month}?", "relevant": rel,
                     "answer": str(r.units_in_stock), "field": "units_in_stock"})

    gold = pd.DataFrame(gold)

    index_started = time.perf_counter()

    STOP = set("what was the of on in for by is a an which who when how many were to and did".split())

    tok_raw = lambda s: re.findall(r"[\w\.-]+", s.lower())

    tok = lambda s: [w for w in tok_raw(s) if w not in STOP]

    corpus = docs.text.tolist()

    doc_ids = docs.doc_id.values

    doc_types = docs.doc_type.values

    doc_orders = docs.order_id.values

    bm25_raw = BM25Okapi([tok_raw(t) for t in corpus])

    bm25 = BM25Okapi([tok(t) for t in corpus])

    tfidf = TfidfVectorizer(token_pattern=r"[\w\.-]+", sublinear_tf=True, stop_words=list(STOP)).fit(corpus)

    M = tfidf.transform(corpus)

    def rrf(*rankings, k=60):
        s = {}
        for ranking in rankings:
            for rank, i in enumerate(ranking[:50], start=1):
                s[i] = s.get(i, 0) + 1 / (k + rank)
        return np.array(sorted(s, key=s.get, reverse=True))

    RETRIEVERS = {
        "BM25, raw tokens":        lambda q: np.argsort(-bm25_raw.get_scores(tok_raw(q))),
        "BM25, stop-words removed": lambda q: np.argsort(-bm25.get_scores(tok(q))),
        "TF-IDF cosine":           lambda q: np.argsort(-(M @ tfidf.transform([q]).T).toarray().ravel()),
        "hybrid (RRF of BM25 + TF-IDF)": lambda q: rrf(np.argsort(-bm25.get_scores(tok(q))), np.argsort(-(M @ tfidf.transform([q]).T).toarray().ravel())),
    }

    def score(retriever, questions=gold, k=K):
        rows = []
        for g in questions.itertuples():
            top = [doc_ids[i] for i in retriever(g.question)[:k]]
            hits = [d in g.relevant for d in top]
            rows.append({"family": g.family, "recall@1": hits[0], f"recall@{k}": any(hits),
                         "MRR": next((1 / (r + 1) for r, h in enumerate(hits) if h), 0.0)})
        return pd.DataFrame(rows).groupby("family").mean()

    def understand(q):
        '''Return (order_id or None, month or None, implied doc_type or None).'''
        oid = re.search(r"\b(1\d{4})\b", q); month = re.search(r"\b(20\d{2}-\d{2})(?!-\d)", q)   # a month, not a full date
        ql = q.lower()
        if any(w in ql for w in ("invoice", "contact", "address", "billed", "total")): dtype = "invoice"   # the invoice is authoritative for totals: a business rule
        elif any(w in ql for w in ("ship", "deliver", "carrier", "employee")): dtype = "shipping_order"
        elif any(w in ql for w in ("stock", "units", "sold")): dtype = "stock_report"
        elif "purchase" in ql: dtype = "purchase_order"
        else: dtype = None
        return (int(oid.group(1)) if oid else None, month.group(1) if month else None, dtype)

    def retrieve_with_understanding(q, use_type=True):
        scores = bm25.get_scores(tok(q)).astype(float)
        oid, month, dtype = understand(q)
        if oid is not None:
            scores = np.where(doc_orders == oid, scores + 1000, scores)          # hard filter, expressed as a boost
        if month is not None:
            scores = np.where(np.char.find(np.array(corpus, dtype=str), f"Stock Report for {month}") >= 0, scores + 1000, scores)
        if use_type and dtype is not None:
            scores = np.where(doc_types == dtype, scores + 500, scores)
        return np.argsort(-scores)

    RETRIEVERS["BM25 + id/month filter"] = lambda q: retrieve_with_understanding(q, use_type=False)

    RETRIEVERS["BM25 + id/month filter + type routing"] = lambda q: retrieve_with_understanding(q, use_type=True)

    index_build_seconds = time.perf_counter() - index_started

    FIELD_PATTERNS = {"total": r"(?:TotalPrice|Total Price:)\s*([\d.]+)", "contact": r"Contact Name:\s*(.+)", "shipper": r"Shipper Name:\s*(.+)"}

    def read(question, field, doc_text):
        if field == "units_in_stock":
            prod = re.search(r"units of (.+?) were in stock", question).group(1)
            for line in doc_text.splitlines():
                m = re.match(r"^(.+?)\s+(\d+)\s+(\d+)\s+([\d.]+)$", line)
                if m and m.group(1).strip().endswith(prod):
                    return m.group(3)
            return None
        m = re.search(FIELD_PATTERNS[field], doc_text)
        return (f"{float(m.group(1)):g}" if field == "total" else m.group(1).strip()) if m else None

    def answer(question, field, retriever, k=1):
        '''Retrieve, read the top document, return (answer, citation). A None answer is a refusal — the honest outcome when the field is absent.'''
        top = retriever(question)[:k]
        for i in top:
            a = read(question, field, corpus[i])
            if a is not None:
                return a, doc_ids[i]
        return None, doc_ids[top[0]]

    def exact_match(retriever_name):
        fn = RETRIEVERS[retriever_name]
        rows = []
        for g in gold.itertuples():
            a, cite = answer(g.question, g.field, fn, k=1)
            rows.append({"family": g.family, "exact match": (a == g.answer), "refused": a is None, "cited a relevant doc": cite in g.relevant})
        return pd.DataFrame(rows).groupby("family").mean()

    def grounded(retriever, questions=gold):
        '''Exact match, and exact match that also cites a relevant document, per question family.'''
        rows = []
        for g in questions.itertuples():
            a, cite = answer(g.question, g.field, retriever, k=1)
            rows.append({"family": g.family, "exact match": a == g.answer, "grounded exact match": (a == g.answer) and (cite in g.relevant)})
        return pd.DataFrame(rows).groupby("family").mean()

    def reword_date(q):
        '''2017-06-12 -> 12 June 2017: the same question, written as a person would.'''
        d = re.search(r"(\d{4})-(\d{2})-(\d{2})", q)
        dt = pd.Timestamp(d.group(0))
        return q.replace(d.group(0), f"{dt.day} {dt.strftime('%B %Y')}")

    def plain_name(q):
        '''Lower-case the customer name and drop its accents.'''
        return re.sub(r"by (.+)\?$", lambda m: "by " + unicodedata.normalize("NFKD", m.group(1)).encode("ascii", "ignore").decode().lower() + "?", q)

    def golden_fingerprint(questions=gold):
        '''SHA-256 of the golden set (question, answer, sorted relevant ids): the frozen artefact the CI gate checks.'''
        import hashlib
        recs = [[g.question, g.answer, sorted(g.relevant)] for g in questions.itertuples()]
        return hashlib.sha256(json.dumps(recs, ensure_ascii=False).encode()).hexdigest()

    return SimpleNamespace(
        docs=docs, invoices=invoices, shipping=shipping, stock=stock, gold=gold,
        retrievers=RETRIEVERS, score=score, grounded=grounded,
        answer=answer, understand=understand, reword_date=reword_date,
        golden_fingerprint=golden_fingerprint,
        classifier_training_seconds=classifier_training_seconds,
        index_build_seconds=index_build_seconds,
        build_seconds=time.perf_counter() - build_started,
     )
