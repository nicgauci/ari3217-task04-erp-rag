"""Retrospective chronological replay of the unchanged retrieval baseline.

Assumed document availability: invoice/purchase on order date, shipping on shipped
date, stock report at month end. No future documents enter each monthly index.
This is not a prospectively frozen holdout or temporal validation of the type classifier.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag.baseline import build_pipeline


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    full = build_pipeline(settings, ROOT / "data")
    shipping_dates = dict(zip(full.shipping.doc_id, full.shipping.shipped_date))
    invoice_dates = dict(zip(full.invoices.doc_id, full.invoices.order_date))
    def available(row):
        if row.doc_type == "stock_report":
            month = re.search(r"Stock Report for (\d{4}-\d{2})", row.text).group(1)
            return pd.Period(month, freq="M").end_time.normalize()
        if row.doc_type == "shipping_order":
            return pd.Timestamp(shipping_dates[row.doc_id])
        if row.doc_type == "invoice":
            return pd.Timestamp(invoice_dates[row.doc_id])
        return pd.Timestamp(re.search(r"\b\d{4}-\d{2}-\d{2}\b", row.text).group(0))
    docs = full.docs.copy()
    docs["available_on"] = [available(row) for row in docs.itertuples()]
    dates = dict(zip(docs.doc_id, docs.available_on))
    questions = full.gold.copy()
    questions["available_on"] = questions.relevant.map(lambda ids: max(dates[doc_id] for doc_id in ids))
    future = questions[questions.available_on >= pd.Timestamp("2018-01-01")].copy()
    records, snapshots = [], []
    with tempfile.TemporaryDirectory(prefix="ari3217-temporal-") as temporary:
        for month, group in future.groupby(future.available_on.dt.to_period("M")):
            cutoff = month.end_time
            snapshot = docs.loc[docs.available_on <= cutoff].drop(columns="available_on")
            data = Path(temporary) / str(month)
            (data / "processed").mkdir(parents=True)
            snapshot.to_parquet(data / "processed/northwind_docs.parquet")
            pipeline = build_pipeline(settings, data)
            retriever = pipeline.retrievers["BM25 + id/month filter + type routing"]
            for question in group.itertuples():
                answer, citation = pipeline.answer(question.question, question.field, retriever)
                records.append({"month": str(month), "family": question.family,
                                "question": question.question,
                                "grounded_correct": answer == question.answer and citation in question.relevant})
            snapshots.append({"month": str(month), "indexed_documents": len(snapshot),
                              "latest_document_date": str(docs.loc[docs.available_on <= cutoff, "available_on"].max().date()),
                              "questions": len(group)})
    scores = pd.DataFrame(records).groupby("family").grounded_correct.agg(["sum", "count", "mean"])
    report = {"evaluation": "Retrospective forward-in-time monthly retrieval replay, Jan-May 2018",
              "cutoff": "2018-01-01", "question_count": len(records),
              "family_results": scores.to_dict(orient="index"), "snapshots": snapshots,
              "assumptions": "Invoice/purchase available on order date, shipping on shipped date, stock at month end; availability is inferred, not recorded publication time.",
              "limitations": "Templates and cutoff chosen retrospectively after baseline inspection; not an untouched prospective holdout. Each monthly index uses only documents available by that month end. The given classifier still uses its random split; this replay evaluates retrieval/reader chronology, not a temporal classifier split.",
              "records": records}
    (ROOT / "reports/forward-time-results.json").write_text(json.dumps(report,indent=2)+"\n")
    print(scores.to_string())
    print('Questions evaluated:',len(records))


if __name__ == "__main__":
    main()
