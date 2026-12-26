"""Entry 3: write the first kg/reference.ttl from documents dated before the holdout.

Products and categories come from invoices and category stock reports. A name cut off in the
monthly report ("Queso Manchego La..") becomes an alias only if exactly one full name starts
with it AND price, units sold and stock agree with that product in every shared month.
"""
import re
import sys
from pathlib import Path

import yaml
from rdflib import RDF, Literal

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag.baseline import build_pipeline
from erp_rag.evaluation import availability
from erp_rag.knowledge import ID, INVOICE_LINE, NW, new_graph


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    full = build_pipeline(settings, ROOT / "data")
    start, dates = settings["holdout"]["start"], availability(full)
    known = {d for d, day in dates.items() if str(day.date()) < start}
    docs, stock = full.docs[full.docs.doc_id.isin(known)], full.stock[full.stock.doc_id.isin(known)]
    graph, product_id = new_graph(), {}
    for text in docs[docs.doc_type == "invoice"].text:
        product_id.update({name: int(pid) for pid, name, *_ in INVOICE_LINE.findall(text)})
    for text in docs[docs.doc_type == "shipping_order"].text:
        sid, name = re.search(r"Shipper ID:\s*(\d+)\s*Shipper Name:\s*(.+)", text).groups()
        graph.add((ID[f"shipper/{sid}"], RDF.type, NW.Shipper))
        graph.add((ID[f"shipper/{sid}"], NW.name, Literal(name.strip())))
    category = stock[stock.report == "category"]
    texts = dict(zip(docs.doc_id, docs.text))
    for doc_id, rows in category.groupby("doc_id"):
        cname, cid = re.search(r"Category : (.+)\s+id category : (\d+)", texts[doc_id]).groups()
        node = ID[f"category/{cid}"]
        graph.add((node, RDF.type, NW.Category))
        graph.add((node, NW.name, Literal(cname.strip())))
        for name in rows["product"]:
            product = ID[f"product/{product_id[name]}"]
            graph.add((product, RDF.type, NW.Product))
            graph.add((product, NW.id, Literal(product_id[name])))
            graph.add((product, NW.name, Literal(name)))
            graph.add((product, NW.inCategory, node))
    monthly, columns = stock[stock.report == "monthly"], ["month", "units_sold", "units_in_stock", "unit_price"]
    for cut in sorted(n for n in monthly["product"].unique() if n not in product_id):
        matches = [n for n in product_id if n.startswith(cut.removesuffix(".."))]
        assert len(matches) == 1, (cut, matches)
        a = monthly[monthly["product"] == cut][columns].sort_values("month").reset_index(drop=True)
        b = category[category["product"] == matches[0]][columns].sort_values("month").reset_index(drop=True)
        assert a.equals(b), f"{cut} and {matches[0]} disagree"
        graph.add((ID[f"product/{product_id[matches[0]]}"], NW.alias, Literal(cut)))
    counts = {c: len(set(graph.subjects(RDF.type, NW[c]))) for c in ("Product", "Category", "Shipper")}
    graph.serialize(ROOT / "kg/reference.ttl", format="turtle")
    print(counts, "aliases", len(list(graph.triples((None, NW.alias, None)))), "from documents before", start)


if __name__ == "__main__":
    main()
