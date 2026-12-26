"""Knowledge layer (Entry 3): a small RDF graph rebuilt from the ERP documents.

Two parts are merged into one graph:

* reference knowledge, kept by hand in kg/reference.ttl: products, their aliases,
  categories and shippers. This is what a pull request changes and SHACL protects.
* facts, always regenerated from the documents: orders, customers and stock reports.
  They are never edited, so a snapshot can hold only documents available by a date.

The given retriever and reader are not changed. `knowledge_retriever` only moves the
documents that the graph points to in front of the given ranking.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
import yaml
from rdflib import RDF, XSD, Graph, Literal, Namespace

NW = Namespace("https://github.com/nicgauci/ari3217-task04-erp-rag/kg#")
BASE = "https://github.com/nicgauci/ari3217-task04-erp-rag/kg/"
GIVEN = "BM25 + id/month filter + type routing"
ID = Namespace(BASE)
INVOICE_LINE = re.compile(r"^(\d{1,2}) (.+) (\d+) ([\d.]+)$", flags=re.M)


def new_graph():
    graph = Graph()
    graph.bind("nw", NW)
    return graph


def build_facts(pipeline):
    """Orders, customers and category stock reports, from the documents in this pipeline only."""
    product_id = {}
    graph = new_graph()
    texts = dict(zip(pipeline.docs.doc_id, pipeline.docs.text))
    for i in pipeline.invoices.itertuples():
        order, customer, doc = ID[f"order/{i.order_id}"], ID[f"customer/{i.customer_id}"], ID[f"document/{i.doc_id}"]
        graph.add((order, RDF.type, NW.Order))
        graph.add((order, NW.id, Literal(int(i.order_id))))
        graph.add((order, NW.orderDate, Literal(i.order_date, datatype=XSD.date)))
        graph.add((order, NW.placedBy, customer))
        graph.add((order, NW.invoicedIn, doc))
        graph.add((doc, RDF.type, NW.Document))
        graph.add((doc, NW.id, Literal(i.doc_id)))
        graph.add((customer, RDF.type, NW.Customer))
        graph.add((customer, NW.id, Literal(i.customer_id)))
        for pid, name, *_ in INVOICE_LINE.findall(texts[i.doc_id]):
            product_id[name] = pid
            graph.add((order, NW.contains, ID[f"product/{pid}"]))
    for s in pipeline.shipping.itertuples():
        order, doc = ID[f"order/{s.order_id}"], ID[f"document/{s.doc_id}"]
        shipper_id = re.search(r"Shipper ID:\s*(\d+)", texts[s.doc_id]).group(1)
        graph.add((order, NW.shippedVia, ID[f"shipper/{shipper_id}"]))
        graph.add((order, NW.shippedDate, Literal(s.shipped_date, datatype=XSD.date)))
        graph.add((order, NW.shipCountry, Literal(s.ship_country)))
        graph.add((order, NW.shippedIn, doc))
        graph.add((doc, RDF.type, NW.Document))
        graph.add((doc, NW.id, Literal(s.doc_id)))
        graph.add((ID[f"customer/{s.customer_id}"], NW.name, Literal(s.customer_name)))
    for doc_id, rows in pipeline.stock[pipeline.stock.report == "category"].groupby("doc_id"):
        report, text = ID[f"document/{doc_id}"], texts[doc_id]
        graph.add((report, RDF.type, NW.StockReport))
        graph.add((report, RDF.type, NW.Document))
        graph.add((report, NW.id, Literal(doc_id)))
        graph.add((report, NW.month, Literal(re.search(r"Stock Report for (\d{4}-\d{2})", text).group(1))))
        category_id = re.search(r"id category : (\d+)", text).group(1)
        graph.add((report, NW.covers, ID[f"category/{category_id}"]))
        for name in rows["product"]:
            graph.add((report, NW.lists, ID[f"product/{product_id[name]}"]))
    return graph


def load_reference(kg_dir):
    return new_graph().parse(Path(kg_dir) / "reference.ttl", format="turtle")


def build_graph(pipeline, kg_dir):
    graph = build_facts(pipeline)
    for triple in load_reference(kg_dir):
        graph.add(triple)
    return graph


def graph_fingerprint(graph):
    """SHA-256 of the sorted N-Triples. There are no blank nodes, so the order is the only freedom."""
    lines = sorted(" ".join(term.n3() for term in triple) for triple in graph)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def shacl_problems(graph, kg_dir):
    """Run the shapes; return one readable line per violation (empty when the graph conforms)."""
    from pyshacl import validate
    from rdflib.namespace import SH

    _, report, _ = validate(graph, shacl_graph=str(Path(kg_dir) / "shapes.ttl"), shacl_graph_format="turtle", inplace=False, advanced=True)
    lines = set()
    for result in report.subjects(RDF.type, SH.ValidationResult):
        node, value = report.value(result, SH.focusNode), report.value(result, SH.value)
        path, message = report.value(result, SH.resultPath), report.value(result, SH.resultMessage)
        where = str(node).removeprefix(BASE)
        lines.add(f"{where} {str(path).split('#')[-1] if path else ''} value={value}: {message}")
    return sorted(lines)


def competency_questions(kg_dir):
    return yaml.safe_load((Path(kg_dir) / "competency.yaml").read_text())


def run_query(graph, query):
    """Rows as plain Python values; a single value or row is unwrapped for easy comparison."""
    return [[value.toPython() for value in row] for row in graph.query(query, initNs={"nw": NW})]


def knowledge_retriever(pipeline, graph, use=("category", "order")):
    """The given ranking, with the documents the graph identifies moved to the front.

    category: product named in the question -> its category -> that month's category report
    order:    customer named in the question + ISO date -> order -> its shipping order
    """
    given = pipeline.retrievers[GIVEN]
    position = {doc: i for i, doc in enumerate(pipeline.docs.doc_id.values)}
    reports, orders = {}, {}
    if "category" in use:
        for name, month, doc in run_query(graph, "SELECT ?n ?m ?d WHERE { ?p a nw:Product ; nw:name|nw:alias ?n ; nw:inCategory ?c . ?r nw:covers ?c ; nw:month ?m ; nw:id ?d }"):
            reports.setdefault(name, {}).setdefault(month, []).append(doc)
    if "order" in use:
        for name, day, doc in run_query(graph, "SELECT ?n ?t ?d WHERE { ?o nw:placedBy/nw:name ?n ; nw:orderDate ?t ; nw:shippedIn/nw:id ?d }"):
            orders.setdefault(name, {}).setdefault(str(day), []).append(doc)

    def mentioned(names, question):
        return max((n for n in names if re.search(rf"(?<!\w){re.escape(n)}(?!\w)", question)), key=len, default=None)

    def retrieve(question):
        ranking = given(question)
        order_id, month, doc_type = pipeline.understand(question)
        found = []
        if order_id is None and month and doc_type == "stock_report":
            found = reports.get(mentioned(reports, question), {}).get(month, [])
        elif order_id is None and doc_type == "shipping_order":
            day = re.search(r"\b\d{4}-\d{2}-\d{2}\b", question)
            found = orders.get(mentioned(orders, question), {}).get(day.group(0), []) if day else []
        if not found:
            return ranking
        first = sorted(position[d] for d in found)
        return np.concatenate([first, ranking[~np.isin(ranking, first)]])

    return retrieve


def string_rule_retriever(pipeline):
    """Control without a graph: put documents that contain the question's own strings first.

    Among the given candidates, a document wins if it holds the exact product name (stock) or
    both the customer name and the ISO date (orders). It needs the question's template to find
    those strings; the graph needs a list of known names instead.
    """
    given, texts = pipeline.retrievers[GIVEN], pipeline.docs.text.values
    types = pipeline.docs.doc_type.values

    def retrieve(question):
        ranking = given(question)
        stock = re.search(r"units of (.+?) were in stock in (\d{4}-\d{2})", question)
        order = re.search(r"placed on (\d{4}-\d{2}-\d{2}) by (.+)\?", question)
        if stock:
            wanted, kind = [stock.group(1), f"Stock Report for {stock.group(2)}"], "stock_report"
        elif order:
            wanted, kind = [f"Order Date: {order.group(1)}", f"Customer Name: {order.group(2)}"], "shipping_order"
        else:
            return ranking
        hit = np.array([types[i] == kind and all(w in texts[i] for w in wanted) for i in ranking])
        return np.concatenate([ranking[hit], ranking[~hit]])

    return retrieve


def index_mismatch(pipeline, graph):
    """Documents in only one of the graph and the search index (purchase orders and monthly reports are not modelled)."""
    category = pipeline.stock.loc[pipeline.stock.report == "category", "doc_id"]
    indexed = {*pipeline.invoices.doc_id, *pipeline.shipping.doc_id, *category} & set(pipeline.docs.doc_id)
    cited = {row[0] for row in run_query(graph, "SELECT ?i WHERE { ?d a nw:Document ; nw:id ?i }")}
    return sorted(indexed ^ cited)


def release_record(graph, kg_dir, version, data_sha256):
    kg = Path(kg_dir)
    return {"version": version, "graph_sha256": graph_fingerprint(graph), "triples": len(graph),
            "files": {name: file_sha256(kg / name) for name in ("reference.ttl", "schema.ttl", "shapes.ttl", "competency.yaml")},
            "data_sha256": data_sha256}


def main(argv=None):
    """CI step `make kg`: SHACL, then competency questions, then the release fingerprint."""
    from .baseline import build_pipeline

    parser = argparse.ArgumentParser(description="Validate the knowledge layer and its release fingerprint.")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--kg", type=Path, default=None, help="knowledge folder (default: <project>/kg)")
    parser.add_argument("--write-release", metavar="VERSION", help="record a new release after all checks pass")
    args = parser.parse_args(argv)
    root = args.project.resolve()
    kg = args.kg or root / "kg"
    settings = yaml.safe_load((root / "config/config.yaml").read_text())
    pipeline = build_pipeline(settings, root / "data")
    graph = build_graph(pipeline, kg)
    problems = shacl_problems(graph, kg)
    for line in problems:
        print(f"FAIL  SHACL {line}")
    if problems:
        print(f"KNOWLEDGE VALIDATION FAILED: {len(problems)} SHACL violations")
        return 1
    print(f"ok    SHACL: {len(graph)} triples conform")
    out_of_step = index_mismatch(pipeline, graph)
    if out_of_step:
        print(f"FAIL  graph and search index disagree on {len(out_of_step)} documents, e.g. {out_of_step[:3]}")
        return 1
    print("ok    graph and search index hold the same invoices, shipping orders and category reports")
    for cq in competency_questions(kg):
        observed = run_query(graph, cq["query"])
        if observed != cq["expected"]:
            print(f"FAIL  {cq['id']} expected {cq['expected']} observed {observed}")
            return 1
        print(f"ok    {cq['id']} {observed}")
    if args.write_release:
        record = release_record(graph, kg, args.write_release, settings["holdout"]["data_sha256"])
        (kg / "release.json").write_text(json.dumps(record, indent=1) + "\n")
    recorded = json.loads((kg / "release.json").read_text())
    rebuilt = release_record(graph, kg, recorded["version"], settings["holdout"]["data_sha256"])
    if rebuilt != recorded:
        print(f"FAIL  knowledge differs from release {recorded['version']}: graph {rebuilt['graph_sha256']} != {recorded['graph_sha256']}")
        return 1
    print(f"ok    release {recorded['version']} graph sha256 {recorded['graph_sha256']}")
    print("KNOWLEDGE VALIDATION PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
