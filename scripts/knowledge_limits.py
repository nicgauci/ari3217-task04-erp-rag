"""Entry 3, two follow-up measurements on the frozen stock questions (January to May 2018).

1. Wording: the same questions phrased differently, retrieval only (recall@1), because the given
   reader only understands the template. Relevance judgements are unchanged. Short names are the
   kg-v1.1 aliases and are measured on the products that have one.
2. A wrong fact that SHACL accepts: Chai moved from Beverages to Condiments.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mlflow
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import evaluation as ev
from erp_rag import knowledge as kn
from erp_rag.baseline import build_pipeline


def score_month(month):
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    full = build_pipeline(settings, ROOT / "data")
    holdout = ev.load_questions(ROOT / settings["holdout"]["path"])
    stock = holdout[(holdout.family == "stock lookup") & (holdout.month == month)]
    snapshot = full.docs[full.docs.doc_id.map(ev.availability(full)) <= pd.Period(month, freq="M").end_time]
    with tempfile.TemporaryDirectory(prefix="ari3217-limits-") as workdir:
        pipeline = ev._snapshot_pipeline(settings, snapshot, workdir, month)
    graph = kn.build_graph(pipeline, ROOT / "kg")
    short = {n: a for n, a in kn.run_query(graph, "SELECT ?n ?a WHERE { ?p nw:name ?n ; nw:alias ?a }") if not a.endswith("..")}
    retrievers = {"given": pipeline.retrievers[kn.GIVEN], "string-rule": kn.string_rule_retriever(pipeline), "kg-full": kn.knowledge_retriever(pipeline, graph)}
    ids, rows = pipeline.docs.doc_id.values, []
    for q in stock.itertuples():
        product, asked = re.search(r"units of (.+?) were in stock in (\S+)\?", q.question).groups()
        wordings = {"reworded": f"In {asked}, how much {product} did we have in stock?"}
        if product in short:
            wordings["short name"] = f"In {asked}, how much {short[product]} did we have in stock?"
        for wording, text in wordings.items():
            for name, retrieve in retrievers.items():
                rows.append({"wording": wording, "retriever": name, "hit": float(ids[retrieve(text)[0]] in q.relevant)})
    wrong = kn.build_graph(pipeline, ROOT / "kg")
    wrong.set((kn.ID["product/1"], kn.NW.inCategory, kn.ID["category/2"]))
    pipeline.retrievers["wrong"] = kn.knowledge_retriever(pipeline, wrong)
    chai = stock[stock.question.str.contains("units of Chai were")]
    scored = ev.score_questions(pipeline, chai, "wrong") if len(chai) else pd.DataFrame()
    return rows, len(kn.shacl_problems(wrong, ROOT / "kg")), scored


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    release = json.loads((ROOT / "kg/release.json").read_text())
    months = sorted(ev.load_questions(ROOT / settings["holdout"]["path"]).month.unique())
    with ProcessPoolExecutor(max_workers=min(len(months), max(1, (os.cpu_count() or 2) // 2))) as pool:
        parts = list(pool.map(score_month, months))
    table = pd.DataFrame([row for rows, _, _ in parts for row in rows])
    wrong = pd.concat([scored for _, _, scored in parts], ignore_index=True)
    out = {"kg_release": release["version"], "git_commit": subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip(), "recall@1": {}}
    mlflow.set_tracking_uri(f"sqlite:///{Path(os.environ.get('ENTRY3_TRACKING_DIR', ROOT)) / 'mlflow.db'}")
    mlflow.set_experiment("entry3-knowledge-layer")
    with mlflow.start_run(run_name=f"limits-{release['version']}") as run:
        out["run_id"] = run.info.run_id
        mlflow.set_tags({"git_commit": out["git_commit"], "kg_release": release["version"], "kg_graph_sha256": release["graph_sha256"], "holdout_sha256": settings["holdout"]["sha256"]})
        for (wording, name), hits in table.groupby(["wording", "retriever"]).hit:
            mean, lo, hi = ev.bootstrap(hits)
            out["recall@1"].setdefault(wording, {"n": len(hits)})[name] = [mean, lo, hi]
            mlflow.log_metric(f"{wording.replace(' ', '_')}.{name}.recall1", mean)
        out["wrong_category"] = {"shacl_violations": sum(n for _, n, _ in parts), "chai_questions": len(wrong),
                                 "chai_correct": int(wrong["grounded exact match"].sum()), "chai_refused": int(wrong.refused.sum())}
        mlflow.log_metrics({f"wrong_category.{k}": v for k, v in out["wrong_category"].items()})
    (ROOT / "reports/entry3-limits.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
