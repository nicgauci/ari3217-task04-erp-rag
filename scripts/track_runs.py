"""Entry 2: log every evaluation run to MLflow and register the model.

Runs (experiment "entry2-honest-gate"):
  1. random split, given retriever      (time-blind: random 30 % of questions, index of all documents)
  2. forward split, given retriever     (frozen 2018 holdout, index grows month by month, no future documents)
  3-5. forward split, the notebook's other retrievers, as baselines and candidates
  6. refresh: given retriever with the index rebuilt through 2018-05 (production build)

Each run logs parameters, per-family metrics with bootstrap intervals, the Git
commit and the fingerprints of the data, the holdout and the golden set.
Runs 2 and 6 are registered as versions 1 and 2 of "erp-doc-assistant"; the
champion alias is set to v1, moved to v2, then rolled back to v1 (drill).
Writes reports/entry2-runs.json and reports/registry-history.json.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import mlflow
import pandas as pd
import yaml
from mlflow import MlflowClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from erp_rag import evaluation as ev  # noqa: E402
from erp_rag.baseline import build_pipeline  # noqa: E402
from erp_rag.registry_model import DocumentAssistant  # noqa: E402

GIVEN = "BM25 + id/month filter + type routing"
MODEL_NAME = "erp-doc-assistant"
EXPERIMENT = "entry2-honest-gate"
SLUG = {"id lookup": "id", "paraphrase": "para", "stock lookup": "stock", "paraphrase, date in words": "para_words"}
METRICS = {"recall@1": "recall1", "recall@5": "recall5", "MRR": "mrr", "exact match": "em", "grounded exact match": "gem"}


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def log_summary(summary, prefix=""):
    flat = {}
    for family, values in summary.items():
        for metric, short in METRICS.items():
            if metric in values:
                key = f"{prefix}{SLUG[family]}.{short}"
                flat[key] = values[metric]["mean"]
                flat[key + "_lo"], flat[key + "_hi"] = values[metric]["ci95"]
        flat[f"{prefix}{SLUG[family]}.n"] = values["n"]
    mlflow.log_metrics(flat)
    return flat


def constant_baseline(universe, holdout):
    """Answer every question with the most common pre-2018 answer for its field."""
    train = universe[universe.available_on < pd.Timestamp(holdout.available_on.min())]
    majority = train.groupby("field").answer.agg(lambda s: s.value_counts().index[0])
    hits = holdout.answer == holdout.field.map(majority)
    return {family: ev.bootstrap(hits[holdout.family == family].astype(float)) for family in ev.FAMILIES}


def main():
    settings = yaml.safe_load((ROOT / "config/config.yaml").read_text())
    hold_cfg = settings["holdout"]
    commit, dirty = git("rev-parse", "HEAD"), bool(git("status", "--porcelain", "--", "src", "scripts", "config", "holdout"))
    store = Path(os.environ.get("ENTRY2_TRACKING_DIR", ROOT))  # override only for a dry run
    mlflow.set_tracking_uri(f"sqlite:///{store / 'mlflow.db'}")
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT, artifact_location=(store / "mlartifacts").as_uri())
    mlflow.set_experiment(EXPERIMENT)
    client = MlflowClient()

    full = build_pipeline(settings, ROOT / "data")
    universe, _ = ev.question_universe(full)
    holdout = ev.load_questions(ROOT / hold_cfg["path"])
    assert ev.fingerprint(holdout) == hold_cfg["sha256"], "holdout file does not match its frozen fingerprint"
    assert ev.data_fingerprint(full.docs) == hold_cfg["data_sha256"], "extracted documents changed since the holdout was frozen"
    random_test = universe.sample(frac=0.3, random_state=int(settings["seed"]))
    dates = pd.Series(ev.availability(full))
    doc_dates = full.docs.doc_id.map(dates)
    start = pd.Timestamp(hold_cfg["start"])

    base_tags = {"git_commit": commit, "git_dirty": str(dirty), "data_sha256": hold_cfg["data_sha256"],
                 "holdout_sha256": hold_cfg["sha256"], "holdout_start": hold_cfg["start"],
                 "golden_sha256": full.golden_fingerprint()}
    base_params = {"seed": settings["seed"], "k": settings["k"], "id_month_boost": 1000, "type_boost": 500,
                   "tokeniser": r"[\w\.-]+ lower-case, 21 stop-words", "reader": "rule-based, top-1 document",
                   "classifier": "char_wb 3-5 TF-IDF + LinearSVC C=1"}
    runs = []

    def run(name, split, retriever, records, extra_params=None, extra_metrics=None, register=None):
        with mlflow.start_run(run_name=name) as active:
            mlflow.set_tags({**base_tags, "split": split})
            mlflow.log_params({**base_params, "retriever": retriever, "split": split, **(extra_params or {})})
            summary = ev.family_summary(records)
            flat = log_summary(summary)
            if extra_metrics:
                mlflow.log_metrics(extra_metrics)
            per_q = ROOT / "reports" / f"run-{name}-records.csv"
            records.drop(columns=["answer", "citation"]).to_csv(per_q, index=False)
            mlflow.log_artifact(str(per_q), "records")
            mlflow.log_artifact(str(ROOT / "config/config.yaml"), "config")
            version = None
            if register:
                params_file = ROOT / "reports" / f"model-params-{name}.yaml"
                params_file.write_text(yaml.safe_dump({"retriever": retriever, **register}))
                info = mlflow.pyfunc.log_model(
                    name="model", python_model=DocumentAssistant(),
                    artifacts={"config": str(ROOT / "config/config.yaml"), "model_params": str(params_file)},
                    code_paths=[str(ROOT / "src/erp_rag")],
                    pip_requirements=["numpy==2.5.4", "pandas==3.1.1", "scikit-learn==1.9.1", "rank-bm25==0.2.2",
                                      "pdfplumber==0.11.10", "pyarrow==26.0.1", "PyYAML==6.0.3", "kagglehub==1.0.3"],
                    registered_model_name=MODEL_NAME)
                version = str(info.registered_model_version)
                client.set_model_version_tag(MODEL_NAME, version, "git_commit", commit)
                client.set_model_version_tag(MODEL_NAME, version, "index_through", register["index_through"])
                client.set_model_version_tag(MODEL_NAME, version, "source_run", name)
            runs.append({"name": name, "run_id": active.info.run_id, "split": split, "retriever": retriever,
                         "registered_version": version, "summary": summary, **(extra_metrics or {})})
            print(f"{name}: run {active.info.run_id}", {k: round(v, 3) for k, v in flat.items() if k.endswith(".gem")})
            return active.info.run_id, version

    # 1. Random split: time-blind; classifier on the notebook's own random split.
    acc, n_tr, n_te = ev.classifier_accuracy(full.docs, full.docs.index.isin(
        full.docs.sample(frac=0.7, random_state=int(settings["seed"])).index))
    run("random-split-given", "random 30% of questions, index of all documents", GIVEN,
        ev.score_questions(full, random_test, GIVEN),
        {"questions": len(random_test)}, {"classifier_accuracy": acc, "classifier_test_docs": n_te})

    # 2. Forward split on the frozen holdout, registered as version 1.
    started = time.perf_counter()
    forward, sizes = ev.forward_scores(settings, full, holdout, GIVEN)
    seconds = time.perf_counter() - started
    reworded, _ = ev.forward_scores(settings, full, ev.reword_paraphrases(full, holdout), GIVEN)
    acc_f, n_tr_f, n_te_f = ev.classifier_accuracy(full.docs, (doc_dates < start).values)
    constant = constant_baseline(universe, holdout)
    extra = {"classifier_accuracy": acc_f, "classifier_test_docs": n_te_f, "forward_eval_seconds": seconds}
    for family, (mean, lo, hi) in constant.items():
        extra[f"constant_baseline.{SLUG[family]}.em"] = mean
        extra[f"constant_baseline.{SLUG[family]}.em_lo"], extra[f"constant_baseline.{SLUG[family]}.em_hi"] = lo, hi
    for family, values in ev.family_summary(reworded).items():
        for metric, short in METRICS.items():
            extra[f"{SLUG[family]}.{short}"] = values[metric]["mean"]
            extra[f"{SLUG[family]}.{short}_lo"], extra[f"{SLUG[family]}.{short}_hi"] = values[metric]["ci95"]
    _, v1 = run("forward-holdout-given", "forward: frozen 2018 holdout, monthly index without future documents", GIVEN,
                forward, {"questions": len(holdout), "index_sizes": json.dumps(sizes)}, extra,
                register={"index_through": "2017-12-31"})

    # 3-5. The notebook's other retrievers on the same holdout.
    for name, retriever in [("forward-holdout-bm25-raw", "BM25, raw tokens"),
                            ("forward-holdout-filter-no-routing", "BM25 + id/month filter"),
                            ("forward-holdout-hybrid-rrf", "hybrid (RRF of BM25 + TF-IDF)")]:
        records, _ = ev.forward_scores(settings, full, holdout, retriever)
        run(name, "forward: frozen 2018 holdout", retriever, records, {"questions": len(holdout)})

    # 6. Production refresh: same method, index rebuilt through 2018-05, registered as version 2.
    #    Its holdout score is in-sample for the index (documents are indexed), labelled as such.
    _, v2 = run("refresh-index-2018-05", "refresh check: holdout on full index (not an honest forward score)", GIVEN,
                ev.score_questions(full, holdout, GIVEN), {"questions": len(holdout)},
                register={"index_through": "2018-05-31"})

    # Registry: champion -> v1, promote v2, roll back to v1.
    history = []

    def move(version, reason):
        client.set_registered_model_alias(MODEL_NAME, "champion", version)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        current = client.get_model_version_by_alias(MODEL_NAME, "champion").version
        history.append({"at": now, "champion": current, "reason": reason})
        print(now, "champion ->", current, reason)

    move(v1, "v1 passed the gate on the frozen 2018 holdout (run forward-holdout-given)")
    move(v2, "promote refreshed index through 2018-05 (same method, same code)")
    move(v1, "rollback drill: on-call engineer returns champion to the last gate-verified version")
    client.update_registered_model(MODEL_NAME, "Task 04 document assistant: unchanged notebook baseline "
                                   "(BM25 + id/month filter + type routing, rule-based reader).")

    (ROOT / "reports/entry2-runs.json").write_text(json.dumps(
        {"git_commit": commit, "git_dirty": dirty, "tracking_uri": "sqlite:///mlflow.db",
         "experiment": EXPERIMENT, "runs": runs}, indent=1) + "\n")
    (ROOT / "reports/registry-history.json").write_text(json.dumps(
        {"model": MODEL_NAME, "versions": {"1": "index through 2017-12-31", "2": "index through 2018-05-31"},
         "history": history}, indent=1) + "\n")


if __name__ == "__main__":
    main()
