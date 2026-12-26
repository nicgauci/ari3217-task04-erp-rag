"""Entry 3: competency questions, validation and time safety of the knowledge layer."""
import json
import re
from pathlib import Path

import pandas as pd
import pytest
import yaml
from rdflib import Literal

from erp_rag import evaluation as ev
from erp_rag import knowledge as kn
from erp_rag.baseline import build_pipeline

ROOT = Path(__file__).resolve().parents[1]
KG = ROOT / "kg"


@pytest.fixture(scope="module")
def pipeline():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    return build_pipeline(settings, ROOT / "data")


@pytest.fixture(scope="module")
def graph(pipeline):
    return kn.build_graph(pipeline, KG)


def from_text(docs):
    """The three expected answers, counted in the raw document text without the graph."""
    ship = docs[docs.doc_type == "shipping_order"].text
    cq1 = sum("Shipper Name: Federal Shipping" in t and "Ship Country: Germany" in t and "Shipped Date: 2017" in t for t in ship)
    reports = docs[docs.doc_type == "stock_report"]
    holds = reports[reports.text.str.contains("Stock Report for 2018-") & reports.text.str.contains("Louisiana Fiery Hot Pepper Sauce")]
    cq2 = [["Louisiana Fiery Hot Pepper Sauce", d] for d in sorted(holds.doc_id)]
    lines = "\n".join(reports[reports.text.str.contains("Category : Seafood")].text)
    seafood = set(re.findall(r"^(.+?) \d+ \d+ [\d.]+$", lines, flags=re.M))
    shipped = {int(re.search(r"Order ID: (\d+)", t).group(1)) for t in ship}
    cq3 = []
    for t in docs[docs.doc_type == "invoice"].text:
        order = int(re.search(r"Order ID: (\d+)", t).group(1))
        names = {m[1] for m in re.findall(r"^(\d+) (.+) \d+ [\d.]+$", t, flags=re.M)}
        if order not in shipped and names & seafood:
            cq3.append([order, re.search(r"Customer ID: (\w+)", t).group(1)])
    return {"CQ1": [[cq1]], "CQ2": cq2, "CQ3": sorted(cq3)}


@pytest.mark.parametrize("cq", kn.competency_questions(KG), ids=lambda c: c["id"])
def test_competency_question(cq, graph, pipeline):
    assert cq["expected"] == from_text(pipeline.docs)[cq["id"]]
    assert kn.run_query(graph, cq["query"]) == cq["expected"]


def test_graph_conforms_and_matches_release(graph):
    assert kn.shacl_problems(graph, KG) == []
    assert kn.graph_fingerprint(graph) == json.loads((KG / "release.json").read_text())["graph_sha256"]


def test_shapes_reject_an_alias_shared_by_two_products(pipeline):
    bad = kn.build_graph(pipeline, KG)
    for product in ("product/11", "product/12"):   # Queso Cabrales, Queso Manchego La Pastora
        bad.add((kn.ID[product], kn.NW.alias, Literal("Queso")))
    assert any("names more than one product" in p for p in kn.shacl_problems(bad, KG))


def test_shapes_do_not_catch_a_plausible_wrong_category(pipeline):
    """Known gap: Chai (Beverages) moved to Condiments is well formed, so SHACL accepts it."""
    wrong = kn.build_graph(pipeline, KG)
    wrong.set((kn.ID["product/1"], kn.NW.inCategory, kn.ID["category/2"]))
    assert kn.shacl_problems(wrong, KG) == []


def test_covering_a_category_is_not_listing_a_product(graph):
    """The mistake CQ2 caught: the 2018-03 condiments report exists but has no row for this product."""
    ask = "SELECT ?i WHERE {{ ?r nw:covers/^nw:inCategory ?p ; nw:month '2018-03' ; nw:id ?i . ?p nw:id 65 . {} }}"
    assert kn.run_query(graph, ask.format("")) == [["StockReport_2018-03_2"]]
    assert kn.run_query(graph, ask.format("?r nw:lists ?p .")) == []


def test_snapshot_graph_holds_no_future_documents(pipeline):
    dates = ev.availability(pipeline)
    end = pd.Timestamp("2018-01-31")
    known = {d for d, day in dates.items() if day <= end}
    subset = type(pipeline)(**{**vars(pipeline), "docs": pipeline.docs[pipeline.docs.doc_id.isin(known)],
                               **{t: getattr(pipeline, t)[getattr(pipeline, t).doc_id.isin(known)] for t in ("invoices", "shipping", "stock")}})
    cited = {row[0] for row in kn.run_query(kn.build_graph(subset, KG), "SELECT ?i WHERE { ?d a nw:Document ; nw:id ?i }")}
    assert cited and cited <= known
