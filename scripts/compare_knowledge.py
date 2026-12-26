"""Entry 3: what does the knowledge layer add on the frozen 2018 holdout?

Every variant answers the same 1,343 questions with the same relevance judgements, the same
reader and the same budget (the reader opens one document), on the same monthly snapshots.
The graph is rebuilt for each month from documents available by that month's end; the
reference part was built only from documents dated before the holdout starts.

  given             the notebook's pipeline, unchanged
  kg-category-only  + product -> category -> that month's category report
  kg-order-only     + customer and date -> order -> shipping order
  kg-full           both links
  string-rule       control without a graph: documents holding the question's strings go first
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import evaluation as ev
from erp_rag import knowledge as kn
from erp_rag.baseline import build_pipeline

EXPERIMENT = "entry3-knowledge-layer"
SLUG = {"id lookup": "id", "paraphrase": "para", "stock lookup": "stock", "paraphrase, date in words": "para_words"}
VARIANTS = {"given": None, "kg-category-only": ("category",), "kg-order-only": ("order",), "kg-full": ("category", "order"), "string-rule": "strings"}


def score_month(month):
    """Build one month's snapshot once and score every variant on it (months run in parallel)."""
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    full = build_pipeline(settings, ROOT / "data")
    holdout = ev.load_questions(ROOT / settings["holdout"]["path"])
    questions = pd.concat([holdout, ev.reword_paraphrases(full, holdout)], ignore_index=True)
    dates = full.docs.doc_id.map(ev.availability(full))
    snapshot = full.docs[dates <= pd.Period(month, freq="M").end_time]
    parts = {}
    with tempfile.TemporaryDirectory(prefix="ari3217-kg-") as workdir:
        pipeline = ev._snapshot_pipeline(settings, snapshot, workdir, month)
        graph = kn.build_graph(pipeline, ROOT / "kg")
        for name, use in VARIANTS.items():
            if use is None:
                pipeline.retrievers[name] = pipeline.retrievers[kn.GIVEN]
            elif use == "strings":
                pipeline.retrievers[name] = kn.string_rule_retriever(pipeline)
            else:
                pipeline.retrievers[name] = kn.knowledge_retriever(pipeline, graph, use)
            parts[name] = ev.score_questions(pipeline, questions[questions.month == month], name)
    return parts, len(graph)


def paired_difference(a, b, n=2000, seed=3217):
    """Bootstrap interval of the mean per-question difference b - a (same questions, same order)."""
    diff = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    means = np.random.default_rng(seed).choice(diff, size=(n, len(diff)), replace=True).mean(axis=1)
    return [float(diff.mean()), *map(float, np.quantile(means, [0.025, 0.975]))]


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    release = json.loads((ROOT / "kg/release.json").read_text())
    full = build_pipeline(settings, ROOT / "data")
    holdout = ev.load_questions(ROOT / settings["holdout"]["path"])
    assert ev.fingerprint(holdout) == settings["holdout"]["sha256"]
    assert kn.graph_fingerprint(kn.build_graph(full, ROOT / "kg")) == release["graph_sha256"]
    questions = pd.concat([holdout, ev.reword_paraphrases(full, holdout)], ignore_index=True)
    months = sorted(questions.month.unique())
    with ProcessPoolExecutor(max_workers=min(len(months), max(1, (os.cpu_count() or 2) // 2))) as pool:
        scored = list(pool.map(score_month, months))
    sizes = [size for _, size in scored]
    git = lambda *a: subprocess.check_output(["git", "-C", str(ROOT), *a], text=True).strip()  # noqa: E731
    commit, dirty = git("rev-parse", "HEAD"), bool(git("status", "--porcelain", "--", "src", "scripts", "config", "holdout", "kg"))
    store = Path(os.environ.get("ENTRY3_TRACKING_DIR", ROOT))
    mlflow.set_tracking_uri(f"sqlite:///{store / 'mlflow.db'}")
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT, artifact_location=(store / "mlartifacts").as_uri())
    mlflow.set_experiment(EXPERIMENT)
    out, base = {"git_commit": commit, "git_dirty": dirty, "kg_release": release["version"], "kg_graph_sha256": release["graph_sha256"],
                 "holdout_sha256": settings["holdout"]["sha256"], "documents_read_per_question": 1, "snapshot_triples": dict(zip(months, sizes)), "runs": {}}, None
    for name, use in VARIANTS.items():
        records = pd.concat([parts[name] for parts, _ in scored], ignore_index=True)
        base = records if base is None else base
        assert (records.question == base.question).all()
        summary = ev.family_summary(records, metrics=("recall@1", "recall@5", "exact match", "grounded exact match"))
        with mlflow.start_run(run_name=f"{name}-{release['version']}") as run:
            mlflow.set_tags({"git_commit": commit, "git_dirty": str(dirty), "holdout_sha256": settings["holdout"]["sha256"],
                             "data_sha256": settings["holdout"]["data_sha256"], "kg_release": release["version"], "kg_graph_sha256": release["graph_sha256"]})
            mlflow.log_params({"variant": name, "links": str(use), "documents_read": 1, "questions": len(questions), "seed": settings["seed"]})
            rows = {}
            for family, group in records.groupby("family"):
                gem, slug = summary[family]["grounded exact match"], SLUG[family]
                delta = paired_difference(base.loc[group.index, "grounded exact match"], group["grounded exact match"])
                fixed = int(((base.loc[group.index, "grounded exact match"] == 0) & (group["grounded exact match"] == 1)).sum())
                broken = int(((base.loc[group.index, "grounded exact match"] == 1) & (group["grounded exact match"] == 0)).sum())
                rows[family] = {"n": len(group), "gem": gem["mean"], "ci95": gem["ci95"], "recall@1": summary[family]["recall@1"]["mean"],
                                "recall@5": summary[family]["recall@5"]["mean"], "refused": float(group.refused.mean()),
                                "delta": delta, "fixed": fixed, "broken": broken}
                mlflow.log_metrics({f"{slug}.gem": gem["mean"], f"{slug}.gem_lo": gem["ci95"][0], f"{slug}.gem_hi": gem["ci95"][1],
                                    f"{slug}.recall1": rows[family]["recall@1"], f"{slug}.recall5": rows[family]["recall@5"],
                                    f"{slug}.refused": rows[family]["refused"], f"{slug}.delta": delta[0], f"{slug}.fixed": fixed, f"{slug}.broken": broken})
            if name.startswith("kg-"):
                mlflow.log_metrics({"snapshot_triples_min": min(sizes), "snapshot_triples_max": max(sizes)})
        out["runs"][name] = {"run_id": run.info.run_id, "families": rows}
        print(name, run.info.run_id, {f: (round(r["gem"], 3), r["fixed"], r["broken"]) for f, r in rows.items()}, flush=True)
    missed = base[(base.family == "stock lookup") & (base["grounded exact match"] == 0)]
    aliased = {str(n) for _, _, n in kn.load_reference(ROOT / "kg").triples((None, kn.NW.alias, None))}
    names = [n.removesuffix("..") for n in aliased if n.endswith("..")]
    out["baseline_stock_misses"] = {"count": len(missed), "refused": int(missed.refused.sum()),
                                    "with_a_cut_off_name": int(sum(any(n in q for n in names) for q in missed.question)),
                                    "documents_opened": missed.citation.value_counts().to_dict()}
    print(out["baseline_stock_misses"])
    (ROOT / f"reports/entry3-comparison-{release['version']}.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
